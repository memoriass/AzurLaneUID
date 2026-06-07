# aluid_augment 模块说明

特殊兵装模块负责兵装查询、兜底数据读取和兵装信息图片渲染。

## 模型读取入口

- `__init__.py`：兵装命令注册。
- `get_augment.py`：查询流程，优先 Wiki 数据包，失败后使用本地兜底数据。
- `draw_augment_info.py`：本地兜底卡片渲染。
- `data/`：内置兜底兵装数据分片。

## 维护边界

- 新数据优先进入 `aluid_wiki_data`，本地数据只作为兜底。
- 查询入口不要直接读取具体分片文件，统一通过 `utils/json_loader.py`。
- 渲染样式调整集中在 `draw_augment_info.py`。

