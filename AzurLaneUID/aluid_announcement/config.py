"""
碧蓝航线公告推送配置
"""

import json
from pathlib import Path
from typing import List, Dict, Any

# 配置文件路径
CONFIG_DIR = Path(__file__).parent / "config"
CONFIG_DIR.mkdir(exist_ok=True)
CONFIG_FILE = CONFIG_DIR / "announcement_config.json"

# 默认配置
DEFAULT_CONFIG = {
    "push_enabled": True,
    "check_interval": 30,  # 检查间隔（分钟）
    "last_announcement_ids": [],
    "sources": {
        "wiki": {
            "enabled": True,
            "url": "https://wiki.biligame.com/blhx/%E6%96%B0%E9%97%BB%E5%85%AC%E5%91%8A",
            "priority": 1
        },
        "weibo": {
            "enabled": True,
            "uid": "3109024135",  # 碧蓝航线官方微博UID
            "priority": 2
        },
        "bilibili": {
            "enabled": True,
            "uid": "233114659",  # 碧蓝航线官方B站UID
            "priority": 3
        }
    },
    "filter": {
        "keywords": ["公告", "维护", "更新", "活动", "新增", "开启", "即将", "限时"],
        "exclude_keywords": ["测试", "内测"]
    },
    "push_settings": {
        "max_title_length": 50,
        "max_content_length": 200,
        "include_images": True,
        "delay_between_pushes": 3  # 推送间隔（秒）
    }
}


class AnnouncementConfig:
    """公告配置管理器"""
    
    @classmethod
    def _load_config(cls) -> Dict[str, Any]:
        """加载配置"""
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                # 合并默认配置，确保所有字段都存在
                return cls._merge_config(DEFAULT_CONFIG, config)
            except Exception as e:
                print(f"加载配置文件失败: {e}")
        
        # 如果文件不存在或加载失败，使用默认配置
        cls._save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    
    @classmethod
    def _save_config(cls, config: Dict[str, Any]) -> None:
        """保存配置"""
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置文件失败: {e}")
    
    @classmethod
    def _merge_config(cls, default: Dict[str, Any], user: Dict[str, Any]) -> Dict[str, Any]:
        """合并配置，确保所有默认字段都存在"""
        result = default.copy()
        for key, value in user.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = cls._merge_config(result[key], value)
            else:
                result[key] = value
        return result
    
    @classmethod
    def get_config(cls, key: str = None) -> Any:
        """获取配置"""
        config = cls._load_config()
        if key is None:
            return config
        
        keys = key.split('.')
        value = config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return None
        return value
    
    @classmethod
    def set_config(cls, key: str, value: Any) -> None:
        """设置配置"""
        config = cls._load_config()
        keys = key.split('.')
        
        # 导航到目标位置
        current = config
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        
        # 设置值
        current[keys[-1]] = value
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
        cls._save_config(DEFAULT_CONFIG)


# 数据源配置
WIKI_CONFIG = {
    "base_url": "https://wiki.biligame.com/blhx",
    "announcement_page": "/新闻公告",
    "selectors": {
        "announcement_list": ".mw-parser-output",
        "title": "h2, h3",
        "date": ".date, .time",
        "content": "p, div"
    }
}

WEIBO_CONFIG = {
    "api_base": "https://m.weibo.cn/api",
    "user_id": "3109024135",  # 碧蓝航线官方微博
    "endpoints": {
        "user_info": "/container/getIndex",
        "user_posts": "/container/getIndex"
    }
}

BILIBILI_CONFIG = {
    "api_base": "https://api.bilibili.com",
    "user_id": "233114659",  # 碧蓝航线官方B站
    "endpoints": {
        "user_info": "/x/space/acc/info",
        "user_dynamics": "/x/polymer/web-dynamic/v1/feed/space",
        "user_videos": "/x/space/arc/search"
    }
}

# 缓存配置
CACHE_CONFIG = {
    "cache_dir": Path(__file__).parent / "cache",
    "image_cache_days": 7,
    "data_cache_hours": 1,
    "max_cache_size_mb": 100
}

# 确保缓存目录存在
CACHE_CONFIG["cache_dir"].mkdir(exist_ok=True)
