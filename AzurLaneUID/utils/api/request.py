import json
from typing import Dict, List, Optional, Union
from urllib.parse import quote

import aiohttp
from bs4 import BeautifulSoup

from .api import (
    AUGMENT_SEARCH_API,
    EQUIPMENT_SEARCH_API,
    REQUEST_TIMEOUT,
    SHIP_SEARCH_API,
    SOME_URL,
    WIKI_IMAGE_API,
    WIKI_PAGE_API,
)


class BaseALApi:
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.headers = {
            "User-Agent": "AzurLaneUID/1.0.0 (https://github.com/KimigaiiWuyi/GenshinUID)"
        }

    async def _get_session(self) -> aiohttp.ClientSession:
        """获取HTTP会话"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(
                headers=self.headers,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            )
        return self.session

    async def _request(self, url: str) -> Optional[Dict]:
        """发送HTTP请求"""
        try:
            session = await self._get_session()
            async with session.get(url) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    return None
        except Exception:
            return None

    async def _search_wiki(self, search_api: str, name: str) -> Optional[List[str]]:
        """搜索WIKI页面"""
        try:
            url = search_api.format(quote(name))
            data = await self._request(url)
            if data and len(data) > 1:
                return data[
                    1
                ]  # OpenSearch API返回格式: [query, [titles], [descriptions], [urls]]
            return None
        except Exception:
            return None

    async def _get_page_content(self, page_name: str) -> Optional[Dict]:
        """获取页面内容"""
        try:
            url = WIKI_PAGE_API.format(quote(page_name))
            data = await self._request(url)
            if data and "parse" in data:
                return data["parse"]
            return None
        except Exception:
            return None

    async def _get_image_url(self, image_name: str) -> Optional[str]:
        """获取图片URL"""
        try:
            url = WIKI_IMAGE_API.format(quote(f"File:{image_name}"))
            data = await self._request(url)
            if data and "query" in data and "pages" in data["query"]:
                pages = data["query"]["pages"]
                for page_id, page_data in pages.items():
                    if "imageinfo" in page_data and page_data["imageinfo"]:
                        return page_data["imageinfo"][0]["url"]
            return None
        except Exception:
            return None

    async def get_wiki_ship_index(self, name: str) -> Union[Dict, int]:
        """获取舰船信息"""
        try:
            # 搜索舰船
            search_results = await self._search_wiki(SHIP_SEARCH_API, name)
            if not search_results:
                return -1

            # 使用第一个搜索结果
            ship_name = search_results[0]

            # 获取页面内容
            page_content = await self._get_page_content(ship_name)
            if not page_content:
                return -1

            # 查找图片
            images = page_content.get("images", [])
            image_url = None
            if images:
                # 尝试找到舰船立绘
                for img in images:
                    if any(
                        keyword in img.lower() for keyword in ["立绘", "头像", "icon"]
                    ):
                        image_url = await self._get_image_url(img)
                        break

                # 如果没找到特定图片，使用第一张
                if not image_url and images:
                    image_url = await self._get_image_url(images[0])

            return {
                "status": 200,
                "data": [
                    {
                        "name": ship_name,
                        "hash": ship_name.replace(" ", "_"),
                        "path": image_url or f"/舰船/{ship_name}.png",
                    }
                ],
            }

        except Exception:
            return -1

    async def get_wiki_equipment_index(self, name: str) -> Union[Dict, int]:
        """获取装备信息"""
        try:
            # 搜索装备
            search_results = await self._search_wiki(EQUIPMENT_SEARCH_API, name)
            if not search_results:
                return -1

            # 使用第一个搜索结果
            equipment_name = search_results[0]

            # 获取页面内容
            page_content = await self._get_page_content(equipment_name)
            if not page_content:
                return -1

            # 查找图片
            images = page_content.get("images", [])
            image_url = None
            if images:
                # 尝试找到装备图标
                for img in images:
                    if any(
                        keyword in img.lower() for keyword in ["图标", "icon", "装备"]
                    ):
                        image_url = await self._get_image_url(img)
                        break

                # 如果没找到特定图片，使用第一张
                if not image_url and images:
                    image_url = await self._get_image_url(images[0])

            return {
                "status": 200,
                "data": [
                    {
                        "name": equipment_name,
                        "hash": equipment_name.replace(" ", "_"),
                        "path": image_url or f"/装备/{equipment_name}.png",
                    }
                ],
            }

        except Exception:
            return -1

    async def get_wiki_augment_index(self, name: str) -> Union[Dict, int]:
        """获取兵装信息"""
        try:
            # 搜索兵装
            search_results = await self._search_wiki(AUGMENT_SEARCH_API, name)
            if not search_results:
                return -1

            # 使用第一个搜索结果
            augment_name = search_results[0]

            # 获取页面内容
            page_content = await self._get_page_content(augment_name)
            if not page_content:
                return -1

            # 查找图片
            images = page_content.get("images", [])
            image_url = None
            if images:
                # 尝试找到兵装图标
                for img in images:
                    if any(
                        keyword in img.lower() for keyword in ["图标", "icon", "兵装"]
                    ):
                        image_url = await self._get_image_url(img)
                        break

                # 如果没找到特定图片，使用第一张
                if not image_url and images:
                    image_url = await self._get_image_url(images[0])

            return {
                "status": 200,
                "data": [
                    {
                        "name": augment_name,
                        "hash": augment_name.replace(" ", "_"),
                        "path": image_url or f"/兵装/{augment_name}.png",
                    }
                ],
            }

        except Exception:
            return -1

    async def search_ship(self, ship_name: str) -> Optional[Dict]:
        """搜索舰船信息（兼容原API）"""
        result = await self.get_wiki_ship_index(ship_name)
        if isinstance(result, dict) and result.get("status") == 200:
            data = result["data"][0]
            return {
                "name": data["name"],
                "type": "",
                "rarity": "",
                "faction": "",
                "stats": {},
                "skills": [],
                "description": "",
                "image_url": data["path"],
            }
        return None

    async def search_equipment(self, equipment_name: str) -> Optional[Dict]:
        """搜索装备信息（兼容原API）"""
        result = await self.get_wiki_equipment_index(equipment_name)
        if isinstance(result, dict) and result.get("status") == 200:
            data = result["data"][0]
            return {
                "name": data["name"],
                "type": "",
                "rarity": "",
                "stats": {},
                "description": "",
                "image_url": data["path"],
            }
        return None

    async def search_augment(self, augment_name: str) -> Optional[Dict]:
        """搜索兵装信息"""
        result = await self.get_wiki_augment_index(augment_name)
        if isinstance(result, dict) and result.get("status") == 200:
            data = result["data"][0]
            return {
                "name": data["name"],
                "type": "",
                "rarity": "",
                "stats": {},
                "description": "",
                "image_url": data["path"],
            }
        return None

    async def close(self):
        """关闭会话"""
        if self.session and not self.session.closed:
            await self.session.close()
