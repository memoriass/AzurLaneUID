from pathlib import Path
from functools import lru_cache

from PIL import Image, ImageDraw
from msgspec import DecodeError, json as msgjson

from gsuid_core.pool import to_thread
from gsuid_core.logger import logger
from gsuid_core.help.model import PluginHelp
from gsuid_core.utils.fonts.fonts import core_font
from gsuid_core.utils.image.convert import convert_img_sync

from ..version import AzurLaneUID_version

HELP_DATA = Path(__file__).with_name("help.json")
ART = Path(__file__).with_name("port_art")
ICON = ART / "avatar.png"
SECTION_ART = {
    "港区图鉴": ("logbook", "#eaf5f1"),
    "配装检索": ("turret", "#eef1f8"),
    "港区情报": ("radio", "#f1eef8"),
    "设置与维护": ("toolbox", "#fbf0eb"),
}
WIDTH = 1440
MARGIN = 60
COLUMNS = 3
COLUMN_GAP = 18
COLUMN_W = (WIDTH - 2 * MARGIN - (COLUMNS - 1) * COLUMN_GAP) // COLUMNS
ICON_CENTER = 74
TEXT_INSET = 142
HEADER_H = 84
ROW_H = 132
GAP = 32
PAPER = "#f8f5f1"
INK = "#263d53"
SECONDARY = "#506373"


def paste_icon(canvas: Image.Image, path: Path, center: tuple[int, int], size: int) -> None:
    with Image.open(path) as image:
        icon = image.convert("RGBA")
    icon.thumbnail((size, size), Image.Resampling.LANCZOS)
    x, y = center
    canvas.paste(icon, (x - icon.width // 2, y - icon.height // 2), icon)


@lru_cache(maxsize=1)
def render_help(data: bytes) -> bytes:
    groups = msgjson.decode(data, type=dict[str, PluginHelp])
    with Image.open(ART / "harbor.jpg") as source:
        cover = source.convert("RGB")
    height = cover.height + sum(
        HEADER_H + ((len(group["data"]) + COLUMNS - 1) // COLUMNS) * ROW_H + GAP for group in groups.values()
    )
    canvas = Image.new("RGB", (WIDTH, height + 64), PAPER)
    canvas.paste(cover)
    draw = ImageDraw.Draw(canvas)
    title_font = core_font(72, 520)
    section_font = core_font(40, 520)
    command_font = core_font(36, 490)
    example_font = core_font(28, 400)
    note_font = core_font(25, 390)

    left = MARGIN + 18
    paste_icon(canvas, ICON, (left + 24, 127), 48)
    draw.text((left + 62, 127), "AzurLaneUID", font=note_font, fill=SECONDARY, anchor="lm")
    draw.text((left, 210), "港区指令手册", font=title_font, fill=INK, anchor="lm")
    draw.text((left + 3, 280), f"碧蓝航线  /  v{AzurLaneUID_version}", font=example_font, fill=SECONDARY, anchor="lm")

    top = cover.height
    for name, group in groups.items():
        commands = group["data"]
        rows = (len(commands) + COLUMNS - 1) // COLUMNS
        bottom = top + HEADER_H + rows * ROW_H
        right = WIDTH - MARGIN
        prop, tint = SECTION_ART[name] if name in SECTION_ART else ("logbook", "#eaf5f1")
        draw.rounded_rectangle((MARGIN, top, right, bottom), radius=27, fill=tint)
        draw.rounded_rectangle((MARGIN, top + HEADER_H, right, bottom), radius=27, fill="#fffefd")
        draw.rectangle((MARGIN, top + HEADER_H, right, min(bottom, top + HEADER_H + 27)), fill="#fffefd")
        center_y = top + HEADER_H // 2
        paste_icon(canvas, ART / "sections" / f"{prop}.png", (MARGIN + ICON_CENTER, center_y), 65)
        draw.text((MARGIN + TEXT_INSET, center_y), name, font=section_font, fill=INK, anchor="lm")
        draw.text((right - 28, center_y), group["desc"], font=note_font, fill=SECONDARY, anchor="rm")

        for index, item in enumerate(commands):
            row, column = divmod(index, COLUMNS)
            x = MARGIN + column * (COLUMN_W + COLUMN_GAP)
            y = top + HEADER_H + row * ROW_H
            center_y = y + ROW_H // 2
            if row:
                draw.line((x + 16, y, x + COLUMN_W - 16, y), fill="#ece8e4", width=2)
            paste_icon(canvas, ART / "commands" / f"{item['name']}.png", (x + ICON_CENTER, center_y), 108)
            draw.text((x + TEXT_INSET, center_y - 21), item["name"], font=command_font, fill=INK, anchor="lm")
            draw.text(
                (x + TEXT_INSET, center_y + 23), "al" + item["eg"], font=example_font, fill=SECONDARY, anchor="lm"
            )
        top = bottom + GAP

    draw.text((MARGIN + 20, top + 20), "在聊天中输入对应指令", font=note_font, fill=SECONDARY, anchor="lm")
    return convert_img_sync(canvas)


@to_thread
def _load_help() -> bytes:
    return render_help(HELP_DATA.read_bytes())


async def get_help() -> bytes | str:
    try:
        return await _load_help()
    except (OSError, DecodeError) as exc:
        logger.error(f"[AzUID] 帮助素材读取失败：{exc}")
        return "无法读取帮助素材，请管理员检查插件安装。"
