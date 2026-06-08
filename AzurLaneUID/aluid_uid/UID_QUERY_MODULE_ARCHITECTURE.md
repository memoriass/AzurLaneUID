# aluid_uid UID 查询模块架构说明

`aluid_uid/` 只负责公开 UID 档案查询。UID 在本模块中是查询参数，不做绑定、解绑、个人档案归属、隐私设置或权限控制。

## 命令入口

- `alUID <UID>`、`aluid <UID>`：查询公开 UID 档案。
- `al档案 <UID>`、`al查询档案 <UID>`：同上。
- `al刷新UID <UID>`、`al刷新档案 <UID>`：跳过缓存并重新读取公开档案源。

命令必须显式带 UID。模块不会记住“当前 UID”，也不会将 UID 绑定到消息用户。

## 文件职责

- `__init__.py`：命令注册、UID 参数解析、调用查询/刷新逻辑并发送文本结果。
- `profile.py`：读取远端或本地公开档案、格式化展示字段。
- `store.py`：公开档案缓存读写、敏感字段过滤、本地源文件读取。
- `UID_QUERY_MODULE_ARCHITECTURE.md`：本文件。

## 数据来源

读取顺序：

1. 非强制刷新时先读取 `data/AzurLaneUID/uid_profiles/cache/<UID>.json`。
2. 配置 `UidProfileBaseUrl` 后，从捕捉器公开档案接口读取。配置可写完整 `{uid}` URL，也可写目录根地址。
3. 如果没有远端数据，读取 `data/AzurLaneUID/uid_profiles/sources/<UID>.json`。

所有写回缓存的数据都会过滤 key 名包含 `cookie`、`token`、`secret`、`password` 等敏感词的字段，避免上游误把私密字段带入插件缓存。

## 维护边界

- 本模块不接入 `gsuid_core` 绑定表。
- 不提供 `绑定`、`解绑`、`切换`、`隐私` 命令。
- 不根据消息发送者判断 UID 归属。
- 如果后续捕捉器提供新的公开字段，只改 `profile.py` 的字段别名或展示逻辑。
