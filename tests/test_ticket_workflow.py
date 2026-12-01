import unittest
from contextlib import closing
from dataclasses import dataclass

from examples.ticket_workflow import open_store, read_receipt, submit_ticket


@dataclass
class Request:
    actor: str = "operator"
    allowed_incidents: tuple = ("incident-7",)
    incident_id: str = "incident-7"
    request_id: str = "ticket-request-1"
    title: str = "Review delayed alerts"


class TicketWorkflowTests(unittest.TestCase):
    def test_reconcile_then_dedupe(self):
        with closing(open_store()) as db:
            request = vars(Request())
            self.assertEqual(submit_ticket(db, lose_reply=True, **request), "RESULT_UNKNOWN")
            self.assertEqual(read_receipt(db, request["request_id"]),
                             ("incident-7", "Review delayed alerts", "operator"))
            self.assertEqual(submit_ticket(db, **request), "ALREADY_APPLIED")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0], 1)

    def test_scope_and_request_conflict(self):
        with closing(open_store()) as db:
            request = vars(Request())
            self.assertEqual(submit_ticket(db, **(request | {"allowed_incidents": ()})), "DENIED")
            self.assertIsNone(read_receipt(db, request["request_id"]))
            self.assertEqual(submit_ticket(db, **request), "APPLIED")
            self.assertEqual(submit_ticket(db, **(request | {"title": "Other action"})), "CONFLICT")
            self.assertEqual(submit_ticket(db, **(request | {"allowed_incidents": ()})), "DENIED")
