"""
WIKI公告数据源
从碧蓝航线WIKI获取新闻公告
"""

import re
from typing import List, Dict, Any
from datetime import datetime

from bs4 import BeautifulSoup
from gsuid_core.logger import logger

from .base_source import BaseAnnouncementSource
from ..config import WIKI_CONFIG


class WikiSource(BaseAnnouncementSource):
    """WIKI公告数据源"""
    
    def __init__(self):
        super().__init__("wiki")
        self.base_url = WIKI_CONFIG["base_url"]
        self.announcement_url = self.base_url + WIKI_CONFIG["announcement_page"]
    
    async def get_announcements(self) -> List[Dict[str, Any]]:
        """从WIKI获取公告列表"""
        if not self.is_enabled():
            logger.info("WIKI数据源已禁用")
            return []
        
        try:
            # 获取页面内容
            html_content = await self.fetch_url(self.announcement_url)
            if not html_content:
                logger.error("无法获取WIKI页面内容")
                return []
            
            # 解析HTML
            soup = BeautifulSoup(html_content, 'html.parser')
            announcements = []
            
            # 查找公告内容区域
            content_area = soup.find('div', class_='mw-parser-output')
            if not content_area:
                logger.error("未找到WIKI内容区域")
                return []
            
            # 解析公告条目
            current_date = None
            announcement_blocks = []
            
            # 查找所有可能的公告块
            for element in content_area.find_all(['h2', 'h3', 'h4', 'div', 'p']):
                # 检查是否是日期标题
                if element.name in ['h2', 'h3', 'h4']:
                    date_text = element.get_text().strip()
                    parsed_date = self._parse_date_header(date_text)
                    if parsed_date:
                        current_date = parsed_date
                        continue
                
                # 检查是否是公告内容
                text = element.get_text().strip()
                if self._is_announcement_content(text):
                    announcement_blocks.append({
                        'element': element,
                        'text': text,
                        'date': current_date
                    })
            
            # 处理公告块
            for i, block in enumerate(announcement_blocks):
                try:
                    announcement = self._parse_announcement_block(block, i)
                    if announcement and self.filter_announcement(announcement):
                        announcements.append(announcement)
                except Exception as e:
                    logger.error(f"解析公告块失败: {e}")
                    continue
            
            logger.info(f"从WIKI获取到 {len(announcements)} 条公告")
            return announcements
            
        except Exception as e:
            logger.exception(f"获取WIKI公告失败: {e}")
            return []
    
    def _parse_date_header(self, text: str) -> int:
        """解析日期标题"""
        # 匹配各种日期格式
        date_patterns = [
            r'(\d{4})年(\d{1,2})月(\d{1,2})日',
            r'(\d{1,2})月(\d{1,2})日',
            r'(\d{4})-(\d{1,2})-(\d{1,2})',
            r'(\d{1,2})-(\d{1,2})'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                groups = match.groups()
                try:
                    if len(groups) == 3:
                        year, month, day = map(int, groups)
                    elif len(groups) == 2:
                        year = datetime.now().year
                        month, day = map(int, groups)
                    else:
                        continue
                    
                    date_obj = datetime(year, month, day)
                    return int(date_obj.timestamp())
                except ValueError:
                    continue
        
        return None
    
    def _is_announcement_content(self, text: str) -> bool:
        """判断是否是公告内容"""
        if len(text) < 10:
            return False
        
        # 公告关键词
        announcement_keywords = [
            "港区改建", "参上", "即将开启", "即将登场", "维护", "更新",
            "活动", "限时", "新增", "开启", "上线", "实装"
        ]
        
        return any(keyword in text for keyword in announcement_keywords)
    
    def _parse_announcement_block(self, block: Dict[str, Any], index: int) -> Dict[str, Any]:
        """解析公告块"""
        text = block['text']
        date = block['date'] or int(datetime.now().timestamp())
        
        # 提取标题（取前50个字符作为标题）
        title = self.truncate_text(text, 50)
        
        # 生成ID
        announcement_id = self.generate_id(f"wiki_{index}_{title}")
        
        # 提取图片链接
        images = []
        element = block['element']
        if element:
            img_tags = element.find_all('img')
            for img in img_tags:
                src = img.get('src')
                if src:
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        src = self.base_url + src
                    images.append(src)
        
        # 判断公告类型
        announcement_type = self._classify_announcement(text)
        
        return {
            'id': announcement_id,
            'title': title,
            'content': self.clean_text(text),
            'publish_time': date,
            'url': self.announcement_url,
            'source': 'wiki',
            'type': announcement_type,
            'images': images
        }
    
    def _classify_announcement(self, text: str) -> str:
        """分类公告类型"""
        text_lower = text.lower()
        
        if any(keyword in text_lower for keyword in ['维护', '停机', '更新']):
            return '维护'
        elif any(keyword in text_lower for keyword in ['活动', '限时', '开启']):
            return '活动'
        elif any(keyword in text_lower for keyword in ['新增', '参上', '实装']):
            return '新增'
        elif any(keyword in text_lower for keyword in ['换装', '皮肤']):
            return '换装'
        else:
            return '公告'
