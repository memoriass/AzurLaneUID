"""
碧蓝航线别名转换模块
按照BAUID结构实现的通用别名转换接口
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

# 别名数据文件路径
SHIP_ALIAS_PATH = Path(__file__).parent / "ship_alias.json"
EQUIPMENT_ALIAS_PATH = Path(__file__).parent / "equipment_alias.json"
AUGMENT_ALIAS_PATH = Path(__file__).parent / "augment_alias.json"
STAGE_ALIAS_PATH = Path(__file__).parent / "stage_alias.json"

# 加载舰船别名数据
try:
    with open(SHIP_ALIAS_PATH, "r", encoding="utf8") as fp:
        ship_alias_data: Dict[str, List[str]] = json.load(fp)
except Exception:
    ship_alias_data = {}

# 加载装备别名数据
try:
    with open(EQUIPMENT_ALIAS_PATH, "r", encoding="utf8") as fp:
        equipment_alias_data: Dict[str, List[str]] = json.load(fp)
except Exception:
    equipment_alias_data = {}

# 加载特殊兵装别名数据
try:
    with open(AUGMENT_ALIAS_PATH, "r", encoding="utf8") as fp:
        augment_alias_data: Dict[str, List[str]] = json.load(fp)
except Exception:
    augment_alias_data = {}

# 加载地图关卡别名数据
try:
    with open(STAGE_ALIAS_PATH, "r", encoding="utf8") as fp:
        stage_alias_data: Dict[str, List[str]] = json.load(fp)
except Exception:
    stage_alias_data = {}

# 特殊版本映射（参考BAUID的sp_version）
sp_version = {
    "改": ["改", "改造"],
    "誓约": ["誓约", "结婚"],
    "换装": ["换装", "皮肤"],
    "μ": ["μ", "mu", "MU"],
    "META": ["META", "meta"],
}

# 等级版本映射
tier_version = {
    "T0": ["T0", "0"],
    "T1": ["T1", "1"],
    "T2": ["T2", "2"],
    "T3": ["T3", "3"],
}


# 通用别名转换函数（参考BAUID的alias_to_char_name）
def _clean_name(name: str) -> str:
    """清理名称中的括号"""
    return name.replace("（", "").replace("(", "").replace(")", "").replace("）", "")


def _process_special_version(
    name: str, version_map: Dict[str, List[str]], suffix_format: str = "_{}"
) -> str:
    """处理特殊版本"""
    for version in version_map:
        for _version in version_map[version]:
            if _version in name:
                name = name.replace(_version, "")
                name = name + suffix_format.format(version)
                break
    return name


def _find_alias_match(name: str, alias_data: Dict[str, List[str]]) -> str:
    """查找别名匹配"""
    for key in alias_data:
        if (name in key) or (name in alias_data[key]):
            return key
    return name


# 舰船别名转换（参考BAUID的alias_to_char_name）
def alias_to_ship_name(ship_name: str) -> str:
    """舰船别名转换为正式名称"""
    ship_name = _clean_name(ship_name)
    ship_name = _process_special_version(ship_name, sp_version)
    return _find_alias_match(ship_name, ship_alias_data)


# 装备别名转换
def alias_to_equipment_name(equipment_name: str) -> str:
    """装备别名转换为正式名称"""
    equipment_name = _clean_name(equipment_name)

    # 处理等级版本（装备特有）
    for tier in tier_version:
        for _tier in tier_version[tier]:
            if _tier in equipment_name:
                equipment_name = equipment_name.replace(_tier, "").strip()
                break

    return _find_alias_match(equipment_name, equipment_alias_data)


# 特殊兵装别名转换
def alias_to_augment_name(augment_name: str) -> str:
    """特殊兵装别名转换为正式名称"""
    augment_name = _clean_name(augment_name)

    # 处理等级版本（特殊兵装特有，使用#格式）
    for tier in tier_version:
        for _tier in tier_version[tier]:
            if _tier in augment_name:
                augment_name = augment_name.replace(_tier, "")
                augment_name = augment_name + f"#{tier}"
                break

    return _find_alias_match(augment_name, augment_alias_data)


# 地图关卡别名转换
def alias_to_stage_name(stage_name: str) -> str:
    """地图关卡别名转换为正式名称"""
    stage_name = _clean_name(stage_name)

    # 先尝试直接匹配
    direct_match = _find_alias_match(stage_name, stage_alias_data)
    if direct_match != stage_name:
        return direct_match

    # 处理困难模式标识
    is_hard = any(
        hard_mark in stage_name for hard_mark in ["困难", "hard", "Hard", "HARD"]
    )

    if is_hard:
        # 移除困难标识
        for hard_mark in ["困难", "hard", "Hard", "HARD"]:
            stage_name = stage_name.replace(hard_mark, "")
        stage_name = stage_name.strip()

        # 先尝试匹配基础名称，然后添加H
        base_match = _find_alias_match(stage_name, stage_alias_data)
        if base_match != stage_name:
            # 如果基础名称有匹配，添加H后缀
            if not base_match.endswith("H"):
                return base_match + "H"

        # 如果没有基础匹配，直接添加H后缀
        if not stage_name.endswith("H"):
            stage_name = stage_name + "H"

    return _find_alias_match(stage_name, stage_alias_data)


# 通用别名转换接口
def alias_to_name(name: str, item_type: str) -> str:
    """
    通用别名转换接口

    Args:
        name: 待转换的名称
        item_type: 物品类型 ("ship", "equipment", "augment", "stage")

    Returns:
        转换后的正式名称
    """
    if item_type == "ship":
        return alias_to_ship_name(name)
    elif item_type == "equipment":
        return alias_to_equipment_name(name)
    elif item_type == "augment":
        return alias_to_augment_name(name)
    elif item_type == "stage":
        return alias_to_stage_name(name)
    else:
        return name
