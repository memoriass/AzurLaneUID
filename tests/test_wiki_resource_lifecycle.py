from __future__ import annotations

import sys
import unittest
import importlib.util
from types import SimpleNamespace
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from unittest.mock import AsyncMock, patch

from test_wiki_release_contract import REPO_ROOT
from apscheduler.schedulers.asyncio import AsyncIOScheduler


def load_resource_module():
    services = {}

    class Service:
        def __init__(self, name: str, pm: int = 6):
            self.pm = pm
            self.commands = {}
            services[name] = self

        def on_command(self, names):
            return self.register(names)

        def on_fullmatch(self, names):
            return self.register(names)

        def register(self, names):
            def decorate(func):
                for name in (names,) if isinstance(names, str) else names:
                    self.commands[name] = func
                return func

            return decorate

    scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")
    stubs = {
        "gsuid_core.sv": SimpleNamespace(SV=Service),
        "gsuid_core.bot": SimpleNamespace(Bot=object),
        "gsuid_core.models": SimpleNamespace(Event=object),
        "gsuid_core.server": SimpleNamespace(on_core_start=lambda func: func),
        "gsuid_core.aps": SimpleNamespace(scheduler=scheduler),
    }
    path = REPO_ROOT / "AzurLaneUID/aluid_resource/__init__.py"
    spec = importlib.util.spec_from_file_location("AzurLaneUID.aluid_resource", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, stubs):
        spec.loader.exec_module(module)
    return module, services, scheduler


class WikiResourceLifecycleTest(unittest.IsolatedAsyncioTestCase):
    async def test_owner_download_commands_pass_force_and_keep_status_public(self) -> None:
        resource, services, _ = load_resource_module()
        self.assertEqual(services["AL资源"].pm, 6)
        download = services["AL资源下载"]
        self.assertEqual(download.pm, 1)
        bot = SimpleNamespace(send=AsyncMock())
        result = {"ok": True, "updated": False, "release": {}, "message": "ok"}
        with (
            patch.object(resource, "sync_wiki_data_package", AsyncMock(return_value=result)) as sync,
            patch.object(resource.wiki_data, "format_status", return_value="status"),
        ):
            await download.commands["补充资源"](bot, SimpleNamespace(command="补充资源", text=""))
            await download.commands["强制下载全部资源"](bot, SimpleNamespace(command="强制下载全部资源", text=""))
            await download.commands["同步数据"](
                bot, SimpleNamespace(command="同步数据", text="https://example.test/api/releases/latest force")
            )
            await services["AL资源"].commands["檢查更新"](bot, SimpleNamespace())
        self.assertEqual(sync.await_args_list[0].kwargs, {"base_url": "", "force": False})
        self.assertEqual(sync.await_args_list[1].kwargs, {"base_url": "", "force": True})
        self.assertEqual(
            sync.await_args_list[2].kwargs,
            {"base_url": "https://example.test/api/releases/latest", "force": True},
        )
        self.assertEqual(sync.await_args_list[3].kwargs, {"dry_run": True})
        self.assertEqual(bot.send.await_count, 8)

    async def test_startup_loads_local_data_before_sync_and_configures_daily_job(self) -> None:
        resource, _, scheduler = load_resource_module()
        values = {"AutoSyncWikiData": True, "WikiDataSyncTime": "03:45"}
        config = SimpleNamespace(get_config=lambda key, default=None: SimpleNamespace(data=values.get(key, default)))
        events = []

        def reload(force=False):
            events.append("load")
            return True

        async def sync():
            events.append("sync")
            return {"ok": True, "updated": False, "release": {}, "message": "unchanged"}

        with (
            patch.object(resource, "al_config", config),
            patch.object(resource.wiki_data, "reload", reload),
            patch.object(resource, "sync_wiki_data_package", sync),
        ):
            await resource.auto_sync_al_resource()
            self.assertEqual(events, ["load", "sync"])
            job = scheduler.get_job("aluid_wiki_sync")
            self.assertIsNotNone(job)
            assert job is not None
            start = datetime(2026, 1, 1, tzinfo=ZoneInfo("Asia/Shanghai"))
            next_run = job.trigger.get_next_fire_time(None, start)
            self.assertIsNotNone(next_run)
            assert next_run is not None
            self.assertLessEqual(start.replace(hour=3, minute=45), next_run)
            self.assertLessEqual(next_run, start.replace(hour=3, minute=45) + timedelta(hours=1))
            await job.func()
            self.assertEqual(events, ["load", "sync", "sync"])
            values["AutoSyncWikiData"] = False
            values["WikiDataSyncTime"] = ""
            await resource.auto_sync_al_resource()
            self.assertIsNone(scheduler.get_job("aluid_wiki_sync"))

    async def test_invalid_daily_time_reports_error_without_scheduling(self) -> None:
        resource, _, scheduler = load_resource_module()
        values = {"AutoSyncWikiData": False, "WikiDataSyncTime": "25:30"}
        config = SimpleNamespace(get_config=lambda key, default=None: SimpleNamespace(data=values.get(key, default)))
        with (
            patch.object(resource, "al_config", config),
            patch.object(resource.wiki_data, "reload", return_value=True),
            patch.object(resource.logger, "warning") as warning,
        ):
            await resource.auto_sync_al_resource()
        self.assertIsNone(scheduler.get_job("aluid_wiki_sync"))
        warning.assert_called_once()


if __name__ == "__main__":
    unittest.main()
