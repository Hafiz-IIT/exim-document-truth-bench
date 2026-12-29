import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_047_redacted.json"
class RWDExim047Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_near_full_lc_balance(self):
  self.assertEqual(self.c["shipment"]["quantity_kg"],147002)
  self.assertEqual(self.c["shipment"]["value_usd"],49245.67)
  self.assertEqual(self.c["remaining_quantity_kg"],2998)
  self.assertEqual(self.c["remaining_value_usd"],1004.33)
 def test_invoice_matches_rate(self): self.assertEqual(round(147002*0.335,2),49245.67)
if __name__=="__main__":unittest.main()
