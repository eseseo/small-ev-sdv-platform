"""Check business gates and avoid VAT/NRE double counting."""
import json
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from philippines_review import calculate

class PhilippinesBudgetTests(unittest.TestCase):
    def setUp(self):
        self.q = json.loads((ROOT/'dist/lite-philippines-review.json').read_text())

    def test_target_ceiling_and_non_verified_state(self):
        r = calculate(self.q)
        self.assertAlmostEqual(r['maximum_fob_eur'], 6419.64)
        self.assertFalse(r['price_target_verified'])
        self.assertFalse(r['legal_minimum_finalized'])
        self.assertIsNone(r['actual_supply_quote_eur'])

    def test_volume_changes_nre_only(self):
        r = calculate(self.q)
        cases = {x['volume']:x for x in r['volume_cases']}
        self.assertEqual(cases[100]['retail_eur'], 12040)
        self.assertEqual(cases[1000]['retail_eur'], 9520)
        self.assertEqual(r['total_reserve_eur'], 1800)

    def test_extra_recurring_cost_reduces_supply_ceiling(self):
        before = calculate(self.q)
        self.q['budget']['recurring_allocations'].append({'item':'conditional safety','eur_per_vehicle':400})
        after = calculate(self.q)
        self.assertAlmostEqual(before['maximum_fob_eur']-after['maximum_fob_eur'], 400)
        self.assertEqual(after['price_cases'][0]['retail_eur'], 9968)

if __name__ == '__main__':
    unittest.main()
