#!/usr/bin/env python3
"""Build the static project site from the Markdown sources.

The pillar files stay the source of truth. This script copies the front page,
the catalog, the illustrations and the probes, and renders Markdown to HTML so
a browser shows a document rather than the source file.

    python3 scripts/render_site.py
    python3 scripts/render_site.py --dest /tmp/site

Standard library only. The rendered pages are not a second copy of the spec:
edit the Markdown and rebuild.

does_not_prove: a rendered page is the same text in another format. It does
not review an entry, raise its evidence, or show that a deployment holds.
"""
from __future__ import annotations

import argparse
import html
import pathlib
import posixpath
import re
import shutil


ID_AT_START = re.compile(r"\s*((?:DEF|PAT|CHK)-\d\d-\d\d)\b")
ID_ONLY = re.compile(r"(?:DEF|PAT|CHK)-\d\d-\d\d")
LIST_RE = re.compile(r"^( *)([-*]|\d+\.) +(.*)$")
TASK_RE = re.compile(r"^\[(?: |x|X)\]\s*")
HEADING_RE = re.compile(r"^(#{1,6}) +(.*?)\s*#*\s*$")
HR_RE = re.compile(r"^(-{3,}|\*{3,}|_{3,})$")
SEPARATOR_CELL = re.compile(r":?-{1,}:?")
BADGE_RE = re.compile(r"^\[(!\[[^\]]*\]\([^)\s]+\))\]\(([^)\s]+)\)")
IMAGE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)\s]+)\)")
LINK_RE = re.compile(r"^\[([^\]]+)\]\(([^)\s]+)\)")

SUPPORT_SUFFIXES = {".py", ".json"}
COPY_TREES = ("examples", "probes")
MARKDOWN_ROOTS = (
    "README.md",
    "README.zh.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CHANGELOG.md",
    "probes/README.md",
)
MARKDOWN_DIRS = ("docs", "pillars", "bindings")


def escape(text: str) -> str:
    return html.escape(text, quote=True)


def _safe_url(url: str) -> str:
    lowered = url.strip().lower()
    if lowered.startswith(("javascript:", "data:")):
        return "#"
    return url.strip()


def rewrite_href(url: str, label: str) -> str:
    """Point a Markdown link at the rendered page, and at an entry id when the label is one."""
    url = _safe_url(url)
    if url.startswith(("http://", "https://", "mailto:", "#")):
        return url
    base, fragment = (url.split("#", 1) + [""])[:2] if "#" in url else (url, "")
    if base.endswith(".md"):
        base = base[:-3] + ".html"
    plain = re.sub(r"[`*]", "", label).strip()
    if not fragment and ID_ONLY.fullmatch(plain):
        fragment = plain
    return base + (("#" + fragment) if fragment else "")


def element_id(raw: str) -> str:
    plain = re.sub(r"[`*\[\]]", "", raw)
    match = ID_AT_START.match(plain)
    return match.group(1) if match else ""


def inline(text: str) -> str:
    """Render code, images, links, bold and italics. Everything else is escaped."""
    parts: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == "`":
            end = text.find("`", i + 1)
            if end != -1:
                parts.append("<code>" + escape(text[i + 1:end]) + "</code>")
                i = end + 1
                continue
        if text.startswith("![", i) or text.startswith("[", i):
            chunk = text[i:]
            badge = BADGE_RE.match(chunk)
            if badge:
                image = IMAGE_RE.match(badge.group(1))
                href = rewrite_href(badge.group(2), "")
                alt = escape(image.group(1) if image else "")
                src = escape(_safe_url(image.group(2) if image else ""))
                extra = ' target="_blank" rel="noopener noreferrer"' if href.startswith(("http://", "https://")) else ""
                parts.append(f'<a href="{escape(href)}"{extra}><img alt="{alt}" src="{src}"></a>')
                i += badge.end()
                continue
            image = IMAGE_RE.match(chunk)
            if image:
                parts.append(f'<img alt="{escape(image.group(1))}" src="{escape(_safe_url(image.group(2)))}">')
                i += image.end()
                continue
            link = LINK_RE.match(chunk)
            if link:
                href = rewrite_href(link.group(2), link.group(1))
                extra = ' target="_blank" rel="noopener noreferrer"' if href.startswith(("http://", "https://")) else ""
                parts.append(f'<a href="{escape(href)}"{extra}>{inline(link.group(1))}</a>')
                i += link.end()
                continue
        if text.startswith("**", i):
            end = text.find("**", i + 2)
            if end != -1:
                parts.append("<strong>" + inline(text[i + 2:end]) + "</strong>")
                i = end + 2
                continue
        if text[i] == "*":
            end = text.find("*", i + 1)
            if end != -1:
                parts.append("<em>" + inline(text[i + 1:end]) + "</em>")
                i = end + 1
                continue
        parts.append(escape(text[i]))
        i += 1
    return "".join(parts)


def _is_block_start(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    if line.startswith(("```", "#", "|", ">")) or stripped.startswith("```"):
        return True
    if HR_RE.fullmatch(stripped):
        return True
    return LIST_RE.match(line) is not None


def _dedent(line: str, width: int) -> str:
    if width and line.startswith(" " * width):
        return line[width:]
    return line


def _split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_separator(line: str) -> bool:
    cells = _split_row(line)
    return bool(cells) and all(SEPARATOR_CELL.fullmatch(cell.replace(" ", "")) for cell in cells)


def render_blocks(lines: list[str]) -> str:
    blocks: list[str] = []
    i = 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        block, i = _render_block(lines, i)
        if block:
            blocks.append(block)
    return "\n".join(blocks)


def _render_block(lines: list[str], i: int) -> tuple[str, int]:
    line = lines[i]
    if line.startswith("```") or line.strip().startswith("```") and line.startswith(" "):
        return _render_fence(lines, i)
    if line.startswith(">"):
        return _render_blockquote(lines, i)
    if line.startswith("|"):
        return _render_table(lines, i)
    heading = HEADING_RE.match(line)
    if heading:
        level = len(heading.group(1))
        text = heading.group(2).strip()
        attr = f' id="{element_id(text)}"' if element_id(text) else ""
        return f"<h{level}{attr}>{inline(text)}</h{level}>", i + 1
    if HR_RE.fullmatch(line.strip()):
        return "<hr>", i + 1
    if LIST_RE.match(line):
        return _render_list(lines, i, len(LIST_RE.match(line).group(1)))
    return _render_paragraph(lines, i)


def _render_fence(lines: list[str], i: int) -> tuple[str, int]:
    language = lines[i].strip()[3:].strip()
    i += 1
    body: list[str] = []
    while i < len(lines) and not lines[i].strip().startswith("```"):
        body.append(lines[i])
        i += 1
    if i < len(lines):
        i += 1
    klass = f' class="language-{escape(language)}"' if language else ""
    return f"<pre><code{klass}>{escape(chr(10).join(body))}</code></pre>", i


def _render_blockquote(lines: list[str], i: int) -> tuple[str, int]:
    quoted: list[str] = []
    while i < len(lines) and (lines[i].startswith(">") or (quoted and not lines[i].strip() and i + 1 < len(lines) and lines[i + 1].startswith(">"))):
        quoted.append(re.sub(r"^>\s?", "", lines[i]))
        i += 1
    return f"<blockquote>{render_blocks(quoted)}</blockquote>", i


def _render_table(lines: list[str], i: int) -> tuple[str, int]:
    rows: list[str] = []
    while i < len(lines) and lines[i].startswith("|"):
        rows.append(lines[i])
        i += 1
    header = len(rows) > 1 and _is_separator(rows[1])
    body = rows[2:] if header else rows
    parts = ["<table>"]
    if header:
        parts.append("<thead><tr>" + "".join(f"<th>{inline(cell)}</th>" for cell in _split_row(rows[0])) + "</tr></thead>")
    parts.append("<tbody>")
    for row in body:
        parts.append("<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in _split_row(row)) + "</tr>")
    parts.append("</tbody></table>")
    return "".join(parts), i


def _render_paragraph(lines: list[str], i: int) -> tuple[str, int]:
    buf = [lines[i].strip()]
    i += 1
    while i < len(lines) and lines[i].strip() and not _is_block_start(lines[i]):
        buf.append(lines[i].strip())
        i += 1
    return f"<p>{inline(' '.join(buf))}</p>", i


def _render_list(lines: list[str], i: int, indent: int) -> tuple[str, int]:
    items: list[str] = []
    kind = ""
    while i < len(lines):
        if not lines[i].strip():
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            nxt = LIST_RE.match(lines[j]) if j < len(lines) else None
            if nxt and len(nxt.group(1)) >= indent:
                i = j
                continue
            break
        match = LIST_RE.match(lines[i])
        if not match or len(match.group(1)) != indent:
            break
        this_kind = "ol" if match.group(2)[0].isdigit() else "ul"
        if kind and this_kind != kind:
            break
        kind = this_kind
        content_indent = len(match.group(1)) + len(match.group(2)) + 1
        first = TASK_RE.sub("", match.group(3), count=1)
        i += 1
        body = [first] if first else []
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                j = i + 1
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j >= len(lines):
                    break
                nxt = LIST_RE.match(lines[j])
                if nxt and len(nxt.group(1)) == indent:
                    break
                if (nxt and len(nxt.group(1)) > indent) or lines[j].startswith(" " * (indent + 1)):
                    body.append("")
                    i += 1
                    continue
                break
            nxt = LIST_RE.match(line)
            if nxt and len(nxt.group(1)) <= indent:
                break
            if indent == 0 and not line.startswith(" "):
                break
            body.append(_dedent(line, content_indent))
            i += 1
        attr = f' id="{element_id(first)}"' if first and element_id(first) else ""
        items.append(f"<li{attr}>{render_blocks(body)}</li>")
    return f"<{kind or 'ul'}>{''.join(items)}</{kind or 'ul'}>", i


def render_markdown(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    return render_blocks(lines)


def _title(text: str) -> str:
    for line in text.split("\n"):
        if line.startswith("# "):
            return re.sub(r"[`*]", "", line[2:]).strip()
    return "Production Agent Patterns"


def _html_rel(rel: str) -> str:
    return rel[:-3] + ".html" if rel.endswith(".md") else rel


def _mirror(rel: str) -> str:
    if rel.endswith(".zh.md"):
        return rel[: -len(".zh.md")] + ".md"
    return rel[: -len(".md")] + ".zh.md"


def _rel_link(from_html: str, target: str) -> str:
    start = pathlib.PurePosixPath(from_html).parent.as_posix()
    return posixpath.relpath(target, "." if start == "." else start)


def render_page(markdown: str, source_rel: str, mirror_exists: bool) -> str:
    zh = source_rel.endswith(".zh.md")
    page = _html_rel(source_rel)
    catalog = "docs/catalog.zh.html" if zh else "docs/catalog.html"
    mirror = _html_rel(_mirror(source_rel))
    lang = "zh-CN" if zh else "en"
    other = "English" if zh else "中文"
    home = "首页" if zh else "Home"
    home_url = _rel_link(page, "index.html")
    if mirror_exists:
        home_url += "?lang=zh" if zh else "?lang=en"
    quickstart = "docs/quickstart.zh.html" if zh else "docs/quickstart.html"
    nav = [f'<a href="{escape(home_url)}">{home}</a>']
    nav.append(f'<a href="{escape(_rel_link(page, quickstart))}">{"快速开始" if zh else "Quickstart"}</a>')
    nav.append(f'<a href="{escape(home_url)}#pillars">{"十二个主题" if zh else "Pillars"}</a>')
    nav.append(f'<a href="{escape(_rel_link(page, catalog))}">{"目录" if zh else "Catalog"}</a>')
    nav.append(f'<a href="{escape(home_url)}#position">{"证据边界" if zh else "Evidence"}</a>')
    if mirror_exists:
        other_lang = "en" if zh else "zh-CN"
        switch = f'<a id="document-language" lang="{other_lang}" hreflang="{other_lang}" href="{escape(posixpath.basename(mirror))}">{other}</a>'
    else:
        switch = '<span class="muted">本文只提供英文 · Maintained in English</span>'
    nav_label = "站点导航" if zh else "Site navigation"
    title = _title(markdown)
    return (
        "<!doctype html>\n"
        f'<html lang="{lang}">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"  <title>{escape(title)}</title>\n"
        f'  <link rel="stylesheet" href="{escape(_rel_link(page, "styles.css"))}">\n'
        f'  <script defer src="{escape(_rel_link(page, "navigation.js"))}"></script>\n'
        "</head>\n"
        "<body>\n"
        '  <header class="shell bar">\n'
        f'    <a class="brand" href="{escape(home_url)}">OpenAgenticSecurity <span class="slash">/</span> <strong>Production Agent Patterns</strong></a>\n'
        f'    <nav aria-label="{nav_label}">{" ".join(nav)}</nav>\n'
        f'    <div class="bar-actions">{switch} <a class="repo-link" href="https://github.com/OpenAgenticSecurity/production-agent-patterns">GitHub ↗</a></div>\n'
        "  </header>\n"
        '  <main class="shell doc">\n'
        f"{render_markdown(markdown)}\n"
        "  </main>\n"
        "</body>\n"
        "</html>\n"
    )


def markdown_sources(root: pathlib.Path) -> list[str]:
    rels = [rel for rel in MARKDOWN_ROOTS if (root / rel).is_file()]
    for folder in MARKDOWN_DIRS:
        base = root / folder
        if not base.is_dir():
            continue
        rels.extend(sorted(path.relative_to(root).as_posix() for path in base.rglob("*.md") if path.is_file()))
    return rels


def build(root: pathlib.Path, dest: pathlib.Path) -> pathlib.Path:
    root = pathlib.Path(root)
    dest = pathlib.Path(dest)
    marker = ".production-agent-patterns-site"
    if dest.is_symlink() or root.resolve().is_relative_to(dest.resolve()) or dest.resolve().is_relative_to((root / "site").resolve()):
        raise ValueError(f"Unsafe site destination: {dest}")
    if dest.exists():
        if not dest.is_dir() or (any(dest.iterdir()) and not (dest / marker).is_file()):
            raise ValueError(f"Choose an empty directory or an existing generated site: {dest}")
        shutil.rmtree(dest)
    shutil.copytree(root / "site", dest)
    (dest / ".nojekyll").write_text("", encoding="utf-8")
    shutil.copyfile(root / "catalog.json", dest / "catalog.json")
    shutil.copyfile(root / "LICENSE", dest / "LICENSE")
    shutil.copyfile(root / "llms.txt", dest / "llms.txt")
    for folder in COPY_TREES:
        base = root / folder
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in SUPPORT_SUFFIXES:
                continue
            target = dest / path.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    for rel in markdown_sources(root):
        mirror = _mirror(rel)
        page = render_page((root / rel).read_text(encoding="utf-8"), rel, (root / mirror).is_file())
        target = dest / _html_rel(rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
    (dest / marker).touch()
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1]))
    parser.add_argument("--dest", default="")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root)
    dest = pathlib.Path(args.dest) if args.dest else root / "dist" / "site"
    build(root, dest)
    print(f"site: {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
