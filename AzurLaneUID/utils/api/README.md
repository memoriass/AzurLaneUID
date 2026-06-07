# utils/api 目录说明

此目录封装旧版外部 API 请求和接口常量。

## 模型读取入口

- `api.py`：旧 API URL、接口常量和基础封装。
- `request.py`：`BaseALApi` 请求类，优先本地 Wiki 数据包，失败后回落外部 API。

## 维护边界

- 新数据查询优先走 `utils/wiki_data.py`。
- 外部 HTTP 请求必须异步执行。
- 不在 API 层做图片渲染，渲染交给各业务模块或 `utils/wiki_render.py`。

