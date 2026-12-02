"""Validate fixed release manifests without network or filesystem writes."""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit, parse_qsl

from .wiki_file_transfer import FileEntry, WikiSyncError

REQUIRED_FILES = ("manifest.json", "ships.json", "equipments.json", "augments.json", "stages.json", "aliases.json")
SUPPORTED_DATA_SCHEMA = {1, 2}
SUPPORTED_PACKAGE_SCHEMA = {1, 2}
JSONValue = str | int | float | bool | None | list["JSONValue"] | dict[str, "JSONValue"]
JSONObject = dict[str, JSONValue]


def _normalize_release_manifest(data: JSONObject) -> JSONObject:
    release = data["release"] if "release" in data else data
    if not isinstance(release, dict):
        raise WikiSyncError("release manifest 格式错误")
    return dict(release)


def _same_release(local_release: JSONObject, remote_release: JSONObject) -> bool:
    version = _release_version(remote_release)
    if not version or _release_version(local_release) != version:
        return False
    local_hash = _release_hash(local_release)
    remote_hash = _release_hash(remote_release)
    return not (local_hash and remote_hash and local_hash != remote_hash)


def _release_hash(release: JSONObject) -> str:
    value = release["zip_sha256"] if "zip_sha256" in release else ""
    return value.strip() if isinstance(value, str) else ""


def _release_version(release: JSONObject) -> str:
    value = release["version"] if "version" in release else ""
    if not value and "data_version" in release:
        value = release["data_version"]
    return value.strip() if isinstance(value, str) else ""


def _validate_release_manifest(release: JSONObject) -> None:
    if "package_schema_version" in release:
        package_schema = _schema_major(release["package_schema_version"])
        if package_schema not in SUPPORTED_PACKAGE_SCHEMA:
            raise WikiSyncError(f"不支持的数据包发布结构版本：{release['package_schema_version']}")
    version = _release_version(release)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", version) or version.lower() == "latest":
        raise WikiSyncError("release manifest 缺少有效的固定版本")


def _file_manifest_url(release: JSONObject, base: str, version: str) -> str:
    value = release["files_manifest_url"] if "files_manifest_url" in release else ""
    if not isinstance(value, str) or not value.strip():
        raise WikiSyncError("发布版本缺少逐文件清单，无法同步")
    url = urljoin(base, value.strip())
    _validate_pinned_url(url, f"/api/releases/{version}/files.json")
    return url


def _validate_pinned_url(url: str, suffix: str) -> None:
    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or not parsed.path.endswith(suffix)
        or parsed.fragment
    ):
        raise WikiSyncError("逐文件接口没有固定到发布版本")


def _validate_file_manifest(data: JSONObject, release: JSONObject, manifest_url: str) -> tuple[list[FileEntry], str]:
    version = _release_version(release)
    if "version" not in data or data["version"] != version:
        raise WikiSyncError("逐文件清单版本与 release manifest 不一致")
    if "format_version" in data and (data["format_version"] != 1 or isinstance(data["format_version"], bool)):
        raise WikiSyncError("不支持的逐文件清单版本")
    if "zip_sha256" in data and _release_hash(release) and data["zip_sha256"] != _release_hash(release):
        raise WikiSyncError("逐文件清单与发布版本的摘要不一致")
    if "files" not in data:
        raise WikiSyncError("逐文件清单缺少 files")
    files = _validate_file_entries(data["files"])
    if "files" in release:
        published = _validate_file_entries(release["files"])
        if sorted(files, key=lambda item: item["name"]) != sorted(published, key=lambda item: item["name"]):
            raise WikiSyncError("逐文件清单与 release manifest 不一致")
    missing = set(REQUIRED_FILES) - {item["name"] for item in files}
    if missing:
        raise WikiSyncError(f"逐文件清单缺少必要文件：{', '.join(sorted(missing))}")

    template = data["file_download_url_template"] if "file_download_url_template" in data else ""
    if not template and "file_download_url_template" in release:
        template = release["file_download_url_template"]
    if not isinstance(template, str) or template.count("{path}") != 1:
        raise WikiSyncError("逐文件清单缺少 file_download_url_template")
    url = urljoin(manifest_url, template)
    _validate_pinned_url(url, f"/api/releases/{version}/file")
    path_values = [value for key, value in parse_qsl(urlsplit(url).query, keep_blank_values=True) if key == "path"]
    if path_values != ["{path}"]:
        raise WikiSyncError("逐文件下载地址缺少 path 参数")
    return files, template


def _validate_file_entries(raw_files: JSONValue) -> list[FileEntry]:
    if not isinstance(raw_files, list) or not raw_files:
        raise WikiSyncError("逐文件清单缺少文件条目")
    files: list[FileEntry] = []
    seen: set[str] = set()
    for item in raw_files:
        if not isinstance(item, dict) or not {"name", "size", "sha256"} <= item.keys():
            raise WikiSyncError("逐文件清单包含无效条目")
        name, size, digest = item["name"], item["size"], item["sha256"]
        if not isinstance(name, str):
            raise WikiSyncError("逐文件清单包含非法路径")
        _safe_member_name(name)
        key = name.casefold()
        if (
            key in seen
            or key == "release.json"
            or isinstance(size, bool)
            or not isinstance(size, int)
            or size < 0
            or not isinstance(digest, str)
            or re.fullmatch(r"[a-fA-F0-9]{64}", digest) is None
        ):
            raise WikiSyncError(f"逐文件清单条目无效：{name}")
        seen.add(key)
        files.append({"name": name, "size": size, "sha256": digest.lower()})
    for name in seen:
        parts = name.split("/")
        if any("/".join(parts[:i]) in seen or "/".join(parts[:i]) == "release.json" for i in range(1, len(parts))):
            raise WikiSyncError(f"逐文件清单包含路径冲突：{name}")
    return files


def _safe_member_name(name: str) -> None:
    parts = name.split("/")
    invalid = '<>:"\\|?*'
    if (
        not name
        or any(char in invalid or ord(char) < 32 for char in name)
        or any(part in {"", ".", ".."} or part.endswith((" ", ".")) for part in parts)
        or any(re.match(r"(?i)^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)", part) for part in parts)
    ):
        raise WikiSyncError(f"逐文件清单包含非法路径：{name}")


def _schema_major(value: JSONValue) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        first = value.strip().split(".", 1)[0]
        if first.isdigit():
            return int(first)
    return None
