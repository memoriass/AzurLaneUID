from typing import Dict, Optional
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from gsuid_core.logger import logger
from gsuid_core.utils.fonts.fonts import core_font
from gsuid_core.utils.image.convert import convert_img
from gsuid_core.utils.image.image_tools import crop_center_img

from ..utils.resource_path import BG_RESOURCE_PATH, AUGMENT_ICON_PATH

# 颜色定义
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
BLUE = (70, 130, 180)
GREEN = (100, 255, 100)  # 更亮的绿色，适合白色背景
ORANGE = (255, 180, 50)  # 更亮的橙色，适合白色背景

# 毛玻璃效果颜色
GLASS_BG = (255, 255, 255, 180)  # 半透明白色
GLASS_BORDER = (255, 255, 255, 100)  # 更透明的边框

# 布局常量
CARD_WIDTH = 800
CARD_HEIGHT = 750  # 增加高度以容纳调整后的栏位
ICON_SIZE = 120
COLUMN_WIDTH = 180
COLUMN_HEIGHT = 300
MARGIN = 20
TEXT_SECTION_HEIGHT = 180  # 文本栏位高度（增加上下宽度）
STATS_SECTION_HEIGHT = 200  # 属性栏位高度
ICON_OFFSET_X = 30  # 图标右移偏移量

# 计算下方栏位的布局参数
STATS_START_X = MARGIN + ICON_SIZE + ICON_OFFSET_X + 40  # 属性栏起始X位置
ICON_LEFT_BOUNDARY = MARGIN + ICON_OFFSET_X  # UI图片（图标）左边界
SECOND_COLUMN_RIGHT = STATS_START_X + COLUMN_WIDTH + 10 + COLUMN_WIDTH  # 第二栏右边界
TEXT_SECTION_LEFT = ICON_LEFT_BOUNDARY  # 下方栏位左边界（对齐UI图片左边界）
TEXT_SECTION_WIDTH = SECOND_COLUMN_RIGHT - TEXT_SECTION_LEFT  # 下方栏位宽度


class AugmentStatsRenderer:
    """兵装属性渲染器"""

    def __init__(self, icon_path: Optional[Path] = None):
        self.bg_path = BG_RESOURCE_PATH
        self.icon_path = icon_path

    def _get_background(self) -> Image.Image:
        """获取背景图片并应用虚化效果"""
        # 尝试从bg文件夹获取背景图片
        if self.bg_path.exists():
            bg_files = list(self.bg_path.glob("*.png")) + list(self.bg_path.glob("*.jpg"))
            if bg_files:
                bg_img = Image.open(bg_files[0]).convert("RGBA")
                bg_img = crop_center_img(bg_img, CARD_WIDTH, CARD_HEIGHT)
                # 应用高斯模糊实现虚化效果
                bg_img = bg_img.filter(ImageFilter.GaussianBlur(radius=3))
                return bg_img

        # 如果没有背景图片，创建默认背景
        bg = Image.new("RGBA", (CARD_WIDTH, CARD_HEIGHT), (240, 248, 255, 255))

        # 添加渐变效果
        draw = ImageDraw.Draw(bg)
        for i in range(CARD_HEIGHT):
            alpha = int(255 * (1 - i / CARD_HEIGHT * 0.3))
            color = (240, 248, 255, alpha)
            draw.line([(0, i), (CARD_WIDTH, i)], fill=color)

        # 对默认背景也应用轻微模糊
        bg = bg.filter(ImageFilter.GaussianBlur(radius=1))
        return bg

    def _get_augment_icon(self, augment_name: str) -> Image.Image:
        """获取兵装图标"""
        if self.icon_path is not None:
            try:
                with Image.open(self.icon_path) as source:
                    return crop_center_img(source.convert("RGBA"), ICON_SIZE, ICON_SIZE)
            except OSError as exc:
                logger.warning(f"[AzUID] 本地兵装图标读取失败: {self.icon_path} | {exc}")

        # 尝试从AUGMENT_ICON_PATH获取图标
        possible_names = [
            f"{augment_name}.png",
            f"{augment_name}.jpg",
            f"{augment_name.replace(' ', '_')}.png",
            f"{augment_name.replace(' ', '_')}.jpg",
        ]

        for name in possible_names:
            icon_path = AUGMENT_ICON_PATH / name
            if icon_path.exists():
                icon = Image.open(icon_path).convert("RGBA")
                return crop_center_img(icon, ICON_SIZE, ICON_SIZE)

        # 如果没有找到图标，创建默认图标
        icon = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (200, 200, 200, 255))
        draw = ImageDraw.Draw(icon)

        # 绘制简单的兵装图标
        draw.rounded_rectangle(
            [10, 10, ICON_SIZE - 10, ICON_SIZE - 10],
            radius=15,
            fill=BLUE,
            outline=BLACK,
            width=2,
        )

        # 添加文字
        font = core_font(20)
        text = "兵装"
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        text_x = (ICON_SIZE - text_width) // 2
        text_y = (ICON_SIZE - text_height) // 2
        draw.text((text_x, text_y), text, fill=WHITE, font=font)

        return icon

    def _create_glass_effect(self, width: int, height: int) -> Image.Image:
        """创建毛玻璃效果背景"""
        # 创建半透明白色背景
        glass = Image.new("RGBA", (width, height), GLASS_BG)

        # 添加微妙的渐变效果
        draw = ImageDraw.Draw(glass)
        for i in range(height):
            alpha = int(180 - i / height * 30)  # 从180到150的渐变
            color = (255, 255, 255, alpha)
            draw.line([(0, i), (width, i)], fill=color)

        return glass

    def _draw_stat_column(
        self,
        draw,
        x: int,
        y: int,
        stat_name: str,
        stats: Dict[str, int],
        img: Image.Image,
    ) -> None:
        """绘制单个属性栏（带毛玻璃效果）"""
        # 创建毛玻璃背景
        glass_bg = self._create_glass_effect(COLUMN_WIDTH, STATS_SECTION_HEIGHT)

        # 绘制圆角矩形边框
        glass_draw = ImageDraw.Draw(glass_bg)
        glass_draw.rounded_rectangle(
            [0, 0, COLUMN_WIDTH - 1, STATS_SECTION_HEIGHT - 1],
            radius=15,
            outline=GLASS_BORDER,
            width=2,
        )

        # 将毛玻璃背景粘贴到主图像
        img.paste(glass_bg, (x, y), glass_bg)

        # 栏位标题
        title_font = core_font(24)
        draw.text(
            (x + COLUMN_WIDTH // 2, y + 15),
            stat_name,
            fill=WHITE,
            font=title_font,
            anchor="mt",
        )

        # 属性值
        value_font = core_font(18)
        small_font = core_font(14)

        # 初始值
        initial_value = stats.get("initial", 0)
        draw.text((x + 15, y + 55), "初始", fill=WHITE, font=small_font)
        draw.text(
            (x + COLUMN_WIDTH - 15, y + 55),
            str(initial_value),
            fill=WHITE,
            font=value_font,
            anchor="rt",
        )

        # 强化+10值
        enhanced_value = stats.get("enhanced", 0)
        draw.text((x + 15, y + 90), "强化+10(满)", fill=WHITE, font=small_font)
        draw.text(
            (x + COLUMN_WIDTH - 15, y + 90),
            str(enhanced_value),
            fill=GREEN,
            font=value_font,
            anchor="rt",
        )

        # 改装加成值
        retrofit_value = stats.get("retrofit", 0)
        draw.text((x + 15, y + 125), "改装加成(满)", fill=WHITE, font=small_font)
        draw.text(
            (x + COLUMN_WIDTH - 15, y + 125),
            str(retrofit_value),
            fill=ORANGE,
            font=value_font,
            anchor="rt",
        )

    def _draw_text_section(
        self,
        draw,
        x: int,
        y: int,
        width: int,
        title: str,
        content: str,
        img: Image.Image,
    ) -> None:
        """绘制文本栏位（标题居中，下方为描述，带毛玻璃效果）"""
        # 创建毛玻璃背景
        glass_bg = self._create_glass_effect(width, TEXT_SECTION_HEIGHT)

        # 绘制圆角矩形边框
        glass_draw = ImageDraw.Draw(glass_bg)
        glass_draw.rounded_rectangle(
            [0, 0, width - 1, TEXT_SECTION_HEIGHT - 1],
            radius=15,
            outline=GLASS_BORDER,
            width=2,
        )

        # 将毛玻璃背景粘贴到主图像
        img.paste(glass_bg, (x, y), glass_bg)

        # 绘制标题（居中显示）
        title_font = core_font(22)
        draw.text((x + width // 2, y + 20), title, fill=WHITE, font=title_font, anchor="mt")

        # 绘制内容（支持自动换行，位置下移）
        content_font = core_font(16)
        self._draw_wrapped_text(
            draw,
            content,
            x + 15,
            y + 55,
            width - 30,
            TEXT_SECTION_HEIGHT - 70,
            content_font,
        )

    def _draw_wrapped_text(self, draw, text: str, x: int, y: int, max_width: int, max_height: int, font) -> None:
        """绘制自动换行的文本，支持中文和精确宽度计算"""
        if not text:
            return

        lines = []
        current_line = ""

        # 逐字符处理，更适合中文文本
        for char in text:
            test_line = current_line + char
            bbox = draw.textbbox((0, 0), test_line, font=font)
            text_width = bbox[2] - bbox[0]

            if text_width <= max_width:
                current_line = test_line
            else:
                # 当前行已满，换行
                if current_line:
                    lines.append(current_line)
                    current_line = char
                else:
                    # 单个字符就超宽（不太可能），强制添加
                    lines.append(char)
                    current_line = ""

        # 添加最后一行
        if current_line:
            lines.append(current_line)

        # 计算行高，根据字体大小动态调整
        bbox = draw.textbbox((0, 0), "测试", font=font)
        line_height = bbox[3] - bbox[1] + 4  # 字体高度 + 4像素行间距

        # 绘制文本行
        for i, line in enumerate(lines):
            line_y = y + i * line_height
            if line_y + line_height > y + max_height:
                break  # 超出最大高度，停止绘制
            draw.text((x, line_y), line, fill=WHITE, font=font)

    def render_augment_card(
        self,
        augment_name: str,
        augment_stats: Dict[str, Dict[str, int]],
        augment_effect: str = "",
        skill_enhancement: str = "",
        effect_type: str = "",
        skill_type: str = "",
    ) -> Image.Image:
        """渲染兵装卡片

        Args:
            augment_name: 兵装名称
            augment_stats: 兵装属性数据，格式如：
                {
                    "航空": {"initial": 17, "enhanced": 25, "retrofit": 10},
                    "命中": {"initial": 15, "enhanced": 22, "retrofit": 8},
                    "防空": {"initial": 12, "enhanced": 18, "retrofit": 6}
                }
            augment_effect: 兵装效果描述
            skill_enhancement: 技能强化描述
            effect_type: 兵装效果类型（如"守卫压制-航空"）
            skill_type: 技能强化类型（如"装甲空母+"）
        """
        # 创建背景
        img = self._get_background()
        draw = ImageDraw.Draw(img)

        # 绘制属性栏（只显示前两栏）
        stats_list = list(augment_stats.items())
        start_x = MARGIN + ICON_SIZE + ICON_OFFSET_X + 40
        start_y = MARGIN + 20

        # 绘制兵装图标（下调与属性栏平齐）
        icon = self._get_augment_icon(augment_name)
        icon_x = MARGIN + ICON_OFFSET_X
        icon_y = start_y + (STATS_SECTION_HEIGHT - ICON_SIZE) // 2  # 垂直居中对齐
        img.paste(icon, (icon_x, icon_y), icon)

        # 绘制兵装名称（与图标中心对齐，下调）
        name_font = core_font(28)
        name_x = icon_x + ICON_SIZE // 2
        name_y = icon_y + ICON_SIZE + 10
        draw.text(
            (name_x, name_y),
            augment_name,
            fill=WHITE,
            font=name_font,
            anchor="mt",
        )

        # 只显示前两个属性栏
        for i, (stat_name, stats) in enumerate(stats_list[:2]):
            column_x = start_x + i * (COLUMN_WIDTH + 10)
            self._draw_stat_column(draw, column_x, start_y, stat_name, stats, img)

        # 绘制兵装效果栏位（右侧与第二栏平齐，左侧收缩，增加高度）
        effect_y = start_y + STATS_SECTION_HEIGHT + 10
        self._draw_text_section(
            draw,
            TEXT_SECTION_LEFT,  # 使用收缩后的左边界
            effect_y,
            TEXT_SECTION_WIDTH,  # 使用计算后的宽度
            effect_type,  # 使用解析出的效果类型名称
            augment_effect,
            img,
        )

        # 绘制技能强化栏位（与兵装效果栏位相同的布局）
        skill_y = effect_y + TEXT_SECTION_HEIGHT + 10
        self._draw_text_section(
            draw,
            TEXT_SECTION_LEFT,  # 使用收缩后的左边界
            skill_y,
            TEXT_SECTION_WIDTH,  # 使用计算后的宽度
            skill_type,  # 使用解析出的技能类型名称
            skill_enhancement,
            img,
        )

        return img


async def draw_augment_info(
    augment_name: str,
    augment_stats: Dict[str, Dict[str, int]],
    augment_effect: str = "",
    skill_enhancement: str = "",
    effect_type: str = "",
    skill_type: str = "",
    icon_path: Optional[Path] = None,
) -> Optional[bytes]:
    """绘制兵装信息图片

    Args:
        augment_name: 兵装名称
        augment_stats: 解析后的兵装属性数据
        augment_effect: 兵装效果描述
        skill_enhancement: 技能强化描述
        effect_type: 兵装效果类型
        skill_type: 技能强化类型
        icon_path: 当前 Wiki 快照中的兵装图标路径

    Returns:
        渲染后的图片字节数据
    """
    try:
        # 使用传入的属性数据
        renderer = AugmentStatsRenderer(icon_path)
        img = renderer.render_augment_card(
            augment_name,
            augment_stats,
            augment_effect,
            skill_enhancement,
            effect_type,
            skill_type,
        )

        return await convert_img(img)

    except Exception as e:
        print(f"绘制兵装信息时出错: {e}")
        return None


def parse_augment_stats(augment_data: Dict) -> Dict[str, Dict[str, int]]:
    """解析兵装数据，提取属性值

    Args:
        augment_data: API返回的兵装数据

    Returns:
        解析后的属性数据
    """
    # TODO: 根据实际API数据结构实现解析逻辑
    # 这里是示例实现，需要根据实际数据调整

    stats = {}

    # 示例：假设API返回的数据包含属性信息
    if "attributes" in augment_data:
        for attr in augment_data["attributes"]:
            attr_name = attr.get("name", "")
            if attr_name:
                stats[attr_name] = {
                    "initial": attr.get("base_value", 0),
                    "enhanced": attr.get("max_value", 0),
                    "retrofit": attr.get("retrofit_bonus", 0),
                }

    return stats
