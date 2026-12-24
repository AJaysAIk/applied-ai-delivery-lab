# Lab Device Ops

A local TypeScript/Node.js/React/GraphQL application for a **simulated** lab device. It demonstrates full-stack integration and data integrity. It does not operate real equipment or produce clinical or biological findings.

See [root setup](../README.md). `npm run build` type-checks the backend, UI and tests and builds the React UI. `npm test` exercises state, SQL persistence, GraphQL and the actual localhost HTTP server. `npm run evidence` writes a fixed scenario to `../reports/device.json`.

## Example operation

With `npm start` running, the UI lists a device with a current synthetic heartbeat. Start a simulated run against protocol `growth-v1`. A second run on that device is blocked. On restart, the SQL database retains the run and audit history. Use a fresh temporary `LAB_DB` path to start another disposable demonstration; the app deliberately does not erase previous runs.

The fixed evidence scenario also sends duplicate, stale and fault events. The fault transitions the active run to `faulted`, preserving its protocol version and audit trail. Idempotent commands preserve their result even after the device state changes.

## Trade-offs

- SQLite and synchronous transactions make the local invariants inspectable. This is not evidence of a distributed deployment or PostgreSQL integration.
- The single-process command race test checks competing asynchronous requests around one synchronous SQL connection. It is not a multi-process concurrency benchmark.
- Heartbeats are a software simulator, not an MQTT broker. The event contract could sit behind another transport, but that integration is not implemented here.
- Roles, production authorisation, TLS termination, migrations, backup policy, observability and operator safety approval would be required before a real device deployment.
- `node:sqlite` is experimental in the Node 24 CI environment. A production implementation should select and validate a supported database/driver policy.
