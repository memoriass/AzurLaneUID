# stage_alias 关卡别名分片说明

`stage_alias/` 保存关卡名称与别名列表。它替代旧的单文件 `stage_alias.json`，用于支持 `al地图`、`al关卡` 和短关卡查询的名称标准化。

## 分片格式

```json
{
  "1-1": ["1图1", "第一章第一关"]
}
```

key 是标准关卡名，value 是用户可能输入的别名列表。

## 转换流程

关卡转换函数 `alias_to_stage_name()` 的顺序是：

1. 清理括号。
2. 尝试通过 `utils/map/stage_map.py` 把数字 ID 转成关卡名。
3. 检查输入是否已经是标准关卡名。
4. 遍历分片查别名。
5. 尝试云端数据包 aliases。

## 维护规则

- 同一个标准关卡只放在一个分片。
- 关卡 ID 到标准名的映射不要放在这里，应放在 `utils/map/data/stage_map/`。
- 活动图、主线图、困难图的命名要与云端数据包保持一致。
- 常用短写优先补进云端 aliases，本地分片作为兜底。

## 关联模块

- `../name_convert.py`：关卡别名转换。
- `../../map/stage_map.py`：关卡 ID/名称映射。
- `../../../aluid_stage/__init__.py`：关卡查询入口。
- `../../wiki_data.py`：云端 aliases 兜底。

## 模型读取顺序

1. `STAGE_ALIAS_SHARDS_GUIDE.md`。
2. `../name_convert.py` 的 `alias_to_stage_name()`。
3. `../../map/stage_map.py`。
4. 目标关卡所在 `part_XXX.json`。
