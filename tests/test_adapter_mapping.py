import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from adapter_mapping import validate,readiness
class MappingTests(unittest.TestCase):
 def setUp(self):
  self.q=json.loads((ROOT/'dist/lite-adapter-mapping.json').read_text());self.c=json.loads((ROOT/'dist/lite-status-mock-contract.json').read_text())
 def test_draft_covers_contract_but_not_vehicle_ready(self):
  self.assertTrue(validate(self.q,self.c));r=readiness(self.q);self.assertEqual(r['mappedSignals'],12);self.assertEqual(r['evidenceCompleteCount'],0);self.assertEqual(r['liveEnabledCount'],0)
 def test_output_changes_cannot_silently_drift(self):
  self.q['mappings'][0]['output']['unit']='V'
  with self.assertRaises(ValueError):validate(self.q,self.c)
 def test_duplicate_or_missing_mapping_rejected(self):
  self.q['mappings'][1]=copy.deepcopy(self.q['mappings'][0])
  with self.assertRaises(ValueError):validate(self.q,self.c)
 def test_live_activation_rejected_for_template(self):
  self.q['mappings'][0]['liveEnabled']=True
  with self.assertRaises(ValueError):validate(self.q,self.c)
