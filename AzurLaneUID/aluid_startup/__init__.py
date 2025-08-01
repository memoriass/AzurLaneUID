from gsuid_core.logger import logger
from gsuid_core.sv import SV

from ..utils.download_resource import download_al_resource
from ..utils.resource_path import init_dir
from ..version import AzurLaneUID_version

sv_startup = SV("碧蓝启动")


@sv_startup.on_startup
async def startup_init():
    """插件启动初始化"""
    logger.info(f"AzurLaneUID v{AzurLaneUID_version} 正在启动...")

    try:
        # 初始化目录结构
        logger.info("正在初始化目录结构...")
        init_dir()
        logger.info("目录结构初始化完成")

        # 下载资源文件（可选）
        logger.info("正在检查资源文件...")
        try:
            await download_al_resource()
            logger.info("资源文件检查完成")
        except Exception as e:
            logger.warning(f"资源文件下载失败，将使用默认配置: {e}")

        logger.info(f"AzurLaneUID v{AzurLaneUID_version} 启动完成！")

    except Exception as e:
        logger.error(f"AzurLaneUID 启动失败: {e}")


@sv_startup.on_shutdown
async def shutdown_cleanup():
    """插件关闭清理"""
    logger.info("AzurLaneUID 正在关闭...")

    try:
        # 清理API连接
        from ..utils.api import api

        await api.close()
        logger.info("API连接已关闭")

        logger.info("AzurLaneUID 关闭完成")

    except Exception as e:
        logger.error(f"AzurLaneUID 关闭时发生错误: {e}")
