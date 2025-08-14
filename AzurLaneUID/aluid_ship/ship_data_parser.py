"""
舰船数据解析模块
负责解析和增强舰船数据
"""

import asyncio
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from PIL import Image

from gsuid_core.logger import logger

from ..utils.resource_path import SHIP_ICON_PATH

# from gsuid_core.utils.cache import gs_cache  # 暂时禁用缓存


async def parse_ship_data(
    raw_data: Dict[str, Any], ship_name: str
) -> Optional[Dict[str, Any]]:
    """
    解析和增强舰船数据

    Args:
        raw_data: 原始舰船数据
        ship_name: 舰船名称

    Returns:
        增强后的舰船数据
    """
    try:
        # 基础数据
        parsed_data = {
            "id": generate_ship_id(ship_name),
            "name": raw_data.get("name", ship_name),
            "type": parse_ship_type(raw_data.get("type", "")),
            "rarity": parse_ship_rarity(raw_data.get("rarity", "")),
            "faction": parse_ship_faction(raw_data.get("faction", "")),
            "stats": parse_ship_stats(raw_data.get("stats", {})),
            "skills": parse_ship_skills(raw_data.get("skills", [])),
            "equipment": await get_recommended_equipment(ship_name),
            "description": raw_data.get("description", ""),
            "build_time": get_build_time(ship_name),
            "obtain_method": get_obtain_method(ship_name),
        }

        # 增强数据
        await enhance_ship_data(parsed_data)

        return parsed_data

    except Exception as e:
        logger.error(f"解析舰船数据失败: {e}")
        return None


def generate_ship_id(ship_name: str) -> str:
    """生成舰船ID"""
    # 简单的ID生成逻辑，实际应该从数据库或API获取
    return f"ship_{hash(ship_name) % 10000:04d}"


def parse_ship_type(ship_type: str) -> str:
    """解析舰船类型"""
    type_mapping = {
        "驱逐舰": "驱逐",
        "轻巡洋舰": "轻巡",
        "重巡洋舰": "重巡",
        "战列舰": "战列",
        "战斗巡洋舰": "战巡",
        "航空母舰": "航母",
        "轻型航空母舰": "轻航",
        "潜水艇": "潜艇",
        "重炮舰": "重炮",
        "维修舰": "维修",
        "监察舰": "监察",
    }

    for full_type, short_type in type_mapping.items():
        if full_type in ship_type:
            return short_type

    return ship_type or "未知"


def parse_ship_rarity(rarity: str) -> str:
    """解析舰船稀有度"""
    rarity_mapping = {
        "普通": "N",
        "稀有": "R",
        "精锐": "SR",
        "超稀有": "SSR",
        "海上传奇": "UR",
        "决战方案": "DR",
    }

    for full_rarity, short_rarity in rarity_mapping.items():
        if full_rarity in rarity:
            return short_rarity

    # 尝试从星级解析
    star_match = re.search(r"(\d+)星", rarity)
    if star_match:
        stars = int(star_match.group(1))
        if stars <= 2:
            return "N"
        elif stars == 3:
            return "R"
        elif stars == 4:
            return "SR"
        elif stars == 5:
            return "SSR"
        elif stars >= 6:
            return "UR"

    return rarity or "N"


def parse_ship_faction(faction: str) -> str:
    """解析舰船阵营"""
    faction_mapping = {
        "白鹰": "白鹰",
        "皇家": "皇家",
        "重樱": "重樱",
        "铁血": "铁血",
        "东煌": "东煌",
        "撒丁帝国": "撒丁",
        "北方联合": "北联",
        "自由鸢尾": "鸢尾",
        "维希教廷": "维希",
        "其他": "其他",
    }

    for full_faction, short_faction in faction_mapping.items():
        if full_faction in faction:
            return short_faction

    return faction or "未知"


def parse_ship_stats(stats: Dict[str, Any]) -> Dict[str, str]:
    """解析舰船属性"""
    parsed_stats = {}

    # 标准属性映射
    stat_mapping = {
        "耐久": "耐久",
        "火力": "火力",
        "雷击": "雷击",
        "防空": "防空",
        "航空": "航空",
        "装甲": "装甲",
        "机动": "机动",
        "幸运": "幸运",
        "消耗": "消耗",
        "装填": "装填",
    }

    for key, value in stats.items():
        mapped_key = stat_mapping.get(key, key)
        if isinstance(value, (int, float)):
            parsed_stats[mapped_key] = str(int(value))
        else:
            parsed_stats[mapped_key] = str(value)

    return parsed_stats


def parse_ship_skills(skills: List[str]) -> List[str]:
    """解析舰船技能"""
    parsed_skills = []

    for skill in skills:
        if isinstance(skill, str) and skill.strip():
            # 清理技能描述
            cleaned_skill = re.sub(r"<[^>]+>", "", skill)  # 移除HTML标签
            cleaned_skill = re.sub(r"\s+", " ", cleaned_skill)  # 合并空白字符
            cleaned_skill = cleaned_skill.strip()

            if cleaned_skill:
                parsed_skills.append(cleaned_skill)

    return parsed_skills


async def get_recommended_equipment(ship_name: str) -> List[str]:
    """获取推荐装备"""
    # 这里应该从数据库或配置文件获取推荐装备
    # 暂时返回一些通用推荐
    equipment_recommendations = {
        "驱逐": ["127mm单装炮MK30", "533mm四联装鱼雷", "防空雷达"],
        "轻巡": ["155mm三联装炮", "533mm三联装鱼雷", "防空炮"],
        "重巡": ["203mm连装炮", "533mm四联装鱼雷", "防空炮"],
        "战列": ["406mm三联装炮MK6", "127mm单装高角炮", "白鹰雷达"],
        "航母": ["F6F地狱猫", "SB2C地狱俯冲者", "防空雷达"],
        "潜艇": ["533mm鱼雷", "100mm单装炮", "改良型声呐"],
    }

    # 根据舰船名称推测类型并返回推荐装备
    for ship_type, equipment in equipment_recommendations.items():
        if ship_type in ship_name:
            return equipment

    return ["通用装备", "防空炮", "雷达"]


def get_build_time(ship_name: str) -> str:
    """获取建造时间"""
    # 这里应该从数据库获取实际建造时间
    # 暂时返回默认值
    return "未知"


def get_obtain_method(ship_name: str) -> str:
    """获取获取方式"""
    # 这里应该从数据库获取实际获取方式
    # 暂时返回默认值
    return "建造/掉落"


async def enhance_ship_data(ship_data: Dict[str, Any]):
    """增强舰船数据"""
    try:
        # 添加额外的计算属性
        ship_data["total_stats"] = calculate_total_stats(ship_data.get("stats", {}))
        ship_data["tier_rating"] = calculate_tier_rating(ship_data)
        ship_data["role_tags"] = generate_role_tags(ship_data)

    except Exception as e:
        logger.warning(f"增强舰船数据失败: {e}")


def calculate_total_stats(stats: Dict[str, str]) -> int:
    """计算总属性值"""
    total = 0
    for value in stats.values():
        try:
            total += int(value)
        except (ValueError, TypeError):
            continue
    return total


def calculate_tier_rating(ship_data: Dict[str, Any]) -> str:
    """计算舰船评级"""
    rarity = ship_data.get("rarity", "N")
    total_stats = ship_data.get("total_stats", 0)

    if rarity == "UR" or total_stats > 2000:
        return "T0"
    elif rarity == "SSR" or total_stats > 1500:
        return "T1"
    elif rarity == "SR" or total_stats > 1000:
        return "T2"
    else:
        return "T3"


def generate_role_tags(ship_data: Dict[str, Any]) -> List[str]:
    """生成角色标签"""
    tags = []

    ship_type = ship_data.get("type", "")
    stats = ship_data.get("stats", {})

    # 根据舰船类型添加标签
    if ship_type in ["驱逐"]:
        tags.append("鱼雷")
        tags.append("机动")
    elif ship_type in ["轻巡", "重巡"]:
        tags.append("炮击")
        tags.append("防空")
    elif ship_type in ["战列", "战巡"]:
        tags.append("主力")
        tags.append("火力")
    elif ship_type in ["航母", "轻航"]:
        tags.append("制空")
        tags.append("输出")
    elif ship_type in ["潜艇"]:
        tags.append("隐蔽")
        tags.append("支援")

    # 根据属性添加标签
    try:
        fire_power = int(stats.get("火力", "0"))
        torpedo = int(stats.get("雷击", "0"))
        aa = int(stats.get("防空", "0"))

        if fire_power > 150:
            tags.append("高火力")
        if torpedo > 150:
            tags.append("高雷击")
        if aa > 150:
            tags.append("防空强")
    except (ValueError, TypeError):
        pass

    return tags[:4]  # 最多返回4个标签


async def get_ship_icon(ship_id: str) -> Optional[Image.Image]:
    """获取舰船头像"""
    try:
        # 尝试从本地资源获取
        icon_path = SHIP_ICON_PATH / f"{ship_id}.png"
        if icon_path.exists():
            return Image.open(icon_path)

        # 缓存功能暂时禁用
        # cache_key = f"ship_icon_{ship_id}"
        # cached_icon = await gs_cache.get(cache_key)
        # if cached_icon:
        #     return cached_icon

        # 如果都没有，返回默认头像
        default_icon_path = SHIP_ICON_PATH / "default.png"
        if default_icon_path.exists():
            return Image.open(default_icon_path)

        return None

    except Exception as e:
        logger.warning(f"获取舰船头像失败: {e}")
        return None


async def get_ship_card(ship_id: str) -> Optional[Image.Image]:
    """获取舰船卡片背景"""
    try:
        # 类似头像的获取逻辑
        from ..utils.resource_path import SHIP_CARD_PATH

        card_path = SHIP_CARD_PATH / f"{ship_id}.png"
        if card_path.exists():
            return Image.open(card_path)

        return None

    except Exception as e:
        logger.warning(f"获取舰船卡片失败: {e}")
        return None
