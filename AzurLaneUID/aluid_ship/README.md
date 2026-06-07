# aluid_ship 模块说明

舰船模块负责舰船查询、旧接口数据解析、舰船卡片渲染和本地资源缓存。

## 模型读取入口

- `__init__.py`：舰船命令注册。
- `get_ship.py`：查询流程，优先共享 Wiki HTML 渲染，失败后走旧接口兜底。
- `ship_data_parser.py`：旧接口舰船数据解析和头像/卡片资源处理。
- `draw_ship_info.py`：旧兜底舰船卡片渲染。

## 维护边界

- 新 Wiki 数据包展示优先通过 `utils/wiki_render.py`。
- 旧接口解析和图片绘制保持分离。
- 静态贴图资源放在 `texture2d/`，运行时缓存放到 `data/AzurLaneUID/`。

