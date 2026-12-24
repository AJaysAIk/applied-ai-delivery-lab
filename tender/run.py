"""Generate a reproducible readiness report without sending bids or calling an LLM."""
from dataclasses import replace
import html
import json
from pathlib import Path
from tender.workflow import example


def main():
    w,reqs=example();today='2027-01-15'
    drafts=tuple(w.draft(r,'bid-author','bids',today) for r in reqs)
    approved=tuple(w.approve(d,'bid-reviewer',today) if d.status=='review_required' else d for d in drafts)
    try:
        w.export(approved,today,requirements=tuple(reqs));full_export_blocked=False
    except ValueError:
        full_export_blocked=True
    partial=w.export(approved[:2],today,requirements=tuple(reqs),allow_partial=True)
    w.put(replace(w.documents['quality'],version=2,text='Revised fictional quality policy.'))
    try:
        w.export(approved[:2],today,requirements=tuple(reqs),allow_partial=True);stale_export_blocked=False
    except ValueError:
        stale_export_blocked=True
    report={'setting':'Fictional tender evidence; local lexical retrieval and simulated review roles',
            'requirements':3,'evidence_available':2,'mandatory_gaps':['Q3'],
            'covered_weight':70,'total_weight':100,
            'coverage_is_not_evaluator_score':True,
            'missing_certificate_blocks_complete_pack':full_export_blocked,
            'source_change_invalidates_prior_approval':stale_export_blocked,
            'partial_pack':partial,'audit':w.audit,
            'limits':['No live LLM or embeddings','No real certificates or safety claims',
                      'Roles are simulated, not production authentication',
                      'Structured requirements are authored, not extracted from arbitrary tender PDFs',
                      'No tender submission or actual win-rate/time-saving claim']}
    assert full_export_blocked and stale_export_blocked
    out=Path(__file__).parent/'evidence';out.mkdir(exist_ok=True)
    (out/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    items=''.join('<tr><td>'+html.escape(d.requirement.key)+'</td><td>'+html.escape(d.requirement.question)+'</td><td>'+html.escape(d.status)+'</td><td>'+html.escape(d.source_key or 'No current evidence')+'</td></tr>' for d in approved)
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Tender Evidence Lab</title><style>body{font:18px system-ui;max-width:1000px;margin:40px auto;padding:20px;color:#18354a}table{border-collapse:collapse;width:100%}td,th{border:1px solid #aac;padding:12px;text-align:left}.notice{background:#fff0d3;padding:18px}pre{white-space:pre-wrap;overflow-wrap:anywhere}button{font:inherit;padding:10px}</style><h1>Tender Evidence Lab</h1><p class="notice">Fictional portfolio demonstration. Not for submission. No live AI model or real certificate is used.</p><p>Two requirements have current evidence; one mandatory certificate requirement remains blocked. The 70% evidence coverage is not a bid score.</p><table><caption>Requirement review status</caption><thead><tr><th>Requirement</th><th>Question</th><th>Review state</th><th>Evidence</th></tr></thead><tbody>'''+items+'''</tbody></table><h2>Release decision</h2><p>The full pack is blocked. Updating a source also invalidates the earlier approval. A reviewer must reassess the new version.</p><details><summary>Inspect reproducible results and audit trail</summary><pre>'''+html.escape(json.dumps(report,indent=2))+'''</pre></details></html>'''
    (out/'index.html').write_text(page)
    print(json.dumps({k:v for k,v in report.items() if k not in ['partial_pack','audit']},indent=2))


if __name__=='__main__': main()
