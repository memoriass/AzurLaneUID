# utils/alias 别名转换架构说明

`utils/alias/` 负责把用户输入的舰船、装备、特殊兵装、关卡别名转换为标准名称。它是所有查询模块进入数据层前的第一道标准化入口。

## 读前结论

别名转换优先使用插件内置别名分片，同时会尝试读取云端 `aluid_wiki_data` 数据包中的 `aliases.json`。因此查不到名称时，要同时检查本地分片和云端数据包，而不是只看一个来源。

## 文件职责

- `__init__.py`：导出 `convert_alias()` 等公共接口。
- `name_convert.py`：别名转换主逻辑。负责清理括号、处理特殊版本、处理装备/兵装等级、查内置别名、查云端 aliases。
- `ship_alias.json`：舰船别名，当前体量仍可接受，暂保留单文件。
- `equipment_alias/`：装备别名分片目录。
- `augment_alias/`：特殊兵装别名分片目录。
- `stage_alias/`：关卡别名分片目录。
- `ALIAS_ARCHITECTURE_GUIDE.md`：本文件。

## 转换流程

1. 业务模块调用 `convert_alias(name, item_type)`。
2. `name_convert.py` 根据 `item_type` 分发到舰船、装备、兵装或关卡转换函数。
3. `_clean_name()` 去除中英文括号。
4. 舰船会处理 `改`、`誓约`、`换装`、`μ`、`META` 等特殊版本。
5. 装备会剥离 `T0/T1/T2/T3` 等等级写法。
6. 兵装会把等级转换为本地兜底使用的 `#T*` 形式。
7. 关卡会先尝试数字 ID 到关卡名的映射。
8. `_find_alias_match()` 查内置别名。
9. `_find_wiki_data_alias()` 查云端数据包 `aliases.json`。

## 数据结构

内置别名通常使用：

```json
{
  "正式名称": ["别名1", "别名2"]
}
```

云端 `aliases.json` 支持两类结构：

- 分实体嵌套结构：`{"ships": {"enterprise": "企业"}}`
- 扁平规划结构：`{"enterprise": {"entity": "ships", "name": "企业"}}`

具体兼容逻辑在 `utils/wiki_data.py` 的 `_lookup_alias()`。

## 关联模块

- `aluid_ship/get_ship.py`：舰船查询前调用。
- `aluid_equipment/get_equipment.py`：装备查询前调用。
- `aluid_augment/get_augment.py`：兵装查询前调用。
- `aluid_stage/__init__.py`：关卡查询前调用。
- `utils/map/stage_map.py`：关卡数字 ID 转名称。
- `utils/json_loader.py`：加载被拆分的别名分片。
- `utils/wiki_data.py`：读取云端 aliases。

## 常见维护入口

- 某个别名不生效：先定位实体类型，再检查对应分片和云端 aliases。
- 用户输入带等级后匹配错：看装备或兵装的等级处理逻辑。
- 关卡数字 ID 无法转换：看 `utils/map/data/stage_map/` 和 `stage_map.py`。
- 分片重复导致覆盖：`json_loader.load_json_dict()` 后读分片会覆盖前读同名 key，需清理重复正式名称。

## 模型读取顺序

1. `ALIAS_ARCHITECTURE_GUIDE.md`。
2. `name_convert.py`。
3. 对应实体的 `*_ALIAS_SHARDS_GUIDE.md`。
4. `../wiki_data.py` 的 `_lookup_alias()`。
5. 关卡问题再读 `../map/stage_map.py`。

## 维护边界

- 别名目录只做名称标准化，不做网络查询和图片渲染。
- 大别名表必须分片，不要恢复成单个大 JSON。
- 正式数据优先由云端数据包承载，本地分片作为补充和兜底。
