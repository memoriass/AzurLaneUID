# stage_map 关卡映射分片说明

`stage_map/` 保存关卡 ID 到标准关卡名称的内置映射分片，替代旧 `stage_map.json`。

## 分片格式

```json
{
  "101": "1-1"
}
```

key 是关卡 ID，value 是标准关卡名称。

## 关联模块

- `../../stage_map.py`：关卡 ID/名称双向映射、章节筛选、搜索和统计。
- `../../stage_info_rules.py`：根据标准关卡名构建本地详情兜底。
- `../../../alias/stage_alias/`：关卡别名分片。
- `../../../../aluid_stage/`：关卡查询业务模块。

## 维护规则

- 保持 ID 唯一。
- 标准关卡名要与云端数据包和本地图片命名尽量一致。
- 别名不要放进这里。
- 如果新增活动关卡，确认 `stage_alias` 是否也需要补常用名称。
- 修改后若运行进程已加载缓存，需要重启或清缓存。

## 常见问题

- 输入数字 ID 无法转关卡：看 `stage_map.py` 是否读取到分片。
- 关卡图找不到：映射名称和 `data/AzurLaneUID/stage_maps` 图片文件名可能不一致。
- 详情信息不准确：真实数据优先由云端包修，本地 `stage_info_rules.py` 只是估算兜底。

## 模型读取顺序

1. `STAGE_MAP_SHARDS_GUIDE.md`。
2. `../../stage_map.py`。
3. 目标 ID 所在 `part_XXX.json`。
4. 别名问题再读 `../../../alias/stage_alias/STAGE_ALIAS_SHARDS_GUIDE.md`。
