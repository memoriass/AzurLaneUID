from typing import Any, Dict

import httpx

from .store import save_profile, load_cached_profile, load_source_profile
from ..utils.al_config import al_config

PROFILE_FIELD_ALIASES = {
    "昵称": ("nickname", "name", "player_name", "commander_name", "roleName", "user_name"),
    "服务器": ("server", "server_name", "serverName", "region"),
    "等级": ("level", "lv", "commander_level", "commanderLevel"),
    "舰队": ("fleet", "guild", "guild_name", "guildName"),
    "收藏率": ("collection_rate", "collectionRate", "collect_rate"),
    "船坞数量": ("ship_count", "ships_count", "dock_count", "dockCount"),
    "最后更新": ("updated_at", "update_time", "updateTime", "last_update", "lastUpdate"),
}

SKIP_FIELD_NAMES = {
    "_aluid_meta",
    "uid",
    "id",
    "data",
    "raw",
    "ships",
    "ship_list",
    "characters",
    "items",
}


def _payload(profile: Dict[str, Any]) -> Dict[str, Any]:
    data = profile.get("data")
    if isinstance(data, dict):
        return data
    return profile


def _find_value(data: Dict[str, Any], keys: tuple[str, ...]) -> Any:
    for key in keys:
        value = data.get(key)
        if value not in (None, ""):
            return value
    return None


def _profile_url(uid: str) -> str:
    raw_url = str(al_config.get_config("UidProfileBaseUrl", "").data or "").strip()
    if not raw_url:
        return ""
    if "{uid}" in raw_url:
        return raw_url.format(uid=uid)
    return f"{raw_url.rstrip('/')}/{uid}.json"


async def _fetch_remote_profile(uid: str) -> tuple[Dict[str, Any] | None, str]:
    url = _profile_url(uid)
    if not url:
        return None, "未配置 UidProfileBaseUrl"

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(url)
        if response.status_code == 404:
            return None, f"捕捉器未返回 UID {uid} 的公开档案"
        response.raise_for_status()
        data = response.json()
    except Exception as exc:
        return None, f"捕捉器公开档案接口请求失败：{exc}"

    if not isinstance(data, dict):
        return None, "捕捉器公开档案接口返回的不是 JSON 对象"
    return data, "remote"


async def query_profile(uid: str, force_refresh: bool = False) -> Dict[str, Any]:
    if not force_refresh:
        cached = load_cached_profile(uid)
        if cached is not None:
            return {"ok": True, "source": "cache", "profile": cached, "message": "已读取本地 UID 档案缓存"}

    remote, remote_status = await _fetch_remote_profile(uid)
    if remote is not None:
        profile = save_profile(uid, remote, remote_status)
        return {"ok": True, "source": remote_status, "profile": profile, "message": "已从捕捉器接口读取 UID 档案"}

    local = load_source_profile(uid)
    if local is not None:
        profile = save_profile(uid, local, "local")
        return {"ok": True, "source": "local", "profile": profile, "message": "已从本地 UID 档案文件读取"}

    return {
        "ok": False,
        "source": "none",
        "profile": None,
        "message": (f"{remote_status}；也未找到本地档案文件 data/AzurLaneUID/uid_profiles/sources/{uid}.json"),
    }


def format_profile(uid: str, profile: Dict[str, Any] | None) -> str:
    lines = ["AzurLaneUID UID 档案", f"UID：{uid}"]

    if not profile:
        lines.extend(
            [
                "档案状态：未找到公开档案数据",
                "查询方式：配置 UidProfileBaseUrl，或放置本地 sources/<UID>.json 后重试",
            ]
        )
        return "\n".join(lines)

    data = _payload(profile)
    used_keys: set[str] = set()
    for label, keys in PROFILE_FIELD_ALIASES.items():
        value = _find_value(data, keys)
        if value not in (None, ""):
            lines.append(f"{label}：{value}")
            used_keys.update(keys)

    extra_count = 0
    for key, value in data.items():
        if key in used_keys or key in SKIP_FIELD_NAMES:
            continue
        if isinstance(value, (dict, list)):
            continue
        if value in (None, ""):
            continue
        lines.append(f"{key}：{value}")
        extra_count += 1
        if extra_count >= 6:
            break

    meta = profile.get("_aluid_meta") if isinstance(profile.get("_aluid_meta"), dict) else {}
    fetched_at = meta.get("fetched_at")
    source = meta.get("source")
    if fetched_at:
        lines.append(f"缓存时间：{fetched_at}")
    if source:
        lines.append(f"数据来源：{source}")

    return "\n".join(lines)
