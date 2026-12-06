"""两入口集成测试。C 主导，三人参与。"""
import json
import sys
from pathlib import Path
# 获取项目根目录
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# 将项目根目录加入 Python 模块搜索路径
sys.path.insert(0, str(PROJECT_ROOT))
from src.reasoning.remedy_extractor import extract_remedies
from src.reasoning.solution_builder import build_solution


# 定位项目根目录
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# solutions.jsonl 路径
SOLUTION_FILE = PROJECT_ROOT / "data" / "processed" / "solutions.jsonl"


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


if __name__ == "__main__":
    test_cbr_integration()