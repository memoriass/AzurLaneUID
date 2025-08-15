#!/usr/bin/env python3
"""
测试特殊兵装map逻辑
"""

import sys
import os

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

try:
    from AzurLaneUID.utils.map import (
        alias_to_augment_name, 
        get_augment_info, 
        search_by_keyword,
        augment_name_to_id,
        augment_id_to_name
    )
    
    print("✅ 成功导入兵装map模块")
    
    # 测试别名转换
    print("\n🔧 测试兵装别名转换:")
    test_aliases = ["大宝", "彗星", "三叉戟", "万能工具", "双剑"]
    for alias in test_aliases:
        result = alias_to_augment_name(alias)
        print(f"  {alias} -> {result}")
    
    # 测试ID映射
    print("\n🆔 测试兵装ID映射:")
    test_names = ["大宝", "二宝", "万能工具"]
    for name in test_names:
        augment_id = augment_name_to_id(name)
        back_name = augment_id_to_name(augment_id) if augment_id else None
        print(f"  {name} -> ID: {augment_id} -> 名称: {back_name}")
    
    # 测试兵装信息查询
    print("\n📋 测试兵装信息查询:")
    info = get_augment_info("大宝")
    if info:
        print(f"  大宝信息: {info}")
    else:
        print("  ❌ 未找到大宝信息")
    
    # 测试关键词搜索
    print("\n🔍 测试关键词搜索:")
    keywords = ["大宝", "联动", "甜点"]
    for keyword in keywords:
        results = search_by_keyword(keyword, "augment")
        print(f"  搜索'{keyword}': {results}")
    
    print("\n✅ 所有测试完成!")
    
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    import traceback
    traceback.print_exc()
except Exception as e:
    print(f"❌ 测试失败: {e}")
    import traceback
    traceback.print_exc()
