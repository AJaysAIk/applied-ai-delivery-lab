# Architecture and recovery

## Enterprise data path

Source event → schema checks → receipt/replay check → source identity and email mapping → SQL transaction → outbox → local destination adapter.

Contact identity uses an exact normalised email, not a shared company name or email domain. Marketing and CRM source identifiers map to a canonical contact. If a source identifier changes to another contact, the transaction rolls back and calls for reconciliation. Reusing an event ID with different content is a conflict. An older sequence is recorded without overwriting current state.

The accepted record and outbox entry commit together. A local failed send increments attempts and schedules a later logical tick. After three failures, the event is dead-lettered; automatic processing stops until explicit requeue. Destination receipt IDs suppress repeated deliveries. The adapter is local SQL; a real external API would need its own idempotency guarantees and ambiguous-timeout handling.

## Purchase state

Submitted request → required approval roles → independent approvals → approved. The requester's own approval is blocked. A single person cannot satisfy several required roles. Changed request terms cannot reuse the original ID. Each action appends an audit row within the same transaction.

The demo trusts the supplied actor/role values; production authentication and role membership are not implemented. Thresholds are illustrative per-currency policies. The implementation does not aggregate split purchases or implement a purchase-order/payment system.

## Typed device path

Synthetic heartbeat → TypeScript validation → sequence/time checks → SQL state and receipt → GraphQL query → React display.

Start command → known version + fresh heartbeat + readiness + temperature + one-active-run checks → SQL run and audit record. A fault event marks the active run as faulted. The unique partial index is a second constraint behind application checks.

## Recovery procedure

1. Inspect failed or quarantined records; preserve the original payload and reason.
2. Fix invalid source records upstream. Do not silently merge conflicting identities.
3. Restore the destination adapter and process due outbox entries.
4. Requeue a dead-letter only after diagnosing the cause; verify the destination receipt before retrying an ambiguous send.
5. Reconcile source, canonical, outbox and destination counts with the saved report.

The tests cover a process restart with pending delivery and a separate device-state restart. They do not establish cloud disaster recovery, zero loss under arbitrary failure or multi-region behaviour.
