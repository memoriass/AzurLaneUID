# utils/map 目录说明

此目录提供 ID/名称映射、关卡集合查询和本地兜底规则。

## 模型读取入口

- `data_path.py`：兼容旧路径常量，路径可指向单文件或同名分片目录。
- `stage_map.py`：关卡 ID/名称查询、章节筛选、统计等集合接口。
- `stage_info_rules.py`：关卡详情兜底规则。
- `equipment_map.py`、`ship_map.py`、`augment_map.py`：各实体映射读取。
- `data/`：内置映射数据分片。

## 维护边界

- 数据表只放在 `data/`。
- 规则函数放在独立 `*_rules.py`，不要继续堆进映射读取文件。
- 查询模块通过公开函数读取映射，不直接打开 JSON 分片。

