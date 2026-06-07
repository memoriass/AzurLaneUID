# 公告配置说明

本文档说明公告模块的运行配置结构。插件包内的 `aluid_announcement/config/` 只保存这份说明文档，不再保存运行时 JSON。

## 运行时位置

公告配置路径由 `AzurLaneUID/utils/resource_path.py` 统一定义：

- `ANNOUNCEMENT_CONFIG_PATH`：`data/AzurLaneUID/announcement/announcement_config.json`
- `ANNOUNCEMENT_CACHE_PATH`：`data/AzurLaneUID/announcement/cache/`

`aluid_announcement/config.py` 在首次读取配置时会自动创建默认 `announcement_config.json`。后续读写都应通过 `AnnouncementConfig` 完成，业务模块不要直接拼包目录路径。

## 文件职责

- `config.py`：声明默认配置、来源配置、缓存配置和 `AnnouncementConfig` 访问类。
- `announcement_config.json`：运行时生成的用户配置文件，不提交到仓库。
- `ANNOUNCEMENT_CONFIG_GUIDE.md`：本文件。

## 配置结构

主要字段如下：

- `push_enabled`：是否启用公告推送逻辑。
- `check_interval`：检查间隔，单位分钟。
- `last_announcement_ids`：已处理公告 ID 列表，用于避免重复推送。
- `sources.wiki`：Wiki 来源配置，包含启用状态、URL 和优先级。
- `sources.weibo`：微博来源配置，包含启用状态、官方 UID 和优先级。
- `sources.bilibili`：Bilibili 来源配置，包含启用状态、官方 UID 和优先级。
- `filter.keywords`：保留关键词。
- `filter.exclude_keywords`：排除关键词。
- `push_settings.max_title_length`：标题最大长度。
- `push_settings.max_content_length`：正文最大长度。
- `push_settings.include_images`：是否包含图片。
- `push_settings.delay_between_pushes`：连续推送间隔，单位秒。

## 读取与写入

`config.py` 中的 `AnnouncementConfig` 提供统一访问方法：

- `_load_config()`：读取运行时 JSON，并与 `DEFAULT_CONFIG` 合并。
- `_save_config()`：写回运行时 JSON，写入前会确保父目录存在。
- `get_config("a.b.c")`：按点路径读取嵌套字段。
- `set_config("a.b.c", value)`：按点路径写入嵌套字段。
- `reset_to_default()`：重置默认配置。

业务代码不要直接打开 `announcement_config.json`，应通过 `AnnouncementConfig` 访问。

## 与其他模块的关系

- `../__init__.py`：命令入口会检查来源状态。
- `../sources/`：各来源读取对应配置。
- `../announcement_card.py`：渲染时会受到标题长度、正文长度和图片开关影响。
- `../../utils/resource_path.py`：公告配置和缓存路径的唯一来源。

## 后续优化提醒

当前已经完成运行时路径迁移。后续如果继续优化公告模块，重点应放在：

1. 定义显式 `AnnouncementRecord` 数据结构，统一 Wiki、微博、Bilibili 来源输出。
2. 为每个来源保留一份 HTML/JSON fixture，降低网页结构变化带来的回归成本。
3. 给来源抓取错误增加分类日志，不要只保留宽泛 `Exception`。
