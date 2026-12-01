"""Illustration of PAT-10-01 and PAT-06-04. Not a probe and not a checklist item.

`actor` and `allowed_incidents` stand in for values the server already knows.
The model does not supply them. `lose_reply` drops the caller's result after
the row commits, so the next step is an independent read. The same request key
returns the stored row, or CONFLICT when the payload differs.

This file does not record an intent before the write, and it does not talk to
a network. A production adapter for these patterns still has to do both.
tests/test_ticket_workflow.py locks the outcomes of this path.
"""

import sqlite3
from contextlib import closing


def open_store():
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE tickets (
        request_id TEXT PRIMARY KEY, incident_id TEXT NOT NULL,
        title TEXT NOT NULL, actor TEXT NOT NULL
    )""")
    return db


def read_receipt(db, request_id):
    return db.execute(
        "SELECT incident_id, title, actor FROM tickets WHERE request_id = ?",
        (request_id,),
    ).fetchone()


def submit_ticket(db, *, actor, allowed_incidents, incident_id, request_id, title,
                  lose_reply=False):
    """Actor and allowed_incidents represent server-side inputs, not tool arguments."""
    if incident_id not in allowed_incidents:
        return "DENIED"
    with db:
        inserted = db.execute(
            """INSERT INTO tickets VALUES (?, ?, ?, ?)
               ON CONFLICT(request_id) DO NOTHING""",
            (request_id, incident_id, title, actor),
        ).rowcount
        if not inserted:
            return ("ALREADY_APPLIED" if read_receipt(db, request_id) == (incident_id, title, actor)
                    else "CONFLICT")
    return "RESULT_UNKNOWN" if lose_reply else "APPLIED"


def run_demo():
    with closing(open_store()) as db:
        request = dict(actor="operator", incident_id="incident-7",
                       request_id="ticket-request-1", title="Review delayed alerts")
        print("Unauthorized:", submit_ticket(db, allowed_incidents=(), **request))
        scope = {"allowed_incidents": ("incident-7",)}
        print("Lost reply:", submit_ticket(db, lose_reply=True, **scope, **request))
        receipt = read_receipt(db, request["request_id"])
        print("Independent read:", "FOUND" if receipt else "RESULT_UNKNOWN")
        print("Same request again:", submit_ticket(db, **scope, **request))
        print("Tickets written:", db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0])


if __name__ == "__main__":
    run_demo()
