from __future__ import annotations

import sys
import json
import types
import shutil
import hashlib
import zipfile
import tempfile
import unittest
import importlib
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
CORE_ROOT = REPO_ROOT.parents[2]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

FIXTURE_PACKAGE = Path(__file__).parent / "fixtures" / "wiki_release" / "package"


class WikiDataContractTest(unittest.TestCase):
    def test_reads_records_aliases_and_blocks_escaped_detail_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package_dir = copy_fixture_package(Path(tmp) / "package")
            store = WikiDataStore(package_dir)

            self.assertTrue(store.reload(force=True))
            self.assertEqual(store.resolve_alias("ent", "ship"), "企业")
            self.assertEqual(store.resolve_alias("enterprise-flat", "ships"), "企业")
            self.assertEqual(store.find_record("ship", "企业")["rarity"], "SSR")
            self.assertEqual(store.to_api_result("equipment", "金火控")["status"], 200)

            ships_path = package_dir / "ships.json"
            ships = json.loads(ships_path.read_text(encoding="utf-8"))
            ships["越界"] = {
                "entity": "ships",
                "name": "越界",
                "detail_path": "../escaped.json",
            }
            ships_path.write_text(json.dumps(ships, ensure_ascii=False), encoding="utf-8")

            store.reload(force=True)
            self.assertIsNone(store.find_record("ship", "越界"))


class WikiSyncContractTest(unittest.IsolatedAsyncioTestCase):
    def test_resolves_manifest_zip_and_directory_urls(self) -> None:
        self.assertEqual(
            wiki_sync._resolve_release_urls("https://example.test/release/manifest.json"),
            {
                "manifest": "https://example.test/release/manifest.json",
                "zip": "https://example.test/release/wiki_data.zip",
            },
        )
        self.assertEqual(
            wiki_sync._resolve_release_urls("https://example.test/release/wiki_data.zip"),
            {
                "manifest": "https://example.test/release/manifest.json",
                "zip": "https://example.test/release/wiki_data.zip",
            },
        )
        self.assertEqual(
            wiki_sync._resolve_release_urls("https://example.test/release"),
            {
                "manifest": "https://example.test/release/manifest.json",
                "zip": "https://example.test/release/wiki_data.zip",
            },
        )

    async def test_sync_installs_fixture_and_validates_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package_dir = copy_fixture_package(root / "package")
            zip_bytes = build_zip_bytes(package_dir, root / "wiki_data.zip")
            sha256 = hashlib.sha256(zip_bytes).hexdigest()
            install_dir = root / "installed" / "wiki_data"

            release = {
                "version": "fixture-20260608",
                "package_schema_version": "2.0",
                "zip_sha256": sha256,
                "download_url": "wiki_data.zip",
            }

            async def fetch_json(_url: str) -> dict:
                return {"release": release}

            async def fetch_bytes(url: str) -> bytes:
                self.assertEqual(url, "https://fixture.local/release/wiki_data.zip")
                return zip_bytes

            fake_store = SimpleNamespace(reload=lambda force=False: True)
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync, "_fetch_json", fetch_json),
                patch.object(wiki_sync, "_fetch_bytes", fetch_bytes),
                patch.object(wiki_sync, "wiki_data", fake_store),
            ):
                result = await wiki_sync.sync_wiki_data_package(
                    base_url="https://fixture.local/release/",
                    force=True,
                )

            self.assertTrue(result["ok"])
            self.assertTrue(result["updated"])
            self.assertEqual(result["sha256"], sha256)
            self.assertTrue((install_dir / "manifest.json").is_file())
            self.assertTrue((install_dir / "release.json").is_file())

            bad_release = dict(release)
            bad_release["zip_sha256"] = "0" * 64

            async def fetch_bad_json(_url: str) -> dict:
                return {"release": bad_release}

            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", root / "bad" / "wiki_data"),
                patch.object(wiki_sync, "_fetch_json", fetch_bad_json),
                patch.object(wiki_sync, "_fetch_bytes", fetch_bytes),
                patch.object(wiki_sync, "wiki_data", fake_store),
            ):
                bad_result = await wiki_sync.sync_wiki_data_package(
                    base_url="https://fixture.local/release/",
                    force=True,
                )

            self.assertFalse(bad_result["ok"])
            self.assertIn("sha256", bad_result["message"])

    def test_zip_slip_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            zip_path = root / "evil.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr("../escaped.json", "{}")

            with self.assertRaises(ValueError):
                wiki_sync._safe_extract_zip(zip_path, root / "target")


class WikiRenderContractTest(unittest.TestCase):
    def tearDown(self) -> None:
        wiki_render.clear_renderer_cache()

    def test_prefers_package_renderer_and_resolves_local_assets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package_dir = copy_fixture_package(Path(tmp) / "package")
            fake_store = SimpleNamespace(loaded_dir=package_dir)

            with (
                patch.object(wiki_render, "wiki_data", fake_store),
                patch.object(wiki_render, "WIKI_DATA_PATH", Path(tmp) / "missing"),
            ):
                renderer = wiki_render._load_renderer()
                self.assertIsNotNone(renderer)
                html = renderer.render_record_page(
                    {"name": "企业", "assets": [{"path": "assets/ships/enterprise_asset.txt"}]},
                    "ships",
                    asset_url_resolver=wiki_render._resolve_asset_url,
                )
                self.assertIn("fixture-renderer", html)

                record = {
                    "name": "企业",
                    "assets": [{"path": "assets/ships/enterprise_asset.txt"}],
                }
                with_local_assets = wiki_render._record_with_local_asset_urls(record)
                self.assertTrue(with_local_assets["assets"][0]["image_url"].startswith("file:"))

    def test_missing_package_renderer_falls_back_to_snapshot_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_data_dir = Path(tmp) / "empty"
            empty_data_dir.mkdir()
            fake_store = SimpleNamespace(loaded_dir=empty_data_dir)

            with (
                patch.object(wiki_render, "wiki_data", fake_store),
                patch.object(wiki_render, "WIKI_DATA_PATH", Path(tmp) / "missing"),
            ):
                candidate = wiki_render._renderer_candidates()

            self.assertIsNotNone(candidate)
            self.assertEqual(candidate.name, "preview_renderer_snapshot.py")


def copy_fixture_package(target: Path) -> Path:
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(FIXTURE_PACKAGE, target)
    return target


def build_zip_bytes(package_dir: Path, zip_path: Path) -> bytes:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(package_dir.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(package_dir).as_posix())
    return zip_path.read_bytes()


def install_module_stubs() -> None:
    install_optional_httpx_stub()

    package = types.ModuleType("AzurLaneUID")
    package.__path__ = [str(REPO_ROOT / "AzurLaneUID")]
    utils_package = types.ModuleType("AzurLaneUID.utils")
    utils_package.__path__ = [str(REPO_ROOT / "AzurLaneUID" / "utils")]
    sys.modules.setdefault("AzurLaneUID", package)
    sys.modules.setdefault("AzurLaneUID.utils", utils_package)

    runtime_root = Path(tempfile.gettempdir()) / "azurlaneuid_contract_runtime"

    gsuid_core = types.ModuleType("gsuid_core")
    gsuid_core.__path__ = []
    sys.modules.setdefault("gsuid_core", gsuid_core)

    gsuid_utils = types.ModuleType("gsuid_core.utils")
    gsuid_utils.__path__ = []
    sys.modules.setdefault("gsuid_core.utils", gsuid_utils)

    data_store = types.ModuleType("gsuid_core.data_store")
    data_store.get_res_path = lambda path=None: resolve_runtime_path(runtime_root, path)
    sys.modules.setdefault("gsuid_core.data_store", data_store)

    logger_module = types.ModuleType("gsuid_core.logger")
    logger_module.logger = DummyLogger()
    sys.modules.setdefault("gsuid_core.logger", logger_module)

    plugins_config = types.ModuleType("gsuid_core.utils.plugins_config")
    plugins_config.__path__ = []
    sys.modules.setdefault("gsuid_core.utils.plugins_config", plugins_config)

    models = types.ModuleType("gsuid_core.utils.plugins_config.models")
    models.GSC = object
    models.GsStrConfig = StubConfig
    models.GsBoolConfig = StubConfig
    sys.modules.setdefault("gsuid_core.utils.plugins_config.models", models)

    gs_config = types.ModuleType("gsuid_core.utils.plugins_config.gs_config")
    gs_config.StringConfig = StubStringConfig
    sys.modules.setdefault("gsuid_core.utils.plugins_config.gs_config", gs_config)


def install_optional_httpx_stub() -> None:
    try:
        importlib.import_module("httpx")
        return
    except ModuleNotFoundError:
        pass

    httpx = types.ModuleType("httpx")

    class HTTPError(Exception):
        pass

    class AsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

    httpx.HTTPError = HTTPError
    httpx.AsyncClient = AsyncClient
    sys.modules["httpx"] = httpx


def resolve_runtime_path(root: Path, path) -> Path:
    if path is None:
        result = root
    elif isinstance(path, Path):
        result = path
    elif isinstance(path, str):
        result = root / path
    else:
        result = root.joinpath(*path)
    result.mkdir(parents=True, exist_ok=True)
    return result


class DummyLogger:
    def info(self, *args, **kwargs) -> None:
        pass

    def warning(self, *args, **kwargs) -> None:
        pass

    def error(self, *args, **kwargs) -> None:
        pass


class StubConfig:
    def __init__(self, _name: str, _description: str, default):
        self.data = default


class StubStringConfig:
    def __init__(self, _name: str, _path: Path, defaults: dict):
        self.defaults = defaults

    def get_config(self, key: str, default=None):
        return self.defaults.get(key) or SimpleNamespace(data=default)


install_module_stubs()

wiki_sync = importlib.import_module("AzurLaneUID.utils.wiki_sync")
wiki_render = importlib.import_module("AzurLaneUID.utils.wiki_render")
WikiDataStore = importlib.import_module("AzurLaneUID.utils.wiki_data").WikiDataStore
