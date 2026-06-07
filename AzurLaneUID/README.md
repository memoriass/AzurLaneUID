# AzurLaneUID 内层包说明

这是 GsCore 嵌套插件的业务包。外层仓库负责插件元数据，内层 `AzurLaneUID/` 负责命令注册、数据读取、渲染和工具函数。

## 模型读取入口

- `__init__.py`：插件级 `Plugins(...)` 声明。
- `aluid_* /README.md`：各业务命令模块说明。
- `utils/README.md`：共享工具、数据包、别名和映射层说明。
- `aluid_resource/README.md`：云端 Wiki 数据包同步与本地资源状态。

## 维护边界

- 命令注册放在各 `aluid_*` 模块的 `__init__.py`。
- 共享数据读取和路径常量放在 `utils/`。
- 运行时数据写入 `data/AzurLaneUID/`，不要写入插件源码目录。
- 本地内置 JSON 只作为兜底；优先使用 `aluid_wiki_data` release 包。

