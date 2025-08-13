"""
井号榜查询API
负责从碧蓝航线相关网站获取排行榜数据
"""

from typing import Any, Dict, List, Optional
import json
from datetime import datetime

from bs4 import BeautifulSoup
from gsuid_core.logger import logger

from .base_api import AzurLaneBaseAPI


class RankingAPI(AzurLaneBaseAPI):
    """井号榜查询API类"""

    def __init__(self):
        super().__init__()
        # 井号榜相关的API端点
        self.ranking_endpoints = {
            "overall": "/ranking/overall",
            "ship": "/ranking/ship",
            "equipment": "/ranking/equipment",
            "event": "/ranking/event",
            "pvp": "/ranking/pvp",
            "guild": "/ranking/guild"
        }

    async def get_ranking(self, ranking_type: str = "overall", limit: int = 50) -> Optional[Dict[str, Any]]:
        """
        获取井号榜信息

        Args:
            ranking_type: 排行榜类型 (overall, ship, equipment, event, pvp, guild)
            limit: 返回条目数量限制

        Returns:
            排行榜信息字典或None
        """
        try:
            # 构建排行榜URL
            endpoint = self.ranking_endpoints.get(ranking_type, "/ranking/overall")
            ranking_url = f"{self.base_url}{endpoint}"

            # 发送请求
            html_content = await self._request(ranking_url)
            if not html_content:
                # 如果HTML请求失败，尝试JSON API
                return await self._get_ranking_json(ranking_type, limit)

            # 解析HTML
            soup = BeautifulSoup(html_content, "html.parser")

            # 提取排行榜信息
            ranking_info = self._parse_ranking_info(soup, ranking_type, limit)
            return ranking_info

        except Exception as e:
            logger.error(f"[RankingAPI] 获取排行榜失败: {e}")
            return None

    async def _get_ranking_json(self, ranking_type: str, limit: int) -> Optional[Dict[str, Any]]:
        """通过JSON API获取排行榜数据"""
        try:
            # 构建JSON API URL
            json_url = f"{self.base_url}/api/ranking/{ranking_type}?limit={limit}"
            
            # 发送JSON请求
            json_data = await self._request_json(json_url)
            if not json_data:
                return None

            return self._format_ranking_json(json_data, ranking_type)

        except Exception as e:
            logger.error(f"[RankingAPI] JSON API获取排行榜失败: {e}")
            return None

    def _parse_ranking_info(self, soup: BeautifulSoup, ranking_type: str, limit: int) -> Dict[str, Any]:
        """解析排行榜信息"""
        ranking_info = {
            "type": ranking_type,
            "title": "",
            "update_time": "",
            "rankings": [],
            "total_count": 0,
        }

        # 解析标题
        ranking_info["title"] = self._extract_title(soup) or f"{ranking_type.title()}排行榜"

        # 解析更新时间
        ranking_info["update_time"] = self._extract_update_time(soup)

        # 解析排行榜数据
        rankings = self._parse_ranking_data(soup, ranking_type, limit)
        ranking_info["rankings"] = rankings
        ranking_info["total_count"] = len(rankings)

        return ranking_info

    def _extract_update_time(self, soup: BeautifulSoup) -> str:
        """提取更新时间"""
        time_selectors = [
            ".update-time",
            ".last-update",
            "[class*='time']",
            "[class*='date']"
        ]
        
        for selector in time_selectors:
            time_elem = soup.select_one(selector)
            if time_elem:
                time_text = time_elem.get_text().strip()
                if time_text:
                    return time_text
        
        # 如果找不到更新时间，返回当前时间
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _parse_ranking_data(self, soup: BeautifulSoup, ranking_type: str, limit: int) -> List[Dict[str, Any]]:
        """解析排行榜数据"""
        rankings = []
        
        # 查找排行榜表格
        tables = soup.find_all("table", class_=["wikitable", "ranking-table", "leaderboard"])
        
        for table in tables:
            rows = table.find_all("tr")[1:]  # 跳过表头
            
            for i, row in enumerate(rows[:limit]):
                cells = row.find_all(["td", "th"])
                if len(cells) >= 2:
                    ranking_data = self._parse_ranking_row(cells, ranking_type, i + 1)
                    if ranking_data:
                        rankings.append(ranking_data)
        
        # 如果没有找到表格，尝试其他格式
        if not rankings:
            rankings = self._parse_ranking_list(soup, ranking_type, limit)
        
        return rankings

    def _parse_ranking_row(self, cells: List, ranking_type: str, rank: int) -> Optional[Dict[str, Any]]:
        """解析排行榜行数据"""
        try:
            if ranking_type == "ship":
                return {
                    "rank": rank,
                    "name": cells[0].get_text().strip(),
                    "type": cells[1].get_text().strip() if len(cells) > 1 else "",
                    "score": cells[2].get_text().strip() if len(cells) > 2 else "",
                    "faction": cells[3].get_text().strip() if len(cells) > 3 else "",
                }
            elif ranking_type == "equipment":
                return {
                    "rank": rank,
                    "name": cells[0].get_text().strip(),
                    "type": cells[1].get_text().strip() if len(cells) > 1 else "",
                    "rating": cells[2].get_text().strip() if len(cells) > 2 else "",
                    "usage_rate": cells[3].get_text().strip() if len(cells) > 3 else "",
                }
            elif ranking_type == "pvp":
                return {
                    "rank": rank,
                    "player_name": cells[0].get_text().strip(),
                    "score": cells[1].get_text().strip() if len(cells) > 1 else "",
                    "fleet": cells[2].get_text().strip() if len(cells) > 2 else "",
                    "server": cells[3].get_text().strip() if len(cells) > 3 else "",
                }
            elif ranking_type == "guild":
                return {
                    "rank": rank,
                    "guild_name": cells[0].get_text().strip(),
                    "level": cells[1].get_text().strip() if len(cells) > 1 else "",
                    "members": cells[2].get_text().strip() if len(cells) > 2 else "",
                    "server": cells[3].get_text().strip() if len(cells) > 3 else "",
                }
            else:  # overall or other
                return {
                    "rank": rank,
                    "name": cells[0].get_text().strip(),
                    "value": cells[1].get_text().strip() if len(cells) > 1 else "",
                    "category": cells[2].get_text().strip() if len(cells) > 2 else "",
                    "note": cells[3].get_text().strip() if len(cells) > 3 else "",
                }
        except Exception as e:
            logger.error(f"[RankingAPI] 解析排行榜行失败: {e}")
            return None

    def _parse_ranking_list(self, soup: BeautifulSoup, ranking_type: str, limit: int) -> List[Dict[str, Any]]:
        """解析列表格式的排行榜"""
        rankings = []
        
        # 查找列表格式的排行榜
        list_selectors = [
            ".ranking-list li",
            ".leaderboard-item",
            ".rank-item",
            "ol li",
            "ul li"
        ]
        
        for selector in list_selectors:
            items = soup.select(selector)[:limit]
            
            for i, item in enumerate(items):
                item_text = item.get_text().strip()
                if item_text:
                    rankings.append({
                        "rank": i + 1,
                        "name": item_text,
                        "type": ranking_type,
                    })
            
            if rankings:
                break
        
        return rankings

    def _format_ranking_json(self, json_data: Dict[str, Any], ranking_type: str) -> Dict[str, Any]:
        """格式化JSON API返回的排行榜数据"""
        return {
            "type": ranking_type,
            "title": json_data.get("title", f"{ranking_type.title()}排行榜"),
            "update_time": json_data.get("update_time", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            "rankings": json_data.get("data", []),
            "total_count": len(json_data.get("data", [])),
        }

    async def get_ship_ranking(self, ship_type: str = None, limit: int = 50) -> Optional[Dict[str, Any]]:
        """
        获取舰船排行榜

        Args:
            ship_type: 舰船类型筛选
            limit: 返回条目数量限制

        Returns:
            舰船排行榜信息
        """
        ranking_data = await self.get_ranking("ship", limit)
        
        if ranking_data and ship_type:
            # 按舰船类型筛选
            filtered_rankings = [
                item for item in ranking_data["rankings"]
                if ship_type in item.get("type", "")
            ]
            ranking_data["rankings"] = filtered_rankings
            ranking_data["total_count"] = len(filtered_rankings)
        
        return ranking_data

    async def get_equipment_ranking(self, equipment_type: str = None, limit: int = 50) -> Optional[Dict[str, Any]]:
        """
        获取装备排行榜

        Args:
            equipment_type: 装备类型筛选
            limit: 返回条目数量限制

        Returns:
            装备排行榜信息
        """
        ranking_data = await self.get_ranking("equipment", limit)
        
        if ranking_data and equipment_type:
            # 按装备类型筛选
            filtered_rankings = [
                item for item in ranking_data["rankings"]
                if equipment_type in item.get("type", "")
            ]
            ranking_data["rankings"] = filtered_rankings
            ranking_data["total_count"] = len(filtered_rankings)
        
        return ranking_data

    async def get_event_ranking(self, event_name: str = None, limit: int = 50) -> Optional[Dict[str, Any]]:
        """
        获取活动排行榜

        Args:
            event_name: 活动名称筛选
            limit: 返回条目数量限制

        Returns:
            活动排行榜信息
        """
        return await self.get_ranking("event", limit)
