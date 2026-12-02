"""Negative mutation checks for the local illustration."""
import unittest
from examples.assurance_claim_demo import run_probe
from examples.ticket_workflow import submit_ticket


class AssuranceClaimDemoTests(unittest.TestCase):
    def test_valid_fixture_remains_candidate(self):
        claim = run_probe()
        self.assertEqual(claim["status"], "PASS")
        self.assertEqual(claim["authority"], "candidate")
        self.assertFalse(claim["trusted"])
        self.assertTrue(all(claim["checks"].values()))
        self.assertTrue(claim["does_not_prove"])

    def test_detects_mutated_result(self):
        def incorrect_submit(db, **kwargs):
            if kwargs.get("lose_reply"):
                return "APPLIED"  # invalidly claims the reply was received
            return submit_ticket(db, **kwargs)
        claim = run_probe(incorrect_submit)
        self.assertEqual(claim["status"], "FAIL")
        self.assertFalse(claim["checks"]["response_lost_after_commit"])

    def test_detects_wrong_retry_claim(self):
        def incorrect_submit(db, **kwargs):
            outcome = submit_ticket(db, **kwargs)
            return "APPLIED" if outcome == "ALREADY_APPLIED" else outcome
        claim = run_probe(incorrect_submit)
        self.assertEqual(claim["status"], "FAIL")
        self.assertFalse(claim["checks"]["replay_idempotent"])


if __name__ == "__main__":
    unittest.main()
