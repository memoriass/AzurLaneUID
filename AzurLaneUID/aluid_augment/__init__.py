"""
兵装查询模块
处理碧蓝航线兵装相关查询
"""

from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..utils.alias import alias_manager
from ..utils.api import api
from ..utils.error_reply import get_error_reply

# 注册兵装查询服务
sv_augment_query = SV("兵装查询", pm=2)


@sv_augment_query.on_prefix(("兵装", "兵装查询"))
async def search_augment_info(bot: Bot, ev: Event):
    """查询兵装信息"""
    logger.info("开始执行[兵装查询]")

    # 获取兵装名称
    augment_name = ev.text.strip()
    if not augment_name:
        await bot.send(get_error_reply("MISSING_PARAMETER"))
        return

    try:
        # 使用别名系统解析兵装名称
        resolved_name = alias_manager.resolve_equipment_name(augment_name)
        
        if not resolved_name:
            # 如果没有找到匹配，提供建议
            suggestions = alias_manager.get_equipment_suggestions(augment_name)
            if suggestions:
                suggestion_text = "、".join(suggestions[:3])
                await bot.send(f"❌ 未找到兵装「{augment_name}」\n💡 你是否想查询：{suggestion_text}")
            else:
                await bot.send(get_error_reply("AUGMENT_NOT_FOUND"))
            return
        
        logger.info(f"兵装名称解析: {augment_name} -> {resolved_name}")

        # 搜索兵装信息
        augment_info = await api.search_augment(resolved_name)

        if not augment_info:
            await bot.send(get_error_reply("AUGMENT_NOT_FOUND"))
            return

        # 构建回复消息
        reply_msg = format_augment_info(augment_info, resolved_name, augment_name)
        await bot.send(reply_msg)

    except Exception as e:
        logger.error(f"兵装查询失败: {e}")
        await bot.send(get_error_reply("AUGMENT_DATA_ERROR"))


@sv_augment_query.on_prefix(("兵装列表", "兵装清单"))
async def get_augment_list(bot: Bot, ev: Event):
    """获取兵装列表"""
    logger.info("开始执行[兵装列表查询]")

    # 解析筛选条件
    params = ev.text.strip().split()
    augment_type = None
    rarity = None
    
    for param in params:
        if param in ["攻击", "防御", "支援", "特殊"]:
            augment_type = param
        elif param in ["N", "R", "SR", "SSR", "UR"]:
            rarity = param

    try:
        # 获取兵装列表
        augment_list = await api.augment.get_augment_list(augment_type, rarity)

        if not augment_list:
            await bot.send("❌ 未找到符合条件的兵装")
            return

        # 构建回复消息
        reply_msg = format_augment_list(augment_list, augment_type, rarity)
        await bot.send(reply_msg)

    except Exception as e:
        logger.error(f"兵装列表查询失败: {e}")
        await bot.send(get_error_reply("AUGMENT_DATA_ERROR"))


def format_augment_info(
    augment_info: dict, resolved_name: str, original_query: str
) -> str:
    """格式化兵装信息"""
    msg_parts = []

    # 基本信息
    augment_name = augment_info.get("name", resolved_name)
    msg_parts.append(f"⚔️ 兵装名称：{augment_name}")
    
    # 如果使用了别名，显示别名信息
    if original_query.lower() != resolved_name.lower():
        msg_parts.append(f"🔍 查询别名：{original_query}")

    if augment_info.get("type"):
        msg_parts.append(f"🏷️ 兵装类型：{augment_info['type']}")

    if augment_info.get("rarity"):
        msg_parts.append(f"⭐ 稀有度：{augment_info['rarity']}")

    # 属性信息
    if augment_info.get("stats"):
        msg_parts.append("\n📊 属性加成：")
        for stat_name, stat_value in augment_info["stats"].items():
            msg_parts.append(f"  {stat_name}：{stat_value}")

    # 兵装效果
    if augment_info.get("effects"):
        msg_parts.append("\n✨ 兵装效果：")
        for effect in augment_info["effects"][:3]:  # 限制显示数量
            msg_parts.append(f"  • {effect.get('name', '')}：{effect.get('description', '')}")

    # 适用舰船
    if augment_info.get("suitable_ships"):
        ships = augment_info["suitable_ships"][:5]  # 限制显示数量
        msg_parts.append(f"\n🚢 适用舰船：{' '.join(ships)}")

    # 获取方式
    if augment_info.get("obtain_method"):
        methods = augment_info["obtain_method"][:3]  # 限制显示数量
        msg_parts.append(f"\n💰 获取方式：{' '.join(methods)}")

    # 升级材料
    if augment_info.get("upgrade_materials"):
        msg_parts.append("\n🔧 升级材料：")
        for material in augment_info["upgrade_materials"][:3]:  # 限制显示数量
            msg_parts.append(f"  • {material.get('name', '')} x{material.get('count', '')}")

    # 描述信息
    if augment_info.get("description"):
        desc = augment_info["description"]
        if len(desc) > 100:
            desc = desc[:100] + "..."
        msg_parts.append(f"\n📝 描述：{desc}")

    return "\n".join(msg_parts)


def format_augment_list(
    augment_list: list, augment_type: str = None, rarity: str = None
) -> str:
    """格式化兵装列表"""
    msg_parts = []
    
    # 标题
    title = "⚔️ 兵装列表"
    if augment_type:
        title += f" - {augment_type}类型"
    if rarity:
        title += f" - {rarity}稀有度"
    msg_parts.append(title)
    
    # 统计信息
    msg_parts.append(f"📊 共找到 {len(augment_list)} 个兵装")
    
    # 兵装列表
    msg_parts.append("\n📋 兵装清单：")
    
    for i, augment in enumerate(augment_list[:20], 1):  # 限制显示20个
        augment_name = augment.get("name", "未知")
        augment_type_info = augment.get("type", "")
        augment_rarity_info = augment.get("rarity", "")
        
        line = f"{i:2d}. {augment_name}"
        if augment_type_info:
            line += f" [{augment_type_info}]"
        if augment_rarity_info:
            line += f" ({augment_rarity_info})"
        
        msg_parts.append(line)
    
    if len(augment_list) > 20:
        msg_parts.append(f"\n... 还有 {len(augment_list) - 20} 个兵装未显示")
    
    msg_parts.append("\n💡 使用「兵装 [名称]」查询具体兵装信息")
    
    return "\n".join(msg_parts)
