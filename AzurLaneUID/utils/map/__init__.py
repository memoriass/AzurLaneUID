"""
碧蓝航线数据映射模块
按照BAUID结构实现的统一查询接口
ID范围分配：
- 10000-19999: 舰娘
- 20000-29999: 装备
- 30000-39999: 特殊兵装
"""

# 导入统一的al_map模块（参考BAUID的ba_map）
from ..al_map import (
    id_to_name,
    name_to_id,
    get_all_ships,
    get_item_type,
    get_data_stats,
    search_by_name,
    ship_id_to_name,
    ship_name_to_id,
    get_all_augments,
    get_all_equipment,
    augment_id_to_name,
    augment_name_to_id,
    equipment_id_to_name,
    equipment_name_to_id,
)

# 导入地图关卡映射
from .stage_map import (
    get_stage_info,
    is_valid_stage,
    get_stage_stats,
    stage_id_to_name,
    stage_name_to_id,
    get_all_stage_ids,
    get_chapter_stages,
    get_all_stage_names,
    search_stage_by_keyword,
    get_stages_by_difficulty,
)

# 导入别名转换功能
from ..alias.name_convert import (
    alias_to_ship_name,
    alias_to_augment_name,
    alias_to_equipment_name,
)

__all__ = [
    # 统一查询接口
    "name_to_id",
    "id_to_name",
    "get_item_type",
    "search_by_name",
    # 舰船相关
    "ship_name_to_id",
    "ship_id_to_name",
    "get_all_ships",
    # 装备相关
    "equipment_name_to_id",
    "equipment_id_to_name",
    "get_all_equipment",
    # 特殊兵装相关
    "augment_name_to_id",
    "augment_id_to_name",
    "get_all_augments",
    # 别名转换
    "alias_to_ship_name",
    "alias_to_equipment_name",
    "alias_to_augment_name",
    # 地图关卡相关
    "stage_name_to_id",
    "stage_id_to_name",
    "get_stage_info",
    "get_chapter_stages",
    "get_all_stage_names",
    "get_all_stage_ids",
    "search_stage_by_keyword",
    "get_stages_by_difficulty",
    "is_valid_stage",
    "get_stage_stats",
    # 数据统计
    "get_data_stats",
]
