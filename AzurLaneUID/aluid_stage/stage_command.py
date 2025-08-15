"""
碧蓝航线地图关卡命令处理模块
按照BAUID格式实现地图查询命令
"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.utils.message import send_diff_msg

from .get_stage import get_stage_img, get_chapter_img
from ..utils.alias import convert_alias
from ..utils.map import get_stage_stats, search_stage_by_keyword

# 创建服务
al_stage_sv = SV("碧蓝航线地图查询", pm=2)


@al_stage_sv.on_fullmatch(("地图", "关卡", "地图查询", "关卡查询"))
async def send_stage_help(bot: Bot, ev: Event):
    """发送地图查询帮助信息"""
    help_msg = """碧蓝航线地图查询帮助

🗺️ 基础命令:
• 地图 [关卡名] - 查询指定关卡信息
• 章节 [章节号] - 查询指定章节所有关卡
• 地图统计 - 查看地图数据统计

📍 关卡格式:
• 普通关卡: 1-1, 2-3, 10-4 等
• 困难关卡: 1-1H, 2-3H, 10-4H 等

🔍 别名支持:
• 数字格式: 111 (1-1), 125 (2-1H)
• 中文格式: 一章一节, 二章三节困难
• 简化格式: 1章1节, 2章3节困难

📊 示例:
• 地图 1-1
• 地图 1-1H
• 章节 1
• 地图 一章一节困难
• 地图统计"""
    
    await bot.send(help_msg)


@al_stage_sv.on_prefix(("地图", "关卡"))
async def send_stage_info(bot: Bot, ev: Event):
    """查询地图关卡信息"""
    stage_name = ev.text.strip()
    
    if not stage_name:
        await bot.send("请输入关卡名称，例如：地图 1-1")
        return
    
    # 获取关卡图片
    img = await get_stage_img(stage_name)
    
    if img:
        await bot.send(await send_diff_msg(bot, img, "stage"))
    else:
        await bot.send(f"未找到关卡: {stage_name}")


@al_stage_sv.on_prefix(("章节", "第", "chapter"))
async def send_chapter_info(bot: Bot, ev: Event):
    """查询章节关卡列表"""
    chapter_text = ev.text.strip()
    
    if not chapter_text:
        await bot.send("请输入章节编号，例如：章节 1")
        return
    
    # 解析章节编号
    try:
        # 移除可能的"章"字
        chapter_text = chapter_text.replace("章", "").strip()
        chapter = int(chapter_text)
        
        if chapter < 1 or chapter > 15:
            await bot.send("章节编号应在1-15之间")
            return
            
    except ValueError:
        await bot.send("请输入有效的章节编号，例如：章节 1")
        return
    
    # 获取章节图片
    img = await get_chapter_img(chapter)
    
    if img:
        await bot.send(await send_diff_msg(bot, img, "chapter"))
    else:
        await bot.send(f"未找到第{chapter}章的关卡信息")


@al_stage_sv.on_fullmatch(("地图统计", "关卡统计", "地图数据"))
async def send_stage_stats(bot: Bot, ev: Event):
    """发送地图统计信息"""
    try:
        stats = get_stage_stats()
        
        stats_msg = f"""📊 碧蓝航线地图统计

🗺️ 关卡总数: {stats['total']}个
📍 普通关卡: {stats['normal']}个
⚔️ 困难关卡: {stats['hard']}个
📚 章节总数: {stats['chapters']}章

💡 使用 "地图 关卡名" 查询具体关卡
💡 使用 "章节 编号" 查询章节关卡列表"""
        
        await bot.send(stats_msg)
        
    except Exception as e:
        await bot.send(f"获取地图统计失败: {e}")


@al_stage_sv.on_prefix(("搜索地图", "搜索关卡", "查找地图"))
async def search_stage(bot: Bot, ev: Event):
    """搜索地图关卡"""
    keyword = ev.text.strip()
    
    if not keyword:
        await bot.send("请输入搜索关键词，例如：搜索地图 1-1")
        return
    
    try:
        # 搜索关卡
        results = search_stage_by_keyword(keyword)
        
        if not results:
            await bot.send(f"未找到包含 '{keyword}' 的关卡")
            return
        
        if len(results) > 20:
            results = results[:20]
            result_msg = f"🔍 搜索结果 (显示前20个):\n\n"
        else:
            result_msg = f"🔍 搜索结果:\n\n"
        
        # 按普通/困难分组显示
        normal_results = [r for r in results if not r.endswith('H')]
        hard_results = [r for r in results if r.endswith('H')]
        
        if normal_results:
            result_msg += f"📍 普通关卡: {' | '.join(normal_results)}\n"
        
        if hard_results:
            result_msg += f"⚔️ 困难关卡: {' | '.join(hard_results)}\n"
        
        result_msg += f"\n💡 使用 '地图 关卡名' 查询具体信息"
        
        await bot.send(result_msg)
        
    except Exception as e:
        await bot.send(f"搜索失败: {e}")


# 注册别名命令
@al_stage_sv.on_prefix(("地图别名", "关卡别名"))
async def test_stage_alias(bot: Bot, ev: Event):
    """测试地图关卡别名转换"""
    alias_name = ev.text.strip()
    
    if not alias_name:
        await bot.send("请输入要测试的别名，例如：地图别名 一章一节困难")
        return
    
    try:
        # 转换别名
        converted_name = convert_alias(alias_name, "stage")
        
        if converted_name == alias_name:
            await bot.send(f"'{alias_name}' 不是别名或未找到对应关卡")
        else:
            await bot.send(f"别名转换结果:\n'{alias_name}' → '{converted_name}'")
            
    except Exception as e:
        await bot.send(f"别名转换失败: {e}")


# 快捷命令：直接输入关卡名
@al_stage_sv.on_regex(r"^(\d{1,2}-\d{1}[Hh]?)$")
async def quick_stage_query(bot: Bot, ev: Event):
    """快捷关卡查询（直接输入关卡名）"""
    stage_name = ev.text.strip().upper()  # 统一转为大写H
    
    # 获取关卡图片
    img = await get_stage_img(stage_name)
    
    if img:
        await bot.send(await send_diff_msg(bot, img, "stage"))


# 快捷命令：数字格式关卡
@al_stage_sv.on_regex(r"^(\d{3,4})$")
async def quick_stage_query_numeric(bot: Bot, ev: Event):
    """快捷关卡查询（数字格式）"""
    stage_id = ev.text.strip()
    
    # 转换数字ID为关卡名
    converted_name = convert_alias(stage_id, "stage")
    
    if converted_name != stage_id:
        # 获取关卡图片
        img = await get_stage_img(converted_name)
        
        if img:
            await bot.send(await send_diff_msg(bot, img, "stage"))
