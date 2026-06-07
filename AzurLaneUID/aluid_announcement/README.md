# aluid_announcement 模块说明

公告模块负责从碧蓝航线相关公开来源拉取新闻和公告，并渲染为列表或详情卡片。

## 模型读取入口

- `__init__.py`：公告命令注册，包含 `公告`、`新闻` 等入口。
- `announcement_card.py`：公告列表/详情图片渲染。
- `sources/`：不同公告来源的抓取适配层。
- `config.py`：公告来源和缓存配置。

## 维护边界

- 新增公告来源时放到 `sources/`，不要直接塞进命令入口。
- 卡片样式和排版集中在 `announcement_card.py`。
- 来源开关、超时、缓存策略集中在 `config.py`。

