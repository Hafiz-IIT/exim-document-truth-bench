import unittest

from docile_ocr_coverage import normalize


class DocileCoverageTests(unittest.TestCase):
    def test_normalize_is_case_and_punctuation_insensitive(self):
        self.assertEqual(normalize("Vendor Name: ACME, Inc."), "vendornameacmeinc")

    def test_normalize_handles_empty_text(self):
        self.assertEqual(normalize(" — "), "")


if __name__ == "__main__":
    unittest.main()
