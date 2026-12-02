from __future__ import annotations

import sys
import json
import types
import base64
import shutil
import asyncio
import hashlib
import tempfile
import unittest
import importlib
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
CORE_ROOT = REPO_ROOT.parents[2]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

FIXTURE_PACKAGE = Path(__file__).parent / "fixtures" / "wiki_release" / "package"


class WikiDataContractTest(unittest.TestCase):
    def test_shared_recommendations_resolve_only_matching_snapshot_identity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package_dir = copy_fixture_package(Path(tmp) / "package")
            ship = {"id": "s1", "name": "企业"}
            equipment_index = package_dir / "equipments.json"
            equipments = json.loads(equipment_index.read_text(encoding="utf-8"))
            equipments["高性能火控雷达"]["id"] = "e1"
            equipment_index.write_text(json.dumps(equipments, ensure_ascii=False), encoding="utf-8")
            detail_path = package_dir / equipments["高性能火控雷达"]["detail_path"]
            detail = json.loads(detail_path.read_text(encoding="utf-8"))
            detail["id"] = "e1"
            detail["assets"] = [{"kind": "equipment_icon", "path": "assets/equipment/shared.png"}]
            detail_path.write_text(json.dumps(detail, ensure_ascii=False), encoding="utf-8")
            icon = package_dir / "assets/equipment/shared.png"
            icon.parent.mkdir(parents=True, exist_ok=True)
            icon.write_bytes(b"icon")
            projection = {
                "ships": {
                    "s1": {
                        "id": "s1",
                        "name": "企业",
                        "groups": [
                            {
                                "rows": [
                                    {
                                        "options": [
                                            {
                                                "name": "高性能火控雷达",
                                                "target_ref": "equipments:e1",
                                                "status": "resolved",
                                            },
                                            {"name": "未知", "target_ref": "equipments:missing"},
                                        ]
                                    }
                                ]
                            }
                        ],
                    }
                },
                "targets": {
                    "equipments:e1": {
                        "entity": "equipments",
                        "id": "e1",
                        "name": "高性能火控雷达",
                        "detail_path": equipments["高性能火控雷达"]["detail_path"],
                    }
                },
            }
            projection_path = package_dir / "equipment_recommendations.json"
            projection_path.write_text(json.dumps(projection, ensure_ascii=False), encoding="utf-8")
            store = WikiDataStore(package_dir)
            self.assertTrue(store.reload(force=True))
            result = store.ship_recommendations(ship)
            options = result["groups"][0]["rows"][0]["options"]
            self.assertEqual(options[0]["target"]["id"], "e1")
            self.assertEqual(options[0]["icon_path"], "assets/equipment/shared.png")
            self.assertNotIn("target", options[1])
            self.assertIsNone(store.ship_recommendations({"id": "s1", "name": "其他"}))
            projection["targets"]["equipments:e1"]["detail_path"] = "../other.json"
            projection_path.write_text(json.dumps(projection, ensure_ascii=False), encoding="utf-8")
            result = store.ship_recommendations(ship)
            self.assertNotIn("target", result["groups"][0]["rows"][0]["options"][0])

    def test_local_asset_selection_uses_entity_type_and_stays_in_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "package"
            root.mkdir()
            (root / "portrait.png").write_bytes(b"portrait")
            outside = root.parent / "outside.png"
            outside.write_bytes(b"outside")
            store = WikiDataStore(root)
            store.loaded_dir = root
            record = {
                "entity": "ships",
                "assets": [
                    {"kind": "skill_icon", "path": "skill.png", "image_url": "https://example.test/skill.png"},
                    {"kind": "portrait", "path": "portrait.png", "image_url": "https://example.test/portrait.png"},
                ],
            }
            self.assertEqual(store.local_asset_path(record), root / "portrait.png")
            self.assertEqual(store._pick_asset_path(record), "https://example.test/portrait.png")
            record["assets"][1]["path"] = "../outside.png"
            self.assertIsNone(store.local_asset_path(record))
            record["assets"].pop()
            self.assertEqual(store._pick_asset_path(record), "")

    def test_reads_records_aliases_and_blocks_escaped_detail_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package_dir = copy_fixture_package(Path(tmp) / "package")
            store = WikiDataStore(package_dir)

            self.assertTrue(store.reload(force=True))
            self.assertEqual(store.resolve_alias("ent", "ship"), "企业")
            self.assertEqual(store.resolve_alias("enterprise-flat", "ships"), "企业")
            self.assertEqual(store.find_record("ship", "企业")["rarity"], "SSR")
            self.assertEqual(store.to_api_result("equipment", "金火控")["status"], 200)
            other = {"id": "other", "name": "测试舰", "entity": "ships", "detail_path": "ships/other.json"}
            (package_dir / "ships/other.json").write_text(json.dumps(other), encoding="utf-8")
            store.records["ship"]["测试舰"] = other
            store.aliases["ships"]["企业"] = "测试舰"
            (package_dir / "ships.json").write_text(json.dumps(store.records["ship"]), encoding="utf-8")
            (package_dir / "aliases.json").write_text(json.dumps(store.aliases), encoding="utf-8")
            store.reload(force=True)
            self.assertEqual(store.find_record("ship", "企业")["name"], "企业")
            self.assertEqual(store.to_api_result("ship", "企业")["data"][0]["name"], "企业")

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


class WikiLocalImageFallbackTest(unittest.IsolatedAsyncioTestCase):
    async def test_augment_fallback_uses_icon_from_distributed_snapshot(self) -> None:
        from io import BytesIO

        from PIL import Image, ImageFont

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            image = package / "resource/augment_icon/fixture.png"
            image.parent.mkdir(parents=True)
            Image.new("RGBA", (8, 8), (255, 0, 0, 255)).save(image)
            detail = package / "augments/lucky_anchor.json"
            record = json.loads(detail.read_text(encoding="utf-8"))
            record["assets"] = [{"kind": "augment_icon", "path": "resource/augment_icon/fixture.png"}]
            detail.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            store = WikiDataStore(package)
            self.assertTrue(store.reload(force=True))

            async def convert(img):
                output = BytesIO()
                img.save(output, format="PNG")
                return output.getvalue()

            fonts = types.ModuleType("gsuid_core.utils.fonts.fonts")
            fonts.core_font = lambda _size: ImageFont.load_default()
            conversion = types.ModuleType("gsuid_core.utils.image.convert")
            conversion.convert_img = convert
            image_tools = types.ModuleType("gsuid_core.utils.image.image_tools")
            image_tools.crop_center_img = lambda img, width, height: img.resize((width, height))
            augment = types.ModuleType("AzurLaneUID.aluid_augment")
            augment.__path__ = [str(REPO_ROOT / "AzurLaneUID/aluid_augment")]
            alias = types.ModuleType("AzurLaneUID.utils.alias")
            alias.convert_alias = lambda name, _kind: name
            stubs = {
                "gsuid_core.utils.fonts.fonts": fonts,
                "gsuid_core.utils.image.convert": conversion,
                "gsuid_core.utils.image.image_tools": image_tools,
                "AzurLaneUID.aluid_augment": augment,
                "AzurLaneUID.utils.alias": alias,
            }
            module_name = "AzurLaneUID.aluid_augment.draw_augment_info"
            path = REPO_ROOT / "AzurLaneUID/aluid_augment/draw_augment_info.py"
            spec = importlib.util.spec_from_file_location(module_name, path)
            assert spec and spec.loader
            module = importlib.util.module_from_spec(spec)
            data_module = importlib.import_module("AzurLaneUID.utils.wiki_data")
            with patch.dict(sys.modules, stubs), patch.object(data_module, "wiki_data", store):
                spec.loader.exec_module(module)
                with patch.dict(sys.modules, {module_name: module}):
                    service = importlib.import_module("AzurLaneUID.aluid_augment.get_augment")
                    with (
                        patch.object(service, "resolve_image_name", return_value=("幸运舰锚", "")),
                        patch.object(service, "render_wiki_record_image", AsyncMock(return_value=None)),
                        patch.object(service, "load_local_augment_data", return_value=[{"name": "幸运舰锚"}]),
                        patch.object(module, "BG_RESOURCE_PATH", root / "missing-bg"),
                        patch.object(module, "AUGMENT_ICON_PATH", root / "missing-icon"),
                    ):
                        result = await service.get_augment_img("幸运舰锚")
                    local_icons = root / "local-icons"
                    local_icons.mkdir()
                    Image.new("RGBA", (8, 8), (0, 0, 255, 255)).save(local_icons / "幸运舰锚.png")
                    Image.new("RGBA", (8, 8), (0, 0, 255, 255)).save(local_icons / "幸运舰锚改.png")
                    with (
                        patch.object(service, "resolve_image_name", return_value=("幸运舰锚改", "")),
                        patch.object(service, "render_wiki_record_image", AsyncMock(return_value=None)),
                        patch.object(service, "load_local_augment_data", return_value=[{"name": "幸运舰锚改"}]),
                        patch.object(module, "BG_RESOURCE_PATH", root / "missing-bg"),
                        patch.object(module, "AUGMENT_ICON_PATH", local_icons),
                    ):
                        different = await service.get_augment_img("幸运舰锚改")
                    image.write_bytes(b"invalid image")
                    with (
                        patch.object(service, "resolve_image_name", return_value=("幸运舰锚", "")),
                        patch.object(service, "render_wiki_record_image", AsyncMock(return_value=None)),
                        patch.object(service, "load_local_augment_data", return_value=[{"name": "幸运舰锚"}]),
                        patch.object(module, "BG_RESOURCE_PATH", root / "missing-bg"),
                        patch.object(module, "AUGMENT_ICON_PATH", local_icons),
                    ):
                        fallback = await service.get_augment_img("幸运舰锚")
            self.assertIsNotNone(result)
            assert result is not None
            with Image.open(BytesIO(result)) as output:
                self.assertEqual(output.convert("RGB").getpixel((110, 140)), (255, 0, 0))
            self.assertIsNotNone(different)
            assert different is not None
            with Image.open(BytesIO(different)) as output:
                self.assertEqual(output.convert("RGB").getpixel((110, 140)), (0, 0, 255))
            self.assertIsNotNone(fallback)
            assert fallback is not None
            with Image.open(BytesIO(fallback)) as output:
                self.assertEqual(output.convert("RGB").getpixel((110, 140)), (0, 0, 255))

    async def test_ship_and_equipment_fallback_use_snapshot_without_network(self) -> None:
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            Image.new("RGB", (8, 8), "red").save(root / "local.png")
            store = WikiDataStore(root)
            store.loaded_dir = root
            image_package = types.ModuleType("gsuid_core.utils.image")
            image_package.__path__ = []
            convert = types.ModuleType("gsuid_core.utils.image.convert")
            convert.convert_img = AsyncMock(return_value=b"local-image")
            api = types.ModuleType("AzurLaneUID.utils.api")
            api.WikiSourceError = RuntimeError
            api.SOME_URL = "https://example.test/"
            alias = types.ModuleType("AzurLaneUID.utils.alias")
            alias.convert_alias = lambda name, _kind: name
            downloader = types.ModuleType("AzurLaneUID.utils.download")
            downloader.download_file = AsyncMock(side_effect=AssertionError("network download was called"))
            modules = {
                "gsuid_core.utils.image": image_package,
                "gsuid_core.utils.image.convert": convert,
                "AzurLaneUID.utils.api": api,
                "AzurLaneUID.utils.alias": alias,
                "AzurLaneUID.utils.download": downloader,
            }
            cases = (
                ("ships", "portrait", "aluid_ship", "get_ship_img"),
                ("equipments", "equipment_icon", "aluid_equipment", "get_equipment_img"),
            )
            for entity, kind, folder, function in cases:
                package = types.ModuleType(f"AzurLaneUID.{folder}")
                package.__path__ = []
                modules[package.__name__] = package
                record = {
                    "entity": entity,
                    "assets": [{"kind": "skill_icon", "path": "wrong.png"}, {"kind": kind, "path": "local.png"}],
                }
                response = {"status": 200, "data": [{"hash": "test", "path": "remote", "record": record}]}
                api.get_ship_data = AsyncMock(return_value=response)
                api.get_equipment_data = AsyncMock(return_value=response)
                filename = "get_ship.py" if entity == "ships" else "get_equipment.py"
                module_name = f"AzurLaneUID.{folder}.{filename.removesuffix('.py')}"
                with patch.dict(sys.modules, modules):
                    module_path = REPO_ROOT / "AzurLaneUID" / folder / filename
                    spec = importlib.util.spec_from_file_location(module_name, module_path)
                    assert spec and spec.loader
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    with (
                        patch.object(module, "resolve_image_name", return_value=("fixture", "")),
                        patch.object(module, "wiki_data", store),
                        patch.object(module, "render_wiki_record_image", AsyncMock(return_value=None)),
                    ):
                        self.assertEqual(await getattr(module, function)("fixture"), b"local-image")
            downloader.download_file.assert_not_awaited()


class WikiSyncContractTest(unittest.IsolatedAsyncioTestCase):
    async def test_distribution_resource_path_is_usable_after_install(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            name = "resource/ship_card/企业.png"
            image = package / name
            image.parent.mkdir(parents=True)
            image.write_bytes(b"\x89PNG\r\n\x1a\nfixture")
            detail = package / "ships/enterprise.json"
            record = json.loads(detail.read_text(encoding="utf-8"))
            record["entity"] = "ships"
            record["assets"] = [{"kind": "portrait", "path": name}]
            detail.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            server = FixtureReleaseServer(package, "fixture-v1")
            install_dir = root / "installed" / "wiki_data"
            store = WikiDataStore(install_dir)
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync, "wiki_data", store),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                result = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)

            self.assertTrue(result["ok"], result["message"])
            record = store.find_record("ship", "企业")
            self.assertIsNotNone(record)
            self.assertEqual(store.local_asset_path(record).read_bytes(), image.read_bytes())
            with patch.object(wiki_render, "wiki_data", store):
                self.assertTrue(wiki_render._resolve_asset_url(name).startswith("data:image/png;base64,"))

    async def test_same_release_repairs_a_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            install_dir = root / "installed" / "wiki_data"
            server = FixtureReleaseServer(package, "fixture-v1")
            store = WikiDataStore(install_dir)
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync, "wiki_data", store),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                installed = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)
                self.assertTrue(installed["ok"])
                (install_dir / "ships.json").unlink()
                server.downloads.clear()
                repaired = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)

            self.assertTrue(repaired["ok"])
            self.assertEqual(server.downloads, ["ships.json"])
            self.assertEqual((install_dir / "ships.json").read_bytes(), (package / "ships.json").read_bytes())

    async def test_reload_failure_restores_previous_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            old_detail = (package / "ships/enterprise.json").read_bytes()
            (package / "ships/enterprise.json").write_bytes(old_detail.replace(b"SSR", b"UR "))
            for raises in (False, True):
                with self.subTest(raises=raises):
                    install_dir = copy_fixture_package(root / "installed" / str(raises) / "wiki_data")
                    (install_dir / "release.json").write_text(
                        json.dumps({"version": "fixture-v1", "files": file_manifest(install_dir)}), encoding="utf-8"
                    )
                    server = FixtureReleaseServer(package, "fixture-v2")
                    calls = []
                    store = WikiDataStore(install_dir)
                    reload_store = store.reload

                    def reload(force=False):
                        calls.append(force)
                        if len(calls) == 1:
                            if raises:
                                raise RuntimeError("reload failed")
                            return False
                        return reload_store(force=force)

                    with (
                        patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                        patch.object(wiki_sync, "wiki_data", store),
                        patch.object(store, "reload", reload),
                        patch.object(wiki_sync.httpx, "AsyncClient", server.client),
                    ):
                        result = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)

                    self.assertFalse(result["ok"])
                    self.assertEqual(calls, [True, True])
                    self.assertEqual((install_dir / "ships/enterprise.json").read_bytes(), old_detail)

    async def test_rejects_mutable_latest_file_endpoints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            install_dir = root / "installed" / "wiki_data"
            server = FixtureReleaseServer(package, "fixture-v2", endpoint_version="latest")
            store = SimpleNamespace(reload=lambda force=False: True)
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync, "wiki_data", store),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                result = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)

            self.assertFalse(result["ok"])
            self.assertEqual(server.downloads, [])
            self.assertFalse(install_dir.exists())

    async def test_release_and_file_manifest_versions_must_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            install_dir = copy_fixture_package(root / "installed" / "wiki_data")
            old = (install_dir / "ships.json").read_bytes()
            server = FixtureReleaseServer(copy_fixture_package(root / "package"), "fixture-v2")
            server.listing["version"] = "fixture-v3"
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                result = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)
            self.assertFalse(result["ok"])
            self.assertEqual(server.downloads, [])
            self.assertEqual((install_dir / "ships.json").read_bytes(), old)

    async def test_http_failure_preserves_old_data_and_redacts_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            install_dir = copy_fixture_package(root / "installed" / "wiki_data")
            old = (install_dir / "ships.json").read_bytes()
            server = FixtureReleaseServer(copy_fixture_package(root / "package"), "fixture-v2")
            server.listing["file_download_url_template"] += "&token=secret-value"
            server.file_errors["ships.json"] = 503
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
                patch.object(wiki_sync.logger, "warning") as warning,
            ):
                result = await wiki_sync.sync_wiki_data_package(base_url=server.base_url, force=True)
            self.assertFalse(result["ok"])
            self.assertIn("HTTP 503", result["message"])
            self.assertNotIn("secret-value", result["message"])
            self.assertNotIn("secret-value", str(warning.call_args))
            self.assertEqual((install_dir / "ships.json").read_bytes(), old)

    async def test_unmanaged_file_conflict_leaves_file_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            install_dir = copy_fixture_package(root / "installed" / "wiki_data")
            custom_file = install_dir / "ships.json"
            custom_file.write_text('{"custom": true}', encoding="utf-8")
            server = FixtureReleaseServer(copy_fixture_package(root / "package"), "fixture-v2")
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                result = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)
            self.assertFalse(result["ok"])
            self.assertIn("未托管文件", result["message"])
            self.assertEqual(custom_file.read_text(encoding="utf-8"), '{"custom": true}')

    async def test_cancelled_sync_closes_downloads_and_keeps_previous_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            install_dir = copy_fixture_package(root / "installed" / "wiki_data")
            old = (install_dir / "ships.json").read_bytes()
            server = FixtureReleaseServer(package, "fixture-v2")
            started = asyncio.Event()
            finish = asyncio.Event()
            closed = []

            class SlowStream(httpx.AsyncByteStream):
                async def __aiter__(self):
                    started.set()
                    await finish.wait()
                    yield (package / "ships.json").read_bytes()

                async def aclose(self):
                    closed.append(True)

            respond = server.respond

            def delayed(request: httpx.Request) -> httpx.Response:
                if request.url.path.endswith("/file") and request.url.params["path"] == "ships.json":
                    return httpx.Response(200, stream=SlowStream())
                return respond(request)

            server.respond = delayed
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                task = asyncio.create_task(wiki_sync.sync_wiki_data_package(base_url=server.base_url, force=True))
                await asyncio.wait_for(started.wait(), timeout=5)
                task.cancel()
                finish.set()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            self.assertEqual(closed, [True])
            self.assertEqual((install_dir / "ships.json").read_bytes(), old)
            self.assertEqual(list(install_dir.parent.glob(".wiki_data_files_*")), [])

    def test_resolves_manifest_zip_and_directory_urls(self) -> None:
        self.assertEqual(
            wiki_sync._resolve_release_urls("https://example.test/release/manifest.json"),
            {
                "manifest": "https://example.test/release/manifest.json",
            },
        )
        self.assertEqual(
            wiki_sync._resolve_release_urls("https://example.test/release/wiki_data.zip"),
            {
                "manifest": "https://example.test/release/manifest.json",
            },
        )
        self.assertEqual(
            wiki_sync._resolve_release_urls("https://example.test/release"),
            {
                "manifest": "https://example.test/release/manifest.json",
            },
        )

    async def test_first_install_no_change_and_forced_sync_use_file_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            install_dir = root / "installed" / "wiki_data"
            server = FixtureReleaseServer(package, "fixture-v1")
            store = WikiDataStore(install_dir)
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync, "wiki_data", store),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                installed = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)
                self.assertTrue(installed["ok"], installed["message"])
                self.assertEqual(installed["downloaded"], len(server.files))
                self.assertEqual(store.find_record("ship", "企业")["rarity"], "SSR")

                server.downloads.clear()
                unchanged = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)
                self.assertTrue(unchanged["ok"])
                self.assertFalse(unchanged["updated"])
                self.assertEqual(server.downloads, [])

                forced = await wiki_sync.sync_wiki_data_package(base_url=server.base_url, force=True)
                self.assertTrue(forced["ok"])
                self.assertEqual(forced["downloaded"], len(server.files))
                self.assertEqual(forced["reused"], 0)

            self.assertEqual(len(server.downloads), len(server.files))
            self.assertTrue(all(not path.endswith(".zip") for path in server.requests))
            self.assertIn("/api/releases/fixture-v1/files.json", server.requests)

    async def test_missing_file_manifest_never_falls_back_to_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            server = FixtureReleaseServer(copy_fixture_package(root / "package"), "fixture-v1")
            del server.release["files_manifest_url"]
            server.release["zip_url"] = "/api/releases/fixture-v1/wiki_data.zip"
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", root / "installed" / "wiki_data"),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                result = await wiki_sync.sync_wiki_data_package(base_url=server.base_url, force=True)

            self.assertFalse(result["ok"])
            self.assertIn("逐文件清单", result["message"])
            self.assertEqual(server.requests, ["/api/releases/latest/manifest.json"])

    async def test_incremental_sync_reuses_verified_files_and_preserves_unmanaged_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            initial = copy_fixture_package(root / "initial")
            install_dir = root / "installed" / "wiki_data"
            shutil.copytree(initial, install_dir)
            changed_name = "ships/enterprise.json"
            old_detail = (install_dir / changed_name).read_bytes()
            (install_dir / "obsolete.txt").write_text("old release", encoding="utf-8")
            (install_dir / "personal-notes.txt").write_text("keep me", encoding="utf-8")
            old_files = file_manifest(install_dir)
            old_files = [item for item in old_files if item["name"] != "personal-notes.txt"]
            (install_dir / "release.json").write_text(
                json.dumps({"version": "fixture-v1", "files": old_files}), encoding="utf-8"
            )

            updated = copy_fixture_package(root / "updated")
            updated_detail = old_detail.replace(b"SSR", b"UR ")
            self.assertEqual(len(updated_detail), len(old_detail))
            self.assertNotEqual(updated_detail, old_detail)
            (updated / changed_name).write_bytes(updated_detail)
            server = FixtureReleaseServer(updated, "fixture-v2")
            store = WikiDataStore(install_dir)
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync, "wiki_data", store),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                result = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)

            self.assertTrue(result["ok"], result["message"])
            self.assertEqual(result["downloaded"], 1)
            self.assertEqual(result["reused"], len(server.files) - 1)
            self.assertEqual(server.downloads, [changed_name])
            self.assertEqual((install_dir / changed_name).read_bytes(), updated_detail)
            self.assertEqual((install_dir / "personal-notes.txt").read_text(encoding="utf-8"), "keep me")
            self.assertFalse((install_dir / "obsolete.txt").exists())
            self.assertIn("下载 1", wiki_sync.format_sync_result(result))

    async def test_repair_downloads_only_corrupt_member_in_folder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            directory = package / "assets" / "portraits"
            directory.mkdir(parents=True)
            (directory / "damaged.png").write_bytes(b"good")
            (directory / "sibling.png").write_bytes(b"keep")
            server = FixtureReleaseServer(package, "fixture-v1")
            install_dir = root / "installed" / "wiki_data"
            store = WikiDataStore(install_dir)
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync, "wiki_data", store),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                initial = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)
                self.assertTrue(initial["ok"], initial["message"])
                server.downloads.clear()
                name = "assets/portraits/damaged.png"
                (install_dir / name).write_bytes(b"evil")
                repaired = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)

            self.assertTrue(repaired["ok"], repaired["message"])
            self.assertEqual(server.downloads, [name])
            self.assertEqual(repaired["reused"], len(server.files) - 1)
            self.assertEqual((install_dir / name).read_bytes(), b"good")
            self.assertEqual((install_dir / "assets/portraits/sibling.png").read_bytes(), b"keep")

    async def test_file_manifest_rejects_unsafe_members_before_download_or_replace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            install_dir = copy_fixture_package(root / "installed" / "wiki_data")
            old_manifest = (install_dir / "manifest.json").read_bytes()
            for name in ("../escaped.json", "folder/CON.png", "release.json", "ships.json/child"):
                with self.subTest(name=name):
                    server = FixtureReleaseServer(package, "fixture-v2")
                    server.files.append({"name": name, "size": 1, "sha256": hashlib.sha256(b"x").hexdigest()})
                    with (
                        patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                        patch.object(wiki_sync.httpx, "AsyncClient", server.client),
                    ):
                        result = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)
                    self.assertFalse(result["ok"])
                    self.assertEqual(server.downloads, [])
                    self.assertEqual((install_dir / "manifest.json").read_bytes(), old_manifest)
            self.assertFalse((root / "escaped.json").exists())

    async def test_corrupt_download_and_invalid_index_leave_previous_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = copy_fixture_package(root / "package")
            install_dir = copy_fixture_package(root / "installed" / "wiki_data")
            (install_dir / "release.json").write_text(
                json.dumps({"version": "fixture-v1", "files": file_manifest(install_dir)}), encoding="utf-8"
            )
            old_ships = (install_dir / "ships.json").read_bytes()

            server = FixtureReleaseServer(package, "fixture-v2")
            server.overrides["ships.json"] = b"x" * len(old_ships)
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                corrupt = await wiki_sync.sync_wiki_data_package(base_url=server.base_url, force=True)
            self.assertFalse(corrupt["ok"])
            self.assertIn("SHA-256", corrupt["message"])
            self.assertEqual((install_dir / "ships.json").read_bytes(), old_ships)

            (package / "ships.json").write_text("{invalid", encoding="utf-8")
            server = FixtureReleaseServer(package, "fixture-v3")
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
            ):
                invalid = await wiki_sync.sync_wiki_data_package(base_url=server.base_url, force=True)
            self.assertFalse(invalid["ok"])
            self.assertIn("ships.json", invalid["message"])
            self.assertEqual((install_dir / "ships.json").read_bytes(), old_ships)


class WikiRenderContractTest(unittest.TestCase):
    def tearDown(self) -> None:
        wiki_render.clear_renderer_cache()

    def test_preparation_errors_return_to_image_fallback_with_diagnostics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            store = WikiDataStore(package)
            self.assertTrue(store.reload(force=True))
            receipts: list[str] = []
            bridge = types.ModuleType("gsuid_core.ai_core.trigger_bridge")
            bridge.ai_return = receipts.append
            failures = (
                patch.object(store, "ship_recommendations", side_effect=ValueError("invalid shard")),
                patch.object(wiki_render, "_record_with_local_asset_urls", side_effect=OSError("unreadable asset")),
            )
            with (
                patch.object(wiki_render, "wiki_data", store),
                patch.dict(sys.modules, {"gsuid_core.ai_core.trigger_bridge": bridge}),
            ):
                for failure in failures:
                    with failure, patch.object(wiki_render.logger, "warning") as warning:
                        self.assertIsNone(asyncio.run(wiki_render.render_wiki_record_image("ships", "企业")))
                        warning.assert_called_once()
            self.assertTrue(all("企业" in receipt for receipt in receipts))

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
                image_url = with_local_assets["assets"][0]["image_url"]
                self.assertTrue(image_url.startswith("data:text/plain;base64,"))
                self.assertEqual(
                    base64.b64decode(image_url.split(",", 1)[1]),
                    (package_dir / "assets/ships/enterprise_asset.txt").read_bytes(),
                )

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
                self.assertIsNone(wiki_render._renderer_candidates("equipments"))
                self.assertIsNone(wiki_render._renderer_candidates("augments"))
                self.assertIsNone(wiki_render._renderer_candidates("stages"))
                renderer = wiki_render._load_renderer()
                self.assertIsNotNone(renderer)
                html = renderer.render_record_page({"name": "企业", "nation": "白鹰"}, screenshot=True)
                self.assertIn("企业", html)

            self.assertIsNotNone(candidate)
            self.assertEqual(candidate.name, "preview_renderer_snapshot.py")


def copy_fixture_package(target: Path) -> Path:
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(FIXTURE_PACKAGE, target)
    return target


def file_manifest(package_dir: Path) -> list[dict[str, object]]:
    return [
        {
            "name": path.relative_to(package_dir).as_posix(),
            "size": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        for path in sorted(package_dir.rglob("*"))
        if path.is_file()
    ]


class FixtureReleaseServer:
    def __init__(self, package: Path, version: str, *, endpoint_version: str | None = None) -> None:
        self.package = package
        self.version = version
        self.endpoint_version = endpoint_version or version
        self.base_url = "https://fixture.local/api/releases/latest"
        self.downloads: list[str] = []
        self.requests: list[str] = []
        self.client_class = httpx.AsyncClient
        self.files = file_manifest(package)
        root = f"/api/releases/{self.endpoint_version}"
        template = f"{root}/file?path={{path}}"
        self.release = {
            "version": self.version,
            "package_schema_version": 2,
            "files_manifest_url": f"{root}/files.json",
            "file_download_url_template": template,
        }
        self.listing = {
            "format_version": 1,
            "version": self.version,
            "file_download_url_template": template,
            "files": self.files,
        }
        self.overrides: dict[str, bytes] = {}
        self.file_errors: dict[str, int] = {}

    def client(self, **kwargs):
        return self.client_class(transport=httpx.MockTransport(self.respond), **kwargs)

    def respond(self, request: httpx.Request) -> httpx.Response:
        root = f"/api/releases/{self.endpoint_version}"
        self.requests.append(request.url.path)
        if request.url.path == "/api/releases/latest/manifest.json":
            return httpx.Response(200, json=self.release)
        if request.url.path == f"{root}/files.json":
            return httpx.Response(200, json=self.listing)
        if request.url.path == f"{root}/file":
            name = request.url.params["path"]
            self.downloads.append(name)
            if name in self.file_errors:
                return httpx.Response(self.file_errors[name])
            data = self.overrides[name] if name in self.overrides else (self.package / name).read_bytes()
            return httpx.Response(200, content=data)
        return httpx.Response(404)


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

    registry = types.ModuleType("gsuid_core.ai_core.register")
    registry.replace_plugin_aliases = discard_alias_snapshot
    sys.modules.setdefault("gsuid_core.ai_core.register", registry)

    plugins_config = types.ModuleType("gsuid_core.utils.plugins_config")
    plugins_config.__path__ = []
    sys.modules.setdefault("gsuid_core.utils.plugins_config", plugins_config)

    models = types.ModuleType("gsuid_core.utils.plugins_config.models")
    models.GSC = object
    models.GsStrConfig = StubConfig
    models.GsBoolConfig = StubConfig
    models.GsIntConfig = StubConfig
    sys.modules.setdefault("gsuid_core.utils.plugins_config.models", models)

    gs_config = types.ModuleType("gsuid_core.utils.plugins_config.gs_config")
    gs_config.StringConfig = StubStringConfig
    sys.modules.setdefault("gsuid_core.utils.plugins_config.gs_config", gs_config)


def discard_alias_snapshot(plugin: str, aliases: dict[str, list[str]]) -> None:
    # Core 路由由独立进程的 test_ai_access 验证；此处仅隔离宿主依赖。
    pass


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
    def __init__(self, _name: str, _description: str, default, options: list[int] | None = None):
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
