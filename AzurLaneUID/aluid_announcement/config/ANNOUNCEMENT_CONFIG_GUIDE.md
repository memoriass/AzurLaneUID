# 公告配置目录说明

`aluid_announcement/config/` 保存公告模块的 JSON 配置文件。当前配置文件由 `aluid_announcement/config.py` 自动创建和合并默认值。

## 文件职责

- `announcement_config.json`：公告模块运行配置。包含推送开关、检查间隔、来源开关、过滤关键词和推送显示设置。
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

- `_load_config()`：读取 JSON，并与 `DEFAULT_CONFIG` 合并。
- `_save_config()`：写回 JSON。
- `get_config("a.b.c")`：按点路径读取嵌套字段。
- `set_config("a.b.c", value)`：按点路径写入嵌套字段。
- `reset_to_default()`：重置默认配置。

业务代码不要直接打开 `announcement_config.json`，应通过 `AnnouncementConfig` 访问。

## 与其他模块的关系

- `../__init__.py`：命令入口会检查来源状态。
- `../sources/`：各来源读取对应配置。
- `../announcement_card.py`：渲染时会受到标题长度、正文长度和图片开关影响。

## 后续优化提醒

当前配置文件放在插件包目录，这是历史结构。按照 gsuid-core 运行时数据约束，后续应迁移到 `data/AzurLaneUID/`，迁移时需要：

1. 在共享 `utils/resource_path.py` 中增加公告配置路径。
2. 修改 `config.py` 的 `CONFIG_DIR`。
3. 首次启动时可从旧路径迁移一次。
4. 更新本文件和公告模块架构说明。

当前 dev 阶段如果决定直接破坏兼容，可以直接切换路径并删除旧配置。
