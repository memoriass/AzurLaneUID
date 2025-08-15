#!/usr/bin/env python3
"""
简单测试特殊兵装map逻辑
"""

import json
import os

# 测试别名数据加载
alias_file = "AzurLaneUID/utils/alias/augment_alias.json"
map_file = "AzurLaneUID/utils/map/data/augment_map.json"

print("🔧 测试兵装数据文件:")

# 测试别名文件
if os.path.exists(alias_file):
    try:
        with open(alias_file, 'r', encoding='utf-8') as f:
            alias_data = json.load(f)
        print(f"✅ 别名文件加载成功，包含 {len(alias_data)} 个兵装")
        
        # 显示前5个兵装
        count = 0
        for name, aliases in alias_data.items():
            if count < 5:
                print(f"  {name}: {aliases}")
                count += 1
            else:
                break
                
    except Exception as e:
        print(f"❌ 别名文件加载失败: {e}")
else:
    print(f"❌ 别名文件不存在: {alias_file}")

print()

# 测试map文件
if os.path.exists(map_file):
    try:
        with open(map_file, 'r', encoding='utf-8') as f:
            map_data = json.load(f)
        print(f"✅ Map文件加载成功，包含 {len(map_data)} 个兵装")
        
        # 显示前5个兵装
        count = 0
        for augment_id, name in map_data.items():
            if count < 5:
                print(f"  {augment_id}: {name}")
                count += 1
            else:
                break
                
    except Exception as e:
        print(f"❌ Map文件加载失败: {e}")
else:
    print(f"❌ Map文件不存在: {map_file}")

print()

# 测试别名转换逻辑
print("🔍 测试别名转换逻辑:")

def simple_alias_to_augment_name(alias, alias_data):
    """简单的别名转换函数"""
    # 精确匹配
    for augment_name, aliases in alias_data.items():
        if alias == augment_name or alias in aliases:
            return augment_name
    
    # 模糊匹配
    for augment_name, aliases in alias_data.items():
        if alias.lower() == augment_name.lower():
            return augment_name
        for alias_item in aliases:
            if alias.lower() == alias_item.lower():
                return augment_name
    
    return None

if 'alias_data' in locals():
    test_aliases = ["大宝", "彗星", "三叉戟", "万能工具", "双剑"]
    for alias in test_aliases:
        result = simple_alias_to_augment_name(alias, alias_data)
        print(f"  {alias} -> {result}")

print("\n✅ 简单测试完成!")
