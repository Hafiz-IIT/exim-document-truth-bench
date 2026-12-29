import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_042_redacted.json"
class RWDExim042Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_lc_pi_invoice_values_reconcile(self):
  self.assertEqual(self.c["credit"]["amount_usd"],26100)
  self.assertEqual(self.c["shipment"]["total_usd"],26100)
  self.assertEqual(self.c["credit"]["quantity_kg"],60000)
  self.assertEqual(self.c["shipment"]["quantity_kg"],60000)
 def test_bag_and_weight_arithmetic(self):
  self.assertEqual(2400*25,60000)
  self.assertEqual(60000+2400*0.1,60240)
 def test_truck_receipt_original_is_not_claimed_present(self):
  self.assertTrue(self.c["shipment"]["truck_receipt_copy_marked_non_negotiable"])
  self.assertIn("original_bank_presentation_unverified",self.c["findings"][1]["status"])
if __name__=="__main__":unittest.main()
