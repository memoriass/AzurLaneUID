"""
舰船查询API
负责从碧蓝航线WIKI获取舰船数据
"""

from typing import Any, Dict, List, Optional
from urllib.parse import quote

from bs4 import BeautifulSoup
from gsuid_core.logger import logger

from .base_api import AzurLaneBaseAPI


class ShipAPI(AzurLaneBaseAPI):
    """舰船查询API类"""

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

        except Exception as e:
            logger.error(f"[ShipAPI] 搜索舰船失败: {e}")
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
            "image_url": "",
            "build_time": "",
            "obtain_method": [],
        }

        # 解析舰船名称
        ship_info["name"] = self._extract_title(soup)

        # 解析舰船描述
        ship_info["description"] = self._extract_description(soup)

        # 解析舰船图片
        ship_info["image_url"] = self._extract_image_url(soup)

        # 解析基本信息表格
        wiki_info = self._parse_wiki_table(soup)
        
        for key, value in wiki_info.items():
            if "类型" in key or "舰种" in key:
                ship_info["type"] = value
            elif "稀有度" in key or "星级" in key:
                ship_info["rarity"] = value
            elif "阵营" in key or "势力" in key:
                ship_info["faction"] = value
            elif "建造时间" in key:
                ship_info["build_time"] = value

        # 解析属性信息
        ship_info["stats"] = self._parse_ship_stats(soup)

        # 解析技能信息
        ship_info["skills"] = self._parse_ship_skills(soup)

        # 解析获取方式
        ship_info["obtain_method"] = self._parse_obtain_methods(soup)

        return ship_info

    def _parse_ship_stats(self, soup: BeautifulSoup) -> Dict[str, str]:
        """解析舰船属性"""
        stats = {}
        
        # 查找属性表格
        stat_tables = soup.find_all("table", class_=["wikitable", "stat-table", "ship-stats"])
        
        for table in stat_tables:
            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all(["th", "td"])
                if len(cells) >= 2:
                    stat_name = cells[0].get_text().strip()
                    stat_value = cells[1].get_text().strip()
                    
                    # 过滤常见的属性名称
                    if any(keyword in stat_name for keyword in [
                        "耐久", "火力", "雷击", "防空", "航空", "装甲", "机动", "幸运", "消耗"
                    ]):
                        stats[stat_name] = stat_value
        
        return stats

    def _parse_ship_skills(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """解析舰船技能"""
        skills = []
        
        # 查找技能相关的表格或div
        skill_sections = soup.find_all(["div", "table"], class_=lambda x: x and "skill" in x.lower())
        
        for section in skill_sections:
            skill_rows = section.find_all("tr") if section.name == "table" else section.find_all("div")
            
            for row in skill_rows:
                skill_name_elem = row.find(["th", "strong", "b"])
                if skill_name_elem:
                    skill_name = skill_name_elem.get_text().strip()
                    skill_desc_elem = row.find("td") or row.find("p")
                    skill_desc = skill_desc_elem.get_text().strip() if skill_desc_elem else ""
                    
                    if skill_name and skill_desc:
                        skills.append({
                            "name": skill_name,
                            "description": skill_desc
                        })
        
        return skills

    def _parse_obtain_methods(self, soup: BeautifulSoup) -> List[str]:
        """解析获取方式"""
        methods = []
        
        # 查找获取方式相关的信息
        obtain_keywords = ["获取", "建造", "掉落", "活动", "商店", "兑换"]
        
        for keyword in obtain_keywords:
            elements = soup.find_all(text=lambda text: text and keyword in text)
            for element in elements:
                parent = element.parent
                if parent:
                    method_text = parent.get_text().strip()
                    if method_text and method_text not in methods:
                        methods.append(method_text)
        
        return methods[:5]  # 限制返回数量

    async def get_ship_list(self, faction: str = None, ship_type: str = None) -> List[Dict[str, Any]]:
        """
        获取舰船列表

        Args:
            faction: 阵营筛选
            ship_type: 舰种筛选

        Returns:
            舰船列表
        """
        try:
            # 构建舰船列表URL
            list_url = f"{self.base_url}/舰船列表"
            
            # 发送请求
            html_content = await self._request(list_url)
            if not html_content:
                return []

            # 解析HTML
            soup = BeautifulSoup(html_content, "html.parser")
            
            # 解析舰船列表
            ships = self._parse_ship_list(soup, faction, ship_type)
            return ships

        except Exception as e:
            logger.error(f"[ShipAPI] 获取舰船列表失败: {e}")
            return []

    def _parse_ship_list(self, soup: BeautifulSoup, faction: str = None, ship_type: str = None) -> List[Dict[str, Any]]:
        """解析舰船列表"""
        ships = []
        
        # 查找舰船列表表格
        tables = soup.find_all("table", class_="wikitable")
        
        for table in tables:
            rows = table.find_all("tr")[1:]  # 跳过表头
            
            for row in rows:
                cells = row.find_all(["td", "th"])
                if len(cells) >= 3:
                    ship_data = {
                        "name": cells[0].get_text().strip(),
                        "type": cells[1].get_text().strip() if len(cells) > 1 else "",
                        "faction": cells[2].get_text().strip() if len(cells) > 2 else "",
                        "rarity": cells[3].get_text().strip() if len(cells) > 3 else "",
                    }
                    
                    # 应用筛选条件
                    if faction and faction not in ship_data["faction"]:
                        continue
                    if ship_type and ship_type not in ship_data["type"]:
                        continue
                    
                    ships.append(ship_data)
        
        return ships
