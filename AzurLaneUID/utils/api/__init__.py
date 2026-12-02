"""
碧蓝航线API统一接口
集中管理所有API相关功能，提供统一的调用接口
"""

# 导入API常量
from pydantic import JsonValue

from gsuid_core.server import on_core_shutdown

from .api import (
    SOME_URL,
    REQUEST_TIMEOUT,
    SHIP_GALLERY_URL,
    CACHE_EXPIRE_TIME,
    AUGMENT_GALLERY_URL,
    EQUIPMENT_GALLERY_URL,
    AZUR_LANE_WIKI_BASE_URL,
)

# 导入API请求类
from .request import BaseALApi, WikiResult, WikiSourceError

# 创建全局API实例 - 统一接口
_api_client = BaseALApi()
api: BaseALApi = _api_client


# 统一的API接口函数
async def get_ship_data(name: str) -> WikiResult | int:
    """获取舰船数据 - 统一接口"""
    return await _api_client.get_wiki_ship_index(name)


async def get_equipment_data(name: str) -> WikiResult | int:
    """获取装备数据 - 统一接口"""
    return await _api_client.get_wiki_equipment_index(name)


async def get_augment_data(name: str) -> WikiResult | int:
    """获取特殊兵装数据 - 统一接口"""
    return await _api_client.get_wiki_augment_index(name)


async def search_ship(name: str) -> dict[str, JsonValue] | None:
    """搜索舰船 - 统一接口"""
    return await _api_client.search_ship(name)


async def search_equipment(name: str) -> dict[str, JsonValue] | None:
    """搜索装备 - 统一接口"""
    return await _api_client.search_equipment(name)


async def search_augment(name: str) -> dict[str, JsonValue] | None:
    """搜索特殊兵装 - 统一接口"""
    return await _api_client.search_augment(name)


@on_core_shutdown
async def close_api() -> None:
    """关闭API会话 - 统一接口"""
    return await _api_client.close()


# 导出统一接口
__all__ = [
    # API配置常量
    "AZUR_LANE_WIKI_BASE_URL",
    "SHIP_GALLERY_URL",
    "EQUIPMENT_GALLERY_URL",
    "AUGMENT_GALLERY_URL",
    "REQUEST_TIMEOUT",
    "CACHE_EXPIRE_TIME",
    "SOME_URL",  # 兼容性别名
    # API类和实例
    "BaseALApi",
    "WikiSourceError",
    "api",
    # 统一接口函数
    "get_ship_data",
    "get_equipment_data",
    "get_augment_data",
    "search_ship",
    "search_equipment",
    "search_augment",
    "close_api",
]
