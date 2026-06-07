# map/data 目录说明

此目录保存内置 ID 与名称映射数据。

## 结构

- `ship_map/`：舰船 ID 到名称映射分片目录，替代旧 `ship_map.json`。
- `augment_map.json`：兵装 ID 到名称映射，当前体量较小，保留单文件。
- `equipment_map/`：装备 ID 到名称映射分片目录，替代旧 `equipment_map.json`。
- `stage_map/`：关卡 ID 到名称映射分片目录，替代旧 `stage_map.json`。

## 加载规则

读取层统一使用 `utils/json_loader.py`。调用方仍可以传入旧的 `*.json` 路径，加载器会在单文件不存在时自动读取同名分片目录。

