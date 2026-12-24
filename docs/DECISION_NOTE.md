# Commercial decision note

## Recommendation

For the fictional scenario, pilot deterministic data checks and an exception queue before automating decisions. Preserve an independent approver and measure operator effort. The AI quality exercise shows why a quoted source is insufficient to approve an answer automatically.

## Options

1. **Keep the manual process.** Lowest implementation cost; retains known handoff and reconciliation effort. Baseline error rate and effort must be measured.
2. **Rules, SQL and a review queue.** Proposed first step. Predictable decisions and traceable exceptions. Requires field ownership and a person to resolve ambiguous records.
3. **AI-assisted drafting with review.** Useful when the content is unstructured. Adds model costs, latency, privacy review and evaluation needs. It should not decide monetary amounts, identity merges or approval authority in this design.

## Capacity illustration, not realised savings

Assume 1,000 cases per month and a loaded labour rate of GBP 25/hour. Removing 1, 3 or 5 minutes per case gives gross monthly capacity values of approximately GBP 417, GBP 1,250 or GBP 2,083. These are invented inputs, not observed time reductions, revenue or cash savings.

Implementation, integration licences, model usage, human review, maintenance and exception-handling costs must be deducted. Released time has value only if it can be redeployed. Before claiming payback, measure the baseline, pilot time and error rate, then obtain the customer's actual cost assumptions.

## Residual risks

Wrong source ownership; cross-system identity collisions; unobserved destination side effects; policy changes; misleading yet cited model outputs; missing expert capacity; low operator adoption. The simulation exercises selected cases, not their real-world frequency.

## Decision needed before rollout

Confirm the source-of-truth policy, permitted data, named business owner, acceptance thresholds, review capacity, rollback authority and an agreed pilot cohort. No commercial rollout or automated financial action is performed by this repository.
