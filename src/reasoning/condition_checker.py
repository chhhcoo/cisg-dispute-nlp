"""三值条件判断与约束检查。负责人：C

状态：满足 / 不满足 / 未知；缺关键事实时保留条件分支，不强行组合。
"""

SATISFIED, UNSATISFIED, UNKNOWN = "satisfied", "unsatisfied", "unknown"


def check_conditions(remedy, case_features):
    raise NotImplementedError("C：待实现")
