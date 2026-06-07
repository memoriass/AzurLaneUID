# aluid_stage 模块说明

关卡模块负责地图/关卡查询，优先使用 Wiki 数据包 HTML 渲染，失败后回落到本地关卡图片。

## 模型读取入口

- `__init__.py`：关卡命令注册和发送流程。
- `get_stage.py`：旧版关卡图片查找辅助。
- `rename_stage_images.py`：本地关卡图片重命名工具。
- `REFACTOR_SUMMARY.md`：历史重构记录。

## 维护边界

- 关卡 ID/名称映射在 `utils/map/data/stage_map/`。
- 关卡别名在 `utils/alias/stage_alias/`。
- 查询命令不直接打开数据分片，通过 `utils.alias` 和 `utils.map` 间接读取。

