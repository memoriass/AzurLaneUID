from gsuid_core.utils.download_resource.download_core import download_all_file

from .resource_path import EQUIPMENT_ICON_PATH, SHIP_COLLECTION_PATH, SHIP_ICON_PATH


async def download_al_resource():
    """
    下载碧蓝航线资源文件
    """
    await download_all_file(
        "AzurLaneUID",
        {
            "resource/ship_icon": SHIP_ICON_PATH,
            "resource/equipment_icon": EQUIPMENT_ICON_PATH,
            "resource/ship_collection": SHIP_COLLECTION_PATH,
        },
    )
