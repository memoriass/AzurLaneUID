"""
碧蓝航线别名转换模块
参考WutheringWavesUID的name_convert.py实现
提供舰船和装备的别名查询功能
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Union

from gsuid_core.logger import logger

# 别名数据缓存
_ship_alias_map: Optional[Dict[str, List[str]]] = None
_equipment_alias_map: Optional[Dict[str, List[str]]] = None
_ship_reverse_map: Optional[Dict[str, str]] = None
_equipment_reverse_map: Optional[Dict[str, str]] = None

# 数据文件路径
ALIAS_DATA_PATH = Path(__file__).parent / "name_convert"
SHIP_ALIAS_FILE = ALIAS_DATA_PATH / "ship_alias.json"
EQUIPMENT_ALIAS_FILE = ALIAS_DATA_PATH / "equipment_alias.json"


def _load_ship_alias() -> Dict[str, List[str]]:
    """加载舰船别名数据"""
    global _ship_alias_map
    if _ship_alias_map is not None:
        return _ship_alias_map

    try:
        with open(SHIP_ALIAS_FILE, "r", encoding="utf-8") as f:
            _ship_alias_map = json.load(f)
        logger.info(f"成功加载舰船别名数据: {len(_ship_alias_map)} 条")
        return _ship_alias_map
    except Exception as e:
        logger.error(f"加载舰船别名数据失败: {e}")
        _ship_alias_map = {}
        return _ship_alias_map


def _load_equipment_alias() -> Dict[str, List[str]]:
    """加载装备别名数据"""
    global _equipment_alias_map
    if _equipment_alias_map is not None:
        return _equipment_alias_map

    try:
        with open(EQUIPMENT_ALIAS_FILE, "r", encoding="utf-8") as f:
            _equipment_alias_map = json.load(f)
        logger.info(f"成功加载装备别名数据: {len(_equipment_alias_map)} 条")
        return _equipment_alias_map
    except Exception as e:
        logger.error(f"加载装备别名数据失败: {e}")
        _equipment_alias_map = {}
        return _equipment_alias_map


def _build_ship_reverse_map() -> Dict[str, str]:
    """构建舰船别名反向映射"""
    global _ship_reverse_map
    if _ship_reverse_map is not None:
        return _ship_reverse_map

    ship_alias_map = _load_ship_alias()
    _ship_reverse_map = {}

    for ship_name, aliases in ship_alias_map.items():
        # 添加正式名称映射
        _ship_reverse_map[ship_name.lower()] = ship_name
        # 添加别名映射
        for alias in aliases:
            _ship_reverse_map[alias.lower()] = ship_name

    logger.info(f"构建舰船反向映射: {len(_ship_reverse_map)} 条")
    return _ship_reverse_map


def _build_equipment_reverse_map() -> Dict[str, str]:
    """构建装备别名反向映射"""
    global _equipment_reverse_map
    if _equipment_reverse_map is not None:
        return _equipment_reverse_map

    equipment_alias_map = _load_equipment_alias()
    _equipment_reverse_map = {}

    for equipment_name, aliases in equipment_alias_map.items():
        # 添加正式名称映射
        _equipment_reverse_map[equipment_name.lower()] = equipment_name
        # 添加别名映射
        for alias in aliases:
            _equipment_reverse_map[alias.lower()] = equipment_name

    logger.info(f"构建装备反向映射: {len(_equipment_reverse_map)} 条")
    return _equipment_reverse_map


def alias_to_ship_name(alias: str) -> Optional[str]:
    """
    将别名转换为舰船正式名称

    Args:
        alias: 舰船别名或正式名称

    Returns:
        舰船正式名称，如果找不到则返回None
    """
    if not alias or not alias.strip():
        return None

    alias = alias.strip().lower()
    reverse_map = _build_ship_reverse_map()

    # 精确匹配
    if alias in reverse_map:
        return reverse_map[alias]

    # 模糊匹配
    for key, value in reverse_map.items():
        if alias in key:
            return value

    return None


def alias_to_equipment_name(alias: str) -> Optional[str]:
    """
    将别名转换为装备正式名称

    Args:
        alias: 装备别名或正式名称

    Returns:
        装备正式名称，如果找不到则返回None
    """
    if not alias or not alias.strip():
        return None

    alias = alias.strip().lower()
    reverse_map = _build_equipment_reverse_map()

    # 精确匹配
    if alias in reverse_map:
        return reverse_map[alias]

    # 模糊匹配
    for key, value in reverse_map.items():
        if alias in key:
            return value

    return None


def search_ship_by_keyword(keyword: str) -> List[str]:
    """
    根据关键词搜索舰船

    Args:
        keyword: 搜索关键词

    Returns:
        匹配的舰船名称列表
    """
    if not keyword or not keyword.strip():
        return []

    keyword = keyword.strip().lower()
    reverse_map = _build_ship_reverse_map()
    results = set()

    for key, value in reverse_map.items():
        if keyword in key:
            results.add(value)

    return list(results)


def search_equipment_by_keyword(keyword: str) -> List[str]:
    """
    根据关键词搜索装备

    Args:
        keyword: 搜索关键词

    Returns:
        匹配的装备名称列表
    """
    if not keyword or not keyword.strip():
        return []

    keyword = keyword.strip().lower()
    reverse_map = _build_equipment_reverse_map()
    results = set()

    for key, value in reverse_map.items():
        if keyword in key:
            results.add(value)

    return list(results)


def get_ship_alias_list(ship_name: str) -> List[str]:
    """
    获取舰船的所有别名

    Args:
        ship_name: 舰船正式名称

    Returns:
        别名列表
    """
    ship_alias_map = _load_ship_alias()
    return ship_alias_map.get(ship_name, [])


def get_equipment_alias_list(equipment_name: str) -> List[str]:
    """
    获取装备的所有别名

    Args:
        equipment_name: 装备正式名称

    Returns:
        别名列表
    """
    equipment_alias_map = _load_equipment_alias()
    return equipment_alias_map.get(equipment_name, [])


def get_all_ship_names() -> List[str]:
    """获取所有舰船名称"""
    ship_alias_map = _load_ship_alias()
    return list(ship_alias_map.keys())


def get_all_equipment_names() -> List[str]:
    """获取所有装备名称"""
    equipment_alias_map = _load_equipment_alias()
    return list(equipment_alias_map.keys())


def get_alias_statistics() -> Dict[str, int]:
    """获取别名系统统计信息"""
    ship_map = _load_ship_alias()
    equipment_map = _load_equipment_alias()
    ship_reverse = _build_ship_reverse_map()
    equipment_reverse = _build_equipment_reverse_map()

    return {
        "ship_count": len(ship_map),
        "equipment_count": len(equipment_map),
        "ship_alias_total": len(ship_reverse),
        "equipment_alias_total": len(equipment_reverse),
        "total_mappings": len(ship_reverse) + len(equipment_reverse),
    }


def validate_alias_data() -> Dict[str, Union[str, List[str]]]:
    """验证别名数据的完整性"""
    issues = []

    try:
        # 验证舰船别名数据
        ship_map = _load_ship_alias()
        for ship_name, aliases in ship_map.items():
            if not isinstance(aliases, list):
                issues.append(f"舰船 '{ship_name}' 的别名不是列表格式")
            elif not aliases:
                issues.append(f"舰船 '{ship_name}' 没有别名")
    except Exception as e:
        issues.append(f"舰船别名数据加载失败: {e}")

    try:
        # 验证装备别名数据
        equipment_map = _load_equipment_alias()
        for equipment_name, aliases in equipment_map.items():
            if not isinstance(aliases, list):
                issues.append(f"装备 '{equipment_name}' 的别名不是列表格式")
            elif not aliases:
                issues.append(f"装备 '{equipment_name}' 没有别名")
    except Exception as e:
        issues.append(f"装备别名数据加载失败: {e}")

    return {"status": "valid" if not issues else "invalid", "issues": issues}


def find_duplicate_aliases() -> Dict[str, List[str]]:
    """查找重复的别名"""
    ship_reverse = _build_ship_reverse_map()
    equipment_reverse = _build_equipment_reverse_map()

    # 查找舰船和装备之间的重复别名
    duplicates = {}
    for alias in ship_reverse:
        if alias in equipment_reverse:
            duplicates[alias] = [
                f"舰船: {ship_reverse[alias]}",
                f"装备: {equipment_reverse[alias]}",
            ]

    return duplicates


# 兼容性别名函数（保持与原有代码的兼容性）
def get_ship_by_alias(alias: str) -> Optional[str]:
    """兼容性函数：通过别名获取舰船名称"""
    return alias_to_ship_name(alias)


def get_equipment_by_alias(alias: str) -> Optional[str]:
    """兼容性函数：通过别名获取装备名称"""
    return alias_to_equipment_name(alias)


def search_ships_by_keyword(keyword: str) -> List[str]:
    """兼容性函数：搜索舰船"""
    return search_ship_by_keyword(keyword)


# 导出的数据映射（兼容性）
def get_ship_alias_map() -> Dict[str, List[str]]:
    """获取舰船别名映射表"""
    return _load_ship_alias()


def get_equipment_alias_map() -> Dict[str, List[str]]:
    """获取装备别名映射表"""
    return _load_equipment_alias()


# 兼容性属性
SHIP_ALIAS_MAP = get_ship_alias_map()
EQUIPMENT_ALIAS_MAP = get_equipment_alias_map()


# 模块初始化
def init_alias_system():
    """初始化别名系统"""
    logger.info("初始化碧蓝航线别名系统...")
    _load_ship_alias()
    _load_equipment_alias()
    _build_ship_reverse_map()
    _build_equipment_reverse_map()
    logger.info("别名系统初始化完成")


# 自动初始化
init_alias_system()
