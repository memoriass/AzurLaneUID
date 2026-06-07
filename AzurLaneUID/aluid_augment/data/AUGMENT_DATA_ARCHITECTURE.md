# aluid_augment/data 兵装本地数据架构说明

`aluid_augment/data/` 保存特殊兵装模块的内置兜底数据。正式数据优先来自云端 `aluid_wiki_data`，这里的数据用于共享 renderer 不可用或数据包未安装时仍能返回基础兵装卡片。

## 目录职责

- `special_augments/`：特殊兵装详情分片目录，由旧 `special_augments.json` 拆分而来。
- `AUGMENT_DATA_ARCHITECTURE.md`：本文件。

## 数据读取方式

`aluid_augment/get_augment.py` 中仍传入旧路径：

```python
Path(__file__).parent / "data" / "special_augments.json"
```

但 `utils/json_loader.py` 会在该文件不存在时自动寻找同名目录 `special_augments/`，并按文件名排序拼接所有分片。因此业务代码不需要知道具体分片数量。

## 与上游数据包的关系

上游数据包提供更完整、更新的兵装索引、detail JSON、别名和资源。内置数据只应作为兜底：

- 云端数据缺失时可以短期补本地分片。
- 发现正式数据错误时应优先修 `aluid_wiki_data`。
- 本地分片字段结构不要和上游 detail JSON 混用，避免两套数据契约互相污染。

## 模型读取顺序

1. `AUGMENT_DATA_ARCHITECTURE.md`。
2. `special_augments/SPECIAL_AUGMENT_SHARDS_GUIDE.md`。
3. `../get_augment.py` 的 `load_local_augment_data()` 和 `parse_local_augment_data()`。
4. `../draw_augment_info.py`。

## 维护边界

- 不要恢复单个大 `special_augments.json`。
- 新增分片时保持 `part_XXX.json` 命名。
- 单个分片过长时继续拆分，优先保证模型能一次读取。
