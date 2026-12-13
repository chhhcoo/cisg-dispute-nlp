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
        # 空、非字符串、无中英文字的纯符号仍应被拒绝；中文与英文均为合法输入。
        for text in ("",None,"123 ...!!!","。？！"):
            self.assertFalse(extract_case_features(text)["ok"])
        self.assertNotEqual(extract_case_features("中文案情：卖方迟延交货。").get("ok"),False)
    def test_no_inference(self):
        self.assertNotIn("notice_timely",extract_case_features("The buyer denies any defect."))
