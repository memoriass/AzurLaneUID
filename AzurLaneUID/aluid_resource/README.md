# aluid_resource 模块说明

`aluid_resource` 负责 AzurLaneUID 的运行时资源管理，不存放业务查询逻辑。

## 职责

- 注册资源状态、数据重载、Wiki 数据同步相关命令。
- 在 GsCore 启动时根据配置执行本地数据加载或云端同步。
- 管理 `aluid_wiki_data` release 包进入插件运行时后的入口行为。

## 边界

- 数据包读取逻辑放在 `../utils/wiki_data.py`。
- 数据包下载、校验、安装逻辑放在 `../utils/wiki_sync.py`。
- HTML 渲染器加载和截图前资源路径适配放在 `../utils/wiki_render.py`。
- `template_staging/` 只保存模板迁移快照，不应承载正式查询命令。

