from typing import Dict

from gsuid_core.data_store import get_res_path
from gsuid_core.utils.plugins_config.models import GSC, GsStrConfig, GsBoolConfig
from gsuid_core.utils.plugins_config.gs_config import StringConfig

CONFIG_DEFAULT: Dict[str, GSC] = {
    "WikiDataBaseUrl": GsStrConfig(
        "Wiki 数据包云端地址",
        "填写捕捉器云端 /api/releases/latest 地址；也可填完整 manifest.json 或 wiki_data.zip 地址。",
        "",
    ),
    "AutoSyncWikiData": GsBoolConfig(
        "启动时自动同步 Wiki 数据",
        "开启后插件启动时会尝试从云端同步最新数据包。",
        False,
    ),
    "UseWikiHtmlRender": GsBoolConfig(
        "使用 Wiki 共享 HTML 模板渲染",
        "开启后舰船、装备、兵装、关卡查询优先使用云端数据包内的共享 renderer。",
        True,
    ),
    "UidProfileBaseUrl": GsStrConfig(
        "UID 公开档案接口",
        "捕捉器云端公开 UID 档案 JSON 地址；可填包含 {uid} 的完整 URL，或填以 <uid>.json 结尾的根目录。",
        "",
    ),
}

CONFIG_PATH = get_res_path("AzurLaneUID") / "config.json"

al_config = StringConfig("AzurLaneUID", CONFIG_PATH, CONFIG_DEFAULT)
