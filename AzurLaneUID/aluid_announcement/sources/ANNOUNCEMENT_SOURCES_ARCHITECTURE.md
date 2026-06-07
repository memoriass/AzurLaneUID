# 公告来源适配层架构说明

`aluid_announcement/sources/` 封装公告来源抓取逻辑。每个来源只负责“访问来源、解析原始内容、转换为统一公告结构”，不负责命令处理和图片渲染。

## 文件职责

- `__init__.py`：导出来源类，供公告模块入口和卡片渲染层调用。
- `base_source.py`：公告来源基类和通用网络/解析辅助能力。
- `wiki_source.py`：Wiki 新闻公告页来源。
- `weibo_source.py`：微博官方账号来源。
- `bilibili_source.py`：Bilibili 官方账号来源。
- `ANNOUNCEMENT_SOURCES_ARCHITECTURE.md`：本文件。

## 统一职责边界

来源适配器应输出标准化公告数据，字段应尽量稳定，例如：

- 公告 ID 或可稳定排序的标识。
- 标题。
- 摘要或正文。
- 发布时间。
- 来源名称。
- 原文链接。
- 图片 URL 列表。

如果某来源缺字段，应在来源层补默认值，不要让 `announcement_card.py` 处理每个来源的私有结构。

## 调用关系

1. `aluid_announcement/__init__.py` 在 `公告源状态` 命令中直接实例化各来源并调用 `get_announcements()`。
2. `announcement_card.py` 在生成列表或详情时会从来源层获取公告集合。
3. `config.py` 提供来源启用状态、URL、UID、过滤规则和推送设置。

## 新增来源流程

1. 新建 `xxx_source.py`，继承或复用 `base_source.py` 的通用逻辑。
2. 在 `__init__.py` 中导出新来源类。
3. 在 `config.py` 的 `DEFAULT_CONFIG.sources` 中增加开关和优先级。
4. 在公告状态检查命令中增加来源状态。
5. 更新本文件和 `ANNOUNCEMENT_MODULE_ARCHITECTURE.md`。

## 常见维护入口

- 接口状态码异常：先看对应来源文件的请求 URL 和 headers。
- 页面结构变化：只改对应来源的解析逻辑。
- 重复公告：检查来源层 ID 生成和去重规则。
- 公告顺序错乱：检查发布时间解析和优先级合并。

## 模型读取顺序

1. `ANNOUNCEMENT_SOURCES_ARCHITECTURE.md`。
2. `base_source.py`。
3. 出问题的具体来源文件。
4. `../config.py`。
5. `../announcement_card.py`。

## 维护边界

- 来源层不要返回已渲染图片。
- 来源层不要直接向 bot 发送消息。
- 来源层不要写运行时缓存到插件包目录；如需缓存，应迁移到 `data/AzurLaneUID` 下的统一路径。
