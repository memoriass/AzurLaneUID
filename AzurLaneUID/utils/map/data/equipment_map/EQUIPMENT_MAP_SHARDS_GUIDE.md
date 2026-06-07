# equipment_map 装备映射分片说明

`equipment_map/` 保存装备 ID 到装备名称的内置映射分片，替代旧 `equipment_map.json`。

## 分片格式

当前分片使用简单 JSON object：

```json
{
  "20001": "装备名称"
}
```

`utils/map/equipment_map.py` 同时兼容两类结构：

- 简单 `id -> name`。
- 旧复杂结构：`name_to_id`、`id_to_name`、`info`。

当前分片目录采用简单结构，读取后会自动生成反向 `name_to_id`。

## 关联模块

- `../../equipment_map.py`：装备映射专用读取函数。
- `../../../al_map.py`：统一旧兼容 ID/名称查询接口。
- `../../../alias/equipment_alias/`：装备别名分片。
- `../../../../aluid_equipment/`：装备查询业务模块。

## 维护规则

- key 使用字符串形式装备 ID。
- value 使用标准装备名称。
- 不要把别名放进这里，别名属于 `utils/alias/equipment_alias/`。
- 不要把装备详情字段放进这里，详情应来自云端数据包或旧解析器。
- 新增分片时保持 `part_XXX.json` 递增。

## 常见问题

- `equipment_name_to_id()` 返回空：检查分片中是否有标准名称，或名称是否先被别名层正确转换。
- `equipment_id_to_name()` 返回空：检查 ID 是否作为字符串 key 存在。
- 修改分片后运行中不生效：调用 `reload_equipment_map()` 或重启插件进程。
