"""主线普通和困难地图的查询范围。"""

import re
from collections.abc import Mapping

from pydantic import JsonValue


def mainline_code(name: str) -> str:
    value = re.split(r"[：:]", name.strip(), maxsplit=1)[0]
    hard = value.startswith("困难")
    value = value.removeprefix("困难")
    match = re.fullmatch(r"([1-9][0-9]*-[1-9][0-9]*)(H|Hard)?", value, re.IGNORECASE)
    if not match:
        return ""
    return match.group(1) + ("Hard" if hard or match.group(2) else "")


def is_mainline_record(record: Mapping[str, JsonValue]) -> bool:
    fields: list[Mapping[str, JsonValue]] = [record]
    for key in ("profile", "cleaned_fields"):
        if key in record and isinstance(record[key], dict):
            fields.append(record[key])
    for field in fields:
        if "stage_family" in field and field["stage_family"] not in (None, "", "主线"):
            return False
        if "source_page" in field and isinstance(field["source_page"], str) and field["source_page"]:
            if not re.fullmatch(r"第[一二三四五六七八九十百0-9]+章", field["source_page"]):
                return False
    for field in fields:
        if "stage_id" in field and isinstance(field["stage_id"], str) and field["stage_id"]:
            return bool(mainline_code(field["stage_id"]))
    return "name" in record and isinstance(record["name"], str) and bool(mainline_code(record["name"]))
