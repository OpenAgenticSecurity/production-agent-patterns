#!/usr/bin/env python3
"""Deterministic checker for this repository. Standard library only.

    python3 scripts/check_docs.py [--root PATH]

What it enforces (see docs/format.md for the rules themselves):

    files        required files exist; pillar numbers run from 01 without gaps
    structure    every pillar has the five numbered sections, in both languages
    entries      DEF / PAT / CHK ids, the traceability table, bindings (via
                 scripts/build_catalog.py), and fresh generated files
    bilingual    every file in scope has a Chinese mirror with the same code
                 fences, the same structure and the same numbers
    neutrality   sections 3 and 4 of a pillar contain no identifier that a
                 stack binding registers
    hygiene      whitespace, placeholders, relative links
    anonymity    host paths, secret-shaped strings, and optional private terms

does_not_prove: a clean run says the files are consistent with each other. It
says nothing about whether a pattern is correct or holds on another system.
"""
from __future__ import annotations

import argparse
import collections
import os
import pathlib
import re
import subprocess
import sys
from typing import Iterable

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_catalog  # noqa: E402

REQUIRED = (
    "README.md",
    "README.zh.md",
    "AGENTS.md",
    "CLAUDE.md",
    "LICENSE",
    "Makefile",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CHANGELOG.md",
    "llms.txt",
    "catalog.json",
    "docs/architecture/STATUS.md",
    "docs/catalog.md",
    "docs/format.md",
    "docs/glossary.md",
    "docs/four-plane-and-tradeoffs.md",
    "docs/time-and-budget-ledger.md",
    "pillars/README.md",
    "bindings/README.md",
    "probes/README.md",
    "scripts/check-docs.sh",
    "scripts/check_docs.py",
    "scripts/build_catalog.py",
)
EN_SECTIONS = (
    "## 1. Demo vs Production Chasm",
    "## 2. Real Failure Modes",
    "## 3. Canonical Pattern & Invariants",
    "## 4. Production Checklist",
    "## 5. Honest Limits (`does_not_prove`)",
)
ZH_SECTIONS = (
    "## 1. Demo 与生产的鸿沟",
    "## 2. 真实生产翻车现场",
    "## 3. 规范架构模式与不变量",
    "## 4. 上线自检清单",
    "## 5. 诚实边界（`does_not_prove`）",
)
# Files checked for neutrality as a whole, in addition to pillar sections 3 and 4.
NEUTRAL_FILES = ("docs/time-and-budget-ledger.md", "docs/time-and-budget-ledger.zh.md")
# This file spells out the patterns it detects, so it is exempt from them.
SELF_EXEMPT = {"scripts/check_docs.py"}
SKIP_DIRS = {"__pycache__", "node_modules"}

FENCE_RE = re.compile(r"```[\s\S]*?```")
INLINE_RE = re.compile(r"`[^`\n]+`")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
LINK_TARGET_RE = re.compile(r"\]\([^)]*\)")
DATE_LINE_RE = re.compile(r"^\*\*(?:Updated|更新日期)\*\*.*$", re.M)
NUMBER_RE = re.compile(r"\d+(?:\.\d+)*")
PLACEHOLDER_RE = re.compile(r"\b(?:TODO|FIXME|XXX)\b|\[TBD\]|(?<!\$)\{\{[^}\n]+\}\}")
PILLAR_RE = re.compile(r"pillars/(\d\d)-[^/]+?(\.zh)?\.md")
SECTION_RE = re.compile(r"^## (\d)\. ")

HOST_PATH_RES = (
    re.compile(r"(?<![\w.-])/Users/([A-Za-z0-9._-]+)"),
    re.compile(r"(?<![\w.-])/home/([A-Za-z0-9._-]+)"),
    re.compile(r"[A-Za-z]:\\Users\\([A-Za-z0-9._-]+)"),
)
SECRET_RES = (
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"sk-(?:ant-)?[A-Za-z0-9_-]{32,}"),
)
STRUCTURE = (
    ("h2 headings", lambda line: line.startswith("## ")),
    ("h3 headings", lambda line: line.startswith("### ")),
    ("top-level bullets", lambda line: bool(re.match(r"^- (?!\[ \])", line))),
    ("nested bullets", lambda line: bool(re.match(r"^\s+- ", line))),
    ("numbered items", lambda line: bool(re.match(r"^\s*\d+\. ", line))),
    ("checklist items", lambda line: line.lstrip().startswith("- [ ]")),
    ("table rows", lambda line: line.startswith("|")),
)


def list_files(root: pathlib.Path) -> list[str]:
    """Files to check: what Git knows about, or a walk that skips hidden directories."""
    if (root / ".git").exists():
        try:
            out = subprocess.run(
                ["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"],
                check=True, capture_output=True,
            ).stdout.decode("utf-8")
            return sorted(r for r in out.split("\0") if r and (root / r).is_file() and not (root / r).is_symlink())
        except (OSError, subprocess.CalledProcessError, UnicodeDecodeError):
            pass
    files = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        parts = path.relative_to(root).parts
        if any(p in SKIP_DIRS or (p.startswith(".") and p != ".github") for p in parts[:-1]):
            continue
        files.append("/".join(parts))
    return files


def read_text(path: pathlib.Path) -> str | None:
    """Return the text of a UTF-8 file, or None for a binary file."""
    data = path.read_bytes()
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def check_hygiene(root: pathlib.Path, rel: str, text: str) -> list[str]:
    errors = []
    private_terms = [term.strip().casefold() for term in os.environ.get("PAP_PRIVATE_TERMS", "").splitlines() if term.strip()]
    if text and not text.endswith("\n"):
        errors.append(f"missing trailing newline: {rel}")
    if text.endswith("\n\n"):
        errors.append(f"trailing blank line: {rel}")
    for lineno, line in enumerate(text.splitlines(), start=1):
        if line.endswith((" ", "\t")):
            errors.append(f"trailing whitespace: {rel}:{lineno}")
        if any(term in line.casefold() for term in private_terms):
            errors.append(f"internal workspace branding in {rel}:{lineno}")
        if rel in SELF_EXEMPT:
            continue
        for pattern in HOST_PATH_RES:
            for match in pattern.finditer(line):
                if match.group(1) != "example":
                    errors.append(f"host path in {rel}:{lineno}: {match.group(0)}")
        if any(pattern.search(line) for pattern in SECRET_RES):
            errors.append(f"possible secret in {rel}:{lineno}")
    if rel.endswith(".md"):
        stripped = FENCE_RE.sub("", text)
        for match in PLACEHOLDER_RE.finditer(INLINE_RE.sub("", stripped)):
            errors.append(f"placeholder in {rel}: {match.group(0)!r}")
        path = root / rel
        for match in LINK_RE.finditer(stripped):
            href = match.group(1).strip().split()[0].strip("<>")
            if not href or href.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = (path.parent / href.split("#", 1)[0]).resolve()
            try:
                target.relative_to(root)
            except ValueError:
                errors.append(f"link escapes root in {rel}: {href}")
                continue
            if not target.exists():
                errors.append(f"broken relative link in {rel}: {href}")
    return errors


def needs_mirror(rel: str) -> bool:
    if rel.endswith(".zh.md"):
        return False
    return rel == "README.md" or bool(re.fullmatch(r"(?:pillars|docs)/[^/]+\.md", rel))


def _numbers(text: str) -> collections.Counter:
    text = FENCE_RE.sub("", text)
    text = LINK_TARGET_RE.sub("]", text)
    text = DATE_LINE_RE.sub("", text)
    return collections.Counter(NUMBER_RE.findall(text))


def check_pair(en_rel: str, zh_rel: str, en: str, zh: str) -> list[str]:
    errors = []
    if FENCE_RE.findall(en) != FENCE_RE.findall(zh):
        errors.append(f"{zh_rel}: code fences differ from {en_rel}")
    en_lines = FENCE_RE.sub("", en).splitlines()
    zh_lines = FENCE_RE.sub("", zh).splitlines()
    differences = []
    for name, test in STRUCTURE:
        a, b = sum(map(test, en_lines)), sum(map(test, zh_lines))
        if a != b:
            differences.append(f"{name} {a} vs {b}")
    if differences:
        errors.append(f"{zh_rel}: structure differs from {en_rel} ({', '.join(differences)})")
    en_numbers, zh_numbers = _numbers(en), _numbers(zh)
    if en_numbers != zh_numbers:
        only_en = sorted((en_numbers - zh_numbers).elements())
        only_zh = sorted((zh_numbers - en_numbers).elements())
        errors.append(f"{zh_rel}: numbers differ from {en_rel} (English only: {only_en}; Chinese only: {only_zh})")
    return errors


def check_bilingual(files: list[str], texts: dict[str, str]) -> list[str]:
    errors = []
    known = set(files)
    for rel in files:
        if rel.endswith(".zh.md"):
            en_rel = rel[: -len(".zh.md")] + ".md"
            if en_rel not in known:
                errors.append(f"{rel} has no English source")
            elif rel in texts and en_rel in texts:
                errors.extend(check_pair(en_rel, rel, texts[en_rel], texts[rel]))
        elif needs_mirror(rel) and rel[:-3] + ".zh.md" not in known:
            errors.append(f"{rel} has no Chinese mirror")
    return errors


def _section_text(text: str) -> dict[str, str]:
    """Text of each numbered section, code fences included."""
    sections: dict[str, list[str]] = {}
    current, in_fence = "", False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_fence = not in_fence
        elif not in_fence:
            match = SECTION_RE.match(line)
            if match:
                current = match.group(1)
                sections[current] = []
                continue
        if current:
            sections[current].append(line)
    return {number: "\n".join(lines) for number, lines in sections.items()}


def check_pillars(files: list[str], texts: dict[str, str]) -> list[str]:
    errors = []
    numbers = []
    for rel in files:
        match = PILLAR_RE.fullmatch(rel)
        if not match or rel not in texts:
            continue
        number, is_zh = match.group(1), bool(match.group(2))
        if not is_zh:
            numbers.append(number)
        expected = ZH_SECTIONS if is_zh else EN_SECTIONS
        headings = [line for line in FENCE_RE.sub("", texts[rel]).splitlines() if line.startswith("## ")]
        if headings != list(expected):
            errors.append(f"{rel}: section headings must be exactly: {' / '.join(expected)}")
        prefix = f"# {'支柱' if is_zh else 'Pillar'} {number} — "
        if not texts[rel].startswith(prefix):
            errors.append(f"{rel}: title must start with '{prefix}'")
    if sorted(numbers) != [f"{i:02d}" for i in range(1, len(numbers) + 1)]:
        errors.append(f"pillar numbers must run from 01 without gaps or duplicates: found {sorted(numbers)}")
    return errors


def check_catalog(root: pathlib.Path) -> tuple[list[str], dict]:
    catalog, errors = build_catalog.build(root)
    files, _ = build_catalog.outputs(root)
    errors = list(errors)
    for rel, content in files.items():
        path = root / rel
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            errors.append(f"{rel} is stale; run `make catalog`")
    return errors, catalog


def check_neutrality(files: list[str], texts: dict[str, str], catalog: dict) -> list[str]:
    identifiers: dict[str, str] = {}
    for binding in catalog.get("bindings", []):
        for identifier in binding["identifiers"]:
            identifiers.setdefault(identifier, binding["path"])
    patterns = {
        identifier: re.compile(rf"(?<![A-Za-z0-9_]){re.escape(identifier)}(?![A-Za-z0-9_])")
        for identifier in identifiers
    }
    errors = []
    for rel in files:
        if rel not in texts:
            continue
        if PILLAR_RE.fullmatch(rel):
            scopes = [(f"section {n}", text) for n, text in _section_text(texts[rel]).items() if n in ("3", "4")]
        elif rel in NEUTRAL_FILES:
            scopes = [("the file", texts[rel])]
        else:
            continue
        for where, text in scopes:
            for identifier, pattern in patterns.items():
                if pattern.search(text):
                    errors.append(
                        f"{rel}: {where} uses stack identifier `{identifier}` (registered in "
                        f"{identifiers[identifier]}); state the invariant in role terms"
                    )
    return errors


def check(root: pathlib.Path, required: Iterable[str] = REQUIRED) -> list[str]:
    """Return every rule violation found under `root`."""
    root = pathlib.Path(root).resolve()
    errors = [f"missing required file: {rel}" for rel in required if not (root / rel).is_file()]
    files = list_files(root)
    texts: dict[str, str] = {}
    for rel in files:
        text = read_text(root / rel)
        if text is None:
            continue
        texts[rel] = text
        errors.extend(check_hygiene(root, rel, text))
    errors.extend(check_bilingual(files, texts))
    errors.extend(check_pillars(files, texts))
    catalog_errors, catalog = check_catalog(root)
    errors.extend(catalog_errors)
    errors.extend(check_neutrality(files, texts, catalog))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check this repository against docs/format.md.")
    parser.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1]))
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    errors = check(root)
    for error in errors:
        print(f"check-docs FAIL: {error}", file=sys.stderr)
    if errors:
        print(f"check-docs: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    counts = build_catalog.build(root)[0]["counts"]
    print(
        f"check-docs passed: {len(list_files(root))} files; {counts['defects']} defects, {counts['patterns']} patterns, "
        f"{counts['checks']} checks, {counts['bindings']} bindings; structure, bilingual parity, neutrality, "
        "hygiene and generated files are clean"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
