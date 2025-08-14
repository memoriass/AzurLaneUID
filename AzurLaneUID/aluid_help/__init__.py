from PIL import Image

from gsuid_core.bot import Bot
from gsuid_core.help.utils import register_help
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from .get_help import get_help

sv_al_help = SV("碧蓝帮助")


@sv_al_help.on_fullmatch(("帮助", "碧蓝帮助", "al帮助"))
async def send_help_img(bot: Bot, ev: Event):
    """发送帮助信息"""
    logger.info("开始执行[碧蓝帮助]")

    try:
        help_msg = await get_help()
        await bot.send(help_msg)
    except Exception as e:
        logger.error(f"获取帮助信息失败: {e}")
        await bot.send("获取帮助信息失败，请稍后重试")


# 注册帮助信息
try:
    # 这里可以添加一个图标，如果没有图标文件就跳过
    register_help("AzurLaneUID", "al帮助", None)
except Exception:
    pass
