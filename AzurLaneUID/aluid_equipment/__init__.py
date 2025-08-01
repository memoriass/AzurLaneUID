from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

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
        # 搜索装备信息
        equipment_info = await api.search_equipment(equipment_name)

        if not equipment_info:
            await bot.send(get_error_reply("EQUIPMENT_NOT_FOUND"))
            return

        # 构建回复消息
        reply_msg = format_equipment_info(equipment_info)
        await bot.send(reply_msg)

    except Exception as e:
        logger.error(f"装备查询失败: {e}")
        await bot.send(get_error_reply("EQUIPMENT_DATA_ERROR"))


def format_equipment_info(equipment_info: dict) -> str:
    """格式化装备信息"""
    msg_parts = []

    # 基本信息
    msg_parts.append(f"⚙️ 装备名称：{equipment_info.get('name', '未知')}")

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
