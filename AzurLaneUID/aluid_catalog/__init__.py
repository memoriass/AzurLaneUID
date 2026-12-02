from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.pool import to_thread
from gsuid_core.models import Event

from ..utils.ai_access import service_access_error
from ..utils.wiki_query import ENTITY_NAMES, query_catalog

sv_catalog = SV("AL图鉴列表")


@sv_catalog.on_command('图鉴列表')
async def list_catalog(bot: Bot, ev: Event) -> None:
    error = service_access_error(ev, sv_catalog)
    if error:
        await bot.send(error)
        return
    parts = ev.text.strip().split()
    if not parts or parts[0] not in ENTITY_NAMES:
        await bot.send("用法：al图鉴列表 舰船 皇家 航母 第1页；类型可选舰船、装备、兵装、关卡。")
        return
    entity = ENTITY_NAMES[parts.pop(0)]
    page = 1
    if parts and parts[-1].startswith("第") and parts[-1].endswith("页"):
        page_text = parts.pop()[1:-1]
        if not page_text.isdecimal():
            await bot.send("页码必须为整数，例如第2页。")
            return
        page = int(page_text)
    await bot.send(await to_thread(query_catalog)(entity, " ".join(parts), page))
