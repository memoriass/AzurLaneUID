"""
API请求模块
负责从碧蓝航线WIKI获取数据
"""

import asyncio
import json
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import httpx
from bs4 import BeautifulSoup

from .al_config import (
    AZUR_LANE_WIKI_BASE_URL,
    EQUIPMENT_GALLERY_URL,
    REQUEST_TIMEOUT,
    SHIP_GALLERY_URL,
)
from .error_reply import get_error_reply


class AzurLaneAPI:
    """碧蓝航线API类"""

    def __init__(self):
        self.base_url = AZUR_LANE_WIKI_BASE_URL.value
        self.timeout = int(REQUEST_TIMEOUT.value)
        self.session = None

    async def _get_session(self) -> httpx.AsyncClient:
        """获取HTTP会话"""
        if self.session is None:
            self.session = httpx.AsyncClient(
                timeout=self.timeout,
                headers={
                    "User-Agent": "AzurLaneUID/1.0.0 (https://github.com/your-username/AzurLaneUID)"
                },
            )
        return self.session

    async def _request(self, url: str) -> Optional[str]:
        """发送HTTP请求"""
        try:
            session = await self._get_session()
            response = await session.get(url)
            response.raise_for_status()
            return response.text
        except httpx.TimeoutException:
            return None
        except httpx.RequestError:
            return None
        except Exception:
            return None

    async def search_ship(self, ship_name: str) -> Optional[Dict[str, Any]]:
        """
        搜索舰船信息

        Args:
            ship_name: 舰船名称

        Returns:
            舰船信息字典或None
        """
        try:
            # 构建搜索URL
            search_url = f"{self.base_url}/{quote(ship_name)}"

            # 发送请求
            html_content = await self._request(search_url)
            if not html_content:
                return None

            # 解析HTML
            soup = BeautifulSoup(html_content, "html.parser")

            # 提取舰船信息
            ship_info = self._parse_ship_info(soup)
            return ship_info

        except Exception:
            return None

    def _parse_ship_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """解析舰船信息"""
        ship_info = {
            "name": "",
            "type": "",
            "rarity": "",
            "faction": "",
            "stats": {},
            "skills": [],
            "description": "",
        }

        # 解析舰船名称
        title_elem = soup.find("h1", class_="firstHeading")
        if title_elem:
            ship_info["name"] = title_elem.get_text().strip()

        # 解析舰船类型和稀有度等基本信息
        info_box = soup.find("table", class_="wikitable")
        if info_box:
            rows = info_box.find_all("tr")
            for row in rows:
                cells = row.find_all(["th", "td"])
                if len(cells) >= 2:
                    key = cells[0].get_text().strip()
                    value = cells[1].get_text().strip()

                    if "类型" in key or "舰种" in key:
                        ship_info["type"] = value
                    elif "稀有度" in key or "星级" in key:
                        ship_info["rarity"] = value
                    elif "阵营" in key or "势力" in key:
                        ship_info["faction"] = value

        return ship_info

    async def search_equipment(self, equipment_name: str) -> Optional[Dict[str, Any]]:
        """
        搜索装备信息

        Args:
            equipment_name: 装备名称

        Returns:
            装备信息字典或None
        """
        try:
            # 构建搜索URL
            search_url = f"{self.base_url}/{quote(equipment_name)}"

            # 发送请求
            html_content = await self._request(search_url)
            if not html_content:
                return None

            # 解析HTML
            soup = BeautifulSoup(html_content, "html.parser")

            # 提取装备信息
            equipment_info = self._parse_equipment_info(soup)
            return equipment_info

        except Exception:
            return None

    def _parse_equipment_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """解析装备信息"""
        equipment_info = {
            "name": "",
            "type": "",
            "rarity": "",
            "stats": {},
            "description": "",
        }

        # 解析装备名称
        title_elem = soup.find("h1", class_="firstHeading")
        if title_elem:
            equipment_info["name"] = title_elem.get_text().strip()

        # 解析装备基本信息
        info_box = soup.find("table", class_="wikitable")
        if info_box:
            rows = info_box.find_all("tr")
            for row in rows:
                cells = row.find_all(["th", "td"])
                if len(cells) >= 2:
                    key = cells[0].get_text().strip()
                    value = cells[1].get_text().strip()

                    if "类型" in key:
                        equipment_info["type"] = value
                    elif "稀有度" in key or "星级" in key:
                        equipment_info["rarity"] = value

        return equipment_info

    async def close(self):
        """关闭会话"""
        if self.session:
            await self.session.aclose()
            self.session = None


# 全局API实例
api = AzurLaneAPI()
