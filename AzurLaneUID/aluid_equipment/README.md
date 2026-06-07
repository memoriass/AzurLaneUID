# aluid_equipment 模块说明

装备模块负责装备查询、装备数据解析、图标下载和装备信息卡片渲染。

## 模型读取入口

- `__init__.py`：装备命令注册。
- `get_equipment.py`：查询流程，优先共享 Wiki HTML 渲染，失败后走旧接口兜底。
- `equipment_data_parser.py`：旧接口装备数据解析和图标处理。
- `draw_equipment_info.py`：旧兜底卡片渲染。

## 维护边界

- 新展示能力优先接入 `utils/wiki_render.py`。
- 旧接口解析逻辑和图片绘制逻辑分开维护。
- 装备 ID/名称映射由 `utils/map/data/equipment_map/` 分片维护。

