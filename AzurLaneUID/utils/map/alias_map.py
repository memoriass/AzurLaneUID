"""
别名映射模块
整合name_convert的别名功能到map架构中
"""

from typing import Optional

# 导入现有的别名转换功能
from ..name_convert import (
    alias_to_ship_name as _alias_to_ship_name,
    alias_to_equipment_name as _alias_to_equipment_name,
    search_ship_by_keyword as _search_ship_by_keyword,
    search_equipment_by_keyword as _search_equipment_by_keyword,
)


def alias_to_ship_name(alias: str) -> Optional[str]:
    """
    将别名转换为舰船正式名称
    
    Args:
        alias: 舰船别名或正式名称
        
    Returns:
        舰船正式名称，如果找不到则返回None
    """
    return _alias_to_ship_name(alias)


def alias_to_equipment_name(alias: str) -> Optional[str]:
    """
    将别名转换为装备正式名称
    
    Args:
        alias: 装备别名或正式名称
        
    Returns:
        装备正式名称，如果找不到则返回None
    """
    return _alias_to_equipment_name(alias)


def search_ship_by_keyword(keyword: str) -> list[str]:
    """
    根据关键词搜索舰船
    
    Args:
        keyword: 搜索关键词
        
    Returns:
        匹配的舰船名称列表
    """
    return _search_ship_by_keyword(keyword)


def search_equipment_by_keyword(keyword: str) -> list[str]:
    """
    根据关键词搜索装备
    
    Args:
        keyword: 搜索关键词
        
    Returns:
        匹配的装备名称列表
    """
    return _search_equipment_by_keyword(keyword)
