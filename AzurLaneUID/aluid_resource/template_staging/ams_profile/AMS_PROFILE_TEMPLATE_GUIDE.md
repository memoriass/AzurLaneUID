# ams_profile 模板快照说明

`ams_profile/` 保存当前共享 Wiki HTML renderer 的本地快照。它用于截图渲染、样式回归检查和上游 renderer 不可用时的兜底。

## 文件职责

- `preview_renderer_snapshot.py`：模板入口。对外提供 `render_record_page()` 和 `render_record_card()`，根据实体类型渲染完整 HTML。
- `preview_renderer_snapshot_utils.py`：抽出的工具函数。负责资源 URL 选择、技能图标匹配、字段转文本、HTML 转义、主题 class、预览 JSON 截断等。
- `preview_renderer_snapshot.css`：截图和预览页面使用的主样式。此前从 Python 内联字符串拆出，方便模型单独读取和修改。
- `common.css`：模板公共样式快照，主要用于对照上游样式。
- `ship_detail.html`：舰船详情 HTML 结构参考。
- `make_perseus_ams_profile_preview.py`：开发脚本，从上游 `aluid_wiki_data` 拉取英仙座记录并生成本地预览文件。
- `perseus_ams_profile_preview.html` / `.png`：脚本生成的本地视觉预览输出，已加入 `.gitignore`，不提交到仓库。
- `AMS_PROFILE_TEMPLATE_GUIDE.md`：本文件。

## 运行入口契约

插件侧 `utils/wiki_render.py` 期望 renderer 暴露：

```python
render_record_page(
    record,
    entity,
    template="ams_profile",
    screenshot=True,
    asset_url_resolver=callable,
)
```

返回值必须是完整 HTML 字符串。`asset_url_resolver` 用于把数据包内的相对资源路径转为 `file://` URL，便于 `render_html_to_bytes()` 截图。

## 支持的实体

- `ships`：舰船面板，读取稀有度、舰种、阵营、属性、技能、突破、装备槽和立绘资源。
- `equipments`：装备面板，读取稀有度、装备类型、科技箱、属性和图标资源。
- `augments`：特殊兵装面板，读取稀有度、兵装类型、适用对象、属性、效果和技能强化。
- `stages`：关卡面板，读取章节、关卡类型、敌方等级、掉落和地图资源。

## 与上游 aluid_wiki_data 的关系

上游数据包如果携带 `renderer/preview_renderer.py`，运行时优先使用上游版本。本目录快照用于：

- 本地没有数据包 renderer 时兜底。
- 上游模板调整前在插件侧验证视觉效果。
- 拆解大文件后让模型单独读取 Python、CSS、工具函数。

如果上游 renderer 的字段契约变化，需要同步检查：

- `preview_renderer_snapshot.py` 的字段读取。
- `preview_renderer_snapshot_utils.py` 的 asset 查找和 `raw_fields` 处理。
- `utils/wiki_render.py` 的资源 URL 解析。
- 云端数据包 detail JSON 是否仍提供相同字段。

## 维护建议

- 修改样式时优先改 `preview_renderer_snapshot.css`，不要重新塞回 Python 字符串。
- 修改字段兼容时优先改工具函数，避免在多个渲染函数中复制空值处理。
- 视觉示例文件由脚本按需生成，不提交到仓库，避免后续模型误读生成态大文件。
- 生成预览脚本依赖上游 `aluid_wiki_data` 开发环境，不属于插件运行时依赖。

## 模型读取顺序

1. `AMS_PROFILE_TEMPLATE_GUIDE.md`。
2. `preview_renderer_snapshot.py` 的入口函数和实体分发函数。
3. `preview_renderer_snapshot_utils.py`。
4. `preview_renderer_snapshot.css`。
5. 有视觉差异时先看 `ship_detail.html`，仍需完整预览再运行 `make_perseus_ams_profile_preview.py` 生成本地输出。
