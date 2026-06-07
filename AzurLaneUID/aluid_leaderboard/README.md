# aluid_leaderboard 模块说明

井号榜模块负责榜单别名解析、榜单数据获取和查询展示。

## 模型读取入口

- `__init__.py`：榜单命令注册和查询流程。
- `config.py`：榜单配置、别名映射和数据获取辅助。
- `cache/`：榜单缓存目录，不作为模型主要阅读入口。

## 维护边界

- 查询命令和消息拼装在 `__init__.py`。
- 榜单来源、别名和缓存策略在 `config.py`。
- 后续如果榜单逻辑继续增长，应拆出 `fetcher.py`、`renderer.py`、`resolver.py`。

