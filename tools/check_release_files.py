from __future__ import annotations

import re
import ast
import sys
import fnmatch
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_TRACKED_GLOBS = (
    "data/**",
    "**/__pycache__/**",
    "**/*.pyc",
    "**/.pytest_cache/**",
    "**/.ruff_cache/**",
    "**/*.log",
    "AzurLaneUID/aluid_announcement/cache/**",
    "AzurLaneUID/aluid_announcement/config/announcement_config.json",
    "AzurLaneUID/aluid_leaderboard/cache/**",
    "AzurLaneUID/aluid_resource/template_staging/ams_profile/*_preview.html",
    "AzurLaneUID/aluid_resource/template_staging/ams_profile/*_preview.png",
    "AzurLaneUID/aluid_resource/template_staging/ams_profile/*_preview_record.json",
)

SOURCE_ONLY_FILES = {
    "AzurLaneUID/aluid_resource/template_staging/ams_profile/make_perseus_ams_profile_preview.py",
}

RUNTIME_IMPORT_SCAN_EXCLUDES = (
    "tests/**",
    "tools/**",
    *SOURCE_ONLY_FILES,
)

IMPORT_TO_DEPENDENCY = {
    "aiofiles": "aiofiles",
    "aiohttp": "aiohttp",
    "bs4": "beautifulsoup4",
    "httpx": "httpx",
    "msgspec": "msgspec",
    "PIL": "Pillow",
    "pydantic": "pydantic",
    "typing_extensions": "typing-extensions",
    "pyrenderhtml": "pyrenderhtml",
}

LOCAL_IMPORT_ROOTS = {
    "AzurLaneUID",
    "gsuid_core",
    "preview_renderer_snapshot_utils",
}


def main() -> int:
    files = git_ls_files()
    errors: list[str] = []
    errors.extend(check_forbidden_tracked_files(files))
    errors.extend(check_runtime_dependencies(files))
    errors.extend(check_packaged_source_only_files())

    if errors:
        print("Release file check failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Release file check passed.")
    return 0


def git_ls_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=False,
    )
    return [item.decode("utf-8") for item in result.stdout.split(b"\0") if item]


def check_forbidden_tracked_files(files: list[str]) -> list[str]:
    errors = []
    for file_path in files:
        normalized = normalize_path(file_path)
        for pattern in FORBIDDEN_TRACKED_GLOBS:
            if fnmatch.fnmatch(normalized, pattern):
                errors.append(f"tracked runtime/generated file is forbidden: {normalized}")
                break
    return errors


def check_runtime_dependencies(files: list[str]) -> list[str]:
    declared = declared_dependencies()
    required: set[str] = set()
    unknown: set[str] = set()

    for file_path in files:
        normalized = normalize_path(file_path)
        if not normalized.endswith(".py") or is_excluded(normalized, RUNTIME_IMPORT_SCAN_EXCLUDES):
            continue
        path = ROOT / normalized
        for import_root in imported_roots(path):
            if import_root in LOCAL_IMPORT_ROOTS or import_root in sys.stdlib_module_names:
                continue
            dependency = IMPORT_TO_DEPENDENCY.get(import_root)
            if dependency:
                required.add(dependency)
            else:
                unknown.add(import_root)

    errors = [f"runtime import has no dependency mapping: {name}" for name in sorted(unknown)]
    missing = sorted(required - declared)
    errors.extend(f"pyproject.toml missing dependency for runtime import: {name}" for name in missing)
    return errors


def check_packaged_source_only_files() -> list[str]:
    patterns = [normalize_path(item) for item in toml_array("tool.setuptools.package-data", "AzurLaneUID")]

    errors = []
    for source_only in SOURCE_ONLY_FILES:
        package_relative = source_only.removeprefix("AzurLaneUID/")
        if any(fnmatch.fnmatch(package_relative, pattern) for pattern in patterns):
            errors.append(f"source-only dev script is included in package data: {source_only}")
    return errors


def declared_dependencies() -> set[str]:
    dependencies = toml_array("project", "dependencies")
    declared = set()
    for item in dependencies:
        name = str(item).split(";", 1)[0].split("[", 1)[0]
        name = name.split(">", 1)[0].split("=", 1)[0].strip()
        declared.add(name)
    return declared


def toml_array(section: str, key: str) -> list[str]:
    lines = (ROOT / "pyproject.toml").read_text(encoding="utf-8").splitlines()
    in_section = False
    in_array = False
    values: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_section = stripped == f"[{section}]"
            in_array = False
            continue
        if not in_section:
            continue
        if not in_array:
            if stripped.startswith(f"{key} = ["):
                in_array = True
                values.extend(quoted_values(stripped))
                if stripped.endswith("]"):
                    break
            continue

        values.extend(quoted_values(stripped))
        if stripped.endswith("]"):
            break

    return values


def quoted_values(line: str) -> list[str]:
    return re.findall(r'"([^"]+)"', line)


def imported_roots(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError as exc:
        return {f"{path.relative_to(ROOT)} syntax-error:{exc.lineno}"}

    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".", 1)[0])
    return roots


def is_excluded(file_path: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatch(file_path, pattern) for pattern in patterns)


def normalize_path(path: str) -> str:
    return path.replace("\\", "/")


if __name__ == "__main__":
    raise SystemExit(main())
