# Tender Evidence Lab

An offline prototype for finding approved evidence, exposing missing tender requirements and recording independent review. It supports evidence preparation, not a decision about safety compliance or a finished bid.

Every document, policy, certificate, requirement, person and date is fictional. There is no Simon Safety or FireRite affiliation and no private company data.

## Run

From the repository root, with Python 3.11 or later and no extra packages:

```sh
python -m unittest tender.test_workflow -v
python -m tender.run
```

Open [the report](evidence/index.html) locally, or inspect [saved results](evidence/verification.json). Twenty-three regression tests cover expiry, access filtering, unsupported quotes, source revisions, review separation, duplicate requirements, missing mandatory items and blocked exports. Partial exports must be explicitly requested and are labelled with the omitted mandatory requirements.

The example contains three structured requirements. Two have evidence; the third requires a certificate that has expired. The workflow refuses a complete export. A subsequent document revision invalidates an earlier approval. Weighted evidence coverage is 70/100; it is not an evaluator score, a prediction of success or a quality judgement.

## What is implemented

- Local lexical TF/IDF ranking, constrained by topic, approved state, simulated access group and expiry through the tender deadline.
- Versioned source quotes and a requirement matrix. A changed or withdrawn source needs new review.
- Separate simulated author/reviewer roles, explicit approval and an in-memory audit trail.
- Missing-evidence and deadline failures, with a self-contained HTML report.

Requirements are supplied as structured fixtures, not extracted from arbitrary PDFs. Output consists of evidence snippets, not language-model-written prose. There is no embedding service, live LLM, Microsoft tenant integration, real user authentication, durable audit database or automatic submission. Exact quote checks do not establish truth, legal entitlement, certification or full relevance. The reviewer must validate those separately.

## Route to an actual pilot

Start with one tender and approved documents, agree the evidence owner and classification, then baseline manual preparation time. Have the bid owner validate extracted requirements and current certificates. Evaluate missing mandatory items, wrong citations and unsupported claims before enabling drafting. Keep pricing, safety statements, external communications and submission under named human control.

For deployment, connect an approved document store through proper identity/access controls, use agreed hosting and retention rules, persist approvals and source versions, and test with staff. Provide plain-language guidance, keyboard and screen-reader checks, and Welsh/English content review where required. Those are pilot tasks, not completed results of this demo.
