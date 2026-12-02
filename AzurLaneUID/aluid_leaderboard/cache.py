from pathlib import Path
from datetime import datetime, timedelta

from gsuid_core.logger import logger

from ..utils.al_config import RANKING_CACHE_HOURS, al_config
from ..utils.resource_path import LEADERBOARD_CACHE_PATH

CACHE_DIR = LEADERBOARD_CACHE_PATH
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def cache_is_fresh(cache_file: Path) -> bool:
    selected = al_config["RankingCacheHours"].data
    hours = int(selected) if isinstance(selected, str) and selected in RANKING_CACHE_HOURS else 24
    return datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime) < timedelta(hours=hours)


def get_cache_file(ranking_name: str) -> Path:
    return CACHE_DIR / f"{ranking_name}.png"


def get_fresh_cache(ranking_name: str) -> Path | None:
    cache_file = get_cache_file(ranking_name)
    if not cache_file.exists():
        return None

    if cache_is_fresh(cache_file):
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
