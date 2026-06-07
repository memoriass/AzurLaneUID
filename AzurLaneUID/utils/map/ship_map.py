from pathlib import Path
from typing import Any, Dict, Optional

from gsuid_core.logger import logger

from ..json_loader import load_json_dict

# 数据文件路径
MAP_DATA_PATH = Path(__file__).parent / "data"
SHIP_MAP_FILE = MAP_DATA_PATH / "ship_map.json"

# 缓存
_ship_name_to_id_map: Optional[Dict[str, str]] = None
_ship_id_to_name_map: Optional[Dict[str, str]] = None
_ship_info_map: Optional[Dict[str, Dict[str, Any]]] = None


def _load_ship_map() -> Dict[str, Any]:
    """加载舰船映射数据"""
    global _ship_name_to_id_map, _ship_id_to_name_map, _ship_info_map

    if _ship_name_to_id_map is not None:
        return {
            "name_to_id": _ship_name_to_id_map,
            "id_to_name": _ship_id_to_name_map,
            "info": _ship_info_map,
        }

    try:
        data = load_json_dict(SHIP_MAP_FILE)
        if data:
            if "name_to_id" in data or "id_to_name" in data:
                _ship_name_to_id_map = data.get("name_to_id", {})
                _ship_id_to_name_map = data.get("id_to_name", {})
                _ship_info_map = data.get("info", {})
            else:
                _ship_id_to_name_map = {str(k): str(v) for k, v in data.items()}
                _ship_name_to_id_map = {
                    v: k for k, v in _ship_id_to_name_map.items()
                }
                _ship_info_map = {}

            logger.info(f"成功加载舰船映射数据: {len(_ship_name_to_id_map)} 条")
        else:
            logger.warning(f"舰船映射数据不存在: {SHIP_MAP_FILE}")
            _ship_name_to_id_map = {}
            _ship_id_to_name_map = {}
            _ship_info_map = {}

    except Exception as e:
        logger.error(f"加载舰船映射数据失败: {e}")
        _ship_name_to_id_map = {}
        _ship_id_to_name_map = {}
        _ship_info_map = {}

    return {
        "name_to_id": _ship_name_to_id_map,
        "id_to_name": _ship_id_to_name_map,
        "info": _ship_info_map,
    }


def ship_name_to_id(ship_name: str) -> Optional[str]:
    """
    根据舰船名称获取ID

    Args:
        ship_name: 舰船名称

    Returns:
        舰船ID，如果找不到则返回None
    """
    if not ship_name:
        return None

    ship_map = _load_ship_map()
    return ship_map["name_to_id"].get(ship_name)


def ship_id_to_name(ship_id: str) -> Optional[str]:
    """
    根据舰船ID获取名称

    Args:
        ship_id: 舰船ID

    Returns:
        舰船名称，如果找不到则返回None
    """
    if not ship_id:
        return None

    ship_map = _load_ship_map()
    return ship_map["id_to_name"].get(ship_id)


def get_ship_info(ship_name: str) -> Optional[Dict[str, Any]]:
    """
    获取舰船详细信息

    Args:
        ship_name: 舰船名称

    Returns:
        舰船信息字典，如果找不到则返回None
    """
    if not ship_name:
        return None

    ship_map = _load_ship_map()
    return ship_map["info"].get(ship_name)


def get_all_ship_names() -> list[str]:
    """获取所有舰船名称"""
    ship_map = _load_ship_map()
    return list(ship_map["name_to_id"].keys())


def get_all_ship_ids() -> list[str]:
    """获取所有舰船ID"""
    ship_map = _load_ship_map()
    return list(ship_map["id_to_name"].keys())


def reload_ship_map():
    """重新加载舰船映射数据"""
    global _ship_name_to_id_map, _ship_id_to_name_map, _ship_info_map
    _ship_name_to_id_map = None
    _ship_id_to_name_map = None
    _ship_info_map = None
    _load_ship_map()
    logger.info("舰船映射数据已重新加载")
