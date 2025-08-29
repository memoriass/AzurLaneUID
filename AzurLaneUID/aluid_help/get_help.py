from pathlib import Path
from typing import Dict

import aiofiles
from msgspec import json as msgjson
from PIL import Image

from gsuid_core.help.draw_new_plugin_help import get_new_help
from gsuid_core.help.model import PluginHelp

from ..version import AzurLaneUID_version

ICON = Path(__file__).parent.parent.parent / "ICON.png"
HELP_DATA = Path(__file__).parent / "help.json"
ICON_PATH = Path(__file__).parent / "icon_path"
TEXT_PATH = Path(__file__).parent / "texture2d"


async def get_help_data() -> Dict[str, PluginHelp]:
    try:
        async with aiofiles.open(HELP_DATA, "rb") as file:
            return msgjson.decode(await file.read(), type=Dict[str, PluginHelp])
    except Exception as e:
        from gsuid_core.logger import logger

        logger.error(f"加载AL帮助数据失败: {e}")
        # 返回空的帮助数据
        return {}


async def get_help():
    try:
        return await get_new_help(
            plugin_name="AzurLaneUID",
            plugin_info={f"v{AzurLaneUID_version}": ""},
            plugin_icon=Image.open(ICON),
            plugin_help=await get_help_data(),
            plugin_prefix="al",
            help_mode="light",
            banner_bg=Image.open(TEXT_PATH / "banner_bg.jpg"),
            banner_sub_text="🚢 碧蓝航线，启航！",
            help_bg=Image.open(TEXT_PATH / "bg.jpg"),
            cag_bg=Image.open(TEXT_PATH / "cag_bg.png"),
            item_bg=Image.open(TEXT_PATH / "item.png"),
            icon_path=ICON_PATH,
            footer=Image.open(TEXT_PATH / "footer.png"),
            enable_cache=True,
        )
    except Exception as e:
        from gsuid_core.logger import logger

        logger.error(f"生成AL帮助图片失败: {e}")
        return f"生成帮助图片失败: {e}"
