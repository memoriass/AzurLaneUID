from __future__ import annotations

import os
import json
import shutil
import asyncio
import tempfile
from typing import TypedDict
from pathlib import Path
from dataclasses import dataclass
from urllib.parse import urljoin

import httpx

from gsuid_core.logger import logger

from .al_config import al_config
from .wiki_data import wiki_data
from .resource_path import WIKI_DATA_PATH
from .wiki_file_transfer import (
    FileEntry,
    DownloadPlan,
    WikiSyncError,
    stage_files,
    verify_local_files,
    plan_file_downloads,
    preserve_unmanaged_files,
)
from .wiki_release_contract import (
    REQUIRED_FILES,
    SUPPORTED_DATA_SCHEMA,
    JSONObject,
    _same_release,
    _schema_major,
    _release_version,
    _file_manifest_url,
    _validate_file_manifest,
    _validate_release_manifest,
    _normalize_release_manifest,
)
from .wiki_recommendation_shards import (
    SHARDS_INDEX,
    SHARDS_PREFIX,
    SHARDS_TARGETS,
    SHARDS_ENTRYPOINT,
    RECOMMENDATIONS_FILE,
    read_recommendation_shards,
)

ENV_BASE_URL = "AZURLANEUID_WIKI_DATA_BASE_URL"
_sync_lock = asyncio.Lock()


class SyncResult(TypedDict, total=False):
    ok: bool
    message: str
    updated: bool
    release: JSONObject
    transport: str
    files: int
    reused: int
    downloaded: int
    preview: DownloadPlan


@dataclass
class _InstalledPackage:
    backup_root: Path
    had_previous: bool

    def commit(self) -> None:
        shutil.rmtree(self.backup_root)

    def rollback(self) -> None:
        if WIKI_DATA_PATH.exists():
            shutil.rmtree(WIKI_DATA_PATH)
        if self.had_previous:
            os.replace(self.backup_root / "wiki_data", WIKI_DATA_PATH)
        self.backup_root.rmdir()


async def sync_wiki_data_package(*, base_url: str = "", force: bool = False, dry_run: bool = False) -> SyncResult:
    async with _sync_lock:
        try:
            return await _sync_wiki_data_package(base_url=base_url, force=force, dry_run=dry_run)
        except httpx.HTTPStatusError as exc:
            message = f"Wiki 数据包同步失败：服务器返回 HTTP {exc.response.status_code}"
            logger.warning(f"[AzUID] {message}")
            return {"ok": False, "message": message}
        except httpx.RequestError as exc:
            message = f"Wiki 数据包同步失败：网络请求失败（{type(exc).__name__}）"
            logger.warning(f"[AzUID] {message}")
            return {"ok": False, "message": message}
        except httpx.InvalidURL:
            message = "Wiki 数据包同步失败：云端地址无效"
            logger.warning(f"[AzUID] {message}")
            return {"ok": False, "message": message}
        except Exception as exc:
            logger.warning(f"[AzUID] Wiki 数据包同步失败: {exc}")
            return {"ok": False, "message": f"Wiki 数据包同步失败：{exc}"}


async def _sync_wiki_data_package(*, base_url: str = "", force: bool = False, dry_run: bool = False) -> SyncResult:
    urls = _resolve_release_urls(base_url)
    if urls is None:
        return {
            "ok": False,
            "message": "未配置 Wiki 数据包云端地址，请设置 WikiDataBaseUrl 或传入 URL。",
        }

    from .wiki_render import clear_renderer_cache

    install: _InstalledPackage | None = None
    try:
        async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
            release = _normalize_release_manifest(await _fetch_json(client, urls["manifest"]))
            _validate_release_manifest(release)
            version = _release_version(release)
            manifest_url = _file_manifest_url(release, urls["manifest"], version)
            listing = await _fetch_json(client, manifest_url)
            files, template = _validate_file_manifest(listing, release, manifest_url)
            release.pop("recommendation_profile", None)
            entrypoints = release.get("entrypoints")
            if isinstance(entrypoints, dict) and SHARDS_ENTRYPOINT in entrypoints:
                names = {entry["name"] for entry in files}
                required = {SHARDS_INDEX, SHARDS_TARGETS, RECOMMENDATIONS_FILE}
                if entrypoints[SHARDS_ENTRYPOINT] != SHARDS_INDEX or not required <= names:
                    raise WikiSyncError("配装分片入口与发布清单不一致")
                files = [entry for entry in files if entry["name"] != RECOMMENDATIONS_FILE]
                release["recommendation_profile"] = "sharded-v1"
            if dry_run:
                plan = await asyncio.to_thread(plan_file_downloads, WIKI_DATA_PATH, files, force=force)
                return {
                    "ok": True,
                    "updated": False,
                    "message": "已检查远端清单和本地文件；未下载资源、未修改数据。",
                    "release": release,
                    "preview": plan,
                }
            local_release = _read_json(WIKI_DATA_PATH / "release.json")

            if (
                not force
                and _same_release(local_release, release)
                and local_release.get("recommendation_profile") == release.get("recommendation_profile")
            ):
                valid = await asyncio.to_thread(verify_local_files, WIKI_DATA_PATH, files)
                if valid:
                    await asyncio.to_thread(_validate_package, WIKI_DATA_PATH)
                    clear_renderer_cache()
                    if not wiki_data.reload(force=True):
                        raise WikiSyncError("本地 Wiki 数据重载失败")
                    return {
                        "ok": True,
                        "updated": False,
                        "message": f"Wiki 数据包已是最新版本：{version}",
                        "release": release,
                    }

            install, counts = await _install_incremental_package(
                client, release, local_release, files, manifest_url, template, force=force
            )

        clear_renderer_cache()
        if not wiki_data.reload(force=True):
            raise WikiSyncError("新 Wiki 数据重载失败")
    except BaseException:
        if install is not None:
            try:
                install.rollback()
            except OSError as rollback_exc:
                raise WikiSyncError(f"数据回滚失败，备份保留在 {install.backup_root}：{rollback_exc}") from rollback_exc
            try:
                clear_renderer_cache()
                if not wiki_data.reload(force=True):
                    logger.error("[AzUID] Wiki 数据包回滚后重载失败")
            except Exception as rollback_exc:
                logger.error(f"[AzUID] Wiki 数据包回滚后重载失败: {rollback_exc}")
        raise
    try:
        install.commit()
    except OSError as exc:
        logger.warning(f"[AzUID] Wiki 数据已更新，备份保留在 {install.backup_root}：{exc}")
    return {
        "ok": True,
        "updated": True,
        "message": f"Wiki 数据已按文件同步：{version}",
        "release": release,
        "transport": "files",
        "files": counts["files"],
        "downloaded": counts["downloaded"],
        "reused": counts["reused"],
    }


def configured_base_url() -> str:
    env_url = os.getenv(ENV_BASE_URL, "").strip()
    if env_url:
        return env_url
    return str(al_config.get_config("WikiDataBaseUrl", "").data or "").strip()


def format_sync_result(result: SyncResult) -> str:
    if "preview" in result:
        plan = result["preview"]
        release = result["release"] if "release" in result else {}
        return "\n".join(
            [
                "📦 AzurLaneUID Wiki 下载预览",
                f"版本：{_release_version(release)}",
                f"待下载：{plan['downloaded']} 个文件 / {plan['download_bytes'] / 1024 / 1024:.2f} MiB",
                f"可复用：{plan['reused']} 个文件 / {plan['reused_bytes'] / 1024 / 1024:.2f} MiB",
                result["message"] if "message" in result else "",
                "正式同步时会重新校验；预览只估算传输量，不验证未下载文件的内容或安装条件。",
            ]
        )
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
        lines.append(f"同步文件：下载 {int(result.get('downloaded') or 0)} / 复用 {int(result.get('reused') or 0)}")
    counts = release.get("counts")
    if isinstance(counts, dict) and counts:
        lines.append("数据量：" + " / ".join(f"{key}={value}" for key, value in counts.items()))
    return "\n".join(lines)


def _resolve_release_urls(base_url: str) -> dict[str, str] | None:
    base = (base_url or configured_base_url()).strip()
    if not base:
        return None
    if base.endswith("/manifest.json"):
        return {"manifest": base}
    if base.endswith("/wiki_data.zip"):
        return {"manifest": base[: -len("wiki_data.zip")] + "manifest.json"}
    base = base.rstrip("/") + "/"
    return {"manifest": urljoin(base, "manifest.json")}


async def _fetch_json(client: httpx.AsyncClient, url: str) -> JSONObject:
    response = await client.get(url)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise WikiSyncError("远端清单必须是 JSON object")
    return data


async def _install_incremental_package(
    client: httpx.AsyncClient,
    release: JSONObject,
    local_release: JSONObject,
    files: list[FileEntry],
    manifest_url: str,
    template: str,
    *,
    force: bool,
) -> tuple[_InstalledPackage, dict[str, int]]:
    parent = WIKI_DATA_PATH.parent
    parent.mkdir(parents=True, exist_ok=True)
    workspace = Path(tempfile.mkdtemp(prefix=".wiki_data_files_", dir=parent))
    staging = workspace / "wiki_data"
    staging.mkdir()
    old_names: set[str] = set()
    old_files = local_release["files"] if "files" in local_release else []
    if isinstance(old_files, list):
        for item in old_files:
            if isinstance(item, dict) and "name" in item and isinstance(item["name"], str):
                old_names.add(item["name"])
    try:
        preserve = asyncio.create_task(
            asyncio.to_thread(preserve_unmanaged_files, WIKI_DATA_PATH, staging, old_names, files)
        )
        try:
            await asyncio.shield(preserve)
        except asyncio.CancelledError:
            await preserve
            raise
        downloaded, reused = await stage_files(
            client, WIKI_DATA_PATH, staging, files, manifest_url, template, force=force
        )
        finish = asyncio.create_task(asyncio.to_thread(_finish_staging, staging, release, files))
        try:
            await asyncio.shield(finish)
        except asyncio.CancelledError:
            await finish
            raise
        return _replace_package_dir(staging), {"files": len(files), "reused": reused, "downloaded": downloaded}
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def _finish_staging(staging: Path, release: JSONObject, files: list[FileEntry]) -> None:
    _validate_package(staging)
    if release.get("recommendation_profile") == "sharded-v1":
        shard_paths = {entry["name"] for entry in files if entry["name"].startswith(SHARDS_PREFIX)}
        read_recommendation_shards(staging, shard_paths)
    stored_release = dict(release)
    stored_release["files"] = [
        {"name": entry["name"], "size": entry["size"], "sha256": entry["sha256"]} for entry in files
    ]
    (staging / "release.json").write_text(json.dumps(stored_release, ensure_ascii=False, indent=2), encoding="utf-8")


def _validate_package(package_dir: Path) -> None:
    for filename in REQUIRED_FILES:
        path = package_dir / filename
        if not path.is_file():
            raise WikiSyncError(f"数据包缺少必要文件：{filename}")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise WikiSyncError(f"数据包 {filename} 无法读取：{exc}") from exc
        if not isinstance(data, dict):
            raise WikiSyncError(f"数据包 {filename} 必须是 JSON object")
        if filename == "manifest.json" and "schema_version" in data:
            if _schema_major(data["schema_version"]) not in SUPPORTED_DATA_SCHEMA:
                raise WikiSyncError(f"不支持的数据 schema_version：{data['schema_version']}")


def _replace_package_dir(source_dir: Path) -> _InstalledPackage:
    backup_root = Path(tempfile.mkdtemp(prefix=".wiki_data_backup_", dir=WIKI_DATA_PATH.parent))
    backup = backup_root / "wiki_data"
    had_previous = WIKI_DATA_PATH.exists()
    try:
        if had_previous:
            os.replace(WIKI_DATA_PATH, backup)
        os.replace(source_dir, WIKI_DATA_PATH)
    except BaseException:
        if backup.exists() and not WIKI_DATA_PATH.exists():
            try:
                os.replace(backup, WIKI_DATA_PATH)
            except OSError as exc:
                raise WikiSyncError(f"切换数据后恢复失败，备份保留在 {backup_root}：{exc}") from exc
        if not backup.exists():
            backup_root.rmdir()
        raise
    return _InstalledPackage(backup_root, had_previous)


def _read_json(path: Path) -> JSONObject:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}
