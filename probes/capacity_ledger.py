#!/usr/bin/env python3
"""Probe for CHK-03-01: the cross-process database connection ledger.

    sum(processes * max_connections_per_process) * rollout_factor
        <= headroom * db_max_connections

    python3 probes/capacity_ledger.py config.json

A value the probe cannot read is UNKNOWN, never PASS. Exit status: 0 the ledger
holds, 1 it does not, 2 it cannot be evaluated. Standard library only; this
single file can be copied as is.

does_not_prove: the probe reads declared values. It does not discover services
that are missing from the list, and it does not account for a connection pooler
placed between the services and the database.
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
    """Return the single ledger finding."""
    v, problems = _numbers(config, ["db_max_connections", "headroom", "rollout_factor"])
    services = config.get("services", _MISSING)
    if not isinstance(services, list) or not services:
        problems.append("services is missing or empty")
        services = []
    total = 0.0
    for index, service in enumerate(services):
        name = service.get("name", f"#{index}") if isinstance(service, dict) else f"#{index}"
        s, service_problems = _numbers(service if isinstance(service, dict) else {}, ["processes", "max_connections_per_process"])
        problems.extend(f"service {name}: {p}" for p in service_problems)
        if not service_problems:
            total += s["processes"] * s["max_connections_per_process"]
    if problems:
        return [Finding("UNKNOWN", "capacity", "; ".join(problems))]
    if not 0 < v["headroom"] <= 1:
        return [Finding("FAIL", "capacity", f"headroom={_fmt(v['headroom'])} must be within (0, 1]")]
    if v["rollout_factor"] < 1:
        return [Finding("FAIL", "capacity", f"rollout_factor={_fmt(v['rollout_factor'])} must be at least 1")]
    required = total * v["rollout_factor"]
    allowed = v["headroom"] * v["db_max_connections"]
    status = "PASS" if required <= allowed + 1e-9 else "FAIL"
    return [Finding(
        status, "capacity",
        f"required {_fmt(required)} connections (sum {_fmt(total)} x rollout_factor {_fmt(v['rollout_factor'])}) "
        f"vs allowed {_fmt(allowed)} (headroom {_fmt(v['headroom'])} x db_max_connections {_fmt(v['db_max_connections'])})",
    )]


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
        print("usage: capacity_ledger.py CONFIG.json", file=sys.stderr)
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
    print(f"{result}: capacity ledger")
    return EXIT[result]


if __name__ == "__main__":
    sys.exit(main())
