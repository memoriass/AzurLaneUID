import re
import json
from html import unescape
from typing import Sequence, TypedDict
from pathlib import Path


class Details(TypedDict):
    cap: str
    siren: str
    slots: list[tuple[str, str, tuple[str, ...], list[tuple[str, str]]]]
    stats: list[tuple[str, str, str]]
    growth: list[tuple[str, Sequence[str]]]
    extra: list[tuple[str, str]]


# These are sample page caches. Both ID and title must match the release.
pages = {
    "683": "1876b99c",
    "51856": "96a4620a",
    "133982": "3bb6cb38",
    "697": "0da74823",
    "88383": "9f975a67",
    "849": "e8ac5b41",
    "885": "f11be72d",
}


def values(pattern: str, text: str) -> tuple[str, ...]:
    match = re.search(pattern, text)
    if not match:
        raise ValueError(pattern)
    return match.groups()


def get_details(wiki: Path, key: str, title: str, family: str) -> Details:
    (path,) = (wiki / "data/cache").glob(pages[key] + "*.json")
    page = json.loads(path.read_text("utf8"))["parse"]
    if str(page["pageid"]) != key or page["title"] != title:
        raise ValueError(title)
    html = page["text"].split("适用舰种", 1)[0]
    text = " ".join(unescape(re.sub(r"<[^>]*>", " ", html)).split())
    cap, siren = values(r"获得此属性 强化\+(\d+) (\d+%)", text)
    info: Details = {"cap": cap, "siren": siren, "slots": [], "stats": [], "growth": [], "extra": []}
    rate = r" 初始 ([\d.]+)s/轮 强化\+10\(满\) ([\d.]+)s/轮"
    hp = r" 初始 (\d+) 强化\+10 (\d+) 强化\+" + cap + r" (\d+)"
    if family == "aircraft":
        base, payload = text.split("挂载武器 ", 1)
        payload, plane = payload.split("装备参数", 1)
        launch = values("标准射速" + rate, base)
        durability = values("舰载机耐久" + hp, plane)
        (speed,) = values(r"舰载机航速 (\d+)", plane)
        (evasion,) = values(r"舰载机回避上限 ([\d.]+)", plane)
        (aviation,) = values(r"航空 (\d+)", base)
        info["stats"] = [
            ("航空", "+" + aviation, ""),
            ("起飛週期", launch[1], "秒"),
            ("機體耐久", durability[1], ""),
            ("航速", speed, ""),
        ]
        info["growth"] = [("機體耐久", durability), ("起飛週期", [f"{x} 秒" for x in launch])]
        if "迎击标准射速" in base:
            intercept = values("迎击标准射速" + rate, base)
            info["growth"].append(("迎擊週期", [f"{x} 秒" for x in intercept]))
        info["extra"] = [("迴避上限", evasion)]
        for block in re.split(r" (?=\d+ [xX×] )", payload.strip()):
            qty, label, body = values(r"^(\d+) [xX×] (.+?) ((?:单发)?伤害 .+)", block)
            damage = values("伤害" + hp, body)
            if "标准射速" in body:
                cycle = values("标准射速" + rate, body)
                radius, arc = values(r"机枪射程 (\d+) 机枪射角 (\d+)", body)
                rows = [("週期", cycle[1] + " 秒"), ("射程", radius), ("射角", arc + "°")]
            else:
                radius, spread, armor = values(r"伤害范围 (\d+) 散布范围 (\S+) 对甲比例 (\S+)", body)
                rows = [("範圍", radius), ("散布", spread.replace("*", " × ")), ("對甲", armor.replace("-", " / "))]
            info["slots"].append((qty, label, damage, rows))
    elif family == "gun":
        damage = values(r"伤害 初始 (\S+) 强化\+10\(满\) (\S+)", text)
        cycle = values("标准射速" + rate, text)
        (fire,) = values(r"炮击 (\d+)", text)
        corr, end = values(r"强化\+11前 (\d+%) 强化\+\d+ (\d+%)", text)
        info["stats"] = [
            ("炮擊", "+" + fire, ""),
            ("標準射速", cycle[1], "秒"),
            ("每輪傷害", damage[1], ""),
            ("傷害修正", corr, ""),
        ]
        info["growth"] = [
            ("每輪傷害", damage),
            ("標準射速", [x + " 秒" for x in cycle]),
            ("傷害修正", [corr, corr, end]),
        ]
        info["extra"] = [("屬性效率", values(r"属性效率 (\d+%)", text)[0])]
    else:
        for name in ["航空", "耐久"]:
            if name + " 初始" in text:
                row = values(name + hp, text)
                info["stats"].append((name, "+" + row[1], ""))
                info["growth"].append((name, ["+" + x for x in row]))
        info["extra"] = []
    info["extra"].append(("大型作戰塞壬增傷", f"+{cap} 時　+{siren}"))
    return info


def obtain(items: list[str]) -> list[tuple[str, list[str]]]:
    groups = {}
    for line in items:
        parts = re.split(r"(?:^| )((?:科技箱|常规海域|活动海域|其他))：", line)
        for label, details in zip(parts[1::2], parts[2::2]):
            for raw in details.split():
                name, value = label, raw
                if raw.startswith("作战档案"):
                    name, value = "作战档案", raw[4:]
                elif label == "常规海域":
                    name, value = "主线海域", raw.split("：")[-1]
                elif label == "其他" and "复刻" in raw:
                    name = "活动记录"
                groups.setdefault(name, []).append(value.replace("：", " "))
    return [
        (name, groups[name])
        for name in ["科技箱", "主线海域", "作战档案", "活动记录", "活动海域", "其他"]
        if name in groups
    ]
