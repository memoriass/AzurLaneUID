"""
碧蓝航线API模块
提供各种查询功能的API接口
"""

from .base_api import AzurLaneBaseAPI
from .ship_api import ShipAPI
from .equipment_api import EquipmentAPI
from .augment_api import AugmentAPI
from .ranking_api import RankingAPI

# 创建API实例
ship_api = ShipAPI()
equipment_api = EquipmentAPI()
augment_api = AugmentAPI()
ranking_api = RankingAPI()

# 为了向后兼容，保留原有的api实例
class AzurLaneAPI:
    """碧蓝航线API统一接口"""
    
    def __init__(self):
        self.ship = ship_api
        self.equipment = equipment_api
        self.augment = augment_api
        self.ranking = ranking_api
    
    async def search_ship(self, ship_name: str):
        """搜索舰船信息（向后兼容）"""
        return await self.ship.search_ship(ship_name)
    
    async def search_equipment(self, equipment_name: str):
        """搜索装备信息（向后兼容）"""
        return await self.equipment.search_equipment(equipment_name)
    
    async def search_augment(self, augment_name: str):
        """搜索兵装信息"""
        return await self.augment.search_augment(augment_name)
    
    async def get_ranking(self, ranking_type: str = "overall"):
        """获取井号榜信息"""
        return await self.ranking.get_ranking(ranking_type)
    
    async def close(self):
        """关闭所有会话"""
        await self.ship.close()
        await self.equipment.close()
        await self.augment.close()
        await self.ranking.close()

# 全局API实例
api = AzurLaneAPI()

__all__ = [
    "api",
    "AzurLaneAPI",
    "ship_api",
    "equipment_api", 
    "augment_api",
    "ranking_api"
]
