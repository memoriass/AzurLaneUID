# ams_profile 模板暂存快照

此目录用于暂存已确认的 AzurLaneUID 舰船详情卡片模板，避免后续继续迭代 `aluid_wiki_data` 时丢失当前可用版本，并方便通过 Git 追溯。

## 快照内容

- `ship_detail.html`：插件侧可迁移的模板骨架。
- `common.css`：模板共享样式。
- `preview_renderer_snapshot.py`：生成此次预览所用的渲染器快照，负责页面入口、字段收集和 HTML 片段组装。
- `preview_renderer_snapshot_utils.py`：渲染器快照的文本归一化、资产引用和 HTML escape helper。
- `preview_renderer_snapshot.css`：从 Python 快照中拆出的 ams-profile 样式，避免 renderer 代码超过 800 行。
- `make_perseus_ams_profile_preview.py`：英仙座预览生成脚本快照。
- `perseus_ams_profile_preview.html`：已渲染的英仙座自包含 HTML 预览。
- `perseus_ams_profile_preview.png`：已确认的英仙座模板截图预览。

## 来源

- 源目录：`aluid_wiki_data/templates/plugin` 与 `aluid_wiki_data/src/aluid_wiki_data/preview_renderer.py`
- 预览数据：wiki 捕捉器抓取的“英仙座”舰船数据
- 截图宽度：680px

## 拆分边界

- Python 只保留渲染入口、字段归一化、资产引用解析和 HTML 结构拼装。
- CSS 单独保存在 `preview_renderer_snapshot.css`，由 `preview_css()` 读取。
- 如果后续继续扩展，应优先再拆出 `collectors.py` 和 `components.py`，不要重新把样式塞回 Python。

## 模型读取建议

- 优先读 `README.md`、`preview_renderer_snapshot.py`、`preview_renderer_snapshot_utils.py`。
- `perseus_ams_profile_preview.html`、`common.css`、`preview_renderer_snapshot.css` 是静态视觉快照，只有排查样式时才需要读取。

后续如果正式接入插件渲染，可以优先从 `ship_detail.html` + `common.css` 迁移，必要时参考 `preview_renderer_snapshot.py` 中的数据字段映射。
