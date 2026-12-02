from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.pool import to_thread
from gsuid_core.models import Event

from ..aluid_ship import sv_al_ship
from ..aluid_stage import al_stage_sv
from ..aluid_augment import sv_al_augment
from ..aluid_equipment import sv_al_equipment
from ..utils.ai_access import service_access_error
from ..utils.wiki_query import (
    ENTITY_NAMES,
    query_entry,
    query_aliases,
    query_recommendation_users,
    query_ship_recommendations,
)

sv_query = SV("AL资料查询")
ENTITY_SERVICES = {
    "ships": sv_al_ship,
    "equipments": sv_al_equipment,
    "augments": sv_al_augment,
    "stages": al_stage_sv,
}


@sv_query.on_command("资料")
async def get_record_text(bot: Bot, ev: Event) -> None:
    parts = ev.text.strip().split(maxsplit=1)
    if len(parts) != 2 or parts[0] not in ENTITY_NAMES:
        await bot.send("用法：al资料 舰船 企业；类型可选舰船、装备、兵装、关卡。")
        return
    entity = ENTITY_NAMES[parts[0]]
    error = service_access_error(ev, sv_query) or service_access_error(ev, ENTITY_SERVICES[entity])
    await bot.send(error or await to_thread(query_entry)(entity, parts[1]))


@sv_query.on_command('别名')
async def get_record_aliases(bot: Bot, ev: Event) -> None:
    error = service_access_error(ev, sv_query)
    if error:
        await bot.send(error)
        return
    parts = ev.text.strip().split(maxsplit=1)
    if len(parts) != 2 or parts[0] not in ENTITY_NAMES:
        await bot.send("用法：al别名 舰船 企业；类型可选舰船、装备、兵装、关卡。")
        return
    entity = ENTITY_NAMES[parts[0]]
    error = service_access_error(ev, ENTITY_SERVICES[entity])
    await bot.send(error or await to_thread(query_aliases)(entity, parts[1]))


@sv_query.on_command("配装")
async def get_loadout_text(bot: Bot, ev: Event) -> None:
    error = service_access_error(ev, sv_query) or service_access_error(ev, sv_al_ship)
    if error:
        await bot.send(error)
        return
    parts = ev.text.strip().split()
    slot = 0
    if parts and parts[-1].startswith("第") and parts[-1].endswith("槽"):
        value = parts.pop()[1:-1]
        if not value.isdecimal() or int(value) < 1:
            await bot.send("槽位必须为正整数，例如第2槽。")
            return
        slot = int(value)
    if not parts:
        await bot.send("用法：al配装 贝爷；al配装 贝爷 第2槽。摘要列出各槽首组，指定槽位展开全部候选。")
        return
    await bot.send(await to_thread(query_ship_recommendations)(" ".join(parts), slot, 0 if slot else 1))


@sv_query.on_command("推荐舰船")
async def get_recommendation_users_text(bot: Bot, ev: Event) -> None:
    parts = ev.text.strip().split()
    if len(parts) < 2 or parts[0] not in {"装备", "兵装"}:
        await bot.send("用法：al推荐舰船 装备 Mk7 第1页。按来源组排序，每页 5 艘。")
        return
    entity = ENTITY_NAMES[parts.pop(0)]
    for service in (sv_query, ENTITY_SERVICES[entity], sv_al_ship):
        error = service_access_error(ev, service)
        if error:
            await bot.send(error)
            return
    page = 1
    if parts and parts[-1].startswith("第") and parts[-1].endswith("页"):
        value = parts.pop()[1:-1]
        if not value.isdecimal() or int(value) < 1:
            await bot.send("页码必须为正整数，例如第2页。")
            return
        page = int(value)
    await bot.send(await to_thread(query_recommendation_users)(entity, " ".join(parts), page, 5))
