from __future__ import annotations

import os
import stat
import shutil
import asyncio
import hashlib
from typing import TypedDict
from pathlib import Path
from threading import Event
from urllib.parse import quote, urljoin
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor

import httpx
import aiofiles


class WikiSyncError(RuntimeError):
    """Wiki data sync failed in a known, user-facing way."""


class FileEntry(TypedDict):
    name: str
    size: int
    sha256: str


class DownloadPlan(TypedDict):
    downloaded: int
    reused: int
    download_bytes: int
    reused_bytes: int


def _regular_directory(path: Path) -> bool:
    try:
        info = path.stat(follow_symlinks=False)
    except (FileNotFoundError, NotADirectoryError):
        return False
    return stat.S_ISDIR(info.st_mode) and not (
        os.name == "nt" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _check_member(path: os.DirEntry[str], entry: FileEntry, destination: Path | None) -> bool:
    try:
        info = path.stat(follow_symlinks=False)
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(info.st_mode) or info.st_size != entry["size"]:
        return False
    if os.name == "nt" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return False

    with open(path.path, "rb") as stream:
        if destination is None:
            return hashlib.file_digest(stream, "sha256").hexdigest() == entry["sha256"]
        digest = hashlib.sha256()
        size = 0
        with destination.open("wb") as output:
            while chunk := stream.read(1024 * 1024):
                size += len(chunk)
                if size > entry["size"]:
                    return False
                digest.update(chunk)
                output.write(chunk)
        return size == entry["size"] and digest.hexdigest() == entry["sha256"]


def _files_by_folder(files: list[FileEntry]) -> dict[str, list[FileEntry]]:
    folders: dict[str, list[FileEntry]] = {}
    for entry in files:
        folder, _, _ = entry["name"].rpartition("/")
        folders.setdefault(folder, []).append(entry)
    return folders


def _files_to_fetch(
    root: Path, folder: str, entries: list[FileEntry], staging: Path | None = None, stop: Event | None = None
) -> Iterator[FileEntry]:
    if stop is not None and stop.is_set():
        return
    source_folder = root / folder
    if not all(
        _regular_directory(part) for part in (source_folder, *source_folder.parents) if part.is_relative_to(root)
    ):
        yield from entries
        return
    with os.scandir(source_folder) as local:
        by_name = {os.path.normcase(item.name): item for item in local}
    target_folder = staging / folder if staging is not None else None
    if target_folder is not None:
        target_folder.mkdir(parents=True, exist_ok=True)
    for entry in entries:
        if stop is not None and stop.is_set():
            return
        filename = entry["name"].rsplit("/", 1)[-1]
        key = os.path.normcase(filename)
        destination = target_folder / filename if target_folder is not None else None
        if key not in by_name or not _check_member(by_name[key], entry, destination):
            yield entry


def verify_local_files(root: Path, files: list[FileEntry]) -> bool:
    return all(
        next(_files_to_fetch(root, folder, entries), None) is None
        for folder, entries in _files_by_folder(files).items()
    )


def plan_file_downloads(root: Path, files: list[FileEntry], *, force: bool = False) -> DownloadPlan:
    pending = (
        files
        if force
        else [
            entry
            for folder, entries in _files_by_folder(files).items()
            for entry in _files_to_fetch(root, folder, entries)
        ]
    )
    download_bytes = sum(entry["size"] for entry in pending)
    return {
        "downloaded": len(pending),
        "reused": len(files) - len(pending),
        "download_bytes": download_bytes,
        "reused_bytes": sum(entry["size"] for entry in files) - download_bytes,
    }


def _stage_local_files(source: Path, target: Path, files: list[FileEntry], stop: Event) -> list[FileEntry]:
    def check_folder(batch: tuple[str, list[FileEntry]]) -> list[FileEntry]:
        folder, entries = batch
        return list(_files_to_fetch(source, folder, entries, target, stop))

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = pool.map(check_folder, _files_by_folder(files).items())
        return [entry for folder in results for entry in folder]


def preserve_unmanaged_files(source: Path, target: Path, old_names: set[str], new_files: list[FileEntry]) -> None:
    if source.is_symlink():
        raise WikiSyncError("本地数据目录是符号链接，无法安全同步")
    if not source.is_dir():
        if source.exists():
            raise WikiSyncError("本地数据路径不是目录，无法安全同步")
        return
    managed = {name.casefold() for name in old_names} | {"release.json"}
    new_entries = {entry["name"].casefold(): entry for entry in new_files}
    for directory, dirs, files in os.walk(source, followlinks=False):
        parent = Path(directory)
        for name in dirs:
            if (parent / name).is_symlink():
                raise WikiSyncError("本地数据包含符号链接，无法安全同步")
        for name in files:
            source_file = parent / name
            if source_file.is_symlink():
                raise WikiSyncError("本地数据包含符号链接，无法安全同步")
            relative = source_file.relative_to(source)
            key = relative.as_posix().casefold()
            if key in managed:
                continue
            if key in new_entries:
                if not verify_local_files(source, [new_entries[key]]):
                    raise WikiSyncError(f"本地未托管文件与新版本冲突：{relative.as_posix()}")
                continue
            destination = target / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_file, destination)


async def stage_files(
    client: httpx.AsyncClient,
    source: Path,
    target: Path,
    files: list[FileEntry],
    manifest_url: str,
    template: str,
    *,
    force: bool,
) -> tuple[int, int]:
    pending = files
    if not force:
        stop_staging = Event()
        # Keep staging alive until the filesystem worker has stopped, even on cancellation.
        prepare = asyncio.create_task(asyncio.to_thread(_stage_local_files, source, target, files, stop_staging))
        try:
            pending = await asyncio.shield(prepare)
        except asyncio.CancelledError:
            stop_staging.set()
            await prepare
            raise
    entries = iter(pending)
    stop = asyncio.Event()

    async def download(entry: FileEntry) -> None:
        destination = target / entry["name"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        url = urljoin(manifest_url, template.replace("{path}", quote(entry["name"], safe="")))
        digest = hashlib.sha256()
        size = 0
        async with client.stream("GET", url) as response:
            response.raise_for_status()
            async with aiofiles.open(destination, "wb") as stream:
                async for chunk in response.aiter_bytes():
                    size += len(chunk)
                    if size > entry["size"]:
                        raise WikiSyncError(f"数据文件大小校验失败：{entry['name']}")
                    digest.update(chunk)
                    await stream.write(chunk)
        if size != entry["size"] or digest.hexdigest() != entry["sha256"]:
            raise WikiSyncError(f"数据文件大小或 SHA-256 校验失败：{entry['name']}")

    async def worker() -> None:
        for entry in entries:
            if stop.is_set():
                break
            try:
                await download(entry)
            except BaseException:
                stop.set()
                raise

    tasks = [asyncio.create_task(worker()) for _ in range(min(8, len(pending)))]
    group = asyncio.gather(*tasks, return_exceptions=True)
    try:
        counts = await asyncio.shield(group)
    except BaseException:
        stop.set()
        await group
        raise
    for outcome in counts:
        if isinstance(outcome, BaseException):
            raise outcome
    return len(pending), len(files) - len(pending)
