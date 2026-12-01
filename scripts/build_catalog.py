#!/usr/bin/env python3
"""Build the machine-readable catalog and the generated indexes.

The pillar files are the single source of truth. This script reads the defect
(DEF), pattern (PAT) and check (CHK) entries and the traceability table of every
pillar in both languages, reads the stack bindings, and writes:

    catalog.json            every entry with its metadata, for tools and agents
    docs/catalog.md         the same data as a defect-first index (English)
    docs/catalog.zh.md      the Chinese index

    python3 scripts/build_catalog.py            write the three files
    python3 scripts/build_catalog.py --check    fail if they are stale or invalid

Standard library only. Output is deterministic and carries no timestamp.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

SCHEMA = "production-agent-patterns/catalog@1"
LEVELS = ("L1", "L2", "L3")
EVIDENCE = ("single-system", "replicated", "public", "derived")
DURABILITY = ("durable", "model-dependent")

ID_RE = re.compile(r"\b(DEF|PAT|CHK)-(\d\d)-(\d\d)\b")
DEFECT_RE = re.compile(r"^- \*\*(DEF-\d\d-\d\d) · (.+?)\*\*(.*)$")
PATTERN_HEADING_RE = re.compile(r"^### (PAT-\d\d-\d\d) · (.+)$")
PATTERN_BULLET_RE = re.compile(r"^- \*\*(PAT-\d\d-\d\d) · (.+?)\*\*")
CHECK_RE = re.compile(r"^- \[ \] \*\*(CHK-\d\d-\d\d)\*\* ?(.*)$")
EVIDENCE_TAG_RE = re.compile(r"`evidence: ([a-z-]+)`")
PROBE_LINK_RE = re.compile(r"\]\((?:\.\./)?(probes/[^)\s]+)\)")
CODE_SPAN_RE = re.compile(r"`([^`]+)`")


def _sections(text: str) -> tuple[str, dict[str, list[str]]]:
    """Return the H1 title and the lines of each numbered section, fences removed."""
    title, current, in_fence = "", "", False
    sections: dict[str, list[str]] = {}
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("# ") and not title:
            title = line[2:].split(" — ", 1)[-1].strip()
        heading = re.match(r"^## (\d)\. ", line)
        if heading:
            current = heading.group(1)
            sections[current] = []
        elif current:
            sections[current].append(line)
    return title, sections


def _cell_ids(cell: str) -> list[str]:
    return [m.group(0) for m in ID_RE.finditer(cell)]


def _plain(cell: str) -> str:
    spans = CODE_SPAN_RE.findall(cell)
    return spans[0].strip() if spans else ("" if cell.strip() == "—" else cell.strip())


def _external(cell: str) -> dict[str, list[str]]:
    aisvs: list[str] = []
    asi: list[str] = []
    for part in _plain(cell).split(";"):
        part = part.strip()
        if part.startswith("AISVS"):
            aisvs.extend(re.findall(r"\d+\.\d+\.\d+", part))
        asi.extend(re.findall(r"ASI\d\d", part))
    return {"aisvs": aisvs, "asi": asi}


def parse_pillar(path: pathlib.Path) -> dict:
    """Parse one pillar file into ordered defect, pattern, check and table data."""
    title, sections = _sections(path.read_text(encoding="utf-8"))
    defects, patterns, checks, rows = [], [], [], {}
    for line in sections.get("2", []):
        m = DEFECT_RE.match(line)
        if m:
            tag = EVIDENCE_TAG_RE.search(m.group(3))
            defects.append({"id": m.group(1), "title": m.group(2).strip(), "evidence": tag.group(1) if tag else "single-system"})
    for line in sections.get("3", []):
        m = PATTERN_HEADING_RE.match(line) or PATTERN_BULLET_RE.match(line)
        if m:
            patterns.append({"id": m.group(1), "title": m.group(2).strip()})
        elif line.startswith("| `PAT-"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 7:
                rows[_cell_ids(cells[0])[0]] = {
                    "fixes": _cell_ids(cells[1]),
                    "checks": _cell_ids(cells[2]),
                    "level": _plain(cells[3]),
                    "evidence": _plain(cells[4]),
                    "durability": _plain(cells[5]),
                    "external": _external(cells[6]),
                }
    current = None
    for line in sections.get("4", []):
        m = CHECK_RE.match(line)
        if m:
            current = {"id": m.group(1), "text": m.group(2).strip()}
            checks.append(current)
        elif current is not None and line.startswith(" ") and line.strip():
            current["text"] += " " + line.strip()
        else:
            current = None
    for check in checks:
        probe = PROBE_LINK_RE.search(check["text"])
        check["probe"] = probe.group(1) if probe else None
    return {"title": title, "defects": defects, "patterns": patterns, "checks": checks, "rows": rows}


def parse_binding(path: pathlib.Path, rel: str, errors: list[str]) -> dict:
    """Parse one stack binding: its slot, registered identifiers and entry rows."""
    text = path.read_text(encoding="utf-8")
    name = next((ln[2:].split(":", 1)[-1].strip() for ln in text.split("\n") if ln.startswith("# ")), path.stem)
    fields = {k: v.strip() for k, v in re.findall(r"^\*\*([A-Za-z ]+)\*\*: (.+)$", text, flags=re.M)}
    if "Identifiers" not in fields:
        errors.append(f"{rel} has no **Identifiers** line")
    entries: list[str] = []
    for line in text.split("\n"):
        if line.startswith("| `"):
            for entry in _cell_ids(line.split("|")[1]):
                if entry not in entries:
                    entries.append(entry)
    return {
        "stack": path.stem,
        "name": name,
        "path": rel,
        "slot": fields.get("Slot", ""),
        "evidence": fields.get("Evidence", ""),
        "identifiers": CODE_SPAN_RE.findall(fields.get("Identifiers", "")),
        "entries": entries,
    }


def build(root: pathlib.Path) -> tuple[dict, list[str]]:
    """Return the catalog and every structural error found while building it."""
    root = pathlib.Path(root)
    errors: list[str] = []
    pillars, defects, patterns, checks = [], [], [], []
    seen: set[str] = set()

    for en_path in sorted((root / "pillars").glob("[0-9][0-9]-*.md")):
        if en_path.name.endswith(".zh.md"):
            continue
        number = en_path.name[:2]
        rel = f"pillars/{en_path.name}"
        zh_rel = rel[:-3] + ".zh.md"
        en = parse_pillar(en_path)
        zh_path = root / zh_rel
        zh = parse_pillar(zh_path) if zh_path.is_file() else None
        if zh is None:
            errors.append(f"{zh_rel}: missing Chinese file")
        pillars.append({"id": number, "title": en["title"], "title_zh": zh["title"] if zh else "", "path": rel, "path_zh": zh_rel})

        def zh_title(kind: str, index: int) -> str:
            items = zh[kind] if zh else []
            return items[index]["title"] if index < len(items) and "title" in items[index] else ""

        ids_en = [e["id"] for kind in ("defects", "patterns", "checks") for e in en[kind]]
        for entry_id in ids_en:
            if entry_id in seen:
                errors.append(f"duplicate id {entry_id}")
            seen.add(entry_id)
            if entry_id[4:6] != number:
                errors.append(f"{entry_id} does not belong in pillar {number}")
        if zh is not None:
            ids_zh = [e["id"] for kind in ("defects", "patterns", "checks") for e in zh[kind]]
            if ids_zh != ids_en:
                errors.append(f"{zh_rel}: ids differ from the English file")
            if zh["rows"] != en["rows"]:
                errors.append(f"{zh_rel}: traceability table differs from the English file")
            if [d["evidence"] for d in zh["defects"]] != [d["evidence"] for d in en["defects"]]:
                errors.append(f"{zh_rel}: defect evidence tags differ from the English file")

        for i, d in enumerate(en["defects"]):
            if d["evidence"] not in EVIDENCE:
                errors.append(f"{d['id']} has invalid evidence {d['evidence']!r}")
            defects.append({"id": d["id"], "pillar": number, "title": d["title"], "title_zh": zh_title("defects", i), "evidence": d["evidence"], "fixed_by": []})
        pattern_ids = [p["id"] for p in en["patterns"]]
        for row_id in en["rows"]:
            if row_id not in pattern_ids:
                errors.append(f"traceability row {row_id} has no pattern entry")
        for i, p in enumerate(en["patterns"]):
            row = en["rows"].get(p["id"])
            if row is None:
                errors.append(f"{p['id']} has no traceability row")
                row = {"fixes": [], "checks": [], "level": "", "evidence": "", "durability": "", "external": {"aisvs": [], "asi": []}}
            else:
                for field, allowed in (("level", LEVELS), ("evidence", EVIDENCE), ("durability", DURABILITY)):
                    if row[field] not in allowed:
                        errors.append(f"{p['id']} has invalid {field} {row[field]!r}")
            patterns.append({"id": p["id"], "pillar": number, "title": p["title"], "title_zh": zh_title("patterns", i), **row, "bindings": []})
        for i, c in enumerate(en["checks"]):
            text_zh = zh["checks"][i]["text"] if zh and i < len(zh["checks"]) else ""
            if c["probe"] and not (root / c["probe"]).is_file():
                errors.append(f"{c['id']} links to missing probe {c['probe']}")
            checks.append({"id": c["id"], "pillar": number, "text": c["text"], "text_zh": text_zh, "verifies": [], "probe": c["probe"]})

    by_id = {e["id"]: e for group in (defects, patterns, checks) for e in group}
    for p in patterns:
        for defect_id in p["fixes"]:
            if defect_id in by_id:
                by_id[defect_id]["fixed_by"].append(p["id"])
            else:
                errors.append(f"{p['id']} fixes unknown {defect_id}")
        for check_id in p["checks"]:
            if check_id in by_id:
                by_id[check_id]["verifies"].append(p["id"])
            else:
                errors.append(f"{p['id']} is checked by unknown {check_id}")
    for d in defects:
        if not d["fixed_by"]:
            errors.append(f"{d['id']} is not fixed by any pattern")
    for c in checks:
        if not c["verifies"]:
            errors.append(f"{c['id']} is not referenced by any pattern")

    bindings = []
    bindings_dir = root / "bindings"
    for path in sorted(bindings_dir.glob("*.md")) if bindings_dir.is_dir() else []:
        if path.name == "README.md":
            continue
        rel = f"bindings/{path.name}"
        binding = parse_binding(path, rel, errors)
        for entry in binding["entries"]:
            if entry not in by_id:
                errors.append(f"{rel} references unknown {entry}")
            elif entry.startswith("PAT-"):
                by_id[entry]["bindings"].append(binding["stack"])
        bindings.append(binding)

    catalog = {
        "schema": SCHEMA,
        "counts": {
            "defects": len(defects),
            "patterns": len(patterns),
            "checks": len(checks),
            "bindings": len(bindings),
            "probes": len({c["probe"] for c in checks if c["probe"]}),
        },
        "pillars": pillars,
        "defects": defects,
        "patterns": patterns,
        "checks": checks,
        "bindings": bindings,
    }
    return catalog, errors


TEXT = {
    "en": {
        "title": "# Catalog — Defects, Hardening, Checks",
        "other": "**中文**: [catalog.zh.md](catalog.zh.md)",
        "note": (
            "Generated by `scripts/build_catalog.py` from the pillar files. Do not edit by hand; run `make catalog`.\n"
            "The same data is available to tools in [`catalog.json`](../catalog.json). Column values are defined in [format.md](format.md)."
        ),
        "defects": "## 1. Start From a Defect",
        "defects_head": "| Defect | What breaks | Fixed by | Verified by |",
        "levels": "## 2. Patterns by Level",
        "levels_head": "| Pattern | Hardening | Evidence | Durability | Checked by | Bindings | External |",
        "coverage": "## 3. Coverage",
        "coverage_head": "| Measure | Count |",
        "pillar": "Pillar",
        "level": "Level",
        "measures": (
            "Defects", "Patterns", "Checks", "Patterns with no listed defect", "Patterns with no check",
            "Checks with an executable probe", "Patterns with a stack binding", "Stack bindings",
        ),
        "evidence": "Patterns with evidence",
        "undefected": "## 4. Patterns with no observed defect",
        "undefected_note": (
            "These patterns have no defect in the Fixes column. The gap is recorded. "
            "It is not filled from other entries or from outside literature."
        ),
        "undefected_head": "| Pattern | Hardening | Level | Evidence | Checked by |",
        "undefected_none": "None in this catalog.",
        "suffix": ".md",
    },
    "zh": {
        "title": "# 目录——缺陷、加固、核验",
        "other": "**English**: [catalog.md](catalog.md)",
        "note": (
            "本文件由 `scripts/build_catalog.py` 根据支柱文件生成。请勿手工编辑；运行 `make catalog` 重新生成。\n"
            "同一份数据以 [`catalog.json`](../catalog.json) 的形式提供给工具使用。各列取值的定义见 [format.zh.md](format.zh.md)。"
        ),
        "defects": "## 1. 从缺陷出发",
        "defects_head": "| 缺陷 | 会坏在哪里 | 由谁修复 | 由谁核验 |",
        "levels": "## 2. 按级别列出的模式",
        "levels_head": "| 模式 | 加固做法 | 证据 | 耐久性 | 核验项 | 绑定 | 外部对照 |",
        "coverage": "## 3. 覆盖情况",
        "coverage_head": "| 度量 | 数量 |",
        "pillar": "支柱",
        "level": "级别",
        "measures": (
            "缺陷", "模式", "核验项", "没有对应缺陷的模式", "没有核验项的模式",
            "带可执行探针的核验项", "带技术栈绑定的模式", "技术栈绑定",
        ),
        "evidence": "按证据统计的模式数",
        "undefected": "## 4. 没有观测到缺陷的模式",
        "undefected_note": "这些模式的「修复」列里没有缺陷。空缺被记下来，不用其他条目或外部文献补上。",
        "undefected_head": "| 模式 | 加固做法 | 级别 | 证据 | 核验项 |",
        "undefected_none": "本目录里没有。",
        "suffix": ".zh.md",
    },
}


def _codes(ids: list[str]) -> str:
    return " ".join(f"`{i}`" for i in ids) if ids else "—"


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def render_index(catalog: dict, lang: str) -> str:
    """Render the defect-first index for one language."""
    t = TEXT[lang]
    key = "title" if lang == "en" else "title_zh"
    by_id = {p["id"]: p for p in catalog["patterns"]}
    out = [t["title"], "", t["other"], "", t["note"], "", t["defects"], ""]
    for pillar in catalog["pillars"]:
        path = pillar["path"] if lang == "en" else pillar["path_zh"]
        out += [f"### {t['pillar']} {pillar['id']} — [{pillar[key]}](../{path})", "", t["defects_head"], "|---|---|---|---|"]
        for d in (d for d in catalog["defects"] if d["pillar"] == pillar["id"]):
            verified = _unique([c for p in d["fixed_by"] for c in by_id[p]["checks"]])
            out.append(f"| `{d['id']}` | {d[key]} | {_codes(d['fixed_by'])} | {_codes(verified)} |")
        out.append("")
    out += [t["levels"], ""]
    for level in LEVELS:
        rows = [p for p in catalog["patterns"] if p["level"] == level]
        out += [f"### {t['level']} {level} ({len(rows)})", "", t["levels_head"], "|---|---|---|---|---|---|---|"]
        for p in rows:
            ext = "; ".join(filter(None, (
                "AISVS " + ", ".join(p["external"]["aisvs"]) if p["external"]["aisvs"] else "",
                ", ".join(p["external"]["asi"]),
            )))
            bindings = " ".join(f"[{b}](../bindings/{b}.md)" for b in p["bindings"]) or "—"
            out.append(
                f"| `{p['id']}` | {p[key]} | `{p['evidence']}` | `{p['durability']}` | {_codes(p['checks'])} "
                f"| {bindings} | {f'`{ext}`' if ext else '—'} |"
            )
        out.append("")
    counts = catalog["counts"]
    values = (
        counts["defects"], counts["patterns"], counts["checks"],
        sum(1 for p in catalog["patterns"] if not p["fixes"]),
        sum(1 for p in catalog["patterns"] if not p["checks"]),
        sum(1 for c in catalog["checks"] if c["probe"]),
        sum(1 for p in catalog["patterns"] if p["bindings"]),
        counts["bindings"],
    )
    out += [t["coverage"], "", t["coverage_head"], "|---|---|"]
    out += [f"| {name} | {value} |" for name, value in zip(t["measures"], values)]
    for evidence in EVIDENCE:
        out.append(f"| {t['evidence']} `{evidence}` | {sum(1 for p in catalog['patterns'] if p['evidence'] == evidence)} |")
    missing = [p for p in catalog["patterns"] if not p["fixes"]]
    out += ["", t["undefected"], "", t["undefected_note"], ""]
    if missing:
        out += [t["undefected_head"], "|---|---|---|---|---|"]
        for p in missing:
            out.append(f"| `{p['id']}` | {p[key]} | `{p['level']}` | `{p['evidence']}` | {_codes(p['checks'])} |")
    else:
        out.append(t["undefected_none"])
    return "\n".join(out) + "\n"


def outputs(root: pathlib.Path) -> tuple[dict[str, str], list[str]]:
    """Return the content of every generated file, keyed by repository path."""
    catalog, errors = build(root)
    files = {
        "catalog.json": json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        "docs/catalog.md": render_index(catalog, "en"),
        "docs/catalog.zh.md": render_index(catalog, "zh"),
    }
    return files, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1]))
    parser.add_argument("--check", action="store_true", help="verify instead of writing")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root)
    files, errors = outputs(root)
    for error in errors:
        print(f"build-catalog FAIL: {error}", file=sys.stderr)
    if errors:
        return 1
    stale = []
    for rel, content in files.items():
        path = root / rel
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                stale.append(rel)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    for rel in stale:
        print(f"build-catalog FAIL: {rel} is stale; run `make catalog`", file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
