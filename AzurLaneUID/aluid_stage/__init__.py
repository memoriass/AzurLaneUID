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
from ..utils.wiki_render import render_wiki_record_image

# 创建服务
al_stage_sv = SV("碧蓝航线地图查询")

# 图片资源路径
IMG_PATH = STAGE_MAPS_PATH
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")


def find_stage_image(stage_name: str) -> Path | None:
    """查找关卡图片文件"""
    if not IMG_PATH.exists():
        IMG_PATH.mkdir(parents=True, exist_ok=True)
        return None

    for ext in IMAGE_EXTENSIONS:
        img_file = IMG_PATH / f"{stage_name}{ext}"
        if img_file.exists():
            return img_file

    for ext in IMAGE_EXTENSIONS:
        img_file = IMG_PATH / f"{stage_name.lower()}{ext}"
        if img_file.exists():
            return img_file
        img_file = IMG_PATH / f"{stage_name.upper()}{ext}"
        if img_file.exists():
            return img_file

    try:
        for file_path in IMG_PATH.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in IMAGE_EXTENSIONS:
                file_stem = file_path.stem.lower()
                if stage_name.lower() in file_stem or file_stem in stage_name.lower():
                    return file_path
    except OSError:
        return None

    return None


@al_stage_sv.on_prefix(("地图", "关卡"))
async def send_stage_info(bot: Bot, ev: Event) -> None:
    """查询地图关卡信息"""
    stage_name = ev.text.strip()
    if not stage_name:
        await bot.send("请输入关卡名称，例如：地图 1-1")
        return

    await _send_stage(bot, stage_name)


@al_stage_sv.on_regex(r"^(\d{1,2}-\d{1}[Hh]?|\d{3,4})$")
async def quick_stage_query(bot: Bot, ev: Event) -> None:
    """支持 al1-1 / al101 这类短关卡查询。"""
    stage_name = ev.command.split("|", 1)[0].strip()
    if stage_name:
        await _send_stage(bot, stage_name)


async def _send_stage(bot: Bot, stage_name: str) -> None:
    converted_name = convert_alias(stage_name, "stage")

    rendered = await render_wiki_record_image("stages", converted_name)
    if rendered:
        await bot.send(rendered)
        return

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
        except (OSError, ValueError) as e:
            await bot.send(f"发送图片失败: {e}")
    else:
        error_msg = f"未找到关卡 {stage_name} 的图片"
        if converted_name != stage_name:
            error_msg += f"（别名转换后: {converted_name}）"
        await bot.send(error_msg)


__all__ = ["al_stage_sv", "find_stage_image"]
