from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import Any, Callable

_SNAPSHOT_DIR = Path(__file__).parent
if str(_SNAPSHOT_DIR) not in sys.path:
    sys.path.append(str(_SNAPSHOT_DIR))

from preview_renderer_snapshot_utils import (  # noqa: E402
    asset_ref as _asset_ref,
    escape as _escape,
    escape_attr as _escape_attr,
    find_asset_url as _find_asset_url,
    find_skill_icon_url as _find_skill_icon_url,
    first_raw as _first_raw,
    raw_fields as _raw_fields,
    record_for_preview_json as _record_for_preview_json,
    record_with_resolved_asset_urls as _record_with_resolved_asset_urls,
    text as _text,
    theme_class as _theme_class,
)

ENTITY_LABELS: dict[str, str] = {
    "ships": "舰船",
    "equipments": "装备",
    "augments": "特殊兵装",
    "stages": "关卡",
}

_PREVIEW_CSS_PATH = Path(__file__).with_name("preview_renderer_snapshot.css")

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
    asset_url_resolver: Callable[[str], str] | None = None,
) -> str:
    """渲染完整 HTML 页面，便于浏览器预览或截图。"""

    if asset_url_resolver is not None:
        record = _record_with_resolved_asset_urls(record, asset_url_resolver)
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

    return _PREVIEW_CSS_PATH.read_text(encoding="utf-8")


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
