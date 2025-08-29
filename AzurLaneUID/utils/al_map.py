from typing import Dict

from msgspec import json as msgjson

from .alias.name_convert import alias_to_ship_name
from .map.data_path import (
    augment_map_path,
    equipment_map_path,
    ship_map_path,
    stage_map_path,
)

with open(ship_map_path, "r", encoding="UTF-8") as f:
    shipId2Name = msgjson.decode(
        f.read(),
        type=Dict[str, str],
    )

with open(equipment_map_path, "r", encoding="UTF-8") as f:
    equipmentId2Name = msgjson.decode(
        f.read(),
        type=Dict[str, str],
    )

with open(augment_map_path, "r", encoding="UTF-8") as f:
    augmentId2Name = msgjson.decode(
        f.read(),
        type=Dict[str, str],
    )

with open(stage_map_path, "r", encoding="UTF-8") as f:
    stageId2Name = msgjson.decode(
        f.read(),
        type=Dict[str, str],
    )


def ship_name_to_id(name: str) -> str:
    name = alias_to_ship_name(name)
    for _id in shipId2Name:
        if name in shipId2Name[_id]:
            return _id
    else:
        return "9999"


def ship_id_to_name(ship_id: str) -> str:
    return shipId2Name.get(ship_id, "未知舰船")


def equipment_name_to_id(name: str) -> str:
    for _id in equipmentId2Name:
        if name in equipmentId2Name[_id]:
            return _id
    else:
        return "9999"


def equipment_id_to_name(equipment_id: str) -> str:
    return equipmentId2Name.get(equipment_id, "未知装备")


def augment_name_to_id(name: str) -> str:
    for _id in augmentId2Name:
        if name in augmentId2Name[_id]:
            return _id
    else:
        return "9999"


def augment_id_to_name(augment_id: str) -> str:
    return augmentId2Name.get(augment_id, "未知兵装")


def stage_name_to_id(name: str) -> str:
    for _id in stageId2Name:
        if name == stageId2Name[_id]:
            return _id
    else:
        return "9999"


def stage_id_to_name(stage_id: str) -> str:
    return stageId2Name.get(stage_id, "未知关卡")


# 统一接口函数
def name_to_id(name: str) -> str:
    # 尝试舰船
    ship_id = ship_name_to_id(name)
    if ship_id != "9999":
        return ship_id

    # 尝试装备
    equipment_id = equipment_name_to_id(name)
    if equipment_id != "9999":
        return equipment_id

    # 尝试兵装
    augment_id = augment_name_to_id(name)
    if augment_id != "9999":
        return augment_id

    # 尝试关卡
    stage_id = stage_name_to_id(name)
    if stage_id != "9999":
        return stage_id

    return "9999"


def id_to_name(item_id: str) -> str:
    # 根据ID范围判断类型
    try:
        item_id_int = int(item_id)
        if 10000 <= item_id_int <= 19999:
            return ship_id_to_name(item_id)
        elif 20000 <= item_id_int <= 29999:
            return equipment_id_to_name(item_id)
        elif 30000 <= item_id_int <= 39999:
            return augment_id_to_name(item_id)
    except ValueError:
        pass

    # 尝试关卡
    stage_name = stage_id_to_name(item_id)
    if stage_name != "未知关卡":
        return stage_name

    return "未知物品"


def get_item_type(item_id: str) -> str:
    try:
        item_id_int = int(item_id)
        if 10000 <= item_id_int <= 19999:
            return "ship"
        elif 20000 <= item_id_int <= 29999:
            return "equipment"
        elif 30000 <= item_id_int <= 39999:
            return "augment"
    except ValueError:
        pass

    # 检查是否为关卡
    if item_id in stageId2Name:
        return "stage"

    return "unknown"


def search_by_name(name: str):
    results = []

    # 搜索舰船
    for _id, ship_name in shipId2Name.items():
        if name.lower() in ship_name.lower():
            results.append({"id": _id, "name": ship_name, "type": "ship"})

    # 搜索装备
    for _id, equipment_name in equipmentId2Name.items():
        if name.lower() in equipment_name.lower():
            results.append({"id": _id, "name": equipment_name, "type": "equipment"})

    # 搜索兵装
    for _id, augment_name in augmentId2Name.items():
        if name.lower() in augment_name.lower():
            results.append({"id": _id, "name": augment_name, "type": "augment"})

    # 搜索关卡
    for _id, stage_name in stageId2Name.items():
        if name.lower() in stage_name.lower():
            results.append({"id": _id, "name": stage_name, "type": "stage"})

    return results


def get_all_ships() -> Dict[str, str]:
    return shipId2Name


def get_all_equipment() -> Dict[str, str]:
    return equipmentId2Name


def get_all_augments() -> Dict[str, str]:
    return augmentId2Name


def get_data_stats() -> Dict[str, int]:
    return {
        "ships": len(shipId2Name),
        "equipment": len(equipmentId2Name),
        "augments": len(augmentId2Name),
        "stages": len(stageId2Name),
    }
