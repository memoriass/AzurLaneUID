"""
装备查询API
负责从碧蓝航线WIKI获取装备数据
"""

from typing import Any, Dict, List, Optional
from urllib.parse import quote

from bs4 import BeautifulSoup
from gsuid_core.logger import logger

from .base_api import AzurLaneBaseAPI


class EquipmentAPI(AzurLaneBaseAPI):
    """装备查询API类"""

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

        except Exception as e:
            logger.error(f"[EquipmentAPI] 搜索装备失败: {e}")
            return None

    def _parse_equipment_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """解析装备信息"""
        equipment_info = {
            "name": "",
            "type": "",
            "rarity": "",
            "stats": {},
            "description": "",
            "image_url": "",
            "obtain_method": [],
            "suitable_ships": [],
            "tech_level": "",
        }

        # 解析装备名称
        equipment_info["name"] = self._extract_title(soup)

        # 解析装备描述
        equipment_info["description"] = self._extract_description(soup)

        # 解析装备图片
        equipment_info["image_url"] = self._extract_image_url(soup)

        # 解析基本信息表格
        wiki_info = self._parse_wiki_table(soup)
        
        for key, value in wiki_info.items():
            if "类型" in key or "装备类型" in key:
                equipment_info["type"] = value
            elif "稀有度" in key or "星级" in key:
                equipment_info["rarity"] = value
            elif "科技等级" in key or "T等级" in key:
                equipment_info["tech_level"] = value

        # 解析装备属性
        equipment_info["stats"] = self._parse_equipment_stats(soup)

        # 解析获取方式
        equipment_info["obtain_method"] = self._parse_obtain_methods(soup)

        # 解析适用舰船
        equipment_info["suitable_ships"] = self._parse_suitable_ships(soup)

        return equipment_info

    def _parse_equipment_stats(self, soup: BeautifulSoup) -> Dict[str, str]:
        """解析装备属性"""
        stats = {}
        
        # 查找属性表格
        stat_tables = soup.find_all("table", class_=["wikitable", "equipment-stats"])
        
        for table in stat_tables:
            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all(["th", "td"])
                if len(cells) >= 2:
                    stat_name = cells[0].get_text().strip()
                    stat_value = cells[1].get_text().strip()
                    
                    # 过滤常见的装备属性名称
                    if any(keyword in stat_name for keyword in [
                        "伤害", "射程", "射速", "命中", "暴击", "穿甲", "对空", "防空", "装填", "威力"
                    ]):
                        stats[stat_name] = stat_value
        
        return stats

    def _parse_obtain_methods(self, soup: BeautifulSoup) -> List[str]:
        """解析获取方式"""
        methods = []
        
        # 查找获取方式相关的信息
        obtain_keywords = ["获取", "掉落", "研发", "商店", "兑换", "活动", "科研"]
        
        for keyword in obtain_keywords:
            elements = soup.find_all(text=lambda text: text and keyword in text)
            for element in elements:
                parent = element.parent
                if parent:
                    method_text = parent.get_text().strip()
                    if method_text and method_text not in methods:
                        methods.append(method_text)
        
        return methods[:5]  # 限制返回数量

    def _parse_suitable_ships(self, soup: BeautifulSoup) -> List[str]:
        """解析适用舰船类型"""
        suitable_ships = []
        
        # 查找适用舰船信息
        ship_keywords = ["适用", "装备", "舰种", "可装备"]
        
        for keyword in ship_keywords:
            elements = soup.find_all(text=lambda text: text and keyword in text)
            for element in elements:
                parent = element.parent
                if parent:
                    ship_text = parent.get_text().strip()
                    # 提取舰船类型
                    ship_types = ["驱逐", "轻巡", "重巡", "战列", "航母", "轻航", "潜艇", "维修"]
                    for ship_type in ship_types:
                        if ship_type in ship_text and ship_type not in suitable_ships:
                            suitable_ships.append(ship_type)
        
        return suitable_ships

    async def get_equipment_list(self, equipment_type: str = None, rarity: str = None) -> List[Dict[str, Any]]:
        """
        获取装备列表

        Args:
            equipment_type: 装备类型筛选
            rarity: 稀有度筛选

        Returns:
            装备列表
        """
        try:
            # 构建装备列表URL
            list_url = f"{self.base_url}/装备列表"
            
            # 发送请求
            html_content = await self._request(list_url)
            if not html_content:
                return []

            # 解析HTML
            soup = BeautifulSoup(html_content, "html.parser")
            
            # 解析装备列表
            equipments = self._parse_equipment_list(soup, equipment_type, rarity)
            return equipments

        except Exception as e:
            logger.error(f"[EquipmentAPI] 获取装备列表失败: {e}")
            return []

    def _parse_equipment_list(self, soup: BeautifulSoup, equipment_type: str = None, rarity: str = None) -> List[Dict[str, Any]]:
        """解析装备列表"""
        equipments = []
        
        # 查找装备列表表格
        tables = soup.find_all("table", class_="wikitable")
        
        for table in tables:
            rows = table.find_all("tr")[1:]  # 跳过表头
            
            for row in rows:
                cells = row.find_all(["td", "th"])
                if len(cells) >= 2:
                    equipment_data = {
                        "name": cells[0].get_text().strip(),
                        "type": cells[1].get_text().strip() if len(cells) > 1 else "",
                        "rarity": cells[2].get_text().strip() if len(cells) > 2 else "",
                        "tech_level": cells[3].get_text().strip() if len(cells) > 3 else "",
                    }
                    
                    # 应用筛选条件
                    if equipment_type and equipment_type not in equipment_data["type"]:
                        continue
                    if rarity and rarity not in equipment_data["rarity"]:
                        continue
                    
                    equipments.append(equipment_data)
        
        return equipments

    async def search_equipment_by_category(self, category: str) -> List[Dict[str, Any]]:
        """
        按类别搜索装备

        Args:
            category: 装备类别（如：主炮、副炮、鱼雷、防空炮等）

        Returns:
            装备列表
        """
        try:
            # 构建分类搜索URL
            category_url = f"{self.base_url}/Category:{category}"
            
            # 发送请求
            html_content = await self._request(category_url)
            if not html_content:
                return []

            # 解析HTML
            soup = BeautifulSoup(html_content, "html.parser")
            
            # 解析分类页面中的装备
            equipments = self._parse_category_equipments(soup)
            return equipments

        except Exception as e:
            logger.error(f"[EquipmentAPI] 按类别搜索装备失败: {e}")
            return []

    def _parse_category_equipments(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """解析分类页面中的装备"""
        equipments = []
        
        # 查找分类页面中的装备链接
        links = soup.find_all("a", href=True)
        
        for link in links:
            href = link.get("href")
            title = link.get("title") or link.get_text().strip()
            
            if href and title and not href.startswith("#"):
                # 过滤掉非装备页面
                if any(keyword in title for keyword in ["装备", "主炮", "副炮", "鱼雷", "防空", "战斗机", "攻击机"]):
                    equipments.append({
                        "name": title,
                        "url": href
                    })
        
        return equipments[:50]  # 限制返回数量
