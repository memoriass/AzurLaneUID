#!/usr/bin/env python3
"""
重命名 stage_maps 文件夹中的图片文件，使其匹配 map 编号
"""

import json
from pathlib import Path

# 获取当前脚本所在目录
SCRIPT_DIR = Path(__file__).parent

# 资源路径
STAGE_MAPS_PATH = Path.home() / "AppData" / "Local" / "gsuid_core" / "data" / "AzurLaneUID" / "stage_maps"
STAGE_MAP_JSON = SCRIPT_DIR.parent / "utils" / "map" / "data" / "stage_map.json"

def load_stage_map():
    """加载关卡映射数据"""
    try:
        with open(STAGE_MAP_JSON, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ 加载关卡映射失败: {e}")
        return {}

def rename_stage_images():
    """重命名关卡图片文件"""
    # 确保目录存在
    STAGE_MAPS_PATH.mkdir(parents=True, exist_ok=True)
    
    # 加载映射数据
    stage_map = load_stage_map()
    if not stage_map:
        print("❌ 没有找到关卡映射数据")
        return
    
    print(f"📁 资源目录: {STAGE_MAPS_PATH}")
    print(f"📊 映射数据: {len(stage_map)} 个关卡")
    
    # 支持的图片格式
    extensions = ['.jpg', '.jpeg', '.png', '.webp']
    
    renamed_count = 0
    
    # 遍历映射数据
    for stage_id, stage_name in stage_map.items():
        # 查找以关卡名命名的文件
        for ext in extensions:
            old_file = STAGE_MAPS_PATH / f"{stage_name}{ext}"
            new_file = STAGE_MAPS_PATH / f"{stage_id}{ext}"
            
            if old_file.exists() and not new_file.exists():
                try:
                    old_file.rename(new_file)
                    print(f"✅ 重命名: {stage_name}{ext} -> {stage_id}{ext}")
                    renamed_count += 1
                except Exception as e:
                    print(f"❌ 重命名失败: {old_file} -> {new_file}, 错误: {e}")
    
    print(f"\n🎉 重命名完成! 共处理 {renamed_count} 个文件")
    
    # 显示当前文件列表
    print(f"\n📋 当前文件列表:")
    image_files = []
    for ext in extensions:
        image_files.extend(STAGE_MAPS_PATH.glob(f"*{ext}"))
    
    if image_files:
        for img_file in sorted(image_files):
            print(f"  📄 {img_file.name}")
    else:
        print("  📭 目录为空")

def create_example_files():
    """创建示例文件"""
    # 确保目录存在
    STAGE_MAPS_PATH.mkdir(parents=True, exist_ok=True)
    
    # 创建一些示例文件
    example_files = [
        "111.jpg",  # 1-1
        "112.jpg",  # 1-2
        "115.jpg",  # 1-1H
        "121.jpg",  # 2-1
        "chapter_1.jpg",  # 第1章
        "chapter_2.jpg",  # 第2章
    ]
    
    for filename in example_files:
        example_file = STAGE_MAPS_PATH / filename
        if not example_file.exists():
            # 创建空文件作为示例
            example_file.write_text(f"# 示例图片文件: {filename}\n# 请替换为真实的关卡图片")
            print(f"📝 创建示例文件: {filename}")

def show_mapping_info():
    """显示映射信息"""
    stage_map = load_stage_map()
    if not stage_map:
        return
    
    print("📊 关卡映射信息:")
    print("=" * 50)
    
    # 按章节分组显示
    chapters = {}
    for stage_id, stage_name in stage_map.items():
        chapter = stage_name.split('-')[0]
        if chapter not in chapters:
            chapters[chapter] = []
        chapters[chapter].append((stage_id, stage_name))
    
    for chapter in sorted(chapters.keys(), key=lambda x: int(x) if x.isdigit() else 999):
        print(f"\n第{chapter}章:")
        for stage_id, stage_name in sorted(chapters[chapter]):
            print(f"  {stage_id} -> {stage_name}")

if __name__ == "__main__":
    print("🚢 碧蓝航线地图图片重命名工具")
    print("=" * 50)
    
    # 显示映射信息
    show_mapping_info()
    
    print("\n" + "=" * 50)
    
    # 重命名文件
    rename_stage_images()
    
    print("\n" + "=" * 50)
    
    # 创建示例文件
    create_example_files()
    
    print(f"\n💡 使用说明:")
    print(f"1. 将关卡图片放入目录: {STAGE_MAPS_PATH}")
    print(f"2. 图片命名格式: {{map编号}}.jpg (如: 111.jpg 对应 1-1)")
    print(f"3. 支持格式: .jpg, .jpeg, .png, .webp")
    print(f"4. 章节图片: chapter_{{章节号}}.jpg (如: chapter_1.jpg)")
