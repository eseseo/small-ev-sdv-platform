import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from bom_budget import calculate

class BudgetBoundaries(unittest.TestCase):
    def setUp(self):
        self.q=dict(approved_drive_set_usd=2500,battery_nominal_kwh=20,
            line_items=[dict(id='drive',low=2500,base=2500,high=2500),dict(id='battery',low=1800,base=2400,high=3200)],
            separate_costs=[dict(id='assembly',low=400,base=650,high=1000)],
            parts_reserve_fraction=.1,exclusions=['development'])

    def test_parts_exclude_assembly_and_contingency(self):
        r=calculate(self.q)
        self.assertEqual(r['parts']['base'],4900)
        self.assertEqual(r['manufacturing_subtotal_excluding_fixed_investment']['base'],5550)
        self.assertEqual(r['planning_total']['base'],6040)
        self.assertEqual(r['battery_pack_base_per_kwh'],120)

    def test_duplicate_drive_and_changed_fixed_budget_rejected(self):
        q=copy.deepcopy(self.q);q['line_items'].append(q['line_items'][0])
        with self.assertRaises(ValueError):calculate(q)
        self.q['line_items'][0]['high']=3000
        with self.assertRaises(ValueError):calculate(self.q)
