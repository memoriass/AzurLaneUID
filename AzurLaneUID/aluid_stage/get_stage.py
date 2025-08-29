"""
碧蓝航线地图关卡查询模块
参考 bauid_etcimg 的简洁实现
"""

from pathlib import Path
from typing import Optional

from ..utils.alias import convert_alias
from ..utils.map import stage_name_to_id
from ..utils.resource_path import STAGE_MAPS_PATH

# 图片资源路径
IMG_PATH = STAGE_MAPS_PATH


def find_stage_image(stage_name: str) -> Path | None:
    """查找关卡图片文件，支持关卡名和map编号"""
    # 支持的图片格式
    extensions = [".jpg", ".jpeg", ".png", ".webp"]

    # 确保目录存在
    if not IMG_PATH.exists():
        IMG_PATH.mkdir(parents=True, exist_ok=True)
        return None

    # 首先尝试直接用关卡名查找
    for ext in extensions:
        img_file = IMG_PATH / f"{stage_name}{ext}"
        if img_file.exists():
            return img_file

    # 尝试不区分大小写查找
    stage_name_lower = stage_name.lower()
    stage_name_upper = stage_name.upper()

    for ext in extensions:
        # 小写查找
        img_file = IMG_PATH / f"{stage_name_lower}{ext}"
        if img_file.exists():
            return img_file
        # 大写查找
        img_file = IMG_PATH / f"{stage_name_upper}{ext}"
        if img_file.exists():
            return img_file

    # 如果没找到，尝试通过map编号查找
    try:
        stage_id = stage_name_to_id(stage_name)
        if stage_id:
            for ext in extensions:
                img_file = IMG_PATH / f"{stage_id}{ext}"
                if img_file.exists():
                    return img_file
    except Exception:
        pass

    # 最后尝试模糊匹配（遍历目录中的所有文件）
    try:
        for file_path in IMG_PATH.iterdir():
            if file_path.is_file():
                file_stem = file_path.stem.lower()
                if stage_name.lower() in file_stem or file_stem in stage_name.lower():
                    return file_path
    except Exception:
        pass

    return None


def get_stage_img(stage_name: str) -> Optional[bytes]:
    """获取地图关卡信息图片"""
    # 转换别名
    converted_name = convert_alias(stage_name, "stage")

    # 如果别名转换后有变化，优先使用转换后的名称
    search_names = [converted_name]
    if converted_name != stage_name:
        search_names.append(stage_name)

    # 尝试多个名称查找图片文件
    for name in search_names:
        img_path = find_stage_image(name)
        if img_path:
            try:
                with open(img_path, "rb") as f:
                    return f.read()
            except Exception as e:
                print(f"❌ 读取图片文件失败: {img_path}, 错误: {e}")
                continue

    # 如果都没找到，打印调试信息
    print(f"❌ 未找到关卡图片: 原名称='{stage_name}', 转换后='{converted_name}'")
    print(f"📁 图片目录: {IMG_PATH}")

    # 列出目录中的文件（用于调试）
    try:
        if IMG_PATH.exists():
            files = list(IMG_PATH.iterdir())
            print(f"📋 目录中的文件数量: {len(files)}")
            if len(files) <= 10:  # 只显示前10个文件
                for file in files[:10]:
                    print(f"  - {file.name}")
        else:
            print(f"❌ 图片目录不存在: {IMG_PATH}")
    except Exception as e:
        print(f"❌ 无法列出目录文件: {e}")

    return None


def get_chapter_img(chapter: int) -> Optional[bytes]:
    """获取章节关卡列表图片"""
    # 查找章节图片文件
    for ext in [".jpg", ".jpeg", ".png", ".webp"]:
        img_file = IMG_PATH / f"chapter_{chapter}{ext}"
        if img_file.exists():
            with open(img_file, "rb") as f:
                return f.read()

    return None


def init_image_system():
    """初始化图片系统"""
    # 确保目录存在
    IMG_PATH.mkdir(parents=True, exist_ok=True)
    return True


# 保持向后兼容性的别名
check_selenium_installation = init_image_system
