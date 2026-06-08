"""
井号榜查询模块
处理碧蓝航线井号榜相关查询
支持图片缓存和别名系统
"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event

from .config import ALIAS_MAPPING, resolve_alias, get_ranking_list
from .service import query_ranking

# 注册井号榜查询服务
sv_ranking_query = SV("碧蓝井号榜查询")

# 模块信息
MODULE_INFO = {
    "name": "井号榜查询",
    "description": "查询碧蓝航线井号榜推荐榜单",
    "version": "1.0.0",
    "commands": [
        "井号榜 - 显示所有可用榜单",
        "井号榜 [榜单名称] - 查询指定榜单",
        "井号[类型]榜 - 快速查询榜单",
    ],
}

logger.info(f"井号榜查询模块已加载 - {MODULE_INFO['description']}")


# 井号榜查询处理器
@sv_ranking_query.on_fullmatch(("井号榜", "排行榜", "榜单"))
async def get_ranking_list_handler(bot: Bot, ev: Event):
    """显示井号榜列表"""
    logger.info("显示井号榜列表")
    await bot.send(get_ranking_list())


@sv_ranking_query.on_prefix(("井号榜",))
async def get_ranking_info(bot: Bot, ev: Event):
    """查询井号榜信息"""
    logger.info("开始执行[井号榜查询]")

    # 解析查询参数
    query = ev.text.strip()

    # 如果没有指定榜单，显示可用榜单列表
    if not query:
        await bot.send(get_ranking_list())
        return

    # 解析别名
    ranking_name = resolve_alias(query)
    if not ranking_name:
        await bot.send(f"❌ 未找到榜单: {query}\n\n💡 使用 al井号榜 查看可用榜单")
        return

    # 查询榜单
    await query_ranking(bot, ranking_name)


# 直接别名处理器 - 处理 al井号[类型]榜 格式
@sv_ranking_query.on_fullmatch(tuple(ALIAS_MAPPING.keys()))
async def get_ranking_by_alias(bot: Bot, ev: Event):
    """通过别名查询井号榜"""
    logger.info(f"井号榜别名查询被触发: {ev.command}")

    # 解析别名
    ranking_name = ALIAS_MAPPING.get(ev.command)
    if ranking_name:
        await query_ranking(bot, ranking_name)
    else:
        await bot.send(f"❌ 未找到榜单别名: {ev.command}")

    # 阻止事件继续传播
    return True
