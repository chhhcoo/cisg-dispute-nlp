"""措施数据结构。负责人：C

字段：case_id、remedy_text、condition、status（满足/不满足/未知）、evidence、source_ref。
"""

REMEDY_FIELDS = ["case_id", "remedy_id", "remedy_text", "condition", "status", "evidence", "source_ref"]
# 历史措施核验状态
VERIFIED = "verified"
UNVERIFIED = "unverified"

# 当前案件的条件判断状态
SATISFIED = "satisfied"
UNSATISFIED = "unsatisfied"
UNKNOWN = "unknown"

CONDITION_STATUSES = [
    SATISFIED,
    UNSATISFIED,
    UNKNOWN
]