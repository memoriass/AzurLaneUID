"""
碧蓝航线地图关卡查询模块
参考 bauid_etcimg 的简洁实现
"""

from pathlib import Path

from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.sv import SV
from gsuid_core.utils.image.convert import convert_img

from ..utils.alias import convert_alias
from ..utils.resource_path import STAGE_MAPS_PATH

# 创建服务
al_stage_sv = SV("碧蓝航线地图查询")

# 图片资源路径
IMG_PATH = STAGE_MAPS_PATH


def find_stage_image(stage_name: str) -> Path | None:
    """查找关卡图片文件"""
    # 确保目录存在
    if not IMG_PATH.exists():
        IMG_PATH.mkdir(parents=True, exist_ok=True)
        return None

    extensions = [".jpg", ".jpeg", ".png", ".webp"]

    # 直接匹配
    for ext in extensions:
        img_file = IMG_PATH / f"{stage_name}{ext}"
        if img_file.exists():
            return img_file

    # 不区分大小写匹配
    for ext in extensions:
        img_file = IMG_PATH / f"{stage_name.lower()}{ext}"
        if img_file.exists():
            return img_file
        img_file = IMG_PATH / f"{stage_name.upper()}{ext}"
        if img_file.exists():
            return img_file

    # 模糊匹配
    try:
        for file_path in IMG_PATH.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in extensions:
                file_stem = file_path.stem.lower()
                if stage_name.lower() in file_stem or file_stem in stage_name.lower():
                    return file_path
    except Exception:
        pass

    return None


@al_stage_sv.on_fullmatch(("al地图", "AL地图", "碧蓝地图", "蔚蓝地图"))
async def send_stage_pic(bot: Bot, ev: Event):
    """发送地图关卡图片"""
    stage_name = ev.text.strip()
    if not stage_name:
        await bot.send("请输入关卡名称，例如：al地图 1-1")
        return

    # 转换别名
    converted_name = convert_alias(stage_name, "stage")

    # 尝试多个名称查找图片
    search_names = [converted_name]
    if converted_name != stage_name:
        search_names.append(stage_name)

    img_path = None
    for name in search_names:
        img_path = find_stage_image(name)
        if img_path:
            break

    if img_path:
        try:
            await bot.send(await convert_img(img_path))
        except Exception as e:
            await bot.send(f"发送图片失败: {e}")
    else:
        # 提供更详细的错误信息
        error_msg = f"未找到关卡 {stage_name} 的图片"
        if converted_name != stage_name:
            error_msg += f"（别名转换后: {converted_name}）"

        # 检查目录状态
        if not IMG_PATH.exists():
            error_msg += f"\n图片目录不存在: {IMG_PATH}"
        else:
            try:
                files = list(IMG_PATH.iterdir())
                if not files:
                    error_msg += f"\n图片目录为空: {IMG_PATH}"
                else:
                    error_msg += f"\n图片目录中有 {len(files)} 个文件"
            except Exception:
                error_msg += f"\n无法访问图片目录: {IMG_PATH}"

        await bot.send(error_msg)


@al_stage_sv.on_prefix(("地图", "关卡"))
async def send_stage_info(bot: Bot, ev: Event):
    """查询地图关卡信息"""
    stage_name = ev.text.strip()
    if not stage_name:
        await bot.send("请输入关卡名称，例如：地图 1-1")
        return

    # 转换别名
    converted_name = convert_alias(stage_name, "stage")

    # 尝试多个名称查找图片
    search_names = [converted_name]
    if converted_name != stage_name:
        search_names.append(stage_name)

    img_path = None
    for name in search_names:
        img_path = find_stage_image(name)
        if img_path:
            break

    if img_path:
        try:
            await bot.send(await convert_img(img_path))
        except Exception as e:
            await bot.send(f"发送图片失败: {e}")
    else:
        # 提供更详细的错误信息
        error_msg = f"未找到关卡 {stage_name} 的图片"
        if converted_name != stage_name:
            error_msg += f"（别名转换后: {converted_name}）"
        await bot.send(error_msg)


# 导入命令处理器以注册到gscore（保持兼容性）
from . import stage_command

__all__ = ["stage_command", "al_stage_sv"]
