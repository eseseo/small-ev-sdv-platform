import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from lite_safety import validate
class LiteSafetyTests(unittest.TestCase):
 def setUp(self):
  d=ROOT/'dist';self.q=json.loads((d/'lite-safety-policy.json').read_text());self.b=json.loads((d/'platform-baseline.json').read_text());self.a=json.loads((d/'lite-sdv-allocation.json').read_text());self.r=json.loads((d/'lite-interface-register.json').read_text())
 def test_minimum_safety_scope_is_consistent(self):self.assertTrue(validate(self.q,self.b,self.a,self.r))
 def test_unknown_market_cannot_be_declared_legal_complete(self):
  self.q['market']['regulatoryMinimumFinalized']=True
  with self.assertRaises(ValueError):validate(self.q,self.b,self.a,self.r)
 def test_safety_hardware_cannot_be_declared_unconditional(self):
  next(n for n in self.a['nodes'] if n['id']=='sensors')['title']='전방 카메라와 레이더 기본'
  with self.assertRaises(ValueError):validate(self.q,self.b,self.a,self.r)
