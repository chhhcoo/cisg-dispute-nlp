"""TextRank 抽取式摘要 + 章节总结。负责人：A

只抽原文句子并标注出处，不新增事实；作者对案例的评论与裁判事实
混在同一文档里时也只做原句抽取，由人工审核区分。
"""

import math
from collections import Counter

from .keywords import _tokenize
from .preprocessing import (
    _PAGE_MARKER_RE,
    _is_heading_line,
    _strip_heading_prefix,
    clean_text,
    split_sections,
)

_SENT_END_CHARS = ".!?。！？；;"
# 中文标点后紧跟文字也应断句；英文标点仍需后接空白，避免小数/缩写误切
_CN_END_CHARS = "。！？；"
_EN_END_CHARS = ".!?;"
_LOC_SEPARATOR = " · "


def _emit_sentence(sentence, page, section, out):
    sentence = sentence.strip()
    if len(sentence) < 4:
        return
    if page is not None:
        loc = "p.%d" % page
        if section and section != "全文":
            loc += _LOC_SEPARATOR + section
    else:
        loc = section or "全文"
    out.append({"sentence": sentence, "source_loc": loc})


def _split_sentences(text):
    """按句末标点切句，同时跟踪页码与章节，供 source_loc 使用。"""
    out = []
    page, section, buf = None, "全文", ""

    def flush():
        nonlocal buf
        if buf.strip():
            _emit_sentence(buf, page, section, out)
        buf = ""

    for raw_line in clean_text(text).split("\n"):
        line = raw_line.strip()
        if not line:
            flush()
            continue
        marker = _PAGE_MARKER_RE.match(line)
        if marker:
            flush()
            page = int(marker.group(1))
            continue
        if _is_heading_line(line):
            flush()
            section = _strip_heading_prefix(line) or "全文"
            continue

        buf = (buf + " " + line).strip() if buf else line
        while buf:
            cut = None
            for i, char in enumerate(buf):
                if char not in _SENT_END_CHARS:
                    continue
                if char in _CN_END_CHARS:
                    cut = i  # 中文标点直接断句，不要求后接空白
                    break
                if i == len(buf) - 1 or buf[i + 1].isspace():
                    cut = i  # 英文标点仍需后接空白
                    break
            if cut is None:
                break
            _emit_sentence(buf[: cut + 1], page, section, out)
            buf = buf[cut + 1 :].strip()
    flush()
    return out


def _cosine(left, right):
    common = set(left) & set(right)
    if not common:
        return 0.0
    dot = sum(left[t] * right[t] for t in common)
    norm_l = math.sqrt(sum(v * v for v in left.values()))
    norm_r = math.sqrt(sum(v * v for v in right.values()))
    return dot / (norm_l * norm_r) if norm_l and norm_r else 0.0


def _textrank_scores(sentences):
    tokens = [Counter(_tokenize(item["sentence"])) for item in sentences]
    n = len(sentences)
    sim = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            value = _cosine(tokens[i], tokens[j])
            sim[i][j] = sim[j][i] = value

    try:
        import networkx as nx

        graph = nx.Graph()
        graph.add_nodes_from(range(n))
        for i in range(n):
            for j in range(i + 1, n):
                if sim[i][j] > 0:
                    graph.add_edge(i, j, weight=sim[i][j])
        pagerank = nx.pagerank(graph, alpha=0.85, weight="weight")
        return [pagerank[i] for i in range(n)]
    except Exception:
        pass

    # 回退：纯 Python 幂迭代
    scores = [1.0] * n
    for _ in range(60):
        updated = []
        for i in range(n):
            total = sum(sim[i][j] * scores[j] for j in range(n))
            denom = sum(sim[i])
            updated.append(0.15 + (0.85 * total / denom if denom else 0.0))
        if max(abs(updated[i] - scores[i]) for i in range(n)) < 1e-6:
            return updated
        scores = updated
    return scores


def summarize(text, ratio=0.2):
    """返回 [dict(sentence, source_loc), ...]，按原文顺序输出。"""
    sentences = _split_sentences(text)
    if not sentences:
        return []
    n = len(sentences)
    if ratio <= 0:
        keep = 1
    elif ratio >= 1:
        keep = n
    else:
        keep = max(1, min(n, math.ceil(n * ratio)))

    scores = _textrank_scores(sentences)
    ranked = sorted(range(n), key=lambda i: (-scores[i], i))[:keep]
    return [
        {
            "sentence": sentences[i]["sentence"],
            "source_loc": sentences[i]["source_loc"],
        }
        for i in sorted(ranked)
    ]


def summarize_sections(text, ratio=0.2):
    """章节总结：逐章调用 summarize，返回 [{title, source_loc, sentences}, ...]。"""
    result = []
    for section in split_sections(text):
        if not section["text"].strip():
            continue
        sentences = summarize(section["text"], ratio)
        for item in sentences:
            if not item["source_loc"] or item["source_loc"] == "全文":
                item["source_loc"] = section["source_loc"]
        result.append(
            {
                "title": section["title"],
                "source_loc": section["source_loc"],
                "sentences": sentences,
            }
        )
    return result
