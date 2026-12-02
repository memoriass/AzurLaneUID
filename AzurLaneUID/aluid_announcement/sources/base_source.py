"""
公告数据源基类
"""

import time
import hashlib
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from datetime import datetime

import aiohttp

from gsuid_core.logger import logger

from ..config import AnnouncementConfig


class BaseAnnouncementSource(ABC):
    """公告数据源基类"""

    def __init__(self, source_name: str):
        self.source_name = source_name
        self.session: Optional[aiohttp.ClientSession] = None
        self.errors: list[str] = []

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.errors.clear()
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/91.0.4472.124 Safari/537.36"
                )
            },
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()

    @abstractmethod
    async def get_announcements(self) -> List[Dict[str, Any]]:
        """
        获取公告列表

        Returns:
            公告列表，每个公告包含以下字段：
            - id: 公告ID
            - title: 标题
            - content: 内容摘要
            - publish_time: 发布时间戳
            - url: 原文链接
            - source: 数据源名称
            - type: 公告类型（如：维护、活动、更新等）
            - images: 图片链接列表
        """
        pass

    def is_enabled(self) -> bool:
        """检查数据源是否启用"""
        return AnnouncementConfig.is_source_enabled(self.source_name)

    def generate_id(self, content: str) -> str:
        """根据内容生成唯一ID"""
        return hashlib.md5(content.encode("utf-8")).hexdigest()[:12]

    def parse_time(self, time_str: str) -> int:
        """解析时间字符串为时间戳"""
        try:
            # 尝试多种时间格式
            formats = [
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M",
                "%Y-%m-%d",
                "%m-%d %H:%M",
                "%m月%d日",
                "%Y年%m月%d日",
                "%Y年%m月%d日 %H:%M",
            ]

            for fmt in formats:
                try:
                    dt = datetime.strptime(time_str, fmt)
                    # 如果没有年份，使用当前年份
                    if dt.year == 1900:
                        dt = dt.replace(year=datetime.now().year)
                    return int(dt.timestamp())
                except ValueError:
                    continue

            # 如果都失败了，返回当前时间
            logger.warning(f"无法解析时间字符串: {time_str}")
            return int(time.time())

        except Exception as e:
            logger.error(f"解析时间失败: {e}")
            return int(time.time())

    def filter_announcement(self, announcement: Dict[str, Any]) -> bool:
        """
        过滤公告

        Args:
            announcement: 公告数据

        Returns:
            是否保留该公告
        """
        title = announcement.get("title", "").lower()
        content = announcement.get("content", "").lower()
        text = f"{title} {content}"

        # 检查包含关键词
        keywords = AnnouncementConfig.get_filter_keywords()
        if keywords:
            has_keyword = any(keyword.lower() in text for keyword in keywords)
            if not has_keyword:
                return False

        # 检查排除关键词
        exclude_keywords = AnnouncementConfig.get_exclude_keywords()
        if exclude_keywords:
            has_exclude = any(keyword.lower() in text for keyword in exclude_keywords)
            if has_exclude:
                return False

        return True

    def clean_text(self, text: str) -> str:
        """清理文本内容"""
        if not text:
            return ""

        # 移除多余的空白字符
        text = " ".join(text.split())

        # 移除HTML标签（简单处理）
        import re

        text = re.sub(r"<[^>]+>", "", text)

        # 移除特殊字符
        text = re.sub(r"[^\w\s\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]", "", text)

        return text.strip()

    def truncate_text(self, text: str, max_length: int) -> str:
        """截断文本"""
        if len(text) <= max_length:
            return text
        return text[: max_length - 3] + "..."

    async def fetch_url(self, url: str, **kwargs) -> Optional[str]:
        """获取URL内容"""
        if not self.session:
            raise RuntimeError("Session not initialized. Use async context manager.")

        try:
            async with self.session.get(url, **kwargs) as response:
                if response.status == 200:
                    return await response.text()
                else:
                    logger.warning(f"HTTP {response.status} for {url}")
                    self.errors.append(f"HTTP {response.status}")
                    return None
        except Exception as e:
            logger.error(f"获取URL失败 {url}: {e}")
            self.errors.append("网络请求失败")
            return None

    async def fetch_json(self, url: str, **kwargs) -> Optional[Dict[str, Any]]:
        """获取JSON数据"""
        if not self.session:
            raise RuntimeError("Session not initialized. Use async context manager.")

        try:
            async with self.session.get(url, **kwargs) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.warning(f"HTTP {response.status} for {url}")
                    self.errors.append(f"HTTP {response.status}")
                    return None
        except Exception as e:
            logger.error(f"获取JSON失败 {url}: {e}")
            self.errors.append("网络请求或 JSON 解析失败")
            return None
