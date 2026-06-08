# AzurLaneUID 项目使用与维护导览

本文档是仓库根目录的入口说明，目标读者是后续维护人员和需要分段读取项目的大模型。这里不展开每个函数的实现细节，只说明项目边界、运行入口、数据分发链路和推荐阅读顺序。

## 项目定位

AzurLaneUID 是运行在 `gsuid_core` 下的碧蓝航线插件。插件目录本身是一个嵌套项目，实际 Python 包位于 `AzurLaneUID/`，业务命令按功能拆在 `aluid_*` 目录，共享能力放在 `utils/`。

当前 dev 阶段的主线结构已经向 XutheringWavesUID 的分发模式靠拢：插件本体只保留命令、渲染、缓存和本地兜底逻辑；大体量 Wiki 数据由云端 `aluid_wiki_data` 构建并发布，插件通过同步命令下载到 `data/AzurLaneUID/wiki_data` 后读取。

本轮发布卫生优化后，公告配置、公告缓存和井号榜图片缓存也已经迁移到 `data/AzurLaneUID/`，插件包目录不再承担这些运行时写入。

## 维护人员优先阅读顺序

1. `AzurLaneUID/PLUGIN_ARCHITECTURE_GUIDE.md`：先理解插件整体加载方式、命令注册和数据流。
2. `AzurLaneUID/utils/UTILS_ARCHITECTURE_GUIDE.md`：再理解配置、路径、数据同步、数据读取、渲染和旧 API 兜底。
3. `AzurLaneUID/aluid_resource/RESOURCE_SYNC_ARCHITECTURE.md`：如果问题与云端数据包、自动同步、release 格式有关，优先读这里。
4. `AzurLaneUID/aluid_uid/UID_QUERY_MODULE_ARCHITECTURE.md`：如果问题与公开 UID 档案查询有关，优先读这里。
5. 对应业务模块文档：舰船、装备、兵装、关卡、公告、帮助、井号榜各自都有 `*_MODULE_ARCHITECTURE.md`。
5. 对应数据分片文档：别名和映射数据都拆在 `utils/alias/`、`utils/map/data/` 下，先读目录架构文档，再读具体分片说明。

## 常用命令入口

- `al帮助`：显示插件帮助图。
- `al舰船 <名称>`：查询舰船信息。
- `al装备 <名称>`：查询装备信息。
- `al兵装 <名称>`：查询特殊兵装信息。
- `al地图 <关卡>` 或 `al关卡 <关卡>`：查询关卡信息。
- `alUID <UID>` 或 `al档案 <UID>`：按公开 UID 查询档案，不涉及绑定。
- `al刷新UID <UID>`：跳过缓存并刷新指定 UID 的公开档案。
- `al数据状态`、`alwiki状态`：查看本地 Wiki 数据包状态。
- `al同步数据 <URL>`：从捕捉器云端同步 `manifest.json` 和 `wiki_data.zip`。
- `al同步数据 <URL> force`：强制重新安装数据包。

## 关键配置

插件配置由 `AzurLaneUID/utils/al_config.py` 声明，运行时写入 `data/AzurLaneUID/config.json`。

- `WikiDataBaseUrl`：捕捉器云端 release 地址。可以填 `/api/releases/latest`、完整 `manifest.json`，也可以直接填 `wiki_data.zip`。
- `UidProfileBaseUrl`：捕捉器公开 UID 档案 JSON 地址。可以填包含 `{uid}` 的 URL，也可以填目录根地址。
- `AutoSyncWikiData`：启动时是否自动同步 Wiki 数据包。
- `UseWikiHtmlRender`：查询舰船、装备、兵装、关卡时是否优先使用云端数据包中的共享 HTML renderer。

开发调试时还可以用环境变量：

- `AZURLANEUID_WIKI_DATA_BASE_URL`：覆盖配置里的云端 release 地址。
- `AZURLANEUID_WIKI_DATA_DIR`：让读取层直接指向一个 release 结构的数据目录。

## 数据与资源写入位置

按照 gsuid-core 插件约束，运行时数据应写入 `data/AzurLaneUID/`，不要写回插件包目录。当前主要运行时目录由 `AzurLaneUID/utils/resource_path.py` 管理：

- `wiki_data/`：云端 `aluid_wiki_data` 安装后的本地数据包。
- `resource/`：数据包资源、图标、背景和渲染需要的静态资源。
- `ship/`、`equipment/`、`augment/`：旧查询路径下载后的图片缓存。
- `stage_maps/`：本地关卡地图图片。
- `announcement/announcement_config.json`：公告模块运行配置。
- `announcement/cache/`：公告模块图片和数据缓存。
- `leaderboard_cache/`：井号榜下载图片缓存。
- `uid_profiles/cache/`：公开 UID 档案查询缓存。
- `uid_profiles/sources/`：本地公开 UID 档案输入，文件名为 `<UID>.json`。

插件包内的 `aluid_announcement/config/` 只保留配置说明文档，不再保存运行时 JSON。

注意：UID 模块只做公开查询，不维护绑定关系，也不处理隐私/权限/个人账号数据。

## 文档命名规则

本项目不再使用大量通用 `README.md` 作为模块说明。每个说明文件按用途命名：

- `*_ARCHITECTURE.md`：解释模块结构、调用链、文件职责和维护边界。
- `*_GUIDE.md`：解释具体数据、模板、分片或操作方法。
- `*_SHARDS_GUIDE.md`：解释被拆分的大 JSON 分片目录。

后续新增目录时，请按同样规则放置说明文档。文档首要服务对象是维护人员和模型读取，不是对外宣传页。

## 本地校验建议

修改代码后至少运行：

```powershell
ruff check .
ruff format --check .
python -m compileall -q AzurLaneUID
git diff --check
```

修改文档或分片后建议额外检查：

```powershell
rg --files -g "*.md" AzurLaneUID
Get-ChildItem -Path AzurLaneUID -Recurse -File | Sort-Object Length -Descending | Select-Object -First 20
```

目标是让单个代码文件和单个数据分片保持可读，避免再次出现超过 800 行的大文件。
