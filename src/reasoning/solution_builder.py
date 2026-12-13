"""候选方案生成。负责人：C

规则组合 + 模板生成；每条措施标注来源与采用条件；冲突措施去重。
输出仅供参考，不构成法律意见，须经人工审核。
"""
import json
from pathlib import Path
from difflib import SequenceMatcher

from src.reasoning.condition_checker import check_conditions
from src.reasoning.zh_localize import localize_solutions
# =================================
# 1. 确定项目根目录和措施库路径
# =================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOLUTION_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "solutions.jsonl"
)

def load_solutions(file_path=SOLUTION_FILE):

    solutions = []

    if not file_path.exists():
        raise FileNotFoundError(
            f"措施库不存在：{file_path}"
        )

    required_fields = [
        "case_id",
        "remedy_id",
        "remedy_text",
        "condition",
        "status",
        "evidence",
        "source_ref"
    ]

    with open(file_path, "r", encoding="utf-8") as f:

        for line_number, line in enumerate(f, start=1):

            if not line.strip():
                continue

            try:
                item = json.loads(line)

            except json.JSONDecodeError as e:
                print(
                    f"第 {line_number} 行 JSON 格式错误：{e}"
                )
                continue

            if not isinstance(item, dict):
                continue

            if not all(
                field in item
                for field in required_fields
            ):
                print(
                    f"第 {line_number} 行缺少必要字段"
                )
                continue

            # 只允许使用经过人工核验的措施
            if str(item["status"]).strip().lower() != "verified":
                continue

            solutions.append(item)

    return solutions


# =================================
# 3. 措施文本标准化
# =================================

def normalize_text(text):

    text = str(text).lower()

    return "".join(
        char for char in text
        if char.isalnum()
    )


# =================================
# 4. 措施去重
# =================================

def remove_duplicates(
    solutions,
    similarity_threshold=0.92
):

    unique_solutions = []

    seen_ids = set()

    for solution in solutions:

        remedy_id = solution["remedy_id"]

        # remedy_id 相同，直接去重
        if remedy_id in seen_ids:
            continue

        current_text = normalize_text(
            solution["remedy_text"]
        )

        duplicate = False

        for old_solution in unique_solutions:

            old_text = normalize_text(
                old_solution["remedy_text"]
            )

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


# =================================
# 5. 检查互斥措施
# =================================

def check_conflicts(candidates, conflict_pairs):

    conflict_ids = set()

    conflict_records = []

    for id1, id2 in conflict_pairs:

        selected_ids = {
            item["remedy_id"]
            for item in candidates
        }

        if id1 in selected_ids and id2 in selected_ids:

            conflict_ids.add(id1)
            conflict_ids.add(id2)

            conflict_records.append({
                "remedy_ids": [id1, id2],
                "note": "两项措施存在明确登记的互斥关系，需要人工审核。"
            })

    return conflict_ids, conflict_records

def build_solution(retrieved_cases, case_features):
    if not isinstance(retrieved_cases, list):
        raise TypeError(
            "retrieved_cases 必须是 list"
        )

    if not isinstance(case_features, dict):
        raise TypeError(
            "case_features 必须是 dict"
        )

    if not retrieved_cases:
        return []

    # ---------------------------------
    # 第二步：提取检索到的案例 ID
    # ---------------------------------

    retrieved_case_ids = set()

    for case in retrieved_cases:

        if isinstance(case, dict):

            case_id = case.get("case_id")

            if case_id is not None:
                retrieved_case_ids.add(
                    str(case_id)
                )

        elif isinstance(case, str):

            retrieved_case_ids.add(case)

    if not retrieved_case_ids:
        return []

    # ---------------------------------
    # 第三步：读取已核验措施
    # ---------------------------------

    all_solutions = localize_solutions(load_solutions())

    # 只保留检索案例对应的措施
    retrieved_solutions = [
        item
        for item in all_solutions
        if str(item["case_id"]) in retrieved_case_ids
    ]

    # ---------------------------------
    # 第四步：措施去重
    # ---------------------------------

    retrieved_solutions = remove_duplicates(
        retrieved_solutions
    )

    # ---------------------------------
    # 第五步：判断适用条件
    # ---------------------------------

    candidates = []

    excluded = []

    for solution in retrieved_solutions:

        judgment = check_conditions(
            solution,
            case_features
        )

        condition_status = judgment["status"]

        note = judgment["note"]

        result = {
            "remedy_id": solution["remedy_id"],
            "remedy_text": solution["remedy_text"],
            "condition": solution["condition"],
            "source": (
                f'{solution["case_id"]} / '
                f'{solution["source_ref"]}'
            ),
            "evidence": solution["evidence"],
            "status": condition_status,
            "note": note
        }

        # 满足条件：进入候选方案
        if condition_status == "satisfied":

            candidates.append(result)

        # 条件未知：保留条件分支
        elif condition_status == "unknown":

            result["note"] = (
                "该措施暂不能确定是否适用。"
                "若满足以下条件，则可考虑采用："
                + str(solution["condition"])
                + "。"
                + note
            )

            candidates.append(result)

        # 不满足条件：排除
        elif condition_status == "unsatisfied":

            excluded.append(result)

    # ---------------------------------
    # 第六步：检查明确登记的互斥措施
    # ---------------------------------

    conflict_pairs = case_features.get(
        "conflict_pairs",
        []
    )

    conflict_ids, conflict_records = check_conflicts(
        candidates,
        conflict_pairs
    )

    final_candidates = []

    for item in candidates:

        if item["remedy_id"] in conflict_ids:

            item["note"] += (
                "该措施与其他候选措施存在明确冲突，"
                "不自动组合，需人工审核。"
            )

            excluded.append(item)

        else:

            final_candidates.append(item)

    # ---------------------------------
    # 第七步：组织候选方案输出
    # ---------------------------------

    final_results = []

    for index, item in enumerate(final_candidates, 1):

        final_results.append({
            # 本次分析生成的候选方案编号
            "candidate_id": f"C{index}",

        # 来源历史案例
            "source_case_id": item["source"].split(" / ")[0],

        # 来源历史措施编号
            "source_remedy_id": item["remedy_id"],
            "remedy_text": item["remedy_text"],
            "remedy_text_en": item.get("remedy_text_en", ""),

            "condition": item["condition"],
            "condition_en": item.get("condition_en", ""),

            "source": item["source"],
            "evidence": item["evidence"],
            "status": item["status"],

            "note": item["note"]

        })

    # ---------------------------------
    # 第八步：记录方案缺口
    # ---------------------------------

    if not retrieved_solutions:

        print(
            "未找到与检索案例对应的 verified 措施。"
        )

    if conflict_records:

        print(
            "发现互斥措施，需要人工审核：",
            conflict_records
        )

    if not final_results:
        # 不返回空：给出可解释的诊断，说明为何没有方案以及下一步建议。
        # kind="diagnostic" 供前端区分渲染，避免页面出现空白。
        matched_ids = ", ".join(sorted(retrieved_case_ids)[:5]) or "无"
        final_results = [{
            "kind": "diagnostic",
            "candidate_id": "DIAG-0",
            "remedy_text": (
                "当前检索到的历史案例尚未登记可复用的已核验裁判措施，"
                "因此无法给出具体的候选方案。"
            ),
            "condition": "—",
            "source": matched_ids,
            "evidence": "",
            "status": "unavailable",
            "note": (
                "本次命中的案例编号：" + matched_ids + "。"
                "这些案例在措施库(solutions.jsonl)中没有 status=verified 的记录，"
                "或已登记措施经条件判断后不适用。"
                "建议：补充这些案例的原文与裁判措施并核验后，"
                "系统即可自动生成候选方案；也可改用「BM25扩展搜索」召回更多相关案例。"
            ),
        }]

    return final_results
