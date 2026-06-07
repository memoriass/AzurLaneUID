"""
装备数据映射模块
提供装备名称与ID的映射关系
"""

from pathlib import Path
from typing import Any, Dict, Optional

from gsuid_core.logger import logger

from ..json_loader import load_json_dict

# 数据文件路径
MAP_DATA_PATH = Path(__file__).parent / "data"
EQUIPMENT_MAP_FILE = MAP_DATA_PATH / "equipment_map.json"

# 缓存
_equipment_name_to_id_map: Optional[Dict[str, str]] = None
_equipment_id_to_name_map: Optional[Dict[str, str]] = None
_equipment_info_map: Optional[Dict[str, Dict[str, Any]]] = None


def _load_equipment_map() -> Dict[str, Any]:
    """加载装备映射数据"""
    global _equipment_name_to_id_map, _equipment_id_to_name_map, _equipment_info_map
    
    if _equipment_name_to_id_map is not None:
        return {
            'name_to_id': _equipment_name_to_id_map,
            'id_to_name': _equipment_id_to_name_map,
            'info': _equipment_info_map
        }
    
    try:
        data = load_json_dict(EQUIPMENT_MAP_FILE)
        if data:
            if "name_to_id" in data or "id_to_name" in data:
                _equipment_name_to_id_map = data.get('name_to_id', {})
                _equipment_id_to_name_map = data.get('id_to_name', {})
                _equipment_info_map = data.get('info', {})
            else:
                _equipment_id_to_name_map = {str(k): str(v) for k, v in data.items()}
                _equipment_name_to_id_map = {v: k for k, v in _equipment_id_to_name_map.items()}
                _equipment_info_map = {}
            
            logger.info(f"成功加载装备映射数据: {len(_equipment_name_to_id_map)} 条")
        else:
            logger.warning(f"装备映射数据不存在: {EQUIPMENT_MAP_FILE}")
            _equipment_name_to_id_map = {}
            _equipment_id_to_name_map = {}
            _equipment_info_map = {}
            
    except Exception as e:
        logger.error(f"加载装备映射数据失败: {e}")
        _equipment_name_to_id_map = {}
        _equipment_id_to_name_map = {}
        _equipment_info_map = {}
    
    return {
        'name_to_id': _equipment_name_to_id_map,
        'id_to_name': _equipment_id_to_name_map,
        'info': _equipment_info_map
    }


def equipment_name_to_id(equipment_name: str) -> Optional[str]:
    """
    根据装备名称获取ID
    
    Args:
        equipment_name: 装备名称
        
    Returns:
        装备ID，如果找不到则返回None
    """
    if not equipment_name:
        return None
    
    equipment_map = _load_equipment_map()
    return equipment_map['name_to_id'].get(equipment_name)


def equipment_id_to_name(equipment_id: str) -> Optional[str]:
    """
    根据装备ID获取名称
    
    Args:
        equipment_id: 装备ID
        
    Returns:
        装备名称，如果找不到则返回None
    """
    if not equipment_id:
        return None
    
    equipment_map = _load_equipment_map()
    return equipment_map['id_to_name'].get(equipment_id)


def get_equipment_info(equipment_name: str) -> Optional[Dict[str, Any]]:
    """
    获取装备详细信息
    
    Args:
        equipment_name: 装备名称
        
    Returns:
        装备信息字典，如果找不到则返回None
    """
    if not equipment_name:
        return None
    
    equipment_map = _load_equipment_map()
    return equipment_map['info'].get(equipment_name)


def get_all_equipment_names() -> list[str]:
    """获取所有装备名称"""
    equipment_map = _load_equipment_map()
    return list(equipment_map['name_to_id'].keys())


def get_all_equipment_ids() -> list[str]:
    """获取所有装备ID"""
    equipment_map = _load_equipment_map()
    return list(equipment_map['id_to_name'].keys())


def reload_equipment_map():
    """重新加载装备映射数据"""
    global _equipment_name_to_id_map, _equipment_id_to_name_map, _equipment_info_map
    _equipment_name_to_id_map = None
    _equipment_id_to_name_map = None
    _equipment_info_map = None
    _load_equipment_map()
    logger.info("装备映射数据已重新加载")
