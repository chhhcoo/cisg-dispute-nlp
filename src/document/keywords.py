"""章节TF-IDF，按领域概念合并词形。原文关键词接口和中文导读共用一份得分。"""

import math
import re
from collections import Counter

from src.extraction.terms import ranked_terms, residual_words, topics

from .preprocessing import _PAGE_MARKER_RE, clean_text, split_sections


def _tokenize(text):
    # TextRank 用于计算原句相似度。不能把孤立的中文二元组显示成关键词。
    from src.extraction.terms import _STOP

    labels = topics(text)
    tokens = [word for word in re.findall(r"[a-z]{4,}", text.lower()) if word not in _STOP]
    for span in re.findall(r"[\u3400-\u9fff]{2,}", text):
        tokens.extend(span[i : i + 2] for i in range(len(span) - 1))
    return labels * 2 + tokens


def keyword_details(text, top_k=10, sections=None):
    text = _PAGE_MARKER_RE.sub(" ", clean_text(text))
    if not text or top_k <= 0:
        return []
    docs = [s["text"] for s in (sections or split_sections(text)) if s["text"].strip()] or [text]
    rows = ranked_terms(text, docs)
    # 文档主题稀少时用正文名词和重复专名补充，禁用二元组凑数。
    if len(rows) < top_k:
        counts = Counter(residual_words(text))
        df = Counter()
        for doc in docs:
            df.update(set(residual_words(doc)))
        used = {r["label"] for r in rows}
        skip = {
            x.lower()
            for x in ("REASONING", "ANALYSIS", "CONCLUSION", "SUMMARY", "ABSTRACT", "EVIDENCE")
        }
        for term, n in counts.most_common():
            if term in used or term in skip or (term.isascii() and n < 2 and rows):
                continue
            idf = 1 + math.log((len(docs) + 1) / (df.get(term, 1) + 1))
            rows.append(
                dict(
                    label=term,
                    group="原文词",
                    forms=[term],
                    count=n,
                    score=round(min(0.17, 0.05 * (1 + math.log(n)) * idf), 4),
                )
            )
            if len(rows) >= top_k:
                break
    return sorted(rows, key=lambda x: -x["score"])[:top_k]


def extract_keywords(text, top_k=10):
    rows = keyword_details(text, top_k)
    return [
        (("CISG" if r["forms"][0].lower() == "cisg" else r["forms"][0].lower()), r["score"])
        for r in rows
    ]
