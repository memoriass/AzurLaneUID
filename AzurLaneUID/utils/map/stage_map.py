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
    
    return stage_info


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
