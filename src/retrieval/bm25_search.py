"""BM25 基线检索。负责人：B

M0：原始案情文本；M1：结构化字段构造查询。同一索引上对比。
"""


def search_bm25(query, index, top_k=10):
    """返回 [dict(case_id, score, matched_terms)]。"""
    raise NotImplementedError("B：待实现")
