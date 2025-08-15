"""
碧蓝航线特殊兵装数据映射模块
提供特殊兵装的ID映射和查询功能
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

# 数据文件路径
AUGMENT_MAP_FILE = Path(__file__).parent / "data" / "augment_map.json"

# 缓存数据
_augment_id_to_name: Optional[Dict[str, str]] = None
_augment_name_to_id: Optional[Dict[str, str]] = None


def _load_augment_data() -> None:
    """加载特殊兵装映射数据"""
    global _augment_id_to_name, _augment_name_to_id

    if _augment_id_to_name is not None and _augment_name_to_id is not None:
        return

    try:
        with open(AUGMENT_MAP_FILE, "r", encoding="utf-8") as f:
            id_to_name = json.load(f)

        # 创建双向映射
        _augment_id_to_name = id_to_name
        _augment_name_to_id = {
            name: augment_id for augment_id, name in id_to_name.items()
        }

    except Exception as e:
        print(f"❌ 加载特殊兵装映射数据失败: {e}")
        _augment_id_to_name = {}
        _augment_name_to_id = {}


def augment_name_to_id(augment_name: str) -> Optional[str]:
    """
    根据特殊兵装名称获取ID

    Args:
        augment_name: 特殊兵装名称

    Returns:
        特殊兵装ID，如果未找到返回None
    """
    _load_augment_data()
    if _augment_name_to_id is None:
        return None
    return _augment_name_to_id.get(augment_name)


def augment_id_to_name(augment_id: str) -> Optional[str]:
    """
    根据特殊兵装ID获取名称

    Args:
        augment_id: 特殊兵装ID

    Returns:
        特殊兵装名称，如果未找到返回None
    """
    _load_augment_data()
    if _augment_id_to_name is None:
        return None
    return _augment_id_to_name.get(augment_id)


def get_augment_info(augment_name: str) -> Optional[Dict]:
    """
    获取特殊兵装详细信息

    Args:
        augment_name: 特殊兵装名称

    Returns:
        特殊兵装信息字典，如果未找到返回None
    """
    augment_id = augment_name_to_id(augment_name)
    if not augment_id:
        return None

    # 解析兵装信息
    info = {
        "id": augment_id,
        "name": augment_name,
        "type": "特殊兵装",
    }

    # 根据名称判断兵装等级
    if "T0" in augment_name:
        info["rarity"] = "T0"
        info["tier"] = "专属"
    elif "T1" in augment_name:
        info["rarity"] = "T1"
        info["tier"] = "通用"
    elif "T2" in augment_name:
        info["rarity"] = "T2"
        info["tier"] = "通用"
    else:
        info["rarity"] = "T0"
        info["tier"] = "专属"

    # 判断兵装分类
    if any(
        keyword in augment_name
        for keyword in [
            "万能工具",
            "突进雪友",
            "爆裂之花",
            "金色重击",
            "紧急维护罐",
            "纪律旗帜",
        ]
    ):
        info["category"] = "联动兵装"
    elif any(
        keyword in augment_name
        for keyword in [
            "Rock Cannon",
            "Dead Scythe",
            "爆裂钻孔机",
            "征战巨坦",
            "戴拿飞翼",
        ]
    ):
        info["category"] = "联动兵装"
    elif "T0" in augment_name:
        info["category"] = "专属兵装"
    else:
        info["category"] = "通用兵装"

    return info


def get_all_augment_names() -> List[str]:
    """
    获取所有特殊兵装名称列表

    Returns:
        特殊兵装名称列表
    """
    _load_augment_data()
    if _augment_name_to_id is None:
        return []
    return list(_augment_name_to_id.keys())


def get_all_augment_ids() -> List[str]:
    """
    获取所有特殊兵装ID列表

    Returns:
        特殊兵装ID列表
    """
    _load_augment_data()
    if _augment_id_to_name is None:
        return []
    return list(_augment_id_to_name.keys())


def search_augment_by_keyword(keyword: str) -> List[str]:
    """
    根据关键词搜索特殊兵装

    Args:
        keyword: 搜索关键词

    Returns:
        匹配的特殊兵装名称列表
    """
    _load_augment_data()

    if _augment_name_to_id is None:
        return []

    results = []
    keyword_lower = keyword.lower()

    for augment_name in _augment_name_to_id.keys():
        if keyword_lower in augment_name.lower():
            results.append(augment_name)

    return results


def get_augments_by_category(category: str) -> List[str]:
    """
    根据分类获取特殊兵装列表

    Args:
        category: 兵装分类 ("专属兵装", "联动兵装", "通用兵装")

    Returns:
        该分类下的特殊兵装名称列表
    """
    _load_augment_data()

    if _augment_name_to_id is None:
        return []

    results = []
    for augment_name in _augment_name_to_id.keys():
        info = get_augment_info(augment_name)
        if info and info.get("category") == category:
            results.append(augment_name)

    return results


def get_augments_by_tier(tier: str) -> List[str]:
    """
    根据等级获取特殊兵装列表

    Args:
        tier: 兵装等级 ("T0", "T1", "T2")

    Returns:
        该等级下的特殊兵装名称列表
    """
    _load_augment_data()

    if _augment_name_to_id is None:
        return []

    results = []
    for augment_name in _augment_name_to_id.keys():
        if tier in augment_name:
            results.append(augment_name)

    return results
