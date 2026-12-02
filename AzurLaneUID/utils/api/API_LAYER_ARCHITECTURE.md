# utils/api 旧 API 兜底层架构说明

`utils/api/` 封装旧 Wiki API 和远程页面请求能力。它不是当前推荐的主数据来源，主要用于共享 Wiki 数据包或 HTML renderer 不可用时兜底。

## 文件职责

- `api.py`：Wiki 基础 URL、OpenSearch API、页面解析 API、图片 API、分类 API 和超时常量。
- `request.py`：异步请求类 `BaseALApi`，负责请求 Wiki API、读取本地数据包结果、解析图片 URL，并提供兼容旧调用的搜索接口。
- `__init__.py`：导出 `SOME_URL`、`get_ship_data()`、`get_equipment_data()`、`get_augment_data()` 等公共接口。
- `API_LAYER_ARCHITECTURE.md`：本文件。

## 当前优先级

业务模块的优先级应是：

1. `utils/wiki_data.py` 从本地数据包取记录。
2. `utils/wiki_render.py` 用共享模板渲染。
3. 本目录旧 API 兜底。
4. 本地旧 JSON 或图片兜底。

`request.py` 内部的 `get_wiki_ship_index()`、`get_wiki_equipment_index()`、`get_wiki_augment_index()` 也会先调用 `wiki_data.to_api_result()`，再访问远程 Wiki API。

## 错误与连接生命周期

- OpenSearch 明确返回空列表，或页面明确返回 `missingtitle` 时，索引接口返回 `-1`。
- HTTP 非 200、连接失败、超时、无效 JSON、接口错误和结构不符抛出 `WikiSourceError`。
  舰船与装备图片入口将其文字返回用户，不把来源故障显示为“未找到”。错误消息不包含请求 URL。
- 图片 URL 必须来自 Wiki 图片接口；页面无图时返回空路径，不拼造图片地址。
- 本地数据包结果先经过类型校验；命中本地数据时不请求远端。
- 客户端按需创建一个共享 `aiohttp.ClientSession`。`close_api()` 注册到 Core 的
  `on_core_shutdown`，关闭会话；重复关闭不报错。

## 关联模块

- `aluid_ship/get_ship.py`：共享渲染失败后调用 `get_ship_data()`。
- `aluid_equipment/get_equipment.py`：共享渲染失败后调用 `get_equipment_data()`。
- `utils/wiki_data.py`：提供本地数据包到旧 API 返回格式的转换。
- `utils/download.py`：旧 API 返回图片路径后负责下载。

## 常见维护入口

- 远程 API 超时：看 `REQUEST_TIMEOUT` 和 `BaseALApi._get_session()`。
- 搜索结果不准：看 OpenSearch 返回处理和第一个结果选择策略。
- 图片 URL 为空：看 `_get_page_images()`、页面 images 字段和 `_get_image_url()`。
- 本地数据包明明有数据但旧 API 仍请求远程：看 `wiki_data.to_api_result()` 和数据包索引。

## 模型读取顺序

1. `API_LAYER_ARCHITECTURE.md`。
2. `__init__.py`，确认对外函数。
3. `api.py`，确认 URL 常量。
4. `request.py`，确认请求和兜底流程。
5. 需要关联主链路时再读 `../wiki_data.py`。

## 维护边界

- 不要把新数据契约优先接在旧 API 层，优先改 `wiki_data` 和 `wiki_render`。
- 旧 API 异常不应影响共享数据包路径。
- 新增网络请求时保留明确超时和日志，避免命令长时间挂起。
