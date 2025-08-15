from typing import List

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event

from .get_augment import get_augment_img
from ..utils.al_config import al_config

sv_al_augment = SV('AL兵装')

augment_source: List[str] = al_config.get_config('augment_guide_source').data


@sv_al_augment.on_prefix(('兵装'))
async def send_al_augment_pic(bot: Bot, ev: Event):
    msg_list = []
    for s in augment_source:
        msg_list.append(await get_augment_img(ev.text.strip()))

    count = 0
    for msg in msg_list:
        if msg is not None:
            await bot.send(msg)
            count += 1
    else:
        if count == 0:
            await bot.send('未找到相关的兵装信息！')
