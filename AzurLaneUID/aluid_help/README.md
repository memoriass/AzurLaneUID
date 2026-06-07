# aluid_help 模块说明

帮助模块负责注册插件帮助入口，并生成 GsCore 新帮助图片。

## 模型读取入口

- `__init__.py`：帮助命令和 `register_help` 注册。
- `get_help.py`：读取 `help.json` 并调用 GsCore 帮助渲染。
- `help.json`：帮助菜单数据。

## 维护边界

- 新命令上线后同步更新 `help.json`。
- 帮助图标和底图资源分别放在 `icon_path/`、`texture2d/`。
- 不在帮助模块写业务查询逻辑。

