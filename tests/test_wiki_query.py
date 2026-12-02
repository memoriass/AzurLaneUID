import json
import tempfile
import unittest
import importlib
from pathlib import Path
from unittest.mock import patch

from test_wiki_release_contract import FIXTURE_PACKAGE, WikiDataStore, copy_fixture_package

wiki_query = importlib.import_module("AzurLaneUID.utils.wiki_query")


class WikiQueryTests(unittest.TestCase):
    def test_equipment_alias_conversion_preserves_models_and_tiers(self) -> None:
        from AzurLaneUID.utils.alias import convert_alias

        for name in ("三联装406mm主炮Mk6T3", "四联装533mm磁性鱼雷T2", "双联装410mm主炮T3"):
            with self.subTest(name=name):
                self.assertEqual(name, convert_alias(name, "equipment"))

    def test_split_detail_identity_and_business_sections_are_available_to_ai(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            path = package / "ships/enterprise.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["id"] = "s1"
            index_path = package / "ships.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["企业"]["id"] = "s1"
            index_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
            record["cleaned_fields"] = {"level": "120", "skills": [{"name": "旧技能"}]}
            record["standard_fields"] = {
                "identity": {"id": "s1", "name": "企业", "entity": "ships"},
                "source": {"wiki_url": record["wiki_url"]},
                "profile": {"ship_type": "航母"},
                "sections": {"skills": [{"name": "Lucky E", "desc": "技能等级 10"}]},
                "assets": {"by_kind": {"portrait": ["render-only.png"]}},
                "plugin": {"detail_path": "ships/enterprise.json"},
            }
            path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                catalog = wiki_query.query_catalog("ships", "航母")
                self.assertIn("ships:s1", catalog)
                result = wiki_query.query_entry("ships", "ships:s1")
                for expected in ("企业", "ships:s1", "120", "Lucky E", "技能等级 10", record["wiki_url"]):
                    self.assertIn(expected, result)
                self.assertNotIn("旧技能", result)
                self.assertNotIn("render-only.png", result)
                self.assertNotIn("detail_path", result)
                self.assertIn("未找到", wiki_query.query_entry("ships", "ships:missing"))
                self.assertIn("类型不一致", wiki_query.query_entry("ships", "equipments:s1"))

    def test_standard_profile_is_used_for_both_filter_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            path = package / "ships/enterprise.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["cleaned_fields"] = {"nation": "白鹰"}
            record["standard_fields"] = {"profile": {"nation": "皇家"}}
            path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                self.assertIn("企业", wiki_query.query_catalog("ships", "皇家"))
                self.assertIn("共 0 条", wiki_query.query_catalog("ships", "白鹰"))
                self.assertNotIn("白鹰", wiki_query.query_entry("ships", "企业"))

    def test_exact_id_reads_only_selected_detail_and_rejects_identity_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            index_path = package / "ships.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["坏条目"] = {"id": "bad", "name": "坏条目", "detail_path": "ships/bad.json"}
            index["企业"]["id"] = "s1"
            # 坏详情排在前面，不能阻断另一条确定 ID 的查询。
            index = {"坏条目": index["坏条目"], "企业": index["企业"]}
            index_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
            (package / "ships/bad.json").write_text('{"name": "坏条目", "profile": []}', encoding="utf-8")
            path = package / "ships/enterprise.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["id"] = "s1"
            path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            store = WikiDataStore(package)
            with patch.object(wiki_query, "wiki_data", store):
                self.assertIn("企业", wiki_query.query_entry("ships", "ships:s1"))
                record["id"] = "different"
                path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
                store.reload(force=True)
                self.assertIn("身份不一致", wiki_query.query_entry("ships", "ships:s1"))

    def test_fuzzy_names_require_selection_and_exact_external_alias_still_works(self) -> None:
        with patch.object(wiki_query, "wiki_data", WikiDataStore(FIXTURE_PACKAGE)):
            self.assertIn("请确认", wiki_query.query_entry("ships", "企"))
            self.assertNotIn("来源：", wiki_query.query_entry("ships", "企"))
            self.assertIn("来源：", wiki_query.query_entry("ships", "enterprise-flat"))
            self.assertIn("来源：", wiki_query.query_entry("ships", "TTK"))
            self.assertIn("企业", wiki_query.query_catalog("ships", "ttk"))
            self.assertIn("企业", wiki_query.query_catalog("ships", "enterprise-flat"))

    def test_local_alias_conflict_requires_selection_and_removed_targets_are_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            index_path = package / "ships.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["其他舰船"] = {"id": "other", "name": "其他舰船", "aliases": ["ttk"]}
            index_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
            store = WikiDataStore(package)
            with patch.object(wiki_query, "wiki_data", store):
                result = wiki_query.query_entry("ships", "ttk")
                self.assertIn("匹配到多个", result)
                self.assertIn("企业", result)
                self.assertIn("其他舰船", result)
                self.assertNotIn("来源：", result)
                index.pop("其他舰船")
                index_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
                store.reload(force=True)
                self.assertIn("来源：", wiki_query.query_entry("ships", "ttk"))
                self.assertIn("未找到", wiki_query.query_entry("ships", "贝爷"))

    def test_four_entity_queries_preserve_normalized_details_and_filter_profiles(self) -> None:
        cases = (
            ("ships", "enterprise", "ent", "企业", "nation", "皇家"),
            ("equipments", "high_performance_fire_control_radar", "金火控", "高性能火控雷达", "equipment_type", "设备"),
            ("augments", "lucky_anchor", "企业兵装", "幸运舰锚", "augment_type", "专属兵装"),
            ("stages", "1-1", "第一章第一关", "1-1", "stage_type", "主线"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            for entity, filename, alias, name, key, value in cases:
                with self.subTest(entity=entity):
                    record = {
                        "name": name,
                        "wiki_url": f"https://wiki.biligame.com/blhx/{name}",
                        "cleaned_fields": {"attributes": {"测试属性": "条件一"}},
                        "standard_fields": {"profile": {key: value}, "skills": ["条件二"]},
                        "profile": {"description": "条件三"},
                    }
                    (package / entity / f"{filename}.json").write_text(
                        json.dumps(record, ensure_ascii=False), encoding="utf-8"
                    )
                    with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                        summary = wiki_query.query_entry(entity, alias)
                        for expected in (name, "条件一", "条件二", "条件三", record["wiki_url"]):
                            self.assertIn(expected, summary)
                        self.assertIn(name, wiki_query.query_catalog(entity, value))

    def test_catalog_faction_from_cleaned_fields_and_twenty_item_pages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            index = {}
            for number in range(21):
                name = f"测试舰{number:02d}"
                detail_path = f"ships/ship{number:02d}.json"
                index[name] = {"name": name, "entity": "ships", "detail_path": detail_path}
                record = {"name": name, "cleaned_fields": {"nation": "皇家", "ship_type": "航母"}}
                (package / detail_path).write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            (package / "ships.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
            with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                first = wiki_query.query_catalog("ships", "皇家 航母")
                second = wiki_query.query_catalog("ships", "皇家 航母", 2)
                self.assertIn("共 21 条", first)
                self.assertEqual(len(first.splitlines()), 21)
                self.assertIn("测试舰00", first)
                self.assertNotIn("测试舰20", first)
                self.assertIn("测试舰20", second)
                self.assertEqual(len(second.splitlines()), 2)

    def test_catalog_filters_cleaned_equipment_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            for detail in (package / "equipments").glob("*.json"):
                record = json.loads(detail.read_text(encoding="utf-8"))
                record["cleaned_fields"] = {"equipment_type": "防空炮", "rarity": "UR"}
                record.pop("rarity", None)
                record.pop("equipment_type", None)
                detail.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                result = wiki_query.query_catalog("equipments", "防空炮 UR")
                self.assertIn("共 1 条", result)
                self.assertIn("防空炮", result)

    def test_catalog_filters_existing_package_facets(self) -> None:
        cases = (
            ("ships", "enterprise", "白鹰 航母", {"nation": "白鹰", "ship_type": "航母"}),
            (
                "equipments",
                "high_performance_fire_control_radar",
                "设备 火控",
                {"equipment_type": "设备", "equipment_subtype": "火控"},
            ),
            ("augments", "lucky_anchor", "专属兵装 企业", {"augment_type": "专属兵装", "target": "企业"}),
            ("stages", "1-1", "第一章 困难", {"chapter": "第一章", "difficulty": "困难"}),
        )
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            for entity, filename, filters, profile in cases:
                with self.subTest(entity=entity):
                    path = package / entity / f"{filename}.json"
                    record = json.loads(path.read_text(encoding="utf-8"))
                    record["profile"] = profile
                    path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
                    with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                        result = wiki_query.query_catalog(entity, filters)
                        self.assertIn("共 1 条", result)
                        self.assertIn(record["name"], result)

    def test_alias_summary_and_filtered_catalog_follow_reloaded_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            detail = package / "ships/enterprise.json"
            record = json.loads(detail.read_text(encoding="utf-8"))
            record["profile"] = {"nation": "白鹰", "ship_type": "航母"}
            record["cleaned_fields"] = {"skills": [{"name": "Lucky E", "desc": "测试技能条件"}]}
            detail.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            store = WikiDataStore(package)
            with patch.object(wiki_query, "wiki_data", store):
                summary = wiki_query.query_entry("ships", "ent")
                self.assertIn("企业", summary)
                self.assertIn("测试技能条件", summary)
                self.assertIn("企业", wiki_query.query_catalog("ships", "白鹰 航母"))
                self.assertIn("共 0 条", wiki_query.query_catalog("ships", "皇家"))
                self.assertIn("页码超出范围", wiki_query.query_catalog("ships", "", 2))

                record["profile"]["nation"] = "皇家"
                record["nation"] = "皇家"
                detail.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
                store.reload(force=True)
                self.assertIn("企业", wiki_query.query_catalog("ships", "皇家"))
                self.assertIn("共 0 条", wiki_query.query_catalog("ships", "白鹰"))

    def test_missing_package_is_distinct_from_no_matching_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(wiki_query, "wiki_data", WikiDataStore(Path(tmp))):
                self.assertIn("尚未安装", wiki_query.query_entry("ships", "企业"))
                self.assertIn("尚未安装", wiki_query.query_catalog("ships"))
            with patch.object(wiki_query, "wiki_data", WikiDataStore(FIXTURE_PACKAGE)):
                self.assertIn("未找到", wiki_query.query_entry("ships", "不存在的舰船名称"))
                self.assertIn("共 0 条", wiki_query.query_catalog("ships", "不存在的舰船名称"))
                self.assertIn("页码必须", wiki_query.query_catalog("ships", page=0))
                self.assertIn("类型必须", wiki_query.query_catalog("unknown"))

    def test_ai_query_includes_verified_shared_recommendations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            targets = {}
            for entity, record_id in (("ships", "s1"), ("equipments", "123"), ("augments", "9")):
                index_path = package / f"{entity}.json"
                index = json.loads(index_path.read_text(encoding="utf-8"))
                for record in index.values():
                    record["id"] = record_id
                    path = package / record["detail_path"]
                    detail = json.loads(path.read_text(encoding="utf-8"))
                    detail["id"] = record_id
                    path.write_text(json.dumps(detail, ensure_ascii=False), encoding="utf-8")
                    if entity != "ships":
                        targets[f"{entity}:{record_id}"] = record
                index_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
            recommendation = {
                "id": "s1",
                "name": "企业",
                "status": "captured",
                "revision_id": 42,
                "source_url": "https://wiki.example/ship",
                "groups": [
                    {
                        "slot": 1,
                        "label": "来源槽位",
                        "rows": [
                            {
                                "rank": 2,
                                "note": "按需求选择",
                                "options": [
                                    {"name": "高性能火控雷达", "target_ref": "equipments:123", "status": "resolved"},
                                    {"name": "装备B", "target_ref": "equipments:missing"},
                                ],
                            }
                        ],
                    }
                ],
                "special_references": [
                    {
                        "source_field": "特殊配装推荐1",
                        "items": [{"name": "幸运舰锚", "target_ref": "augments:9", "status": "resolved"}],
                        "unparsed_items": ["复杂表达式"],
                    }
                ],
                "special_recommendations": {"特殊配装理由1": "来源说明"},
            }
            projection = {"ships": {"s1": recommendation}, "targets": targets}
            (package / "equipment_recommendations.json").write_text(
                json.dumps(projection, ensure_ascii=False), encoding="utf-8"
            )
            with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                result = wiki_query.query_ship_recommendations("ent")
                for value in (
                    "来源配装推荐",
                    "equipments:123",
                    "装备B [未关联]",
                    "augments:9",
                    "按需求选择",
                    "复杂表达式",
                    "来源说明",
                    "https://wiki.example/ship",
                    "42",
                ):
                    self.assertIn(value, result)
                self.assertIn("第 2 组", result)
                self.assertIn("高性能火控雷达", wiki_query.query_entry("equipments", "equipments:123"))
                self.assertIn("幸运舰锚", wiki_query.query_entry("augments", "augments:9"))
                self.assertIn("来源说明", wiki_query.query_entry("ships", "ent"))

                users = wiki_query.query_recommendation_users("equipments", "equipments:123")
                for value in ("企业", "ships:s1", "来源槽位", "按需求选择", "42"):
                    self.assertIn(value, users)
                self.assertIn("按命中的最前来源组排序", users)
                recommendation["groups"][0]["rows"].insert(
                    0, {"rank": 3, "note": "后续备选分组", "options": []}
                )
                recommendation["groups"].insert(
                    0, {"slot": 2, "label": "第二槽", "rows": [{"rank": 1, "note": "第二槽说明", "options": []}]}
                )
                (package / "equipment_recommendations.json").write_text(
                    json.dumps(projection, ensure_ascii=False), encoding="utf-8"
                )
                compact = wiki_query.query_ship_recommendations("ent", max_groups=1)
                self.assertIn("第二槽说明", compact)
                self.assertIn("共 2 组", compact)
                self.assertNotIn("后续备选分组", compact)
                self.assertLess(compact.index("槽位 1"), compact.index("槽位 2"))
                focused = wiki_query.query_ship_recommendations("ent", slot=1)
                self.assertIn("后续备选分组", focused)
                self.assertNotIn("第二槽说明", focused)
                self.assertLess(focused.index("第 2 组"), focused.index("第 3 组"))
                linked_option = recommendation["groups"][1]["rows"][1]["options"][0]
                linked_option["status"] = "unresolved"
                (package / "equipment_recommendations.json").write_text(
                    json.dumps(projection, ensure_ascii=False), encoding="utf-8"
                )
                self.assertIn("共 0 条", wiki_query.query_recommendation_users("equipments", "equipments:123"))
                self.assertIn("高性能火控雷达 [未关联]", wiki_query.query_ship_recommendations("ent"))
                linked_option["status"] = "resolved"
                projection["targets"]["equipments:123"]["id"] = "wrong"
                (package / "equipment_recommendations.json").write_text(
                    json.dumps(projection, ensure_ascii=False), encoding="utf-8"
                )
                wiki_query.wiki_data.reload(force=True)
                self.assertIn("不一致", wiki_query.query_recommendation_users("equipments", "equipments:123"))

    def test_ship_summary_does_not_repeat_raw_recommendation_projection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            detail = package / "ships/enterprise.json"
            record = json.loads(detail.read_text(encoding="utf-8"))
            record["standard_fields"] = {
                "sections": {
                    "equipment_recommendations": {"groups": [{"internal_reference": "raw-recommendation-marker"}]},
                    "skills": [{"name": "Lucky E"}],
                }
            }
            detail.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                result = wiki_query.query_entry("ships", "企业")
                self.assertIn("Lucky E", result)
                self.assertNotIn("raw-recommendation-marker", result)

    def test_recommendation_collection_states_and_invalid_data_stay_distinct(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            detail = package / "ships/enterprise.json"
            record = json.loads(detail.read_text(encoding="utf-8"))
            record["id"] = "s1"
            detail.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                self.assertIn("不能视为没有推荐", wiki_query.query_ship_recommendations("ent"))
                for status, expected in (
                    ("section_absent", "没有配装区"),
                    ("unrecognized", "采集不完整"),
                    ("historical_unverified", "采集不完整"),
                    ("captured", "未提供可展示的配装分组"),
                ):
                    projection = {"ships": {"s1": {"id": "s1", "name": "企业", "status": status}}}
                    (package / "equipment_recommendations.json").write_text(
                        json.dumps(projection, ensure_ascii=False), encoding="utf-8"
                    )
                    self.assertIn(expected, wiki_query.query_ship_recommendations("ent"))
                projection["ships"]["s1"]["revision_id"] = []
                (package / "equipment_recommendations.json").write_text(
                    json.dumps(projection, ensure_ascii=False), encoding="utf-8"
                )
                self.assertIn("格式错误", wiki_query.query_ship_recommendations("ent"))
                (package / "equipment_recommendations.json").write_text("{", encoding="utf-8")
                self.assertIn("格式错误", wiki_query.query_ship_recommendations("ent"))

    def test_invalid_record_returns_data_error_instead_of_empty_result(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = copy_fixture_package(Path(tmp) / "package")
            (package / "ships/enterprise.json").write_text(
                json.dumps({"name": "企业", "profile": ["invalid"]}), encoding="utf-8"
            )
            with patch.object(wiki_query, "wiki_data", WikiDataStore(package)):
                self.assertIn("格式错误", wiki_query.query_entry("ships", "企业"))
                self.assertIn("格式错误", wiki_query.query_catalog("ships"))
