from __future__ import annotations

import re
import html
import json
from typing import Any, Callable
from urllib.parse import quote


def find_asset_url(record: dict[str, Any], kind: str) -> str:
    assets = record.get("assets")
    if not isinstance(assets, list):
        return ""
    normalized_kind = kind.lower()
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        asset_kind = text(asset.get("kind")).lower()
        if asset_kind == normalized_kind and asset.get("image_url"):
            return text(asset.get("image_url"))
    if kind == "portrait":
        for fallback in ("ship", "standing", "card", "icon"):
            url = find_asset_url(record, fallback)
            if url:
                return url
    return ""


def record_with_resolved_asset_urls(
    record: dict[str, Any],
    resolver: Callable[[str], str],
) -> dict[str, Any]:
    assets = record.get("assets")
    if not isinstance(assets, list):
        return record

    changed = False
    resolved_assets: list[Any] = []
    for asset in assets:
        if not isinstance(asset, dict):
            resolved_assets.append(asset)
            continue

        item = dict(asset)
        raw_ref = text(item.get("image_url") or item.get("path"))
        if raw_ref:
            item["image_url"] = resolver(raw_ref)
            changed = True
        resolved_assets.append(item)

    if not changed:
        return record

    resolved_record = dict(record)
    resolved_record["assets"] = resolved_assets
    return resolved_record


def find_skill_icon_url(record: dict[str, Any], index: int, skill_name: str = "") -> str:
    assets = record.get("assets")
    if not isinstance(assets, list):
        return ""
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        if text(asset.get("kind")) != "skill_icon":
            continue
        if int(asset.get("skill_index") or 0) == index and asset.get("image_url"):
            return asset_ref(text(asset.get("image_url")))
    if skill_name:
        normalized = normalize_asset_name(skill_name)
        for asset in assets:
            if not isinstance(asset, dict) or not asset.get("image_url"):
                continue
            path = normalize_asset_name(text(asset.get("path")))
            if normalized and normalized in path:
                return asset_ref(text(asset.get("image_url")))
    return ""


def asset_ref(value: str) -> str:
    value = text(value).strip()
    if not value:
        return ""
    if re.match(r"^(?:https?:|data:|file:|/)", value, re.IGNORECASE):
        return value
    return "/asset?path=" + quote(value)


def theme_class(nation: str) -> str:
    if any(token in nation for token in ("皇家", "鸢尾", "维希")):
        return "theme-royal"
    if any(token in nation for token in ("白鹰", "北方")):
        return "theme-eagle"
    if any(token in nation for token in ("重樱", "撒丁")):
        return "theme-sakura"
    if any(token in nation for token in ("铁血", "META")):
        return "theme-iron"
    if any(token in nation for token in ("东煌", "龙")):
        return "theme-dragon"
    return "theme-royal"


def record_for_preview_json(record: dict[str, Any]) -> dict[str, Any]:
    preview = dict(record)
    assets = preview.get("assets")
    if isinstance(assets, list):
        preview["assets"] = assets[:24]
        if len(assets) > 24:
            preview["assets_truncated"] = len(assets) - 24
    raw_fields = preview.get("raw_fields")
    if isinstance(raw_fields, dict) and len(raw_fields) > 80:
        preview["raw_fields"] = dict(list(raw_fields.items())[:80])
        preview["raw_fields_truncated"] = len(raw_fields) - 80
    return preview


def raw_fields(record: dict[str, Any]) -> dict[str, Any]:
    value = record.get("raw_fields")
    return value if isinstance(value, dict) else {}


def first_raw(raw_fields_: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = text(raw_fields_.get(key))
        if value:
            return value
    return ""


def text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        return "、".join(text(item) for item in value if text(item))
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value).strip()


def normalize_asset_name(value: str) -> str:
    return re.sub(r"\s+", "_", value.strip().lower())


def escape(value: Any) -> str:
    return html.escape(text(value), quote=False)


def escape_attr(value: Any) -> str:
    return html.escape(text(value), quote=True)
