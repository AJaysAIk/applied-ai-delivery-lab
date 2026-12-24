import json
import tempfile
import unittest
from copy import deepcopy
from datetime import date
from pathlib import Path
from enterprise.fixtures import crm_events
from enterprise.workflows import Conflict, DeliveryStore, account_action, minor_units, reconcile_invoice


class CRMTests(unittest.TestCase):
    def setUp(self): self.store = DeliveryStore()
    def tearDown(self): self.store.close()
    def event(self): return deepcopy(crm_events()[0])

    def test_cross_system_identity_matches_email_not_company(self):
        for e in crm_events()[:3]: self.store.ingest(e)
        self.assertEqual(len(self.store.snapshot()["customers"]), 2)
        self.assertEqual([r["customer_id"] for r in self.store.snapshot()["identities"]], [1, 1, 2])

    def test_duplicate_event_does_not_enqueue_twice(self):
        first = self.store.ingest(self.event()); replay = self.store.ingest(self.event())
        self.assertEqual(replay, {"state": "replay", "original": first})
        self.assertEqual(len(self.store.snapshot()["outbox"]), 1)

    def test_changed_event_cannot_reuse_id(self):
        e = self.event(); self.store.ingest(e); e["company"] = "Different"
        with self.assertRaises(Conflict): self.store.ingest(e)

    def test_out_of_order_event_does_not_revert_sequence(self):
        e = self.event(); e["sequence"] = 9; self.store.ingest(e)
        e["event_id"] = "later-arrival"; e["sequence"] = 2
        self.assertEqual(self.store.ingest(e)["state"], "stale")
        self.assertEqual(self.store.snapshot()["identities"][0]["sequence"], 9)

    def test_invalid_data_is_quarantined_with_no_destination_write(self):
        e = self.event(); e["email"] = "broken"
        self.assertEqual(self.store.ingest(e)["state"], "quarantined")
        self.assertEqual(len(self.store.snapshot()["outbox"]), 0)

    def test_source_identity_change_rolls_back_tentative_contact(self):
        e = self.event(); self.store.ingest(e); e["email"] = "changed@example.test"; e["sequence"] = 2; e["event_id"] = "changed"
        with self.assertRaises(Conflict): self.store.ingest(e)
        self.assertEqual(len(self.store.snapshot()["customers"]), 1)

    def test_bool_sequence_is_not_accepted_as_one(self):
        e = self.event(); e["sequence"] = True
        self.assertEqual(self.store.ingest(e)["reason"], "invalid_sequence")

    def test_outage_backoff_and_restart_recovery(self):
        with tempfile.TemporaryDirectory() as temp:
            path = str(Path(temp) / "state.sqlite")
            first = DeliveryStore(path); first.ingest(self.event()); first.deliver(0, fail=True); first.close()
            second = DeliveryStore(path)
            self.assertEqual(second.deliver(1)["delivered"], 0)
            self.assertEqual(second.deliver(2)["delivered"], 1)
            self.assertEqual(second.deliver(10)["delivered"], 0)
            self.assertEqual(len(second.snapshot()["destination"]), 1); second.close()

    def test_dead_letter_requires_explicit_requeue(self):
        self.store.ingest(self.event())
        for tick in (0, 2, 6): self.store.deliver(tick, fail=True)
        self.assertEqual(self.store.snapshot()["outbox"][0]["state"], "dead")
        self.assertEqual(self.store.deliver(100)["delivered"], 0)
        self.store.requeue("e1"); self.assertEqual(self.store.deliver(100)["delivered"], 1)

    def test_missing_event_id_rejected(self):
        with self.assertRaises(ValueError): self.store.ingest({})


class PurchaseTests(unittest.TestCase):
    def setUp(self):
        self.store = DeliveryStore(); self.request = dict(request_id="P",requester="requester",supplier="Synthetic",amount="12500.00",currency="GBP",risk="high")
    def tearDown(self): self.store.close()

    def test_high_value_high_risk_requires_four_roles(self):
        p = self.store.submit_purchase(self.request)
        self.assertEqual(p["required"], ["manager", "finance", "executive", "legal"])
        for role in p["required"]: result = self.store.approve("P", role, role)
        self.assertEqual(result["state"], "approved")

    def test_requester_cannot_approve(self):
        self.store.submit_purchase(self.request)
        with self.assertRaises(ValueError): self.store.approve("P", "manager", "requester")

    def test_same_actor_cannot_satisfy_all_roles(self):
        self.store.submit_purchase(self.request); self.store.approve("P", "manager", "same")
        with self.assertRaises(ValueError): self.store.approve("P", "finance", "same")

    def test_repeated_approval_creates_no_duplicate_audit(self):
        self.store.submit_purchase(self.request); self.store.approve("P", "manager", "m"); self.store.approve("P", "manager", "m")
        self.assertEqual(len(self.store.snapshot()["audit"]), 2)

    def test_unknown_role_cannot_approve(self):
        self.store.submit_purchase(self.request)
        with self.assertRaises(ValueError): self.store.approve("P", "admin", "admin")

    def test_purchase_replay_and_changed_terms(self):
        self.assertEqual(self.store.submit_purchase(self.request), self.store.submit_purchase(self.request))
        self.request["amount"] = "1.00"
        with self.assertRaises(Conflict): self.store.submit_purchase(self.request)

    def test_boundary_amount_includes_finance(self):
        self.request.update(amount="1000.00", risk="low")
        self.assertEqual(self.store.submit_purchase(self.request)["required"], ["manager", "finance"])

    def test_unknown_currency_is_not_silently_converted(self):
        self.request["currency"] = "XXX"
        with self.assertRaises(ValueError): self.store.submit_purchase(self.request)


class CommercialTests(unittest.TestCase):
    def test_money_does_not_round(self):
        self.assertEqual(minor_units("19.99"), 1999)
        for value in ("1.001", "-1", "NaN", "Infinity", "garbage"):
            with self.subTest(value=value), self.assertRaises(ValueError): minor_units(value)

    def test_invoice_variance_is_exact_and_not_claimed_as_saving(self):
        result = reconcile_invoice(dict(currency="GBP",committed_units=10,unit_price="50.00"),dict(currency="GBP",amount="650.00"),12)
        self.assertEqual(result, dict(state="review",expected_minor=60000,actual_minor=65000,variance_minor=5000))

    def test_mixed_currency_is_held(self):
        self.assertEqual(reconcile_invoice(dict(currency="GBP"),dict(currency="USD"),1)["state"], "held")

    def test_account_signals_use_reproducible_date(self):
        today = date(2026,12,23)
        self.assertEqual(account_action(dict(renewal="2027-01-01",previous_usage=100,current_usage=20),today),"retention_review")
        self.assertEqual(account_action(dict(renewal="2027-09-01",previous_usage=100,current_usage=160),today),"expansion_review")
        self.assertEqual(account_action(dict(renewal="2027-09-01",previous_usage=0,current_usage=0),today),"monitor")


if __name__ == "__main__": unittest.main()
