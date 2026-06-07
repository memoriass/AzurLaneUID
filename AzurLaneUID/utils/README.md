# utils 目录说明

`utils` 是 AzurLaneUID 的共享基础设施目录，业务命令模块应优先复用这里的能力。

## 模型读取入口

- `resource_path.py`：运行时数据、资源和 Wiki 数据包路径常量。
- `al_config.py`：插件配置项。
- `wiki_data.py`：本地 Wiki 数据包读取、索引、别名解析。
- `wiki_sync.py`：云端 release 同步、校验和安装。
- `wiki_render.py`：共享 renderer 动态加载和本地资源路径适配。
- `json_loader.py`：单 JSON 文件和分片目录的统一加载器。
- `alias/`：内置别名与别名转换。
- `map/`：ID/名称映射和关卡兜底信息规则。
- `api/`：旧接口请求层。

## 维护边界

- 新增共享能力放在 `utils`，命令模块只编排调用。
- 运行时文件写入 `data/AzurLaneUID/`。
- 内置大数据表需要使用分片目录，保持单文件便于模型读取。

