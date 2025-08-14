"""
帮助信息生成模块
"""

from ..version import AzurLaneUID_version


async def get_help() -> str:
    """
    获取帮助信息

    Returns:
        帮助信息字符串
    """
    help_text = f"""
🚢 碧蓝航线UID插件 v{AzurLaneUID_version}

📖 支持的命令：

🔍 查询功能：
• al舰船 [舰船名称] - 查询舰船信息
• al装备 [装备名称] - 查询装备信息

👤 用户功能：
• al绑定 [UID] - 绑定碧蓝航线UID
• al解绑 - 解绑当前UID
• al我的信息 - 查看绑定信息

📚 其他功能：
• al帮助 - 查看此帮助信息

💡 使用示例：
• al舰船 企业
• al装备 试作型三联装406mm主炮Mk6
• al绑定 123456789

📊 数据来源：
本插件数据来源于碧蓝航线WIKI
https://wiki.biligame.com/blhx/

⚠️ 注意事项：
• 舰船和装备名称请使用准确的中文名称
• 首次使用建议先绑定UID
• 如遇问题请联系管理员

🔧 插件版本：{AzurLaneUID_version}
💻 基于gscore框架开发
"""

    return help_text.strip()
