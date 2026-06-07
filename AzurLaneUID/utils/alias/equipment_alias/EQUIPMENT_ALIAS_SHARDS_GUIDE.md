# equipment_alias 装备别名分片说明

`equipment_alias/` 保存装备正式名称与别名列表。它替代旧的单文件 `equipment_alias.json`，用于降低单文件体量，方便模型按分片读取。

## 分片格式

```json
{
  "正式装备名称": ["别名1", "别名2"]
}
```

加载方式由 `utils/json_loader.load_json_dict()` 处理。多个分片会按文件名排序合并；重复 key 会被后续分片覆盖。

## 转换特点

装备别名转换会先处理等级写法，例如 `T0`、`T1`、`T2`、`T3` 或数字简写，再查分片。因此维护别名时不必为所有等级写法重复添加条目，除非该装备名称本身依赖等级区分。

## 维护规则

- 保持正式装备名称唯一。
- 常用简称、繁简差异、玩家口语放入 value 列表。
- 不要把装备 ID 映射放进这里，ID 映射属于 `utils/map/data/equipment_map/`。
- 分片变长时新增下一分片，不要恢复大文件。

## 关联模块

- `../name_convert.py`：装备别名转换。
- `../../../aluid_equipment/get_equipment.py`：查询前调用转换结果。
- `../../map/data/equipment_map/`：装备 ID/名称映射分片。
- `../../wiki_data.py`：云端 aliases 兜底。

## 模型读取顺序

先读本文件，再用搜索定位正式装备名称所在分片，最后读 `../name_convert.py` 的 `alias_to_equipment_name()`。
