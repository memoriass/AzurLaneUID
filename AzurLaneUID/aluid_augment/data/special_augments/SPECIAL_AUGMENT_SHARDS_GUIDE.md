# special_augments 特殊兵装分片说明

`special_augments/` 是内置特殊兵装兜底数据分片目录。它替代了旧的大文件 `special_augments.json`。

## 分片格式

每个分片是一个 JSON object，保留顶层 key `special_augments`：

```json
{
  "special_augments": [
    {
      "name": "示例兵装",
      "stats": {},
      "augment_effect": {},
      "skill_enhancement": {}
    }
  ]
}
```

`utils/json_loader.load_json_list(path, key="special_augments")` 会按 `part_XXX.json` 文件名排序读取，并拼接每个分片中的 `special_augments` 列表。

## 字段用途

- `name`：兵装名称，`find_augment_by_name()` 用它做包含匹配。
- `stats`：属性字典，`parse_local_augment_data()` 只读取前两个属性并映射为初始、强化、改造值。
- `augment_effect.effect_name`：兵装效果标题。
- `augment_effect.effect_description`：兵装效果描述。
- `skill_enhancement.character_name`：关联角色名。
- `skill_enhancement.skill_name`：被强化技能名。
- `skill_enhancement.skill_description`：技能强化描述。

## 维护规则

- 文件命名使用 `part_001.json`、`part_002.json` 递增。
- 新增兵装时追加到最后一个分片；如果分片明显变长，新增下一分片。
- 不要跨多个分片重复同一个兵装名称。
- 保持 UTF-8 JSON，提交前确认能被 `json_loader` 正常读取。
- 正式数据变更优先同步到上游 `aluid_wiki_data`，这里只做兜底。

## 关联模块

- `../../get_augment.py`：读取、匹配和解析这些分片。
- `../../draw_augment_info.py`：消费解析后的字段并绘图。
- `../../../utils/json_loader.py`：统一读取分片。
- `../../../utils/alias/augment_alias/`：兵装别名分片，不要和详情分片混淆。

## 模型读取顺序

如果只排查某个兵装兜底数据，先读本文件，再用搜索定位兵装名称所在 `part_XXX.json`，最后读 `get_augment.py` 的解析函数。
