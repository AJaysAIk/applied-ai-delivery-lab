"""Business rules stay deterministic; ambiguous records go to a review queue."""
from __future__ import annotations

import json
import sqlite3
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any


class Conflict(ValueError):
    pass


def minor_units(value: str) -> int:
    """Reject hidden rounding and invalid values; never use binary floats for money."""
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError):
        raise ValueError("Invalid monetary amount") from None
    if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Amount must be finite, non-negative and have at most two decimals")
    return int(amount * 100)


class DeliveryStore:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS customers(
          id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, company TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS identities(
          source TEXT, source_id TEXT, customer_id INTEGER REFERENCES customers(id), sequence INTEGER,
          PRIMARY KEY(source,source_id));
        CREATE TABLE IF NOT EXISTS receipts(event_id TEXT PRIMARY KEY, payload TEXT, outcome TEXT);
        CREATE TABLE IF NOT EXISTS review_queue(event_id TEXT PRIMARY KEY, reason TEXT, payload TEXT);
        CREATE TABLE IF NOT EXISTS outbox(
          id INTEGER PRIMARY KEY, event_id TEXT UNIQUE, customer_id INTEGER,
          state TEXT DEFAULT 'pending', attempts INTEGER DEFAULT 0, next_tick INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS destination(event_id TEXT PRIMARY KEY, customer_id INTEGER);
        CREATE TABLE IF NOT EXISTS procurement(
          request_id TEXT PRIMARY KEY, payload TEXT, required TEXT, approvals TEXT, state TEXT);
        CREATE TABLE IF NOT EXISTS audit(
          id INTEGER PRIMARY KEY, request_id TEXT, action TEXT, actor TEXT, detail TEXT);
        """)

    def close(self):
        self.db.close()

    def ingest(self, event: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(event.get("event_id"), str) or not event["event_id"].strip():
            raise ValueError("event_id is required")
        body = json.dumps(event, sort_keys=True, separators=(",", ":"))
        with self.db:
            receipt = self.db.execute("SELECT * FROM receipts WHERE event_id=?", (event["event_id"],)).fetchone()
            if receipt:
                if receipt["payload"] != body:
                    raise Conflict("Event ID reused with a different payload")
                return {"state": "replay", "original": json.loads(receipt["outcome"])}
            reason = self._reason(event)
            if reason:
                result = {"state": "quarantined", "reason": reason}
                self.db.execute("INSERT INTO review_queue VALUES(?,?,?)", (event["event_id"], reason, body))
            else:
                email = event["email"].strip().lower()
                identity = self.db.execute("SELECT * FROM identities WHERE source=? AND source_id=?",
                                           (event["source"], event["source_id"])).fetchone()
                if identity and event["sequence"] <= identity["sequence"]:
                    result = {"state": "stale", "customer_id": identity["customer_id"]}
                else:
                    existing = self.db.execute("SELECT id FROM customers WHERE email=?", (email,)).fetchone()
                    if not existing:
                        cur = self.db.execute("INSERT INTO customers(email,company) VALUES(?,?)", (email, event["company"].strip()))
                        customer_id = cur.lastrowid
                    else:
                        customer_id = existing["id"]
                    if identity and identity["customer_id"] != customer_id:
                        # An email identity change needs a person to decide; undo any tentative insert.
                        raise Conflict("Source identity points at another customer; reconcile manually")
                    self.db.execute("INSERT INTO identities VALUES(?,?,?,?) ON CONFLICT(source,source_id) DO UPDATE SET sequence=excluded.sequence",
                                    (event["source"], event["source_id"], customer_id, event["sequence"]))
                    self.db.execute("INSERT INTO outbox(event_id,customer_id) VALUES(?,?)", (event["event_id"], customer_id))
                    result = {"state": "accepted", "customer_id": customer_id}
            self.db.execute("INSERT INTO receipts VALUES(?,?,?)", (event["event_id"], body, json.dumps(result)))
            return result

    @staticmethod
    def _reason(event):
        for key in ("source", "source_id", "company", "email"):
            if not isinstance(event.get(key), str) or not event[key].strip():
                return f"missing_{key}"
        email = event["email"].strip()
        if email.count("@") != 1 or " " in email or not all(email.split("@")):
            return "invalid_email"
        if isinstance(event.get("sequence"), bool) or not isinstance(event.get("sequence"), int) or event["sequence"] < 1:
            return "invalid_sequence"
        return None

    def deliver(self, tick: int, fail: bool = False) -> dict[str, int]:
        """Destination is a local adapter, not an actual Salesforce/Workato connection."""
        delivered = failed = 0
        rows = self.db.execute("SELECT * FROM outbox WHERE state='pending' AND next_tick<=? ORDER BY id", (tick,)).fetchall()
        with self.db:
            for row in rows:
                attempt = row["attempts"] + 1
                if fail:
                    state = "dead" if attempt >= 3 else "pending"
                    self.db.execute("UPDATE outbox SET state=?,attempts=?,next_tick=? WHERE id=?",
                                    (state, attempt, tick + 2**attempt, row["id"]))
                    failed += 1
                elif row["state"] != "dead":
                    self.db.execute("INSERT OR IGNORE INTO destination VALUES(?,?)", (row["event_id"], row["customer_id"]))
                    self.db.execute("UPDATE outbox SET state='done',attempts=? WHERE id=?", (attempt, row["id"]))
                    delivered += 1
        return {"delivered": delivered, "failed": failed}

    def requeue(self, event_id: str):
        with self.db:
            result = self.db.execute("UPDATE outbox SET state='pending',attempts=0,next_tick=0 WHERE event_id=? AND state='dead'", (event_id,))
            if result.rowcount != 1:
                raise ValueError("Only dead-letter events can be manually requeued")

    def submit_purchase(self, request: dict[str, Any]):
        required_keys = ("request_id", "requester", "supplier", "amount", "currency", "risk")
        if any(not isinstance(request.get(k), str) or not request[k].strip() for k in required_keys):
            raise ValueError("Missing purchase field")
        if request["currency"] not in ("GBP", "USD") or request["risk"] not in ("low", "high"):
            raise ValueError("Unsupported currency or risk")
        amount = minor_units(request["amount"])
        # Illustrative thresholds are per currency; no currency conversion is performed.
        required = ["manager"]
        if amount >= 100_000:
            required.append("finance")
        if amount >= 1_000_000:
            required.append("executive")
        if request["risk"] == "high":
            required.append("legal")
        body = json.dumps(request, sort_keys=True)
        with self.db:
            old = self.db.execute("SELECT payload FROM procurement WHERE request_id=?", (request["request_id"],)).fetchone()
            if old:
                if old["payload"] != body:
                    raise Conflict("Purchase ID reused with different terms")
                return self.purchase(request["request_id"])
            self.db.execute("INSERT INTO procurement VALUES(?,?,?,?,?)", (request["request_id"], body, json.dumps(required), "{}", "pending"))
            self.db.execute("INSERT INTO audit(request_id,action,actor,detail) VALUES(?,?,?,?)",
                            (request["request_id"], "submitted", request["requester"], json.dumps(required)))
        return self.purchase(request["request_id"])

    def approve(self, request_id: str, role: str, actor: str):
        """Roles are simulated inputs. This is not a production authentication boundary."""
        if not actor or not actor.strip():
            raise ValueError("Approver required")
        with self.db:
            row = self.db.execute("SELECT * FROM procurement WHERE request_id=?", (request_id,)).fetchone()
            if not row:
                raise ValueError("Purchase not found")
            request, required, approvals = json.loads(row["payload"]), json.loads(row["required"]), json.loads(row["approvals"])
            if actor == request["requester"] or role not in required:
                raise ValueError("Independent authorised approval required")
            if role in approvals:
                if approvals[role] != actor:
                    raise Conflict("Role already approved by another actor")
                return self.purchase(request_id)
            # One independent actor cannot satisfy several approval roles.
            if actor in approvals.values():
                raise ValueError("Separate approvers required for separate roles")
            approvals[role] = actor
            state = "approved" if all(r in approvals for r in required) else "pending"
            self.db.execute("UPDATE procurement SET approvals=?,state=? WHERE request_id=?", (json.dumps(approvals), state, request_id))
            self.db.execute("INSERT INTO audit(request_id,action,actor,detail) VALUES(?,?,?,?)", (request_id, "approved_role", actor, role))
        return self.purchase(request_id)

    def purchase(self, request_id):
        row = self.db.execute("SELECT * FROM procurement WHERE request_id=?", (request_id,)).fetchone()
        if not row:
            raise ValueError("Purchase not found")
        return {"request_id": request_id, "required": json.loads(row["required"]), "approvals": json.loads(row["approvals"]), "state": row["state"]}

    def snapshot(self):
        return {name: [dict(r) for r in self.db.execute(f"SELECT * FROM {name} ORDER BY 1")]
                for name in ("customers", "identities", "receipts", "review_queue", "outbox", "destination", "procurement", "audit")}


def account_action(account: dict, today: date) -> str:
    if account["previous_usage"] < 0 or account["current_usage"] < 0:
        raise ValueError("Usage cannot be negative")
    days = (date.fromisoformat(account["renewal"]) - today).days
    previous = account["previous_usage"]
    if 0 <= days <= 60 and previous > 0 and account["current_usage"] / previous < 0.5:
        return "retention_review"
    if account["current_usage"] >= 1.5 * max(previous, 1) and account["current_usage"] >= 20:
        return "expansion_review"
    return "monitor"


def reconcile_invoice(contract: dict, invoice: dict, units: int) -> dict:
    if contract["currency"] != invoice["currency"]:
        return {"state": "held", "reason": "currency_mismatch"}
    if not isinstance(units, int) or isinstance(units, bool) or units < 0:
        raise ValueError("Invalid usage units")
    expected = max(units, contract["committed_units"]) * minor_units(contract["unit_price"])
    actual = minor_units(invoice["amount"])
    return {"state": "matched" if actual == expected else "review", "expected_minor": expected, "actual_minor": actual, "variance_minor": actual - expected}
