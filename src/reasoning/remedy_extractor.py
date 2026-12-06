"""历史措施提取。负责人：C

优先使用已核验的 solutions.jsonl；全文自动抽取列为后续工作。
"""
import json
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOLUTION_FILE = (
PROJECT_ROOT
/ "data"
/ "processed"
/ "solutions.jsonl"
)
def extract_remedies(case):
    if not isinstance(case, dict):
        raise TypeError("case 必须是字典")

    case_id = str(case.get("case_id",""))
    if not case_id:
        return []

    if not SOLUTION_FILE.exists():
        raise FileNotFoundError(f"找不到措施文件：{SOLUTION_FILE}")

    remedies = []

    with open(SOLUTION_FILE, "r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            if not line.strip():
                continue

            try:
                remedy = json.loads(line)
            except json.JSONDecodeError:
                print(f"第 {line_number} 行 JSON 格式错误")
                continue

            if str(remedy.get("case_id")) != case_id:
                continue

            if remedy.get("status") != "verified":
                continue

            remedies.append(remedy)

    return remedies