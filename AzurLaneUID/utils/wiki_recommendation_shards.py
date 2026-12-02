"""Read the split recommendation entrypoint as the existing projection shape."""

from __future__ import annotations

import hashlib
from pathlib import Path

from pydantic import JsonValue, TypeAdapter

RECOMMENDATIONS_FILE = "equipment_recommendations.json"
SHARDS_ENTRYPOINT = "equipment_recommendation_shards"
SHARDS_PREFIX = "recommendations/"
SHARDS_INDEX = SHARDS_PREFIX + "index.json"
SHARDS_TARGETS = SHARDS_PREFIX + "targets.json"
_JSON_OBJECT = TypeAdapter(dict[str, JsonValue])


def read_recommendation_shards(
    directory: Path,
    declared_paths: set[str] | None = None,
    *,
    ship_id: str | None = None,
) -> dict[str, JsonValue]:
    index = _JSON_OBJECT.validate_json((directory / SHARDS_INDEX).read_bytes())
    schema = index.get("schema_version")
    ship_paths = index.get("ships")
    issues = index.get("issues")
    if (
        type(schema) is not int
        or schema != 1
        or index.get("targets_path") != SHARDS_TARGETS
        or not isinstance(ship_paths, dict)
        or not isinstance(issues, list)
    ):
        raise ValueError("配装分片索引无效")
    paths: dict[str, str] = {}
    for identifier, path in ship_paths.items():
        key = hashlib.sha256(identifier.encode("utf-8")).hexdigest()
        expected = f"{SHARDS_PREFIX}ships/{key}.json"
        if path != expected:
            raise ValueError("配装分片路径与舰船标识不一致")
        paths[identifier] = expected
    if declared_paths is not None and {SHARDS_INDEX, SHARDS_TARGETS, *paths.values()} != declared_paths:
        raise ValueError("配装分片索引与发布清单不一致")
    targets = _JSON_OBJECT.validate_json((directory / SHARDS_TARGETS).read_bytes())
    ships: dict[str, JsonValue] = {}
    for identifier, path in paths.items():
        if ship_id is not None and identifier != ship_id:
            continue
        ship = _JSON_OBJECT.validate_json((directory / path).read_bytes())
        if ship.get("id") != identifier:
            raise ValueError("配装分片舰船标识不一致")
        ships[identifier] = ship
    return {"schema_version": 1, "ships": ships, "targets": targets, "issues": issues}
