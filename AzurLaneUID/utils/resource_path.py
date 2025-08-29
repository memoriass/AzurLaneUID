from pathlib import Path

from gsuid_core.data_store import get_res_path

BG_PATH = Path(__file__).parent / "bg"
MAIN_PATH = get_res_path("AzurLaneUID")
SHIP_PATH = MAIN_PATH / "ship"
EQUIPMENT_PATH = MAIN_PATH / "equipment"
AUGMENT_PATH = MAIN_PATH / "augment"
STAGE_MAPS_PATH = MAIN_PATH / "stage_maps"  # 地图关卡图片资源路径

RESOURCE_PATH = MAIN_PATH / "resource"
SHIP_ICON_PATH = RESOURCE_PATH / "ship_icon"
EQUIPMENT_ICON_PATH = RESOURCE_PATH / "equipment_icon"
SHIP_COLLECTION_PATH = RESOURCE_PATH / "ship_collection"
SKILLS_PATH = RESOURCE_PATH / "skills"  # 技能图标
UI_PATH = RESOURCE_PATH / "ui"  # UI


def init_dir():
    for i in [
        MAIN_PATH,
        SHIP_PATH,  # 舰船图鉴
        EQUIPMENT_PATH,  # 装备图鉴
        AUGMENT_PATH,  # 兵装图鉴
        STAGE_MAPS_PATH,  # 地图关卡图片资源
        RESOURCE_PATH,
        SHIP_ICON_PATH,  # 舰船头像
        EQUIPMENT_ICON_PATH,  # 装备图像
        SKILLS_PATH,  # 技能图标
        SHIP_COLLECTION_PATH,  # 舰船合集
        UI_PATH,  # UI元素
    ]:
        i.mkdir(parents=True, exist_ok=True)


init_dir()
