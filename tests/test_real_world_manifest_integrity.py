import json
from pathlib import Path
import unittest


ROOT = Path(__file__).parents[1]
CASE_DIR = ROOT / "data" / "real_world_validation" / "cases"
MANIFEST = ROOT / "data" / "real_world_validation" / "ingestion_manifest.json"


class RealWorldManifestIntegrityTests(unittest.TestCase):
    def test_manifest_references_existing_unique_case_fixtures(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        records = manifest["inspected_packets"]
        ids = [record["case_id"] for record in records]
        paths = [record["public_case"] for record in records]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(paths), len(set(paths)))
        for relative in paths:
            self.assertTrue((CASE_DIR / Path(relative).name).is_file(), relative)

    def test_every_fixture_has_one_manifest_record(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        registered = {record["case_id"] for record in manifest["inspected_packets"]}
        fixtures = sorted(CASE_DIR.glob("rwd_exim_*_redacted.json"))
        fixture_ids = {
            json.loads(path.read_text(encoding="utf-8"))["case_id"]
            for path in fixtures
        }
        self.assertEqual(fixture_ids, registered)
        self.assertEqual(len(fixtures), len(registered))

    def test_real_source_fixtures_are_not_gold_labelled(self):
        for path in CASE_DIR.glob("rwd_exim_*_redacted.json"):
            case = json.loads(path.read_text(encoding="utf-8"))
            self.assertFalse(case["label"]["gold_label"], path.name)
            self.assertFalse(case["redaction"].get("source_files_committed", False), path.name)


if __name__ == "__main__":
    unittest.main()
