"""三值条件判断与约束检查。负责人：C

状态：满足 / 不满足 / 未知；缺关键事实时保留条件分支，不强行组合。
"""

SATISFIED, UNSATISFIED, UNKNOWN = "satisfied", "unsatisfied", "unknown"

def check_conditions(remedy, case_features):
    remedy_id = str(remedy.get("remedy_id", ""))

    condition = str(remedy.get("condition", "")).strip()

    # 获取外部提供的条件判断结果
    judgments = case_features.get("condition_judgments", {})

    if not isinstance(judgments, dict):
        judgments = {}

    judgment = judgments.get(remedy_id, {})

    if not isinstance(judgment, dict):
        judgment = {}

    status = judgment.get("status", UNKNOWN)

    note = judgment.get("note", "")

    # 检查判断状态是否合法
    allowed_status = {
        SATISFIED,
        UNSATISFIED,
        UNKNOWN
    }

    if status not in allowed_status:

        return {
            "status": UNKNOWN,
            "note": "条件判断结果无效，暂时无法确定适用性。"
        }

    # 没有提供可靠判断结果
    if not judgment:

        return {
            "status": UNKNOWN,
            "note": (
                "目前没有经过核验的条件判断结果，"
                "不能直接认定该措施适用。"
            )
        }

    # 条件文本缺失
    if not condition:

        return {
            "status": UNKNOWN,
            "note": "历史措施未记录明确的适用条件，需要人工核实。"
        }

    # 根据已有判断结果返回三值状态
    if status == SATISFIED:

        return {
            "status": SATISFIED,
            "note": note or "已有判断结果表明，该措施的适用条件已经满足。"
        }

    elif status == UNSATISFIED:

        return {
            "status": UNSATISFIED,
            "note": note or "已有判断结果表明，该措施的适用条件不满足。"
        }

    else:

        return {
            "status": UNKNOWN,
            "note": note or "当前案件缺少必要事实，暂时无法判断该条件是否满足。"
        }
