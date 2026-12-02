from asyncio import to_thread

from PIL import Image

from gsuid_core.utils.image.convert import convert_img

from ..utils.api import SOME_URL, WikiSourceError, get_equipment_data
from ..utils.download import download_file
from ..utils.wiki_data import wiki_data
from ..utils.wiki_query import resolve_image_name
from ..utils.wiki_render import render_wiki_record_image
from ..utils.resource_path import EQUIPMENT_PATH


async def get_equipment_img(name: str) -> bytes | str | None:
    name, error = await to_thread(resolve_image_name, "equipments", name)
    if error:
        return error

    rendered = await render_wiki_record_image("equipments", name)
    if rendered:
        return rendered

    try:
        data = await get_equipment_data(name)
    except WikiSourceError as exc:
        return str(exc)
    if isinstance(data, int):
        return None

    if data.get("status") != 200:
        return None

    equipment_data = data["data"][0]
    pic_name = equipment_data["hash"]
    record = equipment_data.get("record")
    local = wiki_data.local_asset_path(record) if isinstance(record, dict) else None
    if local is not None:
        try:
            with Image.open(local) as image:
                return await convert_img(image.copy())
        except OSError:
            pass

    # 如果path是完整URL，直接使用；否则拼接SOME_URL
    path = equipment_data["path"]
    if not path:
        return None
    if path.startswith("http"):
        url = path
    else:
        url = SOME_URL + path

    img = await download_file(url, EQUIPMENT_PATH, f"{pic_name}.png")

    if isinstance(img, Image.Image):
        return await convert_img(img)

    return None
