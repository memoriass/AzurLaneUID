# utils 共享层架构说明

`utils/` 是 AzurLaneUID 的共享基础设施目录。业务模块应优先调用这里的公开能力，避免在各自目录中重复实现配置、路径、网络请求、数据包读取或别名转换。

## 读前结论

当前 `utils/` 的核心职责是承接 XWUID-like 数据分发机制：`wiki_sync.py` 安装云端包，`wiki_data.py` 读取本地包，`wiki_render.py` 动态加载云端或快照 renderer，业务模块只负责组织命令和兜底展示。

## 文件职责

- `al_config.py`：插件配置定义。声明 `WikiDataBaseUrl`、`AutoSyncWikiData`、`UseWikiHtmlRender`，运行时配置落在 `data/AzurLaneUID/config.json`。
- `resource_path.py`：所有运行时资源路径的中心定义。导入时会创建 `data/AzurLaneUID` 下的目录，包括 Wiki 数据包、资源缓存、公告配置/缓存和井号榜缓存。
- `wiki_sync.py`：云端 release 同步器。负责解析 URL、下载 manifest/zip、校验版本和 hash、安全解压、安装数据包、刷新缓存。
- `wiki_data.py`：本地 Wiki 数据包读取层。负责加载索引、别名、detail JSON，并提供 `find_record()`、`resolve_alias()`、`to_api_result()`、`format_status()`。
- `wiki_render.py`：共享 HTML renderer 适配层。负责查找 renderer 文件、动态加载、把数据包内资源路径转换为可截图的本地 URL。
- `json_loader.py`：单 JSON 文件和同名分片目录的统一加载器。拆大文件后，调用方仍可传旧的 `*.json` 路径。
- `download.py`：旧接口图片下载辅助。
- `error_reply.py`：统一错误回复辅助。
- `al_map.py`：旧别名/映射加载辅助，调用 `json_loader.py`。
- `alias/`：内置别名转换和别名分片数据。
- `map/`：ID/名称映射、关卡本地规则和映射分片数据。
- `api/`：旧 Wiki API 请求层，作为共享数据包不可用时的兜底路径。
- `../../tests/`：离线契约测试目录，用最小 release fixture 验证 `wiki_sync.py`、`wiki_data.py`、`wiki_render.py` 的消费契约。

## 主要关联模块

- `aluid_ship/get_ship.py`、`aluid_equipment/get_equipment.py`、`aluid_augment/get_augment.py`、`aluid_stage/__init__.py` 会调用 `alias` 与 `wiki_render`。
- `aluid_resource/__init__.py` 会调用 `wiki_sync` 和 `wiki_data`。
- `utils/api/request.py` 会优先尝试 `wiki_data.to_api_result()`，再访问旧 Wiki API。
- `utils/alias/name_convert.py` 会先查内置别名，再尝试 `wiki_data.resolve_alias()`。

## 数据读取优先级

1. 已安装的 `data/AzurLaneUID/wiki_data`。
2. `AZURLANEUID_WIKI_DATA_DIR` 指定的数据目录。
3. 内置别名、映射或本地兜底 JSON 分片。
4. 旧 Wiki API 或远程图片下载。

这意味着修复数据错误时，应优先确认错误来自云端数据包还是插件内置兜底数据。不要只改本地分片后误以为云端查询也会变化。

## 模型读取顺序

处理共享层问题时建议按以下顺序读取：

1. `UTILS_ARCHITECTURE_GUIDE.md`。
2. `resource_path.py` 和 `al_config.py`，确认路径与开关。
3. `wiki_sync.py`、`wiki_data.py`、`wiki_render.py`，确认云端包的安装、读取和渲染。
4. `../../tests/TEST_CONTRACT_ARCHITECTURE.md`，确认云端 release fixture 和测试覆盖。
5. `alias/ALIAS_ARCHITECTURE_GUIDE.md` 或 `map/MAP_ARCHITECTURE_GUIDE.md`，确认内置兜底数据。
6. `api/API_LAYER_ARCHITECTURE.md`，确认旧 API 兜底行为。

## 维护边界

- 业务模块不要直接写配置文件，新增配置走 `al_config.py`。
- 业务模块不要直接拼 `data/AzurLaneUID` 路径，新增运行时目录走 `resource_path.py`。
- 已接入统一路径的业务模块包括公告配置、公告缓存和井号榜缓存；后续新增 cache 也应按同样方式接入。
- 新增分片数据时优先复用 `json_loader.py`，不要在业务层自己遍历 `part_*.json`。
- 共享层可以容纳跨模块能力，但不要把具体命令处理逻辑塞入 `utils/`。
