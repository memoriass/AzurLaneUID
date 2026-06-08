from pathlib import Path

import aiohttp

from gsuid_core.logger import logger

from .cache import write_cache, get_fresh_cache, get_stale_cache
from .config import RANKING_CONFIG
from .parser import USER_AGENT, get_image_from_wiki_page


async def download_ranking_image(ranking_name: str) -> Path | None:
    """下载榜单图片并写入缓存。"""
    try:
        page_url = RANKING_CONFIG.get(ranking_name)
        if not page_url:
            logger.error(f"未找到榜单配置: {ranking_name}")
            return None

        fresh_cache = get_fresh_cache(ranking_name)
        if fresh_cache:
            return fresh_cache

        logger.info(f"开始下载榜单图片: {ranking_name}")
        image_url = await get_image_from_wiki_page(page_url)
        if not image_url:
            logger.warning(f"未找到榜单图片URL: {ranking_name}")
            return get_stale_cache(ranking_name)

        headers = {"User-Agent": USER_AGENT}
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(image_url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status == 200:
                    logger.info(f"榜单图片下载成功: {ranking_name}")
                    return write_cache(ranking_name, await response.read())

                logger.error(f"下载榜单图片失败: {ranking_name}, 状态码: {response.status}")
                return get_stale_cache(ranking_name)

    except Exception as e:
        logger.error(f"下载榜单图片异常: {ranking_name}, 错误: {e}")
        return get_stale_cache(ranking_name)
