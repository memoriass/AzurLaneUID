import re
import json
from typing import TypedDict, NamedTuple
from pathlib import Path
from collections.abc import Callable

from jinja2 import Environment


class Stage(TypedDict):
    stage_name: str
    map_image: str
    source_page_id: str
    chapter: str
    info_rows: dict[str, str]
    drop_table: dict[str, str]


class Asset(TypedDict):
    kind: str
    path: str


class IconRecord(TypedDict):
    assets: list[Asset]


class Route(NamedTuple):
    code: str
    title: str
    spawn: str
    level: str


SAMPLES = {
    "3-4": (("飞龙", "陆奥"), "旗艦會在右側出現。道中若需補給，可在 F2 補充彈藥，再前往 H 列。"),
    "12-4": (("鸟海", "摩耶"), "鳥海定點開火，摩耶會繞圈移動。建議先擊沉耐久較低的摩耶，再集中火力對付鳥海。"),
}
LABELS = {
    "双联100mm98式高射炮": "双联100mm|98式高射炮",
    "76mm高射炮(白鹰)": "76mm高射炮|（白鹰）",
    "127mm连装高射炮": "127mm|连装高射炮",
}


def field(pattern: str, value: str) -> str:
    match = re.search(pattern, value)
    if not match:
        raise ValueError(f"海域样本字段不匹配 {pattern}：{value[:80]}")
    return match[1]


def build_stages(
    output: Path,
    env: Environment,
    objects: dict[str, str],
    read_asset: Callable[[str], bytes],
    save_asset: Callable[[str], str],
    repair_codes: list[str],
) -> list[Route]:
    template = env.get_template("stage.jinja")
    records = {
        (path.split("/")[0], Path(path).stem): path
        for path in objects
        if path.startswith(("ships/", "equipments/")) and path.endswith(".json")
    }
    main = {
        Path(path).stem.split("：")[0]: path
        for path in objects
        if path.startswith("stages/") and "/主线/" in path and path.endswith(".json")
    }

    def icon(entity: str, name: str) -> str:
        if entity == "equipments" and (entity, name) not in records:
            return ""
        record: IconRecord = json.loads(read_asset(records[entity, name]))
        kind = "ship_icon" if entity == "ships" else "equipment_icon"
        return save_asset(next(a["path"] for a in record["assets"] if a["kind"] == kind))

    routes: list[Route] = []
    for code in sorted(set(repair_codes) | SAMPLES.keys(), key=lambda s: tuple(map(int, s.split("-")))):
        stage: Stage = json.loads(read_asset(main[code]))
        rows, drops = stage["info_rows"], stage["drop_table"]
        (output / f"{code}.jpg").write_bytes(read_asset(stage["map_image"]))
        boss = rows["BOSS位置 阵容 等级 经验"]
        level = field(r"(\d+)\s*：\s*\d+\s*$", boss)
        spawn = field(r"(\d+)次战斗", rows["旗舰刷新"])
        plans = drops["图纸"].split("、")
        if code in repair_codes:
            if "维修工具T3" not in plans:
                raise ValueError(f"{code} 掉落表与维修工具 T3 来源不一致")
            routes.append(Route(code, stage["stage_name"], spawn, level))
        if code not in SAMPLES:
            continue
        names, tip = SAMPLES[code]
        if not all(name in boss for name in names):
            raise ValueError(f"{code} 旗舰阵容已变更")
        blueprints: list[tuple[str, str, str]] = []
        for plan in plans:
            tier = field(r"(T\d+)$", plan)
            label = plan.removesuffix(tier)
            blueprints.append((LABELS[label] if label in LABELS else label, tier, icon("equipments", plan)))
        air, repeat = re.findall(r"我方制空值推荐：\s*(\d+)", rows["制空值"])
        html = template.render(
            code=code,
            theme="neutral",
            title=stage["stage_name"],
            chapter=stage["chapter"],
            page=stage["source_page_id"],
            stats=[
                ("指揮官等級", field(r"(\d+)级", rows["开放等级"]), "級"),
                ("免伏擊偵查值", field(r"(\d+)移除", rows["侦查值"]), ""),
                ("推薦制空值", air, ""),
                ("周回推薦制空值", repeat, ""),
            ],
            level=field(r"(\d+)", rows["敌舰等级 经验+"]),
            sub=rows["潜艇起点"],
            bosslv=level,
            bosses=[(name, icon("ships", name)) for name in names],
            locations="  /  ".join(re.findall(r"[A-Z]\d+", boss)),
            spawn=spawn,
            needed=field(r"击败(\d+)次旗舰", rows["备注"]),
            battles=field(r"共(\d+)战", rows["备注"]),
            count=field(r"0/(\d+)", rows["三星条件"]),
            tip=tip,
            plans=blueprints,
            drops=[(key, value.split("、")) for key, value in drops.items() if key != "图纸"],
        )
        (output / f"{code}.html").write_text(html, encoding="utf-8")
    return routes
