from pathlib import Path
from datetime import datetime, timedelta

from gsuid_core.logger import logger

from ..utils.resource_path import LEADERBOARD_CACHE_PATH

CACHE_TTL = timedelta(hours=24)
CACHE_DIR = LEADERBOARD_CACHE_PATH
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def get_cache_file(ranking_name: str) -> Path:
    return CACHE_DIR / f"{ranking_name}.png"


def get_fresh_cache(ranking_name: str) -> Path | None:
    cache_file = get_cache_file(ranking_name)
    if not cache_file.exists():
        return None

    cache_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
    if datetime.now() - cache_time < CACHE_TTL:
        logger.info(f"使用缓存的榜单图片: {ranking_name}")
        return cache_file
    return None


def get_stale_cache(ranking_name: str) -> Path | None:
    cache_file = get_cache_file(ranking_name)
    if cache_file.exists():
        logger.info(f"使用过期缓存: {ranking_name}")
        return cache_file
    return None


def write_cache(ranking_name: str, content: bytes) -> Path:
    cache_file = get_cache_file(ranking_name)
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_bytes(content)
    logger.info(f"榜单图片缓存写入成功: {ranking_name}")
    return cache_file
