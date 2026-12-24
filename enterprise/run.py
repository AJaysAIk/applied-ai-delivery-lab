"""Run from repository root: python3 -m enterprise.run"""
from __future__ import annotations
from datetime import date
import json
from pathlib import Path
from .fixtures import EVIDENCE, crm_events, quality_cases
from .quality import assign_reviews, kappa, metrics, validate_answer
from .workflows import DeliveryStore, account_action, reconcile_invoice


def run():
    store = DeliveryStore()
    events = crm_events()
    outcomes = [store.ingest(event) for event in events]
    outage = store.deliver(0, fail=True)
    before_retry = store.deliver(1)
    recovery = store.deliver(2)
    replay = store.deliver(100)
    purchase = {"request_id": "P-SYN-1", "requester": "requester", "supplier": "Synthetic Supplier", "amount": "12500.00", "currency": "GBP", "risk": "high"}
    store.submit_purchase(purchase)
    for role in ("manager", "finance", "executive", "legal"):
        store.approve(purchase["request_id"], role, f"synthetic-{role}")
    cases = quality_cases()
    labels = [row["gold"] for row in cases]
    guarded = [validate_answer(row["response"], EVIDENCE)["accepted"] for row in cases]
    confidence_only = [row["response"].get("confidence", 0) >= 0.75 for row in cases]
    reviewer_b = list(labels); reviewer_b[2] = False; reviewer_b[-1] = True
    assignments = assign_reviews(
        [{"id": "review-A", "domain": "finance", "priority": 3, "author": "r1"},
         {"id": "review-B", "domain": "finance", "priority": 2},
         {"id": "review-C", "domain": "legal", "priority": 1}],
        [{"id": "r1", "domains": ["finance"], "available": True, "capacity": 2},
         {"id": "r2", "domains": ["finance"], "available": True, "capacity": 1}])
    snapshot = store.snapshot()
    report = {
        "setting": "Independent local portfolio simulation; all records and reviewer labels are synthetic",
        "crm": {"input_events_including_replays": len(events), "outcomes": outcomes,
                "canonical_contacts": len(snapshot["customers"]), "quarantined": len(snapshot["review_queue"]),
                "outage": outage, "before_retry_due": before_retry, "recovery": recovery, "second_delivery": replay,
                "destination_records": len(snapshot["destination"])},
        "procurement": store.purchase("P-SYN-1"),
        "quality": {"cases": len(cases), "confidence_only": metrics(labels, confidence_only), "schema_quote_confidence_gate": metrics(labels, guarded),
                    "remaining_false_accepts": [row["id"] for row, ok in zip(cases, guarded) if ok and not row["gold"]],
                    "synthetic_reviewer_kappa": kappa(labels, reviewer_b),
                    "limitation": "Verbatim quotation does not establish semantic support. Contradictions still pass and require review.",
                    "assignments": assignments, "live_model_calls": 0},
        "commercial": {"at_risk_account": account_action({"renewal": "2027-01-15", "previous_usage": 100, "current_usage": 25}, date(2026, 12, 23)),
                       "invoice": reconcile_invoice({"currency": "GBP", "committed_units": 10, "unit_price": "50.00"}, {"currency": "GBP", "amount": "650.00"}, 12),
                       "assumptions_not_savings": {"monthly_cases": 1000, "minutes_removed_per_case": [1, 3, 5], "hourly_cost_GBP": 25,
                                                  "gross_capacity_value_GBP": [round(1000 * m / 60 * 25, 2) for m in (1, 3, 5)]}},
        "limitations": ["No live Salesforce, HubSpot, NetSuite, Workato or customer systems",
                        "Procurement roles are simulated, not authenticated users", "No production cost, revenue or adoption measurement",
                        "Mistral adapter is contract-tested with mocked HTTP only", "Fixture mix is constructed, not a representative model benchmark"]}
    store.close()
    root = Path(__file__).resolve().parents[1]
    target = root / "reports"; target.mkdir(exist_ok=True)
    (target / "enterprise.json").write_text(json.dumps(report, indent=2) + "\n")
    (target / "quality_cases.json").write_text(json.dumps(cases, indent=2) + "\n")
    (target / "enterprise_snapshot.json").write_text(json.dumps(snapshot, indent=2) + "\n")
    # No browser network access is required: the measured data is embedded safely.
    encoded = json.dumps(report).replace("<", "\\u003c")
    html = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Enterprise Delivery Lab</title>
<style>body{font:16px system-ui;margin:0;background:#edf2f8;color:#18354a}main{max-width:1050px;margin:auto;padding:32px}h1{font-size:36px}nav{display:flex;gap:10px;flex-wrap:wrap}button{padding:12px;border:1px solid #789;background:white;border-radius:6px;cursor:pointer}button[aria-pressed=true]{background:#18354a;color:white}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}.card{padding:20px;background:white;border-radius:10px;margin:20px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}.tag{background:#fff0bf;padding:10px;border-radius:5px}strong{font-size:24px}</style>
<main><h1>Enterprise Delivery Lab</h1><p class="tag">Independent simulation · synthetic contacts, suppliers and labels · no live business connectors</p><p>Replay failures, inspect decisions and check what the evidence actually supports.</p><nav aria-label="Scenarios"><button data-s="crm">CRM handoffs</button><button data-s="procurement">Approval workflow</button><button data-s="quality">AI quality review</button><button data-s="commercial">Commercial case</button></nav><section id="view" aria-live="polite"></section><p>Source outputs: enterprise.json · enterprise_snapshot.json · quality_cases.json</p></main><script>const data=REPORT;const view=document.querySelector('#view');function show(key){for(const b of document.querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.s===key));view.replaceChildren();const h=document.createElement('h2');h.textContent=key==='quality'?'Quality gates have limits':key;view.append(h);if(key==='quality'){const p=document.createElement('p');p.className='tag';p.textContent=data.quality.limitation;view.append(p)}const card=document.createElement('pre');card.className='card';card.textContent=JSON.stringify(data[key],null,2);view.append(card)}for(const b of document.querySelectorAll('button'))b.onclick=()=>show(b.dataset.s);show('crm');</script></html>'''.replace("REPORT", encoded)
    (target / "index.html").write_text(html)
    print(json.dumps({"crm": report["crm"], "quality": report["quality"]}, indent=2))
    return report


if __name__ == "__main__":
    run()
