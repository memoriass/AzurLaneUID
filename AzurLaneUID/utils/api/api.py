# ==================== API 配置常量 ====================
# 碧蓝航线WIKI基础URL
AZUR_LANE_WIKI_BASE_URL = "https://wiki.biligame.com/blhx"
SOME_URL = AZUR_LANE_WIKI_BASE_URL  # 兼容性别名
WIKI_API_URL = AZUR_LANE_WIKI_BASE_URL + "/api.php"

# 图鉴页面URL
SHIP_GALLERY_URL = AZUR_LANE_WIKI_BASE_URL + "/舰船图鉴"
EQUIPMENT_GALLERY_URL = AZUR_LANE_WIKI_BASE_URL + "/装备图鉴"
AUGMENT_GALLERY_URL = AZUR_LANE_WIKI_BASE_URL + "/兵装图鉴"

# 请求配置
REQUEST_TIMEOUT = 30  # API请求的超时时间（秒）
CACHE_EXPIRE_TIME = 3600  # 数据缓存的过期时间（秒）

# 搜索API
WIKI_SEARCH_API = WIKI_API_URL + "?action=opensearch&format=json&search={}&limit=10"

# 页面内容API
WIKI_PAGE_API = WIKI_API_URL + "?action=parse&format=json&page={}&prop=text|images"

# 图片信息API
WIKI_IMAGE_API = (
    WIKI_API_URL + "?action=query&format=json&prop=imageinfo&iiprop=url&titles={}"
)

# 分类页面API
WIKI_CATEGORY_API = (
    WIKI_API_URL
    + "?action=query&format=json&list=categorymembers&cmtitle=Category:{}&cmlimit=500"
)

# 舰船相关API
SHIP_SEARCH_API = WIKI_SEARCH_API
SHIP_PAGE_API = WIKI_PAGE_API
SHIP_IMAGE_API = WIKI_IMAGE_API

# 装备相关API
EQUIPMENT_SEARCH_API = WIKI_SEARCH_API
EQUIPMENT_PAGE_API = WIKI_PAGE_API
EQUIPMENT_IMAGE_API = WIKI_IMAGE_API

# 兵装相关API
AUGMENT_SEARCH_API = WIKI_SEARCH_API
AUGMENT_PAGE_API = WIKI_PAGE_API
AUGMENT_IMAGE_API = WIKI_IMAGE_API
