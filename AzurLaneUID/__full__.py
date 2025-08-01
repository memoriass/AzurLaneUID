"""
AzurLaneUID 插件主模块
导入所有功能模块
"""

# 导入工具模块
# 导入所有功能模块
from . import aluid_equipment  # 装备查询
from . import aluid_help  # 帮助系统
from . import aluid_ship  # 舰船查询
from . import aluid_startup  # 启动初始化
from . import aluid_user  # 用户绑定
from . import utils

__all__ = [
    "aluid_help",
    "aluid_ship",
    "aluid_equipment",
    "aluid_user",
    "aluid_startup",
    "utils",
]
