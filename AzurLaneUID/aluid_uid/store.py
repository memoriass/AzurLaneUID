import os
import json
from copy import deepcopy
from typing import Any, Dict
from pathlib import Path
from datetime import datetime, timezone

from ..utils.resource_path import UID_PROFILE_CACHE_PATH, UID_PROFILE_SOURCE_PATH

SENSITIVE_KEYWORDS = (
    "cookie",
    "token",
    "secret",
    "password",
    "authorization",
    "access_key",
    "refresh_key",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return deepcopy(default)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return deepcopy(default)


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, path)


def source_profile_path(uid: str) -> Path:
    return UID_PROFILE_SOURCE_PATH / f"{uid}.json"


def cached_profile_path(uid: str) -> Path:
    return UID_PROFILE_CACHE_PATH / f"{uid}.json"


def load_source_profile(uid: str) -> Dict[str, Any] | None:
    data = _read_json(source_profile_path(uid), None)
    return data if isinstance(data, dict) else None


def load_cached_profile(uid: str) -> Dict[str, Any] | None:
    data = _read_json(cached_profile_path(uid), None)
    return data if isinstance(data, dict) else None


def _strip_sensitive(data: Any) -> Any:
    if isinstance(data, dict):
        clean = {}
        for key, value in data.items():
            low_key = str(key).lower()
            if any(word in low_key for word in SENSITIVE_KEYWORDS):
                continue
            clean[key] = _strip_sensitive(value)
        return clean
    if isinstance(data, list):
        return [_strip_sensitive(item) for item in data]
    return data


def save_profile(uid: str, data: Dict[str, Any], source: str) -> Dict[str, Any]:
    clean = _strip_sensitive(data)
    if not isinstance(clean, dict):
        clean = {"raw": clean}
    clean["_aluid_meta"] = {
        "uid": uid,
        "source": source,
        "fetched_at": now_iso(),
    }
    _write_json(cached_profile_path(uid), clean)
    return clean
