#!/usr/bin/env python3
"""Probe for CHK-02-01: a compaction threshold derived from each model's window.

    ceiling   = model_window - output_reserve - pinned_lane_tokens
    threshold = min(ceiling, max(compaction_fraction * model_window, compaction_floor))
    require     protected_recent_output_budget < threshold

    python3 probes/compaction_threshold.py config.json

Values are token counts. A value the probe cannot read is UNKNOWN, never PASS.
Exit status: 0 every configured model passes, 1 at least one FAIL, 2 no FAIL
but at least one UNKNOWN. Standard library only; this single file can be copied
as is.

does_not_prove: the probe checks that the configured numbers are consistent for
every listed model. It does not show that the runtime uses this formula, and it
does not judge whether `compaction_fraction` suits the workload.
"""
from __future__ import annotations

import json
import sys
from typing import NamedTuple

EXIT = {"PASS": 0, "FAIL": 1, "UNKNOWN": 2}
_MISSING = object()


class Finding(NamedTuple):
    status: str
    rule: str
    message: str


def _fmt(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:.3f}".rstrip("0")


def _numbers(source: dict, keys: list[str]) -> tuple[dict[str, float], list[str]]:
    values: dict[str, float] = {}
    problems: list[str] = []
    for key in keys:
        value = source.get(key, _MISSING)
        if value is _MISSING:
            problems.append(f"{key} is missing")
        elif isinstance(value, bool) or not isinstance(value, (int, float)):
            problems.append(f"{key} is not a number")
        else:
            values[key] = value
    return values, problems


def evaluate(config: dict) -> list[Finding]:
    """Return one finding per configured model."""
    base, base_problems = _numbers(config, ["compaction_fraction", "compaction_floor", "protected_recent_output_budget"])
    models = config.get("models", _MISSING)
    if not isinstance(models, list) or not models:
        return [Finding("UNKNOWN", "models", "; ".join(base_problems + ["models is missing or empty"]))]
    findings: list[Finding] = []
    for index, model in enumerate(models):
        name = model.get("name", f"#{index}") if isinstance(model, dict) else f"#{index}"
        rule = f"model[{name}]"
        m, problems = _numbers(model if isinstance(model, dict) else {}, ["window", "output_reserve", "pinned_lane_tokens"])
        if base_problems or problems:
            findings.append(Finding("UNKNOWN", rule, "; ".join(base_problems + problems)))
            continue
        ceiling = m["window"] - m["output_reserve"] - m["pinned_lane_tokens"]
        if ceiling <= 0:
            findings.append(Finding("FAIL", rule, f"no room left for a session window: ceiling={_fmt(ceiling)}"))
            continue
        candidate = max(base["compaction_fraction"] * m["window"], base["compaction_floor"])
        threshold = min(ceiling, candidate)
        detail = f"threshold={_fmt(threshold)} ceiling={_fmt(ceiling)}"
        if candidate > ceiling:
            detail += " (clamped to the ceiling: the floor or fraction exceeds what this window can hold)"
        protected = base["protected_recent_output_budget"]
        if protected < threshold:
            findings.append(Finding("PASS", rule, detail))
        else:
            findings.append(Finding(
                "FAIL", rule,
                f"protected_recent_output_budget={_fmt(protected)} is not below {detail}; compaction could never "
                "get under its own trigger",
            ))
    return findings


def overall(findings: list[Finding]) -> str:
    statuses = {f.status for f in findings}
    if "FAIL" in statuses:
        return "FAIL"
    if "UNKNOWN" in statuses or not findings:
        return "UNKNOWN"
    return "PASS"


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: compaction_threshold.py CONFIG.json", file=sys.stderr)
        return EXIT["UNKNOWN"]
    try:
        with open(args[0], encoding="utf-8") as handle:
            config = json.load(handle)
        if not isinstance(config, dict):
            raise ValueError("top-level JSON value must be an object")
    except (OSError, ValueError) as error:
        print(f"UNKNOWN config: cannot read {args[0]}: {error}")
        return EXIT["UNKNOWN"]
    findings = evaluate(config)
    for finding in findings:
        print(f"{finding.status:<7} {finding.rule}: {finding.message}")
    result = overall(findings)
    print(f"{result}: compaction threshold ({len(findings)} models)")
    return EXIT[result]


if __name__ == "__main__":
    sys.exit(main())
