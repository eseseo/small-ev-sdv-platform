import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from two_seat_platforms import technical_match,purchase_ceiling

class TwoSeatScope(unittest.TestCase):
    def test_90kmh_and_four_seaters_are_not_matches(self):
        requirements=dict(seats=2,min_top_speed_kmh=100,min_advertised_range_km=100)
        x=dict(seats=2,top_speed_kmh=100,range_km=100)
        self.assertTrue(technical_match(x,requirements))
        self.assertFalse(technical_match(dict(x,top_speed_kmh=90),requirements))
        self.assertFalse(technical_match(dict(x,seats=4),requirements))
        self.assertFalse(technical_match(dict(x,range_km=75),requirements))

    def test_complete_car_ceiling_does_not_add_assembly_again(self):
        r=purchase_ceiling(120,.2,2,.2,40,.1,20)
        self.assertAlmostEqual(r['net_revenue_usd'],200)
        self.assertAlmostEqual((r['ready_vehicle_ceiling_usd']+20)*1.1+40+200*.2,200)

    def test_invalid_fx_rejected(self):
        with self.assertRaises(ValueError):purchase_ceiling(120,.2,0,.2,40,.1,20)
