"""
井号榜查询配置文件
包含所有榜单配置和别名映射
"""

# 井号榜数据配置 - 完整版本（根据WIKI页面更新）
RANKING_CONFIG = {
    # 核心推荐榜
    "认知觉醒推荐榜": "https://wiki.biligame.com/blhx/认知觉醒推荐榜",
    "装备一图榜": "https://wiki.biligame.com/blhx/装备一图榜", 
    "金部件推荐榜": "https://wiki.biligame.com/blhx/金部件推荐榜",
    "萌新入坑推荐榜": "https://wiki.biligame.com/blhx/萌新入坑推荐榜",
    "兵装推荐榜": "https://wiki.biligame.com/blhx/兵装推荐榜",
    "专武推荐榜": "https://wiki.biligame.com/blhx/专武推荐榜",
    "兑换装备推荐榜": "https://wiki.biligame.com/blhx/兑换装备推荐榜",
    "大世界兑换榜": "https://wiki.biligame.com/blhx/大世界兑换榜",
    "装备研发推荐榜": "https://wiki.biligame.com/blhx/装备研发推荐榜",
    "改造舰船推荐榜": "https://wiki.biligame.com/blhx/改造舰船推荐榜",
    "跨队舰船推荐榜": "https://wiki.biligame.com/blhx/跨队舰船推荐榜",
    "新晋指挥官pt兑换榜": "https://wiki.biligame.com/blhx/新晋指挥官pt兑换榜",
    "氪金推荐榜": "https://wiki.biligame.com/blhx/氪金推荐榜",
    
    # 打捞相关
    "井号打捞表": "https://wiki.biligame.com/blhx/井号打捞表",
}

# 别名映射配置
ALIAS_MAPPING = {
    # 氪金相关
    "井号氪金榜": "氪金推荐榜",
    
    # PT兑换相关
    "井号pt榜": "新晋指挥官pt兑换榜",
    "井号PT榜": "新晋指挥官pt兑换榜",
    "井号新手榜": "新晋指挥官pt兑换榜",
    
    # 装备相关
    "井号研发榜": "装备研发推荐榜",
    "井号装备榜": "装备一图榜",
    "井号一图榜": "装备一图榜",
    "井号金部件榜": "金部件推荐榜",
    "井号兵装榜": "兵装推荐榜",
    "井号专武榜": "专武推荐榜",
    "井号兑换榜": "兑换装备推荐榜",
    "井号兑换装备榜": "兑换装备推荐榜",
    
    # 舰船相关
    "井号认知榜": "认知觉醒推荐榜",
    "井号觉醒榜": "认知觉醒推荐榜",
    "井号萌新榜": "萌新入坑推荐榜",
    "井号新人榜": "萌新入坑推荐榜",
    "井号入坑榜": "萌新入坑推荐榜",
    "井号改造榜": "改造舰船推荐榜",
    "井号跨队榜": "跨队舰船推荐榜",
    
    # 大世界相关
    "井号大世界榜": "大世界兑换榜",
    "井号大世界兑换榜": "大世界兑换榜",
    
    # 打捞相关
    "井号打捞榜": "井号打捞表",
    "井号打捞表": "井号打捞表",
    
    # 简化别名
    "氪金榜": "氪金推荐榜",
    "pt榜": "新晋指挥官pt兑换榜",
    "研发榜": "装备研发推荐榜",
    "认知榜": "认知觉醒推荐榜",
    "装备榜": "装备一图榜",
    "金部件榜": "金部件推荐榜",
    "萌新榜": "萌新入坑推荐榜",
    "兵装榜": "兵装推荐榜",
    "专武榜": "专武推荐榜",
    "兑换榜": "兑换装备推荐榜",
    "大世界榜": "大世界兑换榜",
    "改造榜": "改造舰船推荐榜",
    "跨队榜": "跨队舰船推荐榜",
    "打捞榜": "井号打捞表",
    "打捞表": "井号打捞表",
}

def resolve_alias(query: str) -> str | None:
    """
    解析别名，返回对应的榜单名称
    
    Args:
        query: 用户输入的查询字符串
        
    Returns:
        对应的榜单名称，如果没找到返回None
    """
    # 直接匹配榜单名称
    if query in RANKING_CONFIG:
        return query
    
    # 匹配别名
    if query in ALIAS_MAPPING:
        return ALIAS_MAPPING[query]
    
    # 模糊匹配
    for ranking_name in RANKING_CONFIG.keys():
        if query in ranking_name or ranking_name in query:
            return ranking_name
    
    return None

def get_ranking_list() -> str:
    """
    获取榜单列表的格式化字符串
    
    Returns:
        格式化的榜单列表
    """
    ranking_list = "\n".join([f"• {name}" for name in RANKING_CONFIG.keys()])
    return (
        f"🏆 井号碧蓝榜合集\n\n"
        f"可用榜单：\n{ranking_list}\n\n"
        f"使用方法：\n"
        f"• al井号榜 [榜单名称]\n"
        f"• al井号[类型]榜 (如: al井号萌新榜)"
    )
