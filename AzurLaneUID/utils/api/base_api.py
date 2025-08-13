"""
碧蓝航线API基础类
提供通用的HTTP请求和解析功能
"""

import asyncio
import json
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import httpx
from bs4 import BeautifulSoup

from ..al_config import al_config
from gsuid_core.logger import logger


class AzurLaneBaseAPI:
    """碧蓝航线API基础类"""

    def __init__(self):
        self.base_url = al_config.get_config("AzurLaneWikiBaseUrl").data
        self.timeout = int(al_config.get_config("RequestTimeout").data)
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
            logger.info(f"[AzurLaneAPI] 请求URL: {url}")
            response = await session.get(url)
            response.raise_for_status()
            return response.text
        except httpx.TimeoutException:
            logger.warning(f"[AzurLaneAPI] 请求超时: {url}")
            return None
        except httpx.RequestError as e:
            logger.error(f"[AzurLaneAPI] 请求错误: {e}")
            return None
        except Exception as e:
            logger.error(f"[AzurLaneAPI] 未知错误: {e}")
            return None

    async def _request_json(self, url: str) -> Optional[Dict[str, Any]]:
        """发送HTTP请求并返回JSON"""
        try:
            session = await self._get_session()
            logger.info(f"[AzurLaneAPI] 请求JSON URL: {url}")
            response = await session.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException:
            logger.warning(f"[AzurLaneAPI] 请求超时: {url}")
            return None
        except httpx.RequestError as e:
            logger.error(f"[AzurLaneAPI] 请求错误: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"[AzurLaneAPI] JSON解析错误: {e}")
            return None
        except Exception as e:
            logger.error(f"[AzurLaneAPI] 未知错误: {e}")
            return None

    def _parse_wiki_table(self, soup: BeautifulSoup, table_class: str = "wikitable") -> Dict[str, str]:
        """解析Wiki表格信息"""
        info = {}
        info_box = soup.find("table", class_=table_class)
        if info_box:
            rows = info_box.find_all("tr")
            for row in rows:
                cells = row.find_all(["th", "td"])
                if len(cells) >= 2:
                    key = cells[0].get_text().strip()
                    value = cells[1].get_text().strip()
                    info[key] = value
        return info

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """提取页面标题"""
        title_elem = soup.find("h1", class_="firstHeading")
        if title_elem:
            return title_elem.get_text().strip()
        return ""

    def _extract_description(self, soup: BeautifulSoup) -> str:
        """提取页面描述"""
        # 尝试从多个可能的位置提取描述
        desc_selectors = [
            "div.mw-parser-output > p:first-of-type",
            "div#mw-content-text p:first-of-type",
            ".infobox-description",
            ".description"
        ]
        
        for selector in desc_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                desc = desc_elem.get_text().strip()
                if desc and len(desc) > 10:  # 确保描述有意义
                    return desc
        
        return ""

    def _extract_image_url(self, soup: BeautifulSoup) -> str:
        """提取图片URL"""
        # 尝试从多个可能的位置提取图片
        img_selectors = [
            ".infobox img",
            ".wikitable img",
            ".thumbimage",
            "img[alt*='立绘']",
            "img[alt*='图标']"
        ]
        
        for selector in img_selectors:
            img_elem = soup.select_one(selector)
            if img_elem:
                src = img_elem.get("src") or img_elem.get("data-src")
                if src:
                    # 如果是相对URL，转换为绝对URL
                    if src.startswith("//"):
                        src = "https:" + src
                    elif src.startswith("/"):
                        src = self.base_url + src
                    return src
        
        return ""

    async def close(self):
        """关闭会话"""
        if self.session:
            await self.session.aclose()
            self.session = None
