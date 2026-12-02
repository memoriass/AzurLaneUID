"""
公告卡片生成模块
生成美观的公告列表和详情卡片
"""

import asyncio
from typing import Any, Dict, Union
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont
from pydantic import JsonValue, TypeAdapter

from gsuid_core.logger import logger
from gsuid_core.utils.image.convert import convert_img

from .sources import WikiSource, WeiboSource, BilibiliSource
from .sources.base_source import BaseAnnouncementSource


@dataclass
class AnnouncementBatch:
    announcements: list[dict[str, JsonValue]]
    warnings: list[str]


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
        "title": try_load_font(24),
        "content": try_load_font(18),
        "time": try_load_font(14),
    }


# 加载字体
fonts = load_fonts()
TITLE_FONT = fonts["title"]
CONTENT_FONT = fonts["content"]
TIME_FONT = fonts["time"]

# 颜色配置
COLORS = {
    "background": "#f8f9fa",
    "card_bg": "#ffffff",
    "primary": "#4a90e2",
    "secondary": "#7b68ee",
    "success": "#28a745",
    "warning": "#ffc107",
    "danger": "#dc3545",
    "text_primary": "#212529",
    "text_secondary": "#6c757d",
    "border": "#dee2e6",
    "wiki": "#4ecdc4",
    "weibo": "#ff6b6b",
    "bilibili": "#00a1d6",
}

# 公告类型颜色
TYPE_COLORS = {
    "维护": COLORS["warning"],
    "活动": COLORS["success"],
    "新增": COLORS["primary"],
    "换装": COLORS["secondary"],
    "公告": COLORS["danger"],
    "动态": COLORS["text_secondary"],
    "视频": COLORS["bilibili"],
}


async def create_announcement_list() -> bytes:
    """创建公告列表卡片"""
    try:
        # 获取所有公告
        batch = await get_all_announcements()
        all_announcements = batch.announcements

        if not all_announcements:
            return await create_empty_announcement_card()

        # 按时间排序，取最新的20条
        timestamp = TypeAdapter(int)
        sorted_announcements = sorted(
            all_announcements,
            key=lambda item: timestamp.validate_python(item["publish_time"]) if "publish_time" in item else 0,
            reverse=True,
        )[:20]

        # 创建卡片
        card_width = 800
        header_height = 80
        item_height = 120
        footer_height = 70 if batch.warnings else 40
        padding = 20

        total_height = header_height + 10 + len(sorted_announcements) * (item_height + 5) + footer_height + padding * 2

        # 创建背景
        img = Image.new("RGB", (card_width, total_height), COLORS["background"])
        draw = ImageDraw.Draw(img)

        # 绘制标题
        y_offset = padding
        title_bg = Image.new("RGB", (card_width - padding * 2, header_height), COLORS["primary"])
        title_draw = ImageDraw.Draw(title_bg)

        title_text = "🚢 碧蓝航线公告中心"
        title_bbox = title_draw.textbbox((0, 0), title_text, TITLE_FONT)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (card_width - padding * 2 - title_width) // 2
        title_draw.text((title_x, 25), title_text, fill="white", font=TITLE_FONT)

        img.paste(title_bg, (padding, y_offset))
        y_offset += header_height + 10

        # 绘制公告列表
        for i, announcement in enumerate(sorted_announcements):
            item_card = create_announcement_item(announcement, card_width - padding * 2, item_height)
            img.paste(item_card, (padding, y_offset))
            y_offset += item_height + 5

        # 绘制页脚
        footer_text = (
            f"📊 共 {len(sorted_announcements)} 条公告 | 🕐 更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        draw.text(
            (padding + 10, y_offset + 10),
            footer_text,
            fill=COLORS["text_secondary"],
            font=TIME_FONT,
        )
        if batch.warnings:
            failed = "、".join(warning.split("：", 1)[0] for warning in batch.warnings)
            draw.text(
                (padding + 10, y_offset + 35),
                f"部分来源读取失败：{failed}，列表不完整",
                fill=COLORS["danger"],
                font=TIME_FONT,
            )

        return await convert_img(img)

    except Exception as e:
        logger.exception(f"创建公告列表失败: {e}")
        return await create_error_card("获取公告列表失败")


async def create_announcement_detail(announcement_id: str) -> Union[bytes, str]:
    """创建公告详情卡片"""
    try:
        # 获取所有公告
        batch = await get_all_announcements()
        all_announcements = batch.announcements

        # 查找指定公告
        target_announcement = None
        for announcement in all_announcements:
            if str(announcement.get("id", "")) == str(announcement_id):
                target_announcement = announcement
                break

        if not target_announcement:
            if batch.warnings:
                return "部分公告源读取失败，无法确认该 ID 是否存在，请稍后重试。"
            return "❌ 未找到指定的公告"

        # 创建详情卡片
        card_width = 800
        padding = 20

        # 计算内容高度
        content_height = calculate_content_height(target_announcement, card_width - padding * 2)
        total_height = content_height + padding * 2

        # 创建背景
        img = Image.new("RGB", (card_width, total_height), COLORS["background"])

        # 绘制内容
        y_offset = padding
        y_offset = draw_announcement_detail(img, target_announcement, padding, y_offset, card_width - padding * 2)

        return await convert_img(img)

    except Exception as e:
        logger.exception(f"创建公告详情失败: {e}")
        return f"❌ 创建公告详情失败: {str(e)}"


def create_announcement_item(announcement: Dict[str, Any], width: int, height: int) -> Image.Image:
    """创建单个公告条目"""
    # 创建卡片背景
    card = Image.new("RGB", (width, height), COLORS["card_bg"])
    draw = ImageDraw.Draw(card)

    # 绘制边框
    draw.rectangle([0, 0, width - 1, height - 1], outline=COLORS["border"], width=1)

    # 获取公告信息
    title = announcement.get("title", "未知公告")
    content = announcement.get("content", "")
    source = announcement.get("source", "unknown")
    announcement_type = announcement.get("type", "公告")
    publish_time = announcement.get("publish_time", 0)

    # 绘制数据源标签
    source_color = COLORS.get(source, COLORS["text_secondary"])
    source_text = {"wiki": "WIKI", "weibo": "微博", "bilibili": "B站"}.get(source, source.upper())
    draw.rectangle([10, 10, 60, 30], fill=source_color)
    draw.text((15, 15), source_text, fill="white", font=TIME_FONT)

    # 绘制类型标签
    type_color = TYPE_COLORS.get(announcement_type, COLORS["text_secondary"])
    draw.rectangle([70, 10, 120, 30], fill=type_color)
    draw.text((75, 15), announcement_type, fill="white", font=TIME_FONT)

    # 绘制标题
    title_y = 40
    draw.text((10, title_y), title[:50], fill=COLORS["text_primary"], font=TITLE_FONT)

    # 绘制内容摘要
    content_y = title_y + 30
    content_preview = content[:80] + "..." if len(content) > 80 else content
    draw.text(
        (10, content_y),
        content_preview,
        fill=COLORS["text_secondary"],
        font=CONTENT_FONT,
    )

    # 绘制时间
    time_str = datetime.fromtimestamp(publish_time).strftime("%m-%d %H:%M") if publish_time else "未知时间"
    time_y = height - 25
    draw.text((10, time_y), f"🕐 {time_str}", fill=COLORS["text_secondary"], font=TIME_FONT)

    # 绘制ID
    id_text = f"ID: {announcement.get('id', 'N/A')}"
    id_bbox = draw.textbbox((0, 0), id_text, TIME_FONT)
    id_width = id_bbox[2] - id_bbox[0]
    draw.text(
        (width - id_width - 10, time_y),
        id_text,
        fill=COLORS["text_secondary"],
        font=TIME_FONT,
    )

    return card


def draw_announcement_detail(img: Image.Image, announcement: Dict[str, Any], x: int, y: int, width: int) -> int:
    """绘制公告详情内容"""
    current_y = y

    # 绘制标题区域
    title_height = 60
    title_bg = Image.new("RGB", (width, title_height), COLORS["primary"])
    title_draw = ImageDraw.Draw(title_bg)

    title = announcement.get("title", "未知公告")
    title_draw.text((20, 20), title, fill="white", font=TITLE_FONT)

    img.paste(title_bg, (x, current_y))
    current_y += title_height + 10

    # 绘制信息栏
    info_height = 40
    info_bg = Image.new("RGB", (width, info_height), COLORS["card_bg"])
    info_draw = ImageDraw.Draw(info_bg)
    info_draw.rectangle([0, 0, width - 1, info_height - 1], outline=COLORS["border"], width=1)

    # 信息内容
    source = announcement.get("source", "unknown")
    announcement_type = announcement.get("type", "公告")
    publish_time = announcement.get("publish_time", 0)
    time_str = datetime.fromtimestamp(publish_time).strftime("%Y-%m-%d %H:%M") if publish_time else "未知时间"

    info_text = f"📍 来源: {source.upper()} | 🏷️ 类型: {announcement_type} | 🕐 时间: {time_str}"
    info_draw.text((10, 12), info_text, fill=COLORS["text_secondary"], font=CONTENT_FONT)

    img.paste(info_bg, (x, current_y))
    current_y += info_height + 10

    # 绘制内容
    content = announcement.get("content", "")
    if content:
        content_bg = Image.new("RGB", (width, 200), COLORS["card_bg"])
        content_draw = ImageDraw.Draw(content_bg)
        content_draw.rectangle([0, 0, width - 1, 199], outline=COLORS["border"], width=1)

        # 分行绘制内容
        lines = content.split("\n")
        line_y = 20
        for line in lines:
            if line_y > 160:  # 防止超出区域
                content_draw.text(
                    (10, line_y),
                    "...",
                    fill=COLORS["text_secondary"],
                    font=CONTENT_FONT,
                )
                break
            content_draw.text((10, line_y), line[:80], fill=COLORS["text_primary"], font=CONTENT_FONT)
            line_y += 25

        img.paste(content_bg, (x, current_y))
        current_y += 200 + 10

    return current_y


def calculate_content_height(announcement: Dict[str, Any], width: int) -> int:
    """计算内容高度"""
    base_height = 60 + 40 + 200 + 30  # 标题 + 信息栏 + 内容 + 间距
    return base_height


async def create_empty_announcement_card() -> bytes:
    """创建空公告卡片"""
    img = Image.new("RGB", (400, 200), COLORS["background"])
    draw = ImageDraw.Draw(img)

    text = "📭 暂无公告信息"
    bbox = draw.textbbox((0, 0), text, TITLE_FONT)
    text_width = bbox[2] - bbox[0]
    text_x = (400 - text_width) // 2

    draw.text((text_x, 90), text, fill=COLORS["text_secondary"], font=TITLE_FONT)

    return await convert_img(img)


async def create_error_card(error_msg: str) -> bytes:
    """创建错误卡片"""
    img = Image.new("RGB", (400, 200), COLORS["background"])
    draw = ImageDraw.Draw(img)

    text = f"❌ {error_msg}"
    bbox = draw.textbbox((0, 0), text, CONTENT_FONT)
    text_width = bbox[2] - bbox[0]
    text_x = (400 - text_width) // 2

    draw.text((text_x, 90), text, fill=COLORS["danger"], font=CONTENT_FONT)

    return await convert_img(img)


async def get_all_announcements() -> AnnouncementBatch:
    """获取所有数据源的公告"""
    all_announcements: list[dict[str, JsonValue]] = []

    # 创建数据源实例
    sources = [WikiSource(), WeiboSource(), BilibiliSource()]

    # 并发获取所有数据源的公告
    active = [source for source in sources if source.is_enabled()]

    async def get_source_announcements(src: BaseAnnouncementSource) -> list[dict[str, JsonValue]]:
        async with src:
            return TypeAdapter(list[dict[str, JsonValue]]).validate_python(await src.get_announcements())

    tasks = [get_source_announcements(source) for source in active]

    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for source, result in zip(active, results):
            if isinstance(result, list):
                all_announcements.extend(result)
            elif isinstance(result, Exception):
                logger.error(f"获取公告失败: {result}")
                source.errors.append("公告来源读取失败")

    warnings = [
        f"{source.source_name}：{'；'.join(dict.fromkeys(source.errors))}" for source in active if source.errors
    ]
    if not active:
        raise RuntimeError("未启用任何公告源")
    if not all_announcements and warnings:
        raise RuntimeError("公告来源读取失败，不能判断是否有新公告")
    return AnnouncementBatch(all_announcements, warnings)
