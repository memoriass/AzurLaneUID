from __future__ import annotations

import json
import asyncio
import urllib.request
from pathlib import Path
from urllib.parse import quote

from aluid_wiki_data.config import get_default_config
from aluid_wiki_data.preview_server import api_page
from aluid_wiki_data.preview_renderer import render_record_page

OUT_DIR = Path("aluid_wiki_data/releases/previews")
HTML_PATH = OUT_DIR / "perseus_ams_profile_preview.html"
JSON_PATH = OUT_DIR / "perseus_ams_profile_record.json"
IMAGE_PATH = OUT_DIR / "perseus_portrait.jpg"


def _local_asset_url(path: Path) -> str:
    return "file:///" + quote(str(path.resolve()).replace("\\", "/"), safe="/:")


async def main() -> None:
    data = await api_page(get_default_config(), {"entity": "ships", "title": "英仙座"})
    record = data["record"]
    portrait_url = ""
    for asset in record.get("assets") or []:
        if isinstance(asset, dict) and asset.get("kind") == "portrait" and asset.get("image_url"):
            portrait_url = str(asset["image_url"])
            break
    if portrait_url:
        request = urllib.request.Request(portrait_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            IMAGE_PATH.write_bytes(response.read())
    local_image_url = _local_asset_url(IMAGE_PATH) if IMAGE_PATH.exists() else ""
    html = render_record_page(
        record,
        "ships",
        template="ams_profile",
        image_url=local_image_url,
        background_url=local_image_url,
        screenshot=True,
    )
    HTML_PATH.write_text(html, encoding="utf-8")
    JSON_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "html": str(HTML_PATH),
                "json": str(JSON_PATH),
                "local_image": str(IMAGE_PATH) if IMAGE_PATH.exists() else "",
                "portrait_url": portrait_url,
                "name": record.get("name"),
                "rarity": record.get("rarity"),
                "ship_type": record.get("ship_type"),
                "nation": record.get("nation"),
                "asset_count": len(record.get("assets") or []),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


asyncio.run(main())
