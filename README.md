# Applied AI Delivery Lab

New: [Tender Evidence Lab](tender/) adds source-version checks, missing-evidence handling and simulated review/sign-off for fictional tender requirements. No live LLM or real certification is implied.

New: [Marketing Pipeline Lab](marketing/) adds a Python/dbt/DuckDB data pipeline with synthetic campaign snapshots, duplicate handling, late corrections, reconciliation and injected-failure verification.

Two runnable demonstrations of the work around an AI deployment: getting business data and workflows right, and building a reliable typed application around a simulated device.

**Independent portfolio project. All contacts, suppliers, reviewer labels, device events and images are synthetic.** No employer affiliation, customer deployment, physical lab, clinical validation or commercial savings is implied.

## Start here

| Demonstration | What runs | Evidence |
|---|---|---|
| [Enterprise workflows](enterprise/) | Python, SQL/SQLite, CRM event ingestion, retry outbox, purchase approvals, quality review and a commercial scenario | [Measured output](reports/enterprise.json), [recovery exercise](reports/recovery_stress.json), [offline dashboard](reports/index.html) |
| [Lab Device Ops](device/) | TypeScript, Node.js, React, GraphQL and SQLite; simulated heartbeats, experiment controls and a persistent audit trail | [Measured output](reports/device.json), [source](device/src/), [tests](device/tests/) |
| [Image exercise](enterprise/image_analysis.py) | Python connected components on synthetic bright blobs | [Threshold sensitivity](reports/image_analysis.json) |

## Reproduce

Python 3.11+; standard library only for the enterprise and image exercises:

```sh
python3 -m unittest discover -s enterprise/tests -v
python3 -m enterprise.run
python3 -m enterprise.stress
python3 -m enterprise.image_analysis
```

Open `reports/index.html` in a browser for the offline workflow report. It embeds the measured results and makes no network requests.

For the typed application, use Node.js 24+ (the native SQLite API is experimental in Node 24):

```sh
cd device
npm ci
npm test
npm run build
npm run evidence
npm start
```

Open http://127.0.0.1:4317. The UI calls the real local GraphQL endpoint. The server binds to localhost and controls a software simulator. It has no production authentication system and must not be exposed publicly.

## Questions this project investigates

- Can replayed or out-of-order source events create duplicate contacts, revert records or create duplicate deliveries?
- Can an outage be recovered without losing an accepted update? What needs manual intervention after retries are exhausted?
- Can a requester approve their own purchase or satisfy several approval roles? How do amount, currency and supplier risk affect routing?
- Does a cited quotation actually support an answer? The test retains three semantic contradictions that pass structural gates, rather than calling the gate a complete factuality check.
- Can stale device state, a fault, an unknown protocol version or competing commands start an experiment incorrectly?
- How sensitive is a simple image threshold to intensity? The image exercise counts bright components, not biological cells.

## Results and limits

The enterprise test suite has 34 checks. A separate ten-seed recovery exercise processes 5,400 synthetic inputs in total; each order recovers 400 accepted updates, retains 200 contact identities and avoids repeat delivery. The fixture mix and semantics are constructed, so this is not an enterprise throughput benchmark.

In 20 authored response fixtures, confidence-only acceptance has 12 false accepts; schema, quote and confidence gates reduce that to three. All three are semantic contradictions. No live model was run for this comparison, and the labels are synthetic expected outcomes rather than human expert annotations. [See the complete cases](reports/quality_cases.json).

The device application has its own tests, typed build and actual local HTTP/GraphQL checks. Its SQL store is SQLite. PostgreSQL portability, MQTT delivery, real hardware, cloud deployment, GMP compliance, multiple independent server processes and production identity management are outside this implementation.

The optional [Mistral HTTP adapter](enterprise/provider.py) uses an explicitly supplied account-available model and key. Its request contract is tested with a mock. It has **not** been benchmarked against a live Mistral model; the normal reproduction commands spend no model credits. Never commit `.env` files or keys.

## Delivery documents

- [Discovery, rollout and acceptance plan](docs/DELIVERY_PLAN.md)
- [Commercial assumptions and decision note](docs/DECISION_NOTE.md)
- [Architecture and recovery](docs/ARCHITECTURE.md)

These are prepared project artefacts, not records of a client workshop or realised customer return on investment.

## Technical references

[Mistral Chat API](https://docs.mistral.ai/api/endpoint/chat), [GraphQL execution](https://www.graphql-js.org/api-v16/graphql/), [Node SQLite](https://nodejs.org/api/sqlite.html), [Python SQLite](https://docs.python.org/3/library/sqlite3.html).
