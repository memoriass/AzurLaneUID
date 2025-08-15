from typing import List

from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..utils.al_config import al_config
from .get_ship import get_ship_img

sv_al_ship = SV("AL舰船")

ship_source: List[str] = al_config.get_config("ship_guide_source").data


@sv_al_ship.on_prefix(("舰船"))
async def send_al_ship_pic(bot: Bot, ev: Event):
    msg_list = []
    for s in ship_source:
        msg_list.append(await get_ship_img(ev.text.strip()))

    count = 0
    for msg in msg_list:
        if msg is not None:
            await bot.send(msg)
            count += 1
    else:
        if count == 0:
            await bot.send("未找到相关的舰船信息！")
