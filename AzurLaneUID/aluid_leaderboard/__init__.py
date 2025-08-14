"""
井号榜查询模块
处理碧蓝航线井号榜相关查询
支持图片缓存和别名系统
"""

import asyncio
import re
from datetime import datetime, timedelta
from pathlib import Path

import aiohttp

from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.models import Event
from gsuid_core.segment import MessageSegment
from gsuid_core.sv import SV

# 注册井号榜查询服务
sv_ranking_query = SV("碧蓝井号榜查询")

# 模块信息
MODULE_INFO = {
    "name": "井号榜查询",
    "description": "查询碧蓝航线井号榜推荐榜单",
    "version": "1.0.0",
    "commands": [
        "井号榜 - 显示所有可用榜单",
        "井号榜 [榜单名称] - 查询指定榜单",
        "井号[类型]榜 - 快速查询榜单",
    ],
}

logger.info(f"井号榜查询模块已加载 - {MODULE_INFO['description']}")

# 导入配置
from .config import ALIAS_MAPPING, RANKING_CONFIG, get_ranking_list, resolve_alias

# 缓存目录 - 移动到子模块内
CACHE_DIR = Path(__file__).parent / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# 配置已从 config.py 导入


async def get_image_from_wiki_page(page_url: str) -> str | None:
    """从WIKI页面解析图片链接"""
    try:
        # 根据页面URL推断图片名称
        page_name = page_url.split("/")[-1]

        # 常见的图片URL模式
        possible_image_urls = [
            f"https://patchwiki.biligame.com/images/blhx/thumb/{page_name}.png/800px-{page_name}.png",
            f"https://patchwiki.biligame.com/images/blhx/{page_name}.png",
            f"https://patchwiki.biligame.com/images/blhx/thumb/{page_name}.jpg/800px-{page_name}.jpg",
            f"https://patchwiki.biligame.com/images/blhx/{page_name}.jpg",
            f"https://patchwiki.biligame.com/images/blhx/thumb/{page_name}.jpeg/800px-{page_name}.jpeg",
            f"https://patchwiki.biligame.com/images/blhx/{page_name}.jpeg",
        ]

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

        # 尝试直接访问可能的图片URL
        async with aiohttp.ClientSession(headers=headers) as session:
            for img_url in possible_image_urls:
                try:
                    async with session.head(
                        img_url, timeout=aiohttp.ClientTimeout(total=5)
                    ) as response:
                        if response.status == 200:
                            logger.info(f"找到图片URL: {img_url}")
                            return img_url
                except Exception:
                    continue

            # 如果直接URL不行，尝试解析页面
            try:
                async with session.get(
                    page_url, timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status != 200:
                        logger.error(
                            f"无法访问WIKI页面: {page_url}, 状态码: {response.status}"
                        )
                        return None

                    html = await response.text()

                    # 使用更广泛的图片匹配模式
                    import re

                    # 查找所有图片链接
                    patterns = [
                        r'https://patchwiki\.biligame\.com/images/blhx/[^"\']*\.(?:png|jpg|jpeg)',
                        r'//patchwiki\.biligame\.com/images/blhx/[^"\']*\.(?:png|jpg|jpeg)',
                        r'/images/blhx/[^"\']*\.(?:png|jpg|jpeg)',
                    ]

                    for pattern in patterns:
                        matches = re.findall(pattern, html, re.IGNORECASE)
                        for match in matches:
                            src = match
                            if src.startswith("//"):
                                src = "https:" + src
                            elif src.startswith("/"):
                                src = "https://patchwiki.biligame.com" + src

                            # 过滤掉明显不是榜单图片的URL
                            if any(
                                keyword in src.lower()
                                for keyword in ["thumb", "推荐榜", "一图榜", "打捞表"]
                            ):
                                logger.info(f"从页面解析到图片URL: {src}")
                                return src

                    # 如果还是没找到，返回第一个找到的图片
                    if matches:
                        src = matches[0]
                        if src.startswith("//"):
                            src = "https:" + src
                        elif src.startswith("/"):
                            src = "https://patchwiki.biligame.com" + src
                        logger.info(f"使用第一个找到的图片URL: {src}")
                        return src

            except Exception as e:
                logger.error(f"解析页面失败: {e}")

        return None

    except Exception as e:
        logger.error(f"解析WIKI页面图片失败: {page_url}, 错误: {e}")
        return None


async def download_ranking_image(ranking_name: str) -> str | None:
    """下载榜单图片并缓存"""
    try:
        page_url = RANKING_CONFIG.get(ranking_name)
        if not page_url:
            logger.error(f"未找到榜单配置: {ranking_name}")
            return None

        # 检查缓存
        cache_file = CACHE_DIR / f"{ranking_name}.png"
        if cache_file.exists():
            # 检查缓存是否过期 (24小时)
            cache_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
            if datetime.now() - cache_time < timedelta(hours=24):
                logger.info(f"使用缓存的榜单图片: {ranking_name}")
                return str(cache_file)

        # 下载新图片
        logger.info(f"开始下载榜单图片: {ranking_name}")

        # 从WIKI页面获取图片链接
        image_url = await get_image_from_wiki_page(page_url)

        if not image_url:
            logger.warning(f"未找到榜单图片URL: {ranking_name}")
            # 如果有旧缓存，返回旧缓存
            if cache_file.exists():
                logger.info(f"使用过期缓存: {ranking_name}")
                return str(cache_file)
            return None

        # 下载图片
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(
                image_url, timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status == 200:
                    content = await response.read()
                    # 确保目录存在
                    cache_file.parent.mkdir(parents=True, exist_ok=True)
                    with open(cache_file, "wb") as f:
                        f.write(content)
                    logger.info(f"榜单图片下载成功: {ranking_name}")
                    return str(cache_file)
                else:
                    logger.error(
                        f"下载榜单图片失败: {ranking_name}, 状态码: {response.status}"
                    )
                    # 如果有旧缓存，返回旧缓存
                    if cache_file.exists():
                        logger.info(f"使用过期缓存: {ranking_name}")
                        return str(cache_file)
                    return None

    except Exception as e:
        logger.error(f"下载榜单图片异常: {ranking_name}, 错误: {e}")
        # 如果有旧缓存，返回旧缓存
        cache_file = CACHE_DIR / f"{ranking_name}.png"
        if cache_file.exists():
            logger.info(f"使用过期缓存: {ranking_name}")
            return str(cache_file)
        return None


# 统一的榜单查询函数
async def query_ranking(bot: Bot, ranking_name: str):
    """查询指定榜单"""
    try:
        logger.info(f"开始查询榜单: {ranking_name}")

        # 检查本地缓存
        cache_file = CACHE_DIR / f"{ranking_name}.png"

        if cache_file.exists():
            # 检查缓存是否过期 (24小时)
            cache_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
            if datetime.now() - cache_time < timedelta(hours=24):
                # 直接发送缓存的图片
                logger.info(f"发送缓存图片: {ranking_name}")
                await bot.send(MessageSegment.image(cache_file))
                return

        # 尝试下载榜单图片
        image_path = await download_ranking_image(ranking_name)

        if image_path and Path(image_path).exists():
            # 发送下载的图片
            logger.info(f"发送下载图片: {ranking_name}")
            await bot.send(MessageSegment.image(Path(image_path)))
        else:
            # 图片获取失败，发送错误信息
            logger.warning(f"图片获取失败: {ranking_name}")
            await bot.send(f"❌ 无法获取 {ranking_name} 图片")

    except Exception as e:
        logger.error(f"查询榜单失败: {ranking_name}, 错误: {e}")
        await bot.send(f"❌ 查询 {ranking_name} 时发生错误: {str(e)}")


# resolve_alias 函数已从 config.py 导入


# 井号榜查询处理器
@sv_ranking_query.on_fullmatch(("井号榜", "排行榜", "榜单"))
async def get_ranking_list_handler(bot: Bot, ev: Event):
    """显示井号榜列表"""
    logger.info("显示井号榜列表")
    await bot.send(get_ranking_list())


@sv_ranking_query.on_prefix(("井号榜",))
async def get_ranking_info(bot: Bot, ev: Event):
    """查询井号榜信息"""
    logger.info("开始执行[井号榜查询]")

    # 解析查询参数
    query = ev.text.strip()

    # 如果没有指定榜单，显示可用榜单列表
    if not query:
        await bot.send(get_ranking_list())
        return

    # 解析别名
    ranking_name = resolve_alias(query)
    if not ranking_name:
        await bot.send(f"❌ 未找到榜单: {query}\n\n💡 使用 al井号榜 查看可用榜单")
        return

    # 查询榜单
    await query_ranking(bot, ranking_name)


# 直接别名处理器 - 处理 al井号[类型]榜 格式
@sv_ranking_query.on_fullmatch(tuple(ALIAS_MAPPING.keys()))
async def get_ranking_by_alias(bot: Bot, ev: Event):
    """通过别名查询井号榜"""
    logger.info(f"井号榜别名查询被触发: {ev.command}")

    # 解析别名
    ranking_name = ALIAS_MAPPING.get(ev.command)
    if ranking_name:
        await query_ranking(bot, ranking_name)
    else:
        await bot.send(f"❌ 未找到榜单别名: {ev.command}")

    # 阻止事件继续传播
    return True


# 井号榜查询功能 - 重构完成
# 支持14种榜单类型，包含别名系统和图片缓存机制
#
# 使用方法：
# 1. al井号榜 - 显示所有可用榜单
# 2. al井号榜 [榜单名称] - 查询指定榜单
# 3. al井号[类型]榜 - 快速查询 (如: al井号萌新榜)
