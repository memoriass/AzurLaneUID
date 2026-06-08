import re

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event

from .profile import query_profile, format_profile

sv_al_uid = SV("AL UID查询", priority=10)

UID_PATTERN = re.compile(r"\d{4,12}")


def _extract_uid(text: str) -> str | None:
    matched = UID_PATTERN.search(text)
    return matched.group(0) if matched else None


@sv_al_uid.on_command(("UID", "uid", "Uid", "档案", "查询UID", "查询uid", "查询档案"), block=True)
async def send_uid_profile(bot: Bot, ev: Event) -> None:
    uid = _extract_uid(ev.text.strip())
    if not uid:
        await bot.send("请输入要查询的 UID，例如：alUID 123456789")
        return

    result = await query_profile(uid)
    if not result.get("ok"):
        logger.warning(f"[AzUID] UID 档案查询失败: {uid} {result.get('message')}")
        await bot.send(f"UID {uid} 暂无公开档案数据\n{result.get('message')}")
        return

    await bot.send(format_profile(uid, result.get("profile")))


@sv_al_uid.on_command(("刷新UID", "刷新uid", "刷新档案", "刷新UID档案", "刷新uid档案"), block=True)
async def refresh_uid_profile(bot: Bot, ev: Event) -> None:
    uid = _extract_uid(ev.text.strip())
    if not uid:
        await bot.send("请输入要刷新的 UID，例如：al刷新UID 123456789")
        return

    result = await query_profile(uid, force_refresh=True)
    if result.get("ok"):
        logger.info(f"[AzUID] UID 档案刷新成功: {uid} source={result.get('source')}")
        await bot.send(result["message"] + "\n\n" + format_profile(uid, result.get("profile")))
        return

    logger.warning(f"[AzUID] UID 档案刷新失败: {uid} {result.get('message')}")
    await bot.send(f"UID {uid} 档案刷新失败\n{result.get('message')}")
