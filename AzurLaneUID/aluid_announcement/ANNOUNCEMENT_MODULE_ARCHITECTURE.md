# aluid_announcement 公告模块架构说明

`aluid_announcement/` 负责碧蓝航线公告和新闻查询。它与舰船、装备等图鉴查询不同，不消费 `aluid_wiki_data` 数据包，而是通过多来源抓取公告内容并渲染公告列表或详情卡片。

## 命令入口

- 服务名：`SV("碧蓝航线公告")`
- 命令：`al公告`、`al新闻`
- 状态检查：`al公告源状态`
- 入口文件：`__init__.py`

`al公告` 无参数时渲染公告列表；参数为数字或 `#数字` 时渲染对应公告详情。`公告源状态` 会分别检查 Wiki、微博、Bilibili 来源。

## 文件职责

- `__init__.py`：命令注册和顶层流程。负责参数解析、调用卡片渲染、检查来源状态。
- `announcement_card.py`：公告列表和详情图片渲染。业务入口只消费它的输出，不直接处理排版。
- `config.py`：公告源默认配置、过滤规则、推送配置和配置文件读写。
- `config/ANNOUNCEMENT_CONFIG_GUIDE.md`：公告运行配置结构和读写规则说明。
- `sources/`：不同公告来源的抓取适配层。
- `ANNOUNCEMENT_MODULE_ARCHITECTURE.md`：本文件。

## 调用链

1. `__init__.py` 捕获 `公告` 或 `新闻` 命令。
2. 无参数时调用 `create_announcement_list()`。
3. 有参数时校验 ID，再调用 `create_announcement_detail(announcement_id)`。
4. `announcement_card.py` 组织来源数据并渲染图片。
5. `sources/` 内的适配器负责抓取原始公告并标准化。
6. 入口将 bytes 或错误文本发送给 bot。

## 配置与数据来源

公告模块当前维护三类来源：

- Wiki 新闻公告页。
- 微博官方账号。
- Bilibili 官方账号。

配置集中在 `config.py` 的 `DEFAULT_CONFIG`、`WIKI_CONFIG`、`WEIBO_CONFIG`、`BILIBILI_CONFIG`。用户配置文件由 `utils/resource_path.py` 的 `ANNOUNCEMENT_CONFIG_PATH` 管理，运行时位置是 `data/AzurLaneUID/announcement/announcement_config.json`。

公告图片和抓取缓存由 `ANNOUNCEMENT_CACHE_PATH` 管理，运行时位置是 `data/AzurLaneUID/announcement/cache/`。插件包内的 `config/` 目录只保留说明文档，不再保存运行态 JSON。

## 关联模块

- `sources/ANNOUNCEMENT_SOURCES_ARCHITECTURE.md`：说明来源适配器职责。
- `config/ANNOUNCEMENT_CONFIG_GUIDE.md`：说明公告配置结构。
- `announcement_card.py`：所有公告图片排版入口。
- `gsuid_core.logger`：异常记录。

## 常见维护入口

- 公告列表为空：先看 `sources/` 某个来源是否失效，再看过滤关键词。
- 公告详情渲染异常：看 `announcement_card.py` 的详情渲染函数。
- 某个来源接口变更：只改对应 `sources/*_source.py`，不要改命令入口。
- 用户希望关闭某来源：优先通过 `AnnouncementConfig.set_config()` 写入运行时 `announcement_config.json`，开发默认值再改 `DEFAULT_CONFIG.sources.<source>.enabled`。

## 模型读取顺序

1. `ANNOUNCEMENT_MODULE_ARCHITECTURE.md`。
2. `__init__.py`，确认命令和错误处理。
3. `announcement_card.py`，确认卡片生成。
4. `sources/ANNOUNCEMENT_SOURCES_ARCHITECTURE.md` 和具体来源文件。
5. `config/ANNOUNCEMENT_CONFIG_GUIDE.md` 和 `config.py`。

## 维护边界

- 来源抓取逻辑只放在 `sources/`。
- 图片排版只放在 `announcement_card.py`。
- 命令入口只做参数解析和消息发送。
- 配置结构变更时同步更新配置文档，避免模型读取旧字段。
