"""
碧蓝航线数据映射模块
提供舰船、装备等数据的映射和查询功能
"""

from .ship_map import ship_name_to_id, ship_id_to_name, get_ship_info
from .equipment_map import equipment_name_to_id, equipment_id_to_name, get_equipment_info
from .alias_map import alias_to_ship_name, alias_to_equipment_name

__all__ = [
    'ship_name_to_id',
    'ship_id_to_name', 
    'get_ship_info',
    'equipment_name_to_id',
    'equipment_id_to_name',
    'get_equipment_info',
    'alias_to_ship_name',
    'alias_to_equipment_name',
]
