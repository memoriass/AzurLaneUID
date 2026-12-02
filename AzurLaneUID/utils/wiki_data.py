from __future__ import annotations

import os
import json
from copy import deepcopy
from typing import Any, Dict, Iterable, Optional
from difflib import get_close_matches
from pathlib import Path

from pydantic import JsonValue, TypeAdapter

from gsuid_core.logger import logger

from .stage_scope import is_mainline_record
from .resource_path import WIKI_DATA_PATH
from .wiki_recommendation_shards import SHARDS_INDEX, RECOMMENDATIONS_FILE, read_recommendation_shards

ENTITY_TO_FILE = {
    "ship": "ships.json",
    "ships": "ships.json",
    "equipment": "equipments.json",
    "equipments": "equipments.json",
    "augment": "augments.json",
    "augments": "augments.json",
    "stage": "stages.json",
    "stages": "stages.json",
}

ENTITY_TO_ALIAS_SECTION = {
    "ship": "ships",
    "ships": "ships",
    "equipment": "equipments",
    "equipments": "equipments",
    "augment": "augments",
    "augments": "augments",
    "stage": "stages",
    "stages": "stages",
}

ENV_DATA_DIR = "AZURLANEUID_WIKI_DATA_DIR"


def normalize_key(value: str) -> str:
    """归一化用户输入，兼容大小写、全半角空格和多余空白。"""
    return "".join(str(value or "").strip().lower().split())


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as fp:
            return json.load(fp)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning(f"[AzUID] 读取数据包失败: {path} | {exc}")
        return default


def _iter_data_candidates() -> Iterable[Path]:
    """Allow dev runs to point at a release-shaped data root explicitly."""
    env_dir = os.getenv(ENV_DATA_DIR, "").strip()
    if env_dir:
        yield Path(env_dir)


class WikiDataStore:
    """AzurLaneUID 本地 Wiki 数据包读取层。

    数据包来源优先级：
    1. gsuid 数据目录：data/AzurLaneUID/wiki_data
    2. 开发仓库中的 aluid_wiki_data/dist
    """

    def __init__(self, data_dir: Path = WIKI_DATA_PATH):
        self.data_dir = data_dir
        self.loaded_dir: Optional[Path] = None
        self.manifest: Dict[str, Any] = {}
        self.aliases: Dict[str, Dict[str, str]] = {}
        self.records: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self._detail_cache: Dict[str, Dict[str, Any]] = {}
        self._snapshot: Dict[str, float] = {}
        self._recommendation_cache: tuple[Path, int, int, dict[str, JsonValue]] | None = None

    def reload(self, force: bool = False) -> bool:
        data_dir = self._find_data_dir()
        if data_dir is None:
            self.loaded_dir = None
            self.manifest = {}
            self.aliases = {}
            self.records = {}
            self._detail_cache = {}
            self._snapshot = {}
            self._recommendation_cache = None
            return False

        snapshot = self._build_snapshot(data_dir)
        if not force and self.loaded_dir == data_dir and snapshot == self._snapshot:
            return True

        self.loaded_dir = data_dir
        self._snapshot = snapshot
        self.manifest = _read_json(data_dir / "manifest.json", {})
        aliases = _read_json(data_dir / "aliases.json", {})
        self.aliases = aliases if isinstance(aliases, dict) else {}
        self.records = {}
        self._detail_cache = {}
        self._recommendation_cache = None
        for entity, filename in ENTITY_TO_FILE.items():
            if entity.endswith("s"):
                continue
            data = _read_json(data_dir / filename, {})
            self.records[entity] = data if isinstance(data, dict) else {}
            if entity == 'stage':
                self.records[entity] = {
                    name: entry for name, entry in self.records[entity].items()
                    if isinstance(entry, dict) and is_mainline_record({**entry, 'name': name})
                    and self._record_from_index(entity, entry) is not None
                }
        return True

    def has_data(self) -> bool:
        self.reload()
        return bool(self.loaded_dir)

    def recommendation_projection(self) -> dict[str, JsonValue] | None:
        """复用当前配装投影；替换文件或重载数据包后重新读取。"""
        if self.loaded_dir is None:
            return None
        shard_index = self.loaded_dir / SHARDS_INDEX
        path = shard_index if shard_index.is_file() else self.loaded_dir / RECOMMENDATIONS_FILE
        if not path.is_file():
            self._recommendation_cache = None
            return None
        stat = path.stat()
        cached = self._recommendation_cache
        if cached is not None and cached[:3] == (path, stat.st_mtime_ns, stat.st_size):
            return cached[3]
        projection = (
            read_recommendation_shards(self.loaded_dir)
            if path == shard_index
            else TypeAdapter(dict[str, JsonValue]).validate_json(path.read_bytes())
        )
        self._recommendation_cache = (path, stat.st_mtime_ns, stat.st_size, projection)
        return projection

    def ship_recommendations(self, record: dict[str, JsonValue]) -> dict[str, JsonValue] | None:
        """Resolve one ship's shared recommendations against this exact snapshot."""
        if self.loaded_dir is None or "id" not in record or not record["id"]:
            return None
        ship_id = str(record["id"])
        if (self.loaded_dir / SHARDS_INDEX).is_file():
            projection = read_recommendation_shards(self.loaded_dir, ship_id=ship_id)
        else:
            projection = self.recommendation_projection()
        if projection is None:
            return None
        ships = projection["ships"] if "ships" in projection else None
        if not isinstance(ships, dict):
            raise ValueError("配装投影缺少舰船索引")
        ship = ships[ship_id] if ship_id in ships else None
        if (
            not isinstance(ship, dict)
            or "id" not in ship
            or str(ship["id"]) != ship_id
            or "name" not in ship
            or "name" not in record
            or ship["name"] != record["name"]
        ):
            return None
        result = deepcopy(ship)
        targets = projection["targets"] if "targets" in projection else {}
        if not isinstance(targets, dict):
            raise ValueError("配装投影的目标索引格式错误")
        options: list[dict[str, JsonValue]] = []
        for group_key, item_key in (("groups", "options"), ("special_references", "items")):
            groups = result[group_key] if group_key in result else []
            if not isinstance(groups, list):
                raise ValueError("配装分组格式错误")
            for group in groups:
                if not isinstance(group, dict):
                    raise ValueError("配装分组格式错误")
                rows = group["rows"] if group_key == "groups" and "rows" in group else [group]
                if not isinstance(rows, list):
                    raise ValueError("配装行格式错误")
                for row in rows:
                    if not isinstance(row, dict):
                        raise ValueError("配装行格式错误")
                    items = row[item_key] if item_key in row else []
                    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
                        raise ValueError("配装选项格式错误")
                    options.extend(item for item in items if isinstance(item, dict))
        for option in options:
            # target 与本地图片只由本包身份核对产生，不能沿用输入文件中的值。
            for key in ("target", "icon_path"):
                if key in option:
                    del option[key]
            if "status" not in option or option["status"] != "resolved":
                continue
            reference = option["target_ref"] if "target_ref" in option else None
            if not isinstance(reference, str) or reference not in targets:
                continue
            target = targets[reference]
            if not isinstance(target, dict):
                continue
            if any(key not in target for key in ("entity", "id", "name", "detail_path")):
                continue
            target_entity, target_id, target_name = target["entity"], target["id"], target["name"]
            if not isinstance(target_entity, str) or target_entity not in {"equipments", "augments"}:
                continue
            if not isinstance(target_name, str) or reference != f"{target_entity}:{target_id}":
                continue
            entity = self._entity_key(target_entity)
            identity = self.records[entity][target_name] if target_name in self.records[entity] else None
            if not isinstance(identity, dict) or "id" not in identity or str(identity["id"]) != str(target_id):
                continue
            if "detail_path" not in identity or identity["detail_path"] != target["detail_path"]:
                continue
            detail = self._record_from_index(entity, identity)
            if detail is None or "id" not in detail or str(detail["id"]) != str(target_id):
                continue
            if "name" not in detail or detail["name"] != target_name:
                continue
            option["target"] = {"entity": target_entity, "id": str(target_id), "name": target_name}
            icon = self.local_asset_path(detail)
            if icon is not None:
                option["icon_path"] = icon.relative_to(self.loaded_dir.resolve()).as_posix()
        return result

    def list_records(self, item_type: str) -> list[Dict[str, Any]]:
        self.reload()
        entity = self._entity_key(item_type)
        result = []
        for index_record in self.records.get(entity, {}).values():
            record = self._record_from_index(entity, index_record)
            if record:
                result.append(record)
        return result

    def resolve_alias(self, name: str, item_type: str) -> Optional[str]:
        self.reload()
        query_key = normalize_key(name)
        if not query_key:
            return None

        section = ENTITY_TO_ALIAS_SECTION.get(item_type, item_type)
        direct = self._lookup_alias(section, query_key, str(name).strip())
        if direct and (section != 'stages' or direct in self.records.get('stage', {})):
            return direct

        record = self.find_record(item_type, name, use_alias=False)
        if record:
            return str(record.get("name") or name)
        return None

    def find_record(
        self,
        item_type: str,
        name: str,
        *,
        use_alias: bool = True,
    ) -> Optional[Dict[str, Any]]:
        self.reload()
        entity = self._entity_key(item_type)
        records = self.records.get(entity, {})
        if not records:
            return None

        query = str(name or "").strip()
        if not query:
            return None

        if query in records:
            return self._record_from_index(entity, records[query])

        query_key = normalize_key(query)
        normalized_to_name = {normalize_key(record.get("name") or key): key for key, record in records.items()}
        key_match = normalized_to_name.get(query_key)
        if key_match:
            return self._record_from_index(entity, records[key_match])

        if use_alias:
            alias_name = self.resolve_alias(query, entity)
            if alias_name and alias_name != query:
                matched = self.find_record(entity, alias_name, use_alias=False)
                if matched:
                    return matched

        for record_key, record in records.items():
            aliases = record.get("aliases", [])
            if isinstance(aliases, list) and query_key in {normalize_key(alias) for alias in aliases}:
                return self._record_from_index(entity, record)
            record_name_key = normalize_key(record.get("name") or record_key)
            if entity != 'stage' and (query_key in record_name_key or record_name_key in query_key):
                return self._record_from_index(entity, record)

        if entity == 'stage':
            return None
        close = get_close_matches(query_key, list(normalized_to_name), n=1, cutoff=0.72)
        if close:
            return self._record_from_index(entity, records[normalized_to_name[close[0]]])
        return None

    def to_api_result(self, item_type: str, name: str) -> Optional[Dict[str, Any]]:
        record = self.find_record(item_type, name)
        if not record:
            return None

        record_name = str(record.get("name") or name)
        return {
            "status": 200,
            "data": [
                {
                    "name": record_name,
                    "hash": record_name.replace(" ", "_"),
                    "path": self._pick_asset_path(record),
                    "wiki_url": record.get("wiki_url", ""),
                    "record": record,
                }
            ],
        }

    def format_status(self) -> str:
        self.reload()
        if not self.loaded_dir:
            return (
                "📦 AzurLaneUID Wiki 数据包状态\n\n"
                "状态：未安装数据包\n"
                f"期望目录：{self.data_dir}\n\n"
                "请先使用 [al同步数据 云端地址] 同步数据包，或设置 WikiDataBaseUrl 后开启自动同步。"
            )

        counts = {
            "舰船": len(self.records.get("ship", {})),
            "装备": len(self.records.get("equipment", {})),
            "兵装": len(self.records.get("augment", {})),
            "关卡": len(self.records.get("stage", {})),
        }
        version = self.manifest.get("version") or self.manifest.get("generated_at") or "未知"
        lines = [
            "📦 AzurLaneUID Wiki 数据包状态",
            "",
            "状态：已加载",
            f"目录：{self.loaded_dir}",
            f"版本/生成时间：{version}",
            "",
            "数据量：",
        ]
        lines.extend(f"- {label}: {count}" for label, count in counts.items())
        return "\n".join(lines)

    def _find_data_dir(self) -> Optional[Path]:
        candidates = [self.data_dir, *_iter_data_candidates()]
        for candidate in candidates:
            if (candidate / "manifest.json").exists() or any(
                (candidate / filename).exists() for filename in set(ENTITY_TO_FILE.values())
            ):
                return candidate
        return None

    def _lookup_alias(self, section: str, query_key: str, raw_name: str) -> str | None:
        nested_aliases = self.aliases.get(section, {})
        if isinstance(nested_aliases, dict):
            direct = nested_aliases.get(query_key) or nested_aliases.get(raw_name)
            if isinstance(direct, str) and direct:
                return direct

        # 兼容规划中的扁平结构：
        # {"enterprise": {"entity": "ships", "name": "企业"}}
        flat = self.aliases.get(query_key) or self.aliases.get(raw_name)
        if isinstance(flat, str) and flat:
            return flat
        if isinstance(flat, dict):
            entity = flat.get("entity")
            target_name = flat.get("name")
            if (
                isinstance(entity, str)
                and isinstance(target_name, str)
                and ENTITY_TO_ALIAS_SECTION.get(entity, entity) == section
                and target_name
            ):
                return target_name
        return None

    def _record_from_index(
        self,
        entity: str,
        index_record: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        if not self.loaded_dir or not isinstance(index_record, dict):
            return None

        detail_path = self._detail_record_path(index_record)
        if detail_path is None:
            return None
        if not detail_path.is_file():
            logger.warning(f"[AzUID] Wiki detail missing: {entity} | {detail_path}")
            return None

        cache_key = detail_path.as_posix()
        cached = self._detail_cache.get(cache_key)
        if cached is not None:
            return dict(cached)

        detail = _read_json(detail_path, {})
        if not isinstance(detail, dict):
            logger.warning(f"[AzUID] Wiki detail is not an object: {entity} | {detail_path}")
            return None

        record = dict(index_record)
        record.update(detail)
        record.setdefault("detail_path", index_record.get("detail_path"))
        record.setdefault("entity", index_record.get("entity") or ENTITY_TO_ALIAS_SECTION.get(entity, entity))
        if entity == 'stage' and not is_mainline_record(record):
            return None
        self._detail_cache[cache_key] = record
        return dict(record)

    def _detail_record_path(self, index_record: Dict[str, Any]) -> Optional[Path]:
        raw_path = str(index_record.get("detail_path") or "").strip().replace("\\", "/")
        if not raw_path:
            logger.warning(f"[AzUID] Wiki index missing detail_path: {index_record.get('name') or '-'}")
            return None

        data_root = self.loaded_dir.resolve() if self.loaded_dir else self.data_dir.resolve()
        detail_path = (data_root / raw_path).resolve()
        if detail_path != data_root and data_root not in detail_path.parents:
            logger.warning(f"[AzUID] Wiki detail path escapes data dir: {raw_path}")
            return None
        return detail_path

    @staticmethod
    def _build_snapshot(data_dir: Path) -> Dict[str, float]:
        snapshot = {}
        for filename in ["manifest.json", "aliases.json", *set(ENTITY_TO_FILE.values())]:
            path = data_dir / filename
            if path.exists():
                snapshot[filename] = path.stat().st_mtime
        for dirname in ("ships", "equipments", "augments", "stages", "resource"):
            path = data_dir / dirname
            if path.exists():
                snapshot[f"{dirname}/"] = path.stat().st_mtime
        return snapshot

    @staticmethod
    def _entity_key(item_type: str) -> str:
        if item_type in {"ships", "ship"}:
            return "ship"
        if item_type in {"equipments", "equipment"}:
            return "equipment"
        if item_type in {"augments", "augment"}:
            return "augment"
        if item_type in {"stages", "stage"}:
            return "stage"
        return item_type

    @staticmethod
    def _preferred_assets(record: Dict[str, Any]) -> list[Dict[str, Any]]:
        assets = record.get("assets", [])
        if not isinstance(assets, list):
            return []
        kinds = {
            "ship": ("portrait", "ship_icon"),
            "ships": ("portrait", "ship_icon"),
            "equipment": ("equipment_icon",),
            "equipments": ("equipment_icon",),
            "augment": ("augment_icon",),
            "augments": ("augment_icon",),
        }
        preferred = kinds.get(str(record.get("entity") or ""))
        if preferred is None:
            return [asset for asset in assets if isinstance(asset, dict)]
        return [
            asset for kind in preferred for asset in assets if isinstance(asset, dict) and asset.get("kind") == kind
        ]

    def local_asset_path(self, record: Dict[str, Any]) -> Optional[Path]:
        if self.loaded_dir is None:
            return None
        root = self.loaded_dir.resolve()
        for asset in self._preferred_assets(record):
            value = asset.get("path")
            if not isinstance(value, str) or not value:
                continue
            path = (root / value).resolve()
            if path.is_relative_to(root) and path.is_file():
                return path
        return None

    @staticmethod
    def _pick_asset_path(record: Dict[str, Any]) -> str:
        for asset in WikiDataStore._preferred_assets(record):
            image_url = asset.get("image_url")
            path = asset.get("path")
            if isinstance(image_url, str) and image_url.startswith(("http://", "https://")):
                return image_url
            if isinstance(path, str) and path:
                return path
        return ""


wiki_data = WikiDataStore()
