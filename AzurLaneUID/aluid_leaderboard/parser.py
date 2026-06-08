import re

import aiohttp

from gsuid_core.logger import logger

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/91.0.4472.124 Safari/537.36"
)

IMAGE_PATTERNS = [
    r'https://patchwiki\.biligame\.com/images/blhx/[^"\']*\.(?:png|jpg|jpeg)',
    r'//patchwiki\.biligame\.com/images/blhx/[^"\']*\.(?:png|jpg|jpeg)',
    r'/images/blhx/[^"\']*\.(?:png|jpg|jpeg)',
]

RANKING_IMAGE_HINTS = ("thumb", "推荐榜", "一图榜", "打捞表")


def candidate_image_urls(page_url: str) -> list[str]:
    page_name = page_url.split("/")[-1]
    return [
        f"https://patchwiki.biligame.com/images/blhx/thumb/{page_name}.png/800px-{page_name}.png",
        f"https://patchwiki.biligame.com/images/blhx/{page_name}.png",
        f"https://patchwiki.biligame.com/images/blhx/thumb/{page_name}.jpg/800px-{page_name}.jpg",
        f"https://patchwiki.biligame.com/images/blhx/{page_name}.jpg",
        f"https://patchwiki.biligame.com/images/blhx/thumb/{page_name}.jpeg/800px-{page_name}.jpeg",
        f"https://patchwiki.biligame.com/images/blhx/{page_name}.jpeg",
    ]


def normalize_image_url(src: str) -> str:
    if src.startswith("//"):
        return "https:" + src
    if src.startswith("/"):
        return "https://patchwiki.biligame.com" + src
    return src


def parse_image_url_from_html(html: str) -> str | None:
    all_matches: list[str] = []
    for pattern in IMAGE_PATTERNS:
        matches = re.findall(pattern, html, re.IGNORECASE)
        all_matches.extend(matches)
        for match in matches:
            src = normalize_image_url(match)
            if any(keyword in src.lower() for keyword in RANKING_IMAGE_HINTS):
                logger.info(f"从页面解析到图片URL: {src}")
                return src

    if all_matches:
        src = normalize_image_url(all_matches[0])
        logger.info(f"使用第一个找到的图片URL: {src}")
        return src
    return None


async def get_image_from_wiki_page(page_url: str) -> str | None:
    """从 Wiki 页面解析榜单图片链接。"""
    headers = {"User-Agent": USER_AGENT}

    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            for img_url in candidate_image_urls(page_url):
                try:
                    async with session.head(img_url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                        if response.status == 200:
                            logger.info(f"找到图片URL: {img_url}")
                            return img_url
                except Exception:
                    continue

            try:
                async with session.get(page_url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status != 200:
                        logger.error(f"无法访问WIKI页面: {page_url}, 状态码: {response.status}")
                        return None
                    return parse_image_url_from_html(await response.text())
            except Exception as e:
                logger.error(f"解析页面失败: {e}")
                return None
    except Exception as e:
        logger.error(f"解析WIKI页面图片失败: {page_url}, 错误: {e}")
        return None
