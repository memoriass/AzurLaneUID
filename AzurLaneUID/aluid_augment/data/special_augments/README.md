# special_augments 分片说明

此目录保存本地特殊兵装详情数据分片。

## 数据格式

每个分片保留原始顶层 key：

```json
{
  "special_augments": [
    {
      "name": "示例兵装"
    }
  ]
}
```

## 维护规则

- 新增兵装时追加到最后一个分片。
- 单个分片保持在 800 行以内；超过阈值时新建下一个 `part_XXX.json`。
- 业务代码通过 `aluid_augment/get_augment.py` 读取，不直接打开具体分片。

