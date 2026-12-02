"""
碧蓝航线公告推送模块
支持多种数据源：WIKI、微博、B站官方账号
"""

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event

from .sources import WikiSource, WeiboSource, BilibiliSource
from .announcement_card import create_announcement_list, create_announcement_detail

# 服务注册
sv_announcement = SV("碧蓝航线公告")


@sv_announcement.on_command(("公告", "新闻"))
async def get_announcement(bot: Bot, ev: Event):
    """
    获取公告信息
    用法：
    - al公告 - 显示最新公告列表
    - al公告 [ID] - 显示指定公告详情
    """
    query = ev.text.strip()

    try:
        if not query:
            # 显示公告列表
            img = await create_announcement_list()
            await bot.send(img)
        else:
            # 显示指定公告详情
            if query.startswith("#"):
                query = query[1:]

            await bot.send(await create_announcement_detail(query))

    except Exception as e:
        logger.exception(f"获取公告失败: {e}")
        await bot.send(f"❌ 获取公告失败: {str(e)}")


@sv_announcement.on_fullmatch("公告源状态")
async def check_sources_status(bot: Bot, ev: Event) -> None:
    """检查各个公告源的状态"""
    try:
        wiki_source = WikiSource()
        weibo_source = WeiboSource()
        bilibili_source = BilibiliSource()

        status_msg = "📊 公告源状态检查\n\n"

        # 检查WIKI源
        try:
            async with wiki_source:
                wiki_announcements = await wiki_source.get_announcements()
            status = "读取不完整：" + "；".join(wiki_source.errors) if wiki_source.errors else "正常"
            if not wiki_source.is_enabled():
                status = "已禁用"
            status_msg += f"🌐 WIKI源: {status} (获取到 {len(wiki_announcements)} 条公告)\n"
        except Exception as e:
            status_msg += f"🌐 WIKI源: ❌ 异常 ({str(e)})\n"

        # 检查微博源
        try:
            async with weibo_source:
                weibo_announcements = await weibo_source.get_announcements()
            status = "读取不完整：" + "；".join(weibo_source.errors) if weibo_source.errors else "正常"
            if not weibo_source.is_enabled():
                status = "已禁用"
            status_msg += f"🐦 微博源: {status} (获取到 {len(weibo_announcements)} 条公告)\n"
        except Exception as e:
            status_msg += f"🐦 微博源: ❌ 异常 ({str(e)})\n"

        # 检查B站源
        try:
            async with bilibili_source:
                bilibili_announcements = await bilibili_source.get_announcements()
            status = "读取不完整：" + "；".join(bilibili_source.errors) if bilibili_source.errors else "正常"
            if not bilibili_source.is_enabled():
                status = "已禁用"
            status_msg += f"📺 B站源: {status} (获取到 {len(bilibili_announcements)} 条公告)\n"
        except Exception as e:
            status_msg += f"📺 B站源: ❌ 异常 ({str(e)})\n"

        await bot.send(status_msg)

    except Exception as e:
        logger.exception(f"检查公告源状态失败: {e}")
        await bot.send(f"❌ 检查公告源状态失败: {str(e)}")


# 模块初始化日志
logger.info("碧蓝航线公告推送模块已加载 - 支持WIKI、微博、B站多源推送")
