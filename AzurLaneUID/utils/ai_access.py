from gsuid_core.sv import SV
from gsuid_core.models import Event
from gsuid_core.utils.plugins_config.gs_config import sp_config


def service_access_error(ev: Event | None, sv: SV) -> str:
    """AI 入口沿用 Core 命令的插件与服务权限规则。"""
    if ev is None:
        return "缺少当前会话信息，无法校验使用权限。"
    plugin = sv.plugins
    if not plugin.enabled:
        return "该插件已禁用。"
    if not sv.enabled:
        return "该功能已禁用。"
    denied = "当前会话没有该功能的使用权限。"
    if ev.user_pm > plugin.pm or ev.user_pm > sv.pm:
        return denied
    global_blacklist: list[str] = sp_config.get_config("BlackList").data
    for blacklist in (global_blacklist, plugin.black_list, sv.black_list):
        if ev.user_id in blacklist or ev.group_id in blacklist:
            return denied
    for whitelist in (plugin.white_list, sv.white_list):
        if whitelist and whitelist != [""]:
            if ev.user_id not in whitelist and ev.group_id not in whitelist:
                return denied
    if not (
        plugin.area in {"SV", "ALL"}
        or (ev.user_type == "group" and plugin.area == "GROUP")
        or (ev.user_type == "direct" and plugin.area == "DIRECT")
    ):
        return denied
    # Core 的插件 ALL 设置覆盖服务 area，保持命令与 AI 调用口径一致。
    if not (
        sv.area == "ALL"
        or plugin.area == "ALL"
        or (ev.user_type == "group" and sv.area == "GROUP")
        or (ev.user_type == "direct" and sv.area == "DIRECT")
    ):
        return denied
    return ""
