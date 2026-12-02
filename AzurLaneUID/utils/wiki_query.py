from __future__ import annotations

import json
from typing import Literal
from dataclasses import dataclass

from pydantic import Field, BaseModel, JsonValue, TypeAdapter, ValidationError

from .wiki_data import ENTITY_TO_ALIAS_SECTION, wiki_data, normalize_key
from .wiki_aliases import LOCAL_ALIASES, catalog_aliases

ENTITY_NAMES = {"舰船": "ships", "装备": "equipments", "兵装": "augments", "关卡": "stages"}


class WikiEntry(BaseModel):
    id: str | int = ""
    name: str
    entity: str = ""
    wiki_url: str = ""
    detail_path: str = ""
    aliases: list[str] = Field(default_factory=list)
    nation: str = ""
    rarity: str = ""
    ship_type: str = ""
    equipment_type: str = ""
    augment_type: str = ""
    stage_type: str = ""
    profile: dict[str, JsonValue] = Field(default_factory=dict)
    raw_fields: dict[str, JsonValue] = Field(default_factory=dict)
    cleaned_fields: dict[str, JsonValue] = Field(default_factory=dict)
    standard_fields: dict[str, JsonValue] = Field(default_factory=dict)

    def business_fields(self) -> dict[str, JsonValue]:
        fields: dict[str, JsonValue] = {
            key: value
            for key, value in (
                ("nation", self.nation),
                ("rarity", self.rarity),
                ("ship_type", self.ship_type),
                ("equipment_type", self.equipment_type),
                ("augment_type", self.augment_type),
                ("stage_type", self.stage_type),
            )
            if value
        }
        fields.update(self.cleaned_fields)
        fields.update(self.profile)
        for key, value in self.standard_fields.items():
            if key in {"identity", "source", "assets", "plugin"}:
                continue
            if key in {"profile", "sections"} and isinstance(value, dict):
                fields.update(value)
            else:
                fields[key] = value
        return fields

    def identity(self) -> str:
        values: list[str] = []
        fields = self.business_fields()
        for key in (
            "nation",
            "rarity",
            "ship_type",
            "equipment_type",
            "equipment_subtype",
            "augment_type",
            "target",
            "stage_type",
            "stage_family",
            "chapter",
            "difficulty",
        ):
            value = fields[key] if key in fields else None
            if isinstance(value, str) and value.strip():
                values.append(value)
            elif key == "nation" and "阵营" in self.raw_fields and isinstance(self.raw_fields["阵营"], str):
                values.append(self.raw_fields["阵营"])
        return " / ".join(dict.fromkeys(value for value in values if value))

    def summary(self) -> str:
        lines = [f"碧蓝航线 · {self.name}", self.identity(), f"来源：{self.wiki_url or '本地 Wiki 数据包'}"]
        if self.id != "":
            lines.append(f"条目：{self.entity}:{self.id}")
        if self.aliases:
            lines.append("别名：" + "、".join(self.aliases))
        fields = self.business_fields()
        # 配装统一经同包引用核对后输出，原始投影既重复又含未验证引用。
        fields.pop("equipment_recommendations", None)
        if fields:
            lines.append(json.dumps(fields, ensure_ascii=False, indent=2))
        elif self.raw_fields:
            lines.append(json.dumps(self.raw_fields, ensure_ascii=False, indent=2))
        else:
            lines.append("数据包未提供详细属性；请查看来源页面。")
        return "\n".join(line for line in lines if line)


def _read_entry(entity: str, name: str) -> WikiEntry | str:
    if entity in ENTITY_TO_ALIAS_SECTION:
        entity = ENTITY_TO_ALIAS_SECTION[entity]
    if entity not in ENTITY_NAMES.values():
        return "类型必须是 ships、equipments、augments 或 stages。"
    name = name.strip()
    if not name:
        return "请提供条目名称、别名或类型:ID。"
    wiki_data.reload()
    if wiki_data.loaded_dir is None:
        return "尚未安装碧蓝航线 Wiki 数据包，请联系管理员同步数据。"
    try:
        indexes = TypeAdapter(dict[str, WikiEntry]).validate_python(wiki_data.records[entity[:-1]])
        if ":" in name and name.split(":", 1)[0] in ENTITY_NAMES.values():
            target_entity, target_id = name.split(":", 1)
            if target_entity != entity:
                return "条目 ID 的类型与查询类型不一致，请使用目录返回的类型和 ID。"
            matches = [key for key, item in indexes.items() if target_id and str(item.id) == target_id]
        else:
            query = normalize_key(name)
            matches = [key for key, item in indexes.items() if query == normalize_key(item.name)]
            if not matches:
                aliases = TypeAdapter(dict[str, JsonValue]).validate_python(wiki_data.aliases)
                names = catalog_aliases(entity, (item.name for item in indexes.values()), aliases)
                matches = [
                    key
                    for key, item in indexes.items()
                    if any(query == normalize_key(alias) for alias in (*names[item.name], *item.aliases))
                ]
            if not matches:
                suggestions = [
                    item.name
                    for item in indexes.values()
                    if query in normalize_key(item.name) or any(query in normalize_key(alias) for alias in item.aliases)
                ]
                if suggestions:
                    return "名称未精确匹配，请确认条目名称：" + "、".join(suggestions[:20])
        if len(matches) > 1:
            return "匹配到多个条目，请确认名称和 ID：" + "、".join(
                f"{indexes[key].name} [{entity}:{indexes[key].id}]" for key in matches[:20]
            )
        if matches:
            index = indexes[matches[0]]
            record = wiki_data.find_record(entity, matches[0], use_alias=False)
            if record is None:
                return "本地 Wiki 详情缺失，请联系管理员检查数据包。"
            entry = WikiEntry.model_validate(record)
            if entry.name != index.name or (index.id != "" and str(entry.id) != str(index.id)):
                return "本地 Wiki 索引与详情身份不一致，请联系管理员检查数据包。"
            if entry.entity not in {"", entity, entity[:-1]}:
                return "本地 Wiki 索引与详情身份不一致，请联系管理员检查数据包。"
            return entry
    except ValidationError:
        return "本地 Wiki 条目格式错误，请联系管理员检查数据包。"
    return f"本地数据包未找到 {name}，请用碧蓝图鉴列表确认名称。"


def query_entry(entity: str, name: str) -> str:
    entry = _read_entry(entity, name)
    if isinstance(entry, str):
        return entry
    summary = entry.summary()
    if entity in {"ship", "ships"}:
        summary += "\n" + _ship_recommendations(entry)
    return summary


def resolve_image_name(entity: str, name: str) -> tuple[str, str]:
    """图鉴图片与文字查询共用当前目录消歧；无数据包时保留本地图片入口。"""
    from .alias import convert_alias

    wiki_data.reload()
    if wiki_data.loaded_dir is not None:
        entry = _read_entry(entity, name)
        if isinstance(entry, str):
            return "", entry
        return entry.name, ""
    query = normalize_key(name)
    local = LOCAL_ALIASES[entity]
    matches = [key for key, aliases in local.items() if any(query == normalize_key(alias) for alias in aliases)]
    if name not in local and len(matches) > 1:
        return "", "匹配到多个条目，请确认名称：" + "、".join(matches[:20])
    return convert_alias(name, entity[:-1]), ""


def query_aliases(entity: str, name: str) -> str:
    entry = _read_entry(entity, name)
    if isinstance(entry, str):
        return entry
    published = TypeAdapter(dict[str, JsonValue]).validate_python(wiki_data.aliases)
    aliases = catalog_aliases(entity, [entry.name], published)[entry.name]
    aliases = [
        alias
        for alias in dict.fromkeys((*entry.aliases, *aliases))
        if normalize_key(alias) != normalize_key(entry.name)
    ]
    return (
        f"{entry.name} [{entity}:{entry.id}]\n别名：{'、'.join(aliases) or '当前数据包未收录'}\n"
        f"来源：{entry.wiki_url or '本地 Wiki 数据包'}\n"
        "别名合并当前发布包与插件内置词表；同一俗称可能对应多个条目，查询时仍需消歧。"
    )


class RecommendationTarget(BaseModel):
    entity: Literal["equipments", "augments"]
    id: str


class RecommendationOption(BaseModel):
    name: str
    target_ref: str = ""
    status: str = ""
    target: RecommendationTarget | None = None


class RecommendationRow(BaseModel):
    rank: int
    note: str = ""
    options: list[RecommendationOption] = Field(default_factory=list)


class RecommendationGroup(BaseModel):
    slot: int
    label: str = ""
    rows: list[RecommendationRow] = Field(default_factory=list)


class SpecialRecommendation(BaseModel):
    source_field: str
    items: list[RecommendationOption] = Field(default_factory=list)
    unparsed_items: list[str] = Field(default_factory=list)


class ShipRecommendations(BaseModel):
    id: str | int = ""
    name: str = ""
    status: str
    source_url: str = ""
    revision_id: str | int | None = None
    groups: list[RecommendationGroup] = Field(default_factory=list)
    special_references: list[SpecialRecommendation] = Field(default_factory=list)
    special_recommendations: dict[str, JsonValue] = Field(default_factory=dict)


def _ship_recommendations(entry: WikiEntry, slot: int = 0, max_groups: int = 0) -> str:
    try:
        raw = wiki_data.ship_recommendations({"id": entry.id, "name": entry.name})
        if raw is None:
            return "配装来源：当前数据包尚未采集，不能视为没有推荐。"
        data = ShipRecommendations.model_validate(raw)
    except ValueError:
        return "配装来源：推荐数据格式错误，请联系管理员检查数据包。"
    except OSError:
        return "配装来源：无法读取推荐文件，请联系管理员检查数据包。"
    return _recommendation_summary(data, slot, max_groups)


def _recommendation_summary(data: ShipRecommendations, slot: int = 0, max_groups: int = 0) -> str:
    if data.status == "section_absent" and not data.special_references:
        return "配装来源：已采集的来源页面没有配装区。"
    if data.status not in {"captured", "section_absent"}:
        return f"配装来源：采集不完整（{data.status}），不能据此生成确定的推荐。"
    source = data.source_url or "本地数据包"
    revision = data.revision_id if data.revision_id is not None else "未知"
    lines = [
        f"来源配装推荐（来源：{source}，修订：{revision}）：",
        "按槽位和来源组号显示。标为未关联的装备尚未验证。",
    ]
    for group in sorted(data.groups, key=lambda group: group.slot):
        if slot and group.slot != slot:
            continue
        rows = sorted(group.rows, key=lambda row: row.rank)
        if max_groups:
            rows = rows[:max_groups]
        lines.append(
            f"{group.label or '未标注槽位'}（槽位 {group.slot}，共 {len(group.rows)} 组，本次 {len(rows)} 组）"
        )
        for row in rows:
            options = []
            for item in row.options:
                target = item.target
                identity = f"{target.entity}:{target.id}" if target is not None else "未关联"
                options.append(f"{item.name} [{identity}]")
            choices = "、".join(options) or "无已识别装备"
            lines.append(f"  第 {row.rank} 组：{choices}；说明：{row.note or '无'}")
    if slot:
        if not any(group.slot == slot for group in data.groups):
            lines.append(f"来源未提供槽位 {slot} 的配装分组。")
        elif max_groups:
            lines.append("本次为分组摘要；保持 slot 并传 max_groups=0 查看该槽全部候选。")
        return "\n".join(lines)
    if max_groups:
        if data.special_references or data.special_recommendations:
            lines.append("来源另有特殊配装及说明，可传 max_groups=0 读取；特殊配装不推断槽位。")
        lines.append("本次为各槽来源候选摘要，不是最优配装。传 slot 指定槽位、max_groups=0 查看该槽全部候选。")
        return "\n".join(lines)
    for special in data.special_references:
        options = []
        for item in special.items:
            target = item.target
            identity = f"{target.entity}:{target.id}" if target is not None else "未关联"
            options.append(f"{item.name} [{identity}]")
        lines.append(f"{special.source_field}：{'、'.join(options) or '无已识别装备'}")
        if special.unparsed_items:
            lines.append("  未解析内容：" + "、".join(special.unparsed_items))
    for key, value in data.special_recommendations.items():
        if "理由" in key and isinstance(value, str) and value.strip():
            lines.append(f"{key}：{value}")
    if not data.groups and not data.special_references:
        lines.append("来源已采集，但未提供可展示的配装分组。")
    return "\n".join(lines)


def query_ship_recommendations(name: str, slot: int = 0, max_groups: int = 0) -> str:
    if slot < 0 or max_groups < 0:
        return "slot 和 max_groups 必须为非负整数，0 表示不限。"
    entry = _read_entry("ships", name)
    if isinstance(entry, str):
        return entry
    return f"碧蓝航线 · {entry.name}\n" + _ship_recommendations(entry, slot, max_groups)


class ProjectionTarget(RecommendationTarget):
    name: str
    detail_path: str


class RecommendationProjection(BaseModel):
    ships: dict[str, ShipRecommendations]
    targets: dict[str, ProjectionTarget] = Field(default_factory=dict)


@dataclass
class RecommendationIndex:
    source: dict[str, JsonValue]
    projection: RecommendationProjection
    users: dict[str, dict[str, list[tuple[int | None, str]]]]


_recommendation_index: RecommendationIndex | None = None


def _index_recommendations(raw: dict[str, JsonValue]) -> RecommendationIndex:
    global _recommendation_index
    if _recommendation_index is not None and _recommendation_index.source is raw:
        return _recommendation_index
    projection = RecommendationProjection.model_validate(raw)
    users: dict[str, dict[str, list[tuple[int | None, str]]]] = {}
    for ship_id, ship in projection.ships.items():
        if ship.status not in {"captured", "section_absent"}:
            continue
        for group in sorted(ship.groups, key=lambda group: group.slot):
            for row in sorted(group.rows, key=lambda row: row.rank):
                references = {item.target_ref for item in row.options if item.status == "resolved" and item.target_ref}
                for reference in references:
                    users.setdefault(reference, {}).setdefault(ship_id, []).append(
                        (row.rank, f"槽位 {group.slot} {group.label}，第 {row.rank} 组：{row.note or '无说明'}")
                    )
        for special in ship.special_references:
            references = {item.target_ref for item in special.items if item.status == "resolved" and item.target_ref}
            for reference in references:
                users.setdefault(reference, {}).setdefault(ship_id, []).append((None, special.source_field))
    index = RecommendationIndex(raw, projection, users)
    _recommendation_index = index
    return index


def query_recommendation_users(entity: str, name: str, page: int = 1, page_size: int = 20) -> str:
    if entity not in {"equipments", "augments"}:
        return "类型必须是 equipments 或 augments。"
    if page < 1:
        return "页码必须从 1 开始。"
    if not 1 <= page_size <= 20:
        return "每页数量必须在 1 到 20 之间。"
    entry = _read_entry(entity, name)
    if isinstance(entry, str):
        return entry
    try:
        raw = wiki_data.recommendation_projection()
        if raw is None:
            return "当前数据包尚未采集来源配装，无法反查推荐舰船。"
        index = _index_recommendations(raw)
        projection = index.projection
        ships = TypeAdapter(dict[str, WikiEntry]).validate_python(wiki_data.records["ship"])
    except ValueError:
        return "本地配装投影或舰船索引格式错误，请联系管理员检查数据包。"
    except OSError:
        return "无法读取配装投影，请联系管理员检查数据包。"
    reference = f"{entity}:{entry.id}"
    if reference not in projection.targets:
        return f"来源配装没有收录 {entry.name} 的关联记录；不代表舰船不能装备它。"
    target = projection.targets[reference]
    if (target.entity, target.id, target.name, target.detail_path) != (
        entity,
        str(entry.id),
        entry.name,
        entry.detail_path,
    ):
        return "配装引用与当前装备详情身份不一致，请联系管理员检查数据包。"
    matched: list[tuple[tuple[bool, int, str, str], str]] = []
    users = index.users[reference] if reference in index.users else {}
    for ship_id, reasons in users.items():
        recommendation = projection.ships[ship_id]
        if recommendation.name not in ships:
            continue
        ship = ships[recommendation.name]
        if str(ship.id) != ship_id or str(recommendation.id) != ship_id:
            continue
        if reasons:
            best_rank = min((rank for rank, _ in reasons if rank is not None and rank > 0), default=None)
            order = (best_rank is None, best_rank or 0, ship.name.casefold(), ship_id)
            reason_text = "；".join(reason for _, reason in reasons)
            text = (
                f"{ship.name} [ships:{ship_id}] — {reason_text}\n"
                f"来源：{recommendation.source_url or ship.wiki_url}；修订：{recommendation.revision_id}"
            )
            matched.append((order, text))
    matched.sort()
    pages = max(1, (len(matched) + page_size - 1) // page_size)
    if page > pages:
        return f"页码超出范围，共 {pages} 页。"
    lines = [
        f"{entry.name} [{reference}] · 来源推荐舰船共 {len(matched)} 条 · 第 {page}/{pages} 页",
        "按命中的最前来源组排序，同组按舰名排序。仅有特殊配装记录的舰船列在末尾。",
        "结果仅包含已采集的来源推荐。",
        *(text for _, text in matched[(page - 1) * page_size : page * page_size]),
    ]
    if not matched:
        lines.append("当前版本没有匹配的已采集推荐。")
    return "\n".join(lines)


def query_catalog(entity: str, filters: str = "", page: int = 1) -> str:
    if entity not in ENTITY_NAMES.values():
        return "类型必须是 ships、equipments、augments 或 stages。"
    if page < 1:
        return "页码必须从 1 开始。"
    try:
        entries = [WikiEntry.model_validate(record) for record in wiki_data.list_records(entity)]
        published = TypeAdapter(dict[str, JsonValue]).validate_python(wiki_data.aliases)
    except ValidationError:
        return "本地 Wiki 条目格式错误，请联系管理员检查数据包。"
    if wiki_data.loaded_dir is None:
        return "尚未安装碧蓝航线 Wiki 数据包，请联系管理员同步数据。"
    terms = filters.casefold().split()
    names = catalog_aliases(entity, (entry.name for entry in entries), published)
    matched = []
    for entry in entries:
        searchable = " ".join((entry.name, entry.identity(), *entry.aliases, *names[entry.name])).casefold()
        if all(term in searchable for term in terms):
            matched.append(entry)
    matched.sort(key=lambda entry: entry.name)
    pages = max(1, (len(matched) + 19) // 20)
    if page > pages:
        return f"页码超出范围，共 {pages} 页。"
    lines = [f"碧蓝图鉴 · {filters or '全部'} · 共 {len(matched)} 条 · 第 {page}/{pages} 页"]
    for entry in matched[(page - 1) * 20 : page * 20]:
        reference = f" [{entity}:{entry.id}]" if entry.id != "" else ""
        lines.append(f"{entry.name}{reference} — {entry.identity()}")
    if not matched:
        lines.append("当前数据包没有匹配条目，请减少筛选条件。")
    return "\n".join(lines)
