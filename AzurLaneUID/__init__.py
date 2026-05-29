"""
AzurLaneUID 碧蓝航线插件
基于 gsuid-core 的碧蓝航线 Bot 插件
"""

from gsuid_core.sv import Plugins

__version__ = "0.1.0"
__author__ = "AzurLaneUID Contributors"
__description__ = (
    "基于gsuid-core的碧蓝航线Bot插件，支持舰船查询、装备查询、井号榜查询等功能"
)

# 注册插件并设置前缀
Plugins(
    name="AzurLaneUID",
    force_prefix=["al", "AL", "碧蓝", "蔚蓝"],
    allow_empty_prefix=False,
)

# 插件元信息
PLUGIN_INFO = {
    "name": "AzurLaneUID",
    "version": __version__,
    "author": __author__,
    "description": __description__,
    "force_prefix": ["al", "AL", "碧蓝", "蔚蓝"],
    "allow_empty_prefix": False,
}


# 导入所有子模块 - 延迟导入避免循环依赖
def load_modules():
    """延迟加载所有功能模块"""
    try:
        from . import aluid_announcement  # 公告推送
        from . import aluid_augment  # 特殊兵装查询
        from . import aluid_equipment  # 装备查询
        from . import aluid_help  # 帮助系统
        from . import aluid_leaderboard  # 井号榜查询
        from . import aluid_resource  # 资源状态
        from . import aluid_ship  # 舰船查询
        from . import aluid_stage  # 地图关卡查询

        # 暂时禁用有问题的模块
        # from . import aluid_charinfo  # 舰船信息查询 (gscore架构) - 模块不存在
        # from . import aluid_equipinfo  # 装备信息查询 (gscore架构) - 模块不存在
        # from . import aluid_user    # 用户绑定 - 数据库API不兼容

        return True
    except Exception as e:
        from gsuid_core.logger import logger

        logger.error(f"AzurLaneUID模块加载失败: {e}")
        return False


# 自动加载模块
_modules_loaded = load_modules()

__all__ = [
    "__version__",
    "__author__",
    "__description__",
    "PLUGIN_INFO",
    "load_modules",
]
