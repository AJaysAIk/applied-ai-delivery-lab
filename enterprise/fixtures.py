"""All contacts, suppliers, labels and money in this fixture are invented."""
from copy import deepcopy


def crm_events():
    events = [
        dict(event_id="e1", source="marketing", source_id="m1", sequence=1, email="alex@example.test", company="Synthetic One"),
        dict(event_id="e2", source="crm", source_id="c9", sequence=1, email=" ALEX@example.test ", company="Synthetic One"),
        dict(event_id="e3", source="marketing", source_id="m2", sequence=1, email="bea@example.test", company="Synthetic One"),
        dict(event_id="e4", source="crm", source_id="c4", sequence=1, email="casey@example.test", company="Synthetic Two"),
        dict(event_id="e5", source="marketing", source_id="m1", sequence=3, email="alex@example.test", company="Synthetic One"),
        dict(event_id="e6", source="marketing", source_id="m1", sequence=2, email="alex@example.test", company="Synthetic One"),
        dict(event_id="e7", source="marketing", source_id="m3", sequence=1, email="not-an-email", company="Synthetic Three"),
        dict(event_id="e8", source="crm", source_id="c8", sequence=1, email="drew@example.test", company=""),
    ]
    return events + [deepcopy(events[0]), deepcopy(events[1])]


EVIDENCE = {"policy": "Purchases above GBP 1000 need Finance approval. High-risk suppliers also need Legal review.",
            "contract": "Synthetic One pays GBP 50 per active seat per month, with 10 committed seats."}


def quality_cases():
    valid = {"answer": "Finance approval is required above GBP 1000.", "citations": [{"source": "policy", "quote": "Purchases above GBP 1000 need Finance approval."}], "confidence": 0.9}
    result = []
    for i in range(5):
        result.append({"id": f"valid-{i}", "gold": True, "response": deepcopy(valid)})
    for i in range(3):
        response = deepcopy(valid); response["citations"] = []
        result.append({"id": f"missing-{i}", "gold": False, "response": response})
    for i in range(3):
        response = deepcopy(valid); response["citations"][0]["quote"] = "All purchases are automatically approved."
        result.append({"id": f"invented-{i}", "gold": False, "response": response})
    for i in range(3):
        response = deepcopy(valid); response["confidence"] = 0.3
        result.append({"id": f"uncertain-{i}", "gold": False, "response": response})
    for i in range(3):
        response = deepcopy(valid); response["unexpected"] = "not in schema"
        result.append({"id": f"schema-{i}", "gold": False, "response": response})
    for i in range(3):
        response = deepcopy(valid); response["answer"] = "Purchases above GBP 1000 do NOT need Finance approval."
        result.append({"id": f"semantic-contradiction-{i}", "gold": False, "response": response})
    return result
