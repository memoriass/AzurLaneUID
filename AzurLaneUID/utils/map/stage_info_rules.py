from __future__ import annotations

from typing import Any


def build_wiki_style_info(stage_info: dict[str, Any]) -> dict[str, Any]:
    """Build local fallback metadata for stage records."""

    chapter = stage_info.get("chapter")
    is_hard = bool(stage_info.get("is_hard", False))
    stage_name = str(stage_info.get("name", ""))

    return {
        "description": _get_stage_description(stage_name, chapter, is_hard),
        "required_level": _get_required_level(chapter, is_hard),
        "air_power": _get_air_power(chapter, is_hard),
        "recommended_air_power": _get_recommended_air_power(chapter, is_hard),
        "danger_level": _get_danger_level(chapter, is_hard),
        "required_scout": _get_required_scout(chapter, is_hard),
        "signal_strength": _get_signal_strength(chapter, is_hard),
        "clear_reward": _get_clear_reward(chapter, is_hard),
        "three_star_condition": "击破敌方旗舰/击破护卫舰队/击破所有敌舰",
        "three_star_reward": _get_three_star_reward(chapter, is_hard),
        "drops": "物资、舰船、设计图、装备部件T1T2T3、科技箱T1T2T3T4",
        "enemy_level": _get_enemy_level(chapter, is_hard),
        "small_fleet_exp": _get_fleet_exp(chapter, is_hard, "small"),
        "medium_fleet_exp": _get_fleet_exp(chapter, is_hard, "medium"),
        "large_fleet_exp": _get_fleet_exp(chapter, is_hard, "large"),
        "boss_position": "地图右下角区域",
        "boss_composition": _get_boss_composition(stage_name),
        "notes": "击败一次旗舰后即可通关",
        "oil_limit": _get_oil_limit(chapter, is_hard),
    }


def _get_stage_description(
    stage_name: str,
    chapter: int | None,
    is_hard: bool,
) -> str:
    if not chapter:
        return "暂无介绍"
    if is_hard:
        return f"第{chapter}章困难模式关卡，挑战性更高，奖励更丰富。"
    return f"第{chapter}章主线关卡，推进主线剧情的重要关卡。"


def _get_required_level(chapter: int | None, is_hard: bool) -> int:
    if not chapter:
        return 1
    base_level = min(10 + chapter * 5, 80)
    return base_level + 10 if is_hard else base_level


def _get_air_power(chapter: int | None, is_hard: bool) -> int:
    if not chapter:
        return 0
    base_power = chapter * 50 + 100
    return int(base_power * 1.3) if is_hard else base_power


def _get_recommended_air_power(chapter: int | None, is_hard: bool) -> int:
    return int(_get_air_power(chapter, is_hard) * 1.3)


def _get_danger_level(chapter: int | None, is_hard: bool) -> int:
    if not chapter:
        return 1
    level = min(chapter, 8)
    return min(level + 2, 8) if is_hard else level


def _get_required_scout(chapter: int | None, is_hard: bool) -> int:
    if not chapter:
        return 50
    base_scout = chapter * 20 + 50
    return int(base_scout * 1.2) if is_hard else base_scout


def _get_signal_strength(chapter: int | None, is_hard: bool) -> int:
    if not chapter:
        return 1
    strength = min(chapter // 2 + 1, 5)
    return min(strength + 1, 5) if is_hard else strength


def _get_clear_reward(chapter: int | None, is_hard: bool) -> str:
    if not chapter:
        return "无"
    if is_hard:
        return "心智魔方、装备设计图、高级科技箱"
    return "经验、物资、装备部件"


def _get_three_star_reward(chapter: int | None, is_hard: bool) -> str:
    if not chapter:
        return "无"
    if is_hard:
        return "心智魔方、高级装备设计图"
    return "装备部件、科技箱"


def _get_enemy_level(chapter: int | None, is_hard: bool) -> str:
    if not chapter:
        return "1-5"
    base_level = chapter * 8 + 10
    if is_hard:
        base_level += 15
    return f"{base_level}/{base_level + 1}/{base_level + 2}/{base_level + 3}"


def _get_fleet_exp(chapter: int | None, is_hard: bool, fleet_type: str) -> int:
    if not chapter:
        return 50
    base_exp = chapter * 30 + 100
    if is_hard:
        base_exp = int(base_exp * 1.5)
    multipliers = {"small": 1.0, "medium": 1.2, "large": 1.5}
    return int(base_exp * multipliers.get(fleet_type, 1.0))


def _get_boss_composition(stage_name: str) -> str:
    if stage_name.endswith("H"):
        return "精英级BOSS舰队"
    return "标准BOSS舰队"


def _get_oil_limit(chapter: int | None, is_hard: bool) -> int:
    if not chapter:
        return 20
    base_oil = min(20 + chapter * 2, 50)
    return base_oil + 10 if is_hard else base_oil
