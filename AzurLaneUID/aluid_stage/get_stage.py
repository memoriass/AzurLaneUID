"""
碧蓝航线地图关卡查询模块
按照BAUID格式实现地图关卡信息查询
"""

import io
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

from gsuid_core.utils.fonts.fonts import core_font

from ..utils.alias import convert_alias
from ..utils.map import get_chapter_stages, get_stage_info, is_valid_stage


async def get_stage_img(stage_name: str) -> Optional[bytes]:
    """
    获取地图关卡信息图片

    Args:
        stage_name: 地图关卡名称

    Returns:
        地图关卡信息图片的字节数据，如果失败返回None
    """
    # 使用通用别名转换接口
    stage_name = convert_alias(stage_name, "stage")

    # 验证关卡是否有效
    if not is_valid_stage(stage_name):
        print(f"❌ 未找到关卡: {stage_name}")
        return None

    # 获取关卡信息
    stage_info = get_stage_info(stage_name)
    if not stage_info:
        print(f"❌ 获取关卡信息失败: {stage_name}")
        return None

    try:
        # 创建图片
        img = await _create_stage_info_image(stage_info)

        # 转换为字节数据
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        return img_bytes.getvalue()

    except Exception as e:
        print(f"❌ 生成关卡图片失败: {e}")
        return None


async def _create_stage_info_image(stage_info: dict) -> Image.Image:
    """
    创建地图关卡信息图片 - 参照碧蓝航线游戏界面风格设计

    Args:
        stage_info: 关卡信息字典

    Returns:
        PIL图片对象
    """
    # 图片尺寸 - 游戏界面风格
    width = 1200
    height = 800

    # 创建深蓝色背景，模拟游戏海洋主题
    img = Image.new("RGB", (width, height), color="#1e3a5f")
    draw = ImageDraw.Draw(img)

    # 使用gsuid_core字体系统
    title_font = core_font(48)
    subtitle_font = core_font(32)
    content_font = core_font(24)
    small_font = core_font(18)

    # 碧蓝航线游戏风格色彩
    card_bg = "#2a4a6b"  # 卡片背景
    header_bg = "#3d5a7a"  # 标题背景
    border_color = "#5a7a9a"  # 边框色
    text_color = "#ffffff"  # 白色文字
    accent_color = "#4a9eff"  # 蓝色强调
    normal_color = "#4ade80"  # 绿色（普通）
    hard_color = "#f87171"  # 红色（困难）
    gold_color = "#fbbf24"  # 金色

    # 绘制顶部标题栏
    header_height = 120
    draw.rectangle([0, 0, width, header_height], fill=header_bg)
    draw.rectangle([0, header_height - 3, width, header_height], fill=accent_color)

    # 主标题
    stage_title = f"{stage_info['name']}"
    if stage_info.get("is_hard"):
        stage_title += " [困难]"
        title_color = hard_color
    else:
        title_color = text_color

    title_bbox = draw.textbbox((0, 0), stage_title, font=title_font)
    title_width = title_bbox[2] - title_bbox[0]
    title_x = (width - title_width) // 2
    draw.text((title_x, 25), stage_title, fill=title_color, font=title_font)

    # 副标题 - 章节信息
    subtitle = f"第{stage_info['chapter']}章 - {stage_info['stage']}"
    subtitle_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
    subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
    subtitle_x = (width - subtitle_width) // 2
    draw.text((subtitle_x, 75), subtitle, fill=accent_color, font=subtitle_font)

    # 绘制主要信息卡片
    card_start_y = header_height + 30
    card_margin = 40
    card_width = width - 2 * card_margin
    card_height = 280

    # 主信息卡片背景
    draw.rounded_rectangle(
        [
            card_margin,
            card_start_y,
            card_margin + card_width,
            card_start_y + card_height,
        ],
        radius=15,
        fill=card_bg,
        outline=border_color,
        width=2,
    )

    # 卡片标题
    card_title_y = card_start_y + 20
    draw.text(
        (card_margin + 30, card_title_y),
        "关卡信息",
        fill=gold_color,
        font=subtitle_font,
    )

    # 信息项目
    info_start_y = card_title_y + 50
    left_col_x = card_margin + 50
    right_col_x = card_margin + card_width // 2 + 50
    line_height = 40

    # 左列信息
    left_info = [
        ("关卡名称", stage_info["name"]),
        ("关卡编号", stage_info["id"]),
        ("所属章节", f"第{stage_info['chapter']}章"),
        ("关卡序号", f"第{stage_info['stage']}节"),
    ]

    # 右列信息
    right_info = [
        ("难度等级", stage_info["difficulty"]),
        ("关卡类型", "主线关卡"),
        ("推荐等级", "根据舰队实力"),
        ("掉落奖励", "经验、装备等"),
    ]

    # 绘制左列
    current_y = info_start_y
    for label, value in left_info:
        # 标签
        draw.text(
            (left_col_x, current_y), f"{label}:", fill=accent_color, font=content_font
        )

        # 值
        value_color = text_color
        if label == "难度等级":
            value_color = hard_color if stage_info.get("is_hard") else normal_color
        elif label == "关卡名称":
            value_color = gold_color

        draw.text(
            (left_col_x + 120, current_y),
            str(value),
            fill=value_color,
            font=content_font,
        )
        current_y += line_height

    # 绘制右列
    current_y = info_start_y
    for label, value in right_info:
        # 标签
        draw.text(
            (right_col_x, current_y), f"{label}:", fill=accent_color, font=content_font
        )

        # 值
        value_color = text_color
        if label == "难度等级":
            value_color = hard_color if stage_info.get("is_hard") else normal_color

        draw.text(
            (right_col_x + 120, current_y),
            str(value),
            fill=value_color,
            font=content_font,
        )
        current_y += line_height

    # 绘制章节关卡列表卡片
    if stage_info["chapter"]:
        list_card_y = card_start_y + card_height + 30
        list_card_height = 300

        # 章节关卡卡片背景
        draw.rounded_rectangle(
            [
                card_margin,
                list_card_y,
                card_margin + card_width,
                list_card_y + list_card_height,
            ],
            radius=15,
            fill=card_bg,
            outline=border_color,
            width=2,
        )

        # 卡片标题
        list_title_y = list_card_y + 20
        draw.text(
            (card_margin + 30, list_title_y),
            f"第{stage_info['chapter']}章 关卡列表",
            fill=gold_color,
            font=subtitle_font,
        )

        # 获取同章节的所有关卡
        chapter_stages = get_chapter_stages(stage_info["chapter"], include_hard=True)
        normal_stages = [s for s in chapter_stages if not s.endswith("H")]
        hard_stages = [s for s in chapter_stages if s.endswith("H")]

        list_content_y = list_title_y + 50
        stage_margin = card_margin + 30

        # 普通关卡
        if normal_stages:
            draw.text(
                (stage_margin, list_content_y),
                "普通关卡:",
                fill=normal_color,
                font=content_font,
            )
            list_content_y += 35

            # 绘制关卡网格
            stages_per_row = 6
            stage_width = 120
            stage_height = 30

            for i, stage in enumerate(normal_stages):
                row = i // stages_per_row
                col = i % stages_per_row

                stage_x = stage_margin + 20 + col * stage_width
                stage_y = list_content_y + row * stage_height

                # 检查是否是当前关卡
                if stage == stage_info["name"]:
                    # 绘制高亮背景
                    draw.rounded_rectangle(
                        [stage_x - 5, stage_y - 3, stage_x + 100, stage_y + 25],
                        radius=8,
                        fill=normal_color,
                    )
                    text_color_stage = "white"
                else:
                    text_color_stage = normal_color

                draw.text(
                    (stage_x, stage_y), stage, fill=text_color_stage, font=small_font
                )

            # 更新Y位置
            normal_rows = (len(normal_stages) - 1) // stages_per_row + 1
            list_content_y += normal_rows * stage_height + 20

        # 困难关卡
        if hard_stages:
            draw.text(
                (stage_margin, list_content_y),
                "困难关卡:",
                fill=hard_color,
                font=content_font,
            )
            list_content_y += 35

            # 绘制困难关卡网格
            for i, stage in enumerate(hard_stages):
                row = i // stages_per_row
                col = i % stages_per_row

                stage_x = stage_margin + 20 + col * stage_width
                stage_y = list_content_y + row * stage_height

                # 检查是否是当前关卡
                if stage == stage_info["name"]:
                    # 绘制高亮背景
                    draw.rounded_rectangle(
                        [stage_x - 5, stage_y - 3, stage_x + 100, stage_y + 25],
                        radius=8,
                        fill=hard_color,
                    )
                    text_color_stage = "white"
                else:
                    text_color_stage = hard_color

                draw.text(
                    (stage_x, stage_y), stage, fill=text_color_stage, font=small_font
                )

    # 绘制底部装饰条
    footer_y = height - 60
    draw.rectangle([0, footer_y, width, footer_y + 3], fill=accent_color)

    # 底部信息
    footer_text = "AzurLaneUID - 碧蓝航线地图查询系统"
    footer_bbox = draw.textbbox((0, 0), footer_text, font=content_font)
    footer_width = footer_bbox[2] - footer_bbox[0]
    footer_x = (width - footer_width) // 2
    draw.text(
        (footer_x, footer_y + 15), footer_text, fill=text_color, font=content_font
    )

    # 提示信息
    tip_text = "使用 'al地图 关卡名' 查询其他关卡信息"
    tip_bbox = draw.textbbox((0, 0), tip_text, font=small_font)
    tip_width = tip_bbox[2] - tip_bbox[0]
    tip_x = (width - tip_width) // 2
    draw.text((tip_x, footer_y + 45), tip_text, fill=accent_color, font=small_font)

    return img


async def get_chapter_img(chapter: int) -> Optional[bytes]:
    """
    获取章节关卡列表图片

    Args:
        chapter: 章节编号

    Returns:
        章节关卡列表图片的字节数据，如果失败返回None
    """
    try:
        # 获取章节关卡
        chapter_stages = get_chapter_stages(chapter, include_hard=True)

        if not chapter_stages:
            print(f"❌ 未找到第{chapter}章的关卡")
            return None

        # 创建章节图片
        img = await _create_chapter_image(chapter, chapter_stages)

        # 转换为字节数据
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        return img_bytes.getvalue()

    except Exception as e:
        print(f"❌ 生成章节图片失败: {e}")
        return None


async def _create_chapter_image(chapter: int, stages: list) -> Image.Image:
    """
    创建章节关卡列表图片 - 按照碧蓝航线Wiki风格设计

    Args:
        chapter: 章节编号
        stages: 关卡列表

    Returns:
        PIL图片对象
    """
    # 图片尺寸 - 更宽的设计
    width = 1200
    height = 800

    # 创建图片 - 使用深蓝色背景模拟海洋
    img = Image.new("RGB", (width, height), color="#1a2332")
    draw = ImageDraw.Draw(img)

    # 字体设置
    try:
        title_font = ImageFont.truetype("arial.ttf", 48)
        subtitle_font = ImageFont.truetype("arial.ttf", 32)
        content_font = ImageFont.truetype("arial.ttf", 24)
        stage_font = ImageFont.truetype("arial.ttf", 20)
    except:
        title_font = ImageFont.load_default()
        subtitle_font = ImageFont.load_default()
        content_font = ImageFont.load_default()
        stage_font = ImageFont.load_default()

    # 碧蓝航线主题色彩
    card_color = "#2c3e50"  # 卡片背景
    accent_color = "#3498db"  # 蓝色强调
    normal_color = "#2ecc71"  # 绿色（普通）
    hard_color = "#e74c3c"  # 红色（困难）
    text_color = "#bdc3c7"  # 灰白文字

    # 绘制主卡片背景
    card_margin = 40
    draw.rounded_rectangle(
        [card_margin, card_margin, width - card_margin, height - card_margin],
        radius=20,
        fill=card_color,
        outline=accent_color,
        width=4,
    )

    # 绘制标题区域
    title_bg_height = 140
    draw.rounded_rectangle(
        [
            card_margin + 15,
            card_margin + 15,
            width - card_margin - 15,
            card_margin + title_bg_height,
        ],
        radius=15,
        fill=accent_color,
    )

    # 章节标题
    title = f"第{chapter}章 关卡列表"
    title_bbox = draw.textbbox((0, 0), title, font=title_font)
    title_width = title_bbox[2] - title_bbox[0]
    title_x = (width - title_width) // 2
    draw.text((title_x, card_margin + 45), title, fill="white", font=title_font)

    # 分离普通和困难关卡
    normal_stages = [s for s in stages if not s.endswith("H")]
    hard_stages = [s for s in stages if s.endswith("H")]

    # 统计信息副标题
    stats_text = f"普通: {len(normal_stages)}个 | 困难: {len(hard_stages)}个 | 总计: {len(stages)}个"
    stats_bbox = draw.textbbox((0, 0), stats_text, font=subtitle_font)
    stats_width = stats_bbox[2] - stats_bbox[0]
    stats_x = (width - stats_width) // 2
    draw.text(
        (stats_x, card_margin + 105), stats_text, fill="white", font=subtitle_font
    )

    # 主要内容区域
    content_start_y = card_margin + title_bg_height + 50

    # 绘制普通关卡
    if normal_stages:
        current_y = content_start_y

        # 普通关卡标题
        draw.text(
            (card_margin + 60, current_y),
            "普通关卡",
            fill=normal_color,
            font=content_font,
        )
        current_y += 50

        # 每行显示5个关卡
        cols = 5
        stage_width = 180
        stage_height = 50
        start_x = card_margin + 80

        for i, stage in enumerate(normal_stages):
            col = i % cols
            row = i // cols
            x = start_x + col * stage_width
            y = current_y + row * (stage_height + 15)

            # 绘制关卡卡片
            draw.rounded_rectangle(
                [x, y, x + stage_width - 20, y + stage_height],
                radius=8,
                fill=normal_color,
                outline="white",
                width=2,
            )

            # 绘制关卡名称
            stage_bbox = draw.textbbox((0, 0), stage, font=stage_font)
            stage_width_text = stage_bbox[2] - stage_bbox[0]
            stage_x = x + (stage_width - 20 - stage_width_text) // 2
            stage_y = y + (stage_height - 20) // 2
            draw.text((stage_x, stage_y), stage, fill="white", font=stage_font)

        # 更新Y位置
        normal_rows = (len(normal_stages) - 1) // cols + 1
        content_start_y = current_y + normal_rows * (stage_height + 15) + 60

    # 绘制困难关卡
    if hard_stages:
        current_y = content_start_y

        # 困难关卡标题
        draw.text(
            (card_margin + 60, current_y),
            "困难关卡",
            fill=hard_color,
            font=content_font,
        )
        current_y += 50

        # 每行显示5个关卡
        cols = 5
        stage_width = 180
        stage_height = 50
        start_x = card_margin + 80

        for i, stage in enumerate(hard_stages):
            col = i % cols
            row = i // cols
            x = start_x + col * stage_width
            y = current_y + row * (stage_height + 15)

            # 绘制关卡卡片
            draw.rounded_rectangle(
                [x, y, x + stage_width - 20, y + stage_height],
                radius=8,
                fill=hard_color,
                outline="white",
                width=2,
            )

            # 绘制关卡名称
            stage_bbox = draw.textbbox((0, 0), stage, font=stage_font)
            stage_width_text = stage_bbox[2] - stage_bbox[0]
            stage_x = x + (stage_width - 20 - stage_width_text) // 2
            stage_y = y + (stage_height - 20) // 2
            draw.text((stage_x, stage_y), stage, fill="white", font=stage_font)

    # 底部信息栏
    footer_y = height - 100
    draw.line(
        [(card_margin + 30, footer_y), (width - card_margin - 30, footer_y)],
        fill=accent_color,
        width=3,
    )

    # 游戏信息
    game_info = "碧蓝航线 Azur Lane - 章节关卡查询系统"
    footer_bbox = draw.textbbox((0, 0), game_info, font=content_font)
    footer_width = footer_bbox[2] - footer_bbox[0]
    footer_x = (width - footer_width) // 2
    draw.text((footer_x, footer_y + 20), game_info, fill=text_color, font=content_font)

    # 提示信息
    tip_text = f"使用 'al地图 关卡名' 查询第{chapter}章具体关卡信息"
    tip_bbox = draw.textbbox((0, 0), tip_text, font=stage_font)
    tip_width = tip_bbox[2] - tip_bbox[0]
    tip_x = (width - tip_width) // 2
    draw.text((tip_x, footer_y + 55), tip_text, fill=text_color, font=stage_font)

    return img
