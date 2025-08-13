from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..utils.alias import alias_manager
from ..utils.api import api
from ..utils.error_reply import get_error_reply

sv_equipment_query = SV("碧蓝装备查询")


@sv_equipment_query.on_prefix(("装备", "武器", "设备"))
async def search_equipment_info(bot: Bot, ev: Event):
    """查询装备信息"""
    logger.info("开始执行[装备查询]")

    # 获取装备名称
    equipment_name = ev.text.strip()
    if not equipment_name:
        await bot.send(get_error_reply("MISSING_PARAMETER"))
        return

    try:
        # 使用别名系统解析装备名称
        resolved_name = alias_manager.resolve_equipment_name(equipment_name)

        if not resolved_name:
            # 如果没有找到匹配，提供建议
            suggestions = alias_manager.get_equipment_suggestions(equipment_name)
            if suggestions:
                suggestion_text = "、".join(suggestions[:3])
                await bot.send(
                    f"❌ 未找到装备「{equipment_name}」\n💡 你是否想查询：{suggestion_text}"
                )
            else:
                await bot.send(get_error_reply("EQUIPMENT_NOT_FOUND"))
            return

        logger.info(f"装备名称解析: {equipment_name} -> {resolved_name}")

        # 搜索装备信息
        equipment_info = await api.search_equipment(resolved_name)

        if not equipment_info:
            await bot.send(get_error_reply("EQUIPMENT_NOT_FOUND"))
            return

        # 构建回复消息
        reply_msg = format_equipment_info(equipment_info, resolved_name, equipment_name)
        await bot.send(reply_msg)

    except Exception as e:
        logger.error(f"装备查询失败: {e}")
        await bot.send(get_error_reply("EQUIPMENT_DATA_ERROR"))


def format_equipment_info(
    equipment_info: dict, resolved_name: str, original_query: str
) -> str:
    """格式化装备信息"""
    msg_parts = []

    # 基本信息
    equipment_name = equipment_info.get("name", resolved_name)
    msg_parts.append(f"⚙️ 装备名称：{equipment_name}")

    # 如果使用了别名，显示别名信息
    if original_query.lower() != resolved_name.lower():
        msg_parts.append(f"🔍 查询别名：{original_query}")

    if equipment_info.get("type"):
        msg_parts.append(f"🔧 装备类型：{equipment_info['type']}")

    if equipment_info.get("rarity"):
        msg_parts.append(f"⭐ 稀有度：{equipment_info['rarity']}")

    # 属性信息
    if equipment_info.get("stats"):
        msg_parts.append("\n📊 属性信息：")
        for stat_name, stat_value in equipment_info["stats"].items():
            msg_parts.append(f"  {stat_name}：{stat_value}")

    # 描述信息
    if equipment_info.get("description"):
        msg_parts.append(f"\n📝 描述：{equipment_info['description']}")

    return "\n".join(msg_parts)
