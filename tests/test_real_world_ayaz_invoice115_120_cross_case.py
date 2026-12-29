import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data" / "real_world_validation" / "cases"

class AyazInvoice115120CrossCaseTests(unittest.TestCase):
    def test_same_stated_credit_has_different_pi_suffixes(self):
        c17 = json.loads((ROOT / "rwd_exim_017_redacted.json").read_text(encoding="utf-8"))
        c18 = json.loads((ROOT / "rwd_exim_018_redacted.json").read_text(encoding="utf-8"))
        x17 = c17["cross_case_observations"][0]
        x18 = c18["cross_case_observations"][0]
        self.assertEqual(x17["related_case_id"], "RWD-EXIM-018")
        self.assertEqual(x18["related_case_id"], "RWD-EXIM-017")
        self.assertIn("different PI suffixes", x17["assessment"])
        self.assertIn("not proof of an LC breach", x17["assessment"])
        self.assertIn("original bank-issued MT700", x18["assessment"])

if __name__ == "__main__":
    unittest.main()
