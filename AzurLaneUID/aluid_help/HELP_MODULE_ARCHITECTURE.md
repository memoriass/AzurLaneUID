# aluid_help 帮助模块架构说明

`aluid_help/` 负责插件帮助图生成和 gsuid-core 帮助系统注册。它是展示型模块，不参与 Wiki 数据包同步和业务数据查询。

## 命令入口

- 服务名：`SV("AL帮助")`
- 命令：`al帮助`、`al碧蓝航线帮助`
- 入口文件：`__init__.py`

入口函数 `send_help_img()` 调用 `get_help()` 生成帮助图并发送。模块还通过 `register_help("AzurLaneUID", "al帮助", Image.open(ICON))` 注册到 gsuid-core 帮助系统。

## 文件职责

- `__init__.py`：命令注册、帮助系统注册。
- `get_help.py`：帮助图生成逻辑和图标路径常量。
- `help.json`：帮助内容数据源，通常包含命令名、说明、参数示例等。
- `HELP_MODULE_ARCHITECTURE.md`：本文件。

## 关联模块

- `gsuid_core.help.utils.register_help`：将插件帮助接入核心帮助列表。
- `gsuid_core.utils.image` 相关能力：帮助图生成时可能间接使用。
- 顶层插件前缀：帮助命令受 `AzurLaneUID/__init__.py` 注册的前缀影响。

## 常见维护入口

- 新增命令后帮助未更新：先改 `help.json`，再确认 `get_help.py` 是否按字段渲染。
- 帮助图图标缺失：看 `get_help.py` 的 `ICON` 路径。
- 帮助注册失败：看 `__init__.py` 中 `register_help()` 参数。

## 模型读取顺序

1. `HELP_MODULE_ARCHITECTURE.md`。
2. `help.json`。
3. `get_help.py`。
4. `__init__.py`。

## 维护边界

- 帮助模块只描述命令，不承载业务逻辑。
- 新命令的真实行为仍以对应业务模块文档和入口为准。
- 更新帮助内容时同步检查命令是否已经实际注册，避免文档超前于功能。
