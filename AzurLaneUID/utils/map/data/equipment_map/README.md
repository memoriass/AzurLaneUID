# equipment_map 分片说明

此目录保存装备 ID 到装备名称的映射分片。

## 数据格式

每个分片都是一个 JSON object：

```json
{
  "20001": "100/150号航空燃油#T0"
}
```

## 维护规则

- 按 ID 升序维护分片，避免同一个 ID 出现在多个文件。
- 单个分片保持在 800 行以内。
- 查询模块通过 `utils/map/equipment_map.py` 或 `utils/al_map.py` 读取，不直接依赖具体分片名。

