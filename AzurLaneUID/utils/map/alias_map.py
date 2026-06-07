"""
别名映射模块
整合name_convert的别名功能到map架构中
"""

from typing import Optional

# 导入现有的别名转换功能
from ..alias.name_convert import alias_to_augment_name as _alias_to_augment_name
from ..alias.name_convert import alias_to_equipment_name as _alias_to_equipment_name
from ..alias.name_convert import alias_to_ship_name as _alias_to_ship_name
from ..alias.name_convert import augment_alias_data, equipment_alias_data, ship_alias_data


def _search_alias_data(keyword: str, alias_data: dict[str, list[str]]) -> list[str]:
    query = str(keyword or "").strip().lower()
    if not query:
        return []

    results = []
    for name, aliases in alias_data.items():
        candidates = [name, *aliases]
        if any(query in candidate.lower() for candidate in candidates):
            results.append(name)
    return results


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
    return _search_alias_data(keyword, ship_alias_data)


def search_equipment_by_keyword(keyword: str) -> list[str]:
    """
    根据关键词搜索装备

    Args:
        keyword: 搜索关键词

    Returns:
        匹配的装备名称列表
    """
    return _search_alias_data(keyword, equipment_alias_data)


def alias_to_augment_name(alias: str) -> Optional[str]:
    """
    将别名转换为特殊兵装正式名称

    Args:
        alias: 特殊兵装别名或正式名称

    Returns:
        特殊兵装正式名称，如果找不到则返回None
    """
    return _alias_to_augment_name(alias)


def search_augment_by_keyword(keyword: str) -> list[str]:
    """
    根据关键词搜索特殊兵装

    Args:
        keyword: 搜索关键词

    Returns:
        匹配的特殊兵装名称列表
    """
    return _search_alias_data(keyword, augment_alias_data)


def search_by_keyword(keyword: str, search_type: str = "all") -> dict:
    """
    根据关键词搜索

    Args:
        keyword: 搜索关键词
        search_type: 搜索类型 ("ship", "equipment", "augment", "all")

    Returns:
        搜索结果字典
    """
    results = {}

    if search_type in ["ship", "all"]:
        ship_results = search_ship_by_keyword(keyword)
        if ship_results:
            results["ships"] = ship_results

    if search_type in ["equipment", "all"]:
        equipment_results = search_equipment_by_keyword(keyword)
        if equipment_results:
            results["equipment"] = equipment_results

    if search_type in ["augment", "all"]:
        augment_results = search_augment_by_keyword(keyword)
        if augment_results:
            results["augments"] = augment_results

    return results
