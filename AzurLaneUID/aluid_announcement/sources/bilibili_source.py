"""
B站公告数据源
从碧蓝航线官方B站账号获取公告
"""

from typing import Any, Dict, List

from pydantic import JsonValue, TypeAdapter

from gsuid_core.logger import logger

from ..config import BILIBILI_CONFIG, announcement_settings
from .base_source import BaseAnnouncementSource


class BilibiliSource(BaseAnnouncementSource):
    """B站公告数据源"""

    def __init__(self):
        super().__init__("bilibili")
        self.api_base = BILIBILI_CONFIG["api_base"]
        self.user_id = announcement_settings["sources.bilibili.uid"].data

    async def get_announcements(self) -> List[Dict[str, Any]]:
        """从B站获取公告列表"""
        if not self.is_enabled():
            logger.info("B站数据源已禁用")
            return []

        try:
            announcements = []

            # 获取动态
            dynamics = await self._get_user_dynamics()
            announcements.extend(dynamics)

            # 获取视频
            videos = await self._get_user_videos()
            announcements.extend(videos)

            # 按时间排序
            announcements.sort(key=lambda x: x.get("publish_time", 0), reverse=True)

            # 过滤公告
            filtered_announcements = []
            for announcement in announcements:
                if self.filter_announcement(announcement):
                    filtered_announcements.append(announcement)

            logger.info(f"从B站获取到 {len(filtered_announcements)} 条公告")
            return filtered_announcements

        except Exception as e:
            logger.exception(f"获取B站公告失败: {e}")
            self.errors.append("B站公告读取失败")
            return []

    async def _get_user_dynamics(self) -> List[Dict[str, Any]]:
        """获取用户动态"""
        try:
            api_url = f"{self.api_base}/x/polymer/web-dynamic/v1/feed/space"
            params = {"host_mid": self.user_id, "offset": ""}

            data = await self.fetch_json(api_url, params=params)
            if not data or data.get("code") != 0:
                logger.error("获取B站动态失败")
                self.errors.append("B站动态接口未返回成功结果")
                return []

            announcements = []
            payload: JsonValue = TypeAdapter(JsonValue).validate_python(data["data"]) if "data" in data else None
            if not isinstance(payload, dict) or "items" not in payload or not isinstance(payload["items"], list):
                self.errors.append("B站动态响应缺少 items 列表")
                return []
            items = payload["items"]

            for item in items:
                if not isinstance(item, dict):
                    self.errors.append("B站动态条目格式错误")
                    continue
                try:
                    announcement = self._parse_dynamic_item(item)
                    if announcement:
                        announcements.append(announcement)
                except Exception as e:
                    logger.error(f"解析B站动态失败: {e}")
                    self.errors.append("部分B站动态解析失败")
                    continue

            return announcements

        except Exception as e:
            logger.error(f"获取B站动态失败: {e}")
            self.errors.append("B站动态读取失败")
            return []

    async def _get_user_videos(self) -> List[Dict[str, Any]]:
        """获取用户视频"""
        try:
            api_url = f"{self.api_base}/x/space/arc/search"
            params = {"mid": self.user_id, "ps": 20, "pn": 1}

            data = await self.fetch_json(api_url, params=params)
            if not data or data.get("code") != 0:
                logger.error("获取B站视频失败")
                self.errors.append("B站视频接口未返回成功结果")
                return []

            announcements = []
            payload: JsonValue = TypeAdapter(JsonValue).validate_python(data["data"]) if "data" in data else None
            listing = payload["list"] if isinstance(payload, dict) and "list" in payload else None
            if not isinstance(listing, dict) or "vlist" not in listing or not isinstance(listing["vlist"], list):
                self.errors.append("B站视频响应缺少 vlist 列表")
                return []
            videos = listing["vlist"]

            for video in videos:
                if not isinstance(video, dict):
                    self.errors.append("B站视频条目格式错误")
                    continue
                try:
                    announcement = self._parse_video_item(video)
                    if announcement:
                        announcements.append(announcement)
                except Exception as e:
                    logger.error(f"解析B站视频失败: {e}")
                    self.errors.append("部分B站视频解析失败")
                    continue

            return announcements

        except Exception as e:
            logger.error(f"获取B站视频失败: {e}")
            self.errors.append("B站视频读取失败")
            return []

    def _parse_dynamic_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """解析动态条目"""
        # 获取基本信息
        id_str = item.get("id_str", "")
        # 解析不同类型的动态
        modules = item.get("modules", {})
        module_dynamic = modules.get("module_dynamic", {})

        # 获取内容
        desc = module_dynamic.get("desc", {})
        text = desc.get("text", "") if desc else ""

        # 获取图片
        images = []
        major = module_dynamic.get("major", {})
        if major and major.get("type") == "MAJOR_TYPE_DRAW":
            draw_items = major.get("draw", {}).get("items", [])
            for draw_item in draw_items:
                if "src" in draw_item:
                    images.append(draw_item["src"])

        # 获取发布时间
        module_author = modules.get("module_author", {})
        pub_ts = module_author.get("pub_ts", 0)

        # 清理文本
        clean_text = self.clean_text(text)
        title = self.truncate_text(clean_text, 50)

        # 构建链接
        url = f"https://t.bilibili.com/{id_str}"

        # 分类
        announcement_type = self._classify_bilibili_announcement(clean_text)

        return {
            "id": f"dynamic_{id_str}",
            "title": title,
            "content": clean_text,
            "publish_time": pub_ts,
            "url": url,
            "source": "bilibili",
            "type": announcement_type,
            "images": images,
        }

    def _parse_video_item(self, video: Dict[str, Any]) -> Dict[str, Any]:
        """解析视频条目"""
        # 获取基本信息
        bvid = video.get("bvid", "")
        title = video.get("title", "")
        description = video.get("description", "")
        created = video.get("created", 0)
        pic = video.get("pic", "")

        # 清理内容
        clean_title = self.clean_text(title)
        clean_desc = self.clean_text(description)
        content = f"{clean_title} {clean_desc}".strip()

        # 图片
        images = [pic] if pic else []

        # 构建链接
        url = f"https://www.bilibili.com/video/{bvid}"

        # 分类
        announcement_type = self._classify_bilibili_announcement(content)

        return {
            "id": f"video_{bvid}",
            "title": clean_title,
            "content": content,
            "publish_time": created,
            "url": url,
            "source": "bilibili",
            "type": announcement_type,
            "images": images,
        }

    def _classify_bilibili_announcement(self, text: str) -> str:
        """分类B站公告类型"""
        text_lower = text.lower()

        if any(keyword in text_lower for keyword in ["维护", "停机", "更新", "修复"]):
            return "维护"
        elif any(keyword in text_lower for keyword in ["活动", "限时", "开启", "上线"]):
            return "活动"
        elif any(keyword in text_lower for keyword in ["新增", "实装", "登场", "pv", "预告"]):
            return "新增"
        elif any(keyword in text_lower for keyword in ["换装", "皮肤", "立绘"]):
            return "换装"
        elif any(keyword in text_lower for keyword in ["公告", "通知", "说明"]):
            return "公告"
        else:
            return "视频"
