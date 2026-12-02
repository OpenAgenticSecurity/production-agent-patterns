"""Local SQLite fault-injection illustration, NOT an external-runtime conformance probe.

Run: python3 -m examples.assurance_claim_demo
The claim follows the candidate OAS assurance-claim.v1 envelope as an optional
example. It neither installs an authoritative verifier nor verifies deployment.
"""
import json
import sys
from contextlib import closing
from .ticket_workflow import open_store, read_receipt, submit_ticket


def run_probe(submit=submit_ticket):
    checks = {}
    with closing(open_store()) as db:
        request = dict(
            actor="operator", incident_id="incident-7",
            request_id="ticket-request-1", title="Review delayed alerts",
        )
        checks["unauthorized_denied"] = (
            submit(db, allowed_incidents=(), **request) == "DENIED"
        )
        scope = {"allowed_incidents": ("incident-7",)}
        checks["response_lost_after_commit"] = (
            submit(db, lose_reply=True, **scope, **request) == "RESULT_UNKNOWN"
        )
        receipt = read_receipt(db, request["request_id"])
        checks["remote_state_readback_simulated"] = (
            receipt == (request["incident_id"], request["title"], request["actor"])
        )
        checks["replay_idempotent"] = (
            submit(db, **scope, **request) == "ALREADY_APPLIED"
            and db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] == 1
        )
        checks["changed_payload_conflict"] = (
            submit(db, **scope, **{**request, "title": "Different payload"}) == "CONFLICT"
            and db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] == 1
        )
    passed = all(checks.values())
    claim = {
        "schema_version": "openagenticsecurity.assurance.claim.v1",
        "subject": {
            "id": "ticket-workflow-sqlite-fixture",
            "revision": "unbound-local-fixture",
            "environment": "in-memory-sqlite",
        },
        "assertion": {
            "id": "PAT-06-04-fixture",
            "description": "Single-threaded simulated write reconciles lost reply and prevents duplicate row",
        },
        "status": "PASS" if passed else "FAIL",
        "authority": "candidate",
        "trusted": False,
        "observer": {"id": "local-fixture-probe", "method": "sqlite-readback"},
        "evidence": [{"locator": "in-memory-sqlite-fixture", "kind": "simulated-state"}],
        "does_not_prove": [
            "Production intent journaling, remote idempotency enforcement, actual independent observer, concurrency, crash recovery or revision provenance"
        ],
        "checks": checks,
    }
    return claim


def main():
    claim = run_probe()
    # checks is local extension; project into the shared transport envelope.
    reported = {k: v for k, v in claim.items() if k != "checks"}
    print(json.dumps({"claim": reported, "checks": claim["checks"]}, indent=2))
    return 0 if claim["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
