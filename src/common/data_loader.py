"""统一案例读取。负责人：A

读取 data/processed/cases.jsonl 与 solutions.jsonl，向 B / C 提供一致的数据访问接口。
"""


def load_cases(path):
    """返回案例字典列表（按 case_id 索引）。"""
    raise NotImplementedError("A：待实现")


def load_solutions(path):
    """返回措施字典列表（按 case_id 关联）。"""
    raise NotImplementedError("A：待实现")
