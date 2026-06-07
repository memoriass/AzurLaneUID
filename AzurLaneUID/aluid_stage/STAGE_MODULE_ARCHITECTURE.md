# aluid_stage 关卡模块架构说明

`aluid_stage/` 负责关卡和地图查询。它当前有一个正式命令入口 `__init__.py`，以及一个历史辅助查询文件 `get_stage.py`。维护时应以 `__init__.py` 的实现为准。

## 命令入口

- 服务名：`SV("碧蓝航线地图查询")`
- 前缀触发：`al地图 <关卡>`、`al关卡 <关卡>`
- 正则触发：`al1-1`、`al1-1H`、`al101` 这类短关卡查询。
- 正式入口文件：`__init__.py`

入口内部调用 `_send_stage()`，先转换别名，再尝试共享 Wiki HTML 渲染，最后查找本地关卡图片。

## 文件职责

- `__init__.py`：正式命令入口，包含 `find_stage_image()`、`send_stage_info()`、`quick_stage_query()` 和 `_send_stage()`。
- `get_stage.py`：历史辅助查询文件，保留 `get_stage_img()`、`get_chapter_img()`、`init_image_system()` 等函数。当前不是主要命令入口。
- `rename_stage_images.py`：关卡图片重命名辅助脚本，用于将本地图片整理成可被查询命中的名称。
- `stage_command.py`：历史命令结构残留，后续整理时应确认是否仍被加载；当前维护优先级低于 `__init__.py`。
- `REFACTOR_SUMMARY.md`：此前拆分和优化摘要。
- `STAGE_MODULE_ARCHITECTURE.md`：本文件。

## 查询调用链

1. `__init__.py` 捕获 `地图`、`关卡` 或正则短命令。
2. `_send_stage(stage_name)` 调用 `convert_alias(stage_name, "stage")`。
3. `render_wiki_record_image("stages", converted_name)` 尝试共享模板渲染。
4. 渲染成功则直接发送图片。
5. 渲染失败时，在 `data/AzurLaneUID/stage_maps` 内查找本地图片。
6. 查找顺序包括原名、大小写变体、文件名包含匹配。
7. 找到后调用 `convert_img(img_path)` 发送。

## 关联模块

- `utils/alias/stage_alias/`：关卡别名分片。
- `utils/map/stage_map.py`：关卡 ID/名称双向映射和章节统计。
- `utils/map/stage_info_rules.py`：关卡本地详情兜底规则。
- `utils/map/data/stage_map/`：关卡 ID 映射分片。
- `utils/resource_path.py`：提供 `STAGE_MAPS_PATH`。
- `utils/wiki_render.py`：共享模板渲染关卡面板。

## 常见维护入口

- `al1-1` 无响应：看 `__init__.py` 的 `on_regex` 和 `ev.command` 解析。
- 关卡别名不生效：看 `utils/alias/name_convert.py` 的 `alias_to_stage_name()` 和 `stage_alias` 分片。
- 关卡 ID 转名称不对：看 `utils/map/stage_map.py` 和 `stage_map` 分片。
- 本地图片找不到：看 `STAGE_MAPS_PATH` 目录和 `rename_stage_images.py`。
- 关卡详情字段不准：优先改云端数据包；本地规则在 `utils/map/stage_info_rules.py`。

## 模型读取顺序

1. `STAGE_MODULE_ARCHITECTURE.md`。
2. `__init__.py`，确认正式命令入口。
3. `../utils/alias/name_convert.py`。
4. `../utils/map/MAP_ARCHITECTURE_GUIDE.md`、`../utils/map/stage_map.py`、`../utils/map/stage_info_rules.py`。
5. 本地图片问题再读 `rename_stage_images.py` 和历史 `get_stage.py`。

## 维护边界

- 当前正式入口是 `__init__.py`，不要优先修改历史 `stage_command.py`。
- 新关卡数据优先进入云端数据包或映射分片，图片只作为兜底资源。
- 关卡本地规则是兜底估算，不应覆盖真实 Wiki 数据。
