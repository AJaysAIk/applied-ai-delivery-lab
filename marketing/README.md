# Marketing Pipeline Lab

A local Python → dbt → DuckDB pipeline for fictional campaign snapshots. This is an independent portfolio exercise, not Fospha work or a real advertising deployment.

The business question is whether daily spend and performance totals can be trusted after duplicate deliveries, corrections and malformed inputs. The source is a daily snapshot, so a newer revision replaces the earlier snapshot; it is not an additive transaction feed.

## Reproduce

From the repository root, using Python 3.12:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r marketing/requirements.txt
python -m unittest marketing.test_ingest -v
python marketing/verify.py
```

The runner generates a committed, deterministic 105-row seed: 90 original snapshots, ten exact replays, one correction, three invalid rows and one valid zero-spend row. Python rejects unsupported currencies, broken funnels and invalid money. SQL chooses the latest valid snapshot, preserves a quarantine table, builds daily metrics, and tests the grain and totals. Zero spend produces a null ratio.

The verification runs the actual dbt CLI, compares two builds, corrupts one output by a penny, verifies that the reconciliation test fails, and rebuilds to repair it. Ten Python ingestion tests and ten dbt data tests pass. Saved results are in [evidence/verification.json](evidence/verification.json); dependencies are pinned in `requirements.lock`. This exercise uses full rebuilds, not a production incremental strategy. Equal-version conflicting snapshots need a source-level business decision before deployment; the deterministic ID tiebreaker is not an authority policy.

## Decision and handover

Three malformed rows remain visible for an operator rather than disappearing from totals. A downstream consumer should serve only the canonical table, display freshness, and stop publication if reconciliation fails. A production implementation also needs authenticated ingestion, source version contracts, orchestration, persistent monitoring, access controls and a rollback owner.

The ratios describe the generated observations only. They cannot justify budget allocation, causal attribution, incrementality or a return on an advertising investment. There is no dbt Cloud, AWS or Databricks deployment in this project.

References: [dbt data tests](https://docs.getdbt.com/docs/build/data-tests), [DuckDB adapter configuration](https://docs.getdbt.com/docs/local/connect-data-platform/duckdb-setup).
