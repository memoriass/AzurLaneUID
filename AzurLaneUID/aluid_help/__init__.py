from PIL import Image

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.help.utils import register_help

from .get_help import ICON, get_help

sv_al_help = SV("AL帮助")


@sv_al_help.on_fullmatch(("帮助", "幫助", "碧蓝航线帮助", "碧藍航線幫助"))
async def send_help_img(bot: Bot, ev: Event) -> None:
    logger.info("开始执行[al帮助]")
    im = await get_help()
    await bot.send(im)


with Image.open(ICON) as avatar:
    register_help("AzurLaneUID", "al帮助", avatar.convert("RGBA"))
