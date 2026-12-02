from asyncio import to_thread
from urllib.parse import quote
from typing_extensions import TypedDict, NotRequired

import aiohttp
from pydantic import JsonValue, TypeAdapter, ValidationError

from .api import WIKI_PAGE_API, WIKI_IMAGE_API, REQUEST_TIMEOUT, WIKI_SEARCH_API, AZUR_LANE_WIKI_BASE_URL
from ..wiki_data import wiki_data


class WikiSourceError(RuntimeError):
    """Wiki 来源故障；消息可直接返回用户，不包含请求地址。"""


class WikiImage(TypedDict):
    name: str
    hash: str
    path: str
    wiki_url: NotRequired[str]
    record: NotRequired[dict[str, JsonValue]]


class WikiResult(TypedDict):
    status: int
    data: list[WikiImage]


_JSON = TypeAdapter(JsonValue)
_RESULT = TypeAdapter(WikiResult)


class BaseALApi:
    def __init__(self) -> None:
        self.session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(
                headers={"User-Agent": "AzurLaneUID/0.1 (+https://github.com/Genshin-bots/gsuid_core)"},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            )
        return self.session

    async def _request(self, url: str) -> JsonValue:
        try:
            session = await self._get_session()
            async with session.get(url) as response:
                if response.status != 200:
                    raise WikiSourceError(f"Wiki 来源请求失败（HTTP {response.status}），请稍后重试。")
                data = _JSON.validate_json(await response.read())
        except TimeoutError as exc:
            raise WikiSourceError("Wiki 来源请求超时，请稍后重试。") from exc
        except aiohttp.ClientError as exc:
            raise WikiSourceError("Wiki 来源连接失败，请稍后重试。") from exc
        except ValidationError as exc:
            raise WikiSourceError("Wiki 来源返回了无效数据，请稍后重试。") from exc
        if isinstance(data, dict) and "error" in data:
            error = data["error"]
            if isinstance(error, dict) and "code" in error and error["code"] == "missingtitle":
                return data
            raise WikiSourceError("Wiki 来源报告接口错误，请稍后重试。")
        return data

    async def _search_wiki(self, name: str) -> list[str]:
        data = await self._request(WIKI_SEARCH_API.format(quote(name, safe="")))
        if not isinstance(data, list) or len(data) < 2 or not isinstance(data[0], str):
            raise WikiSourceError("Wiki 搜索返回格式无效，请稍后重试。")
        names = data[1]
        if not isinstance(names, list) or any(not isinstance(item, str) for item in names):
            raise WikiSourceError("Wiki 搜索返回格式无效，请稍后重试。")
        return [item for item in names if isinstance(item, str)]

    async def _get_page_images(self, name: str) -> list[str] | None:
        data = await self._request(WIKI_PAGE_API.format(quote(name, safe="")))
        if isinstance(data, dict) and "error" in data:
            error = data["error"]
            if isinstance(error, dict) and "code" in error and error["code"] == "missingtitle":
                return None
        page = data["parse"] if isinstance(data, dict) and "parse" in data else None
        images = page["images"] if isinstance(page, dict) and "images" in page else None
        if not isinstance(images, list) or any(not isinstance(item, str) for item in images):
            raise WikiSourceError("Wiki 页面返回格式无效，请稍后重试。")
        return [item for item in images if isinstance(item, str)]

    async def _get_image_url(self, name: str) -> str | None:
        data = await self._request(WIKI_IMAGE_API.format(quote(f"File:{name}", safe="")))
        query = data["query"] if isinstance(data, dict) and "query" in data else None
        pages = query["pages"] if isinstance(query, dict) and "pages" in query else None
        if not isinstance(pages, dict) or not pages:
            raise WikiSourceError("Wiki 图片返回格式无效，请稍后重试。")
        for page in pages.values():
            if isinstance(page, dict) and "missing" in page:
                continue
            info = page["imageinfo"] if isinstance(page, dict) and "imageinfo" in page else None
            if not isinstance(info, list) or not info or not isinstance(info[0], dict):
                raise WikiSourceError("Wiki 图片返回格式无效，请稍后重试。")
            url = info[0]["url"] if "url" in info[0] else None
            if not isinstance(url, str) or not url.startswith(("https://", "http://")):
                raise WikiSourceError("Wiki 图片地址无效，请稍后重试。")
            return url
        return None

    async def _get_index(self, entity: str, name: str, label: str) -> WikiResult | int:
        local = await to_thread(wiki_data.to_api_result, entity, name)
        if local:
            return _RESULT.validate_python(local)
        names = await self._search_wiki(name)
        if not names:
            return -1
        title = names[0]
        images = await self._get_page_images(title)
        if images is None:
            return -1
        preferred = next(
            (image for image in images if any(key in image.lower() for key in ("立绘", "头像", "图标", "icon", label))),
            images[0] if images else None,
        )
        url = await self._get_image_url(preferred) if preferred is not None else None
        return {"status": 200, "data": [{"name": title, "hash": title.replace(" ", "_"), "path": url or ""}]}

    async def get_wiki_ship_index(self, name: str) -> WikiResult | int:
        return await self._get_index("ship", name, "舰船")

    async def get_wiki_equipment_index(self, name: str) -> WikiResult | int:
        return await self._get_index("equipment", name, "装备")

    async def get_wiki_augment_index(self, name: str) -> WikiResult | int:
        return await self._get_index("augment", name, "兵装")

    async def search_ship(self, name: str) -> dict[str, JsonValue] | None:
        result = await self.get_wiki_ship_index(name)
        if isinstance(result, int):
            return None
        item = result["data"][0]
        return {
            "name": item["name"],
            "type": "",
            "rarity": "",
            "faction": "",
            "stats": {},
            "skills": [],
            "description": "",
            "image_url": item["path"],
        }

    async def search_equipment(self, name: str) -> dict[str, JsonValue] | None:
        result = await self.get_wiki_equipment_index(name)
        if isinstance(result, int):
            return None
        item = result["data"][0]
        return {
            "name": item["name"],
            "type": "",
            "rarity": "",
            "stats": {},
            "description": "",
            "image_url": item["path"],
        }

    async def search_augment(self, name: str) -> dict[str, JsonValue] | None:
        result = await self.get_wiki_augment_index(name)
        if isinstance(result, int):
            return None
        item = result["data"][0]
        return {
            "name": item["name"],
            "title": item["name"],
            "description": "",
            "image_url": item["path"],
            "url": f"{AZUR_LANE_WIKI_BASE_URL}/{quote(item['name'], safe='')}",
        }

    async def close(self) -> None:
        if self.session is not None and not self.session.closed:
            await self.session.close()
