import unittest
from marketing.ingest import fixtures, pennies, validate


class IngestionTests(unittest.TestCase):
    def test_exact_money(self):
        self.assertEqual(pennies('12.34'), 1234)

    def test_reject_fractional_penny(self):
        with self.assertRaises(ValueError): pennies('1.001')

    def test_reject_nonfinite(self):
        for text in ['NaN', 'Infinity', '-Infinity', '-1', 'invalid']:
            with self.subTest(text=text), self.assertRaises(ValueError): pennies(text)

    def test_source_contract(self):
        self.assertEqual(len(fixtures()), 105)
        self.assertEqual(sum(bool(validate(r)) for r in fixtures()), 3)

    def test_boolean_is_not_count(self):
        row = dict(fixtures()[0], clicks=True)
        self.assertIn('invalid_clicks', validate(row))

    def test_funnel(self):
        self.assertIn('inconsistent_funnel', validate(dict(fixtures()[0], orders=999)))

    def test_currency(self):
        self.assertEqual(validate(dict(fixtures()[0], currency='EUR')), ['unsupported_currency'])

    def test_date(self):
        self.assertIn('invalid_day', validate(dict(fixtures()[0], day='2026-02-30')))

    def test_identity(self):
        self.assertIn('missing_identity', validate(dict(fixtures()[0], campaign_id='')))

    def test_no_input_mutation(self):
        row = fixtures()[0]; before = dict(row); validate(row)
        self.assertEqual(row, before)


if __name__ == '__main__': unittest.main()
