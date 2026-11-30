"""词向量语义查询扩展。负责人：B

FastText/Word2Vec 近邻 → 领域词表过滤 → 低权重计分（M2/M3）。
返回扩展词及相似度，供网页展示。
"""


def expand_query(tokens, top_k=5, threshold=0.75):
    """返回 [dict(term, sim, accepted)]。"""
    raise NotImplementedError("B：待实现")
