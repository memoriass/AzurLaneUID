# 先导入基础配置模型
from typing import Dict

# 设定一个配置文件（json）保存文件路径
from gsuid_core.data_store import get_res_path

# 然后添加到GsCore网页控制台中
from gsuid_core.utils.plugins_config.gs_config import StringConfig
from gsuid_core.utils.plugins_config.models import (
    GSC,
    GsBoolConfig,
    GsListStrConfig,
    GsStrConfig,
)

# 建立自己插件的CONFIG_DEFAULT
# 名字无所谓, 类型一定是Dict[str, GSC]，以下为示例，可以添加无数个配置
CONIFG_DEFAULT: Dict[str, GSC] = {}

CONFIG_PATH = get_res_path("AzurLaneUID") / "config.json"

# 分别传入 配置总名称（不要和其他插件重复），配置路径，以及配置模型
al_config = StringConfig("AzurLaneUID", CONFIG_PATH, CONIFG_DEFAULT)

# API相关常量
AZUR_LANE_WIKI_BASE_URL = "https://wiki.biligame.com/blhx"
SHIP_GALLERY_URL = f"{AZUR_LANE_WIKI_BASE_URL}/舰船图鉴"
EQUIPMENT_GALLERY_URL = f"{AZUR_LANE_WIKI_BASE_URL}/装备图鉴"
REQUEST_TIMEOUT = 30.0
CACHE_EXPIRE_TIME = 3600  # 缓存过期时间（秒）
