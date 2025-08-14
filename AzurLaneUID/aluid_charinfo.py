"""
碧蓝航线舰船信息查询模块
参考WutheringWavesUID/wutheringwaves_charinfo和BlueArchiveUID/bauid_guide
符合gscore架构的查询实现
"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.logger import logger
from gsuid_core.utils.message import send_diff_msg

from .utils.map import alias_to_ship_name, get_ship_info
from .utils.map.alias_map import search_ship_by_keyword
from .utils.error_reply import get_error_reply
from .aluid_ship.draw_ship_info import draw_ship_info_card

# 创建服务
sv_al_charinfo = SV("碧蓝舰船信息")


@sv_al_charinfo.on_fullmatch(("碧蓝舰船帮助", "al舰船帮助"))
async def send_ship_help(bot: Bot, ev: Event):
    """发送舰船查询帮助"""
    help_msg = """
🚢 碧蓝航线舰船查询帮助

📋 查询指令:
• al舰船 [舰船名称/别名]
• 碧蓝舰船 [舰船名称/别名]

🔍 支持的查询方式:
• 正式名称: al舰船 贝尔法斯特
• 常用别名: al舰船 贝爷
• 昵称查询: al舰船 克爹
• 模糊搜索: al舰船 企

💡 热门别名示例:
• 贝爷 → 贝尔法斯特
• 克爹 → 克利夫兰  
• 塔塔开 → 企业
• 波斯猫 → 俾斯麦
• 小加加 → 萨拉托加
• 金坷垃 → 圣地亚哥
• 举高高 → 埃尔德里奇
• 妹妹 → 独角兽
• poi → 夕立

📊 查询结果包含:
• 舰船基本信息
• 稀有度和类型
• 阵营归属
• 详细属性
• 技能介绍

❓ 如果查询失败，请检查舰船名称是否正确
"""
    await bot.send(help_msg)


@sv_al_charinfo.on_prefix(("al舰船", "碧蓝舰船", "蔚蓝舰船"))
async def send_ship_info(bot: Bot, ev: Event):
    """
    查询舰船信息
    
    Args:
        bot: Bot实例
        ev: Event事件
    """
    # 获取查询参数
    ship_name = ev.text.strip()
    
    if not ship_name:
        await bot.send("请输入要查询的舰船名称！\n例如: al舰船 贝尔法斯特")
        return
    
    logger.info(f"用户 {ev.user_id} 查询舰船: {ship_name}")
    
    try:
        # 第一步：通过别名获取正式舰船名称
        actual_ship_name = alias_to_ship_name(ship_name)
        
        if actual_ship_name:
            logger.info(f"通过别名 '{ship_name}' 找到舰船: {actual_ship_name}")
            ship_name = actual_ship_name
        else:
            # 如果没有找到精确匹配，尝试模糊搜索
            similar_ships = search_ship_by_keyword(ship_name)
            
            if not similar_ships:
                error_msg = get_error_reply(
                    f"未找到舰船 '{ship_name}'",
                    "请检查舰船名称是否正确，或使用 'al舰船帮助' 查看支持的别名"
                )
                await bot.send(error_msg)
                return
            elif len(similar_ships) == 1:
                # 只有一个匹配结果，直接使用
                ship_name = similar_ships[0]
                logger.info(f"通过模糊搜索找到舰船: {ship_name}")
            else:
                # 多个匹配结果，让用户选择
                ship_list = "\n".join([f"• {ship}" for ship in similar_ships[:10]])
                await bot.send(
                    f"找到多个相似的舰船，请选择具体的舰船名称：\n{ship_list}"
                )
                return
        
        # 第二步：获取舰船详细信息
        ship_info = get_ship_info(ship_name)
        
        if not ship_info:
            logger.warning(f"舰船 '{ship_name}' 的详细信息不存在")
            # 即使没有详细信息，也尝试生成基础信息卡片
        
        # 第三步：生成舰船信息卡片
        logger.info(f"开始生成舰船 '{ship_name}' 的信息卡片")
        
        img_data = await draw_ship_info_card(ship_name, ship_info)
        
        if img_data:
            await send_diff_msg(
                bot,
                [img_data],
                f"舰船 {ship_name} 的详细信息"
            )
            logger.info(f"成功发送舰船 '{ship_name}' 的信息卡片")
        else:
            error_msg = get_error_reply(
                f"生成舰船 '{ship_name}' 信息卡片失败",
                "请稍后重试或联系管理员"
            )
            await bot.send(error_msg)
            logger.error(f"生成舰船 '{ship_name}' 信息卡片失败")
            
    except Exception as e:
        logger.error(f"查询舰船 '{ship_name}' 时发生错误: {e}")
        error_msg = get_error_reply(
            f"查询舰船 '{ship_name}' 时发生错误",
            "请稍后重试或联系管理员"
        )
        await bot.send(error_msg)


@sv_al_charinfo.on_prefix(("al舰船搜索", "碧蓝舰船搜索"))
async def search_ships(bot: Bot, ev: Event):
    """
    搜索舰船
    
    Args:
        bot: Bot实例
        ev: Event事件
    """
    keyword = ev.text.strip()
    
    if not keyword:
        await bot.send("请输入搜索关键词！\n例如: al舰船搜索 企")
        return
    
    logger.info(f"用户 {ev.user_id} 搜索舰船关键词: {keyword}")
    
    try:
        # 搜索匹配的舰船
        matching_ships = search_ship_by_keyword(keyword)
        
        if not matching_ships:
            await bot.send(f"未找到包含关键词 '{keyword}' 的舰船")
            return
        
        # 限制显示数量
        max_results = 20
        if len(matching_ships) > max_results:
            ship_list = "\n".join([f"• {ship}" for ship in matching_ships[:max_results]])
            ship_list += f"\n... 还有 {len(matching_ships) - max_results} 个结果"
        else:
            ship_list = "\n".join([f"• {ship}" for ship in matching_ships])
        
        result_msg = f"🔍 搜索关键词 '{keyword}' 的结果 ({len(matching_ships)} 个):\n\n{ship_list}\n\n💡 使用 'al舰船 [舰船名称]' 查看详细信息"
        
        await bot.send(result_msg)
        logger.info(f"搜索关键词 '{keyword}' 返回 {len(matching_ships)} 个结果")
        
    except Exception as e:
        logger.error(f"搜索舰船关键词 '{keyword}' 时发生错误: {e}")
        await bot.send(f"搜索时发生错误: {e}")


@sv_al_charinfo.on_fullmatch(("al舰船列表", "碧蓝舰船列表"))
async def send_ship_list(bot: Bot, ev: Event):
    """发送舰船列表"""
    try:
        from .utils.map.ship_map import get_all_ship_names
        
        all_ships = get_all_ship_names()
        
        if not all_ships:
            await bot.send("暂无舰船数据")
            return
        
        # 分页显示
        page_size = 30
        total_pages = (len(all_ships) + page_size - 1) // page_size
        
        # 显示第一页
        first_page_ships = all_ships[:page_size]
        ship_list = "\n".join([f"• {ship}" for ship in first_page_ships])
        
        msg = f"🚢 碧蓝航线舰船列表 (第1/{total_pages}页)\n\n{ship_list}"
        
        if total_pages > 1:
            msg += f"\n\n💡 共 {len(all_ships)} 个舰船，使用搜索功能查找特定舰船"
        
        await bot.send(msg)
        
    except Exception as e:
        logger.error(f"获取舰船列表时发生错误: {e}")
        await bot.send(f"获取舰船列表失败: {e}")


# 兼容性别名
sv_ship_query = sv_al_charinfo
