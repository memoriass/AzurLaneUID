"""
碧蓝航线别名转换模块
按照BAUID结构实现的通用别名转换接口
"""

# 导入所有别名转换函数
from .name_convert import alias_to_name  # 通用接口
from .name_convert import (
    alias_to_augment_name,
    alias_to_equipment_name,
    alias_to_ship_name,
    alias_to_stage_name,
    augment_alias_data,
    equipment_alias_data,
    ship_alias_data,
    sp_version,
    stage_alias_data,
    tier_version,
)


# 通用别名转换接口（参考BAUID）
def convert_alias(name: str, item_type: str = "ship") -> str:
    """
    通用别名转换接口（参考BAUID的alias_to_char_name）

    Args:
        name: 待转换的名称
        item_type: 物品类型，默认为"ship"

    Returns:
        转换后的正式名称
    """
    return alias_to_name(name, item_type)


# 批量别名转换
def convert_aliases(names: list, item_type: str = "ship") -> list:
    """
    批量别名转换

    Args:
        names: 待转换的名称列表
        item_type: 物品类型

    Returns:
        转换后的正式名称列表
    """
    return [alias_to_name(name, item_type) for name in names]


# 检查是否为别名
def is_alias(name: str, item_type: str = "ship") -> bool:
    """
    检查是否为别名

    Args:
        name: 待检查的名称
        item_type: 物品类型

    Returns:
        是否为别名
    """
    converted = alias_to_name(name, item_type)
    return converted != name


__all__ = [
    # 基础别名转换函数
    "alias_to_ship_name",
    "alias_to_equipment_name",
    "alias_to_augment_name",
    "alias_to_stage_name",
    "alias_to_name",
    # 通用接口
    "convert_alias",
    "convert_aliases",
    "is_alias",
    # 数据
    "sp_version",
    "tier_version",
    "ship_alias_data",
    "equipment_alias_data",
    "augment_alias_data",
    "stage_alias_data",
]
