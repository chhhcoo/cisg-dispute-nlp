"""TF-IDF 关键词提取。负责人：A

只做关键词展示，不单独做“实体”模块：人名、机构名、条款号等
作为词条的一部分直接进入关键词列表，保持与前端截图一致。
"""

import math
import re
from collections import Counter

from .preprocessing import _PAGE_MARKER_RE, clean_text, split_sections

_EN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]{1,}")
_CJK_RE = re.compile(r"[\u3400-\u9fff]+")
_ARTICLE_RE = re.compile(r"第[一二三四五六七八九十百\d]+条")
# 轻量领域词表：优先整词命中，避免“争议焦点”被切成无意义 2-gram
_DOMAIN_TERMS = (
    "争议焦点", "合同解除", "质量瑕疵", "根本违约", "合理时间", "瑕疵担保",
    "风险转移", "买方", "卖方", "货物", "合同", "通知", "交付", "解除",
    "条款", "公约", "损害赔偿", "中止履行", "货款",
)

_STOP_EN = set(
    """
    a an the and or but if then than that this these those is are was were be been
    being have has had do does did of in on at to for from by with without under
    over into about as also not no nor so such it its their our your his her they
    them he she we you i will would can could may might must shall should which
    who whom whose what when where why how all any each every more most other some
    only very just said says according
    """.split()
)
_STOP_CN = set(
    """
    的 了 和 与 及 或 在 是 有 也 都 而 但 并 且 为 对 以 从 到 将 被 把 这 那
    其 此 该 等 中 上 下 内 外 年 月 日 第 条 款 项 案 例 本 按 经 于 由 因 所
    可 不 未 已 无 一 二 三 四 五 六 七 八 九 十
    """.split()
)


def _tokenize(text):
    """英文词 + 中文 2-gram（短中文串整词保留），自带停用词过滤。"""
    text = _PAGE_MARKER_RE.sub(" ", clean_text(text)).lower()
    tokens = []
    for match in _EN_WORD_RE.finditer(text):
        word = match.group(0).strip("'-")
        if len(word) >= 2 and word not in _STOP_EN:
            tokens.append(word)

    for match in _ARTICLE_RE.finditer(text):
        tokens.append(match.group(0))
    text = _ARTICLE_RE.sub(" ", text)

    for seq in _CJK_RE.findall(text):
        i = 0
        while i < len(seq):
            hit = None
            for term in _DOMAIN_TERMS:
                if seq.startswith(term, i):
                    hit = term
                    break
            if hit:
                if hit not in _STOP_CN:
                    tokens.append(hit)
                i += len(hit)
                continue
            # 未命中领域词的连续片段用 2-gram 兜底
            j = i + 1
            while j < len(seq) and not any(
                seq.startswith(term, j) for term in _DOMAIN_TERMS
            ):
                j += 1
            chunk = seq[i:j]
            for k in range(len(chunk) - 1):
                gram = chunk[k : k + 2]
                if gram not in _STOP_CN:
                    tokens.append(gram)
            i = j
    return tokens


def _tfidf_manual(text):
    """纯标准库 TF-IDF：以章节为伪文档计算 IDF，全文计算 TF。"""
    docs = [s["text"] for s in split_sections(text) if s["text"].strip()] or [text]
    doc_tokens = [_tokenize(doc) for doc in docs]
    n_docs = len(doc_tokens)
    df = Counter()
    for tokens in doc_tokens:
        df.update(set(tokens))
    idf = {term: math.log((n_docs + 1) / (cnt + 1)) + 1 for term, cnt in df.items()}

    tf = Counter(_tokenize(text))
    return {term: cnt * idf.get(term, 1.0) for term, cnt in tf.items() if cnt}


def _tfidf_sklearn(text):
    """若已安装 scikit-learn，用它计算同一套 TF-IDF；失败则由调用方回退。"""
    from sklearn.feature_extraction.text import TfidfVectorizer

    docs = [s["text"] for s in split_sections(text) if s["text"].strip()] or [text]
    vectorizer = TfidfVectorizer(
        tokenizer=_tokenize, token_pattern=None, lowercase=False, min_df=1
    )
    vectorizer.fit(docs)
    names = vectorizer.get_feature_names_out()
    row = vectorizer.transform([clean_text(text)]).toarray()[0]
    return {name: float(weight) for name, weight in zip(names, row) if weight > 0}


def extract_keywords(text, top_k=10):
    """返回 [(词, 权重), ...]，权重降序。"""
    text = clean_text(text)
    if not text or top_k <= 0:
        return []
    try:
        scores = _tfidf_sklearn(text)
    except Exception:
        scores = _tfidf_manual(text)

    items = []
    for term, weight in scores.items():
        if weight <= 0:
            continue
        # 中文四字短语更接近关键词展示效果，给一点固定加成（不改 TF-IDF 计算）
        if re.fullmatch(r"[\u3400-\u9fff]{4,}", term):
            weight *= 1.15
        items.append(("CISG" if term == "cisg" else term, round(weight, 4)))
    items.sort(key=lambda item: (-item[1], item[0]))
    return items[:top_k]
