"""
AzurLaneUID 工具模块
提供API接口、配置管理、错误处理等工具函数
"""

# 导入别名转换通用接口
# 导入API统一接口和配置常量（从API模块统一管理）
from .api import (
    REQUEST_TIMEOUT,
    SHIP_GALLERY_URL,
    CACHE_EXPIRE_TIME,
    EQUIPMENT_GALLERY_URL,
    AZUR_LANE_WIKI_BASE_URL,
    BaseALApi,
    api,
    close_api,
    search_ship,
    get_ship_data,
    search_augment,
    get_augment_data,
    search_equipment,
    get_equipment_data,
)

# 导入地图关卡接口
from .map import (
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
from .alias import (
    is_alias,
    alias_to_name,
    convert_alias,
    convert_aliases,
    alias_to_ship_name,
    alias_to_stage_name,
    alias_to_augment_name,
    alias_to_equipment_name,
)

# 导入错误处理
from .error_reply import get_error_reply

__all__ = [
    # 配置项
    "AZUR_LANE_WIKI_BASE_URL",
    "SHIP_GALLERY_URL",
    "EQUIPMENT_GALLERY_URL",
    "REQUEST_TIMEOUT",
    "CACHE_EXPIRE_TIME",
    # API统一接口
    "BaseALApi",
    "api",
    "get_ship_data",
    "get_equipment_data",
    "get_augment_data",
    "search_ship",
    "search_equipment",
    "search_augment",
    "close_api",
    # 别名转换通用接口
    "alias_to_ship_name",
    "alias_to_equipment_name",
    "alias_to_augment_name",
    "alias_to_stage_name",
    "alias_to_name",
    "convert_alias",
    "convert_aliases",
    "is_alias",
    # 地图关卡接口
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
    # 错误处理
    "get_error_reply",
]
