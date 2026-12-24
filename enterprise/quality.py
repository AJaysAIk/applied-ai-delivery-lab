"""Grounded-response quality gate and transparent reviewer assignment."""
from __future__ import annotations
from collections import Counter
from typing import Any


def validate_answer(answer: dict[str, Any], evidence: dict[str, str], threshold: float = 0.75):
    if not isinstance(answer, dict) or set(answer) != {"answer", "citations", "confidence"}:
        return {"accepted": False, "reason": "schema"}
    if not isinstance(answer["answer"], str) or not answer["answer"].strip():
        return {"accepted": False, "reason": "empty"}
    citations, confidence = answer["citations"], answer["confidence"]
    if not isinstance(confidence, (float, int)) or isinstance(confidence, bool) or not 0 <= confidence <= 1:
        return {"accepted": False, "reason": "schema"}
    if not isinstance(citations, list) or not citations:
        return {"accepted": False, "reason": "missing_evidence"}
    for citation in citations:
        if not isinstance(citation, dict) or set(citation) != {"source", "quote"}:
            return {"accepted": False, "reason": "schema"}
        source, quote = citation["source"], citation["quote"]
        if not isinstance(source, str) or not isinstance(quote, str) or not quote.strip():
            return {"accepted": False, "reason": "schema"}
        if source not in evidence or quote not in evidence[source]:
            return {"accepted": False, "reason": "unverifiable_quote"}
    if confidence < threshold:
        return {"accepted": False, "reason": "low_confidence"}
    # A verbatim citation is necessary, not sufficient: entailment still needs review.
    return {"accepted": True, "reason": "needs_semantic_review"}


def metrics(labels, predictions):
    if not labels or len(labels) != len(predictions):
        raise ValueError("Non-empty, paired labels required")
    tp = sum(a and b for a, b in zip(labels, predictions))
    fp = sum(not a and b for a, b in zip(labels, predictions))
    fn = sum(a and not b for a, b in zip(labels, predictions))
    tn = sum(not a and not b for a, b in zip(labels, predictions))
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    return {"n": len(labels), "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision, "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0,
            "accuracy": (tp + tn) / len(labels)}


def kappa(first, second):
    if not first or len(first) != len(second):
        raise ValueError("Paired reviewer labels required")
    n = len(first)
    observed = sum(a == b for a, b in zip(first, second)) / n
    a, b = Counter(first), Counter(second)
    expected = sum(a[k] * b[k] for k in a.keys() | b.keys()) / n**2
    return (observed - expected) / (1 - expected) if expected < 1 else None


def assign_reviews(tasks, reviewers):
    """No claim of real expert sourcing: inputs are fictional workload fixtures."""
    assigned, unassigned = [], []
    load = {r["id"]: r.get("load", 0) for r in reviewers}
    for task in sorted(tasks, key=lambda t: (-t["priority"], t["id"])):
        eligible = [r for r in reviewers if r["available"] and task["domain"] in r["domains"]
                    and load[r["id"]] < r["capacity"] and r["id"] != task.get("author")]
        if not eligible:
            unassigned.append(task["id"])
            continue
        reviewer = min(eligible, key=lambda r: (load[r["id"]] / r["capacity"], r["id"]))
        assigned.append({"task": task["id"], "reviewer": reviewer["id"]})
        load[reviewer["id"]] += 1
    return {"assigned": assigned, "unassigned": unassigned, "loads": load}
