"""
碧蓝航线地图关卡查询模块
按照BAUID格式实现地图关卡信息查询
"""

from typing import Optional
from PIL import Image, ImageDraw, ImageFont
import io

from ..utils.alias import convert_alias
from ..utils.map import get_stage_info, get_chapter_stages, is_valid_stage
from ..utils.error_reply import get_error_reply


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
        return await get_error_reply(f"未找到关卡: {stage_name}")
    
    # 获取关卡信息
    stage_info = get_stage_info(stage_name)
    if not stage_info:
        return await get_error_reply(f"获取关卡信息失败: {stage_name}")
    
    try:
        # 创建图片
        img = await _create_stage_info_image(stage_info)
        
        # 转换为字节数据
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        return img_bytes.getvalue()
        
    except Exception as e:
        print(f"❌ 生成关卡图片失败: {e}")
        return await get_error_reply(f"生成关卡图片失败: {stage_name}")


async def _create_stage_info_image(stage_info: dict) -> Image.Image:
    """
    创建地图关卡信息图片
    
    Args:
        stage_info: 关卡信息字典
        
    Returns:
        PIL图片对象
    """
    # 图片尺寸
    width = 800
    height = 600
    
    # 创建图片
    img = Image.new('RGB', (width, height), color='#f0f8ff')
    draw = ImageDraw.Draw(img)
    
    # 字体设置（使用系统默认字体）
    try:
        title_font = ImageFont.truetype("arial.ttf", 36)
        content_font = ImageFont.truetype("arial.ttf", 24)
        small_font = ImageFont.truetype("arial.ttf", 18)
    except:
        title_font = ImageFont.load_default()
        content_font = ImageFont.load_default()
        small_font = ImageFont.load_default()
    
    # 颜色定义
    title_color = '#2c3e50'
    content_color = '#34495e'
    accent_color = '#3498db'
    difficulty_color = '#e74c3c' if stage_info.get('is_hard') else '#27ae60'
    
    # 绘制标题
    title = f"碧蓝航线 - {stage_info['name']}"
    title_bbox = draw.textbbox((0, 0), title, font=title_font)
    title_width = title_bbox[2] - title_bbox[0]
    title_x = (width - title_width) // 2
    draw.text((title_x, 30), title, fill=title_color, font=title_font)
    
    # 绘制分割线
    draw.line([(50, 100), (width-50, 100)], fill=accent_color, width=3)
    
    # 绘制关卡信息
    y_offset = 140
    line_height = 40
    
    # 关卡基本信息
    info_items = [
        ("关卡名称", stage_info['name']),
        ("关卡ID", stage_info['id']),
        ("章节", f"第{stage_info['chapter']}章" if stage_info['chapter'] else "未知"),
        ("关卡", f"第{stage_info['stage']}节" if stage_info['stage'] else "未知"),
        ("难度", stage_info['difficulty']),
    ]
    
    for label, value in info_items:
        # 绘制标签
        draw.text((80, y_offset), f"{label}:", fill=content_color, font=content_font)
        
        # 绘制值（难度使用特殊颜色）
        value_color = difficulty_color if label == "难度" else content_color
        draw.text((250, y_offset), str(value), fill=value_color, font=content_font)
        
        y_offset += line_height
    
    # 绘制章节关卡列表
    if stage_info['chapter']:
        y_offset += 20
        draw.text((80, y_offset), "本章关卡:", fill=title_color, font=content_font)
        y_offset += 35
        
        # 获取同章节的所有关卡
        chapter_stages = get_chapter_stages(stage_info['chapter'], include_hard=True)
        
        # 分为普通和困难两列显示
        normal_stages = [s for s in chapter_stages if not s.endswith('H')]
        hard_stages = [s for s in chapter_stages if s.endswith('H')]
        
        # 绘制普通关卡
        if normal_stages:
            draw.text((80, y_offset), "普通:", fill=content_color, font=small_font)
            stages_text = " | ".join(normal_stages)
            draw.text((140, y_offset), stages_text, fill='#27ae60', font=small_font)
            y_offset += 25
        
        # 绘制困难关卡
        if hard_stages:
            draw.text((80, y_offset), "困难:", fill=content_color, font=small_font)
            stages_text = " | ".join(hard_stages)
            draw.text((140, y_offset), stages_text, fill='#e74c3c', font=small_font)
            y_offset += 25
    
    # 绘制底部信息
    footer_y = height - 60
    draw.line([(50, footer_y-20), (width-50, footer_y-20)], fill=accent_color, width=2)
    
    footer_text = "AzurLaneUID - 地图关卡查询"
    footer_bbox = draw.textbbox((0, 0), footer_text, font=small_font)
    footer_width = footer_bbox[2] - footer_bbox[0]
    footer_x = (width - footer_width) // 2
    draw.text((footer_x, footer_y), footer_text, fill=content_color, font=small_font)
    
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
            return await get_error_reply(f"未找到第{chapter}章的关卡")
        
        # 创建章节图片
        img = await _create_chapter_image(chapter, chapter_stages)
        
        # 转换为字节数据
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        return img_bytes.getvalue()
        
    except Exception as e:
        print(f"❌ 生成章节图片失败: {e}")
        return await get_error_reply(f"生成第{chapter}章图片失败")


async def _create_chapter_image(chapter: int, stages: list) -> Image.Image:
    """
    创建章节关卡列表图片
    
    Args:
        chapter: 章节编号
        stages: 关卡列表
        
    Returns:
        PIL图片对象
    """
    # 图片尺寸
    width = 900
    height = 500
    
    # 创建图片
    img = Image.new('RGB', (width, height), color='#f8f9fa')
    draw = ImageDraw.Draw(img)
    
    # 字体设置
    try:
        title_font = ImageFont.truetype("arial.ttf", 32)
        content_font = ImageFont.truetype("arial.ttf", 20)
        stage_font = ImageFont.truetype("arial.ttf", 16)
    except:
        title_font = ImageFont.load_default()
        content_font = ImageFont.load_default()
        stage_font = ImageFont.load_default()
    
    # 颜色定义
    title_color = '#2c3e50'
    normal_color = '#27ae60'
    hard_color = '#e74c3c'
    
    # 绘制标题
    title = f"第{chapter}章 关卡列表"
    title_bbox = draw.textbbox((0, 0), title, font=title_font)
    title_width = title_bbox[2] - title_bbox[0]
    title_x = (width - title_width) // 2
    draw.text((title_x, 30), title, fill=title_color, font=title_font)
    
    # 分离普通和困难关卡
    normal_stages = [s for s in stages if not s.endswith('H')]
    hard_stages = [s for s in stages if s.endswith('H')]
    
    y_offset = 120
    
    # 绘制普通关卡
    if normal_stages:
        draw.text((50, y_offset), "普通关卡:", fill=title_color, font=content_font)
        y_offset += 40
        
        # 每行显示4个关卡
        for i, stage in enumerate(normal_stages):
            x = 80 + (i % 4) * 180
            y = y_offset + (i // 4) * 35
            
            # 绘制关卡框
            draw.rectangle([x-5, y-5, x+120, y+25], outline=normal_color, width=2)
            draw.text((x, y), stage, fill=normal_color, font=stage_font)
        
        y_offset += ((len(normal_stages) - 1) // 4 + 1) * 35 + 30
    
    # 绘制困难关卡
    if hard_stages:
        draw.text((50, y_offset), "困难关卡:", fill=title_color, font=content_font)
        y_offset += 40
        
        # 每行显示4个关卡
        for i, stage in enumerate(hard_stages):
            x = 80 + (i % 4) * 180
            y = y_offset + (i // 4) * 35
            
            # 绘制关卡框
            draw.rectangle([x-5, y-5, x+120, y+25], outline=hard_color, width=2)
            draw.text((x, y), stage, fill=hard_color, font=stage_font)
    
    # 绘制统计信息
    stats_y = height - 80
    stats_text = f"普通关卡: {len(normal_stages)}个  |  困难关卡: {len(hard_stages)}个  |  总计: {len(stages)}个"
    stats_bbox = draw.textbbox((0, 0), stats_text, font=content_font)
    stats_width = stats_bbox[2] - stats_bbox[0]
    stats_x = (width - stats_width) // 2
    draw.text((stats_x, stats_y), stats_text, fill=title_color, font=content_font)
    
    return img
