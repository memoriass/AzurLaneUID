# template_staging 模板暂存区架构说明

`template_staging/` 保存插件内置的 Wiki HTML 渲染模板快照。它不是业务命令入口，而是用于在云端数据包 renderer 不可用时兜底，并为上游 `aluid_wiki_data` 的模板迭代提供本地对照。

## 目录职责

- `ams_profile/`：当前唯一的模板快照目录，复刻 ams-plugin 风格角色面板，并支持舰船、装备、兵装、关卡记录渲染。
- `TEMPLATE_STAGING_ARCHITECTURE.md`：本文件，说明模板暂存区的边界。

## 与运行链路的关系

`utils/wiki_render.py` 查找 renderer 时会按顺序尝试：

1. 已安装数据包内的 `renderer/preview_renderer.py`。
2. `data/AzurLaneUID/wiki_data/renderer/preview_renderer.py`。
3. 插件内正式资源目录 `aluid_resource/ams_profile/preview_renderer.py`。
4. 当前暂存快照 `aluid_resource/template_staging/ams_profile/preview_renderer_snapshot.py`。

因此 `template_staging` 是最后兜底，不应成为长期唯一渲染来源。正式分发时应尽量让上游数据包携带 renderer。

## 维护边界

- 模板样式、HTML 结构和渲染辅助函数放在 `ams_profile/` 内，不要散落到业务模块。
- 如果上游 renderer 入口函数变化，先改 `utils/wiki_render.py` 的适配，再同步更新快照说明。
- 模板快照可以包含较长 CSS/HTML 静态文件，但应避免把 Python 渲染逻辑重新堆成单个大文件。
- 不要在这里放真实运行时缓存，运行时资源应在 `data/AzurLaneUID/resource` 或数据包内。

## 模型读取顺序

处理模板问题时读取：

1. `TEMPLATE_STAGING_ARCHITECTURE.md`。
2. `ams_profile/AMS_PROFILE_TEMPLATE_GUIDE.md`。
3. `../../utils/wiki_render.py`。
4. `ams_profile/preview_renderer_snapshot.py` 和 `ams_profile/preview_renderer_snapshot_utils.py`。
5. `ams_profile/preview_renderer_snapshot.css`。
