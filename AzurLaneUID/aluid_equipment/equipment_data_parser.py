"""
装备数据解析模块
负责解析和增强装备数据
"""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image

from gsuid_core.logger import logger

from ..utils.resource_path import EQUIPMENT_ICON_PATH

# from gsuid_core.utils.cache import gs_cache  # 暂时禁用缓存


async def parse_equipment_data(
    raw_data: Dict[str, Any], equipment_name: str
) -> Optional[Dict[str, Any]]:
    """
    解析和增强装备数据

    Args:
        raw_data: 原始装备数据（来自本地JSON）
        equipment_name: 装备名称

    Returns:
        增强后的装备数据
    """
    try:
        # 从API返回的数据中提取第一个装备数据
        if raw_data.get("status") == 200 and raw_data.get("data"):
            equipment_info = raw_data["data"][0]
        else:
            return None

        # 基础数据
        parsed_data = {
            "id": generate_equipment_id(equipment_name),
            "name": equipment_info.get("name", equipment_name),
            "type": equipment_info.get("type", "特殊兵装"),
            "rarity": equipment_info.get("rarity", "T0"),
            "stats": parse_equipment_stats_from_json(equipment_info.get("stats", {})),
            "effects": parse_equipment_effects_from_json(equipment_info),
            "description": build_description_from_json(equipment_info),
            "suitable_ships": get_suitable_ships(equipment_name),
            "obtain_method": get_obtain_method(equipment_name),
            "upgrade_materials": get_upgrade_materials(equipment_name),
        }

        # 增强数据
        await enhance_equipment_data(parsed_data)

        return parsed_data

    except Exception as e:
        logger.error(f"解析装备数据失败: {e}")
        return None


def generate_equipment_id(equipment_name: str) -> str:
    """生成装备ID"""
    # 简单的ID生成逻辑，实际应该从数据库或API获取
    return f"equip_{hash(equipment_name) % 10000:04d}"


def parse_equipment_type(equipment_type: str) -> str:
    """解析装备类型"""
    type_mapping = {
        "驱逐主炮": "主炮",
        "轻巡主炮": "主炮",
        "重巡主炮": "主炮",
        "战列主炮": "主炮",
        "驱逐副炮": "副炮",
        "轻巡副炮": "副炮",
        "通用副炮": "副炮",
        "鱼雷": "鱼雷",
        "防空炮": "防空炮",
        "战斗机": "战斗机",
        "轰炸机": "轰炸机",
        "攻击机": "攻击机",
        "设备": "设备",
        "对空雷达": "对空雷达",
        "对海雷达": "对海雷达",
    }

    for full_type, short_type in type_mapping.items():
        if full_type in equipment_type:
            return short_type

    return equipment_type or "未知"


def parse_equipment_rarity(rarity: str) -> str:
    """解析装备稀有度"""
    rarity_mapping = {
        "白色": "T1",
        "蓝色": "T2",
        "紫色": "T3",
        "金色": "T4",
        "彩色": "T5",
        "普通": "T1",
        "稀有": "T2",
        "精锐": "T3",
        "超稀有": "T4",
        "海上传奇": "T5",
    }

    for full_rarity, short_rarity in rarity_mapping.items():
        if full_rarity in rarity:
            return short_rarity

    # 尝试从T等级解析
    t_match = re.search(r"T(\d+)", rarity.upper())
    if t_match:
        return f"T{t_match.group(1)}"

    # 尝试从星级解析
    star_match = re.search(r"(\d+)星", rarity)
    if star_match:
        stars = int(star_match.group(1))
        if stars <= 1:
            return "T1"
        elif stars == 2:
            return "T2"
        elif stars == 3:
            return "T3"
        elif stars == 4:
            return "T4"
        elif stars >= 5:
            return "T5"

    return rarity or "T1"


def parse_equipment_stats_from_json(stats: Dict[str, Any]) -> Dict[str, str]:
    """解析来自JSON的装备属性"""
    parsed_stats = {}

    # 标准属性映射
    stat_mapping = {
        "炮击": "火力",
        "雷击": "雷击",
        "防空": "防空",
        "航空": "航空",
        "装甲": "装甲",
        "机动": "机动",
        "命中": "命中",
        "装填": "装填",
        "耐久": "耐久",
        "幸运": "幸运",
    }

    for key, value in stats.items():
        mapped_key = stat_mapping.get(key, key)
        if isinstance(value, dict):
            # JSON格式：{"initial": 11, "enhanced": 22, "retrofit": 10}
            initial = value.get("initial", 0)
            enhanced = value.get("enhanced", 0)
            retrofit = value.get("retrofit", 0)
            # 显示强化后的值
            parsed_stats[mapped_key] = (
                f"{enhanced}(+{retrofit})" if retrofit > 0 else str(enhanced)
            )
        elif isinstance(value, (int, float)):
            parsed_stats[mapped_key] = str(int(value))
        else:
            parsed_stats[mapped_key] = str(value)

    return parsed_stats


def parse_equipment_stats(stats: Dict[str, Any]) -> Dict[str, str]:
    """解析装备属性（兼容旧格式）"""
    parsed_stats = {}

    # 标准属性映射
    stat_mapping = {
        "火力": "火力",
        "雷击": "雷击",
        "防空": "防空",
        "航空": "航空",
        "装甲": "装甲",
        "机动": "机动",
        "命中": "命中",
        "装填": "装填",
        "射程": "射程",
        "伤害": "伤害",
        "穿甲": "穿甲",
        "破甲": "破甲",
    }

    for key, value in stats.items():
        mapped_key = stat_mapping.get(key, key)
        if isinstance(value, (int, float)):
            parsed_stats[mapped_key] = str(int(value))
        else:
            parsed_stats[mapped_key] = str(value)

    return parsed_stats


def parse_equipment_effects_from_json(equipment_info: Dict[str, Any]) -> List[str]:
    """解析来自JSON的装备效果"""
    effects = []

    # 添加兵装效果
    effect_text = equipment_info.get("effect", "")
    if effect_text and effect_text.strip():
        effects.append(effect_text)

    # 添加技能强化
    skill_text = equipment_info.get("skill_enhancement", "")
    if skill_text and skill_text.strip():
        effects.append(skill_text)

    return effects


def build_description_from_json(equipment_info: Dict[str, Any]) -> str:
    """从JSON数据构建装备描述"""
    description_parts = []

    # 添加兵装效果
    effect_text = equipment_info.get("effect", "")
    if effect_text and effect_text.strip():
        description_parts.append(f"兵装效果：{effect_text}")

    # 添加技能强化
    skill_text = equipment_info.get("skill_enhancement", "")
    if skill_text and skill_text.strip():
        description_parts.append(f"技能强化：{skill_text}")

    return "\n".join(description_parts) if description_parts else "暂无描述"


def parse_equipment_effects(description: str) -> List[str]:
    """解析装备效果"""
    effects = []

    if not description:
        return effects

    # 清理描述文本
    cleaned_desc = re.sub(r"<[^>]+>", "", description)  # 移除HTML标签
    cleaned_desc = re.sub(r"\s+", " ", cleaned_desc)  # 合并空白字符
    cleaned_desc = cleaned_desc.strip()

    # 尝试提取效果描述
    # 按句号或分号分割
    sentences = re.split(r"[。；;]", cleaned_desc)

    for sentence in sentences:
        sentence = sentence.strip()
        if sentence and len(sentence) > 5:  # 过滤太短的句子
            effects.append(sentence)

    return effects[:3]  # 最多返回3个效果


def get_suitable_ships(equipment_name: str) -> List[str]:
    """获取适用舰船类型"""
    # 根据装备名称推测适用舰船
    ship_type_keywords = {
        "驱逐": ["驱逐"],
        "轻巡": ["轻巡"],
        "重巡": ["重巡"],
        "战列": ["战列", "战巡"],
        "航母": ["航母", "轻航"],
        "潜艇": ["潜艇"],
        "通用": ["驱逐", "轻巡", "重巡"],
    }

    suitable_ships = []
    equipment_name_lower = equipment_name.lower()

    for keyword, ship_types in ship_type_keywords.items():
        if keyword in equipment_name:
            suitable_ships.extend(ship_types)
            break

    # 如果没有匹配到，根据装备类型推测
    if not suitable_ships:
        if "主炮" in equipment_name:
            suitable_ships = ["驱逐", "轻巡", "重巡", "战列"]
        elif "副炮" in equipment_name:
            suitable_ships = ["战列", "战巡"]
        elif "鱼雷" in equipment_name:
            suitable_ships = ["驱逐", "轻巡", "重巡", "潜艇"]
        elif "防空" in equipment_name:
            suitable_ships = ["驱逐", "轻巡", "重巡", "战列"]
        elif (
            "战斗机" in equipment_name
            or "轰炸机" in equipment_name
            or "攻击机" in equipment_name
        ):
            suitable_ships = ["航母", "轻航"]
        else:
            suitable_ships = ["通用"]

    return suitable_ships


def get_obtain_method(equipment_name: str) -> str:
    """获取装备获取方式"""
    # 这里应该从数据库获取实际获取方式
    # 暂时根据装备名称推测
    if "MK" in equipment_name.upper() or "改" in equipment_name:
        return "科研/改造"
    elif "T3" in equipment_name or "金装" in equipment_name:
        return "装备箱/科研"
    elif "T2" in equipment_name or "紫装" in equipment_name:
        return "装备箱/掉落"
    elif "T1" in equipment_name or "蓝装" in equipment_name:
        return "装备箱/商店"
    else:
        return "多种途径"


def get_upgrade_materials(equipment_name: str) -> List[str]:
    """获取升级材料"""
    # 这里应该从数据库获取实际升级材料
    # 暂时返回通用材料
    return ["通用零件", "装备强化石", "资金"]


async def enhance_equipment_data(equipment_data: Dict[str, Any]):
    """增强装备数据"""
    try:
        # 添加额外的计算属性
        equipment_data["total_stats"] = calculate_total_stats(
            equipment_data.get("stats", {})
        )
        equipment_data["tier_rating"] = calculate_tier_rating(equipment_data)
        equipment_data["usage_tags"] = generate_usage_tags(equipment_data)

    except Exception as e:
        logger.warning(f"增强装备数据失败: {e}")


def calculate_total_stats(stats: Dict[str, str]) -> int:
    """计算总属性值"""
    total = 0
    for value in stats.values():
        try:
            # 提取数字部分
            numeric_value = re.search(r"\d+", str(value))
            if numeric_value:
                total += int(numeric_value.group())
        except (ValueError, TypeError):
            continue
    return total


def calculate_tier_rating(equipment_data: Dict[str, Any]) -> str:
    """计算装备评级"""
    rarity = equipment_data.get("rarity", "T1")
    total_stats = equipment_data.get("total_stats", 0)

    if rarity == "T5" or total_stats > 200:
        return "S+"
    elif rarity == "T4" or total_stats > 150:
        return "S"
    elif rarity == "T3" or total_stats > 100:
        return "A"
    elif rarity == "T2" or total_stats > 50:
        return "B"
    else:
        return "C"


def generate_usage_tags(equipment_data: Dict[str, Any]) -> List[str]:
    """生成使用标签"""
    tags = []

    equipment_type = equipment_data.get("type", "")
    stats = equipment_data.get("stats", {})

    # 根据装备类型添加标签
    if equipment_type in ["主炮"]:
        tags.append("输出")
        tags.append("主力")
    elif equipment_type in ["副炮"]:
        tags.append("支援")
        tags.append("防护")
    elif equipment_type in ["鱼雷"]:
        tags.append("爆发")
        tags.append("单体")
    elif equipment_type in ["防空炮"]:
        tags.append("防空")
        tags.append("保护")
    elif equipment_type in ["战斗机", "轰炸机", "攻击机"]:
        tags.append("制空")
        tags.append("航空")
    elif equipment_type in ["设备"]:
        tags.append("辅助")
        tags.append("增益")

    # 根据属性添加标签
    try:
        fire_power = int(stats.get("火力", "0"))
        torpedo = int(stats.get("雷击", "0"))
        aa = int(stats.get("防空", "0"))

        if fire_power > 50:
            tags.append("高火力")
        if torpedo > 50:
            tags.append("高雷击")
        if aa > 50:
            tags.append("强防空")
    except (ValueError, TypeError):
        pass

    return tags[:4]  # 最多返回4个标签


async def get_equipment_icon(equipment_id: str) -> Optional[Image.Image]:
    """获取装备图标"""
    try:
        # 尝试从本地资源获取
        icon_path = EQUIPMENT_ICON_PATH / f"{equipment_id}.png"
        if icon_path.exists():
            return Image.open(icon_path)

        # 缓存功能暂时禁用
        # cache_key = f"equipment_icon_{equipment_id}"
        # cached_icon = await gs_cache.get(cache_key)
        # if cached_icon:
        #     return cached_icon

        # 如果都没有，返回默认图标
        default_icon_path = EQUIPMENT_ICON_PATH / "default.png"
        if default_icon_path.exists():
            return Image.open(default_icon_path)

        return None

    except Exception as e:
        logger.warning(f"获取装备图标失败: {e}")
        return None
