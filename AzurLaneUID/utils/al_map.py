"""
碧蓝航线数据映射模块
按照BAUID结构实现的统一查询接口
ID范围分配：
- 10000-19999: 舰娘
- 20000-29999: 装备  
- 30000-39999: 特殊兵装
"""

import json
from pathlib import Path
from typing import Dict, Optional, List, Union

# 数据文件路径
DATA_PATH = Path(__file__).parent / "map" / "data"
SHIP_MAP_FILE = DATA_PATH / "ship_map.json"
EQUIPMENT_MAP_FILE = DATA_PATH / "equipment_map.json"
AUGMENT_MAP_FILE = DATA_PATH / "augment_map.json"

# 缓存数据
_ship_data: Optional[Dict[str, str]] = None
_equipment_data: Optional[Dict[str, str]] = None
_augment_data: Optional[Dict[str, str]] = None


def _load_ship_data() -> Dict[str, str]:
    """加载舰娘数据"""
    global _ship_data
    if _ship_data is not None:
        return _ship_data
    
    try:
        with open(SHIP_MAP_FILE, 'r', encoding='utf-8') as f:
            _ship_data = json.load(f)
    except Exception as e:
        print(f"❌ 加载舰娘数据失败: {e}")
        _ship_data = {}
    
    return _ship_data


def _load_equipment_data() -> Dict[str, str]:
    """加载装备数据"""
    global _equipment_data
    if _equipment_data is not None:
        return _equipment_data
    
    try:
        with open(EQUIPMENT_MAP_FILE, 'r', encoding='utf-8') as f:
            _equipment_data = json.load(f)
    except Exception as e:
        print(f"❌ 加载装备数据失败: {e}")
        _equipment_data = {}
    
    return _equipment_data


def _load_augment_data() -> Dict[str, str]:
    """加载特殊兵装数据"""
    global _augment_data
    if _augment_data is not None:
        return _augment_data
    
    try:
        with open(AUGMENT_MAP_FILE, 'r', encoding='utf-8') as f:
            _augment_data = json.load(f)
    except Exception as e:
        print(f"❌ 加载特殊兵装数据失败: {e}")
        _augment_data = {}
    
    return _augment_data


def name_to_id(name: str) -> Optional[str]:
    """
    根据名称获取ID（统一接口）
    
    Args:
        name: 舰娘/装备/兵装名称
        
    Returns:
        对应的ID，如果未找到返回None
    """
    # 检查舰娘
    ship_data = _load_ship_data()
    for ship_id, ship_name in ship_data.items():
        if ship_name == name:
            return ship_id
    
    # 检查装备
    equipment_data = _load_equipment_data()
    for equipment_id, equipment_name in equipment_data.items():
        if equipment_name == name:
            return equipment_id
    
    # 检查特殊兵装
    augment_data = _load_augment_data()
    for augment_id, augment_name in augment_data.items():
        if augment_name == name:
            return augment_id
    
    return None


def id_to_name(item_id: str) -> Optional[str]:
    """
    根据ID获取名称（统一接口）
    
    Args:
        item_id: 舰娘/装备/兵装ID
        
    Returns:
        对应的名称，如果未找到返回None
    """
    item_id_int = int(item_id)
    
    # 舰娘范围 10000-19999
    if 10000 <= item_id_int <= 19999:
        ship_data = _load_ship_data()
        return ship_data.get(item_id)
    
    # 装备范围 20000-29999
    elif 20000 <= item_id_int <= 29999:
        equipment_data = _load_equipment_data()
        return equipment_data.get(item_id)
    
    # 特殊兵装范围 30000-39999
    elif 30000 <= item_id_int <= 39999:
        augment_data = _load_augment_data()
        return augment_data.get(item_id)
    
    return None


def ship_name_to_id(ship_name: str) -> Optional[str]:
    """舰娘名称转ID"""
    ship_data = _load_ship_data()
    for ship_id, name in ship_data.items():
        if name == ship_name:
            return ship_id
    return None


def ship_id_to_name(ship_id: str) -> Optional[str]:
    """舰娘ID转名称"""
    ship_data = _load_ship_data()
    return ship_data.get(ship_id)


def equipment_name_to_id(equipment_name: str) -> Optional[str]:
    """装备名称转ID"""
    equipment_data = _load_equipment_data()
    for equipment_id, name in equipment_data.items():
        if name == equipment_name:
            return equipment_id
    return None


def equipment_id_to_name(equipment_id: str) -> Optional[str]:
    """装备ID转名称"""
    equipment_data = _load_equipment_data()
    return equipment_data.get(equipment_id)


def augment_name_to_id(augment_name: str) -> Optional[str]:
    """特殊兵装名称转ID"""
    augment_data = _load_augment_data()
    for augment_id, name in augment_data.items():
        if name == augment_name:
            return augment_id
    return None


def augment_id_to_name(augment_id: str) -> Optional[str]:
    """特殊兵装ID转名称"""
    augment_data = _load_augment_data()
    return augment_data.get(augment_id)


def get_item_type(item_id: str) -> Optional[str]:
    """
    根据ID获取物品类型
    
    Args:
        item_id: 物品ID
        
    Returns:
        物品类型 ("ship", "equipment", "augment")
    """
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
    
    return None


def search_by_name(name: str) -> List[Dict[str, str]]:
    """
    根据名称搜索所有匹配的物品
    
    Args:
        name: 搜索名称
        
    Returns:
        匹配的物品列表
    """
    results = []
    
    # 搜索舰娘
    ship_data = _load_ship_data()
    for ship_id, ship_name in ship_data.items():
        if name.lower() in ship_name.lower():
            results.append({
                "id": ship_id,
                "name": ship_name,
                "type": "ship"
            })
    
    # 搜索装备
    equipment_data = _load_equipment_data()
    for equipment_id, equipment_name in equipment_data.items():
        if name.lower() in equipment_name.lower():
            results.append({
                "id": equipment_id,
                "name": equipment_name,
                "type": "equipment"
            })
    
    # 搜索特殊兵装
    augment_data = _load_augment_data()
    for augment_id, augment_name in augment_data.items():
        if name.lower() in augment_name.lower():
            results.append({
                "id": augment_id,
                "name": augment_name,
                "type": "augment"
            })
    
    return results


def get_all_ships() -> Dict[str, str]:
    """获取所有舰娘数据"""
    return _load_ship_data()


def get_all_equipment() -> Dict[str, str]:
    """获取所有装备数据"""
    return _load_equipment_data()


def get_all_augments() -> Dict[str, str]:
    """获取所有特殊兵装数据"""
    return _load_augment_data()


def get_data_stats() -> Dict[str, int]:
    """获取数据统计信息"""
    return {
        "ships": len(_load_ship_data()),
        "equipment": len(_load_equipment_data()),
        "augments": len(_load_augment_data())
    }
