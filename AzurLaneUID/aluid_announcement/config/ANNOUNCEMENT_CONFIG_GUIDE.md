# 公告设置

管理员在 GsCore 网页控制台的「插件配置」中选择 AzurLaneUID，再切换到「AzurLaneUID 公告」组。下次查询公告列表、详情或来源状态时，插件读取已保存的设置。

| 设置 | 用途 |
| --- | --- |
| 读取 Wiki、微博、B 站公告 | 分别启用或停用三个来源 |
| Wiki 公告页 | 设置 Wiki 新闻公告页的完整地址 |
| 微博公告账号 UID、B 站公告账号 UID | 设置对应平台的数字账号 ID |
| 公告保留词 | 保留标题或正文命中任一词的候选公告。空列表保留所有候选公告 |
| 公告排除词 | 排除标题或正文命中任一词的候选公告。排除词优先 |

GsCore 的 `StringConfig` 将这组值写入 `data/AzurLaneUID/announcement/settings.json`。如果该文件不存在，插件从同目录的 `announcement_config.json` 导入来源和过滤词。已有设置文件优先，重启会保留控制台的修改。

旧文件继续保存历史状态。维护者可用 `AnnouncementConfig.get_config()` 读取合并后的配置，或用 `set_config()` 修改指定字段。公告缓存位于同目录的 `cache/`。
