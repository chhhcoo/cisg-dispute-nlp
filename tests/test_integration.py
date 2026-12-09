"""两入口集成测试。C 主导，三人参与。

本文件当前填充 A 的部分：schema 校验、data_loader、案例库统计。
B/C 的检索与方案测试仍由各自占位文件负责。

运行：python -m unittest tests.test_integration -v
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.common.data_loader import case_stats, load_cases, load_solutions
from src.common.schema import validate_case, validate_solution

ROOT = Path(__file__).resolve().parent.parent
CASES_PATH = ROOT / "data/processed/cases.jsonl"
SOLUTIONS_PATH = ROOT / "data/processed/solutions.jsonl"


def _valid_case(case_id="CISG-TEST-1"):
    return {
        "case_id": case_id,
        "dispute_id": "DISPUTE-" + case_id,
        "case_name": "Test v. Test",
        "jurisdiction": "USA",
        "decision_date": "2023-01-01",
        "dispute_type": "goods_nonconformity",
        "facts": ["The seller delivered the goods."],
        "issues": ["Whether the goods were conforming."],
        "language": "en",
        "source_url": "https://cisg-online.org/search-for-cases?caseId=1",
        "pdf_url": "data/raw/pdfs/test.pdf",
        "page_ref": "facts:p1",
        "notes": "",
    }


def _valid_solution():
    return {
        "case_id": "CISG-TEST-1",
        "remedy_id": "R-TEST-1",
        "remedy_text": "Avoid the contract.",
        "condition": "Fundamental breach",
        "status": "unverified",
        "evidence": "Original sentence",
        "source_ref": "p.1",
    }


class SchemaTests(unittest.TestCase):
    def test_validate_case_accepts_valid_record(self):
        self.assertEqual(validate_case(_valid_case()), [])

    def test_validate_case_rejects_bad_values(self):
        record = _valid_case()
        record["dispute_type"] = "unknown"
        record["language"] = "fr"
        record["facts"] = "not a list"
        record["decision_date"] = "2023/01/01"
        errors = validate_case(record)
        self.assertTrue(any("dispute_type" in e for e in errors))
        self.assertTrue(any("language" in e for e in errors))
        self.assertTrue(any("facts" in e for e in errors))
        self.assertTrue(any("decision_date" in e for e in errors))

    def test_validate_case_rejects_missing_and_empty_fields(self):
        record = _valid_case()
        del record["pdf_url"]
        record["case_name"] = "   "
        errors = validate_case(record)
        self.assertTrue(any("缺少字段：pdf_url" in e for e in errors))
        self.assertTrue(any("case_name 不能为空字符串" in e for e in errors))

    def test_validate_solution(self):
        self.assertEqual(validate_solution(_valid_solution()), [])
        bad = _valid_solution()
        bad["status"] = "maybe"
        errors = validate_solution(bad)
        self.assertTrue(any("status 非法" in e for e in errors))


class DataLoaderTests(unittest.TestCase):
    def test_load_real_cases(self):
        cases = load_cases(CASES_PATH)
        self.assertEqual(len(cases), 133)  # A 125 + C 补充 8（2026-12-08 入库）
        self.assertTrue(all(not validate_case(case) for case in cases))

    def test_case_stats(self):
        stats = case_stats(load_cases(CASES_PATH))
        self.assertEqual(stats["total"], 133)
        self.assertEqual(stats["by_dispute_type"]["late_delivery"], 12)
        self.assertEqual(stats["by_dispute_type"]["goods_nonconformity"], 33)
        self.assertEqual(stats["with_facts"], 98)
        self.assertEqual(stats["with_issues"], 74)

    def test_load_real_solutions(self):
        solutions = load_solutions(SOLUTIONS_PATH)
        # A 分支自带 1 条样例；与 C 分支合并后为 25 条真实措施。
        # 两种场景都应能加载且全部通过 schema 校验。
        self.assertGreaterEqual(len(solutions), 1)
        self.assertTrue(all(not validate_solution(item) for item in solutions))
        self.assertEqual(len({s["remedy_id"] for s in solutions}), len(solutions))

    def test_strict_mode_skips_bad_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.jsonl"
            path.write_text(
                json.dumps(_valid_case(), ensure_ascii=False) + "\n"
                + json.dumps(_valid_case("CISG-BAD"), ensure_ascii=False).replace(
                    '"language": "en"', '"language": "fr"'
                ) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(len(load_cases(path, strict=False)), 1)
            with self.assertRaises(ValueError) as ctx:
                load_cases(path)
            self.assertIn("language 非法", str(ctx.exception))

    def test_duplicate_case_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.jsonl"
            path.write_text(
                json.dumps(_valid_case(), ensure_ascii=False) + "\n"
                + json.dumps(_valid_case(), ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError) as ctx:
                load_cases(path)
            self.assertIn("重复", str(ctx.exception))


SOLUTION_FILE = ROOT / "data/processed/solutions.jsonl"

from src.reasoning.remedy_extractor import extract_remedies
from src.reasoning.solution_builder import build_solution

def test_cbr_integration():

    print("\n========== CBR 集成测试开始 ==========")

    # 1. 读取历史措施数据
    if not SOLUTION_FILE.exists():
        print("错误：找不到 solutions.jsonl")
        return

    verified_cases = []

    with open(SOLUTION_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue

            remedy = json.loads(line)

            if remedy.get("status") == "verified":
                verified_cases.append(remedy)

    if not verified_cases:
        print("当前 solutions.jsonl 中没有 verified 措施")
        return

    # 2. 获取一个真实案例编号
    case_id = str(verified_cases[0]["case_id"])

    print("\n测试案例编号：", case_id)

    # 3. 测试历史措施提取
    case = {"case_id": case_id}

    remedies = extract_remedies(case)

    print("\n提取到的历史措施数量：", len(remedies))

    for remedy in remedies:
        print("措施：", remedy["remedy_text"])

    assert len(remedies) > 0, "历史措施提取失败"

    # 4. 测试候选方案构建
    retrieved_cases = [{"case_id": case_id}]

    case_features = {
        "text": "Test case for CBR integration.",
        "keywords": [],
        "facts": [],
        "evidence": [],
        "condition_judgments": {}
    }

    candidates = build_solution(
        retrieved_cases,
        case_features
    )

    print("\n候选方案数量：", len(candidates))

    for index, candidate in enumerate(candidates, start=1):
        print(f"\n候选方案 {index}")
        print("措施：", candidate.get("remedy_text"))
        print("条件：", candidate.get("condition"))
        print("状态：", candidate.get("status"))
        print("依据：", candidate.get("source"))
        print("说明：", candidate.get("note"))

    print("\n========== CBR 集成测试结束 ==========")

    assert isinstance(candidates, list), "候选方案返回类型错误"

class CBRIntegrationTests(unittest.TestCase):
    def test_cbr_pipeline(self):
        test_cbr_integration()


if __name__ == "__main__":
    unittest.main()
