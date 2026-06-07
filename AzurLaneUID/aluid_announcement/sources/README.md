# announcement sources 目录说明

此目录封装公告来源抓取逻辑。

## 文件职责

- `base_source.py`：公告来源基类和通用网络/解析辅助能力。
- `bilibili_source.py`：Bilibili 动态/专栏来源。
- `weibo_source.py`：微博来源。
- `wiki_source.py`：Wiki 或官网类来源。

## 维护规则

- 每个来源只负责抓取和标准化原始公告，不负责图片渲染。
- 返回结构应尽量保持一致，供 `announcement_card.py` 消费。
- 网络异常需要在来源层转为可观测日志，不在命令入口吞掉细节。

