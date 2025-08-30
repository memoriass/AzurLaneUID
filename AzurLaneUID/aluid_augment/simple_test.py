#!/usr/bin/env python3
"""
简单测试特殊兵装本地JSON数据解析
"""

import asyncio

from .get_augment import (
    get_augment_img,
    load_local_augment_data,
    parse_local_augment_data,
)


def test_json_loading():
    """测试JSON数据加载"""
    try:
        # 使用新的本地JSON数据加载函数
        special_augments = load_local_augment_data()

        if not special_augments:
            print("❌ 未能加载JSON数据")
            return

        print(f"✅ 成功加载 {len(special_augments)} 个特殊兵装")

        # 查找"超级彩虹锤1号"进行测试
        target_name = "超级彩虹锤1号"
        found = None
        for augment in special_augments:
            augment_name = augment.get("name", "")
            if target_name in augment_name or augment_name in target_name:
                found = augment
                break

        if found:
            print(f"\n✅ 找到目标兵装: {found.get('name')}")
            print(f"稀有度: {found.get('rarity')}")
            print(f"类型: {found.get('type')}")

            # 使用新的解析函数
            stats, augment_effect, skill_enhancement, effect_type, skill_type = (
                parse_local_augment_data(found)
            )

            print(f"\n解析后的数据:")
            print(f"属性数据: {stats}")
            print(f"兵装效果: {augment_effect}")
            print(f"技能强化: {skill_enhancement}")
            print(f"效果类型: {effect_type}")
            print(f"技能类型: {skill_type}")
        else:
            print(f"❌ 未找到目标兵装: {target_name}")
            # 显示前几个兵装名称供参考
            print("可用的兵装名称:")
            for i, augment in enumerate(special_augments[:5]):
                print(f"  {i+1}. {augment.get('name', '未知')}")
            if len(special_augments) > 5:
                print(f"  ... 还有 {len(special_augments) - 5} 个兵装")

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()


async def test_augment_rendering():
    """测试兵装图片渲染功能"""
    try:
        print("\n=== 测试兵装图片渲染 ===")

        # 测试渲染"超级彩虹锤1号"
        target_name = "超级彩虹锤1号"
        result = await get_augment_img(target_name)

        if result:
            print(f"✅ 成功渲染兵装图片: {target_name}")
            print(f"图片数据大小: {len(result)} 字节")
        else:
            print(f"❌ 渲染失败: {target_name}")

    except Exception as e:
        print(f"❌ 渲染测试失败: {e}")
        import traceback

        traceback.print_exc()


def main():
    """主测试函数"""
    print("=== 测试本地JSON数据加载 ===")
    test_json_loading()

    print("\n=== 测试异步渲染功能 ===")
    asyncio.run(test_augment_rendering())


if __name__ == "__main__":
    main()
