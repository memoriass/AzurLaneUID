# AzurLaneUID 项目审查与优化路线

本文档用于后续维护、发布准备和模型接手时快速判断方向。它不是模块 API 文档，具体目录职责仍以各模块的 `*_ARCHITECTURE.md` 和 `*_GUIDE.md` 为准。

审查基准：

- 分支：`main`
- 基准提交：`0095990 docs: add project optimization roadmap`
- 本轮优化前归档：`archive/pre-roadmap-optimization-20260608`
- 审查日期：2026-06-08
- 当前阶段：dev 阶段，已完成结构清理和基础静态检查，尚未达到完整发布状态。

## 快速结论

当前项目已经从“原型堆叠”进入“可继续模块化优化”的状态。大文件拆分、语义化文档、ruff 清理、死代码删除已经完成，后续模型可以按文档分层读取。

但项目还不能直接认定为发布就绪。依赖声明和主要运行时写包目录问题已经完成第一轮治理，剩余阻塞集中在真实 gsuid-core 环境的端到端烟测、云端数据包契约缺少固定测试样例、发布产物筛选策略，以及部分功能仍依赖旧 Wiki API 或本地兜底。

优先级判断：

- P0：发布前必须处理，否则部署或分发会出问题。
- P1：会影响稳定性、维护效率或用户体验，应在首个可发布版本前尽量完成。
- P2：能力增强项，可在基础发布跑通后逐步推进。

## 当前可用基础

工程基础已经具备：

- 插件采用 gsuid-core 嵌套插件入口，顶层 `AzurLaneUID/__init__.py` 负责插件注册。
- 查询模块已按 `aluid_ship`、`aluid_equipment`、`aluid_augment`、`aluid_stage`、`aluid_resource`、`aluid_uid`、`aluid_announcement`、`aluid_help`、`aluid_leaderboard` 拆分。
- 数据分发方向已对齐 XWUID-like 机制：插件侧通过 `utils/wiki_sync.py` 同步云端 `aluid_wiki_data` release，`utils/wiki_data.py` 读取本地数据包，`utils/wiki_render.py` 调用共享 renderer。
- 大 JSON 已拆为分片目录，并由 `utils/json_loader.py` 兼容旧 `*.json` 路径。
- 所有原通用 `README.md` 已改为语义化说明文档。
- 最近一次检查已通过 `ruff check .`、`ruff format --check .`、`python -m compileall -q AzurLaneUID`。
- 当前没有超过 800 行的代码、数据或文档文件。生成态预览 HTML/PNG 已从仓库移除，避免模型误读大文件。

## P0 发布前必须优化

### 1. 补齐依赖声明

状态：已完成第一轮修正。

`pyproject.toml` 已声明当前代码实际直接导入的第三方依赖：

- `aiofiles`：`utils/download.py`、`aluid_help/get_help.py`
- `msgspec`：`aluid_help/get_help.py`
- `beautifulsoup4`：`aluid_announcement/sources/wiki_source.py`

后续建议：

- 如果计划独立于 gsuid_core 发布，应明确 `gsuid_core` 的安装方式或版本约束。
- `aluid_wiki_data` 仅用于开发预览脚本，不应进入运行时依赖。
- 后续发布前可跑一次干净虚拟环境安装，确认 `pyproject.toml` 没有漏项。

### 2. 运行时文件不能继续写入插件包目录

状态：已完成第一轮修正。

运行时路径已经迁移到 `data/AzurLaneUID/`，由 `utils/resource_path.py` 统一管理：

- `announcement/announcement_config.json`：公告运行配置。
- `announcement/cache/`：公告图片和数据缓存。
- `leaderboard_cache/`：井号榜图片缓存。

本轮已经移除已跟踪的运行时或历史产物：

- `aluid_announcement/config/announcement_config.json`
- `aluid_leaderboard/cache/井号打捞表.png`
- `AzurLaneUID/courgette.log`
- `guide1.png`

`.gitignore` 已补充 cache、log、pytest/ruff 缓存和旧包内运行时路径。后续新增运行时文件时，应先接入 `resource_path.py`，再确认不会进入版本库。

### 3. 增加真实环境烟测

当前静态检查通过，但还缺少真实 gsuid-core 环境端到端验证。

建议建立最小烟测清单：

- 插件加载：确认 `Plugins(name="AzurLaneUID")` 只注册一次。
- 帮助图：`al帮助`
- 数据状态：`al数据状态`
- 同步数据：`al同步数据 <manifest 或 release URL>`
- 查询链路：`al舰船 企业`、`al装备 <装备名>`、`al兵装 <兵装名>`、`al地图 1-1`
- 异常路径：无数据包、数据包损坏、renderer 缺失、资源图片缺失。

### 4. 固化云端数据包契约测试

插件侧支持 schema major 1 和 2，但缺少固定 fixture 验证。

建议提供一份小型 release fixture：

- `manifest.json`
- `wiki_data.zip`
- `ships.json`、`equipments.json`、`augments.json`、`stages.json`
- `aliases.json`
- 每类至少 1 条 detail JSON
- 至少 1 个 renderer 和 1 个本地资源路径

测试应覆盖：

- manifest URL、zip URL、目录 URL 三类输入。
- sha256 校验。
- zip slip 防护。
- detail path 越界拦截。
- renderer 缺失时回退到本地模板快照。

### 5. 发布产物需要排除开发快照和运行缓存

状态：已部分处理。

运行缓存、日志、根目录历史图片和生成态模板预览 HTML/PNG 已经清理。模板快照目录保留生成脚本、模板源码、CSS 和小型 HTML 结构参考。

建议：

- 正式保留：插件图标、帮助图必要纹理、模板快照源码。
- dev-only 但保留源码：`make_perseus_ams_profile_preview.py` 和上游开发脚本。
- 删除或忽略：运行时 cache、log、临时截图、生成的 preview HTML/PNG。
- 发布打包前应增加一次 `git ls-files` 白名单或黑名单检查，确认 dev-only 脚本是否进入正式包。

## P1 欠优化模块

### 舰船与装备模块

现状：

- 主链路是别名转换、共享 Wiki HTML 渲染、旧 Wiki API 图片兜底。
- 已删除未接入的大型旧解析/绘图文件。

欠优化：

- 共享 renderer 失败时，旧 API 兜底只能提供较弱图片路径能力。
- 缺少“未安装数据包、数据包无记录、renderer 失败、远程下载失败”的分层错误提示。
- 没有离线 fixture 测试。

建议：

- 将 `get_ship.py` 和 `get_equipment.py` 的返回失败原因结构化，例如 `not_found`、`renderer_error`、`download_error`。
- 首发版本优先保证云端数据包路径稳定，不急于恢复本地绘图兜底。
- 如果后续恢复本地绘图，必须拆成小文件并纳入测试，不要恢复旧大文件。

### 特殊兵装模块

现状：

- 共享 renderer 优先，本地 `special_augments/` 分片兜底。
- `draw_augment_info.py` 仍是较大的绘图文件，约 368 行。
- 文件内仍有 TODO，说明部分 API 数据解析未完全落地。

欠优化：

- 本地兜底数据与云端数据包可能逐步重复。
- 绘图函数职责偏多，包含背景、图标、布局、字段处理。
- 缺少对云端记录和本地记录字段差异的对照测试。

建议：

- 明确本地兵装分片的生命周期：只作为临时兜底，正式数据以云端为准。
- 将绘图文件继续拆为 layout、assets、text、render 四类小模块。
- 为 1 个云端记录和 1 个本地分片记录建立输出 smoke。

### 关卡模块

现状：

- 正式入口只保留 `aluid_stage/__init__.py`。
- 旧 `get_stage.py`、`stage_command.py` 已删除。
- 支持共享 renderer，失败后查本地地图图片。

欠优化：

- 本地关卡详情规则仍是估算性质，不应作为正式数据。
- 本地图片资源缺口会导致关卡查询体验不稳定。
- `rename_stage_images.py` 仍是手动脚本，没有纳入标准工具入口。

建议：

- 关卡详情完全交给云端数据包。
- 本地图片只作为资源兜底，发布时明确资源包下载方式。
- 如果保留重命名脚本，应改为清晰的开发工具命令，并避免写示例文件到运行目录。

### 资源同步模块

现状：

- 同步、校验、安全解压、安装、renderer cache 清理已具备。
- 支持环境变量和配置 URL。

欠优化：

- 缺少 release fixture 测试。
- 同步失败只返回用户消息，缺少细分错误码。
- 自动同步是后台任务，用户侧不容易观察进度。

建议：

- 为 `wiki_sync.py` 增加离线单元测试。
- 同步结果增加稳定字段：`code`、`updated`、`version`、`schema`、`reason`。
- 启动自动同步建议记录本地 release 版本和远端版本。

### 公告模块

现状：

- 支持 Wiki、微博、Bilibili 多来源。
- 卡片渲染独立在 `announcement_card.py`。
- 配置和 cache 已迁移到 `data/AzurLaneUID/announcement/`。

欠优化：

- 多来源抓取依赖网页/API 结构，稳定性弱。
- `except Exception` 较多，异常分类不足。
- 公告标准数据模型没有显式 dataclass 或 TypedDict。

建议：

- 定义 `AnnouncementRecord` 结构，来源层统一输出。
- 每个来源保留 1 份 HTML/JSON fixture，避免页面变化时难以回归。

### 井号榜模块

现状：

- 支持榜单别名、页面解析、图片缓存。
- cache 已迁移到 `data/AzurLaneUID/leaderboard_cache`。

欠优化：

- 图片 URL 推断和页面正则较脆弱。
- 榜单配置仍是硬编码。

建议：

- 榜单配置可以后续进入云端数据包或独立 JSON。
- 将页面解析和缓存下载拆到单独文件，入口文件只保留命令注册。

### 帮助模块

现状：

- 能注册 gsuid-core 帮助系统，帮助内容来自 `help.json`。

欠优化：

- 帮助内容需要跟实际命令同步复核。
- 插件能力变动后没有自动检查 `help.json` 是否过时。

建议：

- 发布前逐条核对 `help.json` 与实际 `SV` 命令。
- 后续可以加入简单脚本扫描命令入口并生成检查报告。

### utils 共享层

现状：

- 同步、读取、渲染、别名、映射、旧 API、下载等能力集中在 `utils/`。

欠优化：

- `al_map.py`、`map/*_map.py` 与 `wiki_data.py` 存在旧兼容和新数据包双轨。
- 部分 map 文件仍使用 `print()` 或宽泛异常。
- 别名和映射数据在 import 时加载，缺少统一 reload 管理。

建议：

- 明确 `wiki_data.py` 为正式数据入口，`al_map.py` 和内置 map 只保留兜底。
- 将 `print()` 迁移到 `gsuid_core.logger`。
- 增加 `reload_static_data()` 之类的统一刷新入口。

## P2 能力不足

### UID 查询边界已明确

状态：已按纯查询边界落地。

UID 当前只作为公开档案查询参数，不涉及绑定、解绑、个人账号数据、隐私设置或权限控制。模块已独立放在 `aluid_uid/`，避免混入 Wiki 图鉴查询模块。

当前能力：

- `alUID <UID>`、`al档案 <UID>`：查询公开 UID 档案。
- `al刷新UID <UID>`：跳过缓存刷新公开档案。
- `UidProfileBaseUrl`：捕捉器公开档案接口配置。
- `data/AzurLaneUID/uid_profiles/cache/`：公开档案缓存。
- `data/AzurLaneUID/uid_profiles/sources/<UID>.json`：本地公开档案输入。

后续建议：

- 与捕捉器固定公开 UID 档案 JSON 契约。
- 为 `aluid_uid/profile.py` 增加 fixture 测试。
- 不要新增绑定/解绑/隐私权限逻辑，除非产品边界重新变更为个人账号能力。

### 发布流水线不足

当前没有看到 CI、自动 ruff、自动 compileall、数据包 fixture 测试、发布打包检查。

建议：

- 增加 GitHub Actions 或本地发布脚本。
- 最小检查：ruff、compileall、分片加载、包构建、fixture 同步。
- 每次 release 记录插件版本、支持的数据包 schema、上游数据版本。

### 可观测性不足

用户出现查询失败时，当前多数模块只返回“未找到”或通用错误。

建议：

- 对用户返回短消息，对日志记录完整原因。
- 增加 `al诊断` 或 `al数据状态` 扩展，输出数据包版本、renderer 来源、配置 URL、最近同步结果。

### 测试覆盖不足

当前只有人工 smoke，缺少可重复测试。

建议优先补这些低成本测试：

- `json_loader` 分片合并。
- `wiki_data` alias 和 detail path 安全。
- `wiki_sync` release URL 解析。
- `name_convert` 常用别名。
- `get_ship/get_equipment/get_augment/get_stage` 的无数据包分支。

## 推荐推进路线

### 第一阶段：发布卫生

目标：让插件能干净安装、干净启动、没有包内运行时写入。

任务：

- 已完成：补齐 `pyproject.toml` 依赖。
- 已完成：清理已跟踪 cache/log/历史图片产物。
- 已完成：扩展 `.gitignore`。
- 已完成：迁移公告配置、公告缓存和榜单缓存到 `data/AzurLaneUID`。
- 跑一次真实 gsuid-core 插件加载 smoke。

### 第二阶段：数据包契约

目标：确保 aluid wiki 分发变更不会破坏插件。

任务：

- 建立最小 release fixture。
- 为 `wiki_sync.py`、`wiki_data.py`、`wiki_render.py` 写离线测试。
- 固化 schema version、renderer 入口、assets 路径规范。
- 在文档中明确上游变更时插件侧需要跟进的字段。

### 第三阶段：业务模块稳定性

目标：四个主要查询模块能稳定返回结果，并能解释失败原因。

任务：

- 舰船、装备、兵装、关卡查询增加失败原因结构。
- 兵装绘图继续拆分。
- 关卡详情从云端数据包获得，不依赖估算规则。
- 帮助文档和实际命令同步。

### 第四阶段：公开 UID 查询稳定化

目标：让 AzurLaneUID 的 UID 查询稳定可用，明确消费捕捉器公开数据，不引入个人绑定体系。

任务：

- 已完成：新增 `aluid_uid/UID_QUERY_MODULE_ARCHITECTURE.md`。
- 已完成：明确公开 UID 档案来源、缓存位置和刷新策略。
- 已完成：实现 `UID <UID>`、`档案 <UID>`、`刷新UID <UID>`。
- 待完成：与捕捉器固定公开档案 API 或数据包 schema。

## 后续模型读取建议

如果后续模型要继续优化，建议按这个顺序读取：

1. `PROJECT_USAGE_GUIDE.md`
2. `PROJECT_REVIEW_AND_OPTIMIZATION_ROADMAP.md`
3. `AzurLaneUID/PLUGIN_ARCHITECTURE_GUIDE.md`
4. `AzurLaneUID/utils/UTILS_ARCHITECTURE_GUIDE.md`
5. 当前要优化模块的 `*_MODULE_ARCHITECTURE.md`
6. 相关源码文件

不要一开始全量读取所有 JSON 分片。只有排查具体实体数据时，再进入对应 `*_SHARDS_GUIDE.md` 和 `part_XXX.json`。

## 不建议继续做的事

- 不要恢复已删除的旧舰船/装备大型解析绘图文件。
- 不要把上游 `aluid_wiki_data` 的采集清洗逻辑塞回插件。
- 不要把运行时 cache、log、同步产物提交进仓库。
- 不要重新引入通用 `README.md` 作为模块说明。
- 不要绕过 `utils/json_loader.py` 直接读取具体分片。

## 下一步推荐任务清单

最建议下一轮直接处理：

1. 建立最小 release fixture，用来测试 `wiki_sync`、`wiki_data`、`wiki_render`。
2. 在真实 gsuid-core 环境跑一轮命令 smoke，记录结果到发布检查文档。
3. 将井号榜页面解析、下载和缓存从 `__init__.py` 拆到独立文件。
4. 定义公告 `AnnouncementRecord`，并为 Wiki、微博、Bilibili 来源补 fixture。
5. 增加发布打包检查，明确 dev-only 模板预览脚本是否进入正式包。
