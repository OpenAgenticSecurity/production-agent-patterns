from __future__ import annotations

import copy
import json
import pathlib
import tempfile
import unittest

from helpers import REPO

from probes import capacity_ledger, compaction_threshold, time_budget_ledger

EXAMPLES = REPO / "probes" / "examples"

TIME_OK = {
    "redelivery_deadline_s": 7200,
    "stale_cleanup_threshold_s": 5400,
    "task_hard_limit_s": 3600,
    "task_soft_limit_s": 3300,
    "cleanup_reserve_s": 120,
    "lease_ttl_s": 30,
    "heartbeat_interval_s": 10,
    "termination_grace_s": 120,
    "pre_stop_s": 10,
    "uninterruptible_step_s": 90,
    "shutdown_margin_s": 10,
    "scopes": [
        {
            "name": "sub_agent",
            "budget_s": 1800,
            "nested_in_attempt": True,
            "enforced_as_deadline": False,
            "overhead_s": 30,
            "calls": [
                {"name": "llm", "timeout_s": 120, "max_retries": 1, "total_backoff_s": 10, "count": 4},
                {"name": "tool", "timeout_s": 60, "max_retries": 0, "total_backoff_s": 0, "count": 4},
            ],
        }
    ],
}


def statuses(findings, rule_prefix: str) -> list[str]:
    return [f.status for f in findings if f.rule.startswith(rule_prefix)]


def messages(findings, rule_prefix: str) -> str:
    return " ".join(f.message for f in findings if f.rule.startswith(rule_prefix))


class TimeBudgetLedger(unittest.TestCase):
    def config(self, **changes) -> dict:
        config = copy.deepcopy(TIME_OK)
        config.update(changes)
        return config

    def test_consistent_configuration_passes_every_rule(self) -> None:
        findings = time_budget_ledger.evaluate(self.config())
        self.assertEqual({f.status for f in findings}, {"PASS"})
        self.assertEqual(time_budget_ledger.overall(findings), "PASS")

    def test_hard_limit_above_redelivery_deadline_fails_the_chain(self) -> None:
        findings = time_budget_ledger.evaluate(self.config(redelivery_deadline_s=3000))
        self.assertEqual(statuses(findings, "R3.chain"), ["FAIL"])
        self.assertIn("redelivery_deadline_s", messages(findings, "R3.chain"))

    def test_soft_limit_too_close_to_hard_limit_fails_cleanup_reserve(self) -> None:
        findings = time_budget_ledger.evaluate(self.config(task_soft_limit_s=3550))
        self.assertEqual(statuses(findings, "R3.cleanup_reserve"), ["FAIL"])

    def test_shared_budget_must_stay_below_the_soft_limit(self) -> None:
        config = self.config(task_soft_limit_s=1800, task_hard_limit_s=2100)
        findings = time_budget_ledger.evaluate(config)
        self.assertEqual(statuses(findings, "R3.shared_budget[sub_agent]"), ["FAIL"])

    def test_lease_shorter_than_three_heartbeats_fails(self) -> None:
        findings = time_budget_ledger.evaluate(self.config(lease_ttl_s=25))
        self.assertEqual(statuses(findings, "R3.lease"), ["FAIL"])

    def test_grace_period_shorter_than_a_step_fails_shutdown(self) -> None:
        findings = time_budget_ledger.evaluate(self.config(termination_grace_s=100))
        self.assertEqual(statuses(findings, "R4.shutdown"), ["FAIL"])

    def test_ledger_worked_example_exceeds_its_budget(self) -> None:
        config = self.config()
        config["scopes"][0]["overhead_s"] = 0
        config["scopes"][0]["calls"] = [
            {"name": "llm", "timeout_s": 300, "max_retries": 2, "total_backoff_s": 0, "count": 8},
            {"name": "tool", "timeout_s": 120, "max_retries": 0, "total_backoff_s": 0, "count": 8},
        ]
        findings = time_budget_ledger.evaluate(config)
        self.assertEqual(statuses(findings, "R1.scope[sub_agent]"), ["FAIL"])
        self.assertIn("8160", messages(findings, "R1.scope[sub_agent]"))

    def test_deadline_enforcement_is_reported_as_declared_not_verified(self) -> None:
        config = self.config()
        config["scopes"][0]["calls"][0]["count"] = 40
        config["scopes"][0]["enforced_as_deadline"] = True
        findings = time_budget_ledger.evaluate(config)
        self.assertEqual(statuses(findings, "R1.scope[sub_agent]"), ["PASS"])
        self.assertIn("declared, not verified", messages(findings, "R1.scope[sub_agent]"))

    def test_missing_value_is_unknown_never_pass(self) -> None:
        config = self.config()
        del config["lease_ttl_s"]
        findings = time_budget_ledger.evaluate(config)
        self.assertEqual(statuses(findings, "R3.lease"), ["UNKNOWN"])
        self.assertEqual(time_budget_ledger.overall(findings), "UNKNOWN")

    def test_non_numeric_value_is_unknown(self) -> None:
        findings = time_budget_ledger.evaluate(self.config(pre_stop_s="ten"))
        self.assertEqual(statuses(findings, "R4.shutdown"), ["UNKNOWN"])

    def test_explicit_null_reaper_drops_it_from_the_chain(self) -> None:
        findings = time_budget_ledger.evaluate(self.config(stale_cleanup_threshold_s=None))
        self.assertEqual(statuses(findings, "R3.chain"), ["PASS"])
        self.assertIn("no age-based reaper", messages(findings, "R3.chain"))

    def test_failure_outranks_unknown(self) -> None:
        config = self.config(redelivery_deadline_s=3000)
        del config["lease_ttl_s"]
        self.assertEqual(time_budget_ledger.overall(time_budget_ledger.evaluate(config)), "FAIL")


class CapacityLedger(unittest.TestCase):
    OK = {
        "db_max_connections": 200,
        "headroom": 0.7,
        "rollout_factor": 2,
        "services": [
            {"name": "api", "processes": 4, "max_connections_per_process": 10},
            {"name": "worker", "processes": 6, "max_connections_per_process": 5},
        ],
    }

    def test_ledger_within_headroom_passes(self) -> None:
        findings = capacity_ledger.evaluate(self.OK)
        self.assertEqual(capacity_ledger.overall(findings), "PASS")
        self.assertIn("140", messages(findings, "capacity"))

    def test_boundary_equality_passes(self) -> None:
        config = dict(self.OK, db_max_connections=200, headroom=0.7)
        self.assertEqual(statuses(capacity_ledger.evaluate(config), "capacity"), ["PASS"])

    def test_one_more_replica_overflows(self) -> None:
        config = copy.deepcopy(self.OK)
        config["services"][0]["processes"] = 5
        findings = capacity_ledger.evaluate(config)
        self.assertEqual(statuses(findings, "capacity"), ["FAIL"])
        self.assertIn("160", messages(findings, "capacity"))

    def test_missing_rollout_factor_is_unknown(self) -> None:
        config = {k: v for k, v in self.OK.items() if k != "rollout_factor"}
        self.assertEqual(capacity_ledger.overall(capacity_ledger.evaluate(config)), "UNKNOWN")

    def test_headroom_above_one_is_rejected(self) -> None:
        findings = capacity_ledger.evaluate(dict(self.OK, headroom=1.5))
        self.assertEqual(statuses(findings, "capacity"), ["FAIL"])


class CompactionThreshold(unittest.TestCase):
    BASE = {
        "compaction_fraction": 0.25,
        "compaction_floor": 32000,
        "protected_recent_output_budget": 12000,
    }

    def one(self, **model) -> list:
        return compaction_threshold.evaluate(dict(self.BASE, models=[dict(name="m", **model)]))

    def test_large_window_uses_the_fraction(self) -> None:
        findings = self.one(window=1000000, output_reserve=32000, pinned_lane_tokens=8000)
        self.assertEqual(statuses(findings, "model[m]"), ["PASS"])
        self.assertIn("threshold=250000", messages(findings, "model[m]"))

    def test_mid_window_uses_the_floor(self) -> None:
        findings = self.one(window=100000, output_reserve=8000, pinned_lane_tokens=4000)
        self.assertIn("threshold=32000", messages(findings, "model[m]"))

    def test_small_window_is_clamped_below_the_floor(self) -> None:
        findings = self.one(window=32000, output_reserve=4000, pinned_lane_tokens=2000)
        self.assertEqual(statuses(findings, "model[m]"), ["PASS"])
        self.assertIn("threshold=26000", messages(findings, "model[m]"))
        self.assertIn("clamped", messages(findings, "model[m]"))

    def test_protected_budget_at_or_above_threshold_fails(self) -> None:
        findings = self.one(window=16000, output_reserve=3000, pinned_lane_tokens=1000)
        self.assertEqual(statuses(findings, "model[m]"), ["FAIL"])
        self.assertIn("protected_recent_output_budget", messages(findings, "model[m]"))

    def test_no_room_left_after_reserves_fails(self) -> None:
        findings = self.one(window=8000, output_reserve=6000, pinned_lane_tokens=2000)
        self.assertEqual(statuses(findings, "model[m]"), ["FAIL"])

    def test_missing_window_is_unknown(self) -> None:
        findings = self.one(output_reserve=4000, pinned_lane_tokens=2000)
        self.assertEqual(statuses(findings, "model[m]"), ["UNKNOWN"])

    def test_no_models_is_unknown(self) -> None:
        self.assertEqual(compaction_threshold.overall(compaction_threshold.evaluate(dict(self.BASE))), "UNKNOWN")


class CommandLine(unittest.TestCase):
    def run_probe(self, probe, payload: str) -> int:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "config.json"
            path.write_text(payload, encoding="utf-8")
            return probe.main([str(path)])

    def test_exit_codes_distinguish_pass_fail_unknown(self) -> None:
        ok = json.dumps(TIME_OK)
        bad = json.dumps(dict(TIME_OK, redelivery_deadline_s=3000))
        self.assertEqual(self.run_probe(time_budget_ledger, ok), 0)
        self.assertEqual(self.run_probe(time_budget_ledger, bad), 1)
        self.assertEqual(self.run_probe(time_budget_ledger, "{}"), 2)

    def test_malformed_json_is_unknown(self) -> None:
        self.assertEqual(self.run_probe(capacity_ledger, "{not json"), 2)

    def test_missing_file_is_unknown(self) -> None:
        self.assertEqual(compaction_threshold.main(["/nonexistent/config.json"]), 2)


class ShippedExamples(unittest.TestCase):
    PROBES = {
        "time_budget_ledger": time_budget_ledger,
        "capacity_ledger": capacity_ledger,
        "compaction_threshold": compaction_threshold,
    }
    EXPECTED = {"pass": 0, "fail": 1, "unknown": 2}

    def test_every_example_behaves_as_its_name_says(self) -> None:
        examples = sorted(EXAMPLES.glob("*.json"))
        self.assertGreaterEqual(len(examples), 9)
        for path in examples:
            probe_name, outcome, _ = path.name.split(".", 2)
            with self.subTest(example=path.name):
                self.assertEqual(self.PROBES[probe_name].main([str(path)]), self.EXPECTED[outcome])

    def test_every_probe_ships_all_three_outcomes(self) -> None:
        names = {p.name.rsplit(".", 1)[0] for p in EXAMPLES.glob("*.json")}
        for probe in self.PROBES:
            for outcome in self.EXPECTED:
                self.assertIn(f"{probe}.{outcome}", names)


if __name__ == "__main__":
    unittest.main()
