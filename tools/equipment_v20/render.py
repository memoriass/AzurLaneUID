# /// script
# requires-python = ">=3.11"
# dependencies = ["jinja2", "opencc-python-reimplemented", "playwright", "pillow"]
# ///
import re
import json
import shutil
import argparse
from hashlib import sha256
from pathlib import Path

from PIL import Image
from jinja2 import Environment, StrictUndefined, FileSystemLoader
from opencc import OpenCC
from stages import SAMPLES, build_stages
from details import obtain, get_details
from markupsafe import Markup, escape
from playwright.sync_api import sync_playwright

source = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description="生成海域与装备图鉴样本")
parser.add_argument("--wiki", type=Path, required=True, help="本地 aluid_wiki_data 目录")
parser.add_argument("--output", type=Path, required=True, help="新建预览输出目录")
args = parser.parse_args()
here = args.output.resolve()
wiki = args.wiki.resolve()
release = wiki / "releases"
manifest = json.loads((release / "latest.json").read_text("utf-8"))
objects = {entry["name"]: entry["sha256"] for entry in manifest["files"]}
env = Environment(loader=FileSystemLoader(source), autoescape=True, undefined=StrictUndefined)
env.filters["tc"] = OpenCC("s2t").convert


def skill_text(text: str) -> Markup:
    parts = re.split(r"(\d+(?:\.\d+)?%?(?:（\d+(?:\.\d+)?%?）)?)", text)
    return Markup("").join(Markup("<b>{}</b>").format(part) if i % 2 else escape(part) for i, part in enumerate(parts))


env.filters["skill_text"] = skill_text
card = env.get_template("card.jinja")
themes = {
    "白鹰": ("eagle", "EAGLE UNION"),
    "皇家": ("royal", "ROYAL NAVY"),
    "重樱": ("sakura", "SAKURA EMPIRE"),
    "铁血": ("iron", "IRON BLOOD"),
    "东煌": ("dragon", "DRAGON EMPERY"),
    "北方联合": ("northern", "NORTHERN PARLIAMENT"),
    "撒丁帝国": ("sardegna", "SARDEGNA EMPIRE"),
    "自由鸢尾": ("iris", "IRIS LIBRE"),
    "维希教廷": ("vichya", "VICHYA DOMINION"),
    "飓风": ("tempesta", "TEMPESTA"),
    "META": ("meta", "META"),
    "郁金王国": ("tulip", "KINGDOM OF TULIPA"),
    "联动": ("collab", "COLLABORATION"),
    "其他": ("neutral", "AUXILIARY"),
}
theme_aliases = {"鸢尾教国": "自由鸢尾"}


def read_asset(name: str) -> bytes:
    digest = objects[name]
    data = (release / ".objects" / digest[:2] / digest[2:]).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(name)
    return data


def save_asset(name: str) -> str:
    filename = objects[name][:16] + Path(name).suffix
    (here / filename).write_bytes(read_asset(name))
    return filename


def icon_anchor(path: Path) -> tuple[float, float]:
    """按可见图案的包围盒定位，忽略透明留白和极淡的边缘像素。"""
    with Image.open(path) as image:
        alpha = image.convert("RGBA").getchannel("A")
        bounds = alpha.point([0] * 17 + [255] * 239).getbbox()
        if bounds is None:
            raise ValueError(f"装备图标完全透明或过淡：{path.name}")
        left, top, right, bottom = bounds
        return 50 * (left + right) / image.width, 50 * (top + bottom) / image.height


# 展示順序僅用於樣板，搭配關係和條件來自各艦船的推薦表。
samples = {
    "683": ("企业", "约克城II", "大凤"),
    "51856": ("英仙座", "光辉", "独角兽"),
    "133982": ("企业", "信浓", "皇家方舟"),
    "88383": ("新泽西", "华盛顿", "胡德"),
    "697": ("长门", "厌战", "俾斯麦"),
    "849": ("企业", "英仙座", "信浓"),
    "885": ("拉菲", "海伦娜", "欧根亲王"),
}


def build_gallery() -> list[tuple[str, str, str, list[tuple[str, list[str]]]]]:
    ships = {key: {} for key in samples}
    items = {}
    for path in objects:
        if not path.endswith(".json"):
            continue
        if path.startswith("equipments/"):
            item = json.loads(read_asset(path))
            if item["id"] in samples:
                items[item["id"]] = item
        if not path.startswith("ships/"):
            continue
        s = json.loads(read_asset(path))
        if "equipment_recommendations" not in s:
            continue
        for group in s["equipment_recommendations"]["groups"]:
            for row in group["rows"]:
                if "options" not in row:
                    continue
                for opt in row["options"]:
                    if opt["status"] != "resolved" or opt["target"]["entity"] != "equipments":
                        continue
                    key = opt["target"]["id"]
                    if key not in samples:
                        continue
                    entry = ships[key].setdefault(s["id"], (s, set()))
                    entry[1].add((group["slot"], row["note"]))

    pages = []
    for key, names in samples.items():
        item = items[key]
        icon = save_asset(next(a["path"] for a in item["assets"] if a["kind"] == "equipment_icon"))
        data = item["standard_fields"]["sections"]
        examples = []
        for name in names:
            s, notes = next(v for v in ships[key].values() if v[0]["name"] == name)
            image = save_asset(next(a["path"] for a in s["assets"] if a["kind"] == "ship_icon"))
            by_note = {}
            for slot, note in sorted(notes):
                by_note.setdefault(note, []).append(str(slot))
            conditions = [("、".join(ids), wording[note] if note in wording else note) for note, ids in by_note.items()]
            examples.append((name, s["ship_type"], image, conditions, s["nation"]))
        tier = re.search(r"T\d+$", item["name"])[0]
        title = re.sub(r"(\d+mm|Mk\d+)", r" \1 ", item["name"].removesuffix(tier)).strip()
        gun = item["equipment_category"] == "battleship_gun"
        details = get_details(wiki, key, item["name"], item["equipment_family"])
        faction = data["targeting"]["所属阵营"]
        nation = theme_aliases[faction] if faction in theme_aliases else faction
        theme, code = themes[nation] if nation in themes else themes["联动"]
        targets = "、".join(data["targets"]).replace("主: ", "").split("、")
        sources = obtain(data["obtain_methods"])
        context = dict(
            item=item,
            title=title,
            tier=tier,
            icon=icon,
            anchor=icon_anchor(here / icon),
            targets=targets,
            data=data,
            gun=gun,
            examples=examples,
            total=len(ships[key]),
            sources=sources,
            info=details,
            slots=details["slots"],
            faction=faction,
            code=code,
            theme=theme,
        )
        (here / f"{key}.html").write_text(card.render(**context, routes=[]), encoding="utf-8")
        if key == "885":
            codes = next(group for label, group in sources if label == "主线海域")
            routes = build_stages(here, env, objects, read_asset, save_asset, codes)
            (here / "repair.html").write_text(card.render(**context, routes=routes), encoding="utf-8")
        pages.append((key, title, icon, sources))
        print(key, title, len(ships[key]), examples)
    return pages


wording = {
    "上者下位|萌新最强炮": "新手過渡用",
    "或左边这些功能血装": "可選功能型耐久裝",
    "无以下特殊环境时选": "一般環境",
    "缺舵机萌新的指定双肉装": "缺舵機時搭配耐久裝",
    "鱼雷少道中泛用": "魚雷較少的道中戰",
    "对轻甲或主线/泛用": "輕甲或主線泛用",
}

if __name__ == "__main__":
    here.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source / "assets", here / "assets")
    for filename in ("ui.css", "themes.css", "atlas.css", "atlas.html"):
        shutil.copyfile(source / filename, here / filename)
    (here / "before").mkdir()
    pages = build_gallery()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1520, "height": 1160})
        for key in [*samples, *SAMPLES, "repair"]:
            page.goto((here / f"{key}.html").as_uri())
            page.evaluate("document.fonts.ready")
            page.evaluate("Promise.all([...document.images].map(img => img.decode()))")
            page.locator(".sheet").screenshot(path=here / f"{key}.png", omit_background=True, timeout=90000)
            print(key, page.locator(".sheet").bounding_box())
            if key in ("repair", "683", "885"):
                previous_style = ".sheet:not(.sea) .ground{opacity:.39}.hero:before{opacity:.21}"
                page.add_style_tag(content=previous_style)
                page.locator(".sheet").screenshot(path=here / "before" / f"{key}.png", omit_background=True)
        browser.close()
    (here / "index.html").write_text(env.get_template("gallery.jinja").render(pairs=[pages]), encoding="utf-8")
    (here / "themes.html").write_text(env.get_template("themes.jinja").render(themes=themes), encoding="utf-8")
