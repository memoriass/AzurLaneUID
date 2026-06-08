from gsuid_core.bot import Bot
from gsuid_core.logger import logger
from gsuid_core.segment import MessageSegment

from .downloader import download_ranking_image


async def query_ranking(bot: Bot, ranking_name: str) -> None:
    """查询指定榜单并发送图片。"""
    try:
        logger.info(f"开始查询榜单: {ranking_name}")
        image_path = await download_ranking_image(ranking_name)

        if image_path and image_path.exists():
            logger.info(f"发送榜单图片: {ranking_name}")
            await bot.send(MessageSegment.image(image_path))
            return

        logger.warning(f"图片获取失败: {ranking_name}")
        await bot.send(f"❌ 无法获取 {ranking_name} 图片")

    except Exception as e:
        logger.error(f"查询榜单失败: {ranking_name}, 错误: {e}")
        await bot.send(f"❌ 查询 {ranking_name} 时发生错误: {str(e)}")
