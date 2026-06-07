# augment_alias 兵装别名分片说明

`augment_alias/` 保存特殊兵装名称到别名列表的内置分片。它替代旧的单文件 `augment_alias.json`。

## 分片格式

每个分片都是 JSON object：

```json
{
  "正式兵装名称": ["别名1", "别名2"]
}
```

`utils/alias/name_convert.py` 仍传入旧路径 `augment_alias.json`，`utils/json_loader.py` 会自动读取同名目录 `augment_alias/`。

## 字段用途

- key：特殊兵装正式名称，最终会传给云端数据包查询或本地兵装兜底查询。
- value：用户可能输入的别名列表。

兵装等级写法会先在 `alias_to_augment_name()` 中处理，再进入分片匹配。

## 维护规则

- 文件命名使用 `part_001.json`、`part_002.json`。
- 同一个正式名称只放在一个分片。
- 新增别名时优先追加到已有正式名称，不要新建重复 key。
- 如果上游 `aliases.json` 已覆盖常用别名，本地分片可只保留兜底和高频简称。

## 关联模块

- `../name_convert.py`：读取和匹配兵装别名。
- `../../../aluid_augment/get_augment.py`：消费转换后的兵装名称。
- `../../../aluid_augment/data/special_augments/`：兵装详情兜底数据，和别名分片不是同一类数据。
