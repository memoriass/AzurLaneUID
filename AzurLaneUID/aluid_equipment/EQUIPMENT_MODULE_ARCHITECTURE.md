# aluid_equipment 装备模块架构说明

`aluid_equipment/` 负责装备查询。结构与舰船模块保持一致，但旧兜底路径会额外使用装备解析器和装备图标绘制逻辑。

## 命令入口

- 服务名：`SV("AL装备")`
- 触发方式：`al装备 <装备名称>`
- 入口文件：`__init__.py`
- 主要处理函数：`send_al_equipment_pic()`

入口只负责事件接入和消息发送。查询、下载、解析、绘制都放在下游文件中。

## 文件职责

- `__init__.py`：注册装备查询命令。
- `get_equipment.py`：查询编排层。先转换别名，再尝试共享 Wiki HTML 渲染，最后使用旧 API 和图片下载兜底。
- `equipment_data_parser.py`：旧装备数据解析器，负责把旧 Wiki/API 字段整理成绘图可消费结构。
- `draw_equipment_info.py`：旧兜底装备卡片绘制。
- `EQUIPMENT_MODULE_ARCHITECTURE.md`：本文件。

## 查询调用链

1. `__init__.py` 捕获 `装备` 前缀命令。
2. `get_equipment_img(name)` 调用 `convert_alias(name, "equipment")`。
3. `render_wiki_record_image("equipments", name)` 尝试共享模板渲染。
4. 渲染成功则直接返回图片。
5. 渲染失败时调用 `get_equipment_data(name)`。
6. 旧接口返回图片路径后，下载到 `data/AzurLaneUID/equipment`。
7. `convert_img()` 转换后发送。

## 关联模块

- `utils/alias/equipment_alias/`：装备别名分片目录。
- `utils/map/data/equipment_map/`：装备 ID 与名称映射分片。
- `utils/wiki_data.py`：云端数据包中的装备索引和 detail 数据。
- `utils/wiki_render.py`：共享模板渲染。
- `utils/api/request.py`：旧 Wiki API 兜底。
- `utils/resource_path.py`：提供 `EQUIPMENT_PATH` 和数据包资源目录。

## 常见维护入口

- 装备别名无效：看 `utils/alias/equipment_alias/EQUIPMENT_ALIAS_SHARDS_GUIDE.md` 和 `name_convert.py`。
- 装备 ID 或名称错位：看 `utils/map/data/equipment_map/EQUIPMENT_MAP_SHARDS_GUIDE.md`。
- 装备面板字段缺失：先看云端 detail JSON，再看 renderer 的装备分支。
- 旧图标下载失败：看 `get_equipment.py` 的 URL 拼接和 `utils/download.py`。

## 模型读取顺序

1. `EQUIPMENT_MODULE_ARCHITECTURE.md`。
2. `__init__.py` 和 `get_equipment.py`。
3. `../utils/alias/name_convert.py`。
4. `../utils/wiki_data.py` 和 `../utils/wiki_render.py`。
5. 旧兜底问题再读 `equipment_data_parser.py`、`draw_equipment_info.py` 和 `../utils/api/request.py`。

## 维护边界

- 新装备数据优先进入云端数据包。
- 本地装备分片只作为内置兜底和开发辅助。
- 不要在绘图文件中新增网络请求；网络请求应停留在查询或共享 API 层。
