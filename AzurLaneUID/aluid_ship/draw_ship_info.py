"""
舰船信息卡片渲染模块
参考WutheringWavesUID和BlueArchiveUID的渲染风格
"""

import hashlib
from pathlib import Path
from typing import Any, Dict, Optional, Union

from PIL import Image, ImageDraw, ImageFont

from gsuid_core.logger import logger
from gsuid_core.models import Event

# from gsuid_core.utils.cache import gs_cache  # 暂时禁用缓存
from gsuid_core.utils.image.convert import convert_img
from gsuid_core.utils.image.image_tools import draw_pic_with_ring, get_event_avatar

from ..utils.api import api
from ..utils.error_reply import get_error_reply
from ..utils.resource_path import SHIP_CARD_PATH, SHIP_ICON_PATH
from .ship_data_parser import get_ship_card, get_ship_icon, parse_ship_data

# 资源路径
TEXT_PATH = Path(__file__).parent / "texture2d"
CACHE_PATH = (
    Path(__file__).parent.parent.parent.parent.parent
    / "data"
    / "AzurLaneUID"
    / "ship_cache"
)

# 确保缓存目录存在
CACHE_PATH.mkdir(parents=True, exist_ok=True)


# 字体配置
def load_fonts():
    """加载字体，支持多种字体回退"""
    import platform

    # 定义字体回退列表
    font_candidates = []

    system = platform.system()
    if system == "Windows":
        # Windows 系统字体
        font_candidates.extend(
            [
                "C:/Windows/Fonts/msyh.ttc",  # 微软雅黑
                "C:/Windows/Fonts/simhei.ttf",  # 黑体
                "C:/Windows/Fonts/simsun.ttc",  # 宋体
                "C:/Windows/Fonts/simkai.ttf",  # 楷体
            ]
        )
    elif system == "Darwin":  # macOS
        font_candidates.extend(
            [
                "/System/Library/Fonts/PingFang.ttc",
                "/System/Library/Fonts/Hiragino Sans GB.ttc",
                "/System/Library/Fonts/STHeiti Light.ttc",
            ]
        )
    else:  # Linux
        font_candidates.extend(
            [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
            ]
        )

    # 尝试加载字体
    def try_load_font(size):
        for font_path in font_candidates:
            try:
                if Path(font_path).exists():
                    return ImageFont.truetype(font_path, size)
            except Exception:
                continue

        # 如果都失败了，使用默认字体
        try:
            return ImageFont.load_default()
        except Exception:
            return None

    return {
        "title": try_load_font(32),
        "name": try_load_font(28),
        "info": try_load_font(22),
        "stat": try_load_font(18),
        "small": try_load_font(16),
    }


# 加载字体
fonts = load_fonts()
TITLE_FONT = fonts["title"]
NAME_FONT = fonts["name"]
INFO_FONT = fonts["info"]
STAT_FONT = fonts["stat"]
SMALL_FONT = fonts["small"]

# 颜色配置
COLORS = {
    "background": "#1a1a2e",
    "card_bg": "#16213e",
    "primary": "#0f3460",
    "secondary": "#533483",
    "accent": "#e94560",
    "text_primary": "#ffffff",
    "text_secondary": "#b8b8b8",
    "text_accent": "#ffd700",
    "border": "#2a2a3e",
    "stat_bg": "#0f1419",
    "skill_bg": "#1e2328",
    "rarity_colors": {
        "N": "#808080",
        "R": "#4169e1",
        "SR": "#9370db",
        "SSR": "#ffd700",
        "UR": "#ff6347",
    },
}

# 舰船类型颜色
SHIP_TYPE_COLORS = {
    "驱逐": "#4169e1",
    "轻巡": "#32cd32",
    "重巡": "#ff8c00",
    "战列": "#dc143c",
    "战巡": "#ff1493",
    "航母": "#9370db",
    "轻航": "#ba55d3",
    "潜艇": "#20b2aa",
    "重炮": "#b22222",
    "维修": "#90ee90",
}


async def draw_ship_info_card(ship_name: str, ev: Event) -> Union[bytes, str]:
    """
    绘制舰船信息卡片

    Args:
        ship_name: 舰船名称
        ev: 事件对象

    Returns:
        图片字节数据或错误信息
    """
    try:
        # 尝试通过别名获取正式舰船名称
        from ..utils.name_convert import alias_to_ship_name

        actual_ship_name = alias_to_ship_name(ship_name)
        if actual_ship_name:
            logger.info(f"通过别名 '{ship_name}' 找到舰船: {actual_ship_name}")
            ship_name = actual_ship_name

        logger.info(f"开始生成舰船信息卡片: {ship_name}")

        # 缓存功能暂时禁用
        # cache_key = f"ship_info_{hashlib.md5(ship_name.encode()).hexdigest()}"

        # 获取舰船数据
        ship_data = await api.search_ship(ship_name)
        if not ship_data:
            return get_error_reply("SHIP_NOT_FOUND")

        # 解析舰船数据
        parsed_data = await parse_ship_data(ship_data, ship_name)
        if not parsed_data:
            return get_error_reply("SHIP_DATA_ERROR")

        # 创建卡片
        card_img = await create_ship_card(parsed_data, ev)

        # 转换为字节数据
        result = await convert_img(card_img)

        # 缓存功能暂时禁用
        # await gs_cache.set(cache_key, result, ttl=3600)

        logger.info(f"成功生成舰船信息卡片: {ship_name}")
        return result

    except Exception as e:
        logger.exception(f"生成舰船信息卡片失败: {e}")
        return get_error_reply("SHIP_DATA_ERROR")


async def create_ship_card(ship_data: Dict[str, Any], ev: Event) -> Image.Image:
    """
    创建舰船信息卡片

    Args:
        ship_data: 舰船数据
        ev: 事件对象

    Returns:
        PIL图片对象
    """
    # 卡片尺寸
    card_width = 1000
    card_height = 800

    # 创建背景
    card_img = Image.new("RGB", (card_width, card_height), COLORS["background"])
    draw = ImageDraw.Draw(card_img)

    # 绘制背景渐变
    await draw_background_gradient(card_img)

    # 绘制主要内容区域
    content_bg = Image.new(
        "RGBA",
        (card_width - 40, card_height - 40),
        (*hex_to_rgb(COLORS["card_bg"]), 240),
    )
    card_img.paste(content_bg, (20, 20), content_bg)

    # 绘制舰船头像和基本信息
    await draw_ship_header(card_img, ship_data, ev)

    # 绘制舰船属性
    await draw_ship_stats(card_img, ship_data)

    # 绘制技能信息
    await draw_ship_skills(card_img, ship_data)

    # 绘制装备信息
    await draw_ship_equipment(card_img, ship_data)

    # 绘制页脚
    await draw_footer(card_img)

    return card_img


async def draw_background_gradient(img: Image.Image):
    """绘制背景渐变"""
    width, height = img.size
    draw = ImageDraw.Draw(img)

    # 创建渐变效果
    for y in range(height):
        alpha = int(255 * (1 - y / height * 0.3))
        color = (*hex_to_rgb(COLORS["primary"]), alpha)
        draw.line([(0, y), (width, y)], fill=color)


async def draw_ship_header(img: Image.Image, ship_data: Dict[str, Any], ev: Event):
    """绘制舰船头部信息"""
    draw = ImageDraw.Draw(img)

    # 舰船名称
    ship_name = ship_data.get("name", "未知舰船")
    name_bbox = draw.textbbox((0, 0), ship_name, NAME_FONT)
    name_width = name_bbox[2] - name_bbox[0]
    name_x = (img.width - name_width) // 2
    draw.text((name_x, 50), ship_name, fill=COLORS["text_primary"], font=NAME_FONT)

    # 舰船类型和稀有度
    ship_type = ship_data.get("type", "未知")
    ship_rarity = ship_data.get("rarity", "N")

    # 类型标签
    type_color = SHIP_TYPE_COLORS.get(ship_type, COLORS["secondary"])
    type_bg = Image.new("RGBA", (100, 30), (*hex_to_rgb(type_color), 200))
    type_draw = ImageDraw.Draw(type_bg)
    type_draw.text(
        (50, 15), ship_type, fill=COLORS["text_primary"], font=STAT_FONT, anchor="mm"
    )
    img.paste(type_bg, (50, 100), type_bg)

    # 稀有度标签
    rarity_color = COLORS["rarity_colors"].get(ship_rarity, COLORS["secondary"])
    rarity_bg = Image.new("RGBA", (80, 30), (*hex_to_rgb(rarity_color), 200))
    rarity_draw = ImageDraw.Draw(rarity_bg)
    rarity_draw.text(
        (40, 15), ship_rarity, fill=COLORS["text_primary"], font=STAT_FONT, anchor="mm"
    )
    img.paste(rarity_bg, (160, 100), rarity_bg)

    # 阵营信息
    faction = ship_data.get("faction", "未知")
    draw.text(
        (50, 140), f"阵营: {faction}", fill=COLORS["text_secondary"], font=INFO_FONT
    )

    # 舰船头像（如果有的话）
    try:
        ship_icon = await get_ship_icon(ship_data.get("id", ship_name))
        if ship_icon:
            ship_icon = ship_icon.resize((120, 120))
            img.paste(ship_icon, (img.width - 170, 80), ship_icon)
    except Exception as e:
        logger.warning(f"获取舰船头像失败: {e}")

    # 用户头像
    try:
        user_avatar, avatar_ring = await draw_pic_with_ring(ev, 60)
        if user_avatar:
            img.paste(user_avatar, (img.width - 80, 20), user_avatar)
        if avatar_ring:
            img.paste(avatar_ring, (img.width - 85, 15), avatar_ring)
    except Exception as e:
        logger.warning(f"获取用户头像失败: {e}")


async def draw_ship_stats(img: Image.Image, ship_data: Dict[str, Any]):
    """绘制舰船属性"""
    draw = ImageDraw.Draw(img)

    # 属性标题
    draw.text((50, 200), "📊 舰船属性", fill=COLORS["text_accent"], font=INFO_FONT)

    # 属性背景
    stats_bg = Image.new("RGBA", (900, 150), (*hex_to_rgb(COLORS["stat_bg"]), 180))
    img.paste(stats_bg, (50, 230), stats_bg)

    # 绘制属性信息
    stats = ship_data.get("stats", {})
    if stats:
        y_offset = 250
        for i, (stat_name, stat_value) in enumerate(stats.items()):
            x_offset = 70 + (i % 3) * 280
            if i > 0 and i % 3 == 0:
                y_offset += 40

            draw.text(
                (x_offset, y_offset),
                f"{stat_name}:",
                fill=COLORS["text_secondary"],
                font=STAT_FONT,
            )
            draw.text(
                (x_offset + 120, y_offset),
                str(stat_value),
                fill=COLORS["text_primary"],
                font=STAT_FONT,
            )
    else:
        draw.text(
            (70, 250), "暂无属性数据", fill=COLORS["text_secondary"], font=STAT_FONT
        )


async def draw_ship_skills(img: Image.Image, ship_data: Dict[str, Any]):
    """绘制技能信息"""
    draw = ImageDraw.Draw(img)

    # 技能标题
    draw.text((50, 400), "🎯 技能信息", fill=COLORS["text_accent"], font=INFO_FONT)

    # 技能背景
    skills_bg = Image.new("RGBA", (900, 120), (*hex_to_rgb(COLORS["skill_bg"]), 180))
    img.paste(skills_bg, (50, 430), skills_bg)

    # 绘制技能信息
    skills = ship_data.get("skills", [])
    if skills:
        y_offset = 450
        for i, skill in enumerate(skills[:3]):  # 最多显示3个技能
            skill_text = skill if len(skill) <= 60 else skill[:60] + "..."
            draw.text(
                (70, y_offset),
                f"• {skill_text}",
                fill=COLORS["text_primary"],
                font=STAT_FONT,
            )
            y_offset += 30
    else:
        draw.text(
            (70, 450), "暂无技能数据", fill=COLORS["text_secondary"], font=STAT_FONT
        )


async def draw_ship_equipment(img: Image.Image, ship_data: Dict[str, Any]):
    """绘制装备信息"""
    draw = ImageDraw.Draw(img)

    # 装备标题
    draw.text((50, 570), "⚙️ 推荐装备", fill=COLORS["text_accent"], font=INFO_FONT)

    # 装备背景
    equipment_bg = Image.new("RGBA", (900, 80), (*hex_to_rgb(COLORS["skill_bg"]), 180))
    img.paste(equipment_bg, (50, 600), equipment_bg)

    # 绘制装备信息
    equipment = ship_data.get("equipment", [])
    if equipment:
        y_offset = 620
        for i, equip in enumerate(equipment[:2]):  # 最多显示2个装备
            equip_text = equip if len(equip) <= 40 else equip[:40] + "..."
            draw.text(
                (70, y_offset),
                f"• {equip_text}",
                fill=COLORS["text_primary"],
                font=STAT_FONT,
            )
            y_offset += 25
    else:
        draw.text(
            (70, 620), "暂无装备推荐", fill=COLORS["text_secondary"], font=STAT_FONT
        )


async def draw_footer(img: Image.Image):
    """绘制页脚"""
    draw = ImageDraw.Draw(img)

    # 页脚背景
    footer_bg = Image.new(
        "RGBA", (img.width, 40), (*hex_to_rgb(COLORS["primary"]), 200)
    )
    img.paste(footer_bg, (0, img.height - 40), footer_bg)

    # 页脚文字
    footer_text = "AzurLaneUID - 碧蓝航线舰船查询"
    text_bbox = draw.textbbox((0, 0), footer_text, SMALL_FONT)
    text_width = text_bbox[2] - text_bbox[0]
    text_x = (img.width - text_width) // 2
    draw.text(
        (text_x, img.height - 25),
        footer_text,
        fill=COLORS["text_secondary"],
        font=SMALL_FONT,
    )


def hex_to_rgb(hex_color: str) -> tuple:
    """将十六进制颜色转换为RGB"""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))
