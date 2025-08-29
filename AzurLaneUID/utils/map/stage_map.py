"""
碧蓝航线地图关卡数据映射模块
提供地图关卡的ID映射和查询功能
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

# 数据文件路径
STAGE_MAP_FILE = Path(__file__).parent / "data" / "stage_map.json"

# 缓存数据
_stage_id_to_name: Optional[Dict[str, str]] = None
_stage_name_to_id: Optional[Dict[str, str]] = None


def _load_stage_data() -> None:
    """加载地图关卡映射数据"""
    global _stage_id_to_name, _stage_name_to_id

    if _stage_id_to_name is not None and _stage_name_to_id is not None:
        return

    try:
        with open(STAGE_MAP_FILE, "r", encoding="utf-8") as f:
            id_to_name = json.load(f)

        # 创建双向映射
        _stage_id_to_name = id_to_name
        _stage_name_to_id = {name: stage_id for stage_id, name in id_to_name.items()}

    except Exception as e:
        print(f"❌ 加载地图关卡数据失败: {e}")
        _stage_id_to_name = {}
        _stage_name_to_id = {}


def stage_name_to_id(stage_name: str) -> Optional[str]:
    """
    根据地图关卡名称获取ID

    Args:
        stage_name: 地图关卡名称

    Returns:
        地图关卡ID，如果未找到返回None
    """
    _load_stage_data()
    if _stage_name_to_id is None:
        return None
    return _stage_name_to_id.get(stage_name)


def stage_id_to_name(stage_id: str) -> Optional[str]:
    """
    根据地图关卡ID获取名称

    Args:
        stage_id: 地图关卡ID

    Returns:
        地图关卡名称，如果未找到返回None
    """
    _load_stage_data()
    if _stage_id_to_name is None:
        return None
    return _stage_id_to_name.get(stage_id)


def get_stage_info(stage_name: str) -> Optional[Dict]:
    """
    获取地图关卡详细信息

    Args:
        stage_name: 地图关卡名称

    Returns:
        地图关卡信息字典，如果未找到返回None
    """
    _load_stage_data()
    stage_id = stage_name_to_id(stage_name)
    if not stage_id:
        return None

    # 解析关卡信息
    stage_info = {
        "id": stage_id,
        "name": stage_name,
        "chapter": None,
        "stage": None,
        "difficulty": "普通",
        "is_hard": False,
    }

    # 解析章节和关卡
    if "H" in stage_name:
        stage_info["difficulty"] = "困难"
        stage_info["is_hard"] = True
        base_name = stage_name.replace("H", "")
    else:
        base_name = stage_name

    # 解析章节和关卡编号
    parts = base_name.split("-")
    if len(parts) == 2:
        try:
            stage_info["chapter"] = int(parts[0])
            stage_info["stage"] = int(parts[1])
        except ValueError:
            pass

    # 添加Wiki风格的详细信息
    stage_info.update(_get_wiki_style_info(stage_info))

    return stage_info


def _get_wiki_style_info(stage_info: Dict) -> Dict:
    """获取Wiki风格的详细信息"""
    chapter = stage_info.get("chapter")
    is_hard = stage_info.get("is_hard", False)
    stage_name = stage_info.get("name", "")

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
        "boss_position": _get_boss_position(stage_name),
        "boss_composition": _get_boss_composition(stage_name),
        "notes": _get_stage_notes(stage_name),
        "oil_limit": _get_oil_limit(chapter, is_hard),
    }


def _get_stage_description(
    stage_name: str, chapter: Optional[int], is_hard: bool
) -> str:
    """获取关卡介绍"""
    if not chapter:
        return "暂无介绍"

    if is_hard:
        return f"第{chapter}章困难模式关卡，挑战性更高，奖励更丰富。"
    else:
        return f"第{chapter}章主线关卡，推进主线剧情的重要关卡。"


def _get_required_level(chapter: Optional[int], is_hard: bool) -> int:
    """获取开放等级要求"""
    if not chapter:
        return 1

    base_level = min(10 + chapter * 5, 80)
    if is_hard:
        base_level += 10

    return base_level


def _get_air_power(chapter: Optional[int], is_hard: bool) -> int:
    """获取敌方制空值"""
    if not chapter:
        return 0

    base_power = chapter * 50 + 100
    if is_hard:
        base_power = int(base_power * 1.3)

    return base_power


def _get_recommended_air_power(chapter: Optional[int], is_hard: bool) -> int:
    """获取推荐制空值"""
    enemy_power = _get_air_power(chapter, is_hard)
    return int(enemy_power * 1.3)


def _get_danger_level(chapter: Optional[int], is_hard: bool) -> int:
    """获取危险等级"""
    if not chapter:
        return 1

    level = min(chapter, 8)
    if is_hard:
        level = min(level + 2, 8)

    return level


def _get_required_scout(chapter: Optional[int], is_hard: bool) -> int:
    """获取侦查值要求"""
    if not chapter:
        return 50

    base_scout = chapter * 20 + 50
    if is_hard:
        base_scout = int(base_scout * 1.2)

    return base_scout


def _get_signal_strength(chapter: Optional[int], is_hard: bool) -> int:
    """获取信号强度要求"""
    if not chapter:
        return 1

    strength = min(chapter // 2 + 1, 5)
    if is_hard:
        strength = min(strength + 1, 5)

    return strength


def _get_clear_reward(chapter: Optional[int], is_hard: bool) -> str:
    """获取通关奖励"""
    if not chapter:
        return "无"

    if is_hard:
        return "心智魔方、装备设计图、高级科技箱"
    else:
        return "经验、物资、装备部件"


def _get_three_star_reward(chapter: Optional[int], is_hard: bool) -> str:
    """获取三星奖励"""
    if not chapter:
        return "无"

    if is_hard:
        return "心智魔方、高级装备设计图"
    else:
        return "装备部件、科技箱"


def _get_enemy_level(chapter: Optional[int], is_hard: bool) -> str:
    """获取敌舰等级"""
    if not chapter:
        return "1-5"

    base_level = chapter * 8 + 10
    if is_hard:
        base_level += 15

    return f"{base_level}/{base_level+1}/{base_level+2}/{base_level+3}"


def _get_fleet_exp(chapter: Optional[int], is_hard: bool, fleet_type: str) -> int:
    """获取舰队经验值"""
    if not chapter:
        return 50

    base_exp = chapter * 30 + 100
    if is_hard:
        base_exp = int(base_exp * 1.5)

    multipliers = {"small": 1.0, "medium": 1.2, "large": 1.5}
    return int(base_exp * multipliers.get(fleet_type, 1.0))


def _get_boss_position(stage_name: str) -> str:
    """获取BOSS位置"""
    return "地图右下角区域"


def _get_boss_composition(stage_name: str) -> str:
    """获取BOSS阵容"""
    if stage_name.endswith("H"):
        return "精英级BOSS舰队"
    else:
        return "标准BOSS舰队"


def _get_stage_notes(stage_name: str) -> str:
    """获取关卡备注"""
    return "击败一次旗舰后即可通关"


def _get_oil_limit(chapter: Optional[int], is_hard: bool) -> int:
    """获取油耗上限"""
    if not chapter:
        return 20

    base_oil = min(20 + chapter * 2, 50)
    if is_hard:
        base_oil += 10

    return base_oil


def get_chapter_stages(chapter: int, include_hard: bool = True) -> List[str]:
    """
    获取指定章节的所有关卡

    Args:
        chapter: 章节编号
        include_hard: 是否包含困难模式

    Returns:
        该章节的关卡名称列表
    """
    _load_stage_data()
    if _stage_name_to_id is None:
        return []

    stages = []
    for stage_name in _stage_name_to_id.keys():
        stage_info = get_stage_info(stage_name)
        if stage_info and stage_info["chapter"] == chapter:
            if include_hard or not stage_info["is_hard"]:
                stages.append(stage_name)

    # 排序：普通模式在前，困难模式在后
    stages.sort(key=lambda x: (x.endswith("H"), x))
    return stages


def get_all_stage_names() -> List[str]:
    """
    获取所有地图关卡名称列表

    Returns:
        地图关卡名称列表
    """
    _load_stage_data()
    if _stage_name_to_id is None:
        return []
    return list(_stage_name_to_id.keys())


def get_all_stage_ids() -> List[str]:
    """
    获取所有地图关卡ID列表

    Returns:
        地图关卡ID列表
    """
    _load_stage_data()
    if _stage_id_to_name is None:
        return []
    return list(_stage_id_to_name.keys())


def search_stage_by_keyword(keyword: str) -> List[str]:
    """
    根据关键词搜索地图关卡

    Args:
        keyword: 搜索关键词

    Returns:
        匹配的地图关卡名称列表
    """
    _load_stage_data()

    if _stage_name_to_id is None:
        return []

    results = []
    keyword_lower = keyword.lower()

    for stage_name in _stage_name_to_id.keys():
        if keyword_lower in stage_name.lower():
            results.append(stage_name)

    return results


def get_stages_by_difficulty(difficulty: str = "普通") -> List[str]:
    """
    根据难度获取地图关卡列表

    Args:
        difficulty: 难度 ("普通", "困难")

    Returns:
        该难度的地图关卡名称列表
    """
    _load_stage_data()

    if _stage_name_to_id is None:
        return []

    results = []
    for stage_name in _stage_name_to_id.keys():
        stage_info = get_stage_info(stage_name)
        if stage_info and stage_info["difficulty"] == difficulty:
            results.append(stage_name)

    return results


def is_valid_stage(stage_name: str) -> bool:
    """
    检查是否为有效的地图关卡名称

    Args:
        stage_name: 地图关卡名称

    Returns:
        是否为有效关卡
    """
    _load_stage_data()
    if _stage_name_to_id is None:
        return False
    return stage_name in _stage_name_to_id


def get_stage_stats() -> Dict[str, int]:
    """
    获取地图关卡统计信息

    Returns:
        统计信息字典
    """
    _load_stage_data()

    if _stage_name_to_id is None:
        return {"total": 0, "normal": 0, "hard": 0, "chapters": 0}

    normal_stages = get_stages_by_difficulty("普通")
    hard_stages = get_stages_by_difficulty("困难")

    # 统计章节数
    chapters = set()
    for stage_name in _stage_name_to_id.keys():
        stage_info = get_stage_info(stage_name)
        if stage_info and stage_info["chapter"]:
            chapters.add(stage_info["chapter"])

    return {
        "total": len(_stage_name_to_id),
        "normal": len(normal_stages),
        "hard": len(hard_stages),
        "chapters": len(chapters),
    }
