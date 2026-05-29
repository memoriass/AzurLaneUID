from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..utils.wiki_data import wiki_data

sv_al_resource = SV("AL资源")


@sv_al_resource.on_fullmatch(("资源状态", "数据状态", "wiki状态", "Wiki状态"))
async def send_al_resource_status(bot: Bot, ev: Event):
    """查看 AzurLaneUID 本地 Wiki 数据包状态。"""
    await bot.send(wiki_data.format_status())


@sv_al_resource.on_fullmatch(("刷新资源", "刷新数据", "重载资源", "重载数据"))
async def reload_al_resource(bot: Bot, ev: Event):
    """重新加载本地 Wiki 数据包。"""
    ok = wiki_data.reload(force=True)
    if ok:
        await bot.send("✅ AzurLaneUID Wiki 数据包已重新加载。\n\n" + wiki_data.format_status())
    else:
        await bot.send(wiki_data.format_status())
