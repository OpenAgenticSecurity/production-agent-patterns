#!/usr/bin/env python3
"""Probe for CHK-06-01: time limits and budgets that cannot contradict each other.

Checks a deployed configuration against rules R1, R3 and R4 of the Time & Budget
Ledger (docs/time-and-budget-ledger.md).

    python3 probes/time_budget_ledger.py config.json

Every value is in seconds. A value the probe cannot read is UNKNOWN, never PASS.
Exit status: 0 every rule passes, 1 at least one FAIL, 2 no FAIL but at least
one UNKNOWN. Standard library only; this single file can be copied as is.

does_not_prove: the probe reads declared values. It does not observe that a
budget is enforced as a deadline at run time, and it does not judge whether a
limit is the right size for the workload.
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


def _numbers(source: dict, keys: list[str], defaults: dict[str, float] | None = None) -> tuple[dict[str, float], list[str]]:
    """Read numeric values; report every key that is missing or not a number."""
    values: dict[str, float] = {}
    problems: list[str] = []
    for key in keys:
        value = source.get(key, (defaults or {}).get(key, _MISSING))
        if value is _MISSING:
            problems.append(f"{key} is missing")
        elif isinstance(value, bool) or not isinstance(value, (int, float)):
            problems.append(f"{key} is not a number")
        else:
            values[key] = value
    return values, problems


def _unknown(rule: str, problems: list[str]) -> Finding:
    return Finding("UNKNOWN", rule, "; ".join(problems))


def _chain(config: dict) -> Finding:
    keys = ["redelivery_deadline_s", "stale_cleanup_threshold_s", "task_hard_limit_s", "task_soft_limit_s"]
    note = ""
    if config.get("stale_cleanup_threshold_s", _MISSING) is None:
        keys.remove("stale_cleanup_threshold_s")
        note = " (no age-based reaper declared)"
    values, problems = _numbers(config, keys)
    if problems:
        return _unknown("R3.chain", problems)
    broken = [
        f"{a}={_fmt(values[a])} is not greater than {b}={_fmt(values[b])}"
        for a, b in zip(keys, keys[1:])
        if not values[a] > values[b]
    ]
    if broken:
        return Finding("FAIL", "R3.chain", "; ".join(broken))
    return Finding("PASS", "R3.chain", " > ".join(f"{k}={_fmt(values[k])}" for k in keys) + note)


def _cleanup_reserve(config: dict) -> Finding:
    v, problems = _numbers(config, ["task_hard_limit_s", "task_soft_limit_s", "cleanup_reserve_s"])
    if problems:
        return _unknown("R3.cleanup_reserve", problems)
    gap = v["task_hard_limit_s"] - v["task_soft_limit_s"]
    status = "PASS" if gap >= v["cleanup_reserve_s"] else "FAIL"
    return Finding(status, "R3.cleanup_reserve", f"hard - soft = {_fmt(gap)}s, cleanup_reserve_s={_fmt(v['cleanup_reserve_s'])}")


def _lease(config: dict) -> Finding:
    v, problems = _numbers(
        config, ["lease_ttl_s", "heartbeat_interval_s", "min_lease_heartbeat_factor"], {"min_lease_heartbeat_factor": 3}
    )
    if problems:
        return _unknown("R3.lease", problems)
    needed = v["min_lease_heartbeat_factor"] * v["heartbeat_interval_s"]
    status = "PASS" if v["lease_ttl_s"] >= needed else "FAIL"
    return Finding(
        status, "R3.lease",
        f"lease_ttl_s={_fmt(v['lease_ttl_s'])}, needs at least {_fmt(v['min_lease_heartbeat_factor'])} x "
        f"heartbeat_interval_s={_fmt(v['heartbeat_interval_s'])} = {_fmt(needed)}s",
    )


def _shutdown(config: dict) -> Finding:
    v, problems = _numbers(config, ["termination_grace_s", "pre_stop_s", "uninterruptible_step_s", "shutdown_margin_s"])
    if problems:
        return _unknown("R4.shutdown", problems)
    needed = v["pre_stop_s"] + v["uninterruptible_step_s"] + v["shutdown_margin_s"]
    status = "PASS" if v["termination_grace_s"] >= needed else "FAIL"
    return Finding(
        status, "R4.shutdown",
        f"termination_grace_s={_fmt(v['termination_grace_s'])}, needs at least pre_stop + uninterruptible_step + margin = {_fmt(needed)}s",
    )


def _scope(config: dict, scope: dict, index: int) -> list[Finding]:
    name = scope.get("name", f"#{index}") if isinstance(scope, dict) else f"#{index}"
    rule = f"R1.scope[{name}]"
    if not isinstance(scope, dict):
        return [_unknown(rule, ["scope is not an object"])]
    v, problems = _numbers(scope, ["budget_s", "overhead_s"], {"overhead_s": 0})
    calls = scope.get("calls", _MISSING)
    if not isinstance(calls, list) or not calls:
        problems.append("calls is missing or empty")
        calls = []
    worst = v.get("overhead_s", 0)
    for i, call in enumerate(calls):
        label = call.get("name", f"#{i}") if isinstance(call, dict) else f"#{i}"
        c, call_problems = _numbers(
            call if isinstance(call, dict) else {}, ["timeout_s", "max_retries", "total_backoff_s", "count"], {"count": 1}
        )
        problems.extend(f"call {label}: {p}" for p in call_problems)
        if not call_problems:
            worst += c["count"] * (c["timeout_s"] * (c["max_retries"] + 1) + c["total_backoff_s"])
    findings: list[Finding] = []
    if problems:
        findings.append(_unknown(rule, problems))
    else:
        budget = v["budget_s"]
        ratio = worst / budget if budget > 0 else float("inf")
        if worst <= budget:
            findings.append(Finding("PASS", rule, f"worst case {_fmt(worst)}s is within budget_s={_fmt(budget)}"))
        elif scope.get("enforced_as_deadline") is True:
            findings.append(Finding(
                "PASS", rule,
                f"worst case {_fmt(worst)}s is {ratio:.1f}x budget_s={_fmt(budget)}; acceptable only because the "
                "budget is enforced as an absolute deadline (declared, not verified by this probe)",
            ))
        else:
            findings.append(Finding(
                "FAIL", rule,
                f"worst case {_fmt(worst)}s is {ratio:.1f}x budget_s={_fmt(budget)}; enforce the budget as an "
                "absolute deadline or raise it",
            ))
    if scope.get("nested_in_attempt") is True:
        nested_rule = f"R3.shared_budget[{name}]"
        soft, soft_problems = _numbers(config, ["task_soft_limit_s"])
        budget_value, budget_problems = _numbers(scope, ["budget_s"])
        if soft_problems or budget_problems:
            findings.append(_unknown(nested_rule, soft_problems + budget_problems))
        else:
            status = "PASS" if soft["task_soft_limit_s"] > budget_value["budget_s"] else "FAIL"
            findings.append(Finding(
                status, nested_rule,
                f"task_soft_limit_s={_fmt(soft['task_soft_limit_s'])} must exceed budget_s={_fmt(budget_value['budget_s'])}",
            ))
    return findings


def evaluate(config: dict) -> list[Finding]:
    """Return one finding per rule; nothing is skipped silently."""
    findings = [_chain(config), _cleanup_reserve(config), _lease(config), _shutdown(config)]
    scopes = config.get("scopes", _MISSING)
    if not isinstance(scopes, list) or not scopes:
        findings.append(_unknown("R1.scopes", ["scopes is missing or empty"]))
    else:
        for index, scope in enumerate(scopes):
            findings.extend(_scope(config, scope, index))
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
        print("usage: time_budget_ledger.py CONFIG.json", file=sys.stderr)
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
    print(f"{result}: time and budget ledger ({len(findings)} rules)")
    return EXIT[result]


if __name__ == "__main__":
    sys.exit(main())
