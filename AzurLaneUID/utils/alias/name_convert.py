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
    # 精确匹配 - 检查是否是正式名称
    if name in alias_data:
        return name

    # 别名匹配 - 检查是否在别名列表中
    for key, aliases in alias_data.items():
        if name in aliases:
            return key

    return name


def _find_wiki_data_alias(name: str, item_type: str) -> str:
    """从 aluid_wiki_data 数据包生成的 aliases.json 中查找别名。"""
    try:
        from ..wiki_data import wiki_data

        matched = wiki_data.resolve_alias(name, item_type)
        if matched:
            return matched
    except Exception:
        pass
    return name


# 舰船别名转换（参考BAUID的alias_to_char_name）
def alias_to_ship_name(ship_name: str) -> str:
    """舰船别名转换为正式名称"""
    ship_name = _clean_name(ship_name)
    ship_name = _process_special_version(ship_name, sp_version)
    matched = _find_alias_match(ship_name, ship_alias_data)
    return _find_wiki_data_alias(matched, "ship")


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

    matched = _find_alias_match(equipment_name, equipment_alias_data)
    return _find_wiki_data_alias(matched, "equipment")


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

    matched = _find_alias_match(augment_name, augment_alias_data)
    return _find_wiki_data_alias(matched, "augment")


# 地图关卡别名转换
def alias_to_stage_name(stage_name: str) -> str:
    """地图关卡别名转换为正式名称"""
    stage_name = _clean_name(stage_name)

    # 首先尝试地图映射系统（数字ID转换）
    try:
        from ..map.stage_map import stage_id_to_name

        mapped_name = stage_id_to_name(stage_name)
        if mapped_name:
            return mapped_name
    except ImportError:
        pass

    # 精确匹配 - 检查是否是正式名称
    if stage_name in stage_alias_data:
        return stage_name

    # 别名匹配 - 检查是否在别名列表中
    for key, aliases in stage_alias_data.items():
        if stage_name in aliases:
            return key

    return _find_wiki_data_alias(stage_name, "stage")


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
