import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_037_redacted.json"
class RWDExim037Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_contract_pi_invoice_and_tt_amount_match(self):
  c=self.c
  self.assertEqual(c["contract"]["total_contract_value_usd"],9855)
  self.assertEqual(c["pi"]["total_usd"],9855)
  self.assertEqual(c["payment"]["amount_usd"],9855)
  self.assertEqual(c["shipment"]["total_invoice_usd"],9855)
 def test_package_and_weight_arithmetic(self):
  self.assertEqual(875*19+691*15+1*10,27000)
  self.assertEqual(self.c["shipment"]["net_weight_kg"],27000)
 def test_bank_charge_rounding_difference_is_one_paise(self):
  x=self.c["payment"]["charge_components_inr"]
  self.assertEqual(round(x["component_sum"]-x["gross_minus_net"],2),0.01)
 def test_not_gold_labelled(self): self.assertFalse(self.c["label"]["gold_label"])
if __name__=="__main__":unittest.main()
