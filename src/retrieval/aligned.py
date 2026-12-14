"""独立的双语术语BM25。只在事实和争点中匹配，不把中文导读或措施加入索引。"""

from functools import lru_cache

from src.extraction.case_features import extract_case_features
from src.extraction.terms import residual_words, topics

from .bm25_search import BM25Index
from .tokenizer import tokenize

# 相关概念只给部分分数，不能替换当事人原话，也不用于判断法律条件。
RELATED = {
    "机器故障": ("质量瑕疵", "货物不符"),
    "不可抗力条款": ("不可抗力",),
    "不可抗力": ("不可抗力条款",),
    "部分付款": ("未付款", "尾款"),
    "疫苗": ("水貂疫苗",),
    "水貂疫苗": ("疫苗",),
    "未交货": ("部分交货",),
    "质量瑕疵": ("货物不符", "质量标准"),
    "货物不符": ("质量瑕疵", "质量标准"),
    "迟延交货": ("交货期限",),
    "不符通知": ("通知", "通知期限"),
    "返还预付款": ("预付款", "返还货款"),
    "返还货款": ("返还预付款",),
    "拒付货款": ("扣留付款", "未付款"),
    "扣留付款": ("拒付货款",),
    "未付款": ("迟延付款", "拒付货款"),
    "设备": ("工业冷冻机", "口罩机"),
    "迟延付款": ("未付款",),
    "损害赔偿": ("利润损失", "经济损失"),
    "部分交货": ("数量不符",),
    "通知": ("不符通知",),
    "交货期限": ("迟延交货",),
    "仲裁条款": ("仲裁协议",),
    "仲裁协议": ("仲裁条款",),
    "质量检验": ("检验报告",),
}


def _fields(row):
    return "\n".join(row.get("facts", []) + row.get("issues", []))


def _analyze(text):
    return topics(text)


class AlignedSearch:
    def __init__(self, cases):
        self.original = tuple(cases)
        self.lexical = BM25Index(self.original)
        self.index = (
            BM25Index(self.original, analyzer=_analyze)
            if any(_analyze(_fields(c)) for c in self.original)
            else None
        )

    def explain(self, text, top_k=5, language=None):
        features = extract_case_features(text)
        if features.get("ok") is False:
            raise ValueError(features["error"])
        keys = list(dict.fromkeys(topics(text)))
        extra = list(dict.fromkeys(v for k in keys for v in RELATED.get(k, ()) if v not in keys))
        rows = []
        if keys and self.index is not None:
            scores = zip(self.index.cases, self.index.scores(keys), self.index.scores(extra))
            for case, (score, hits), (support, near) in scores:
                if not hits and not near:
                    continue
                if language and case.get("language") != language:
                    continue
                # 直接命中优先。关联词只补充小部分分数。
                value = score + 0.3 * support
                rows.append(
                    {
                        **case,
                        "score": value,
                        "matched_terms": hits,
                        "matched_expansion_terms": near,
                        "base_score": score,
                        "expansion_score": support,
                        "expansion_terms": extra,
                    }
                )
        # 陌生品名等没有对应词典项时按原词匹配，不能用“买方/合同”填满结果。
        if not keys or self.index is None:
            words = list(dict.fromkeys(residual_words(text)))[:20]
            tokens = [t for w in words for t in tokenize(w) if len(t) > 1]
            if self.index is None:
                keys, extra = [], []
            for case, (score, hits) in zip(self.lexical.cases, self.lexical.scores(tokens)):
                if score and (not language or case.get("language") == language):
                    rows.append(
                        {
                            **case,
                            "score": score,
                            "matched_terms": hits,
                            "matched_expansion_terms": [],
                            "expansion_terms": [],
                            "base_score": score,
                            "expansion_score": 0,
                        }
                    )
        rows.sort(key=lambda x: (not x["matched_terms"], -x["score"], x["case_id"]))
        return {
            "features": features,
            "results": rows[:top_k],
            "mode": "aligned",
            "expansion_audit": [],
            "query_topics": keys,
            "related": extra,
        }


@lru_cache(maxsize=1)
def get_aligned_service():
    from src.case_library import get_library

    return AlignedSearch(get_library())
