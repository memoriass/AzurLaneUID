from PIL import Image

from gsuid_core.sv import SV, get_plugin_available_prefix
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


@sv_al_help.on_fullmatch(("设置", "設定", "设置帮助"))
async def show_settings_help(bot: Bot, ev: Event) -> None:
    prefix = get_plugin_available_prefix("core_command")
    await bot.send(
        "AzurLaneUID 插件设置\n"
        "管理员可在 GsCore 网页控制台打开「插件配置」，选择 AzurLaneUID。\n"
        "主设置包含 Wiki 同步、图鉴渲染和井号榜图片缓存。公告组可选择来源、账号和过滤词。\n"
        f"主人可发送「{prefix}查看配置 AzurLaneUID」查看当前值。"
    )


with Image.open(ICON) as avatar:
    register_help("AzurLaneUID", "al帮助", avatar.convert("RGBA"))
