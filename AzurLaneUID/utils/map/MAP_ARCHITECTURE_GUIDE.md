# utils/map 映射层架构说明

`utils/map/` 负责 ID 与名称映射、关卡详情兜底规则和映射数据读取。它服务于别名转换、关卡查询、旧兼容接口和部分开发脚本。

## 读前结论

映射层的正式大数据入口应通过 `utils/json_loader.py` 读取分片目录。当前 `al_map.py` 是统一旧兼容接口，`stage_map.py` 是关卡专用规则入口，`ship_map.py`、`equipment_map.py`、`augment_map.py` 是实体专用接口。

## 文件职责

- `__init__.py`：统一导出 ID/名称映射、搜索、别名转换和关卡查询函数。
- `data_path.py`：保留旧路径常量。路径仍写成 `*.json`，由 `json_loader.py` 自动解析到同名分片目录。
- `stage_map.py`：关卡 ID/名称双向映射、章节筛选、关卡搜索、统计、详情组装。
- `stage_info_rules.py`：关卡本地详情兜底规则，从 `stage_map.py` 中拆出，避免关卡映射文件继续膨胀。
- `equipment_map.py`：装备名称/ID/信息映射，支持旧结构和简单 ID->名称结构。
- `ship_map.py`：舰船名称/ID/信息映射，已对齐分片加载器。
- `augment_map.py`：特殊兵装名称/ID/分类/等级映射；当前数据较小，仍读取单文件 `augment_map.json`。
- `alias_map.py`：历史适配层，将别名转换能力暴露到 map 架构下。
- `data/`：映射数据分片与小型单文件数据。
- `MAP_ARCHITECTURE_GUIDE.md`：本文件。

## 与别名层的关系

别名层解决“用户输入是什么名称”的问题，映射层解决“标准名称对应哪个 ID”或“ID 对应哪个标准名称”的问题。

典型关系：

- `utils/alias/name_convert.py` 的关卡转换会调用 `stage_id_to_name()`。
- `utils/al_map.py` 会读取 `map/data` 下的四类映射，提供 `name_to_id()`、`id_to_name()`。
- 业务模块通常先走别名层，只有需要 ID 或本地规则时才进入 map 层。

## 数据读取方式

对于已拆分的大映射表，调用方仍可传旧文件路径，例如：

```python
DATA / "ship_map.json"
```

如果该文件不存在，`json_loader.py` 会自动查找同名目录：

```text
ship_map/
  part_001.json
  part_002.json
```

这样可以兼容旧调用方，同时保持数据分片可读。

## 常见维护入口

- ID 查名称错误：先定位实体类型，再看对应 `data/*_map/` 分片。
- 名称查 ID 错误：看 `al_map.py` 或专用 map 文件是否构建了反向映射。
- 关卡详情不准：看 `stage_info_rules.py`，但真实数据优先从云端数据包修。
- `utils.map.alias_map` 导入失败：应检查它是否仍引用旧路径；当前已改为 `utils.alias.name_convert`。

## 模型读取顺序

1. `MAP_ARCHITECTURE_GUIDE.md`。
2. `data/MAP_DATA_SHARDS_ARCHITECTURE.md`。
3. `data_path.py` 和 `../json_loader.py`。
4. 目标实体的 `*_map.py`。
5. 目标实体的 `*_MAP_SHARDS_GUIDE.md`。
6. 关卡详情问题再读 `stage_info_rules.py`。

## 维护边界

- 映射层不做网络请求。
- 真实 Wiki detail 数据优先由 `utils/wiki_data.py` 管理。
- 大映射数据必须留在 `data/` 分片目录，逻辑函数不要内联大型表。
- 新增映射文件时同步新增语义化文档，不使用通用 `README.md`。
