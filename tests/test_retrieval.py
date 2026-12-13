import json,tempfile,unittest
from pathlib import Path
from src.retrieval.bm25_search import BM25Index,build_index,load_index,search_bm25
from src.retrieval.search_service import SearchService
from scripts.evaluate_retrieval import metrics
class Vectors:
    def most_similar(self,word,topn=20):return [("faulty",.9),("banana",.8),("not",.8)]
def cases():
    return [{"case_id":"CISG-TEST1","language":"en","facts":["defective goods"],"issues":["replacement"],"outcome":"banana"},
            {"case_id":"CISG-TEST2","language":"en","facts":["faulty banana goods"],"issues":[]}]
class RetrievalTests(unittest.TestCase):
    def test_baseline_no_outcome(self):
        idx=BM25Index(cases())
        self.assertEqual(search_bm25("defective",idx)[0]["case_id"],"CISG-TEST1")
        self.assertEqual(search_bm25("banana",idx)[0]["case_id"],"CISG-TEST2")
    def test_empty(self):
        with self.assertRaises(ValueError):BM25Index([{"case_id":"x","language":"en","facts":[],"issues":[]}])
    def test_no_fulltext_fallback(self):
        with self.assertRaises(ValueError):BM25Index([{"case_id":"x","language":"en","text":"defective goods"}])
    def test_extraction_to_service(self):
        from src.extraction.case_features import extract_case_features
        service=SearchService(BM25Index(cases()))
        result=service.search(extract_case_features("The buyer received defective goods."))
        self.assertIsInstance(result,list)
        self.assertTrue({"case_id","score","matched_terms","expansion_terms"}<=result[0].keys())
        self.assertEqual(service.search({"text":"zzzz","mode":"M0"}),[])
    def test_missing_model(self):
        # 无词向量模型时回退到领域词典近义词扩展，扩展搜索仍可用（开箱即用）。
        result=SearchService(BM25Index(cases())).search({"text":"defective","mode":"M2"})
        self.assertIsInstance(result,list)
        self.assertTrue(any(r["case_id"]=="CISG-TEST1" for r in result))
    def test_ablation(self):
        service=SearchService(BM25Index(cases()),Vectors())
        self.assertIn("banana",service.explain({"text":"defective","mode":"M2"})["results"][0]["expansion_terms"])
        self.assertNotIn("banana",service.explain({"text":"defective","mode":"M3"})["results"][0]["expansion_terms"])
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/"cases.jsonl";out=Path(temp)/"index.json"
            source.write_text("\n".join(json.dumps(c) for c in cases()),encoding="utf-8")
            build_index(source,out)
            self.assertEqual(search_bm25("defective",load_index(out))[0]["case_id"],"CISG-TEST1")
    def test_metrics(self):
        result=metrics([{"case_id":"a"}],{"a":2})
        self.assertEqual(result["P@5"],.2);self.assertEqual(result["P@5_strict"],.2)
        self.assertEqual(result["pooled_nDCG@5"],1)
        with self.assertRaises(ValueError):metrics([{"case_id":"b"}],{"a":2})
    def test_invalid_query(self):
        self.assertFalse(SearchService(BM25Index(cases())).search({"text":"x","mode":"BAD"})["ok"])
