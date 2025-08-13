"""
碧蓝航线别名系统
用于处理舰船和装备的别名查询
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Set
from difflib import SequenceMatcher

from gsuid_core.logger import logger

# 别名数据文件路径
ALIAS_DATA_PATH = Path(__file__).parent / "alias_data"
SHIP_ALIAS_FILE = ALIAS_DATA_PATH / "ship_alias.json"
EQUIPMENT_ALIAS_FILE = ALIAS_DATA_PATH / "equipment_alias.json"


class AliasManager:
    """别名管理器"""
    
    def __init__(self):
        self.ship_aliases: Dict[str, List[str]] = {}
        self.equipment_aliases: Dict[str, List[str]] = {}
        self.ship_name_to_canonical: Dict[str, str] = {}
        self.equipment_name_to_canonical: Dict[str, str] = {}
        self._load_aliases()
    
    def _load_aliases(self):
        """加载别名数据"""
        try:
            # 确保目录存在
            ALIAS_DATA_PATH.mkdir(exist_ok=True)
            
            # 加载舰船别名
            if SHIP_ALIAS_FILE.exists():
                with open(SHIP_ALIAS_FILE, 'r', encoding='utf-8') as f:
                    self.ship_aliases = json.load(f)
                self._build_ship_mapping()
            else:
                logger.warning(f"舰船别名文件不存在: {SHIP_ALIAS_FILE}")
            
            # 加载装备别名
            if EQUIPMENT_ALIAS_FILE.exists():
                with open(EQUIPMENT_ALIAS_FILE, 'r', encoding='utf-8') as f:
                    self.equipment_aliases = json.load(f)
                self._build_equipment_mapping()
            else:
                logger.warning(f"装备别名文件不存在: {EQUIPMENT_ALIAS_FILE}")
                
        except Exception as e:
            logger.error(f"加载别名数据失败: {e}")
    
    def _build_ship_mapping(self):
        """构建舰船别名到正式名称的映射"""
        self.ship_name_to_canonical = {}
        for canonical_name, aliases in self.ship_aliases.items():
            # 正式名称映射到自己
            self.ship_name_to_canonical[canonical_name.lower()] = canonical_name
            # 别名映射到正式名称
            for alias in aliases:
                self.ship_name_to_canonical[alias.lower()] = canonical_name
    
    def _build_equipment_mapping(self):
        """构建装备别名到正式名称的映射"""
        self.equipment_name_to_canonical = {}
        for canonical_name, aliases in self.equipment_aliases.items():
            # 正式名称映射到自己
            self.equipment_name_to_canonical[canonical_name.lower()] = canonical_name
            # 别名映射到正式名称
            for alias in aliases:
                self.equipment_name_to_canonical[alias.lower()] = canonical_name
    
    def resolve_ship_name(self, query: str) -> Optional[str]:
        """
        解析舰船名称
        
        Args:
            query: 查询的舰船名称（可能是别名）
            
        Returns:
            正式的舰船名称，如果找不到则返回None
        """
        query_lower = query.lower().strip()
        
        # 直接匹配
        if query_lower in self.ship_name_to_canonical:
            return self.ship_name_to_canonical[query_lower]
        
        # 模糊匹配
        return self._fuzzy_match_ship(query)
    
    def resolve_equipment_name(self, query: str) -> Optional[str]:
        """
        解析装备名称
        
        Args:
            query: 查询的装备名称（可能是别名）
            
        Returns:
            正式的装备名称，如果找不到则返回None
        """
        query_lower = query.lower().strip()
        
        # 直接匹配
        if query_lower in self.equipment_name_to_canonical:
            return self.equipment_name_to_canonical[query_lower]
        
        # 模糊匹配
        return self._fuzzy_match_equipment(query)
    
    def _fuzzy_match_ship(self, query: str) -> Optional[str]:
        """舰船名称模糊匹配"""
        return self._fuzzy_match(query, self.ship_name_to_canonical)
    
    def _fuzzy_match_equipment(self, query: str) -> Optional[str]:
        """装备名称模糊匹配"""
        return self._fuzzy_match(query, self.equipment_name_to_canonical)
    
    def _fuzzy_match(self, query: str, name_mapping: Dict[str, str]) -> Optional[str]:
        """
        模糊匹配算法
        
        Args:
            query: 查询字符串
            name_mapping: 名称映射字典
            
        Returns:
            最佳匹配的正式名称
        """
        query_lower = query.lower().strip()
        best_match = None
        best_ratio = 0.0
        
        for name in name_mapping.keys():
            # 包含匹配
            if query_lower in name or name in query_lower:
                ratio = max(len(query_lower) / len(name), len(name) / len(query_lower))
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_match = name_mapping[name]
            
            # 相似度匹配
            similarity = SequenceMatcher(None, query_lower, name).ratio()
            if similarity > 0.7 and similarity > best_ratio:
                best_ratio = similarity
                best_match = name_mapping[name]
        
        return best_match if best_ratio > 0.6 else None
    
    def get_ship_suggestions(self, query: str, limit: int = 5) -> List[str]:
        """获取舰船名称建议"""
        return self._get_suggestions(query, self.ship_name_to_canonical, limit)
    
    def get_equipment_suggestions(self, query: str, limit: int = 5) -> List[str]:
        """获取装备名称建议"""
        return self._get_suggestions(query, self.equipment_name_to_canonical, limit)
    
    def _get_suggestions(self, query: str, name_mapping: Dict[str, str], limit: int) -> List[str]:
        """获取名称建议"""
        query_lower = query.lower().strip()
        suggestions = []
        
        # 收集所有可能的匹配
        matches = []
        for name, canonical in name_mapping.items():
            if query_lower in name or name in query_lower:
                similarity = SequenceMatcher(None, query_lower, name).ratio()
                matches.append((canonical, similarity))
        
        # 按相似度排序并去重
        matches.sort(key=lambda x: x[1], reverse=True)
        seen = set()
        for canonical, _ in matches:
            if canonical not in seen:
                suggestions.append(canonical)
                seen.add(canonical)
                if len(suggestions) >= limit:
                    break
        
        return suggestions


# 全局别名管理器实例
alias_manager = AliasManager()
