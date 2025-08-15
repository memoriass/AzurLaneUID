from typing import List

from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..utils.al_config import al_config
from .get_equipment import get_equipment_img

sv_al_equipment = SV("AL装备")

equipment_source: List[str] = al_config.get_config("equipment_guide_source").data


@sv_al_equipment.on_prefix(("装备"))
async def send_al_equipment_pic(bot: Bot, ev: Event):
    msg_list = []
    for s in equipment_source:
        msg_list.append(await get_equipment_img(ev.text.strip()))

    count = 0
    for msg in msg_list:
        if msg is not None:
            await bot.send(msg)
            count += 1
    else:
        if count == 0:
            await bot.send("未找到相关的装备信息！")
