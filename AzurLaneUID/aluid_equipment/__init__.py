from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..utils.error_reply import get_error_reply
from ..utils.name_convert import alias_to_equipment_name, search_equipment_by_keyword
from .draw_equipment_info import draw_equipment_info_card

sv_equipment_query = SV("碧蓝装备查询")


@sv_equipment_query.on_prefix(("装备", "武器", "设备"))
async def search_equipment_info(bot: Bot, ev: Event):
    """
    查询装备信息
    支持别名查询，如：彩秋月、贝爷炮、克爹炮、MK6等
    """
    logger.info("开始执行[装备查询]")

    # 获取装备名称
    equipment_name = ev.text.strip()
    if not equipment_name:
        await bot.send(
            "❌ 请输入装备名称\n例如：al装备 127mm高平炮\n💡 支持别名查询：彩秋月、贝爷炮、MK6等"
        )
        return

    try:
        # 尝试通过别名获取正式装备名称
        actual_equipment_name = alias_to_equipment_name(equipment_name)
        if actual_equipment_name:
            logger.info(
                f"通过别名 '{equipment_name}' 找到装备: {actual_equipment_name}"
            )
            equipment_name = actual_equipment_name
        else:
            # 如果没有找到精确匹配，尝试模糊搜索
            similar_equipment = search_equipment_by_keyword(equipment_name)
            if similar_equipment:
                if len(similar_equipment) == 1:
                    # 只有一个匹配结果，直接使用
                    equipment_name = similar_equipment[0]
                    logger.info(
                        f"通过模糊搜索 '{ev.text.strip()}' 找到装备: {equipment_name}"
                    )
                elif len(similar_equipment) <= 5:
                    # 多个匹配结果，提示用户选择
                    suggestions = "、".join(similar_equipment)
                    await bot.send(
                        f"❓ 找到多个相似装备：{suggestions}\n请输入更具体的名称"
                    )
                    return
                else:
                    # 太多匹配结果，只显示前5个
                    suggestions = "、".join(similar_equipment[:5])
                    await bot.send(
                        f"❓ 找到多个相似装备：{suggestions}...\n请输入更具体的名称"
                    )
                    return

        # 生成装备信息卡片
        result = await draw_equipment_info_card(equipment_name, ev)

        if isinstance(result, str):
            # 返回错误信息
            await bot.send(result)
        else:
            # 返回图片
            await bot.send(result)

    except Exception as e:
        logger.error(f"装备查询失败: {e}")
        await bot.send(get_error_reply("EQUIPMENT_DATA_ERROR"))
