"""
兵装查询API
负责从碧蓝航线WIKI获取兵装数据
"""

from typing import Any, Dict, List, Optional
from urllib.parse import quote

from bs4 import BeautifulSoup
from gsuid_core.logger import logger

from .base_api import AzurLaneBaseAPI


class AugmentAPI(AzurLaneBaseAPI):
    """兵装查询API类"""

    async def search_augment(self, augment_name: str) -> Optional[Dict[str, Any]]:
        """
        搜索兵装信息

        Args:
            augment_name: 兵装名称

        Returns:
            兵装信息字典或None
        """
        try:
            # 构建搜索URL
            search_url = f"{self.base_url}/{quote(augment_name)}"

            # 发送请求
            html_content = await self._request(search_url)
            if not html_content:
                return None

            # 解析HTML
            soup = BeautifulSoup(html_content, "html.parser")

            # 提取兵装信息
            augment_info = self._parse_augment_info(soup)
            return augment_info

        except Exception as e:
            logger.error(f"[AugmentAPI] 搜索兵装失败: {e}")
            return None

    def _parse_augment_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """解析兵装信息"""
        augment_info = {
            "name": "",
            "type": "",
            "rarity": "",
            "stats": {},
            "description": "",
            "image_url": "",
            "obtain_method": [],
            "suitable_ships": [],
            "effects": [],
            "upgrade_materials": [],
        }

        # 解析兵装名称
        augment_info["name"] = self._extract_title(soup)

        # 解析兵装描述
        augment_info["description"] = self._extract_description(soup)

        # 解析兵装图片
        augment_info["image_url"] = self._extract_image_url(soup)

        # 解析基本信息表格
        wiki_info = self._parse_wiki_table(soup)
        
        for key, value in wiki_info.items():
            if "类型" in key or "兵装类型" in key:
                augment_info["type"] = value
            elif "稀有度" in key or "星级" in key:
                augment_info["rarity"] = value

        # 解析兵装属性
        augment_info["stats"] = self._parse_augment_stats(soup)

        # 解析兵装效果
        augment_info["effects"] = self._parse_augment_effects(soup)

        # 解析获取方式
        augment_info["obtain_method"] = self._parse_obtain_methods(soup)

        # 解析适用舰船
        augment_info["suitable_ships"] = self._parse_suitable_ships(soup)

        # 解析升级材料
        augment_info["upgrade_materials"] = self._parse_upgrade_materials(soup)

        return augment_info

    def _parse_augment_stats(self, soup: BeautifulSoup) -> Dict[str, str]:
        """解析兵装属性"""
        stats = {}
        
        # 查找属性表格
        stat_tables = soup.find_all("table", class_=["wikitable", "augment-stats"])
        
        for table in stat_tables:
            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all(["th", "td"])
                if len(cells) >= 2:
                    stat_name = cells[0].get_text().strip()
                    stat_value = cells[1].get_text().strip()
                    
                    # 过滤常见的兵装属性名称
                    if any(keyword in stat_name for keyword in [
                        "耐久", "火力", "雷击", "防空", "航空", "装甲", "机动", "幸运", "命中", "闪避"
                    ]):
                        stats[stat_name] = stat_value
        
        return stats

    def _parse_augment_effects(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """解析兵装效果"""
        effects = []
        
        # 查找效果相关的表格或div
        effect_sections = soup.find_all(["div", "table"], class_=lambda x: x and "effect" in x.lower())
        
        for section in effect_sections:
            effect_rows = section.find_all("tr") if section.name == "table" else section.find_all("div")
            
            for row in effect_rows:
                effect_name_elem = row.find(["th", "strong", "b"])
                if effect_name_elem:
                    effect_name = effect_name_elem.get_text().strip()
                    effect_desc_elem = row.find("td") or row.find("p")
                    effect_desc = effect_desc_elem.get_text().strip() if effect_desc_elem else ""
                    
                    if effect_name and effect_desc:
                        effects.append({
                            "name": effect_name,
                            "description": effect_desc
                        })
        
        return effects

    def _parse_obtain_methods(self, soup: BeautifulSoup) -> List[str]:
        """解析获取方式"""
        methods = []
        
        # 查找获取方式相关的信息
        obtain_keywords = ["获取", "掉落", "研发", "商店", "兑换", "活动", "科研", "兵装研发"]
        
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
        """解析适用舰船"""
        suitable_ships = []
        
        # 查找适用舰船信息
        ship_keywords = ["适用", "装备", "舰船", "可装备"]
        
        for keyword in ship_keywords:
            elements = soup.find_all(text=lambda text: text and keyword in text)
            for element in elements:
                parent = element.parent
                if parent:
                    ship_text = parent.get_text().strip()
                    # 提取舰船名称
                    ship_names = self._extract_ship_names(ship_text)
                    for ship_name in ship_names:
                        if ship_name not in suitable_ships:
                            suitable_ships.append(ship_name)
        
        return suitable_ships[:10]  # 限制返回数量

    def _extract_ship_names(self, text: str) -> List[str]:
        """从文本中提取舰船名称"""
        ship_names = []
        
        # 常见的舰船名称模式
        import re
        
        # 匹配中文舰船名称
        chinese_pattern = r'[\u4e00-\u9fff]{2,6}(?:号)?'
        chinese_matches = re.findall(chinese_pattern, text)
        
        # 匹配英文舰船名称
        english_pattern = r'[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*'
        english_matches = re.findall(english_pattern, text)
        
        ship_names.extend(chinese_matches)
        ship_names.extend(english_matches)
        
        return ship_names

    def _parse_upgrade_materials(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """解析升级材料"""
        materials = []
        
        # 查找升级材料相关的表格
        material_tables = soup.find_all("table", class_=lambda x: x and "material" in x.lower())
        
        for table in material_tables:
            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all(["th", "td"])
                if len(cells) >= 2:
                    material_name = cells[0].get_text().strip()
                    material_count = cells[1].get_text().strip()
                    
                    if material_name and material_count:
                        materials.append({
                            "name": material_name,
                            "count": material_count
                        })
        
        return materials

    async def get_augment_list(self, augment_type: str = None, rarity: str = None) -> List[Dict[str, Any]]:
        """
        获取兵装列表

        Args:
            augment_type: 兵装类型筛选
            rarity: 稀有度筛选

        Returns:
            兵装列表
        """
        try:
            # 构建兵装列表URL
            list_url = f"{self.base_url}/兵装列表"
            
            # 发送请求
            html_content = await self._request(list_url)
            if not html_content:
                return []

            # 解析HTML
            soup = BeautifulSoup(html_content, "html.parser")
            
            # 解析兵装列表
            augments = self._parse_augment_list(soup, augment_type, rarity)
            return augments

        except Exception as e:
            logger.error(f"[AugmentAPI] 获取兵装列表失败: {e}")
            return []

    def _parse_augment_list(self, soup: BeautifulSoup, augment_type: str = None, rarity: str = None) -> List[Dict[str, Any]]:
        """解析兵装列表"""
        augments = []
        
        # 查找兵装列表表格
        tables = soup.find_all("table", class_="wikitable")
        
        for table in tables:
            rows = table.find_all("tr")[1:]  # 跳过表头
            
            for row in rows:
                cells = row.find_all(["td", "th"])
                if len(cells) >= 2:
                    augment_data = {
                        "name": cells[0].get_text().strip(),
                        "type": cells[1].get_text().strip() if len(cells) > 1 else "",
                        "rarity": cells[2].get_text().strip() if len(cells) > 2 else "",
                        "suitable_ships": cells[3].get_text().strip() if len(cells) > 3 else "",
                    }
                    
                    # 应用筛选条件
                    if augment_type and augment_type not in augment_data["type"]:
                        continue
                    if rarity and rarity not in augment_data["rarity"]:
                        continue
                    
                    augments.append(augment_data)
        
        return augments
