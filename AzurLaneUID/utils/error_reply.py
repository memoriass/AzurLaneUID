"""
错误回复模块
提供统一的错误信息处理
"""

# 通用错误信息
UNKNOWN_ERROR = "发生未知错误，请稍后重试"
NETWORK_ERROR = "网络连接失败，请检查网络状态"
TIMEOUT_ERROR = "请求超时，请稍后重试"
PARSE_ERROR = "数据解析失败，请稍后重试"

# 舰船相关错误
SHIP_NOT_FOUND = "未找到该舰船，请检查舰船名称"
SHIP_DATA_ERROR = "舰船数据获取失败"

# 装备相关错误
EQUIPMENT_NOT_FOUND = "未找到该装备，请检查装备名称"
EQUIPMENT_DATA_ERROR = "装备数据获取失败"

# 兵装相关错误
AUGMENT_NOT_FOUND = "未找到该兵装，请检查兵装名称"
AUGMENT_DATA_ERROR = "兵装数据获取失败"

# 排行榜相关错误
RANKING_NOT_FOUND = "未找到排行榜信息，请稍后重试"
RANKING_DATA_ERROR = "排行榜数据获取失败"

# 用户相关错误
USER_NOT_BOUND = "您还未绑定UID，请先使用 'al绑定 [UID]' 进行绑定"
INVALID_UID = "UID格式不正确，请检查后重试"
BIND_FAILED = "绑定失败，请稍后重试"

# 参数错误
MISSING_PARAMETER = "缺少必要参数，请查看帮助信息"
INVALID_PARAMETER = "参数格式不正确，请查看帮助信息"


def get_error_reply(error_type: str, detail: str = "") -> str:
    """
    获取错误回复信息

    Args:
        error_type: 错误类型
        detail: 详细信息

    Returns:
        格式化的错误信息
    """
    base_msg = globals().get(error_type, UNKNOWN_ERROR)
    if detail:
        return f"{base_msg}\n详细信息：{detail}"
    return base_msg
