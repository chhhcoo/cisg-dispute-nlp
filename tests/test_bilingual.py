"""中英文双语支持测试：分词、要素提取、摘要、BM25 索引。"""
import json
import tempfile
import unittest
from pathlib import Path

from src.retrieval.tokenizer import tokenize
from src.extraction.case_features import extract_case_features
from src.document.summary import summarize
from src.retrieval.bm25_search import BM25Index, build_index, load_index, search_bm25

ZH_CASE = {
    "case_id": "CISG-ZH1", "language": "zh",
    "facts": ["卖方迟延交货且货物存在质量瑕疵，买方在合理时间内发出不符通知并主张损害赔偿"],
    "issues": ["买方是否有权解除合同并要求减价"],
}
EN_CASE = {
    "case_id": "CISG-EN1", "language": "en",
    "facts": ["The seller delivered defective goods late and the buyer gave notice"],
    "issues": ["Whether the buyer may claim damages"],
}


class BilingualTests(unittest.TestCase):
    # --- 分词 ---
    def test_tokenize_en_unchanged(self):
        self.assertEqual(tokenize("The buyer received defective goods."),
                         ["the", "buyer", "received", "defective", "goods"])

    def test_tokenize_cn_terms(self):
        tokens = tokenize("卖方迟延交货且货物存在质量瑕疵")
        self.assertIn("卖方", tokens)
        self.assertIn("迟延交货", tokens)
        self.assertIn("质量瑕疵", tokens)

    def test_tokenize_mixed(self):
        tokens = tokenize("The buyer 主张根本违约 and 损害赔偿")
        self.assertIn("buyer", tokens)
        self.assertIn("根本违约", tokens)
        self.assertIn("损害赔偿", tokens)

    # --- 要素提取 ---
    def test_extract_zh(self):
        f = extract_case_features("买方与卖方签订货物买卖合同。卖方迟延交货且货物存在质量瑕疵，买方主张损害赔偿。")
        self.assertNotEqual(f.get("ok"), False)
        self.assertGreaterEqual(len(f["facts"]), 1)
        self.assertTrue(any(x in f["keywords"] for x in ("买方", "卖方", "质量瑕疵")))

    def test_extract_en_still_ok(self):
        f = extract_case_features("The buyer received defective goods and claims damages.")
        self.assertNotEqual(f.get("ok"), False)
        self.assertIn("buyer", f["keywords"])

    def test_extract_rejects_empty(self):
        self.assertEqual(extract_case_features("123 ...") .get("ok"), False)

    # --- 摘要断句 ---
    def test_summarize_cn_multiple_sentences(self):
        text = ("买方为德国公司，卖方为中国生产商。双方签订货物买卖合同。"
                "卖方迟延交付第一批货物。第二批货物抵达时已经受损且质量不符合同约定。"
                "独立检验人确认货物存在质量瑕疵。买方发出不符通知并主张损害赔偿。")
        s = summarize(text, ratio=0.2)
        self.assertGreaterEqual(len(s), 2)

    # --- BM25 索引 ---
    def test_index_bilingual(self):
        idx = BM25Index([EN_CASE, ZH_CASE])
        self.assertEqual(len(idx.cases), 2)
        zh_hit = search_bm25("质量瑕疵", idx)
        self.assertTrue(zh_hit and zh_hit[0]["case_id"] == "CISG-ZH1")
        en_hit = search_bm25("defective", idx)
        self.assertTrue(en_hit and en_hit[0]["case_id"] == "CISG-EN1")

    def test_build_index_roundtrip_zh(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "cases.jsonl"
            out = Path(tmp) / "index.json"
            src.write_text("\n".join(json.dumps(c, ensure_ascii=False)
                                     for c in [EN_CASE, ZH_CASE]), encoding="utf-8")
            build_index(src, out)
            idx = load_index(out)
            self.assertEqual(len(idx.cases), 2)
            self.assertEqual(search_bm25("损害赔偿", idx)[0]["case_id"], "CISG-ZH1")


if __name__ == "__main__":
    unittest.main()
