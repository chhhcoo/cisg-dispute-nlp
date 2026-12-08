import unittest
from src.extraction.case_features import extract_case_features
class ExtractionTests(unittest.TestCase):
    def test_source_spans_and_contract(self):
        text="The buyer did not notify the seller. It requested replacement after 3 days."
        f=extract_case_features(text)
        self.assertIsInstance(f["facts"],list)
        self.assertIn("not",f["keywords"])
        for e in f["evidence"]:self.assertEqual(text[e["start"]:e["end"]],e["text"])
    def test_bad_input(self):
        for text in ("",None,"中文"):self.assertFalse(extract_case_features(text)["ok"])
    def test_no_inference(self):
        self.assertNotIn("notice_timely",extract_case_features("The buyer denies any defect."))
