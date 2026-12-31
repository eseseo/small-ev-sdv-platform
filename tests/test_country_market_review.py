"""Verify tax bases, cost recovery, and the reverse-price contract."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from country_market_review import calculate


class CountryCeilingTests(unittest.TestCase):
    def setUp(self):
        self.q=json.loads((ROOT/'dist/lite-country-market-review.json').read_text())
        self.ph=json.loads((ROOT/'dist/lite-philippines-review.json').read_text())

    def test_reverse_ceiling_reproduces_target_for_every_tax_case(self):
        for c in self.q['countries']:
            for k in c['cases']:
                result=calculate(self.q,self.ph,c,k)
                factor=(1+k['duty']+k.get('countervailing',0))*(1+k.get('excise_effective',0))
                retail=((result['compliant_fob_ceiling_eur']+c['freight_eur'])*factor+result['reserve_eur'])*(1+c['vat'])
                self.assertAlmostEqual(retail,9990,delta=.02)
                self.assertIsNone(result['actual_quote_eur'])
                self.assertFalse(result['sale_approved'])

    def test_eu_duties_add_on_same_customs_value(self):
        c=self.q['countries'][0]
        r=calculate(self.q,self.ph,c,c['cases'][0])
        self.assertAlmostEqual(r['compliant_fob_ceiling_eur'],(9990/1.2-2300)/1.453-900,places=2)
        self.assertEqual(r['compliant_fob_ceiling_eur']-r['donor_fob_ceiling_eur'],500)

    def test_extra_approval_cost_and_volume_change_ceiling(self):
        c=self.q['countries'][0];k=c['cases'][0]
        before=calculate(self.q,self.ph,c,k)
        q=copy.deepcopy(self.q);q['assumptions']['country_approval_budget_eur']+=100000
        after=calculate(q,self.ph,c,k)
        self.assertAlmostEqual(before['compliant_fob_ceiling_eur']-after['compliant_fob_ceiling_eur'],100/1.453,delta=.02)
        self.assertLess(calculate(self.q,self.ph,c,k,100)['compliant_fob_ceiling_eur'],before['compliant_fob_ceiling_eur'])
        with self.assertRaises(ValueError):
            calculate(self.q,self.ph,c,k,0)

    def test_factory_and_local_cost_bases_are_distinct(self):
        c=self.q['countries'][0];k=c['cases'][0]
        before=calculate(self.q,self.ph,c,k)
        ph=copy.deepcopy(self.ph);ph['budget']['recurring_allocations'][0]['eur_per_vehicle']+=100
        after=calculate(self.q,ph,c,k)
        self.assertAlmostEqual(before['compliant_fob_ceiling_eur']-after['compliant_fob_ceiling_eur'],100/1.453,delta=.02)
        q=copy.deepcopy(self.q);q['assumptions']['factory_safety_allowance_eur']+=100
        factory=calculate(q,self.ph,c,k)
        self.assertEqual(before['donor_fob_ceiling_eur']-factory['donor_fob_ceiling_eur'],100)


if __name__=='__main__':
    unittest.main()
