from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json_dict(path: Path) -> dict[str, Any]:
    """Load a JSON object from a file or merge JSON object shards from a directory."""

    source = _resolve_source(path)
    if source.is_file():
        data = _read_json(source)
        return data if isinstance(data, dict) else {}

    if source.is_dir():
        merged: dict[str, Any] = {}
        for shard in sorted(source.glob("*.json")):
            data = _read_json(shard)
            if isinstance(data, dict):
                merged.update(data)
        return merged

    return {}


def load_json_list(path: Path, *, key: str | None = None) -> list[Any]:
    """Load a JSON list from a file or concatenate list shards from a directory."""

    source = _resolve_source(path)
    if source.is_file():
        data = _read_json(source)
        return _as_list(data, key)

    if source.is_dir():
        items: list[Any] = []
        for shard in sorted(source.glob("*.json")):
            items.extend(_as_list(_read_json(shard), key))
        return items

    return []


def _resolve_source(path: Path) -> Path:
    if path.exists():
        return path
    if path.suffix:
        shard_dir = path.with_suffix("")
        if shard_dir.exists():
            return shard_dir
    return path


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fp:
        return json.load(fp)


def _as_list(data: Any, key: str | None) -> list[Any]:
    if isinstance(data, list):
        return data
    if key and isinstance(data, dict):
        value = data.get(key)
        if isinstance(value, list):
            return value
    return []
