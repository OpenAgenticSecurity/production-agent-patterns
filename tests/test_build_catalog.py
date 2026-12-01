from __future__ import annotations

import json
import pathlib
import re
import tempfile
import unittest

from helpers import REPO, edit, make_repo

import build_catalog


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_repo(pathlib.Path(self._tmp.name), generate=False)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def build(self) -> tuple[dict, list[str]]:
        return build_catalog.build(self.root)

    def assert_error(self, fragment: str) -> None:
        _, errors = self.build()
        self.assertTrue(
            any(fragment in e for e in errors),
            f"expected an error containing {fragment!r}, got {errors}",
        )


class ParsesEntries(Fixture):
    def test_valid_fixture_has_no_errors(self) -> None:
        _, errors = self.build()
        self.assertEqual(errors, [])

    def test_counts_every_entry_kind(self) -> None:
        catalog, _ = self.build()
        self.assertEqual(
            catalog["counts"],
            {"defects": 2, "patterns": 2, "checks": 2, "bindings": 1, "probes": 1},
        )

    def test_titles_come_from_both_languages(self) -> None:
        catalog, _ = self.build()
        pattern = catalog["patterns"][0]
        self.assertEqual(pattern["id"], "PAT-01-01")
        self.assertEqual(pattern["title"], "Heading pattern")
        self.assertEqual(pattern["title_zh"], "标题型模式")
        self.assertEqual(catalog["patterns"][1]["title"], "Bullet pattern")

    def test_table_metadata_is_attached_to_the_pattern(self) -> None:
        catalog, _ = self.build()
        second = catalog["patterns"][1]
        self.assertEqual(second["fixes"], ["DEF-01-02"])
        self.assertEqual(second["checks"], ["CHK-01-01", "CHK-01-02"])
        self.assertEqual(second["level"], "L2")
        self.assertEqual(second["evidence"], "derived")
        self.assertEqual(second["durability"], "model-dependent")

    def test_external_references_are_split_by_standard(self) -> None:
        catalog, _ = self.build()
        self.assertEqual(
            catalog["patterns"][0]["external"],
            {"aisvs": ["9.1.1", "9.1.2"], "asi": ["ASI08"]},
        )
        self.assertEqual(catalog["patterns"][1]["external"], {"aisvs": [], "asi": []})

    def test_defect_evidence_defaults_and_tag(self) -> None:
        catalog, _ = self.build()
        first, second = catalog["defects"]
        self.assertEqual(first["evidence"], "single-system")
        self.assertEqual(second["evidence"], "public")
        self.assertEqual(second["title"], "Second defect")

    def test_inverse_links_are_derived(self) -> None:
        catalog, _ = self.build()
        self.assertEqual(catalog["defects"][0]["fixed_by"], ["PAT-01-01"])
        check = catalog["checks"][0]
        self.assertEqual(check["verifies"], ["PAT-01-01", "PAT-01-02"])

    def test_probe_link_is_recorded_on_the_check(self) -> None:
        catalog, _ = self.build()
        self.assertEqual(catalog["checks"][0]["probe"], "probes/demo.py")
        self.assertIsNone(catalog["checks"][1]["probe"])

    def test_bindings_are_attached_to_patterns(self) -> None:
        catalog, _ = self.build()
        binding = catalog["bindings"][0]
        self.assertEqual(binding["stack"], "demo")
        self.assertEqual(binding["identifiers"], ["DemoTimeout", "demo_pool_size"])
        self.assertEqual(binding["entries"], ["PAT-01-01", "PAT-01-02"])
        self.assertEqual(catalog["patterns"][0]["bindings"], ["demo"])


class RejectsBrokenStructure(Fixture):
    def test_pattern_without_table_row(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "| `PAT-01-02` | `DEF-01-02` | `CHK-01-01` `CHK-01-02` | `L2` | `derived` | `model-dependent` | — |\n", "")
        self.assert_error("PAT-01-02 has no traceability row")

    def test_table_row_without_pattern(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "- **PAT-01-02 · Bullet pattern**: Keep the secret out of reach.\n", "")
        self.assert_error("traceability row PAT-01-02 has no pattern entry")

    def test_unknown_defect_reference(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "| `PAT-01-01` | `DEF-01-01` |", "| `PAT-01-01` | `DEF-01-09` |")
        self.assert_error("PAT-01-01 fixes unknown DEF-01-09")

    def test_unknown_check_reference(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "| `DEF-01-01` | `CHK-01-01` |", "| `DEF-01-01` | `CHK-01-07` |")
        self.assert_error("PAT-01-01 is checked by unknown CHK-01-07")

    def test_invalid_level(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "| `L1` | `single-system` |", "| `L9` | `single-system` |")
        self.assert_error("PAT-01-01 has invalid level 'L9'")

    def test_invalid_evidence(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "| `L1` | `single-system` |", "| `L1` | `verified` |")
        self.assert_error("PAT-01-01 has invalid evidence 'verified'")

    def test_duplicate_id(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "DEF-01-02 · Second defect", "DEF-01-01 · Second defect")
        self.assert_error("duplicate id DEF-01-01")

    def test_id_must_carry_the_pillar_number(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "- [ ] **CHK-01-02** A negative", "- [ ] **CHK-02-02** A negative")
        self.assert_error("CHK-02-02 does not belong in pillar 01")

    def test_check_not_referenced_by_any_pattern(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "`CHK-01-01` `CHK-01-02` | `L2`", "`CHK-01-01` | `L2`")
        self.assert_error("CHK-01-02 is not referenced by any pattern")

    def test_defect_not_fixed_by_any_pattern(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "| `PAT-01-02` | `DEF-01-02` |", "| `PAT-01-02` | — |")
        self.assert_error("DEF-01-02 is not fixed by any pattern")

    def test_languages_must_carry_the_same_ids(self) -> None:
        edit(self.root, "pillars/01-alpha.zh.md", "- [ ] **CHK-01-02** 有负向测试证明泄漏已封住。\n", "")
        self.assert_error("pillars/01-alpha.zh.md: ids differ from the English file")

    def test_languages_must_carry_the_same_metadata(self) -> None:
        edit(self.root, "pillars/01-alpha.zh.md", "| `L2` | `derived` |", "| `L3` | `derived` |")
        self.assert_error("pillars/01-alpha.zh.md: traceability table differs from the English file")

    def test_missing_probe_file(self) -> None:
        (self.root / "probes/demo.py").unlink()
        self.assert_error("CHK-01-01 links to missing probe probes/demo.py")

    def test_binding_entry_must_exist(self) -> None:
        edit(self.root, "bindings/demo.md", "| `PAT-01-02` | soft-timeout", "| `PAT-01-08` | soft-timeout")
        self.assert_error("bindings/demo.md references unknown PAT-01-08")

    def test_binding_needs_identifiers_line(self) -> None:
        edit(self.root, "bindings/demo.md", "**Identifiers**: `DemoTimeout`, `demo_pool_size`\n", "")
        self.assert_error("bindings/demo.md has no **Identifiers** line")


class GeneratesFiles(Fixture):
    def test_outputs_are_deterministic(self) -> None:
        first, _ = build_catalog.outputs(self.root)
        second, _ = build_catalog.outputs(self.root)
        self.assertEqual(first, second)
        self.assertEqual(set(first), {"catalog.json", "docs/catalog.md", "docs/catalog.zh.md"})

    def test_json_output_round_trips(self) -> None:
        outputs, _ = build_catalog.outputs(self.root)
        catalog, _ = self.build()
        self.assertEqual(json.loads(outputs["catalog.json"]), catalog)
        self.assertTrue(outputs["catalog.json"].endswith("\n"))

    def test_index_lists_defects_with_their_fix_and_check(self) -> None:
        outputs, _ = build_catalog.outputs(self.root)
        index = outputs["docs/catalog.md"]
        self.assertIn("| `DEF-01-01` | First defect | `PAT-01-01` | `CHK-01-01` |", index)
        self.assertIn("Generated by `scripts/build_catalog.py`", index)

    def test_index_records_when_no_pattern_lacks_a_defect(self) -> None:
        outputs, _ = build_catalog.outputs(self.root)
        self.assertIn("## 4. Patterns with no observed defect", outputs["docs/catalog.md"])
        self.assertIn("None in this catalog.", outputs["docs/catalog.md"])
        self.assertIn("## 4. 没有观测到缺陷的模式", outputs["docs/catalog.zh.md"])
        self.assertIn("本目录里没有。", outputs["docs/catalog.zh.md"])

    def test_chinese_index_uses_chinese_titles(self) -> None:
        outputs, _ = build_catalog.outputs(self.root)
        self.assertIn("| `DEF-01-01` | 第一个缺陷 | `PAT-01-01` | `CHK-01-01` |", outputs["docs/catalog.zh.md"])

    def test_both_indexes_have_the_same_shape(self) -> None:
        outputs, _ = build_catalog.outputs(self.root)
        en, zh = outputs["docs/catalog.md"], outputs["docs/catalog.zh.md"]
        self.assertEqual(en.count("\n|"), zh.count("\n|"))
        self.assertEqual(en.count("\n## "), zh.count("\n## "))

    def test_check_mode_detects_stale_files(self) -> None:
        self.assertEqual(build_catalog.main(["--root", str(self.root)]), 0)
        self.assertEqual(build_catalog.main(["--root", str(self.root), "--check"]), 0)
        edit(self.root, "pillars/01-alpha.md", "First defect", "Renamed defect")
        edit(self.root, "pillars/01-alpha.zh.md", "第一个缺陷", "改名的缺陷")
        self.assertEqual(build_catalog.main(["--root", str(self.root), "--check"]), 1)


class RealRepository(unittest.TestCase):
    def test_real_repository_builds_cleanly(self) -> None:
        catalog, errors = build_catalog.build(REPO)
        self.assertEqual(errors, [])
        for kind in ("defects", "patterns", "checks"):
            self.assertGreater(catalog["counts"][kind], 0)
            self.assertEqual(catalog["counts"][kind], len(catalog[kind]))

    def test_real_repository_generated_files_are_fresh(self) -> None:
        self.assertEqual(build_catalog.main(["--root", str(REPO), "--check"]), 0)

    def test_real_repository_lists_every_pattern_without_a_defect(self) -> None:
        catalog, errors = build_catalog.build(REPO)
        self.assertEqual(errors, [])
        expected = [p["id"] for p in catalog["patterns"] if not p["fixes"]]
        self.assertGreater(len(expected), 0)
        outputs, _ = build_catalog.outputs(REPO)
        section = outputs["docs/catalog.md"].split("## 4. Patterns with no observed defect", 1)[1]
        listed = re.findall(r"`(PAT-\d\d-\d\d)`", section)
        self.assertEqual(listed, expected)


if __name__ == "__main__":
    unittest.main()
