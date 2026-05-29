from gsuid_core.sv import Plugins

from . import AzurLaneUID as _aluid_modules  # noqa: F401

Plugins(
    name="AzurLaneUID",
    force_prefix=["al", "AL", "碧蓝", "azur"],
    allow_empty_prefix=False,
)
