# 碧蓝航线WIKI基础URL
SOME_URL = "https://wiki.biligame.com/blhx"
WIKI_API_URL = "https://wiki.biligame.com/blhx/api.php"

# 图鉴页面URL
SHIP_GALLERY_URL = SOME_URL + "/舰船图鉴"
EQUIPMENT_GALLERY_URL = SOME_URL + "/装备图鉴"
AUGMENT_GALLERY_URL = SOME_URL + "/兵装图鉴"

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
