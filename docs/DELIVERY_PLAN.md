# Prepared deployment and acceptance plan

## Discovery brief

The fictional customer is a 100-person B2B supplier. Marketing, sales, procurement and finance use disconnected systems. This assumption is invented for the project; no stakeholder interviews were conducted.

Discovery questions: Which source owns each field? What identifies a customer? Where do handoffs fail? How many requests are handled, and how long do people spend fixing them? What data can an LLM see? Who approves a change and who can stop the rollout?

## Small first release

Start with read-only reconciliation and a visible exception queue. Add an idempotent write adapter only after field ownership, identity mappings and rollback paths are signed off. Use ordinary rules for identity, money and approval decisions. Use an LLM for drafting or summarising only behind evidence checks and an accountable reviewer.

## Illustrative four-week plan

| Stage | Deliverable | Acceptance evidence | Owner in a real deployment |
|---|---|---|---|
| Discover | Field map, source ownership and baseline measures | Business owner confirms scope and exclusions | Customer lead + implementation lead |
| Prepare | Validated inputs and reconciliation report | Duplicates, missing owners and currency mismatches are visible | Data owner |
| Pilot | Small sandbox cohort, operator instructions and retry queue | Duplicate replay, stale update and outage tests pass | Engineer + operators |
| Launch decision | UAT log, measured benefits, handover and rollback | Named owner accepts residual risks | Business sponsor |

The dates are planning assumptions, not delivery promises or completed client milestones.

## UAT cases implemented in this project

- Replay the same event twice; no duplicate outbox item is created.
- Deliver an older source sequence; current state is preserved.
- Send a malformed email; quarantine it with a reason.
- Restart during a destination outage; recover pending updates once due.
- Require independent procurement approvers; deny requester self-approval.
- Hold an invoice with a different currency; do not silently convert it.
- Show unsupported AI answers as review candidates, including semantic contradictions with valid quotes.
- Reject an experiment with stale telemetry, a fault, an unsupported protocol or a second active run.

## Customer success and handover

In a real pilot, track completion rate, exception age, operator adoption, time spent per case, and rework. Present a short weekly update: what shipped, what is blocked, what the customer needs to decide and what changes next. Provide an owner, a recovery procedure, a known-limits list and a support escalation route.

Stop or roll back if source/destination reconciliation fails, required approvals can be bypassed, source identity is ambiguous, or reviewers cannot keep up. The current project demonstrates software checks; it has no customer sign-off or adoption evidence.
