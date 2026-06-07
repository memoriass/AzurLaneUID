import asyncio

from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.server import on_core_start
from gsuid_core.sv import SV

from ..utils.al_config import al_config
from ..utils.wiki_data import wiki_data
from ..utils.wiki_sync import format_sync_result, sync_wiki_data_package

sv_al_resource = SV("AL资源")


@sv_al_resource.on_fullmatch(("资源状态", "数据状态", "wiki状态", "Wiki状态"))
async def send_al_resource_status(bot: Bot, ev: Event) -> None:
    """查看 AzurLaneUID 本地 Wiki 数据包状态。"""
    await bot.send(wiki_data.format_status())


@sv_al_resource.on_fullmatch(("刷新资源", "刷新数据", "重载资源", "重载数据"))
async def reload_al_resource(bot: Bot, ev: Event) -> None:
    """重新加载本地 Wiki 数据包。"""
    ok = wiki_data.reload(force=True)
    if ok:
        await bot.send("✅ AzurLaneUID Wiki 数据包已重新加载。\n\n" + wiki_data.format_status())
    else:
        await bot.send(wiki_data.format_status())


@sv_al_resource.on_command(("同步数据", "更新数据", "下载数据包", "同步wiki", "同步Wiki"))
async def sync_al_resource(bot: Bot, ev: Event) -> None:
    """从捕捉器云端 release 同步 Wiki 数据包。"""
    raw = ev.text.strip()
    tokens = raw.split()
    force = any(token.lower() == "force" or token == "强制" for token in tokens)
    base_url = " ".join(token for token in tokens if token.lower() != "force" and token != "强制")
    result = await sync_wiki_data_package(base_url=base_url, force=force)
    await bot.send(format_sync_result(result) + "\n\n" + wiki_data.format_status())


@on_core_start
async def auto_sync_al_resource() -> None:
    if not bool(al_config.get_config("AutoSyncWikiData", False).data):
        wiki_data.reload(force=True)
        return

    async def _run() -> None:
        result = await sync_wiki_data_package()
        message = format_sync_result(result).replace(chr(10), " | ")
        if result.get("ok"):
            logger.info(f"[AzUID] {message}")
        else:
            logger.warning(f"[AzUID] {message}")

    asyncio.create_task(_run())
