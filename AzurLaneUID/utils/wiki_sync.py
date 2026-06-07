from __future__ import annotations

import asyncio
import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import httpx

from gsuid_core.logger import logger

from .al_config import al_config
from .resource_path import WIKI_DATA_PATH
from .wiki_data import wiki_data

REQUIRED_FILES = ("manifest.json", "ships.json", "equipments.json", "augments.json", "stages.json", "aliases.json")
ENV_BASE_URL = "AZURLANEUID_WIKI_DATA_BASE_URL"
SUPPORTED_DATA_SCHEMA = {1, 2}
SUPPORTED_PACKAGE_SCHEMA = {1, 2}
_sync_lock = asyncio.Lock()


class WikiSyncError(RuntimeError):
    """Wiki data package sync failed in a known, user-facing way."""


async def sync_wiki_data_package(*, base_url: str = "", force: bool = False) -> dict[str, Any]:
    async with _sync_lock:
        try:
            return await _sync_wiki_data_package(base_url=base_url, force=force)
        except (httpx.HTTPError, OSError, ValueError, zipfile.BadZipFile, WikiSyncError) as exc:
            logger.warning(f"[AzUID] Wiki 数据包同步失败: {exc}")
            return {"ok": False, "message": f"Wiki 数据包同步失败：{exc}"}


async def _sync_wiki_data_package(*, base_url: str = "", force: bool = False) -> dict[str, Any]:
    urls = _resolve_release_urls(base_url)
    if urls is None:
        return {
            "ok": False,
            "message": "未配置 Wiki 数据包云端地址，请设置 WikiDataBaseUrl 或传入 URL。",
        }

    manifest = await _fetch_json(urls["manifest"])
    release = _normalize_release_manifest(manifest)
    _validate_release_manifest(release)
    local_release = _read_json(WIKI_DATA_PATH / "release.json", {})

    if not force and _same_release(local_release, release):
        wiki_data.reload(force=True)
        return {
            "ok": True,
            "updated": False,
            "message": f"Wiki 数据包已是最新版本：{_release_version(release) or '-'}",
            "release": release,
        }

    zip_url = _resolve_zip_url(release, urls)
    package_bytes = await _fetch_bytes(zip_url)
    actual_sha = hashlib.sha256(package_bytes).hexdigest()
    expected_sha = _release_hash(release)
    if expected_sha and actual_sha != expected_sha:
        raise WikiSyncError(f"数据包 sha256 校验失败：expected={expected_sha}, actual={actual_sha}")

    _install_package(package_bytes, release)

    from .wiki_render import clear_renderer_cache

    clear_renderer_cache()
    wiki_data.reload(force=True)
    return {
        "ok": True,
        "updated": True,
        "message": f"Wiki 数据包已更新：{_release_version(release) or '-'}",
        "release": release,
        "bytes": len(package_bytes),
        "sha256": actual_sha,
        "zip_url": zip_url,
    }


def configured_base_url() -> str:
    env_url = os.getenv(ENV_BASE_URL, "").strip()
    if env_url:
        return env_url
    return str(al_config.get_config("WikiDataBaseUrl", "").data or "").strip()


def format_sync_result(result: dict[str, Any]) -> str:
    if not result.get("ok"):
        return str(result.get("message") or "Wiki 数据包同步失败")
    release = result.get("release")
    release = release if isinstance(release, dict) else {}
    lines = [
        "📦 AzurLaneUID Wiki 数据包同步",
        "",
        str(result.get("message") or "同步完成"),
        f"版本：{_release_version(release) or '-'}",
        f"生成时间：{release.get('generated_at') or '-'}",
    ]
    if result.get("updated"):
        lines.append(f"大小：{int(result.get('bytes') or 0) // 1024} KB")
    counts = release.get("counts")
    if isinstance(counts, dict) and counts:
        lines.append(
            "数据量："
            + " / ".join(f"{key}={value}" for key, value in counts.items())
        )
    return "\n".join(lines)


def _resolve_release_urls(base_url: str) -> dict[str, str] | None:
    base = (base_url or configured_base_url()).strip()
    if not base:
        return None
    if base.endswith("/manifest.json"):
        return {"manifest": base, "zip": base[: -len("manifest.json")] + "wiki_data.zip"}
    if base.endswith("/wiki_data.zip"):
        return {"manifest": base[: -len("wiki_data.zip")] + "manifest.json", "zip": base}
    base = base.rstrip("/") + "/"
    return {"manifest": urljoin(base, "manifest.json"), "zip": urljoin(base, "wiki_data.zip")}


async def _fetch_json(url: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()
    return data if isinstance(data, dict) else {}


async def _fetch_bytes(url: str) -> bytes:
    async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.content


def _normalize_release_manifest(data: dict[str, Any]) -> dict[str, Any]:
    release = data.get("release") if isinstance(data.get("release"), dict) else data
    return dict(release)


def _same_release(local_release: dict[str, Any], remote_release: dict[str, Any]) -> bool:
    if not local_release or not remote_release:
        return False
    local_hash = _release_hash(local_release)
    remote_hash = _release_hash(remote_release)
    if local_hash and remote_hash:
        return local_hash == remote_hash
    return _release_version(local_release) == _release_version(remote_release)


def _release_hash(release: dict[str, Any]) -> str:
    return str(release.get("zip_sha256") or release.get("sha256") or "").strip()


def _release_version(release: dict[str, Any]) -> str:
    return str(release.get("version") or release.get("data_version") or "").strip()


def _validate_release_manifest(release: dict[str, Any]) -> None:
    package_schema = _schema_major(release.get("package_schema_version"))
    if package_schema is not None and package_schema not in SUPPORTED_PACKAGE_SCHEMA:
        raise WikiSyncError(f"不支持的数据包发布结构版本：{package_schema}")
    if not _release_version(release):
        raise WikiSyncError("release manifest 缺少 version/data_version")


def _resolve_zip_url(release: dict[str, Any], urls: dict[str, str]) -> str:
    for key in ("download_url", "zip_url", "wiki_data_url"):
        value = release.get(key)
        if isinstance(value, str) and value.strip():
            return urljoin(urls["manifest"], value.strip())
    zip_name = release.get("zip_name")
    if isinstance(zip_name, str) and zip_name.strip():
        return urljoin(urls["manifest"], zip_name.strip())
    return urls["zip"]


def _safe_extract_zip(zip_path: Path, target_dir: Path) -> None:
    target_root = target_dir.resolve()
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.infolist():
            destination = (target_root / member.filename).resolve()
            if not (destination == target_root or target_root in destination.parents):
                raise ValueError(f"数据包包含非法路径：{member.filename}")
        archive.extractall(target_root)


def _validate_package(package_dir: Path) -> None:
    missing = [filename for filename in REQUIRED_FILES if not (package_dir / filename).is_file()]
    if missing:
        raise WikiSyncError(f"数据包缺少必要文件：{', '.join(missing)}")

    manifest_path = package_dir / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise WikiSyncError(f"数据包 manifest.json 无法读取：{exc}") from exc
    if not isinstance(manifest, dict):
        raise WikiSyncError("数据包 manifest.json 必须是 JSON object")

    schema_version = _schema_major(manifest.get("schema_version"))
    if schema_version is not None and schema_version not in SUPPORTED_DATA_SCHEMA:
        raise WikiSyncError(f"不支持的数据 schema_version：{schema_version}")


def _install_package(package_bytes: bytes, release: dict[str, Any]) -> None:
    package_parent = WIKI_DATA_PATH.parent
    package_parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = package_parent / f".wiki_data_tmp_{os.getpid()}"
    backup_dir = package_parent / ".wiki_data_backup"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    try:
        zip_path = tmp_dir / "wiki_data.zip"
        zip_path.write_bytes(package_bytes)
        extract_dir = tmp_dir / "extract"
        extract_dir.mkdir(parents=True, exist_ok=True)
        _safe_extract_zip(zip_path, extract_dir)
        _validate_package(extract_dir)
        (extract_dir / "release.json").write_text(
            json.dumps(release, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        if backup_dir.exists():
            shutil.rmtree(backup_dir)
        if WIKI_DATA_PATH.exists():
            shutil.move(str(WIKI_DATA_PATH), str(backup_dir))
        try:
            shutil.move(str(extract_dir), str(WIKI_DATA_PATH))
        except OSError:
            if backup_dir.exists() and not WIKI_DATA_PATH.exists():
                shutil.move(str(backup_dir), str(WIKI_DATA_PATH))
            raise
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        shutil.rmtree(backup_dir, ignore_errors=True)


def _read_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _schema_major(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        first = value.strip().split(".", 1)[0]
        if first.isdigit():
            return int(first)
    return None
