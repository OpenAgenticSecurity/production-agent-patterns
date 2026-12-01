from __future__ import annotations

import contextlib
import io
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from helpers import REPO, edit, make_repo

import build_catalog
import check_docs

FIXTURE_REQUIRED = ("README.md", "README.zh.md", "docs/format.md")


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_repo(pathlib.Path(self._tmp.name))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def errors(self) -> list[str]:
        return check_docs.check(self.root, required=FIXTURE_REQUIRED)

    def write(self, rel: str, content: str | bytes) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")

    def assert_error(self, fragment: str) -> None:
        errors = self.errors()
        self.assertTrue(
            any(fragment in e for e in errors),
            f"expected an error containing {fragment!r}, got {errors}",
        )

    def assert_clean(self) -> None:
        self.assertEqual(self.errors(), [])

    def regenerate(self) -> None:
        self.assertEqual(build_catalog.main(["--root", str(self.root)]), 0)


class ValidRepository(Fixture):
    def test_fixture_passes(self) -> None:
        self.assert_clean()

    def test_required_file_missing(self) -> None:
        (self.root / "docs/format.md").unlink()
        self.assert_error("missing required file: docs/format.md")


class BilingualPairs(Fixture):
    def test_pillar_without_chinese_mirror(self) -> None:
        (self.root / "pillars/01-alpha.zh.md").unlink()
        self.assert_error("pillars/01-alpha.md has no Chinese mirror")

    def test_chinese_file_without_english_source(self) -> None:
        self.write("docs/extra.zh.md", "# 多余\n")
        self.assert_error("docs/extra.zh.md has no English source")

    def test_new_english_only_pillar_is_rejected(self) -> None:
        self.write("pillars/02-beta.md", "# Pillar 02 — Beta\n\nEnglish only, no structure.\n")
        self.assert_error("pillars/02-beta.md has no Chinese mirror")
        self.assert_error("pillars/02-beta.md: section headings must be exactly")

    def test_bullet_dropped_from_chinese_only(self) -> None:
        edit(self.root, "docs/format.md", "Entries have IDs.\n", "Entries have IDs.\n\n- One.\n- Two.\n")
        edit(self.root, "docs/format.zh.md", "条目有编号。\n", "条目有编号。\n\n- 一。\n")
        self.assert_error("docs/format.zh.md: structure differs from docs/format.md (top-level bullets 2 vs 1)")

    def test_number_changed_in_chinese_only(self) -> None:
        edit(self.root, "pillars/01-alpha.zh.md", "重试 3 次之后坏掉", "重试 5 次之后坏掉")
        self.assert_error("pillars/01-alpha.zh.md: numbers differ from pillars/01-alpha.md")

    def test_code_fence_changed_in_chinese_only(self) -> None:
        edit(self.root, "pillars/01-alpha.zh.md", "budget > timeout", "budget >= timeout")
        self.assert_error("pillars/01-alpha.zh.md: code fences differ from pillars/01-alpha.md")

    def test_dates_and_link_targets_are_not_compared_as_numbers(self) -> None:
        edit(self.root, "pillars/01-alpha.zh.md", "**更新日期**: 2026-11-23", "**更新日期**: 2026-12-01")
        self.assert_clean()


class PillarStructure(Fixture):
    def test_section_removed_from_both_languages(self) -> None:
        for rel, start in (("pillars/01-alpha.md", "## 5. Honest"), ("pillars/01-alpha.zh.md", "## 5. 诚实")):
            path = self.root / rel
            text = path.read_text(encoding="utf-8")
            path.write_text(text[: text.index(start)].rstrip("\n") + "\n", encoding="utf-8")
        self.assert_error("pillars/01-alpha.md: section headings must be exactly")
        self.assert_error("pillars/01-alpha.zh.md: section headings must be exactly")

    def test_section_renamed(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "## 4. Production Checklist", "## 4. Checklist")
        self.assert_error("pillars/01-alpha.md: section headings must be exactly")

    def test_title_must_carry_the_pillar_number(self) -> None:
        edit(self.root, "pillars/01-alpha.md", "# Pillar 01 — Alpha", "# Pillar 07 — Alpha")
        self.assert_error("pillars/01-alpha.md: title must start with '# Pillar 01 — '")

    def test_pillar_numbers_must_be_contiguous(self) -> None:
        for suffix in (".md", ".zh.md"):
            (self.root / f"pillars/01-alpha{suffix}").rename(self.root / f"pillars/03-alpha{suffix}")
        self.assert_error("pillar numbers must run from 01 without gaps")


class Hygiene(Fixture):
    def test_trailing_whitespace(self) -> None:
        self.write("docs/format.md", "# Format\n\nEntries have IDs. \n")
        self.assert_error("trailing whitespace: docs/format.md:3")

    def test_missing_final_newline(self) -> None:
        self.write("docs/format.md", "# Format\n\nEntries have IDs.")
        self.assert_error("missing trailing newline: docs/format.md")

    def test_trailing_blank_line(self) -> None:
        self.write("docs/format.md", "# Format\n\nEntries have IDs.\n\n")
        self.assert_error("trailing blank line: docs/format.md")

    def test_placeholder_in_markdown(self) -> None:
        edit(self.root, "docs/format.md", "Entries have IDs.", "Entries have IDs. " + "TO" + "DO: finish.")
        edit(self.root, "docs/format.zh.md", "条目有编号。", "条目有编号。" + "TO" + "DO：写完。")
        self.assert_error("placeholder in docs/format.md")

    def test_binary_file_does_not_crash_the_checker(self) -> None:
        self.write("docs/diagram.png", b"\x89PNG\r\n\x1a\n\xff\xfe\x00\x01")
        self.assert_clean()

    def test_broken_relative_link(self) -> None:
        edit(self.root, "README.md", "(pillars/01-alpha.md)", "(pillars/01-missing.md)")
        self.assert_error("broken relative link in README.md: pillars/01-missing.md")

    def test_link_escaping_the_repository(self) -> None:
        edit(self.root, "README.md", "(pillars/01-alpha.md)", "(../outside.md)")
        self.assert_error("link escapes root in README.md: ../outside.md")


class Anonymization(Fixture):
    def test_macos_host_path(self) -> None:
        self.write("docs/architecture/notes.md", "# Notes\n\nSee /Users/" + "alice/work.\n")
        self.assert_error("host path in docs/architecture/notes.md:3")

    def test_linux_host_path(self) -> None:
        self.write("docs/architecture/notes.md", "# Notes\n\nSee /home/" + "alice/work.\n")
        self.assert_error("host path in docs/architecture/notes.md:3")

    def test_windows_host_path(self) -> None:
        self.write("docs/architecture/notes.md", "# Notes\n\nSee C:\\Users\\" + "alice\\work.\n")
        self.assert_error("host path in docs/architecture/notes.md:3")

    def test_example_user_is_allowed(self) -> None:
        self.write("docs/architecture/notes.md", "# Notes\n\nSee /Users/example/work and /home/example/work.\n")
        self.assert_clean()

    def test_private_workspace_terms_from_environment(self) -> None:
        self.write("docs/architecture/notes.md", "# Notes\n\nRuns on Project Example.\n")
        with patch.dict("os.environ", {"PAP_PRIVATE_TERMS": "Project Example"}):
            self.assert_error("internal workspace branding in docs/architecture/notes.md:3")
        with patch.dict("os.environ", {"PAP_PRIVATE_TERMS": ""}):
            self.assert_clean()

    def test_cloud_access_key(self) -> None:
        self.write("docs/architecture/notes.md", "# Notes\n\nkey = " + "AKIA" + "IOSFODNN7EXAMPLE" + "\n")
        self.assert_error("possible secret in docs/architecture/notes.md:3")

    def test_private_key_block(self) -> None:
        self.write("docs/architecture/notes.md", "# Notes\n\n-----BEGIN " + "RSA PRIVATE KEY-----\n")
        self.assert_error("possible secret in docs/architecture/notes.md:3")


class Scope(Fixture):
    def test_hidden_worktree_directories_are_not_scanned(self) -> None:
        self.write(".cursor/worktrees/t/pillars/wip.md", "wip line with trailing space \n")
        self.assert_clean()

    def test_git_ignored_files_are_not_scanned(self) -> None:
        self.write(".gitignore", "scratch/\n")
        self.write("scratch/wip.md", "ignored line with trailing space \n")
        self.write("notes.md", "untracked line with trailing space \n")
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        errors = self.errors()
        self.assertTrue(any("trailing whitespace: notes.md:1" in e for e in errors), errors)
        self.assertFalse(any("scratch/wip.md" in e for e in errors), errors)


class Neutrality(Fixture):
    def test_registered_identifier_in_a_pattern_is_rejected(self) -> None:
        for rel in ("pillars/01-alpha.md", "pillars/01-alpha.zh.md"):
            edit(self.root, rel, "PAT-01-02 · ", "PAT-01-02 · `DemoTimeout` ")
        self.assert_error("pillars/01-alpha.md: section 3 uses stack identifier `DemoTimeout`")

    def test_registered_identifier_in_a_check_is_rejected(self) -> None:
        for rel in ("pillars/01-alpha.md", "pillars/01-alpha.zh.md"):
            edit(self.root, rel, "**CHK-01-02** ", "**CHK-01-02** demo_pool_size ")
        self.assert_error("pillars/01-alpha.md: section 4 uses stack identifier `demo_pool_size`")

    def test_registered_identifier_in_a_defect_is_allowed(self) -> None:
        for rel in ("pillars/01-alpha.md", "pillars/01-alpha.zh.md"):
            edit(self.root, rel, "DEF-01-01 · ", "DEF-01-01 · `DemoTimeout` ")
        self.regenerate()
        self.assert_clean()

    def test_identifier_inside_a_longer_name_is_not_a_match(self) -> None:
        for rel in ("pillars/01-alpha.md", "pillars/01-alpha.zh.md"):
            edit(self.root, rel, "**CHK-01-02** ", "**CHK-01-02** `max_demo_pool_size_total` ")
        self.regenerate()
        self.assert_clean()


class Catalog(Fixture):
    def test_stale_generated_file(self) -> None:
        for rel, old, new in (
            ("pillars/01-alpha.md", "First defect", "Renamed defect"),
            ("pillars/01-alpha.zh.md", "第一个缺陷", "改名的缺陷"),
        ):
            edit(self.root, rel, old, new)
        self.assert_error("catalog.json is stale; run `make catalog`")

    def test_structural_error_from_the_catalog_is_reported(self) -> None:
        for rel in ("pillars/01-alpha.md", "pillars/01-alpha.zh.md"):
            edit(self.root, rel, "| `PAT-01-01` | `DEF-01-01` |", "| `PAT-01-01` | `DEF-01-09` |")
        self.assert_error("PAT-01-01 fixes unknown DEF-01-09")


class CommandLine(Fixture):
    def run_main(self, *args: str) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = check_docs.main(list(args))
        return code, out.getvalue() + err.getvalue()

    def test_failure_exits_non_zero_and_lists_every_error(self) -> None:
        self.write("docs/format.md", "# Format\n\nEntries have IDs. \n")
        code, output = self.run_main("--root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("check-docs FAIL: trailing whitespace: docs/format.md:3", output)


class RealRepository(unittest.TestCase):
    def test_real_repository_passes(self) -> None:
        self.assertEqual(check_docs.check(REPO), [])


if __name__ == "__main__":
    unittest.main()
