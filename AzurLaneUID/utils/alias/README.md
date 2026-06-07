# alias 目录说明

此目录保存插件内置别名数据和别名转换入口。

## 结构

- `name_convert.py`：统一别名转换逻辑，业务模块通过 `utils.alias` 调用。
- `ship_alias.json`、`equipment_alias.json`、`augment_alias.json`：体量较小的单文件别名表。
- `stage_alias/`：关卡别名表分片目录，替代旧的 `stage_alias.json` 大文件。

## 加载规则

别名读取通过 `utils/json_loader.py` 完成。同名 `.json` 文件不存在时，会自动读取去掉后缀后的目录并按文件名合并分片。

