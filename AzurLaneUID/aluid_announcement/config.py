"""
碧蓝航线公告推送配置
"""

import json
from copy import deepcopy
from typing import Any, Dict, List

from pydantic import JsonValue

from gsuid_core.logger import logger
from gsuid_core.utils.plugins_config.models import GSC, GsStrConfig, GsBoolConfig, GsListStrConfig
from gsuid_core.utils.plugins_config.gs_config import StringConfig

from ..utils.resource_path import ANNOUNCEMENT_CACHE_PATH, ANNOUNCEMENT_CONFIG_PATH

CONFIG_FILE = ANNOUNCEMENT_CONFIG_PATH

# 默认配置
DEFAULT_CONFIG = {
    "push_enabled": True,
    "check_interval": 30,  # 检查间隔（分钟）
    "last_announcement_ids": [],
    "sources": {
        "wiki": {
            "enabled": True,
            "url": "https://wiki.biligame.com/blhx/%E6%96%B0%E9%97%BB%E5%85%AC%E5%91%8A",
            "priority": 1,
        },
        "weibo": {
            "enabled": True,
            "uid": "3109024135",  # 碧蓝航线官方微博UID
            "priority": 2,
        },
        "bilibili": {
            "enabled": True,
            "uid": "233114659",  # 碧蓝航线官方B站UID
            "priority": 3,
        },
    },
    "filter": {
        "keywords": ["公告", "维护", "更新", "活动", "新增", "开启", "即将", "限时"],
        "exclude_keywords": ["测试", "内测"],
    },
    "push_settings": {
        "max_title_length": 50,
        "max_content_length": 200,
        "include_images": True,
        "delay_between_pushes": 3,  # 推送间隔（秒）
    },
}


def _value_at(config: dict[str, JsonValue], path: str) -> JsonValue:
    value: JsonValue = config
    for key in path.split("."):
        if not isinstance(value, dict) or key not in value:
            return None
        value = value[key]
    return value


class AnnouncementConfig:
    """公告配置管理器"""

    @classmethod
    def _load_config(cls) -> Dict[str, Any]:
        """加载配置"""
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    config = json.load(f)
                if isinstance(config, dict):
                    return cls._merge_config(DEFAULT_CONFIG, config)
                logger.warning("[AzUID] 旧公告配置必须是 JSON 对象，使用默认设置")
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                logger.warning(f"[AzUID] 无法读取旧公告配置：{type(exc).__name__}")

        return deepcopy(DEFAULT_CONFIG)

    @classmethod
    def _save_config(cls, config: Dict[str, Any]) -> None:
        """保存配置"""
        try:
            CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置文件失败: {e}")

    @classmethod
    def _merge_config(cls, default: Dict[str, Any], user: Dict[str, Any]) -> Dict[str, Any]:
        """合并配置，确保所有默认字段都存在"""
        result = deepcopy(default)
        for key, value in user.items():
            if key in result and isinstance(result[key], dict):
                if isinstance(value, dict):
                    result[key] = cls._merge_config(result[key], value)
            else:
                result[key] = value
        return result

    @classmethod
    def get_config(cls, key: str | None = None) -> Any:
        """获取配置"""
        if key in ANNOUNCEMENT_FIELDS:
            return deepcopy(announcement_settings[key].data)
        config = cls._load_config()
        for path in ANNOUNCEMENT_FIELDS:
            fields = path.split(".")
            parent = config
            for field in fields[:-1]:
                parent = parent[field]
            parent[fields[-1]] = deepcopy(announcement_settings[path].data)
        if key is None:
            return config

        return _value_at(config, key)

    @classmethod
    def set_config(cls, key: str, value: Any) -> None:
        """设置配置"""
        if key in ANNOUNCEMENT_FIELDS:
            if not announcement_settings.set_config(key, value):
                raise ValueError(f"公告设置值类型错误：{key}")
            return
        config = cls.get_config()
        keys = key.split(".")

        # 导航到目标位置
        current = config
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]

        # 设置值
        current[keys[-1]] = value
        for path in ANNOUNCEMENT_FIELDS:
            if path.startswith(key + "."):
                setting = _value_at(config, path)
                if setting is not None and not announcement_settings.set_config(path, setting):
                    raise ValueError(f"公告设置值类型错误：{path}")
        cls._save_config(config)

    @classmethod
    def is_push_enabled(cls) -> bool:
        """是否启用推送"""
        return cls.get_config("push_enabled") or False

    @classmethod
    def get_check_interval(cls) -> int:
        """获取检查间隔（分钟）"""
        return cls.get_config("check_interval") or 30

    @classmethod
    def get_last_announcement_ids(cls) -> List[str]:
        """获取最后的公告ID列表"""
        return cls.get_config("last_announcement_ids") or []

    @classmethod
    def set_last_announcement_ids(cls, ids: List[str]) -> None:
        """设置最后的公告ID列表"""
        cls.set_config("last_announcement_ids", ids)

    @classmethod
    def is_source_enabled(cls, source: str) -> bool:
        """检查数据源是否启用"""
        return cls.get_config(f"sources.{source}.enabled") or False

    @classmethod
    def get_source_config(cls, source: str) -> Dict[str, Any]:
        """获取数据源配置"""
        return cls.get_config(f"sources.{source}") or {}

    @classmethod
    def get_filter_keywords(cls) -> List[str]:
        """获取过滤关键词"""
        return cls.get_config("filter.keywords") or []

    @classmethod
    def get_exclude_keywords(cls) -> List[str]:
        """获取排除关键词"""
        return cls.get_config("filter.exclude_keywords") or []

    @classmethod
    def get_push_settings(cls) -> Dict[str, Any]:
        """获取推送设置"""
        return cls.get_config("push_settings") or {}

    @classmethod
    def reset_to_default(cls) -> None:
        """重置为默认配置"""
        for path, field in ANNOUNCEMENT_FIELDS.items():
            announcement_settings.set_config(path, deepcopy(field.data))
        cls._save_config(DEFAULT_CONFIG)


ANNOUNCEMENT_FIELDS: dict[str, GSC] = {
    "sources.wiki.enabled": GsBoolConfig("读取 Wiki 公告", "查询公告时读取碧蓝航线 Wiki。", True),
    "sources.weibo.enabled": GsBoolConfig("读取微博公告", "查询公告时读取指定微博账号。", True),
    "sources.bilibili.enabled": GsBoolConfig("读取 B 站公告", "查询公告时读取指定 B 站账号。", True),
    "sources.wiki.url": GsStrConfig(
        "Wiki 公告页", "填写新闻公告页的完整地址。", DEFAULT_CONFIG["sources"]["wiki"]["url"], regex=r"^https?://\S+$"
    ),
    "sources.weibo.uid": GsStrConfig(
        "微博公告账号 UID", "填写微博账号的数字 UID。", DEFAULT_CONFIG["sources"]["weibo"]["uid"], regex=r"^[0-9]+$"
    ),
    "sources.bilibili.uid": GsStrConfig(
        "B 站公告账号 UID", "填写 B 站账号的数字 UID。", DEFAULT_CONFIG["sources"]["bilibili"]["uid"], regex=r"^[0-9]+$"
    ),
    "filter.keywords": GsListStrConfig(
        "公告保留词", "标题或正文命中任一词时保留。清空后保留所有候选公告。", DEFAULT_CONFIG["filter"]["keywords"]
    ),
    "filter.exclude_keywords": GsListStrConfig(
        "公告排除词", "标题或正文命中任一词时排除。清空后关闭排除过滤。", DEFAULT_CONFIG["filter"]["exclude_keywords"]
    ),
}


def _initial_fields() -> dict[str, GSC]:
    fields = deepcopy(ANNOUNCEMENT_FIELDS)
    if SETTINGS_PATH.exists() or not CONFIG_FILE.is_file():
        return fields
    legacy = AnnouncementConfig._load_config()
    for path, field in fields.items():
        value = _value_at(legacy, path)
        if isinstance(field, GsListStrConfig) and isinstance(value, list) and all(isinstance(v, str) for v in value):
            field.data = [v for v in value if isinstance(v, str)]
        elif isinstance(field, GsBoolConfig) and isinstance(value, bool):
            field.data = value
        elif isinstance(field, GsStrConfig) and isinstance(value, str):
            field.data = value
    return fields


SETTINGS_PATH = ANNOUNCEMENT_CONFIG_PATH.with_name("settings.json")
SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
announcement_settings = StringConfig("AzurLaneUID 公告", SETTINGS_PATH, _initial_fields())


# 数据源配置
WIKI_CONFIG = {
    "base_url": "https://wiki.biligame.com/blhx",
    "announcement_page": "/新闻公告",
    "selectors": {
        "announcement_list": ".mw-parser-output",
        "title": "h2, h3",
        "date": ".date, .time",
        "content": "p, div",
    },
}

WEIBO_CONFIG = {
    "api_base": "https://m.weibo.cn/api",
    "user_id": "3109024135",  # 碧蓝航线官方微博
    "endpoints": {"user_info": "/container/getIndex", "user_posts": "/container/getIndex"},
}

BILIBILI_CONFIG = {
    "api_base": "https://api.bilibili.com",
    "user_id": "233114659",  # 碧蓝航线官方B站
    "endpoints": {
        "user_info": "/x/space/acc/info",
        "user_dynamics": "/x/polymer/web-dynamic/v1/feed/space",
        "user_videos": "/x/space/arc/search",
    },
}

# 缓存配置
CACHE_CONFIG = {
    "cache_dir": ANNOUNCEMENT_CACHE_PATH,
    "image_cache_days": 7,
    "data_cache_hours": 1,
    "max_cache_size_mb": 100,
}

# 确保缓存目录存在
CACHE_CONFIG["cache_dir"].mkdir(parents=True, exist_ok=True)
