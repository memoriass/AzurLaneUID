from pathlib import Path

from gsuid_core.data_store import get_res_path

BG_PATH = Path(__file__).parent / "bg"
MAIN_PATH = get_res_path("AzurLaneUID")
SHIP_PATH = MAIN_PATH / "ship"
EQUIPMENT_PATH = MAIN_PATH / "equipment"
AUGMENT_PATH = MAIN_PATH / "augment"
STAGE_MAPS_PATH = MAIN_PATH / "stage_maps"  # 地图关卡图片资源路径
WIKI_DATA_PATH = MAIN_PATH / "wiki_data"  # aluid_wiki_data 构建出的本地数据包
ANNOUNCEMENT_PATH = MAIN_PATH / "announcement"
ANNOUNCEMENT_CONFIG_PATH = ANNOUNCEMENT_PATH / "announcement_config.json"
ANNOUNCEMENT_CACHE_PATH = ANNOUNCEMENT_PATH / "cache"
LEADERBOARD_CACHE_PATH = MAIN_PATH / "leaderboard_cache"
UID_PROFILE_PATH = MAIN_PATH / "uid_profiles"
UID_PROFILE_CACHE_PATH = UID_PROFILE_PATH / "cache"
UID_PROFILE_SOURCE_PATH = UID_PROFILE_PATH / "sources"

RESOURCE_PATH = MAIN_PATH / "resource"
MAP_PATH = WIKI_DATA_PATH / "map"  # XWUID-like 映射数据
MAP_ALIAS_PATH = MAP_PATH / "alias"
MAP_DETAIL_PATH = MAP_PATH / "detail_json"
LOCALIZATION_PATH = MAP_PATH / "i18n"
SHIP_CARD_PATH = RESOURCE_PATH / "ship_card"  # 舰船卡片缓存/资源
SHIP_COLLECTION_PATH = RESOURCE_PATH / "ship_collection"  # 舰船图鉴集合资源
SHIP_ICON_PATH = RESOURCE_PATH / "ship_icon"  # 舰船头像
EQUIPMENT_ICON_PATH = RESOURCE_PATH / "equipment_icon"  # 装备图标
AUGMENT_ICON_PATH = RESOURCE_PATH / "augment_icon"  # 兵装图标
BG_RESOURCE_PATH = RESOURCE_PATH / "bg"  # 背景图片
SKILLS_PATH = RESOURCE_PATH / "skills_icon"  # 技能图标
UI_ICONS_PATH = RESOURCE_PATH / "ui_icons"  # UI


def init_dir():
    for i in [
        MAIN_PATH,
        SHIP_PATH,  # 舰船图鉴
        EQUIPMENT_PATH,  # 装备图鉴
        AUGMENT_PATH,  # 兵装图鉴
        STAGE_MAPS_PATH,  # 地图关卡图片资源
        WIKI_DATA_PATH,  # Wiki 数据包
        ANNOUNCEMENT_PATH,  # 公告配置与缓存
        ANNOUNCEMENT_CACHE_PATH,  # 公告图片/数据缓存
        LEADERBOARD_CACHE_PATH,  # 井号榜图片缓存
        UID_PROFILE_PATH,  # UID 公开档案查询数据
        UID_PROFILE_CACHE_PATH,  # UID 公开档案缓存
        UID_PROFILE_SOURCE_PATH,  # 捕捉器本地档案输入
        MAP_PATH,  # XWUID-like 映射数据
        MAP_ALIAS_PATH,
        MAP_DETAIL_PATH,
        LOCALIZATION_PATH,
        RESOURCE_PATH,
        SHIP_CARD_PATH,  # 舰船卡片资源
        SHIP_COLLECTION_PATH,  # 舰船图鉴集合资源
        SHIP_ICON_PATH,  # 舰船头像
        EQUIPMENT_ICON_PATH,  # 装备图像
        AUGMENT_ICON_PATH,  # 兵装图标
        SKILLS_PATH,  # 技能图标
        UI_ICONS_PATH,  # UI元素
        BG_RESOURCE_PATH,  # 背景图片
    ]:
        i.mkdir(parents=True, exist_ok=True)


init_dir()
