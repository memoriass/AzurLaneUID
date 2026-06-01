from __future__ import annotations

import html
import json
import re
from typing import Any
from urllib.parse import quote

ENTITY_LABELS: dict[str, str] = {
    "ships": "舰船",
    "equipments": "装备",
    "augments": "特殊兵装",
    "stages": "关卡",
}

TEMPLATE_LABELS: dict[str, str] = {
    "ams_profile": "ams-plugin 角色面板复刻",
}

PRIMARY_FIELDS: dict[str, tuple[tuple[str, str], ...]] = {
    "ships": (("rarity", "稀有度"), ("ship_type", "舰种"), ("nation", "阵营")),
    "equipments": (("rarity", "稀有度"), ("equipment_type", "装备类型"), ("tech", "科技箱")),
    "augments": (("rarity", "稀有度"), ("augment_type", "兵装类型"), ("target", "适用对象")),
    "stages": (("chapter", "章节"), ("stage_type", "关卡类型")),
}

SHIP_ATTRIBUTE_KEYS: tuple[str, ...] = (
    "耐久",
    "炮击",
    "雷击",
    "航空",
    "防空",
    "装填",
    "命中",
    "机动",
    "反潜",
    "幸运",
    "消耗",
)

_SLOT_LABELS = {
    1: "一号位",
    2: "二号位",
    3: "三号位",
    4: "四号位",
    5: "五号位",
}

_CHINESE_SLOT_NUMBERS = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五"}


def render_record_card(record: dict[str, Any], entity: str = "ships") -> str:
    """渲染 ams-plugin 风格的单记录面板片段。

    保留该入口是为了兼容旧调用方，但输出已经不再是旧的 XWUID 草案；
    当前统一走 `ams_profile` 结构，方便后续插件侧截图复用。
    """

    return render_ams_profile_panel(record, entity)


def render_record_page(
    record: dict[str, Any],
    entity: str = "ships",
    *,
    template: str = "ams_profile",
    image_url: str = "",
    background_url: str = "",
    icon_url: str = "",
    screenshot: bool = False,
) -> str:
    """渲染完整 HTML 页面，便于浏览器预览或截图。"""

    if template not in TEMPLATE_LABELS:
        template = "ams_profile"
    title = f"{record.get('name') or '记录'} · AzurLaneUID 预览"
    body = _render_template_body(
        record,
        entity,
        template=template,
        image_url=image_url,
        background_url=background_url,
        icon_url=icon_url,
    )
    preview_record = _record_for_preview_json(record)
    data_json = html.escape(json.dumps(preview_record, ensure_ascii=False, indent=2))
    html_class = "screenshot-html" if screenshot else "preview-html"
    body_class = "screenshot-page" if screenshot else "preview-page"
    if screenshot:
        page_content = f"""{body}
    <script>
      (() => {{
        const markSize = () => {{
          const el = document.querySelector('.container') || document.body;
          const rect = el.getBoundingClientRect();
          document.documentElement.dataset.captureWidth = String(Math.ceil(rect.width));
          document.documentElement.dataset.captureHeight = String(Math.ceil(rect.height));
        }};
        window.addEventListener('load', markSize);
        markSize();
      }})();
    </script>"""
    else:
        page_content = f"""<main class="page-shell">
    {body}
    <details class="json-panel">
      <summary>查看标准化 JSON</summary>
      <pre>{data_json}</pre>
    </details>
  </main>"""
    return f"""<!doctype html>
<html lang="zh-CN" class="{html_class}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_escape(title)}</title>
  <style>{preview_css()}</style>
</head>
<body class="{body_class}">
  {page_content}
</body>
</html>"""


def preview_css() -> str:
    """ams-plugin `character/profile-detail` 的本地复刻样式。"""

    return """
@font-face {
  font-family: "Number";
  src: url("file:///D:/git/ams-plugin/resources/common/font/tttgbnumber.woff") format("woff");
  font-display: swap;
}
@font-face {
  font-family: "YS";
  src: url("file:///D:/git/ams-plugin/resources/common/font/HYWH-65W.woff") format("woff");
  font-display: swap;
}
@font-face {
  font-family: "NZBZ";
  src: url("file:///D:/git/ams-plugin/resources/common/font/NZBZ.woff") format("woff");
  font-weight: 100 900;
  font-display: swap;
}
:root {
  color-scheme: dark;
  --font-number: "Number", "Bahnschrift", "DIN Alternate", Arial, sans-serif;
  --font-normal: "YS", "Microsoft YaHei", "PingFang SC", system-ui, sans-serif;
  --font-art: "NZBZ", "YS", "Microsoft YaHei", sans-serif;
  --base-bg: #050508;
  --base-card: rgba(13, 14, 20, 0.98);
  --base-text: #ffffff;
  --base-text-sub: #94a3b8;
  --base-text-dim: #64748b;
  --base-accent: #22d3ee;
  --base-border: rgba(255, 255, 255, 0.15);
  --base-divider: rgba(255, 255, 255, 0.08);
  --base-shadow: 0 24px 48px rgba(0, 0, 0, 0.42);
  --text-primary: #ffffff;
  --text-secondary: #94a3b8;
  --text-dim: #64748b;
  --color-text-main: #ffffff;
  --bg-body: #050508;
  --accent-blue: #38bdf8;
  --accent-cyan: #22d3ee;
  --accent-gold: #facc15;
  --panel-bg: linear-gradient(180deg, rgba(8, 10, 15, 0.95) 0%, rgba(13, 14, 20, 0.98) 100%);
  --panel-border: 1px solid rgba(255, 255, 255, 0.08);
  --panel-shadow: var(--base-shadow);
  --panel-radius: 18px;
  --element-primary: #00f0ff;
  --element-bg: rgba(0, 240, 255, 0.08);
  --element-shadow: rgba(0, 240, 255, 0.2);
  --grade-c: #32eb7c;
  --grade-b: #60a5fa;
  --grade-a: #c084fc;
  --grade-s: #ffd700;
  --grade-ss: #ffd700;
  --grade-sss: #ffd700;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { min-height: 100%; }
body {
  margin: 0;
  font-family: var(--font-number), var(--font-normal), sans-serif;
  color: var(--text-primary);
  background:
    radial-gradient(circle at 12% 8%, rgba(0, 240, 255, 0.16), transparent 28rem),
    radial-gradient(circle at 82% 20%, rgba(250, 204, 21, 0.1), transparent 24rem),
    #03060c;
  transform-origin: 0 0;
}
html.screenshot-html,
html.screenshot-html body {
  width: 680px;
  min-width: 680px;
  min-height: 0;
  overflow: hidden;
  background: transparent;
}
html.screenshot-html body {
  display: block;
  color: var(--text-primary);
}
html.screenshot-html .mobile-render { width: 680px; max-width: none; }
html.screenshot-html .container,
html.screenshot-html #container {
  width: 680px;
  max-width: none;
  margin: 0;
}
a { color: var(--element-primary); text-decoration: none; font-weight: 700; }
.page-shell {
  width: min(980px, calc(100vw - 32px));
  margin: 24px auto 48px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18px;
}
.aluid-card {
  width: 100%;
  border: 1px solid rgba(120, 160, 220, 0.16);
  border-radius: 18px;
  background: rgba(8, 12, 22, 0.72);
  box-shadow: 0 24px 50px rgba(0, 0, 0, 0.42);
  padding: 22px;
}
.eyebrow { margin: 0 0 8px; color: var(--element-primary); font-weight: 800; letter-spacing: .08em; text-transform: uppercase; }
h1 { margin: 0; font-size: 42px; line-height: 1.15; }
.muted { color: var(--text-secondary); }
.json-panel {
  width: 680px;
  max-width: 100%;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 14px;
  background: rgba(8, 12, 22, 0.72);
  color: var(--text-secondary);
  padding: 12px 14px;
}
.json-panel summary { cursor: pointer; font-weight: 800; color: var(--element-primary); }
.json-panel pre { overflow: auto; max-height: 420px; margin-top: 12px; font-size: 12px; line-height: 1.45; }
.mobile-render { width: 680px; max-width: 100%; }
.ams-render {
  color: var(--text-primary);
  --render-bg-image: linear-gradient(135deg, rgba(7, 15, 26, 0.96), rgba(12, 16, 28, 0.98));
}
.ams-render.theme-royal { --element-primary: #70d7ff; --element-bg: rgba(112, 215, 255, 0.1); --element-shadow: rgba(112, 215, 255, 0.26); }
.ams-render.theme-eagle { --element-primary: #7dd3fc; --element-bg: rgba(125, 211, 252, 0.1); --element-shadow: rgba(125, 211, 252, 0.26); }
.ams-render.theme-sakura { --element-primary: #ff8ab3; --element-bg: rgba(255, 138, 179, 0.11); --element-shadow: rgba(255, 138, 179, 0.28); }
.ams-render.theme-iron { --element-primary: #f87171; --element-bg: rgba(248, 113, 113, 0.11); --element-shadow: rgba(248, 113, 113, 0.28); }
.ams-render.theme-dragon { --element-primary: #facc15; --element-bg: rgba(250, 204, 21, 0.1); --element-shadow: rgba(250, 204, 21, 0.26); }
.container,
#container {
  position: relative;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 12px;
  width: 680px;
  max-width: 100%;
  padding: 15px;
  overflow: hidden;
  background:
    linear-gradient(180deg, rgba(5, 8, 16, 0.18) 0%, rgba(5, 8, 16, 0.46) 62%, rgba(5, 8, 16, 0.86) 100%),
    radial-gradient(circle at center, rgba(255, 255, 255, 0.04) 0.8px, transparent 1.4px) 0 0/8px 8px,
    var(--render-bg-image),
    #050810;
  background-size: cover;
  background-position: center;
  margin: 0 auto;
  box-shadow: var(--base-shadow);
}
.container::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  background:
    linear-gradient(90deg, rgba(255,255,255,0.08), transparent 20%, transparent 80%, rgba(255,255,255,0.06)),
    radial-gradient(circle at 68% 10%, var(--element-bg), transparent 210px);
  z-index: 0;
}
.main-content {
  display: flex;
  flex-direction: column;
  gap: 15px;
  position: relative;
  z-index: 1;
}
.top-area {
  display: flex;
  min-height: 430px;
  height: auto;
  gap: 15px;
  position: relative;
}
.pile-card {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  z-index: 0;
  pointer-events: none;
}
.role-pile {
  width: 80%;
  height: 108%;
  position: absolute;
  left: -50px;
  top: -20px;
  background-size: contain;
  background-repeat: no-repeat;
  background-position: left center;
  -webkit-mask-image: linear-gradient(to right, #000 70%, transparent 100%), linear-gradient(to bottom, #000 85%, transparent 100%);
  mask-image: linear-gradient(to right, #000 70%, transparent 100%), linear-gradient(to bottom, #000 85%, transparent 100%);
  -webkit-mask-composite: source-in;
  mask-composite: intersect;
  z-index: 1;
  filter: drop-shadow(0 18px 24px rgba(0, 0, 0, 0.52));
}
.role-pile.is-custom {
  width: 680px;
  height: calc(100% + 15px);
  left: -15px;
  top: -15px;
  background-size: contain;
  background-position: left center;
  -webkit-mask-image: linear-gradient(to right, #000 66%, transparent 100%), linear-gradient(to bottom, #000 77%, transparent 100%);
  mask-image: linear-gradient(to right, #000 66%, transparent 100%), linear-gradient(to bottom, #000 77%, transparent 100%);
}
.left-column {
  flex: 1;
  position: relative;
  min-width: 0;
  z-index: 2;
}
.right-column {
  width: 280px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-top: 20px;
  padding-bottom: 30px;
  position: relative;
  z-index: 2;
}
.role-info-group {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  margin-bottom: 0;
  z-index: 5;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.8);
}
.role-name {
  font-size: 52px;
  font-weight: 900;
  font-family: var(--font-art);
  color: #fff;
  line-height: 1;
  text-align: right;
  margin-bottom: 8px;
  text-shadow: 0 4px 8px rgba(0, 0, 0, 0.6);
}
.role-meta-row { display: flex; align-items: center; gap: 8px; margin-bottom: 5px; flex-wrap: wrap; justify-content: flex-end; }
.meta-tag {
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 14px;
  font-weight: 700;
  font-family: var(--font-number);
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.4);
}
.rarity-tag, .type-tag { color: var(--element-primary); border: 1px solid var(--element-primary); padding: 3px 9px; box-shadow: 0 0 5px var(--element-shadow); }
.level-tag { background: var(--element-primary); color: #000; padding: 4px 8px; }
.skills-card-wide { height: 90px; display: flex; flex-direction: column; margin-bottom: 0; }
.card {
  background: rgba(10, 12, 18, 0.72);
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.36);
  border-radius: 6px;
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
}
.skills-list { flex: 1; display: flex; align-items: center; justify-content: space-around; padding: 5px; gap: 3px; }
.skill-item-capsule { display: flex; flex-direction: column; align-items: center; width: 60px; position: relative; padding-bottom: 2px; }
.skill-icon-circle {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  border: 1.5px solid rgba(255, 255, 255, 0.1);
  background: rgba(255, 255, 255, 0.03);
  padding: 2px;
  margin-bottom: 3px;
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.2);
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}
.skill-icon-circle .icon-img {
  width: 100%;
  height: 100%;
  background-size: cover;
  background-repeat: no-repeat;
  background-position: center;
  border-radius: 50%;
}
.skill-icon-circle .icon-fallback { color: var(--element-primary); font-size: 24px; line-height: 1; filter: drop-shadow(0 0 8px var(--element-shadow)); }
.circle-lv {
  position: absolute;
  bottom: -2px;
  right: -2px;
  background: var(--element-primary);
  color: #000;
  font-size: 10px;
  font-weight: 800;
  padding: 1px 5px;
  border-radius: 5px;
  line-height: 12px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.6);
  z-index: 3;
  white-space: nowrap;
  border: 1px solid rgba(0, 0, 0, 0.3);
}
.attribute-card {
  flex: 1;
  height: auto;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  background: transparent;
  border-radius: 0;
  box-shadow: none;
  border: none;
  backdrop-filter: none;
  -webkit-backdrop-filter: none;
  margin-top: 0;
}
.attr-grid { display: flex; flex-direction: column; padding: 0; gap: 0; overflow: hidden; min-height: 0; }
.attr-row {
  display: flex;
  align-items: center;
  padding: 0 15px;
  margin-bottom: 0;
  height: 28px;
  border: none;
  background: linear-gradient(90deg, rgba(0, 0, 0, 0.55), rgba(255, 255, 255, 0.05), rgba(0, 0, 0, 0.22));
}
.attr-row:nth-child(even) { background: linear-gradient(90deg, rgba(255, 255, 255, 0.08), rgba(0, 0, 0, 0.42), rgba(255, 255, 255, 0.04)); }
.attr-icon { width: 20px; height: 20px; margin-right: 6px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; }
.attr-icon span { width: 16px; height: 16px; border-radius: 50%; color: #000; background: var(--element-primary); font-size: 10px; font-weight: 900; line-height: 16px; text-align: center; }
.attr-label { font-size: 13px; color: var(--text-primary); flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 500; }
.attr-val { font-size: 16px; font-weight: 800; color: #fff; margin-left: auto; text-align: right; font-family: var(--font-number); letter-spacing: 0.3px; }
.pile-overlay { position: absolute; bottom: 20px; left: 20px; display: flex; flex-direction: column; align-items: flex-start; gap: 10px; z-index: 5; }
.pile-chains { position: static; display: flex; flex-direction: row; gap: 6px; z-index: 5; }
.chain-icon-circle {
  width: 42px;
  height: 42px;
  border-radius: 50%;
  border: 2px solid rgba(255, 255, 255, 0.15);
  background: rgba(0, 0, 0, 0.5);
  padding: 0;
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.4);
  color: rgba(255,255,255,.52);
  font-weight: 900;
}
.chain-icon-circle.on { border-color: var(--element-primary); background: rgba(0, 0, 0, 0.6); color: var(--element-primary); box-shadow: 0 0 8px var(--element-shadow); }
.echo-total-banner {
  display: inline-flex;
  align-items: center;
  gap: 14px;
  margin: 0;
  padding: 8px 18px 8px 16px;
  background: linear-gradient(135deg, rgba(22, 24, 34, 0.92), rgba(13, 14, 20, 0.66));
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 10px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.45);
  position: relative;
  overflow: hidden;
}
.echo-total-banner::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--element-primary); box-shadow: 0 0 14px var(--element-shadow); }
.etb-grade {
  font-family: "YS", var(--font-art), sans-serif;
  font-size: 48px;
  line-height: 0.9;
  font-weight: 900;
  font-style: italic;
  padding: 0 8px 0 4px;
  transform: skewX(-3deg);
  background-image: linear-gradient(160deg, #fff6c9 0%, #ffd700 45%, #f0a500 100%);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  filter: drop-shadow(0 2px 5px rgba(0, 0, 0, 0.55));
}
.etb-divider { width: 1px; align-self: stretch; margin: 8px 2px; background: linear-gradient(transparent, rgba(255, 255, 255, 0.2), transparent); }
.etb-info { display: flex; flex-direction: column; gap: 4px; }
.etb-label { font-size: 13px; letter-spacing: 4px; color: var(--text-dim); font-weight: 700; }
.etb-score-row { display: flex; align-items: baseline; gap: 2px; }
.etb-score { font-family: var(--font-number); font-size: 30px; font-weight: 800; line-height: 1; color: #fff; }
.etb-max { font-size: 14px; color: var(--text-dim); font-family: var(--font-number); }
.bottom-area { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; width: 100%; margin-bottom: 28px; }
.echo-card {
  width: auto;
  min-width: 0;
  background: rgba(10, 12, 18, 0.88);
  border-radius: 6px;
  overflow: hidden;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.4);
  display: flex;
  flex-direction: column;
  border: 1px solid rgba(255, 255, 255, 0.12);
  position: relative;
  z-index: 1;
  height: auto;
  min-height: 0;
}
.echo-card.compact { height: auto; min-height: 136px; }
.echo-card.skill-detail {
  grid-column: 1 / -1;
  height: auto;
  min-height: 156px;
  flex-direction: row;
  align-items: stretch;
  overflow: hidden;
}
.echo-head {
  height: 64px;
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding-left: 12px;
  padding-right: 70px;
  background: linear-gradient(135deg, var(--element-bg) 0%, transparent 80%);
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  z-index: 1;
}
.echo-icon {
  width: 60px;
  height: 60px;
  position: absolute;
  top: -5px;
  right: 4px;
  background-size: contain;
  background-repeat: no-repeat;
  background-position: center;
  z-index: 10;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.5));
  display: flex;
  align-items: center;
  justify-content: center;
}
.echo-icon .text-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.62);
  border: 1px solid var(--element-primary);
  color: var(--element-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: 900;
  box-shadow: 0 0 8px var(--element-shadow);
}
.echo-title-row { display: flex; align-items: center; margin-bottom: 2px; position: relative; z-index: 2; min-width: 0; }
.echo-name { font-size: 15px; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block; font-weight: 700; margin-bottom: 0; line-height: 1.3; }
.echo-cost { font-size: 12px; color: var(--element-primary); margin-top: 2px; text-shadow: none; font-weight: 600; line-height: 1.2; }
.echo-lv {
  position: absolute;
  right: 4px;
  bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  border: 1px solid rgba(255, 255, 255, 0.2);
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 11px;
  color: #fff;
  z-index: 20;
  margin: 0;
  font-family: var(--font-number);
}
.echo-props { background: transparent; padding: 8px 10px; flex: 1; display: flex; flex-direction: column; gap: 2px; overflow: hidden; }
.skill-icon-panel {
  position: relative;
  width: 150px;
  flex: 0 0 150px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, var(--element-bg) 0%, rgba(255, 255, 255, 0.03) 100%);
  border-right: 1px solid rgba(255, 255, 255, 0.08);
}
.skill-lv-badge {
  position: absolute;
  top: 9px;
  left: 10px;
  background: rgba(0, 0, 0, 0.74);
  border: 1px solid rgba(255, 255, 255, 0.22);
  padding: 1px 7px;
  border-radius: 5px;
  font-size: 11px;
  color: #fff;
  z-index: 2;
  font-family: var(--font-number);
}
.skill-icon-visual {
  width: 96px;
  height: 96px;
  border-radius: 18px;
  background-color: rgba(0, 0, 0, 0.5);
  background-size: contain;
  background-repeat: no-repeat;
  background-position: center;
  border: 1px solid rgba(255, 255, 255, 0.16);
  box-shadow: 0 10px 20px rgba(0, 0, 0, 0.42), 0 0 18px var(--element-shadow);
}
.skill-icon-visual.fallback {
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border-color: var(--element-primary);
  color: var(--element-primary);
}
.skill-icon-visual.fallback span { font-size: 34px; font-weight: 900; }
.skill-body {
  flex: 1;
  min-width: 0;
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 9px;
}
.skill-title-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  padding-bottom: 7px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.skill-name { color: #fff; font-size: 18px; font-weight: 800; line-height: 1.25; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.skill-kind { color: var(--element-primary); font-size: 12px; font-weight: 700; font-style: italic; white-space: nowrap; }
.echo-card.skill-detail .echo-head {
  width: 196px;
  height: auto;
  min-height: 118px;
  flex-shrink: 0;
  padding-left: 16px;
  padding-right: 72px;
  border-bottom: none;
  border-right: 1px solid rgba(255, 255, 255, 0.08);
}
.echo-card.skill-detail .echo-icon { top: 50%; transform: translateY(-50%); }
.echo-card.skill-detail .echo-lv { top: 8px; bottom: auto; }
.echo-card.skill-detail .echo-props { padding: 14px 16px; justify-content: center; }
.echo-card.skill-detail .skill-desc { -webkit-line-clamp: 5; font-size: 13px; line-height: 1.7; }
.prop-row { display: flex; align-items: center; font-size: 12px; min-height: 20px; }
.prop-row.main { background: transparent; margin-bottom: 4px; padding: 0 0 4px 0; height: 22px; display: flex; align-items: center; border-bottom: 1px solid rgba(255, 255, 255, 0.08); }
.prop-row.main .p-icon { width: 13px; height: 13px; margin-right: 8px; flex-shrink: 0; border-radius: 50%; background: var(--element-primary); opacity: .9; }
.prop-row.main .p-name { color: #fff; font-weight: 700; }
.prop-row.main .p-val { color: #fff; font-size: 14px; font-weight: 800; font-family: var(--font-number); }
.prop-row.sub { border-bottom: 1px solid rgba(255, 255, 255, 0.02); padding: 0; min-height: 20px; }
.prop-row.sub:last-child { border-bottom: none; }
.p-dot { width: 4px; height: 4px; border-radius: 50%; margin-right: 8px; background-color: #999; flex-shrink: 0; }
.p-name { flex: 1; color: rgba(255, 255, 255, 0.72); font-size: 11px; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.p-val { color: #fff; font-size: 12px; font-family: var(--font-number); margin-left: 8px; white-space: nowrap; }
.prop-row .p-val.grade-s, .p-name.grade-s { color: #ffd700; font-weight: 600; }
.prop-row .p-val.grade-a, .p-name.grade-a { color: #c084fc; font-weight: 600; }
.prop-row .p-val.grade-c, .p-name.grade-c { color: #4ade80; font-weight: 600; }
.skill-desc { color: rgba(255,255,255,.78); font-size: 12px; line-height: 1.55; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 7; -webkit-box-orient: vertical; }
.damage-container {
  grid-column: span 3;
  margin-top: 5px;
  background: rgba(10, 10, 15, 0.7);
  border-radius: 4px;
  overflow: hidden;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.5);
  border: 1px solid rgba(255, 255, 255, 0.05);
  backdrop-filter: blur(10px);
}
.dmg-table-header { display: grid; grid-template-columns: 4fr 3fr 3fr; background: rgba(0, 0, 0, 0.4); padding: 8px 12px; border-bottom: 1px solid rgba(255, 255, 255, 0.05); font-size: 14px; color: var(--text-secondary); font-weight: 700; align-items: center; }
.th-name { text-align: right; padding-right: 40px; }
.th-val { text-align: center; }
.dmg-table-body { padding: 5px 0; }
.dmg-table-row { display: grid; grid-template-columns: 4fr 3fr 3fr; align-items: center; padding: 6px 12px; }
.dmg-table-row:nth-child(even) { background: rgba(255, 255, 255, 0.02); }
.td-name { font-size: 14px; color: var(--text-primary); font-weight: 500; display: flex; align-items: center; justify-content: flex-end; padding-right: 40px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; position: relative; }
.td-name::before { content: ""; display: block; width: 4px; height: 4px; border-radius: 50%; background: var(--element-primary); margin-right: 8px; box-shadow: 0 0 5px var(--element-primary); flex-shrink: 0; }
.td-val { text-align: center; font-family: var(--font-number); font-weight: 700; font-size: 16px; color: var(--text-primary); }
.td-val.crit { color: #ffd700; }
.td-val.expect { color: var(--element-primary); }
.copyright {
  font-size: 10px;
  color: #8a8a8a;
  padding: 4px 0 2px;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 4px;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.45);
  margin: -25px 0 0;
  line-height: 1.5;
  position: relative;
  z-index: 5;
}
.copyright .highlight { color: #b8860b; font-weight: bold; }
@media (max-width: 760px) {
  .page-shell { width: 100%; margin: 0; }
  .json-panel { display: none; }
}
"""


def _render_template_body(
    record: dict[str, Any],
    entity: str,
    *,
    template: str,
    image_url: str,
    background_url: str,
    icon_url: str,
) -> str:
    if template not in TEMPLATE_LABELS:
        template = "ams_profile"
    return render_ams_profile_panel(
        record,
        entity,
        image_url=image_url,
        background_url=background_url,
        icon_url=icon_url,
    )


def render_ams_profile_panel(
    record: dict[str, Any],
    entity: str = "ships",
    *,
    image_url: str = "",
    background_url: str = "",
    icon_url: str = "",
) -> str:
    raw_fields = _raw_fields(record)
    name = _text(record.get("name") or raw_fields.get("名称") or "未命名")
    entity_label = ENTITY_LABELS.get(entity, entity)
    rarity = _text(record.get("rarity") or raw_fields.get("稀有度") or raw_fields.get("星级") or "-")
    role_type = _text(
        record.get("ship_type")
        or record.get("equipment_type")
        or record.get("augment_type")
        or raw_fields.get("舰种")
        or raw_fields.get("类型")
        or entity_label
    )
    nation = _text(record.get("nation") or raw_fields.get("阵营") or raw_fields.get("所属") or "AzurLane")
    armor = _text(record.get("armor") or raw_fields.get("装甲") or raw_fields.get("护甲") or "-")
    level = _text(raw_fields.get("等级") or raw_fields.get("满级") or "120")
    limit_break = _text(raw_fields.get("突破") or raw_fields.get("改造") or "满破")

    portrait_url = _asset_ref(
        image_url
        or _find_asset_url(record, "portrait")
        or _find_asset_url(record, "card")
        or _find_asset_url(record, "icon")
        or icon_url
    )
    background_ref = _asset_ref(background_url or portrait_url)
    portrait_style = f"background-image:url('{_escape_attr(portrait_url)}')" if portrait_url else ""
    background_style = f"--render-bg-image:url('{_escape_attr(background_ref)}')" if background_ref else ""
    theme_class = _theme_class(nation)

    skills = _collect_skills(record)
    attributes = _collect_attributes(record, entity)
    equipment_slots = _collect_equipment_slots(record)
    attr_rows = _render_attribute_rows(attributes)
    equipment_cards = _render_equipment_cards(equipment_slots, role_type)
    skill_cards = _render_skill_cards(skills)

    return f"""
<section class="mobile-render ams-render {theme_class}">
  <div class="container" style="{background_style}">
    <div class="main-content">
      <div class="top-area">
        <div class="pile-card"><div class="role-pile is-custom" style="{portrait_style}"></div></div>
        <div class="left-column"></div>
        <div class="right-column">
          <div class="role-info-group right-aligned">
            <div class="role-name">{_escape(name)}</div>
            <div class="role-meta-row">
              <span class="meta-tag rarity-tag">{_escape(rarity)}</span>
              <span class="meta-tag type-tag">{_escape(role_type)}</span>
              <span class="meta-tag level-tag">Lv.{_escape(level)}</span>
            </div>
          </div>
          <div class="card attribute-card"><div class="attr-grid">{attr_rows}</div></div>
        </div>
      </div>
      <div class="bottom-area">
        {equipment_cards}
        {skill_cards}
      </div>
      <div class="copyright">Created by <span class="highlight">AzurLaneUID</span> · ams-plugin profile-detail replica</div>
    </div>
  </div>
</section>
""".strip()


def _render_top_skills(skills: list[dict[str, str]]) -> str:
    visible = skills[:5]
    if not visible:
        visible = [{"name": f"技能{i}", "desc": "", "icon_url": ""} for i in range(1, 6)]
    items: list[str] = []
    for index, skill in enumerate(visible, 1):
        icon_url = skill.get("icon_url") or ""
        if icon_url:
            icon = f"<div class='icon-img' style=\"background-image:url('{_escape_attr(icon_url)}')\"></div>"
        else:
            icon = "<div class='icon-fallback'>✦</div>"
        items.append(
            "<div class='skill-item-capsule'>"
            f"<div class='skill-icon-circle'>{icon}<div class='circle-lv'>{index}</div></div>"
            "</div>"
        )
    return "".join(items)


def _render_attribute_rows(attributes: list[tuple[str, str]]) -> str:
    if not attributes:
        attributes = [("稀有度", "-"), ("舰种", "-"), ("阵营", "-")]
    rows: list[str] = []
    for label, value in attributes[:13]:
        badge = _escape(label[:1] or "·")
        rows.append(
            "<div class='attr-row'>"
            f"<div class='attr-icon'><span>{badge}</span></div>"
            f"<div class='attr-label'>{_escape(label)}</div>"
            f"<div class='attr-val'>{_escape(value)}</div>"
            "</div>"
        )
    return "".join(rows)


def _render_chain_nodes(count: int) -> str:
    return "".join(
        f"<div class='chain-icon-circle {'on' if index <= count else 'off'}'>{index}</div>" for index in range(1, 7)
    )


def _render_meta_cards(rows: list[tuple[str, str]]) -> str:
    cards: list[str] = []
    for index, (label, value) in enumerate(rows[:3], 1):
        cards.append(
            "<div class='echo-card compact'>"
            "<div class='echo-head'>"
            f"<div class='echo-icon'><span class='text-icon'>{_escape(label[:1] or str(index))}</span></div>"
            f"<span class='echo-lv'>#{index}</span>"
            f"<div class='echo-title-row'><div class='echo-name'>{_escape(label)}</div></div>"
            f"<div class='echo-cost'>{_escape(value)}</div>"
            "</div>"
            "<div class='echo-props'>"
            f"<div class='prop-row main'><span class='p-icon'></span><div class='p-name'>字段</div><div class='p-val grade-s'>{_escape(label)}</div></div>"
            f"<div class='prop-row sub'><span class='p-dot'></span><div class='p-name'>值</div><div class='p-val'>{_escape(value)}</div></div>"
            "</div></div>"
        )
    return "".join(cards)


def _render_equipment_cards(slots: list[dict[str, str]], fallback_type: str) -> str:
    if not slots:
        slots = [
            {"label": "装备槽", "type": fallback_type or "-", "count": "-", "efficiency": "-"},
            {"label": "配置", "type": "待解析", "count": "-", "efficiency": "-"},
            {"label": "效率", "type": "Wiki 字段", "count": "-", "efficiency": "-"},
        ]
    cards: list[str] = []
    for index, slot in enumerate(slots[:3], 1):
        label = slot.get("label") or f"装备{index}"
        typ = slot.get("type") or "-"
        count = slot.get("count") or "-"
        efficiency = slot.get("efficiency") or "-"
        cards.append(
            "<div class='echo-card'>"
            "<div class='echo-head'>"
            f"<div class='echo-icon'><span class='text-icon'>{index}</span></div>"
            f"<span class='echo-lv'>{_escape(efficiency)}</span>"
            f"<div class='echo-title-row'><div class='echo-name'>{_escape(typ)}</div></div>"
            f"<div class='echo-cost'>{_escape(label)}</div>"
            "</div>"
            "<div class='echo-props'>"
            f"<div class='prop-row main'><span class='p-icon'></span><div class='p-name'>装备类型</div><div class='p-val grade-s'>{_escape(typ)}</div></div>"
            f"<div class='prop-row sub'><span class='p-dot'></span><div class='p-name'>满破武器数</div><div class='p-val'>{_escape(count)}</div></div>"
            f"<div class='prop-row sub'><span class='p-dot'></span><div class='p-name'>满破效率</div><div class='p-val'>{_escape(efficiency)}</div></div>"
            "</div></div>"
        )
    return "".join(cards)


def _render_skill_cards(skills: list[dict[str, str]]) -> str:
    cards: list[str] = []
    for index, skill in enumerate(skills[:3], 1):
        name = skill.get("name") or f"技能{index}"
        desc = skill.get("desc") or "-"
        icon_url = skill.get("icon_url") or ""
        if icon_url:
            icon = f"background-image:url('{_escape_attr(icon_url)}')"
            icon_node = f"<div class='skill-icon-visual' style=\"{icon}\"></div>"
        else:
            icon_node = "<div class='skill-icon-visual fallback'><span>技</span></div>"
        cards.append(
            "<div class='echo-card skill-detail'>"
            "<div class='skill-icon-panel'>"
            f"<span class='skill-lv-badge'>Lv.{index}</span>{icon_node}"
            "</div>"
            "<div class='skill-body'>"
            f"<div class='skill-title-row'><div class='skill-name'>{_escape(name)}</div><div class='skill-kind'>Skill</div></div>"
            f"<div class='skill-desc'>{_escape(desc)}</div>"
            "</div>"
            "</div>"
        )
    return "".join(cards)


def _render_data_table(rows: list[tuple[str, str]]) -> str:
    if not rows:
        return ""
    selected = rows[:8]
    body = "".join(
        "<div class='dmg-table-row'>"
        f"<div class='td-name'>{_escape(label)}</div>"
        f"<div class='td-val crit'>{_escape(value)}</div>"
        "<div class='td-val expect'>Wiki</div>"
        "</div>"
        for label, value in selected
    )
    return (
        "<div class='damage-container'>"
        "<div class='dmg-table-header'><div class='th-name'>资料字段</div><div class='th-val'>当前值</div><div class='th-val'>来源</div></div>"
        f"<div class='dmg-table-body'>{body}</div>"
        "</div>"
    )


def _collect_skills(record: dict[str, Any]) -> list[dict[str, str]]:
    raw_fields = _raw_fields(record)
    skills: list[dict[str, str]] = []
    for index in range(1, 8):
        name = _first_raw(
            raw_fields,
            f"技能{index}名",
            f"技能名{index}",
            f"技能{index}名称",
            f"技能{index}",
        )
        desc = _first_raw(
            raw_fields,
            f"技能{index}描述",
            f"技能描述{index}",
            f"技能{index}效果",
            f"技能{index}",
        )
        if desc == name:
            desc = ""
        icon = _find_skill_icon_url(record, index, name)
        if name or desc or icon:
            skills.append({"name": name or f"技能{index}", "desc": desc, "icon_url": icon})
    return skills


def _collect_attributes(record: dict[str, Any], entity: str) -> list[tuple[str, str]]:
    raw_fields = _raw_fields(record)
    rows: list[tuple[str, str]] = []
    for key in SHIP_ATTRIBUTE_KEYS:
        value = _first_raw(raw_fields, key, f"满级{key}", f"{key}值", f"属性{key}")
        if value:
            rows.append((key, value))
    if rows:
        return rows
    for key, label in PRIMARY_FIELDS.get(entity, ()):
        value = _text(record.get(key))
        if value:
            rows.append((label, value))
    return rows


def _collect_equipment_slots(record: dict[str, Any]) -> list[dict[str, str]]:
    raw_fields = _raw_fields(record)
    slots: list[dict[str, str]] = []
    for index in range(1, 6):
        cn = _CHINESE_SLOT_NUMBERS[index]
        slot_type = _first_raw(
            raw_fields, f"{index}号槽装备类型", f"{cn}号槽装备类型", f"装备槽{index}类型", f"槽位{index}装备类型"
        )
        count = _first_raw(raw_fields, f"{index}号槽满破武器数", f"{cn}号槽满破武器数", f"装备槽{index}满破武器数")
        efficiency = _first_raw(
            raw_fields,
            f"{index}号槽装备效率满破",
            f"{cn}号槽装备效率满破",
            f"装备槽{index}效率",
            f"装备槽{index}满破效率",
        )
        if slot_type or count or efficiency:
            slots.append(
                {
                    "label": _SLOT_LABELS.get(index, f"{index}号位"),
                    "type": slot_type or "-",
                    "count": count or "-",
                    "efficiency": efficiency or "-",
                }
            )
    return slots


def _collect_profile_rows(record: dict[str, Any], entity: str) -> list[tuple[str, str]]:
    raw_fields = _raw_fields(record)
    rows: list[tuple[str, str]] = []
    for key, label in PRIMARY_FIELDS.get(entity, ()):
        value = _text(record.get(key))
        if value:
            rows.append((label, value))
    preferred = (
        "装甲",
        "建造时间",
        "获得方式",
        "画师",
        "声优",
        "编号",
        "初始星级",
        "分类",
        "章节",
        "关卡类型",
    )
    existing = {label for label, _ in rows}
    for key in preferred:
        value = _text(raw_fields.get(key))
        if value and key not in existing:
            rows.append((key, value))
            existing.add(key)
    if not rows:
        for key, value in list(raw_fields.items())[:8]:
            rows.append((_text(key), _text(value)))
    return rows


def _completion_score(
    record: dict[str, Any],
    skills: list[dict[str, str]],
    attributes: list[tuple[str, str]],
    equipment_slots: list[dict[str, str]],
) -> int:
    score = 45
    if record.get("name"):
        score += 8
    if _find_asset_url(record, "portrait") or _find_asset_url(record, "icon"):
        score += 12
    score += min(15, len(attributes) * 2)
    score += min(12, len(skills) * 4)
    score += min(8, len(equipment_slots) * 3)
    return min(score, 100)


def _find_asset_url(record: dict[str, Any], kind: str) -> str:
    assets = record.get("assets")
    if not isinstance(assets, list):
        return ""
    normalized_kind = kind.lower()
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        asset_kind = _text(asset.get("kind")).lower()
        if asset_kind == normalized_kind and asset.get("image_url"):
            return _text(asset.get("image_url"))
    if kind == "portrait":
        for fallback in ("ship", "standing", "card", "icon"):
            url = _find_asset_url(record, fallback)
            if url:
                return url
    return ""


def _find_skill_icon_url(record: dict[str, Any], index: int, skill_name: str = "") -> str:
    assets = record.get("assets")
    if not isinstance(assets, list):
        return ""
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        if _text(asset.get("kind")) != "skill_icon":
            continue
        if int(asset.get("skill_index") or 0) == index and asset.get("image_url"):
            return _asset_ref(_text(asset.get("image_url")))
    if skill_name:
        normalized = _normalize_asset_name(skill_name)
        for asset in assets:
            if not isinstance(asset, dict) or not asset.get("image_url"):
                continue
            path = _normalize_asset_name(_text(asset.get("path")))
            if normalized and normalized in path:
                return _asset_ref(_text(asset.get("image_url")))
    return ""


def _asset_ref(value: str) -> str:
    value = _text(value).strip()
    if not value:
        return ""
    if re.match(r"^(?:https?:|data:|file:|/)", value, re.IGNORECASE):
        return value
    return "/asset?path=" + quote(value)


def _theme_class(nation: str) -> str:
    if any(token in nation for token in ("皇家", "鸢尾", "维希")):
        return "theme-royal"
    if any(token in nation for token in ("白鹰", "北方")):
        return "theme-eagle"
    if any(token in nation for token in ("重樱", "撒丁")):
        return "theme-sakura"
    if any(token in nation for token in ("铁血", "META")):
        return "theme-iron"
    if any(token in nation for token in ("东煌", "龙")):
        return "theme-dragon"
    return "theme-royal"


def _record_for_preview_json(record: dict[str, Any]) -> dict[str, Any]:
    preview = dict(record)
    assets = preview.get("assets")
    if isinstance(assets, list):
        preview["assets"] = assets[:24]
        if len(assets) > 24:
            preview["assets_truncated"] = len(assets) - 24
    raw_fields = preview.get("raw_fields")
    if isinstance(raw_fields, dict) and len(raw_fields) > 80:
        preview["raw_fields"] = dict(list(raw_fields.items())[:80])
        preview["raw_fields_truncated"] = len(raw_fields) - 80
    return preview


def _raw_fields(record: dict[str, Any]) -> dict[str, Any]:
    raw_fields = record.get("raw_fields")
    return raw_fields if isinstance(raw_fields, dict) else {}


def _first_raw(raw_fields: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = _text(raw_fields.get(key))
        if value:
            return value
    return ""


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        return "、".join(_text(item) for item in value if _text(item))
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value).strip()


def _normalize_asset_name(value: str) -> str:
    return re.sub(r"\s+", "_", value.strip().lower())


def _escape(value: Any) -> str:
    return html.escape(_text(value), quote=False)


def _escape_attr(value: Any) -> str:
    return html.escape(_text(value), quote=True)
