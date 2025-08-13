from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..utils.alias import alias_manager
from ..utils.api import api
from ..utils.error_reply import get_error_reply

sv_ship_query = SV("碧蓝舰船查询")


@sv_ship_query.on_prefix(("舰船", "船", "角色"))
async def search_ship_info(bot: Bot, ev: Event):
    """查询舰船信息"""
    logger.info("开始执行[舰船查询]")

    # 获取舰船名称
    ship_name = ev.text.strip()
    if not ship_name:
        await bot.send(get_error_reply("MISSING_PARAMETER"))
        return

    try:
        # 使用别名系统解析舰船名称
        resolved_name = alias_manager.resolve_ship_name(ship_name)

        if not resolved_name:
            # 如果没有找到匹配，提供建议
            suggestions = alias_manager.get_ship_suggestions(ship_name)
            if suggestions:
                suggestion_text = "、".join(suggestions[:3])
                await bot.send(
                    f"❌ 未找到舰船「{ship_name}」\n💡 你是否想查询：{suggestion_text}"
                )
            else:
                await bot.send(get_error_reply("SHIP_NOT_FOUND"))
            return

        logger.info(f"舰船名称解析: {ship_name} -> {resolved_name}")

        # 搜索舰船信息
        ship_info = await api.search_ship(resolved_name)

        if not ship_info:
            await bot.send(get_error_reply("SHIP_NOT_FOUND"))
            return

        # 构建回复消息
        reply_msg = format_ship_info(ship_info, resolved_name, ship_name)
        await bot.send(reply_msg)

    except Exception as e:
        logger.error(f"舰船查询失败: {e}")
        await bot.send(get_error_reply("SHIP_DATA_ERROR"))


def format_ship_info(ship_info: dict, resolved_name: str, original_query: str) -> str:
    """格式化舰船信息"""
    msg_parts = []

    # 基本信息
    ship_name = ship_info.get("name", resolved_name)
    msg_parts.append(f"🚢 舰船名称：{ship_name}")

    # 如果使用了别名，显示别名信息
    if original_query.lower() != resolved_name.lower():
        msg_parts.append(f"🔍 查询别名：{original_query}")

    if ship_info.get("type"):
        msg_parts.append(f"⚓ 舰船类型：{ship_info['type']}")

    if ship_info.get("rarity"):
        msg_parts.append(f"⭐ 稀有度：{ship_info['rarity']}")

    if ship_info.get("faction"):
        msg_parts.append(f"🏴 阵营：{ship_info['faction']}")

    # 属性信息
    if ship_info.get("stats"):
        msg_parts.append("\n📊 属性信息：")
        for stat_name, stat_value in ship_info["stats"].items():
            msg_parts.append(f"  {stat_name}：{stat_value}")

    # 技能信息
    if ship_info.get("skills"):
        msg_parts.append("\n🎯 技能信息：")
        for skill in ship_info["skills"]:
            msg_parts.append(f"  {skill}")

    # 描述信息
    if ship_info.get("description"):
        msg_parts.append(f"\n📝 描述：{ship_info['description']}")

    return "\n".join(msg_parts)
