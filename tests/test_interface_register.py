import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from interface_register import validate
from allocation_diagram import validate as validate_geometry

class InterfaceContractTests(unittest.TestCase):
 def setUp(self):
  self.d=ROOT/'dist';self.q=json.loads((self.d/'lite-interface-register.json').read_text());self.a=json.loads((self.d/'lite-sdv-allocation.json').read_text())
 def test_lite_scope_and_legacy_trace(self):
  self.assertTrue(validate(self.q,self.d));self.assertEqual(sum(s['legacy_key'] is not None for s in self.q['signals']),7)
  self.assertEqual(sum(s['profile']=='own' for s in self.q['signals']),2)
 def test_no_unverified_source_mapping(self):
  self.q['signals'][0]['source_mapping']['message_id']='0x123'
  with self.assertRaises(ValueError):validate(self.q,self.d)
 def test_read_contract_cannot_enable_remote_write(self):
  self.q['signals'][0]['remote_write']=True
  with self.assertRaises(ValueError):validate(self.q,self.d)
 def test_diagram_ports_and_obstacles(self):
  self.assertTrue(validate_geometry(self.a))
  self.a['connections'][0]['points'][0]=[700,120]
  with self.assertRaises(AssertionError):validate_geometry(self.a)
 def test_duplicate_interface_ids_rejected(self):
  self.q['diagnostics'][0]['id']=self.q['signals'][0]['id']
  with self.assertRaises(ValueError):validate(self.q,self.d)
