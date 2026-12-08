"""条件判断与方案生成测试。负责人：C"""
"""

测试内容：
1. 条件判断的三种状态
2. 缺少判断依据时的默认状态
3. 候选方案生成
4. 候选方案的数据结构
5. 空检索结果的处理
"""

import sys
from pathlib import Path
import unittest


# 将项目根目录加入 Python 搜索路径
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


from src.reasoning.condition_checker import check_conditions
from src.reasoning.solution_builder import build_solution


class TestConditionChecker(unittest.TestCase):
    """测试条件判断模块"""

    def setUp(self):
        self.remedy = {
            "case_id": "CISG-6675",
            "remedy_id": "R-TEST-001",
            "remedy_text": "Test remedy",
            "condition": "The contractual obligation must be established."
        }

    def test_unknown_without_judgment(self):
        """没有判断依据时，应返回 unknown"""

        result = check_conditions(
            self.remedy,
            {}
        )

        self.assertEqual(result["status"], "unknown")

    def test_satisfied_status(self):
        """提供满足状态时，应正确识别"""

        case_features = {
            "condition_judgments": {
                "R-TEST-001": {
                    "status": "satisfied",
                    "note": "测试条件已经满足"
                }
            }
        }

        result = check_conditions(
            self.remedy,
            case_features
        )

        self.assertEqual(result["status"], "satisfied")

    def test_unsatisfied_status(self):
        """提供不满足状态时，应正确识别"""

        case_features = {
            "condition_judgments": {
                "R-TEST-001": {
                    "status": "unsatisfied",
                    "note": "测试条件不满足"
                }
            }
        }

        result = check_conditions(
            self.remedy,
            case_features
        )

        self.assertEqual(result["status"], "unsatisfied")


class TestSolutionBuilder(unittest.TestCase):
    """测试候选方案生成模块"""

    def test_empty_retrieved_cases(self):
        """没有检索到历史案例时，不应生成候选方案"""

        result = build_solution(
            [],
            {}
        )

        self.assertEqual(result, [])

    def test_candidate_solution_structure(self):
        """测试候选方案的数据结构"""

        retrieved_cases = [
            {
                "case_id": "CISG-6675",
                "score": 1.0,
                "case_name": "Test Case"
            }
        ]

        case_features = {}

        result = build_solution(
            retrieved_cases,
            case_features
        )

        self.assertIsInstance(result, list)

        for candidate in result:

            self.assertIn("remedy_text", candidate)
            self.assertIn("condition", candidate)
            self.assertIn("source", candidate)
            self.assertIn("status", candidate)
            self.assertIn("note", candidate)

    def test_candidate_status_validity(self):
        """候选方案的状态必须属于规定的三种状态"""

        retrieved_cases = [
            {
                "case_id": "CISG-6675",
                "score": 1.0
            }
        ]

        result = build_solution(
            retrieved_cases,
            {}
        )

        valid_statuses = [
            "satisfied",
            "unsatisfied",
            "unknown"
        ]

        for candidate in result:

            self.assertIn(
                candidate["status"],
                valid_statuses
            )


if __name__ == "__main__":

    print("\n========== CBR 推理模块测试开始 ==========\n")

    unittest.main(verbosity=2)