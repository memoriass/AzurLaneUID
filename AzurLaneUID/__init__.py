"""AzurLaneUID plugin entry."""

from gsuid_core.sv import SL, Plugins

from .version import AzurLaneUID_version

__version__ = AzurLaneUID_version
__author__ = "AzurLaneUID Contributors"
__description__ = "基于 gsuid-core 的碧蓝航线 Bot 插件"

if "AzurLaneUID" not in SL.plugins:
    Plugins(
        name="AzurLaneUID",
        force_prefix=["al", "AL", "碧蓝", "蔚蓝", "azur"],
        allow_empty_prefix=False,
        alias=["aluid", "azuid"],
    )
