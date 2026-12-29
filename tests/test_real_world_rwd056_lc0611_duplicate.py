import json,unittest
from pathlib import Path
CASE=Path(__file__).resolve().parents[1]/"data"/"real_world_validation"/"cases"/"rwd_exim_056_redacted.json"
class RWDExim056Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.c=json.loads(CASE.read_text())
 def test_unique_shipments_within_tolerance(self):
  self.assertEqual(self.c["aggregate_quantity_kg"],531424)
  self.assertEqual(self.c["aggregate_value_usd"],172712.80)
  self.assertEqual(self.c["quantity_tolerance_ceiling_kg"],550000)
  self.assertEqual(self.c["value_tolerance_ceiling_usd"],178750)
 def test_invoice_values_match_rate(self):
  for s in self.c["shipments"]: self.assertEqual(round(s["quantity_kg"]*0.325,2),s["value_usd"])
 def test_duplicate_invoice007_counted_once(self):
  s=next(x for x in self.c["shipments"] if x["invoice_alias"]=="INV-OMICRON-007")
  self.assertEqual(s["email_packet_count"],2)
  self.assertEqual(len(self.c["shipments"]),6)
if __name__=="__main__":unittest.main()
