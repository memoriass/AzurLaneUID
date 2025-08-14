from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..utils.error_reply import get_error_reply
from ..utils.map import alias_to_ship_name, get_ship_info
from ..utils.map.alias_map import search_ship_by_keyword
from .draw_ship_info import draw_ship_info_card

sv_ship_query = SV("碧蓝舰船查询")


@sv_ship_query.on_prefix(("舰船", "船", "角色"))
async def search_ship_info(bot: Bot, ev: Event):
    """
    查询舰船信息
    支持别名查询，如：企业/塔塔开、贝尔法斯特/贝爷、克利夫兰/克爹等
    """
    logger.info("开始执行[舰船查询]")

    # 获取舰船名称
    ship_name = ev.text.strip()
    if not ship_name:
        await bot.send(
            "❌ 请输入舰船名称\n例如：al舰船 企业\n💡 支持别名查询：贝爷、克爹、塔塔开等"
        )
        return

    try:
        # 尝试通过别名获取正式舰船名称
        actual_ship_name = alias_to_ship_name(ship_name)
        if actual_ship_name:
            logger.info(f"通过别名 '{ship_name}' 找到舰船: {actual_ship_name}")
            ship_name = actual_ship_name
        else:
            # 如果没有找到精确匹配，尝试模糊搜索
            similar_ships = search_ship_by_keyword(ship_name)
            if similar_ships:
                if len(similar_ships) == 1:
                    # 只有一个匹配结果，直接使用
                    ship_name = similar_ships[0]
                    logger.info(
                        f"通过模糊搜索 '{ev.text.strip()}' 找到舰船: {ship_name}"
                    )
                elif len(similar_ships) <= 5:
                    # 多个匹配结果，提示用户选择
                    suggestions = "、".join(similar_ships)
                    await bot.send(
                        f"❓ 找到多个相似舰船：{suggestions}\n请输入更具体的名称"
                    )
                    return
                else:
                    # 太多匹配结果，只显示前5个
                    suggestions = "、".join(similar_ships[:5])
                    await bot.send(
                        f"❓ 找到多个相似舰船：{suggestions}...\n请输入更具体的名称"
                    )
                    return

        # 生成舰船信息卡片
        result = await draw_ship_info_card(ship_name, ev)

        if isinstance(result, str):
            # 返回错误信息
            await bot.send(result)
        else:
            # 返回图片
            await bot.send(result)

    except Exception as e:
        logger.error(f"舰船查询失败: {e}")
        await bot.send(get_error_reply("SHIP_DATA_ERROR"))
