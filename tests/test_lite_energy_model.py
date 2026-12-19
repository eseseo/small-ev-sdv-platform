import sys,json,copy,unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from lite_energy_model import calculate
class EnergyModelTest(unittest.TestCase):
 def setUp(self):self.q=json.loads((P/'dist/lite-energy-model.json').read_text())
 def test_aux_energy_obeys_time_power_relation(self):
  base=calculate(self.q)[0];q=copy.deepcopy(self.q);q['base_aux_battery_kw']+=1
  delta=calculate(q)[0]['consumption_kwh_100']-base['consumption_kwh_100']
  self.assertAlmostEqual(delta,100/base['average_kmh'],delta=.003)
 def test_added_payload_requires_more_traction(self):
  base=calculate(self.q)[0];q=copy.deepcopy(self.q);q['cases'][0]['payload_kg']+=100
  self.assertGreater(calculate(q)[0]['traction_kwh_100'],base['traction_kwh_100'])
 def test_no_regen_uses_more_energy(self):
  base=calculate(self.q)[0];q=copy.deepcopy(self.q);q['regen_efficiency']=0
  self.assertGreater(calculate(q)[0]['traction_kwh_100'],base['traction_kwh_100'])
 def test_capacity_and_pass_condition(self):
  for r in calculate(self.q):
   self.assertGreater(r['available_kwh'],0)
   self.assertEqual(r['passes_100km'],r['range_with_margin_km']>=100)
if __name__=='__main__':unittest.main()
