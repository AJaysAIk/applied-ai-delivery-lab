"""Generate and validate fictional campaign snapshots, without network access."""
from __future__ import annotations

import csv
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ['event_id', 'campaign_id', 'day', 'version', 'currency', 'spend_pence',
          'revenue_pence', 'impressions', 'clicks', 'orders', 'valid', 'reason']


def pennies(value: str) -> int:
    try:
        amount = Decimal(value)
        if not amount.is_finite() or amount < 0 or amount * 100 != (amount * 100).to_integral_value():
            raise ValueError('Money must be finite, non-negative, and exact to pennies')
        return int(amount * 100)
    except InvalidOperation as exc:
        raise ValueError('Invalid money') from exc


def validate(row: dict) -> list[str]:
    errors = []
    if row['currency'] != 'GBP':
        errors.append('unsupported_currency')
    for field in ['spend_pence', 'revenue_pence', 'impressions', 'clicks', 'orders', 'version']:
        value = row[field]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            errors.append('invalid_' + field)
    if not errors and (row['orders'] > row['clicks'] or row['clicks'] > row['impressions']):
        errors.append('inconsistent_funnel')
    try:
        date.fromisoformat(row['day'])
    except (ValueError, TypeError):
        errors.append('invalid_day')
    if not row['event_id'] or not row['campaign_id']:
        errors.append('missing_identity')
    return errors


def fixtures() -> list[dict]:
    rows = []
    for d in range(30):
        for c in range(3):
            rows.append(dict(event_id=f'e-{d}-{c}', campaign_id=f'campaign-{c}',
                             day=str(date(2026, 1, 1) + timedelta(days=d)), version=1,
                             currency='GBP', spend_pence=1000 + c * 500,
                             revenue_pence=2000 + d * 20, impressions=1000 + d,
                             clicks=20 + c, orders=2 + c))
    rows.extend(dict(row) for row in rows[:10])  # exact redelivery
    corrected = dict(rows[0], event_id='correction-0', version=2, spend_pence=1250)
    rows.append(corrected)
    rows.append(dict(rows[1], event_id='bad-currency', currency='USD'))
    rows.append(dict(rows[2], event_id='bad-funnel', orders=999))
    rows.append(dict(rows[3], event_id='bad-money', spend_pence=-1))
    # Valid zero-spend row tests null ratios instead of invented infinite ROAS.
    rows.append(dict(rows[4], event_id='zero', campaign_id='organic', spend_pence=0))
    return rows


def write_seed(destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    seen = {}
    with destination.open('w', newline='') as f:
        out = csv.DictWriter(f, fieldnames=FIELDS)
        out.writeheader()
        for original in fixtures():
            row = dict(original)
            errors = validate(row)
            if row['event_id'] in seen and row != seen[row['event_id']]:
                errors.append('conflicting_event_identity')
            seen.setdefault(row['event_id'], dict(row))
            out.writerow(dict(row, valid=int(not errors), reason=';'.join(errors) or 'accepted'))


if __name__ == '__main__':
    write_seed(Path(__file__).parent / 'seeds/raw_campaigns.csv')
