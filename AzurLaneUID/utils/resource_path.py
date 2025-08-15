from pathlib import Path

from gsuid_core.data_store import get_res_path

BG_PATH = Path(__file__).parent / "bg"
MAIN_PATH = get_res_path("AzurLaneUID")
GUIDE_PATH = MAIN_PATH / "guide"
SHIP_PATH = MAIN_PATH / "ship"
EQUIPMENT_PATH = MAIN_PATH / "equipment"
AUGMENT_PATH = MAIN_PATH / "augment"
IMAGE_PATH = MAIN_PATH / "image"

RESOURCE_PATH = MAIN_PATH / "resource"
SHIP_ICON_PATH = RESOURCE_PATH / "ship_icon"
SHIP_CARD_PATH = RESOURCE_PATH / "ship_card"
EQUIPMENT_ICON_PATH = RESOURCE_PATH / "equipment_icon"
SHIP_COLLECTION_PATH = RESOURCE_PATH / "ship_collection"
FONT_PATH = RESOURCE_PATH / "fonts"


def init_dir():
    for i in [
        MAIN_PATH,
        GUIDE_PATH,
        SHIP_PATH,  # 舰船图鉴
        EQUIPMENT_PATH,  # 装备图鉴
        AUGMENT_PATH,  # 兵装图鉴
        IMAGE_PATH,  # 图片资源
        RESOURCE_PATH,
        SHIP_ICON_PATH,
        SHIP_CARD_PATH,
        EQUIPMENT_ICON_PATH,
        SHIP_COLLECTION_PATH,
        FONT_PATH,
    ]:
        i.mkdir(parents=True, exist_ok=True)


init_dir()
