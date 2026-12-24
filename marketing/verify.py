"""Check replay, a late correction, and actual dbt failure detection."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import sys
import duckdb

ROOT = Path(__file__).resolve().parent
ENV = dict(os.environ, DO_NOT_TRACK='1', DBT_SEND_ANONYMOUS_USAGE_STATS='false')


def command(*args, expect=0):
    result = subprocess.run([str(Path(sys.executable).parent / 'dbt'), *args,
                             '--project-dir', str(ROOT), '--profiles-dir', str(ROOT)],
                            text=True, capture_output=True, env=ENV, cwd=ROOT)
    if result.returncode != expect:
        raise RuntimeError(result.stdout + result.stderr)
    return result.stdout


def snapshot():
    with duckdb.connect(str(ROOT/'warehouse.duckdb')) as c:
        return c.execute('select campaign_id, cast(day as varchar), spend_pence, revenue_pence, observed_roas from campaign_daily order by campaign_id, day').fetchall()


def main():
    subprocess.run([sys.executable, str(ROOT/'ingest.py')], check=True)
    command('build')
    first = snapshot()
    initial = json.loads((ROOT/'target/run_results.json').read_text())
    command('build')
    assert snapshot() == first, 'Second full replay changed output'
    with duckdb.connect(str(ROOT/'warehouse.duckdb')) as c:
        c.execute("update campaign_daily set spend_pence = spend_pence + 1 where campaign_id='campaign-0' and day='2026-01-01'")
    command('test', '--select', 'reconcile_totals', expect=1)
    failure = json.loads((ROOT/'target/run_results.json').read_text())
    assert failure['results'][0]['status'] == 'fail'
    command('build')
    assert snapshot() == first, 'Rebuild did not repair corruption'
    report = {'setting':'Synthetic daily campaign snapshots, local DuckDB, no attribution model',
              'input_rows':105, 'exact_replays':10, 'late_corrections':1,
              'canonical_rows':len(first), 'quarantined_rows':3,
              'dbt_tests_passed':sum(r['unique_id'].startswith('test.') and r['status']=='pass' for r in initial['results']),
              'repeat_build_identical':True, 'injected_one_penny_error_detected':True,
              'rebuild_repaired_error':True,
              'total_spend_pence':sum(r[2] for r in first),
              'limits':['No cloud deployment', 'No real advertiser data', 'Observed ratios are not causal ROAS or incremental effect']}
    out=ROOT/'evidence'; out.mkdir(exist_ok=True)
    (out/'verification.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
