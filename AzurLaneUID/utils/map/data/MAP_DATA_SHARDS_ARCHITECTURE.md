# utils/map/data 映射数据分片架构说明

`utils/map/data/` 保存插件内置 ID/名称映射数据。这里的数据主要服务旧兼容接口、别名辅助和本地兜底，不是云端 Wiki 数据包的正式 detail 数据。

## 目录职责

- `ship_map/`：舰船 ID 到名称映射分片，替代旧 `ship_map.json`。
- `equipment_map/`：装备 ID 到名称映射分片，替代旧 `equipment_map.json`。
- `stage_map/`：关卡 ID 到名称映射分片，替代旧 `stage_map.json`。
- `augment_map.json`：特殊兵装映射，当前体量较小，暂保留单文件。
- `MAP_DATA_SHARDS_ARCHITECTURE.md`：本文件。

## 分片读取规则

映射读取统一依赖 `utils/json_loader.py`：

- 如果旧 `*.json` 文件存在，读取单文件。
- 如果旧 `*.json` 文件不存在，查找同名目录。
- 目录内按文件名排序读取 `*.json`。
- object 类型分片会依次 `update()` 合并。
- 重复 key 会以后读分片为准。

## 数据与云端包的边界

本目录数据是插件内置兜底。云端 `aluid_wiki_data` 安装后，查询详情、图片资源、完整字段应优先来自 `data/AzurLaneUID/wiki_data`。不要把上游 detail JSON 复制进这里。

## 维护规则

- 大映射表使用 `part_XXX.json` 分片。
- 分片内保持 key 排序，便于 review。
- 不同实体不要混放。
- 如果字段从简单 `id -> name` 升级为复杂结构，需要同步修改对应 map 读取函数和本文件。
- 删除旧单文件后，必须确认调用方使用 `json_loader.py` 或兼容同名目录。

## 模型读取顺序

1. `MAP_DATA_SHARDS_ARCHITECTURE.md`。
2. 具体实体分片指南。
3. 具体实体的 map 读取文件。
4. `../data_path.py` 和 `../../json_loader.py`。
