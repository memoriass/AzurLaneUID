from __future__ import annotations

import json
import shutil
import asyncio
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_wiki_release_contract import WikiDataStore, FixtureReleaseServer, wiki_sync, copy_fixture_package
from AzurLaneUID.utils.wiki_recommendation_shards import (
    SHARDS_INDEX,
    SHARDS_TARGETS,
    SHARDS_ENTRYPOINT,
    RECOMMENDATIONS_FILE,
)


def make_sharded_release(directory: Path, version: str, revision: int) -> tuple[FixtureReleaseServer, str]:
    package = copy_fixture_package(directory)
    ships = {
        "ship-a": {
            "id": "ship-a",
            "name": "企业",
            "status": "captured",
            "revision_id": revision,
            "groups": [],
            "special_references": [],
        }
    }
    targets = {}
    digest = hashlib.sha256(b"ship-a").hexdigest()
    shard = f"recommendations/ships/{digest}.json"
    for name, data in {
        RECOMMENDATIONS_FILE: {"schema_version": 1, "ships": ships, "targets": targets, "issues": []},
        SHARDS_INDEX: {"schema_version": 1, "ships": {"ship-a": shard}, "targets_path": SHARDS_TARGETS, "issues": []},
        SHARDS_TARGETS: targets,
        shard: ships["ship-a"],
    }.items():
        path = package / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    server = FixtureReleaseServer(package, version)
    server.release.update(
        {
            "files": server.files,
            "entrypoints": {
                "equipment_recommendations": RECOMMENDATIONS_FILE,
                SHARDS_ENTRYPOINT: SHARDS_INDEX,
            },
        }
    )
    return server, shard


class RecommendationShardSyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_download_preview_reads_only_manifests_and_preserves_local_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            server, shard = make_sharded_release(root / "package", "fixture-v1", 101)
            installed = root / "installed"
            total_files = len(server.files) - 1
            total_bytes = sum(entry["size"] for entry in server.files if entry["name"] != RECOMMENDATIONS_FILE)
            with (
                patch.object(wiki_sync, "WIKI_DATA_PATH", installed),
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
                patch.object(wiki_sync.wiki_data, "reload", side_effect=AssertionError("preview reloaded data")),
            ):
                first = await wiki_sync.sync_wiki_data_package(base_url=server.base_url, dry_run=True)
                self.assertTrue(first["ok"], first["message"])
                self.assertFalse(installed.exists())
                self.assertEqual(
                    (first["preview"]["downloaded"], first["preview"]["download_bytes"]), (total_files, total_bytes)
                )
                shutil.copytree(server.package, installed)
                (installed / shard).write_bytes(b"x" * (installed / shard).stat().st_size)
                (installed / "aliases.json").unlink()
                before = {p.relative_to(installed): p.read_bytes() for p in installed.rglob("*") if p.is_file()}
                for force in (False, True):
                    with self.subTest(force=force):
                        result = await wiki_sync.sync_wiki_data_package(
                            base_url=server.base_url, force=force, dry_run=True
                        )
                        self.assertTrue(result["ok"], result["message"])
                        expected_bytes = (
                            total_bytes
                            if force
                            else sum(
                                entry["size"] for entry in server.files if entry["name"] in {shard, "aliases.json"}
                            )
                        )
                        plan = result["preview"]
                        self.assertEqual(plan["downloaded"], total_files if force else 2)
                        self.assertEqual(plan["reused"], 0 if force else total_files - 2)
                        self.assertEqual(plan["download_bytes"], expected_bytes)
                        self.assertEqual(plan["reused_bytes"], total_bytes - expected_bytes)
                        self.assertFalse(result["updated"])
                        self.assertIn("待下载", wiki_sync.format_sync_result(result))
                self.assertEqual(
                    before, {p.relative_to(installed): p.read_bytes() for p in installed.rglob("*") if p.is_file()}
                )
                server.listing["version"] = "different-version"
                invalid = await wiki_sync.sync_wiki_data_package(base_url=server.base_url, dry_run=True)
                self.assertFalse(invalid["ok"])
                self.assertIn("版本", invalid["message"])
                self.assertEqual(server.downloads, [])
                self.assertEqual(
                    set(server.requests), {"/api/releases/latest/manifest.json", "/api/releases/fixture-v1/files.json"}
                )
                children = await asyncio.to_thread(lambda: {p.name for p in root.iterdir()})
                self.assertEqual(children, {"package", "installed"})

    async def test_single_ship_reads_current_shard_without_unrelated_details(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            server, shard = make_sharded_release(root / "package", "fixture-v1", 101)
            index_path = server.package / SHARDS_INDEX
            index = json.loads(index_path.read_text(encoding="utf-8"))
            other = f"recommendations/ships/{hashlib.sha256(b'ship-b').hexdigest()}.json"
            index["ships"]["ship-b"] = other
            index_path.write_text(json.dumps(index), encoding="utf-8")
            (server.package / other).write_text("invalid JSON", encoding="utf-8")
            store = WikiDataStore(server.package)
            store.reload(force=True)
            record = {"id": "ship-a", "name": "企业"}
            result = store.ship_recommendations(record)
            self.assertIsNotNone(result)
            assert result is not None
            self.assertEqual(result["revision_id"], 101)
            self.assertIsNone(store.ship_recommendations({"id": "absent", "name": "未知"}))
            with self.assertRaises(ValueError):
                store.recommendation_projection()
            changed = json.loads((server.package / shard).read_text(encoding="utf-8"))
            changed["revision_id"] = 102
            (server.package / shard).write_text(json.dumps(changed), encoding="utf-8")
            self.assertEqual(store.ship_recommendations(record)["revision_id"], 102)

    async def test_sharded_first_install_incremental_sync_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            install_dir = root / "installed" / "wiki_data"
            store = WikiDataStore(install_dir)
            first, shard = make_sharded_release(root / "first", "fixture-v1", 101)
            second, _ = make_sharded_release(root / "second", "fixture-v2", 102)

            async def sync(server):
                with patch.object(wiki_sync.httpx, "AsyncClient", server.client):
                    return await wiki_sync.sync_wiki_data_package(base_url=server.base_url)

            with patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir), patch.object(wiki_sync, "wiki_data", store):
                installed = await sync(first)
                self.assertTrue(installed["ok"], installed["message"])
                self.assertEqual(installed["downloaded"], len(first.files) - 1)
                self.assertNotIn(RECOMMENDATIONS_FILE, first.downloads)
                self.assertEqual(store.recommendation_projection()["ships"]["ship-a"]["revision_id"], 101)
                marker = json.loads((install_dir / "release.json").read_bytes())
                self.assertEqual(marker["recommendation_profile"], "sharded-v1")
                self.assertNotIn(RECOMMENDATIONS_FILE, {item["name"] for item in marker["files"]})

                second.overrides[shard] = b"x" * (second.package / shard).stat().st_size
                bad_file = await sync(second)
                self.assertFalse(bad_file["ok"])
                self.assertIn("SHA-256", bad_file["message"])
                self.assertEqual(json.loads((install_dir / "release.json").read_bytes())["version"], "fixture-v1")
                del second.overrides[shard]

                with patch.object(store, "reload", side_effect=[False, True]):
                    failed_reload = await sync(second)
                self.assertFalse(failed_reload["ok"])
                self.assertEqual(json.loads((install_dir / shard).read_bytes())["revision_id"], 101)

                second.downloads.clear()
                updated = await sync(second)
                self.assertTrue(updated["ok"], updated["message"])
                self.assertEqual(second.downloads, [shard])
                self.assertEqual(store.recommendation_projection()["ships"]["ship-a"]["revision_id"], 102)

                second.downloads.clear()
                current = await sync(second)
                self.assertTrue(current["ok"], current["message"])
                self.assertFalse(current["updated"])
                self.assertEqual(second.downloads, [])

    async def test_legacy_install_and_same_version_switch_to_shards(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            install_dir = root / "installed" / "wiki_data"
            store = WikiDataStore(install_dir)
            server, _ = make_sharded_release(root / "package", "fixture-v1", 101)
            declared = server.release["entrypoints"].pop(SHARDS_ENTRYPOINT)
            with (
                patch.object(wiki_sync.httpx, "AsyncClient", server.client),
                patch.object(wiki_sync, "WIKI_DATA_PATH", install_dir),
                patch.object(wiki_sync, "wiki_data", store),
            ):
                legacy = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)
                self.assertTrue(legacy["ok"], legacy["message"])
                self.assertTrue((install_dir / RECOMMENDATIONS_FILE).is_file())
                server.release["entrypoints"][SHARDS_ENTRYPOINT] = declared
                server.downloads.clear()
                switched = await wiki_sync.sync_wiki_data_package(base_url=server.base_url)
                self.assertTrue(switched["ok"], switched["message"])
                self.assertTrue(switched["updated"])
                self.assertEqual(server.downloads, [])
                self.assertFalse((install_dir / RECOMMENDATIONS_FILE).exists())
                self.assertEqual(store.recommendation_projection()["ships"]["ship-a"]["revision_id"], 101)
