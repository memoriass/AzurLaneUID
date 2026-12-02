# aluid_augment 特殊兵装模块架构说明

`aluid_augment/` 负责特殊兵装查询。它与舰船、装备模块最大的区别是：共享 Wiki HTML 渲染失败后，会读取插件内置的特殊兵装 JSON 分片并本地绘制，而不是只下载旧图片。

## 命令入口

- 服务名：`SV("AL兵装")`
- 触发方式：`al兵装 <兵装名称>`
- 入口文件：`__init__.py`
- 主要处理函数：`send_al_augment_pic()`

入口保持轻量，只调用 `get_augment_img()` 并根据返回值发送图片或未找到提示。

## 文件职责

- `__init__.py`：注册兵装查询命令。
- `get_augment.py`：查询编排层。负责别名转换、共享渲染、本地分片读取、兵装匹配和图标路径查询。
- `draw_augment_info.py`：本地兵装卡片绘制。优先读取传入的图标，再读取原有本地图标目录。
- `data/`：内置兵装兜底数据目录。
- `data/special_augments/`：从旧大 JSON 拆出的特殊兵装分片。
- `AUGMENT_MODULE_ARCHITECTURE.md`：本文件。

## 查询调用链

1. `__init__.py` 捕获 `兵装` 前缀命令。
2. `get_augment_img(name)` 调用 `convert_alias(name, "augment")`。
3. `render_wiki_record_image("augments", name)` 尝试共享模板渲染。
4. 渲染失败时，`load_local_augment_data()` 通过 `utils/json_loader.load_json_list()` 读取 `data/special_augments/` 分片。
5. `find_augment_by_name()` 做本地包含匹配。
6. `parse_local_augment_data()` 提取属性、兵装效果、技能强化。
7. `get_augment_img()` 从当前 Wiki 快照查找同名兵装图标；名称不一致时不采用模糊匹配结果。
8. `draw_augment_info()` 使用图标路径绘制本地兜底图；图标读取失败时沿用本地目录。

## 关联模块

- `utils/alias/augment_alias/`：兵装别名分片目录。
- `utils/map/data/augment_map.json`：体量较小的兵装 ID/名称映射。
- `utils/wiki_data.py`：云端兵装索引、detail JSON 和别名。
- `utils/wiki_render.py`：共享模板渲染。
- `utils/json_loader.py`：让旧 `special_augments.json` 路径自动映射到 `special_augments/` 分片目录。

## 常见维护入口

- 兵装名称无法匹配：先看云端 aliases，再看 `utils/alias/augment_alias/`。
- 共享模板无图但本地兜底有图：看云端数据包是否缺 detail 或 renderer 字段。
- 本地兜底字段显示异常：看 `parse_local_augment_data()` 和对应分片字段结构。
- 分片过大：继续按 `part_XXX.json` 拆分，并更新 `SPECIAL_AUGMENT_SHARDS_GUIDE.md`。

## 模型读取顺序

1. `AUGMENT_MODULE_ARCHITECTURE.md`。
2. `__init__.py` 和 `get_augment.py`。
3. `data/AUGMENT_DATA_ARCHITECTURE.md` 与 `data/special_augments/SPECIAL_AUGMENT_SHARDS_GUIDE.md`。
4. `../utils/wiki_render.py` 和 `../utils/wiki_data.py`。
5. 绘图问题再读 `draw_augment_info.py`。

## 维护边界

- 上游数据包是正式数据来源，本地分片只是兜底。
- 不要在分片读取处写死具体 `part_XXX.json`，必须通过 `json_loader.py`。
- 不要让绘图文件负责数据查找，绘图只消费整理后的字段。
