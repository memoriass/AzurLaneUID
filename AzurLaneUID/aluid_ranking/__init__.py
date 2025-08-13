"""
井号榜查询模块
处理碧蓝航线井号榜相关查询
获取原图并缓存至本地文件夹
"""

import asyncio
from datetime import datetime, timedelta
from pathlib import Path

import aiohttp
from bs4 import BeautifulSoup

from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.sv import SV

from ..utils.error_reply import get_error_reply

# 注册井号榜查询服务
sv_ranking_query = SV("碧蓝井号榜查询")

# 添加调试信息
logger.info("井号榜查询模块已加载")

# 缓存目录
CACHE_DIR = Path(__file__).parent.parent / "cache" / "ranking"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# 别名数据文件路径
ALIAS_FILE = (
    Path(__file__).parent.parent / "utils" / "alias_data" / "ranking_alias.json"
)

# 井号榜数据配置
RANKING_CONFIG = {
    "认知觉醒推荐榜": {
        "url": "https://wiki.biligame.com/blhx/认知觉醒推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "装备一图榜": {
        "url": "https://wiki.biligame.com/blhx/装备一图榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "金部件推荐榜": {
        "url": "https://wiki.biligame.com/blhx/金部件推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "萌新入坑推荐榜": {
        "url": "https://wiki.biligame.com/blhx/萌新入坑推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "兵装推荐榜": {
        "url": "https://wiki.biligame.com/blhx/兵装推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "专武推荐榜": {
        "url": "https://wiki.biligame.com/blhx/专武推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "兑换装备推荐榜": {
        "url": "https://wiki.biligame.com/blhx/兑换装备推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "大世界兑换榜": {
        "url": "https://wiki.biligame.com/blhx/大世界兑换榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "装备研发推荐榜": {
        "url": "https://wiki.biligame.com/blhx/装备研发推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "改造舰船推荐榜": {
        "url": "https://wiki.biligame.com/blhx/改造舰船推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "跨队舰船推荐榜": {
        "url": "https://wiki.biligame.com/blhx/跨队舰船推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "新晋指挥官pt兑换榜": {
        "url": "https://wiki.biligame.com/blhx/新晋指挥官pt兑换榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "氪金推荐榜": {
        "url": "https://wiki.biligame.com/blhx/氪金推荐榜",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
    "井号打捞表": {
        "url": "https://wiki.biligame.com/blhx/井号打捞表",
        "image_selector": ".mw-parser-output img",
        "cache_hours": 24,
    },
}


# 别名数据已简化，不再需要从文件加载


def find_ranking_by_alias(query: str) -> str | None:
    """根据别名查找榜单名称 - 简化版本"""
    # 直接匹配
    if query in RANKING_CONFIG:
        return query

    # 简化的别名匹配
    simple_aliases = {
        "氪金": "氪金推荐榜",
        "pt": "新晋指挥官pt兑换榜",
        "研发": "装备研发推荐榜",
        "认知": "认知觉醒推荐榜",
        "装备": "装备一图榜",
        "金部件": "金部件推荐榜",
        "萌新": "萌新入坑推荐榜",
        "兵装": "兵装推荐榜",
        "专武": "专武推荐榜",
        "兑换": "兑换装备推荐榜",
        "大世界": "大世界兑换榜",
        "改造": "改造舰船推荐榜",
        "跨队": "跨队舰船推荐榜",
        "打捞": "井号打捞表",
    }

    if query in simple_aliases:
        return simple_aliases[query]

    # 模糊匹配
    for ranking_name in RANKING_CONFIG.keys():
        if query in ranking_name:
            return ranking_name

    return None


async def get_image_from_wiki_page(page_url: str) -> str | None:
    """从WIKI页面解析图片链接"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(
                page_url, timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status != 200:
                    logger.error(
                        f"无法访问WIKI页面: {page_url}, 状态码: {response.status}"
                    )
                    return None

                html = await response.text()
                soup = BeautifulSoup(html, "html.parser")

                # 查找页面中的图片 - 改进搜索策略
                # 1. 优先查找包含榜单关键词的图片
                img_tags = soup.find_all("img")
                for img in img_tags:
                    src = img.get("src", "")
                    alt = img.get("alt", "")
                    title = img.get("title", "")

                    # 检查图片属性中是否包含榜单关键词
                    if any(
                        keyword in (src + alt + title)
                        for keyword in [
                            "推荐榜",
                            "一图榜",
                            "打捞表",
                            "兵装",
                            "装备",
                            "认知",
                            "氪金",
                            "萌新",
                            "专武",
                            "兑换",
                            "大世界",
                            "改造",
                            "跨队",
                        ]
                    ):
                        if src.startswith("//"):
                            src = "https:" + src
                        elif src.startswith("/"):
                            src = "https://wiki.biligame.com" + src
                        logger.info(f"找到榜单图片: {src}")
                        return src

                # 2. 查找大尺寸图片
                for img in img_tags:
                    src = img.get("src", "")
                    if any(
                        size in src for size in ["800px", "600px", "500px", "400px"]
                    ):
                        if src.startswith("//"):
                            src = "https:" + src
                        elif src.startswith("/"):
                            src = "https://wiki.biligame.com" + src
                        logger.info(f"找到大尺寸图片: {src}")
                        return src

                # 3. 查找PNG/JPG图片
                for img in img_tags:
                    src = img.get("src", "")
                    if src.endswith((".png", ".jpg", ".jpeg")):
                        if src.startswith("//"):
                            src = "https:" + src
                        elif src.startswith("/"):
                            src = "https://wiki.biligame.com" + src
                        logger.info(f"找到图片文件: {src}")
                        return src

                logger.warning(f"未在页面中找到合适的图片: {page_url}")
                return None

    except Exception as e:
        logger.error(f"解析WIKI页面图片失败: {page_url}, 错误: {e}")
        return None


async def download_ranking_image(ranking_name: str) -> str | None:
    """下载榜单图片并缓存"""
    try:
        config = RANKING_CONFIG.get(ranking_name)
        if not config:
            return None

        # 检查缓存
        cache_file = CACHE_DIR / f"{ranking_name}.png"
        if cache_file.exists():
            # 检查缓存是否过期
            cache_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
            if datetime.now() - cache_time < timedelta(hours=config["cache_hours"]):
                logger.info(f"使用缓存的榜单图片: {ranking_name}")
                return str(cache_file)

        # 下载新图片
        logger.info(f"开始下载榜单图片: {ranking_name}")

        # 从WIKI页面获取图片链接
        page_url = config["url"]
        image_url = await get_image_from_wiki_page(page_url)

        if not image_url:
            logger.error(f"未找到榜单图片URL: {ranking_name}")
            # 如果无法获取图片，返回None
            return None

        async with aiohttp.ClientSession() as session:
            async with session.get(image_url) as response:
                if response.status == 200:
                    content = await response.read()
                    with open(cache_file, "wb") as f:
                        f.write(content)
                    logger.info(f"榜单图片下载成功: {ranking_name}")
                    return str(cache_file)
                else:
                    logger.error(
                        f"下载榜单图片失败: {ranking_name}, 状态码: {response.status}"
                    )
                    return None

    except Exception as e:
        logger.error(f"下载榜单图片异常: {ranking_name}, 错误: {e}")
        return None


# 新的别名前缀处理器 - 匹配用户输入的完整格式
@sv_ranking_query.on_prefix(
    (
        "井号氪金榜",
        "井号pt榜",
        "井号研发榜",
        "井号认知榜",
        "井号装备榜",
        "井号金部件榜",
        "井号萌新榜",
        "井号兵装榜",
        "井号专武榜",
        "井号兑换榜",
        "井号大世界榜",
        "井号改造榜",
        "井号跨队榜",
        "井号打捞榜",
    )
)
async def get_ranking_by_alias(bot: Bot, ev: Event):
    """通过别名查询井号榜"""
    logger.info(f"井号榜别名查询被触发: {ev.command}")

    # 获取触发的前缀
    command = ev.command

    # 别名映射
    alias_mapping = {
        "井号氪金榜": "氪金推荐榜",
        "井号pt榜": "新晋指挥官pt兑换榜",
        "井号研发榜": "装备研发推荐榜",
        "井号认知榜": "认知觉醒推荐榜",
        "井号装备榜": "装备一图榜",
        "井号金部件榜": "金部件推荐榜",
        "井号萌新榜": "萌新入坑推荐榜",
        "井号兵装榜": "兵装推荐榜",
        "井号专武榜": "专武推荐榜",
        "井号兑换榜": "兑换装备推荐榜",
        "井号大世界榜": "大世界兑换榜",
        "井号改造榜": "改造舰船推荐榜",
        "井号跨队榜": "跨队舰船推荐榜",
        "井号打捞榜": "井号打捞表",
    }

    ranking_name = alias_mapping.get(command)
    if ranking_name:
        await get_ranking_by_name(bot, ranking_name)
    else:
        await bot.send(get_error_reply("RANKING_NOT_FOUND"))


@sv_ranking_query.on_prefix(("测试榜",))
async def test_ranking(bot: Bot, ev: Event):
    """测试井号榜功能"""
    logger.info("测试榜查询被触发")
    await bot.send("🎯 井号榜测试功能正常！")


@sv_ranking_query.on_prefix(("井号榜", "排行榜", "榜单", "打捞表"))
async def get_ranking_info(bot: Bot, ev: Event):
    """查询井号榜信息"""
    logger.info("开始执行[井号榜查询]")

    # 解析查询参数
    query = ev.text.strip()

    # 如果没有指定榜单，显示可用榜单列表
    if not query:
        ranking_list = "\n".join([f"• {name}" for name in RANKING_CONFIG.keys()])
        await bot.send(
            f"🏆 井号碧蓝榜合集\n\n可用榜单：\n{ranking_list}\n\n使用方法：井号榜 [榜单名称]"
        )
        return

    # 查找榜单
    ranking_name = find_ranking_by_alias(query)
    if not ranking_name:
        await bot.send(get_error_reply("RANKING_NOT_FOUND"))
        return

    try:
        # 下载榜单图片
        image_path = await download_ranking_image(ranking_name)

        if image_path:
            await bot.send(f"🏆 {ranking_name}")
            await bot.send(image_path)
        else:
            await bot.send(get_error_reply("RANKING_DATA_ERROR"))

    except Exception as e:
        logger.error(f"井号榜查询失败: {e}")
        await bot.send(get_error_reply("RANKING_DATA_ERROR"))


async def get_ranking_by_name(bot: Bot, ranking_name: str):
    """根据榜单名称获取榜单"""
    try:
        # 下载榜单图片
        image_path = await download_ranking_image(ranking_name)

        if image_path:
            await bot.send(f"🏆 {ranking_name}")
            await bot.send(image_path)
        else:
            await bot.send(
                f"⚠️ 暂时无法获取 {ranking_name} 的图片，请稍后重试或联系管理员"
            )

    except Exception as e:
        logger.error(f"井号榜查询失败: {e}")
        await bot.send(f"❌ 查询 {ranking_name} 时发生错误: {str(e)}")


# 井号榜查询功能
# 支持14种榜单类型，包含别名系统和缓存机制
