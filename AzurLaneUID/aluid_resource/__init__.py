import re

from gsuid_core.sv import SV
from gsuid_core.aps import scheduler
from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.server import on_core_start

from ..utils.al_config import al_config
from ..utils.wiki_data import wiki_data
from ..utils.wiki_sync import format_sync_result, sync_wiki_data_package

sv_al_resource = SV("AL资源")
sv_al_resource_download = SV("AL资源下载", pm=1)
_SYNC_JOB_ID = "aluid_wiki_sync"


@sv_al_resource.on_fullmatch(("资源状态", "数据状态", "wiki状态", "Wiki状态"))
async def send_al_resource_status(bot: Bot, ev: Event) -> None:
    """查看 AzurLaneUID 本地 Wiki 数据包状态。"""
    await bot.send(wiki_data.format_status())


@sv_al_resource.on_fullmatch(("刷新资源", "刷新数据", "重载资源", "重载数据"))
async def reload_al_resource(bot: Bot, ev: Event) -> None:
    """重新加载本地 Wiki 数据包。"""
    ok = wiki_data.reload(force=True)
    if ok:
        from ..utils.wiki_render import clear_renderer_cache

        clear_renderer_cache()
        await bot.send("✅ AzurLaneUID Wiki 数据包已重新加载。\n\n" + wiki_data.format_status())
    else:
        await bot.send(wiki_data.format_status())


@sv_al_resource.on_fullmatch(("检查更新", "檢查更新", "下载预览", "下載預覽"))
async def preview_al_resource(bot: Bot, ev: Event) -> None:
    """检查清单并估算下载量，不修改本地数据。"""
    await bot.send("正在检查 Wiki 更新清单和本地文件。")
    result = await sync_wiki_data_package(dry_run=True)
    await bot.send(format_sync_result(result))


@sv_al_resource_download.on_command(
    (
        "同步数据",
        "更新数据",
        "下载数据包",
        "同步wiki",
        "同步Wiki",
        "下载全部资源",
        "强制下载全部资源",
        "补充资源",
        "刷新补充资源",
    )
)
async def sync_al_resource(bot: Bot, ev: Event) -> None:
    """从捕捉器云端 release 同步 Wiki 数据包。"""
    raw = ev.text.strip()
    tokens = raw.split()
    force = "强制" in ev.command or any(token.lower() == "force" or token == "强制" for token in tokens)
    base_url = " ".join(token for token in tokens if token.lower() != "force" and token != "强制")
    await bot.send("正在同步 Wiki 资源，首次下载可能需要较长时间。")
    result = await sync_wiki_data_package(base_url=base_url, force=force)
    await bot.send(format_sync_result(result) + "\n\n" + wiki_data.format_status())


async def _sync_in_background() -> None:
    result = await sync_wiki_data_package()
    message = format_sync_result(result).replace(chr(10), " | ")
    if not result.get("ok"):
        logger.warning(f"[AzUID] {message}")
    elif result.get("updated"):
        logger.info(f"[AzUID] {message}")


@on_core_start
async def auto_sync_al_resource() -> None:
    wiki_data.reload(force=True)
    value = al_config.get_config("WikiDataSyncTime", "").data
    time = value.strip() if isinstance(value, str) else ""
    if scheduler.get_job(_SYNC_JOB_ID) is not None:
        scheduler.remove_job(_SYNC_JOB_ID)
    if time:
        match = re.fullmatch(r"(\d{1,2}):(\d{2})", time)
        if match and 0 <= int(match[1]) < 24 and 0 <= int(match[2]) < 60:
            scheduler.add_job(
                _sync_in_background,
                "cron",
                id=_SYNC_JOB_ID,
                hour=int(match[1]),
                minute=int(match[2]),
                timezone="Asia/Shanghai",
                jitter=3600,
                replace_existing=True,
            )
        else:
            logger.warning("[AzUID] WikiDataSyncTime 格式无效，未启用定时同步")
    if bool(al_config.get_config("AutoSyncWikiData", False).data):
        await _sync_in_background()
