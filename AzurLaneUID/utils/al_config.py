from pathlib import Path
from typing import Dict

from gsuid_core.data_store import get_res_path
from gsuid_core.utils.plugins_config.gs_config import StringConfig
from gsuid_core.utils.plugins_config.models import GSC, GsStrConfig

# 配置字典
AL_CONFIG: Dict[str, GSC] = {
    "AzurLaneWikiBaseUrl": GsStrConfig(
        "碧蓝航线WIKI基础URL",
        "碧蓝航线WIKI基础URL",
        "https://wiki.biligame.com/blhx",
    ),
    "ShipGalleryUrl": GsStrConfig(
        "舰船图鉴URL",
        "舰船图鉴URL",
        "https://wiki.biligame.com/blhx/舰船图鉴",
    ),
    "EquipmentGalleryUrl": GsStrConfig(
        "装备图鉴URL",
        "装备图鉴URL",
        "https://wiki.biligame.com/blhx/装备图鉴",
    ),
    "RequestTimeout": GsStrConfig(
        "请求超时时间(秒)",
        "请求超时时间(秒)",
        "30",
    ),
    "CacheExpireTime": GsStrConfig(
        "缓存过期时间(小时)",
        "缓存过期时间(小时)",
        "24",
    ),
}

# 创建配置管理器
config_path = get_res_path() / "AzurLaneUID" / "al_config.json"
# 确保目录存在
config_path.parent.mkdir(parents=True, exist_ok=True)

al_config = StringConfig(
    "AzurLaneUID",
    config_path,
    AL_CONFIG,
)
