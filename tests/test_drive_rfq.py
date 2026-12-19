import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from drive_rfq import normalized_unit_cost

class CostComparison(unittest.TestCase):
    def test_unquoted_cost_does_not_become_free(self):
        self.assertIsNone(normalized_unit_cost({'base_set_unit':1000}))

    def test_unamortized_nre_uses_lifetime_not_order_lot(self):
        quote=dict(base_set_unit=1000,mandatory_extra_unit=100,royalty_unit=20,
                   logistics_unit=30,nonrecoverable_tax_unit=50,
                   nre_unamortized=100000,lifetime_units=10000,
                   order_lot_sets=100,nre_already_in_unit_reference=50000,
                   recoverable_vat_unit_cashflow_only=200)
        self.assertEqual(normalized_unit_cost(quote),1210)

    def test_zero_volume_and_negative_cost_rejected(self):
        quote=dict(base_set_unit=1000,mandatory_extra_unit=0,royalty_unit=0,
                   logistics_unit=0,nonrecoverable_tax_unit=0,nre_unamortized=0,
                   lifetime_units=0)
        with self.assertRaises(ValueError): normalized_unit_cost(quote)
        quote.update(lifetime_units=1000,mandatory_extra_unit=-1)
        with self.assertRaises(ValueError): normalized_unit_cost(quote)
