from collections.abc import Iterable

from pydantic import JsonValue

from .alias.name_convert import ship_alias_data, stage_alias_data, augment_alias_data, equipment_alias_data

LOCAL_ALIASES: dict[str, dict[str, list[str]]] = {
    "ships": ship_alias_data,
    "equipments": equipment_alias_data,
    "augments": augment_alias_data,
    "stages": stage_alias_data,
}


def catalog_aliases(entity: str, names: Iterable[str], published: dict[str, JsonValue]) -> dict[str, list[str]]:
    """合并当前目录内条目的发布别名和插件俗称，保留一词多义。"""
    result = {name: list(LOCAL_ALIASES[entity][name]) if name in LOCAL_ALIASES[entity] else [] for name in names}
    nested = published[entity] if entity in published else None
    if isinstance(nested, dict):
        for alias, target in nested.items():
            if isinstance(target, str) and target in result:
                result[target].append(alias)
    for alias, target in published.items():
        if isinstance(target, str) and target in result:
            result[target].append(alias)
        elif isinstance(target, dict) and "entity" in target and "name" in target:
            target_entity, name = target["entity"], target["name"]
            if target_entity in (entity, entity[:-1]) and isinstance(name, str) and name in result:
                result[name].append(alias)
    return {name: list(dict.fromkeys(aliases)) for name, aliases in result.items()}
