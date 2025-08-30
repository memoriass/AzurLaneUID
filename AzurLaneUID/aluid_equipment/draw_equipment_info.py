"""
装备信息卡片渲染模块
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
from ..utils.resource_path import EQUIPMENT_ICON_PATH
from .equipment_data_parser import get_equipment_icon, parse_equipment_data

# 资源路径
TEXT_PATH = Path(__file__).parent / "texture2d"
CACHE_PATH = (
    Path(__file__).parent.parent.parent.parent.parent
    / "data"
    / "AzurLaneUID"
    / "equipment_cache"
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
    "background": "#0f1419",
    "card_bg": "#1e2328",
    "primary": "#3c4043",
    "secondary": "#5f6368",
    "accent": "#8ab4f8",
    "text_primary": "#ffffff",
    "text_secondary": "#9aa0a6",
    "text_accent": "#fdd663",
    "border": "#3c4043",
    "stat_bg": "#2d3748",
    "skill_bg": "#1a202c",
    "rarity_colors": {
        "T1": "#808080",
        "T2": "#4169e1",
        "T3": "#9370db",
        "T4": "#ffd700",
        "T5": "#ff6347",
    },
}

# 装备类型颜色
EQUIPMENT_TYPE_COLORS = {
    "主炮": "#dc143c",
    "副炮": "#ff8c00",
    "鱼雷": "#4169e1",
    "防空炮": "#32cd32",
    "战斗机": "#9370db",
    "轰炸机": "#ff1493",
    "攻击机": "#ba55d3",
    "设备": "#20b2aa",
    "对空雷达": "#90ee90",
    "对海雷达": "#87ceeb",
}


async def draw_equipment_info_card(equipment_name: str, ev: Event) -> Union[bytes, str]:
    """
    绘制装备信息卡片

    Args:
        equipment_name: 装备名称
        ev: 事件对象

    Returns:
        图片字节数据或错误信息
    """
    try:
        # 尝试通过别名获取正式装备名称
        from ..utils.name_convert import alias_to_equipment_name

        actual_equipment_name = alias_to_equipment_name(equipment_name)
        if actual_equipment_name:
            logger.info(
                f"通过别名 '{equipment_name}' 找到装备: {actual_equipment_name}"
            )
            equipment_name = actual_equipment_name

        logger.info(f"开始生成装备信息卡片: {equipment_name}")

        # 缓存功能暂时禁用
        # cache_key = f"equipment_info_{hashlib.md5(equipment_name.encode()).hexdigest()}"

        # 获取装备数据（从本地JSON）
        equipment_data = await api.get_wiki_augment_index(equipment_name)
        if isinstance(equipment_data, int) or not equipment_data:
            return get_error_reply("EQUIPMENT_NOT_FOUND")

        # 解析装备数据
        parsed_data = await parse_equipment_data(equipment_data, equipment_name)
        if not parsed_data:
            return get_error_reply("EQUIPMENT_DATA_ERROR")

        # 创建卡片
        card_img = await create_equipment_card(parsed_data, ev)

        # 转换为字节数据
        result = await convert_img(card_img)

        # 缓存功能暂时禁用
        # await gs_cache.set(cache_key, result, ttl=3600)

        logger.info(f"成功生成装备信息卡片: {equipment_name}")
        return result

    except Exception as e:
        logger.exception(f"生成装备信息卡片失败: {e}")
        return get_error_reply("EQUIPMENT_DATA_ERROR")


async def create_equipment_card(
    equipment_data: Dict[str, Any], ev: Event
) -> Image.Image:
    """
    创建装备信息卡片

    Args:
        equipment_data: 装备数据
        ev: 事件对象

    Returns:
        PIL图片对象
    """
    # 卡片尺寸
    card_width = 900
    card_height = 700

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

    # 绘制装备头像和基本信息
    await draw_equipment_header(card_img, equipment_data, ev)

    # 绘制装备属性
    await draw_equipment_stats(card_img, equipment_data)

    # 绘制装备效果
    await draw_equipment_effects(card_img, equipment_data)

    # 绘制适用舰船
    await draw_suitable_ships(card_img, equipment_data)

    # 绘制获取方式
    await draw_obtain_info(card_img, equipment_data)

    # 绘制页脚
    await draw_footer(card_img)

    return card_img


async def draw_background_gradient(img: Image.Image):
    """绘制背景渐变"""
    width, height = img.size
    draw = ImageDraw.Draw(img)

    # 创建渐变效果
    for y in range(height):
        alpha = int(255 * (1 - y / height * 0.2))
        color = (*hex_to_rgb(COLORS["primary"]), alpha)
        draw.line([(0, y), (width, y)], fill=color)


async def draw_equipment_header(
    img: Image.Image, equipment_data: Dict[str, Any], ev: Event
):
    """绘制装备头部信息"""
    draw = ImageDraw.Draw(img)

    # 装备名称
    equipment_name = equipment_data.get("name", "未知装备")
    name_bbox = draw.textbbox((0, 0), equipment_name, NAME_FONT)
    name_width = name_bbox[2] - name_bbox[0]
    name_x = (img.width - name_width) // 2
    draw.text((name_x, 50), equipment_name, fill=COLORS["text_primary"], font=NAME_FONT)

    # 装备类型和稀有度
    equipment_type = equipment_data.get("type", "未知")
    equipment_rarity = equipment_data.get("rarity", "T1")

    # 类型标签
    type_color = EQUIPMENT_TYPE_COLORS.get(equipment_type, COLORS["secondary"])
    type_bg = Image.new("RGBA", (120, 30), (*hex_to_rgb(type_color), 200))
    type_draw = ImageDraw.Draw(type_bg)
    type_draw.text(
        (60, 15),
        equipment_type,
        fill=COLORS["text_primary"],
        font=STAT_FONT,
        anchor="mm",
    )
    img.paste(type_bg, (50, 100), type_bg)

    # 稀有度标签
    rarity_color = COLORS["rarity_colors"].get(equipment_rarity, COLORS["secondary"])
    rarity_bg = Image.new("RGBA", (80, 30), (*hex_to_rgb(rarity_color), 200))
    rarity_draw = ImageDraw.Draw(rarity_bg)
    rarity_draw.text(
        (40, 15),
        equipment_rarity,
        fill=COLORS["text_primary"],
        font=STAT_FONT,
        anchor="mm",
    )
    img.paste(rarity_bg, (180, 100), rarity_bg)

    # 装备图标（如果有的话）
    try:
        equipment_icon = await get_equipment_icon(
            equipment_data.get("id", equipment_name)
        )
        if equipment_icon:
            equipment_icon = equipment_icon.resize((100, 100))
            img.paste(equipment_icon, (img.width - 150, 80), equipment_icon)
    except Exception as e:
        logger.warning(f"获取装备图标失败: {e}")

    # 用户头像
    try:
        user_avatar, avatar_ring = await draw_pic_with_ring(ev, 60)
        if user_avatar:
            img.paste(user_avatar, (img.width - 80, 20), user_avatar)
        if avatar_ring:
            img.paste(avatar_ring, (img.width - 85, 15), avatar_ring)
    except Exception as e:
        logger.warning(f"获取用户头像失败: {e}")


async def draw_equipment_stats(img: Image.Image, equipment_data: Dict[str, Any]):
    """绘制装备属性"""
    draw = ImageDraw.Draw(img)

    # 属性标题
    draw.text((50, 160), "📊 装备属性", fill=COLORS["text_accent"], font=INFO_FONT)

    # 属性背景
    stats_bg = Image.new("RGBA", (800, 120), (*hex_to_rgb(COLORS["stat_bg"]), 180))
    img.paste(stats_bg, (50, 190), stats_bg)

    # 绘制属性信息
    stats = equipment_data.get("stats", {})
    if stats:
        y_offset = 210
        for i, (stat_name, stat_value) in enumerate(stats.items()):
            x_offset = 70 + (i % 3) * 250
            if i > 0 and i % 3 == 0:
                y_offset += 35

            draw.text(
                (x_offset, y_offset),
                f"{stat_name}:",
                fill=COLORS["text_secondary"],
                font=STAT_FONT,
            )
            draw.text(
                (x_offset + 100, y_offset),
                str(stat_value),
                fill=COLORS["text_primary"],
                font=STAT_FONT,
            )
    else:
        draw.text(
            (70, 210), "暂无属性数据", fill=COLORS["text_secondary"], font=STAT_FONT
        )


async def draw_equipment_effects(img: Image.Image, equipment_data: Dict[str, Any]):
    """绘制装备效果"""
    draw = ImageDraw.Draw(img)

    # 效果标题
    draw.text((50, 330), "✨ 装备效果", fill=COLORS["text_accent"], font=INFO_FONT)

    # 效果背景
    effects_bg = Image.new("RGBA", (800, 100), (*hex_to_rgb(COLORS["skill_bg"]), 180))
    img.paste(effects_bg, (50, 360), effects_bg)

    # 绘制效果信息
    effects = equipment_data.get("effects", [])
    description = equipment_data.get("description", "")

    if effects or description:
        y_offset = 380
        if description:
            desc_text = (
                description if len(description) <= 80 else description[:80] + "..."
            )
            draw.text(
                (70, y_offset), desc_text, fill=COLORS["text_primary"], font=STAT_FONT
            )
            y_offset += 25

        for effect in effects[:2]:  # 最多显示2个效果
            effect_text = effect if len(effect) <= 60 else effect[:60] + "..."
            draw.text(
                (70, y_offset),
                f"• {effect_text}",
                fill=COLORS["text_primary"],
                font=STAT_FONT,
            )
            y_offset += 25
    else:
        draw.text(
            (70, 380), "暂无效果描述", fill=COLORS["text_secondary"], font=STAT_FONT
        )


async def draw_suitable_ships(img: Image.Image, equipment_data: Dict[str, Any]):
    """绘制适用舰船"""
    draw = ImageDraw.Draw(img)

    # 适用舰船标题
    draw.text((50, 480), "🚢 适用舰船", fill=COLORS["text_accent"], font=INFO_FONT)

    # 适用舰船背景
    ships_bg = Image.new("RGBA", (800, 60), (*hex_to_rgb(COLORS["skill_bg"]), 180))
    img.paste(ships_bg, (50, 510), ships_bg)

    # 绘制适用舰船信息
    suitable_ships = equipment_data.get("suitable_ships", [])
    if suitable_ships:
        ships_text = "、".join(suitable_ships[:6])  # 最多显示6个舰船类型
        if len(ships_text) > 60:
            ships_text = ships_text[:60] + "..."
        draw.text((70, 530), ships_text, fill=COLORS["text_primary"], font=STAT_FONT)
    else:
        draw.text((70, 530), "通用装备", fill=COLORS["text_secondary"], font=STAT_FONT)


async def draw_obtain_info(img: Image.Image, equipment_data: Dict[str, Any]):
    """绘制获取方式"""
    draw = ImageDraw.Draw(img)

    # 获取方式标题
    draw.text((50, 590), "💎 获取方式", fill=COLORS["text_accent"], font=INFO_FONT)

    # 获取方式背景
    obtain_bg = Image.new("RGBA", (800, 40), (*hex_to_rgb(COLORS["skill_bg"]), 180))
    img.paste(obtain_bg, (50, 620), obtain_bg)

    # 绘制获取方式信息
    obtain_method = equipment_data.get("obtain_method", "未知")
    draw.text((70, 635), obtain_method, fill=COLORS["text_primary"], font=STAT_FONT)


async def draw_footer(img: Image.Image):
    """绘制页脚"""
    draw = ImageDraw.Draw(img)

    # 页脚背景
    footer_bg = Image.new(
        "RGBA", (img.width, 40), (*hex_to_rgb(COLORS["primary"]), 200)
    )
    img.paste(footer_bg, (0, img.height - 40), footer_bg)

    # 页脚文字
    footer_text = "AzurLaneUID - 碧蓝航线装备查询"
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
