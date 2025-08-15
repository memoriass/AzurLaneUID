from typing import Optional

from PIL import Image

from gsuid_core.utils.image.convert import convert_img

from ..utils.alias import convert_alias
from ..utils.api import SOME_URL, get_augment_data
from ..utils.download import download_file
from ..utils.resource_path import AUGMENT_PATH


async def get_augment_img(name: str) -> Optional[bytes]:
    # 使用通用别名转换接口
    name = convert_alias(name, "augment")

    data = await get_augment_data(name)
    if isinstance(data, int):
        return None

    if data.get("status") != 200:
        return None

    augment_data = data["data"][0]
    pic_name = augment_data["hash"]

    # 如果path是完整URL，直接使用；否则拼接SOME_URL
    path = augment_data["path"]
    if path.startswith("http"):
        url = path
    else:
        url = SOME_URL + path

    img = await download_file(url, AUGMENT_PATH, f"{pic_name}.png")

    if isinstance(img, Image.Image):
        return await convert_img(img)

    return None
