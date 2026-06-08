# aluid_resource 资源同步模块架构说明

`aluid_resource/` 负责本地 Wiki 数据包的状态查询、重载、同步和启动自动同步。它是插件本体与上游 `aluid_wiki_data` 分发项目之间的主要连接点。

## 命令入口

入口文件是 `__init__.py`，服务名为 `SV("AL资源")`。

- `资源状态`、`数据状态`、`wiki状态`、`Wiki状态`：调用 `wiki_data.format_status()`，返回本地数据包加载状态、版本和记录数量。
- `刷新资源`、`刷新数据`、`重载资源`、`重载数据`：调用 `wiki_data.reload(force=True)`，不联网，只重新读取本地数据包。
- `同步数据`、`更新数据`、`下载数据包`、`同步wiki`、`同步Wiki`：调用 `sync_wiki_data_package()`，从云端 release 下载并安装数据包。
- 启动钩子 `on_core_start`：如果 `AutoSyncWikiData` 为真，会异步触发一次同步；否则只执行本地 reload。

## 核心文件职责

- `__init__.py`：命令注册、参数解析、同步结果格式化发送、启动自动同步。
- `../utils/wiki_sync.py`：真正的同步安装逻辑，包括 manifest 解析、zip 下载、hash 校验、安全解压和目录替换。
- `../utils/wiki_data.py`：同步后负责加载索引和 detail 数据。
- `../utils/wiki_render.py`：同步后会清理 renderer 缓存，下一次查询加载新模板。
- `template_staging/`：插件内置的模板快照，用于云端 renderer 不存在时兜底，也用于开发阶段对齐上游样式。

## 云端数据包契约

插件侧要求云端 release 至少提供：

- release manifest：可以是 `/api/releases/latest` 结构，也可以直接是 release object。
- `wiki_data.zip`：数据包主体。
- zip hash：`zip_sha256` 或 `sha256`，存在时会强校验。
- 数据包内 `manifest.json`。
- 数据包内 `ships.json`、`equipments.json`、`augments.json`、`stages.json`、`aliases.json`。

`wiki_sync.py` 当前支持 package schema major 1 和 2，数据 schema major 1 和 2。上游如果提升主版本，需要同步调整 `SUPPORTED_DATA_SCHEMA` 或 `SUPPORTED_PACKAGE_SCHEMA` 并确认读取层兼容。

## 同步流程

1. `_resolve_release_urls()` 根据命令参数、环境变量或配置解析 manifest 和 zip 地址。
2. `_fetch_json()` 下载 manifest，`_normalize_release_manifest()` 兼容包了一层 `release` 的结构。
3. `_same_release()` 比较本地 `release.json` 和远端 release，未变化时只 reload。
4. `_fetch_bytes()` 下载 zip。
5. `_release_hash()` 校验 sha256。
6. `_safe_extract_zip()` 防止 zip slip。
7. `_validate_package()` 检查必要文件和 schema。
8. `_install_package()` 用临时目录和备份目录替换 `data/AzurLaneUID/wiki_data`。
9. 清空 renderer cache，并强制 `wiki_data.reload(force=True)`。

## 维护入口

- 云端地址不生效：看 `utils/al_config.py` 的 `WikiDataBaseUrl`、环境变量 `AZURLANEUID_WIKI_DATA_BASE_URL`、`wiki_sync.configured_base_url()`。
- 同步后查询仍是旧数据：看 `wiki_data.loaded_dir`、`release.json`、`wiki_render.clear_renderer_cache()` 是否执行。
- 数据包安装失败：看 `REQUIRED_FILES`、schema 支持集合、zip 内目录结构。
- renderer 加载失败：看数据包内 `renderer/preview_renderer.py`，以及 `template_staging/ams_profile/AMS_PROFILE_TEMPLATE_GUIDE.md`。
- 契约测试失败：看根目录 `tests/TEST_CONTRACT_ARCHITECTURE.md` 和 `tests/test_wiki_release_contract.py`，确认 fixture 是否仍符合上游 release 结构。

## 模型读取顺序

排查资源分发问题时建议读取：

1. `RESOURCE_SYNC_ARCHITECTURE.md`。
2. `__init__.py`，确认命令和启动钩子。
3. `../utils/wiki_sync.py`，确认下载、校验、安装。
4. `../utils/wiki_data.py`，确认读取目录和索引结构。
5. `../utils/wiki_render.py`，确认 renderer 与资源路径解析。
6. `../../tests/TEST_CONTRACT_ARCHITECTURE.md`，确认离线契约测试覆盖范围。

## 边界说明

本模块只负责插件侧同步与状态，不负责采集、清洗、构建 release。上游 `aluid_wiki_data` 改动时，插件本地是否要改，应根据 release manifest、zip 结构、索引字段、renderer 入口是否变化来判断。
