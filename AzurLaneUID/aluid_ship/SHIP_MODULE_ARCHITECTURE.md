# aluid_ship 舰船模块架构说明

`aluid_ship/` 负责舰船查询命令。该模块是业务查询模块的标准样板之一：入口注册命令，查询层做别名转换，优先使用本地 Wiki 数据包共享模板渲染，失败后走旧图鉴图片兜底。

## 命令入口

- 服务名：`SV("AL舰船")`
- 触发方式：`al舰船 <舰船名称>`，也受顶层插件前缀约束。
- 入口文件：`__init__.py`
- 主要处理函数：`send_al_ship_pic()`

入口函数只做三件事：读取 `ev.text`、调用 `get_ship_img()`、根据是否返回图片决定发送图片或错误提示。后续不要把数据读取或渲染逻辑堆进入口文件。

## 文件职责

- `__init__.py`：注册舰船查询命令。
- `get_ship.py`：查询编排层。负责别名转换、共享 Wiki HTML 渲染、旧 API 查询、旧图片下载和图片转换。
- `ship_data_parser.py`：旧数据结构解析器，服务于非共享数据包路径。
- `draw_ship_info.py`：本地绘制兜底，负责把解析后的舰船字段绘制成图片。
- `SHIP_MODULE_ARCHITECTURE.md`：本文件。

## 查询调用链

1. `__init__.py` 捕获 `舰船` 前缀命令。
2. `get_ship_img(name)` 调用 `utils.alias.convert_alias(name, "ship")`。
3. `utils.wiki_render.render_wiki_record_image("ships", name)` 尝试从本地数据包渲染完整面板。
4. 如果渲染成功，直接返回图片 bytes。
5. 如果共享渲染失败，调用 `utils.api.get_ship_data(name)` 进入旧 API/本地索引兜底。
6. 旧结果返回后使用 `utils.download.download_file()` 下载图片到 `data/AzurLaneUID/ship`。
7. 使用 `gsuid_core.utils.image.convert.convert_img()` 转成 bot 可发送 bytes。

## 关联模块

- `utils/alias/name_convert.py`：舰船别名、改造、誓约、换装、META 等名称转换。
- `utils/wiki_data.py`：从云端数据包读取舰船索引、detail JSON 和别名。
- `utils/wiki_render.py`：加载上游 renderer 或本地快照 renderer。
- `utils/api/request.py`：共享渲染不可用时的旧 Wiki API 兜底。
- `utils/resource_path.py`：提供 `SHIP_PATH` 图片缓存路径。
- `aluid_resource/`：负责把上游 `aluid_wiki_data` 安装到本地。

## 常见维护入口

- 查不到某艘舰船：先看数据包 `aliases.json` 和 `ships.json`，再看 `utils/alias/ship_alias.json`。
- 名称命中了但图片错误：看数据包 detail JSON 的 `assets` 字段和 `utils/wiki_render._resolve_asset_url()`。
- 共享渲染失败后仍有旧图：看 `utils/api/request.py` 的 `get_wiki_ship_index()`。
- 旧图下载失败：看 `utils/download.py`、远程 URL、`SHIP_PATH` 权限。

## 模型读取顺序

1. `SHIP_MODULE_ARCHITECTURE.md`。
2. `__init__.py`，确认命令入口。
3. `get_ship.py`，确认查询编排。
4. `../utils/wiki_render.py` 和 `../utils/wiki_data.py`。
5. 需要处理旧兜底时再读 `ship_data_parser.py`、`draw_ship_info.py`、`../utils/api/request.py`。

## 维护边界

- 入口文件保持轻量，不新增复杂业务逻辑。
- 新舰船数据优先进入上游 `aluid_wiki_data`，不要只改插件内兜底。
- 不要在本模块直接遍历数据包目录，统一通过 `wiki_data` 或 `wiki_render`。
