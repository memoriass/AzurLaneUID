"""
碧蓝航线装备信息查询模块
参考WutheringWavesUID和BlueArchiveUID的架构
符合gscore架构的装备查询实现
"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.logger import logger
from gsuid_core.utils.message import send_diff_msg

from .utils.map import alias_to_equipment_name, get_equipment_info
from .utils.map.alias_map import search_equipment_by_keyword
from .utils.error_reply import get_error_reply
from .aluid_equipment.draw_equipment_info import draw_equipment_info_card

# 创建服务
sv_al_equipinfo = SV("碧蓝装备信息")


@sv_al_equipinfo.on_fullmatch(("碧蓝装备帮助", "al装备帮助"))
async def send_equipment_help(bot: Bot, ev: Event):
    """发送装备查询帮助"""
    help_msg = """
⚙️ 碧蓝航线装备查询帮助

📋 查询指令:
• al装备 [装备名称/别名]
• 碧蓝装备 [装备名称/别名]

🔍 支持的查询方式:
• 正式名称: al装备 双联100mm98式高射炮改T0
• 常用别名: al装备 彩秋月
• 简化名称: al装备 金高平
• 模糊搜索: al装备 127

💡 热门别名示例:
• 彩秋月 → 双联100mm98式高射炮改T0
• 贝爷炮 → 155mm三连装炮T3
• 克爹炮 → 双联装TbtsKC36式150mm主炮T3
• MK6 → 三联装406mm主炮Mk6T3
• MK7 → 三联装406mm主炮Mk7T0
• 大和炮 → 460mm三连装炮T0
• 俾斯麦炮 → 双联380mmSKC主炮T3
• 彩雷 → 五联装533mm磁性鱼雷T3
• 地狱猫 → 赫尔卡特战斗机T3
• 苍蝇拍 → FuMO 25T0

📊 查询结果包含:
• 装备基本信息
• 稀有度和类型
• 属性数据
• 适用舰种
• 获取方式

❓ 如果查询失败，请检查装备名称是否正确
"""
    await bot.send(help_msg)


@sv_al_equipinfo.on_prefix(("al装备", "碧蓝装备", "蔚蓝装备"))
async def send_equipment_info(bot: Bot, ev: Event):
    """
    查询装备信息
    
    Args:
        bot: Bot实例
        ev: Event事件
    """
    # 获取查询参数
    equipment_name = ev.text.strip()
    
    if not equipment_name:
        await bot.send("请输入要查询的装备名称！\n例如: al装备 彩秋月")
        return
    
    logger.info(f"用户 {ev.user_id} 查询装备: {equipment_name}")
    
    try:
        # 第一步：通过别名获取正式装备名称
        actual_equipment_name = alias_to_equipment_name(equipment_name)
        
        if actual_equipment_name:
            logger.info(f"通过别名 '{equipment_name}' 找到装备: {actual_equipment_name}")
            equipment_name = actual_equipment_name
        else:
            # 如果没有找到精确匹配，尝试模糊搜索
            similar_equipment = search_equipment_by_keyword(equipment_name)
            
            if not similar_equipment:
                error_msg = get_error_reply(
                    f"未找到装备 '{equipment_name}'",
                    "请检查装备名称是否正确，或使用 'al装备帮助' 查看支持的别名"
                )
                await bot.send(error_msg)
                return
            elif len(similar_equipment) == 1:
                # 只有一个匹配结果，直接使用
                equipment_name = similar_equipment[0]
                logger.info(f"通过模糊搜索找到装备: {equipment_name}")
            else:
                # 多个匹配结果，让用户选择
                equipment_list = "\n".join([f"• {equip}" for equip in similar_equipment[:10]])
                await bot.send(
                    f"找到多个相似的装备，请选择具体的装备名称：\n{equipment_list}"
                )
                return
        
        # 第二步：获取装备详细信息
        equipment_info = get_equipment_info(equipment_name)
        
        if not equipment_info:
            logger.warning(f"装备 '{equipment_name}' 的详细信息不存在")
            # 即使没有详细信息，也尝试生成基础信息卡片
        
        # 第三步：生成装备信息卡片
        logger.info(f"开始生成装备 '{equipment_name}' 的信息卡片")
        
        img_data = await draw_equipment_info_card(equipment_name, equipment_info)
        
        if img_data:
            await send_diff_msg(
                bot,
                [img_data],
                f"装备 {equipment_name} 的详细信息"
            )
            logger.info(f"成功发送装备 '{equipment_name}' 的信息卡片")
        else:
            error_msg = get_error_reply(
                f"生成装备 '{equipment_name}' 信息卡片失败",
                "请稍后重试或联系管理员"
            )
            await bot.send(error_msg)
            logger.error(f"生成装备 '{equipment_name}' 信息卡片失败")
            
    except Exception as e:
        logger.error(f"查询装备 '{equipment_name}' 时发生错误: {e}")
        error_msg = get_error_reply(
            f"查询装备 '{equipment_name}' 时发生错误",
            "请稍后重试或联系管理员"
        )
        await bot.send(error_msg)


@sv_al_equipinfo.on_prefix(("al装备搜索", "碧蓝装备搜索"))
async def search_equipment(bot: Bot, ev: Event):
    """
    搜索装备
    
    Args:
        bot: Bot实例
        ev: Event事件
    """
    keyword = ev.text.strip()
    
    if not keyword:
        await bot.send("请输入搜索关键词！\n例如: al装备搜索 127")
        return
    
    logger.info(f"用户 {ev.user_id} 搜索装备关键词: {keyword}")
    
    try:
        # 搜索匹配的装备
        matching_equipment = search_equipment_by_keyword(keyword)
        
        if not matching_equipment:
            await bot.send(f"未找到包含关键词 '{keyword}' 的装备")
            return
        
        # 限制显示数量
        max_results = 15
        if len(matching_equipment) > max_results:
            equipment_list = "\n".join([f"• {equip}" for equip in matching_equipment[:max_results]])
            equipment_list += f"\n... 还有 {len(matching_equipment) - max_results} 个结果"
        else:
            equipment_list = "\n".join([f"• {equip}" for equip in matching_equipment])
        
        result_msg = f"🔍 搜索关键词 '{keyword}' 的结果 ({len(matching_equipment)} 个):\n\n{equipment_list}\n\n💡 使用 'al装备 [装备名称]' 查看详细信息"
        
        await bot.send(result_msg)
        logger.info(f"搜索关键词 '{keyword}' 返回 {len(matching_equipment)} 个结果")
        
    except Exception as e:
        logger.error(f"搜索装备关键词 '{keyword}' 时发生错误: {e}")
        await bot.send(f"搜索时发生错误: {e}")


@sv_al_equipinfo.on_fullmatch(("al装备列表", "碧蓝装备列表"))
async def send_equipment_list(bot: Bot, ev: Event):
    """发送装备列表"""
    try:
        from .utils.map.equipment_map import get_all_equipment_names
        
        all_equipment = get_all_equipment_names()
        
        if not all_equipment:
            await bot.send("暂无装备数据")
            return
        
        # 分页显示
        page_size = 20
        total_pages = (len(all_equipment) + page_size - 1) // page_size
        
        # 显示第一页
        first_page_equipment = all_equipment[:page_size]
        equipment_list = "\n".join([f"• {equip}" for equip in first_page_equipment])
        
        msg = f"⚙️ 碧蓝航线装备列表 (第1/{total_pages}页)\n\n{equipment_list}"
        
        if total_pages > 1:
            msg += f"\n\n💡 共 {len(all_equipment)} 个装备，使用搜索功能查找特定装备"
        
        await bot.send(msg)
        
    except Exception as e:
        logger.error(f"获取装备列表时发生错误: {e}")
        await bot.send(f"获取装备列表失败: {e}")


# 兼容性别名
sv_equipment_query = sv_al_equipinfo
