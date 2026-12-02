from typing import Dict

from gsuid_core.data_store import get_res_path
from gsuid_core.utils.plugins_config.models import GSC, GsStrConfig, GsBoolConfig
from gsuid_core.utils.plugins_config.gs_config import StringConfig

RANKING_CACHE_HOURS = ["1", "6", "12", "24", "48", "72", "168"]

CONFIG_DEFAULT: Dict[str, GSC] = {
    "WikiDataBaseUrl": GsStrConfig(
        "Wiki 数据包云端地址",
        "填写 ALWiki 分发地址或完整 manifest.json 地址。环境变量可覆盖此值。",
        "https://aluid.reishi.site/",
    ),
    "AutoSyncWikiData": GsBoolConfig(
        "启动时自动同步 Wiki 数据",
        "开启后插件启动时会尝试从云端同步最新数据包。",
        False,
    ),
    "WikiDataSyncTime": GsStrConfig(
        "每天自动同步 Wiki 资源的时间",
        "填写北京时间 HH:MM 后，每天在该时间后一小时内同步；留空关闭，重启后生效。",
        "",
    ),
    "UseWikiHtmlRender": GsBoolConfig(
        "使用 Wiki 共享 HTML 模板渲染",
        "开启后舰船、装备、兵装、关卡查询优先使用云端数据包内的共享 renderer。",
        True,
    ),
    "RankingCacheHours": GsStrConfig(
        "井号榜图片缓存时长（小时）",
        "查询时复用有效期内的榜单图片。更新失败时仍可读取上次缓存的图片。",
        "24",
        options=RANKING_CACHE_HOURS,
    ),
}

CONFIG_PATH = get_res_path("AzurLaneUID") / "config.json"

al_config = StringConfig("AzurLaneUID", CONFIG_PATH, CONFIG_DEFAULT)
