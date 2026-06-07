from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event

from .get_ship import get_ship_img

sv_al_ship = SV("AL舰船")


@sv_al_ship.on_prefix(("舰船"))
async def send_al_ship_pic(bot: Bot, ev: Event) -> None:
    msg = await get_ship_img(ev.text.strip())
    if msg is not None:
        await bot.send(msg)
    else:
        await bot.send("未找到相关的舰船信息！")
