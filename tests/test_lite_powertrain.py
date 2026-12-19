import unittest,json,sys,copy
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from lite_powertrain import calculate
class PowertrainTest(unittest.TestCase):
 def setUp(self):self.q=json.loads((P/'dist/lite-powertrain-inputs.json').read_text())
 def test_pack_energy_and_voltage(self):
  r=calculate(self.q)['packs'][2]
  self.assertAlmostEqual(r['nominal_kwh'],19.968)
  self.assertEqual(r['arithmetic_low_v'],300)
  self.assertEqual(r['arithmetic_high_v'],438)
  self.assertAlmostEqual(r['low_voltage_current_a']*300/1000,r['peak_dc_kw'])
 def test_parallel_preserves_energy_normalized_rate(self):
  r=calculate(self.q)['packs'][2];q=copy.deepcopy(self.q);q['pack_candidates'][2]['parallel']=2;q['pack_candidates'][2]['cell_ah']=26
  v=calculate(q)['packs'][2]
  self.assertAlmostEqual(v['nominal_kwh'],r['nominal_kwh']);self.assertAlmostEqual(v['cell_c_rate'],r['cell_c_rate'])
 def test_grade_and_acceleration(self):
  r=calculate(self.q)
  self.assertGreater(r['roads'][1]['with_margin_kw'],30)
  self.assertLess(r['roads'][1]['with_margin_kw'],31)
  self.assertGreater(r['acceleration'][0]['estimated_0_100_s'],r['acceleration'][-1]['estimated_0_100_s'])
if __name__=='__main__':unittest.main()
