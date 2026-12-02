from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event

from .get_augment import get_augment_img

sv_al_augment = SV("AL兵装")


@sv_al_augment.on_prefix(("兵装", "兵裝"))
async def send_al_augment_pic(bot: Bot, ev: Event) -> None:
    msg = await get_augment_img(ev.text.strip())
    if msg is not None:
        await bot.send(msg)
    else:
        await bot.send("未找到相关的兵装信息！")
