from json import JSONDecodeError
from typing import Any, Dict, Optional
from asyncio import to_thread
from pathlib import Path

from gsuid_core.logger import logger

from ..utils.wiki_data import wiki_data, normalize_key
from ..utils.wiki_query import resolve_image_name
from .draw_augment_info import draw_augment_info
from ..utils.json_loader import load_json_list
from ..utils.wiki_render import render_wiki_record_image


def load_local_augment_data() -> list[dict[str, Any]]:
    """加载本地特殊兵装JSON数据"""
    try:
        json_file = Path(__file__).parent / "data" / "special_augments.json"

        augments = load_json_list(json_file, key="special_augments")
        return augments if isinstance(augments, list) else []
    except (OSError, JSONDecodeError) as e:
        logger.warning(f"[AzUID] 加载本地兵装数据失败: {e}")
        return []


def find_augment_by_name(augments: list, name: str) -> Optional[Dict]:
    """根据名称查找特殊兵装"""
    for augment in augments:
        augment_name = augment.get("name", "")
        if name in augment_name or augment_name in name:
            return augment
    return None


def parse_local_augment_data(augment: Dict) -> tuple:
    """解析本地JSON格式的特殊兵装数据"""
    # 解析属性数据 - 只取前两个属性作为第一栏和第二栏
    stats = {}
    stats_items = list(augment.get("stats", {}).items())

    # 只处理前两个属性
    for stat_name, stat_data in stats_items[:2]:
        if isinstance(stat_data, dict):
            stats[stat_name] = {
                "initial": stat_data.get("initial", 0),
                "enhanced": stat_data.get("max_enhance", 0),
                "retrofit": stat_data.get("retrofit", 0),
            }

    # 解析兵装效果 - 作为下方第一栏数据
    augment_effect_data = augment.get("augment_effect", {})
    effect_name = augment_effect_data.get("effect_name", "")
    effect_desc = augment_effect_data.get("effect_description", "")

    # 组合效果名称和描述
    if effect_name and effect_desc:
        augment_effect = f"{effect_name}: {effect_desc}"
    elif effect_name:
        augment_effect = effect_name
    elif effect_desc:
        augment_effect = effect_desc
    else:
        augment_effect = "暂无兵装效果信息"

    # 解析技能强化 - 作为下方第二栏数据
    skill_enhancement_data = augment.get("skill_enhancement", {})
    char_name = skill_enhancement_data.get("character_name", "")
    skill_name = skill_enhancement_data.get("skill_name", "")
    skill_desc = skill_enhancement_data.get("skill_description", "")

    # 直接使用skill_description作为描述栏位，避免重复显示角色和技能名称
    if skill_desc:
        skill_enhancement = skill_desc  # 直接使用描述，不重复角色技能名称
        # 技能类型标题显示角色和技能名称
        if char_name and skill_name:
            skill_type = f"{char_name} - {skill_name}"
        elif char_name:
            skill_type = char_name
        elif skill_name:
            skill_type = skill_name
        else:
            skill_type = "技能强化"
    else:
        skill_enhancement = "暂无技能强化信息"
        skill_type = "暂无"

    # 效果类型用于显示标题
    effect_type = effect_name if effect_name else "兵装效果"

    return stats, augment_effect, skill_enhancement, effect_type, skill_type


async def get_augment_img(name: str) -> bytes | str | None:
    """获取兵装图片 - 使用本地JSON数据渲染"""
    name, error = await to_thread(resolve_image_name, "augments", name)
    if error:
        return error

    rendered = await render_wiki_record_image("augments", name)
    if rendered:
        return rendered

    # 加载本地JSON数据
    augments = load_local_augment_data()
    if not augments:
        return None

    # 查找匹配的特殊兵装
    augment = find_augment_by_name(augments, name)
    if not augment:
        return None

    stats, augment_effect, skill_enhancement, effect_type, skill_type = parse_local_augment_data(augment)
    augment_name = augment.get("name", name)
    augment_name = augment_name if isinstance(augment_name, str) else name
    record = wiki_data.find_record("augment", augment_name, use_alias=False)
    icon_path = None
    if (
        record
        and "name" in record
        and isinstance(record["name"], str)
        and normalize_key(record["name"]) == normalize_key(augment_name)
    ):
        icon_path = wiki_data.local_asset_path(record)
    result = await draw_augment_info(
        augment_name,
        stats,
        augment_effect,
        skill_enhancement,
        effect_type,
        skill_type,
        icon_path=icon_path,
    )
    if result:
        return result

    return None
