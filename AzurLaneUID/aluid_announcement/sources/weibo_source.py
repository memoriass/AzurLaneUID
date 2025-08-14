"""
微博公告数据源
从碧蓝航线官方微博获取公告
"""

import re
from typing import List, Dict, Any

from gsuid_core.logger import logger

from .base_source import BaseAnnouncementSource
from ..config import WEIBO_CONFIG


class WeiboSource(BaseAnnouncementSource):
    """微博公告数据源"""
    
    def __init__(self):
        super().__init__("weibo")
        self.api_base = WEIBO_CONFIG["api_base"]
        self.user_id = WEIBO_CONFIG["user_id"]
    
    async def get_announcements(self) -> List[Dict[str, Any]]:
        """从微博获取公告列表"""
        if not self.is_enabled():
            logger.info("微博数据源已禁用")
            return []
        
        try:
            # 构建API URL
            api_url = f"{self.api_base}/container/getIndex"
            params = {
                "type": "uid",
                "value": self.user_id,
                "containerid": f"107603{self.user_id}"
            }
            
            # 获取微博数据
            data = await self.fetch_json(api_url, params=params)
            if not data or data.get('ok') != 1:
                logger.error("获取微博数据失败")
                return []
            
            # 解析微博列表
            announcements = []
            cards = data.get('data', {}).get('cards', [])
            
            for card in cards:
                try:
                    # 跳过非微博卡片
                    if card.get('card_type') != 9:
                        continue
                    
                    mblog = card.get('mblog')
                    if not mblog:
                        continue
                    
                    announcement = self._parse_weibo_post(mblog)
                    if announcement and self.filter_announcement(announcement):
                        announcements.append(announcement)
                        
                except Exception as e:
                    logger.error(f"解析微博失败: {e}")
                    continue
            
            logger.info(f"从微博获取到 {len(announcements)} 条公告")
            return announcements
            
        except Exception as e:
            logger.exception(f"获取微博公告失败: {e}")
            return []
    
    def _parse_weibo_post(self, mblog: Dict[str, Any]) -> Dict[str, Any]:
        """解析微博内容"""
        # 基本信息
        post_id = mblog.get('id', '')
        text = mblog.get('text', '')
        created_at = mblog.get('created_at', '')
        
        # 清理文本内容
        clean_text = self._clean_weibo_text(text)
        
        # 生成标题（取前50个字符）
        title = self.truncate_text(clean_text, 50)
        
        # 解析发布时间
        publish_time = self._parse_weibo_time(created_at)
        
        # 提取图片
        images = []
        pics = mblog.get('pics', [])
        for pic in pics:
            if 'large' in pic and 'url' in pic['large']:
                images.append(pic['large']['url'])
        
        # 构建微博链接
        url = f"https://weibo.com/{self.user_id}/{post_id}"
        
        # 判断公告类型
        announcement_type = self._classify_weibo_announcement(clean_text)
        
        return {
            'id': post_id,
            'title': title,
            'content': clean_text,
            'publish_time': publish_time,
            'url': url,
            'source': 'weibo',
            'type': announcement_type,
            'images': images
        }
    
    def _clean_weibo_text(self, text: str) -> str:
        """清理微博文本"""
        if not text:
            return ""
        
        # 移除HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        
        # 移除微博特殊标记
        text = re.sub(r'@[^@\s]+', '', text)  # 移除@用户
        text = re.sub(r'#[^#]+#', '', text)   # 移除话题标签
        text = re.sub(r'http[s]?://[^\s]+', '', text)  # 移除链接
        
        # 清理多余空白
        text = ' '.join(text.split())
        
        return text.strip()
    
    def _parse_weibo_time(self, time_str: str) -> int:
        """解析微博时间"""
        try:
            # 微博时间格式通常是相对时间或绝对时间
            if '分钟前' in time_str:
                minutes = int(re.search(r'(\d+)分钟前', time_str).group(1))
                return int(time.time()) - minutes * 60
            elif '小时前' in time_str:
                hours = int(re.search(r'(\d+)小时前', time_str).group(1))
                return int(time.time()) - hours * 3600
            elif '天前' in time_str:
                days = int(re.search(r'(\d+)天前', time_str).group(1))
                return int(time.time()) - days * 86400
            elif '今天' in time_str:
                # 今天 HH:MM 格式
                time_match = re.search(r'今天 (\d{2}):(\d{2})', time_str)
                if time_match:
                    from datetime import datetime, date
                    hour, minute = map(int, time_match.groups())
                    today = date.today()
                    dt = datetime.combine(today, datetime.min.time().replace(hour=hour, minute=minute))
                    return int(dt.timestamp())
            elif '昨天' in time_str:
                # 昨天 HH:MM 格式
                time_match = re.search(r'昨天 (\d{2}):(\d{2})', time_str)
                if time_match:
                    from datetime import datetime, date, timedelta
                    hour, minute = map(int, time_match.groups())
                    yesterday = date.today() - timedelta(days=1)
                    dt = datetime.combine(yesterday, datetime.min.time().replace(hour=hour, minute=minute))
                    return int(dt.timestamp())
            else:
                # 尝试解析绝对时间格式
                return self.parse_time(time_str)
                
        except Exception as e:
            logger.error(f"解析微博时间失败: {e}")
        
        return int(time.time())
    
    def _classify_weibo_announcement(self, text: str) -> str:
        """分类微博公告类型"""
        text_lower = text.lower()
        
        if any(keyword in text_lower for keyword in ['维护', '停机', '更新', '修复']):
            return '维护'
        elif any(keyword in text_lower for keyword in ['活动', '限时', '开启', '上线']):
            return '活动'
        elif any(keyword in text_lower for keyword in ['新增', '实装', '登场']):
            return '新增'
        elif any(keyword in text_lower for keyword in ['换装', '皮肤', '立绘']):
            return '换装'
        elif any(keyword in text_lower for keyword in ['公告', '通知', '说明']):
            return '公告'
        else:
            return '动态'
