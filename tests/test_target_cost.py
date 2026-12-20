import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from target_cost import calculate

class PriceWaterfall(unittest.TestCase):
    def setUp(self):
        self.q=dict(retail_target_eur=120,usd_per_eur=2,vat_fraction=.2,
            margin_fraction_of_net_revenue=.2,parts_reserve_fraction=.1,
            fixed_burden_allowances=[dict(usd=40)],burden_sensitivity_usd=[40,60],
            challenge=[dict(id='battery',target_usd=80),dict(id='drive',target_usd=40)])
        self.bom=dict(line_items=[dict(id='battery',name='pack',base=100),dict(id='drive',name='drive',base=50)],
                      separate_costs=[dict(base=10)])

    def test_vat_fx_margin_and_reserve_conserve_revenue(self):
        r=calculate(self.q,self.bom)
        self.assertAlmostEqual(r['net_revenue_usd'],200)
        self.assertAlmostEqual(r['allowed_parts_usd'],100)
        self.assertAlmostEqual(r['allowed_parts_usd']+r['allowed_parts_reserve_usd']+
            r['assembly_operations_usd']+r['nonmanufacturing_allowances_usd']+r['margin_allowance_usd'],200)
        self.assertAlmostEqual(r['unresolved_gap_usd'],20)
        self.assertAlmostEqual(r['required_retail_for_challenge_eur'],136.5)

    def test_missing_or_duplicate_category_rejected(self):
        q=copy.deepcopy(self.q);q['challenge'].pop()
        with self.assertRaises(ValueError):calculate(q,self.bom)
        q=copy.deepcopy(self.q);q['challenge'].append(q['challenge'][0])
        with self.assertRaises(ValueError):calculate(q,self.bom)

    def test_challenge_does_not_overwrite_baseline(self):
        before=copy.deepcopy(self.bom)
        calculate(self.q,self.bom)
        self.assertEqual(self.bom,before)
