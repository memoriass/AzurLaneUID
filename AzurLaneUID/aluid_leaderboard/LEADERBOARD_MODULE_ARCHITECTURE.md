# aluid_leaderboard 井号榜模块架构说明

`aluid_leaderboard/` 负责查询碧蓝航线 Wiki 上的井号榜、推荐榜和打捞表图片。它当前是相对独立的功能模块，不依赖 `aluid_wiki_data` 数据包。

## 命令入口

- 服务名：`SV("碧蓝井号榜查询")`
- `al井号榜`、`al排行榜`、`al榜单`：显示可用榜单列表。
- `al井号榜 <榜单名称>`：查询指定榜单。
- `al井号<类型>榜`：通过别名快速查询，例如 `al井号萌新榜`。
- 入口文件：`__init__.py`

## 文件职责

- `__init__.py`：命令注册、用户输入解析、别名入口分发。入口层只调用 `config.py` 和 `service.py`，不直接处理页面解析、下载和缓存。
- `config.py`：榜单 URL 配置、别名映射、别名解析、榜单列表格式化。
- `service.py`：榜单查询编排和消息发送。它调用下载层拿到本地图片路径，再通过 `MessageSegment.image()` 发送。
- `downloader.py`：榜单图片下载流程。它根据标准榜单名读取 `RANKING_CONFIG`，优先使用新鲜缓存，必要时解析 Wiki 页面并下载图片，失败时回退旧缓存。
- `parser.py`：Wiki 页面图片链接解析。它负责候选图片 URL 试探、HTML 图片 URL 正则提取和相对地址归一化。
- `cache.py`：缓存文件路径、24 小时 TTL 判断、过期缓存回退、缓存写入。
- `data/AzurLaneUID/leaderboard_cache/`：运行时图片缓存目录，由 `utils/resource_path.py` 的 `LEADERBOARD_CACHE_PATH` 管理。
- `LEADERBOARD_MODULE_ARCHITECTURE.md`：本文件。

## 查询调用链

1. 命令入口解析用户输入。
2. `resolve_alias(query)` 把别名转换为标准榜单名称。
3. `service.query_ranking()` 记录查询并调用 `downloader.download_ranking_image()`。
4. `downloader.download_ranking_image()` 根据 `RANKING_CONFIG` 获取 Wiki 页面 URL。
5. `cache.get_fresh_cache()` 检查 24 小时内的新鲜缓存，命中则直接返回。
6. 缓存缺失或过期时，`parser.get_image_from_wiki_page()` 解析榜单图片链接。
7. 图片下载成功后，`cache.write_cache()` 写入 `data/AzurLaneUID/leaderboard_cache/<榜单名称>.png`。
8. 下载或解析失败时，`cache.get_stale_cache()` 尝试返回旧缓存。
9. `service.query_ranking()` 将本地图片发送给用户，完全失败时发送错误提示。

## 关联模块

- `config.py`：所有榜单名称、URL 和别名入口。
- `cache.py`：统一依赖 `utils.resource_path.LEADERBOARD_CACHE_PATH`，避免运行时修改插件包目录。
- `parser.py`：维护 BWiki 图片地址模式和 HTML 解析规则。
- `downloader.py`：串联配置、缓存、解析、下载，是外部网络失败回退策略的主要维护点。
- `service.py`：只关心查询结果和 Bot 发送，不维护 URL 或缓存细节。
- `aiohttp`：异步访问 Wiki 页面和图片。
- `gsuid_core.segment.MessageSegment`：发送本地缓存图片。
- `gsuid_core.logger`：记录下载和解析状态。

## 常见维护入口

- 新增榜单：在 `RANKING_CONFIG` 增加标准名称和 URL，再按需加入 `ALIAS_MAPPING`。
- 别名不生效：看 `resolve_alias()` 的直接匹配、别名匹配和模糊匹配顺序。
- 图片解析失败：先看 `parser.py` 的 `candidate_image_urls()` 和 `IMAGE_PATTERNS`，再确认 BWiki 页面结构是否变化。
- 图片下载失败：看 `downloader.py` 的 HTTP 状态日志和旧缓存回退日志。
- 缓存异常：先看 `cache.py` 的缓存文件名和 TTL 判断，再看 `utils/resource_path.py` 的 `LEADERBOARD_CACHE_PATH` 是否可写。
- 发送失败：看 `service.py` 是否拿到了存在的本地图片路径，再检查 `MessageSegment.image()` 调用。

## 模型读取顺序

1. `LEADERBOARD_MODULE_ARCHITECTURE.md`。
2. `config.py`。
3. `__init__.py` 的命令入口。
4. `service.py` 的查询编排。
5. `downloader.py` 的下载和回退流程。
6. `parser.py` 的页面解析规则。
7. `cache.py` 的缓存策略。

## 维护边界

- 榜单配置只放在 `config.py`。
- 命令入口不应维护大量 URL 常量。
- `__init__.py` 不应直接引入 `aiohttp`、`Path`、`MessageSegment` 或缓存路径。
- 页面解析规则只放在 `parser.py`。
- 下载重试、旧缓存回退和 HTTP 请求策略只放在 `downloader.py`。
- Bot 发送逻辑只放在 `service.py`。
- 缓存文件不应提交到仓库。
- 缓存路径统一从 `utils/resource_path.py` 引入，不要在模块内拼 `Path(__file__).parent / "cache"`。
- 后续如果接入云端数据包，应优先新增共享读取层，不要让本模块直接依赖上游构建目录。
