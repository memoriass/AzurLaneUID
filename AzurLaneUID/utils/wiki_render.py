from __future__ import annotations

import sys
import importlib.util
from types import ModuleType
from typing import Any
from pathlib import Path

from gsuid_core.logger import logger

from .al_config import al_config
from .wiki_data import wiki_data
from .resource_path import WIKI_DATA_PATH

_renderer_module: ModuleType | None = None
_renderer_path: Path | None = None
_RENDER_WIDTH = {
    "ships": 680,
    "equipments": 1160,
    "augments": 920,
    "stages": 680,
}


async def render_wiki_record_image(entity: str, name: str) -> bytes | None:
    if not bool(al_config.get_config("UseWikiHtmlRender", True).data):
        return None

    entity = _canonical_entity(entity)
    record = wiki_data.find_record(entity, name)
    if not record:
        return None
    record = _record_with_local_asset_urls(record)

    renderer = _load_renderer()
    if renderer is None or not hasattr(renderer, "render_record_page"):
        return None

    try:
        html = renderer.render_record_page(
            record,
            _canonical_entity(entity),
            template="ams_profile",
            screenshot=True,
            asset_url_resolver=_resolve_asset_url,
        )
        from gsuid_core.utils.html_render import render_html_to_bytes

        return await render_html_to_bytes(
            html,
            max_width=_RENDER_WIDTH.get(entity, 680),
            dpi=96,
            device_height=1280,
            default_font_size=14,
            font_name="sans-serif",
            image_format="png",
            lang="zh",
        )
    except (OSError, ValueError, RuntimeError) as exc:
        logger.warning(f"[AzUID] 共享 Wiki 模板渲染失败: {entity}/{name} | {exc}")
        return None


def clear_renderer_cache() -> None:
    global _renderer_module, _renderer_path
    _renderer_module = None
    _renderer_path = None


def _load_renderer() -> ModuleType | None:
    global _renderer_module, _renderer_path

    path = _renderer_candidates()
    if path is None:
        return None
    if _renderer_module is not None and _renderer_path == path:
        return _renderer_module

    module_name = "azurlaneuid_wiki_preview_renderer"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except (ImportError, OSError, SyntaxError) as exc:
        logger.warning(f"[AzUID] 共享 Wiki renderer 加载失败: {path} | {exc}")
        return None
    _renderer_module = module
    _renderer_path = path
    return module


def _renderer_candidates() -> Path | None:
    candidates = []
    data_dir = wiki_data.loaded_dir
    if data_dir is not None:
        candidates.append(data_dir / "renderer" / "preview_renderer.py")
    candidates.extend(
        [
            WIKI_DATA_PATH / "renderer" / "preview_renderer.py",
            Path(__file__).parents[1] / "aluid_resource" / "ams_profile" / "preview_renderer.py",
            Path(__file__).parents[1]
            / "aluid_resource"
            / "template_staging"
            / "ams_profile"
            / "preview_renderer_snapshot.py",
        ]
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def _resolve_asset_url(raw_path: str) -> str:
    value = str(raw_path or "").strip().replace("\\", "/")
    if not value:
        return ""
    if value.startswith(("http://", "https://", "data:", "file:", "/")):
        return value

    data_dir = wiki_data.loaded_dir or WIKI_DATA_PATH
    candidates = []
    if value.startswith("assets/"):
        candidates.append(data_dir / value)
    else:
        candidates.extend(
            [
                data_dir / value,
                data_dir / "assets" / value,
            ]
        )

    for path in candidates:
        if path.is_file():
            return path.resolve().as_uri()
    return value


def _record_with_local_asset_urls(record: dict[str, Any]) -> dict[str, Any]:
    assets = record.get("assets")
    if not isinstance(assets, list):
        return record

    changed = False
    local_assets = []
    for asset in assets:
        if not isinstance(asset, dict):
            local_assets.append(asset)
            continue

        item = dict(asset)
        path = str(item.get("path") or "").strip()
        local_url = _resolve_asset_url(path)
        if local_url.startswith("file:"):
            item["image_url"] = local_url
            changed = True
        local_assets.append(item)

    if not changed:
        return record

    local_record = dict(record)
    local_record["assets"] = local_assets
    return local_record


def _canonical_entity(entity: str) -> str:
    if entity in {"ship", "ships"}:
        return "ships"
    if entity in {"equipment", "equipments"}:
        return "equipments"
    if entity in {"augment", "augments"}:
        return "augments"
    if entity in {"stage", "stages"}:
        return "stages"
    return entity
