"""The project site is generated HTML, so a reader is not handed raw Markdown."""
from __future__ import annotations

import pathlib
import tempfile
import textwrap
import unittest

from helpers import REPO

import render_site


class RenderMarkdown(unittest.TestCase):
    def test_escapes_raw_html(self) -> None:
        html = render_site.render_markdown("See <script>alert(1)</script>.")
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_rewrites_markdown_links_and_anchors_an_id(self) -> None:
        html = render_site.render_markdown(
            "See [PAT-10-01](../pillars/10-permissions-security-and-secrets.md)."
        )
        self.assertIn(
            'href="../pillars/10-permissions-security-and-secrets.html#PAT-10-01"',
            html,
        )

    def test_keeps_a_chinese_mirror_name(self) -> None:
        html = render_site.render_markdown("[文字](quickstart.zh.md)")
        self.assertIn('href="quickstart.zh.html"', html)

    def test_renders_table_fence_heading_and_nested_list(self) -> None:
        html = render_site.render_markdown(textwrap.dedent("""\
            ### PAT-09-01 · Tiered

            | A | B |
            |---|---|
            | `x` | y |

            - **PAT-08-02 · Baseline**:
              ```text
              read-only <root>
              ```
              - inner item
            """))
        self.assertIn('<h3 id="PAT-09-01">', html)
        self.assertIn("<table>", html)
        self.assertIn("<code>x</code>", html)
        self.assertIn('id="PAT-08-02"', html)
        self.assertIn("<pre><code", html)
        self.assertIn("&lt;root&gt;", html)
        self.assertIn("inner item", html)
        self.assertNotIn("javascript:", render_site.render_markdown("[x](javascript:alert(1))"))
        checklist = render_site.render_markdown("- [ ] **CHK-01-02** Observe it.\n")
        self.assertIn('id="CHK-01-02"', checklist)
        self.assertNotIn("[ ]", checklist)


class BuildSite(unittest.TestCase):
    def test_real_repository_renders_readable_pages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "site"
            render_site.build(REPO, dest)
            readme = (dest / "README.html").read_text(encoding="utf-8")
            self.assertIn("agentic-sdlc", readme)
            self.assertIn("docs/quickstart.html", readme)
            self.assertIn("docs/companions.html", readme)
            self.assertTrue((dest / "docs/companions.html").is_file())
            self.assertTrue((dest / "docs/companions.zh.html").is_file())
            self.assertIn("docs/companions.zh.html", (dest / "index.html").read_text(encoding="utf-8"))
            chinese = (dest / "docs/companions.zh.html").read_text(encoding="utf-8")
            english = (dest / "docs/companions.html").read_text(encoding="utf-8")
            self.assertIn(">首页<", chinese)
            self.assertIn(">Home<", english)
            self.assertNotIn("尚未发布", chinese)
            binding = (dest / "bindings/python.html").read_text(encoding="utf-8")
            self.assertIn("本文只提供英文", binding)
            self.assertIn("Maintained in English", binding)
            self.assertNotIn(">中文<", binding)
            self.assertIn("5%", readme)
            self.assertIn('href="styles.css"', readme)
            pillar = (dest / "pillars/08-sandbox-and-execution-env.html").read_text(encoding="utf-8")
            self.assertIn('id="PAT-08-02"', pillar)
            self.assertIn("<pre><code", pillar)
            self.assertIn("read-only root filesystem", pillar)
            self.assertIn('href="../styles.css"', pillar)
            catalog = (dest / "docs/catalog.html").read_text(encoding="utf-8")
            self.assertIn("DEF-01-01", catalog)
            self.assertIn("<table>", catalog)
            quick = (dest / "docs/quickstart.html").read_text(encoding="utf-8")
            self.assertIn("10-permissions-security-and-secrets.html#PAT-10-01", quick)
            self.assertTrue((dest / "catalog.json").is_file())
            self.assertTrue((dest / "examples/ticket_workflow.py").is_file())
            self.assertTrue((dest / "probes/time_budget_ledger.py").is_file())
            self.assertTrue((dest / "index.html").is_file())
            self.assertTrue((dest / ".nojekyll").is_file())
            self.assertFalse((dest / "pillars/08-sandbox-and-execution-env.md").exists())


class ReleaseSiteTests(unittest.TestCase):
    def test_build_refuses_non_site_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "existing"
            dest.mkdir()
            valuable = dest / "keep.txt"
            valuable.write_text("keep", encoding="utf-8")
            with self.assertRaises(ValueError):
                render_site.build(REPO, dest)
            self.assertEqual(valuable.read_text(encoding="utf-8"), "keep")

    def test_generated_local_links_and_anchors(self):
        from html.parser import HTMLParser
        from urllib.parse import unquote, urlsplit

        class Page(HTMLParser):
            def __init__(self, path):
                super().__init__()
                self.links = []
                self.ids = set()
                self.feed(path.read_text(encoding="utf-8"))

            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if "id" in attrs:
                    self.ids.add(attrs["id"])
                self.links.extend(attrs[key] for key in ("href", "src") if key in attrs)

        with tempfile.TemporaryDirectory() as tmp:
            dest = render_site.build(REPO, pathlib.Path(tmp) / "site").resolve()
            pages = {path: Page(path) for path in dest.rglob("*.html")}
            for path, page in pages.items():
                for link in page.links:
                    url = urlsplit(link)
                    if url.scheme or url.netloc:
                        continue
                    with self.subTest(page=path.relative_to(dest), link=link):
                        target = (path.parent / unquote(url.path)).resolve() if url.path else path
                        self.assertTrue(target.is_file(), link)
                        if url.fragment and target in pages:
                            self.assertIn(unquote(url.fragment), pages[target].ids)


if __name__ == "__main__":
    unittest.main()
