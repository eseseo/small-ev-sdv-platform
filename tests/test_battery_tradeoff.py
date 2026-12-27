import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from battery_tradeoff import calculate

class BatteryTradeoffTests(unittest.TestCase):
    def setUp(self):
        read=lambda name:json.loads((ROOT/'dist'/name).read_text())
        self.q=read('lite-battery-tradeoff.json')
        self.ph=read('lite-philippines-review.json')
        self.battery=read('lite-air-battery-inputs.json')
    def result(self):return calculate(self.q,self.ph,self.battery)
    def test_usd_conversion_and_supplier_share(self):
        base=self.result()['scenarios'][1]
        self.assertAlmostEqual(base['net_recurring_saving_eur'],540.30)
        self.assertEqual(base['crossover_volume'],556)
        self.assertEqual(base['volumes'][2]['stock_retail_eur'],9520)
        self.assertEqual(base['volumes'][2]['modified_retail_eur'],9250.86)
    def test_no_supplier_discount_means_no_cost_crossover(self):
        self.q['scenarios'][1]['supplier_pass_through']=0
        base=self.result()['scenarios'][1]
        self.assertIsNone(base['crossover_volume'])
        self.assertTrue(all(x['modified_retail_eur']>x['stock_retail_eur'] for x in base['volumes']))
    def test_common_fixed_not_double_counted_and_no_fake_quotes(self):
        r=self.result();base=r['scenarios'][1];row=base['volumes'][2]
        self.assertEqual(row['stock_fixed_per_vehicle_eur'],250)
        self.assertEqual(row['modified_fixed_per_vehicle_eur'],550)
        self.assertAlmostEqual(row['saving_per_vehicle_pretax_eur'],240.30)
        self.assertFalse(r['target_price_verified'])
        self.assertIsNone(r['actual_supply_quote_eur'])
        self.assertAlmostEqual(r['doe_application_fee_eur'],43.76)
    def test_reject_divergent_shared_budget(self):
        self.ph['budget']['illustrative_nre_eur']+=1
        with self.assertRaises(ValueError):self.result()
    def test_cheaper_only_after_crossover(self):
        self.q['volumes']=[555,556]
        rows=self.result()['scenarios'][1]['volumes']
        self.assertGreater(rows[0]['modified_retail_eur'],rows[0]['stock_retail_eur'])
        self.assertLess(rows[1]['modified_retail_eur'],rows[1]['stock_retail_eur'])

if __name__=='__main__':unittest.main()
