# aluid_leaderboard 井号榜模块架构说明

`aluid_leaderboard/` 负责查询碧蓝航线 Wiki 上的井号榜、推荐榜和打捞表图片。它当前是相对独立的功能模块，不依赖 `aluid_wiki_data` 数据包。

## 命令入口

- 服务名：`SV("碧蓝井号榜查询")`
- `al井号榜`、`al排行榜`、`al榜单`：显示可用榜单列表。
- `al井号榜 <榜单名称>`：查询指定榜单。
- `al井号<类型>榜`：通过别名快速查询，例如 `al井号萌新榜`。
- 入口文件：`__init__.py`

## 文件职责

- `__init__.py`：命令注册、榜单图片解析、下载、缓存、发送。
- `config.py`：榜单 URL 配置、别名映射、别名解析、榜单列表格式化。
- `data/AzurLaneUID/leaderboard_cache/`：运行时图片缓存目录，由 `utils/resource_path.py` 的 `LEADERBOARD_CACHE_PATH` 管理。
- `LEADERBOARD_MODULE_ARCHITECTURE.md`：本文件。

## 查询调用链

1. 命令入口解析用户输入。
2. `resolve_alias(query)` 把别名转换为标准榜单名称。
3. `query_ranking()` 先检查本地缓存，缓存 24 小时内直接发送。
4. 缓存缺失或过期时调用 `download_ranking_image()`。
5. `download_ranking_image()` 根据 `RANKING_CONFIG` 获取页面 URL，再调用 `get_image_from_wiki_page()` 解析图片链接。
6. 下载成功后写入 `data/AzurLaneUID/leaderboard_cache/<榜单名称>.png` 并发送。
7. 下载失败但存在旧缓存时，发送旧缓存。

## 关联模块

- `config.py`：所有榜单名称、URL 和别名入口。
- `aiohttp`：异步访问 Wiki 页面和图片。
- `gsuid_core.segment.MessageSegment`：发送本地缓存图片。
- `gsuid_core.logger`：记录下载和解析状态。

## 常见维护入口

- 新增榜单：在 `RANKING_CONFIG` 增加标准名称和 URL，再按需加入 `ALIAS_MAPPING`。
- 别名不生效：看 `resolve_alias()` 的直接匹配、别名匹配和模糊匹配顺序。
- 图片解析失败：看 `get_image_from_wiki_page()` 的 URL 模式和页面正则。
- 缓存异常：先看 `utils/resource_path.py` 的 `LEADERBOARD_CACHE_PATH`，再看运行目录是否可写。

## 模型读取顺序

1. `LEADERBOARD_MODULE_ARCHITECTURE.md`。
2. `config.py`。
3. `__init__.py` 的命令入口。
4. `get_image_from_wiki_page()`、`download_ranking_image()`、`query_ranking()`。

## 维护边界

- 榜单配置只放在 `config.py`。
- 命令入口不应维护大量 URL 常量。
- 缓存文件不应提交到仓库。
- 缓存路径统一从 `utils/resource_path.py` 引入，不要在模块内拼 `Path(__file__).parent / "cache"`。
- 后续如果接入云端数据包，应优先新增共享读取层，不要让本模块直接依赖上游构建目录。
