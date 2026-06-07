from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.sv import SV

from .get_equipment import get_equipment_img

sv_al_equipment = SV("AL装备")


@sv_al_equipment.on_prefix(("装备"))
async def send_al_equipment_pic(bot: Bot, ev: Event) -> None:
    msg = await get_equipment_img(ev.text.strip())
    if msg is not None:
        await bot.send(msg)
    else:
        await bot.send("未找到相关的装备信息！")
