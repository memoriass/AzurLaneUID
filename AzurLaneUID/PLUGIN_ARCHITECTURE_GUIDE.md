# AzurLaneUID 插件总架构说明

本文档说明 `AzurLaneUID/` Python 包的整体结构。后续维护时建议先读本文件，再进入具体 `aluid_*` 模块或 `utils/`。

## 读前结论

插件采用 gsuid-core 嵌套插件模式：`AzurLaneUID/__init__.py` 只负责插件元信息和前缀注册，各业务目录通过各自的 `SV` 实例注册命令。查询类模块当前统一遵循“别名转换 -> 云端 Wiki 数据包渲染 -> 本地或旧 API 兜底”的调用顺序。

云端数据分发由 `aluid_wiki_data` 负责构建，插件本地只安装和读取 release 产物。不要把云端采集、清洗、构建逻辑塞回插件目录。

## 顶层文件职责

- `__init__.py`：注册 `Plugins(name="AzurLaneUID")`，定义强制前缀 `al`、`AL`、`碧蓝`、`蔚蓝`、`azur`，并声明插件版本、作者和描述。
- `__full__.py`：当前只保留占位，不承担加载逻辑。
- `version.py`：插件版本常量。
- `PLUGIN_ARCHITECTURE_GUIDE.md`：本文件，给维护人员和模型提供全局结构索引。

## 目录职责

- `aluid_ship/`：舰船查询命令、旧图鉴图片下载兜底、舰船信息绘制兜底。
- `aluid_equipment/`：装备查询命令、旧图鉴图片下载兜底、装备解析和绘制兜底。
- `aluid_augment/`：特殊兵装查询命令、本地兵装数据兜底、兵装信息绘制。
- `aluid_stage/`：关卡/地图查询命令、本地关卡地图图片兜底、关卡图片重命名辅助。
- `aluid_resource/`：Wiki 数据包状态、同步、重载、启动自动同步，以及共享模板快照。
- `aluid_uid/`：公开 UID 档案查询。UID 只作为查询参数，不做绑定、解绑、隐私或个人数据归属。
- `aluid_announcement/`：公告、新闻查询与多来源抓取。
- `aluid_help/`：帮助图生成和 gsuid-core 帮助注册。
- `aluid_leaderboard/`：井号榜图片查询、缓存和别名配置。
- `utils/`：路径、配置、云端数据包读取、同步、渲染、别名、映射、旧 API、下载和错误回复等共享能力。

## 核心调用链

查询舰船、装备、兵装、关卡时，主链路如下：

1. gsuid-core 根据插件前缀和 `SV` 装饰器匹配命令。
2. 业务入口读取 `Event.text` 或 `Event.command`。
3. `utils.alias.convert_alias()` 把用户输入转换为标准名称。
4. `utils.wiki_render.render_wiki_record_image()` 尝试从本地 Wiki 数据包读取记录并用共享 HTML 模板渲染图片。
5. 如果共享渲染不可用，业务模块进入旧兜底路径，例如旧 API 查询、下载图片、本地 JSON 绘制或本地地图图片。
6. 结果以 `bytes` 或 `MessageSegment.image` 发送给 bot。

资源同步链路如下：

1. 用户执行 `al同步数据`，或启动时触发 `AutoSyncWikiData`。
2. `aluid_resource/__init__.py` 调用 `utils.wiki_sync.sync_wiki_data_package()`。
3. `wiki_sync` 下载 release manifest 和 zip 包，校验 sha256 和 schema，安全解压。
4. 数据包安装到 `data/AzurLaneUID/wiki_data`。
5. `utils.wiki_data.wiki_data.reload(force=True)` 重建索引缓存。
6. `utils.wiki_render.clear_renderer_cache()` 清理旧 renderer，下一次查询重新加载新模板。

公开 UID 档案查询链路如下：

1. 用户执行 `alUID <UID>` 或 `al档案 <UID>`。
2. `aluid_uid/__init__.py` 解析 4-12 位数字 UID。
3. `aluid_uid/profile.py` 优先读本地缓存，刷新时读取捕捉器公开档案接口或本地源文件。
4. `aluid_uid/store.py` 过滤敏感字段后缓存到 `data/AzurLaneUID/uid_profiles/cache`。
5. 入口返回文本档案摘要。

## 数据包与插件边界

`aluid_wiki_data` 是上游捕捉器和分发项目，插件只消费它发布出的 release。插件侧期待的数据包包含：

- `manifest.json`
- `ships.json`
- `equipments.json`
- `augments.json`
- `stages.json`
- `aliases.json`
- detail JSON 目录
- renderer 文件和静态资源目录

如果上游 release 结构变更，应优先检查 `utils/wiki_sync.py` 的安装校验、`utils/wiki_data.py` 的索引读取、`utils/wiki_render.py` 的 renderer 加载和资源路径解析。

## 模型读取顺序

让大模型接手某个问题时，建议按问题类型读取：

- 云端同步失败：先读 `aluid_resource/RESOURCE_SYNC_ARCHITECTURE.md`，再读 `utils/wiki_sync.py`、`utils/wiki_data.py`。
- 查询命令没有响应：先读对应 `aluid_*/*_MODULE_ARCHITECTURE.md`，再读该目录 `__init__.py` 和 `get_*.py`。
- 名称无法匹配：先读 `utils/alias/ALIAS_ARCHITECTURE_GUIDE.md` 和对应分片指南，再读 `utils/alias/name_convert.py`。
- ID 或关卡映射错误：先读 `utils/map/MAP_ARCHITECTURE_GUIDE.md` 和 `utils/map/data/MAP_DATA_SHARDS_ARCHITECTURE.md`。
- 图片模板异常：先读 `aluid_resource/template_staging/ams_profile/AMS_PROFILE_TEMPLATE_GUIDE.md`，再读 `utils/wiki_render.py`。
- UID 档案查不到：先读 `aluid_uid/UID_QUERY_MODULE_ARCHITECTURE.md`，再看 `utils/al_config.py` 的 `UidProfileBaseUrl` 和 `data/AzurLaneUID/uid_profiles/sources`。

## 维护边界

- 不要在业务命令入口里直接读具体 JSON 分片，应通过 `utils/json_loader.py`、`utils/wiki_data.py` 或公开 map/alias 函数读取。
- 不要把运行时下载数据写进插件包目录，应写入 `data/AzurLaneUID` 下的路径常量。
- 不要在业务模块中复制 Wiki 数据包解析逻辑，统一放在 `utils/wiki_data.py`。
- 不要把云端采集逻辑放入插件。插件只做同步、校验、安装、读取和渲染。
- 不要给 UID 查询增加绑定、解绑或隐私设置。当前 UID 是公开查询参数，不是个人账号能力。
- 新增大 JSON 时优先使用分片目录，并同步新增 `*_SHARDS_GUIDE.md`。
