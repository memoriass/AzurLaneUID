from gsuid_core.utils.plugins_config.gs_config import StringConfig

# 碧蓝航线WIKI基础URL
AZUR_LANE_WIKI_BASE_URL = StringConfig(
    "AzurLaneWikiBaseUrl",
    "碧蓝航线WIKI基础URL",
    "https://wiki.biligame.com/blhx",
)

# 舰船图鉴URL
SHIP_GALLERY_URL = StringConfig(
    "ShipGalleryUrl",
    "舰船图鉴URL",
    "https://wiki.biligame.com/blhx/舰船图鉴",
)

# 装备图鉴URL
EQUIPMENT_GALLERY_URL = StringConfig(
    "EquipmentGalleryUrl",
    "装备图鉴URL",
    "https://wiki.biligame.com/blhx/装备图鉴",
)

# 请求超时时间
REQUEST_TIMEOUT = StringConfig(
    "RequestTimeout",
    "请求超时时间(秒)",
    "30",
)

# 缓存过期时间
CACHE_EXPIRE_TIME = StringConfig(
    "CacheExpireTime",
    "缓存过期时间(小时)",
    "24",
)
