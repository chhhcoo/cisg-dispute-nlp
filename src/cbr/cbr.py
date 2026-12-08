import json
import re
from pathlib import Path
from difflib import SequenceMatcher


# ==============================
# 1. 读取 JSONL 措施库
# ==============================

def load_solutions(file_path):
    """
    读取 JSONL 文件。
    只保留经过人工核验的措施：status = verified
    """
    print(file_path)
    print(file_path.exists())
    solutions = []

    with open(file_path, "r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):

            if not line.strip():
                continue

            try:
                item = json.loads(line)
                print(item)
            except json.JSONDecodeError as e:
                print(f"第 {line_number} 行 JSON 格式错误：{e}")
                continue

            required_fields = [
                "case_id",
                "remedy_id",
                "remedy_text",
                "condition",
                "status",
                "evidence",
                "source_ref"
            ]

            if not all(field in item for field in required_fields):
                print(f"第 {line_number} 行缺少必要字段")
                continue

            # 首版只允许使用 verified 措施
            if str(item["status"]) == "verified":
                solutions.append(item)

    return solutions


# ==============================
# 2. 措施文本标准化
# ==============================

def normalize_text(text):
    """
    去除空格、标点等差异，便于比较措施是否相似。
    """

    text = str(text).lower()
    text = re.sub(r"[^\w]", "", text)

    return text


# ==============================
# 3. 措施去重
# ==============================

def remove_duplicates(solutions, similarity_threshold=0.92):
    """
    根据 remedy_id 和措施文本相似度去重。
    """

    unique_solutions = []
    seen_ids = set()

    for solution in solutions:

        remedy_id = solution["remedy_id"]

        # 先按 remedy_id 去重
        if remedy_id in seen_ids:
            continue

        current_text = normalize_text(solution["remedy_text"])

        duplicate = False

        for old_solution in unique_solutions:

            old_text = normalize_text(old_solution["remedy_text"])

            similarity = SequenceMatcher(
                None,
                current_text,
                old_text
            ).ratio()

            if similarity >= similarity_threshold:
                duplicate = True
                break

        if not duplicate:
            unique_solutions.append(solution)
            seen_ids.add(remedy_id)

    return unique_solutions


# ==============================
# 4. 条件三值判断
# ==============================

def check_condition(solution, condition_judgments):
    """
    获取当前措施的条件判断结果。

    condition_judgments 格式：

    {
        "CLOUT-123-R1": {
            "status": "satisfied",
            "note": "买方已逾期付款"
        }
    }

    没有提供判断结果时，默认为 unknown。
    """

    remedy_id = solution["remedy_id"]

    judgment = condition_judgments.get(remedy_id, {})

    status = judgment.get("status", "unknown")

    note = judgment.get("note", "缺少足够事实，暂时无法判断。")

    allowed_status = [
        "satisfied",
        "unsatisfied",
        "unknown"
    ]

    if status not in allowed_status:
        status = "unknown"
        note = "条件判断结果无效，暂时无法判断。"

    return status, note


# ==============================
# 5. 冲突检查
# ==============================

def check_conflicts(candidates, conflict_pairs):
    """
    检查互斥措施。

    conflict_pairs 示例：

    [
        ("CASE1-R1", "CASE2-R2")
    ]

    表示这两项措施不能同时进入最终候选方案。
    """

    conflict_ids = set()

    conflict_records = []

    for id1, id2 in conflict_pairs:

        selected1 = None
        selected2 = None

        for item in candidates:

            if item["remedy_id"] == id1:
                selected1 = item

            if item["remedy_id"] == id2:
                selected2 = item

        if selected1 and selected2:

            conflict_ids.add(id1)
            conflict_ids.add(id2)

            conflict_records.append({
                "remedy_ids": [id1, id2],
                "note": "两项措施存在互斥关系，不能同时采用。"
            })

    return conflict_ids, conflict_records


# ==============================
# 6. CBR 主推理流程
# ==============================

def run_cbr(
    retrieved_case_ids,
    solution_file,
    condition_judgments=None,
    conflict_pairs=None
):
    """
    CBR 主函数。

    参数：
    retrieved_case_ids:
        B 模块检索到的历史案例 ID 列表。

    solution_file:
        solutions.jsonl 文件路径。

    condition_judgments:
        每项措施的条件判断结果。

    conflict_pairs:
        互斥措施 ID 对。
    """

    if condition_judgments is None:
        condition_judgments = {}

    if conflict_pairs is None:
        conflict_pairs = []

    # 第一步：读取经过核验的措施
    all_solutions = load_solutions(solution_file)
    print(solution_file)
    # 第二步：根据 B 的检索结果筛选案例
    retrieved_solutions = [
        item for item in all_solutions
        if item["case_id"] in retrieved_case_ids
    ]

    # 第三步：措施去重
    retrieved_solutions = remove_duplicates(retrieved_solutions)

    candidates = []
    excluded = []

    # 第四步：检查适用条件
    for solution in retrieved_solutions:

        condition_status, note = check_condition(
            solution,
            condition_judgments
        )

        result = {
            "remedy_text": solution["remedy_text"],
            "condition": solution["condition"],
            "source": (
                f'{solution["case_id"]} / '
                f'{solution["source_ref"]}'
            ),
            "status": condition_status,
            "note": note,
            "remedy_id": solution["remedy_id"]
        }

        # 满足条件：进入候选方案
        if condition_status == "satisfied":
            candidates.append(result)

        # 条件未知：保留条件分支
        elif condition_status == "unknown":

            result["note"] = (
                "若满足以下条件，则可考虑采用该措施："
                + solution["condition"]
                + "。"
                + note
            )

            candidates.append(result)

        # 明确不满足：排除
        else:
            excluded.append(result)

    # 第五步：检查互斥措施
    conflict_ids, conflict_records = check_conflicts(
        candidates,
        conflict_pairs
    )

    # 将冲突措施从自动组合结果中排除
    final_candidates = []

    for item in candidates:

        if item["remedy_id"] in conflict_ids:

            item["note"] += "该措施与其他候选措施存在冲突，需人工审核。"

            excluded.append(item)

        else:
            final_candidates.append(item)

    # 第六步：检查是否存在方案缺口
    gaps = []

    if not retrieved_case_ids:
        gaps.append("B 模块没有返回历史案例。")

    if not retrieved_solutions:
        gaps.append("检索到的历史案例中没有找到 status=verified 的措施。")

    if conflict_records:
        gaps.append("存在互斥措施，需要人工审核。")

    if not final_candidates:
        gaps.append("目前无法形成完整方案，需要补充案例或事实。")

    # 第七步：组织输出
    result = {
        "retrieved_case_ids": retrieved_case_ids,
        "candidate_solutions": [
            {
                "remedy_text": item["remedy_text"],
                "condition": item["condition"],
                "source": item["source"],
                "status": item["status"],
                "note": item["note"]
            }
            for item in final_candidates
        ],
        "excluded_solutions": [
            {
                "remedy_text": item["remedy_text"],
                "condition": item["condition"],
                "source": item["source"],
                "status": item["status"],
                "note": item["note"]
            }
            for item in excluded
        ],
        "conflicts": conflict_records,
        "gaps": gaps,
        "message": (
            "已生成候选方案，需人工审核。"
            if final_candidates
            else "无法形成完整方案。"
        ),
        "disclaimer": "本系统输出仅供参考，不构成法律意见。"
    }

    return result


# ==============================
# 7. 独立测试
# ==============================

if __name__ == "__main__":

    # 假设 B 模块检索出了两个历史案例
    retrieved_case_ids = ["CISG-7354", "CISG-7408"]

    # 假设人工或其他可靠判断模块已经判断了条件
    condition_judgments = {
        "15271-R2": {
            "status": "satisfied",
            "note": "当前案件已确认存在未支付的到期货款。"
        },

        "15271-R4": {
            "status": "unknown",
            "note": "尚未取得损失金额的相关证据。"
        },

        "15325-R3": {
            "status": "unsatisfied",
            "note": "当前案件没有律师费用支出的相关事实。"
        }
    }

    # 先不配置互斥规则
    conflict_pairs = []

    # JSONL 文件路径
    project_root = Path(__file__).resolve().parents[2]

    solution_file = (
        project_root
        / "data"
        / "processed"
        / "solutions.jsonl"
    )
    print (solution_file)
    result = run_cbr(
        retrieved_case_ids=retrieved_case_ids,
        solution_file=solution_file,
        condition_judgments=condition_judgments,
        conflict_pairs=conflict_pairs
    )

    print(json.dumps(result, ensure_ascii=False, indent=4))