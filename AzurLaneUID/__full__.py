"""
AzurLaneUID 插件主模块
导入所有功能模块
"""

# 导入所有功能模块
from . import aluid_announcement  # 公告推送
from . import aluid_equipment  # 装备查询
from . import aluid_help  # 帮助系统
from . import aluid_leaderboard  # 井号榜查询
from . import aluid_resource  # 资源状态
from . import aluid_ship  # 舰船查询
from . import aluid_stage  # 地图关卡查询
from . import utils  # 工具模块

# 暂时禁用有问题的模块
# from . import aluid_user  # 用户绑定 - 数据库API不兼容
# from . import aluid_startup  # 启动初始化 - SV没有on_startup方法

__all__ = [
    "aluid_announcement",
    "aluid_help",
    "aluid_ship",
    "aluid_equipment",
    "aluid_leaderboard",
    "aluid_resource",
    "aluid_stage",
    "utils",
]
