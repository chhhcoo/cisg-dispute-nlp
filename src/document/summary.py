"""TextRank 抽取式摘要 + 章节总结。负责人：A

只抽原文句子并标注出处，不新增事实；作者对案例的评论与裁判事实
混在同一文档里时也只做原句抽取，由人工审核区分。
"""

import math
import re
from collections import Counter, defaultdict, deque
from heapq import nlargest

from .keywords import _tokenize
from .preprocessing import (
    _PAGE_MARKER_RE,
    _is_heading_line,
    _strip_heading_prefix,
    clean_text,
    split_sections,
)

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
    # Art. 39、公司后缀、缩写地名等不构成独立句子。
    abbreviation = re.compile(
        r"(?:\b(?:arts?|sec|nos?|para|vs?|ltd|inc|co|mr|mrs|dr)|(?:\b[a-z]\.)+[a-z])\.$", re.I
    )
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

        # 逐行线性扫描；保留 PDF 换行处未结束的句子。
        begin = 0
        for match in re.finditer(r"[。！？；؟]|[.!?;](?=\s|$)", line):
            end = match.end()
            if match.group() == "." and abbreviation.search(line[max(0, end - 16) : end]):
                continue
            fragment = line[begin:end].strip()
            buf = (buf + " " + fragment).strip() if buf else fragment
            flush()
            begin = end
        tail = line[begin:].strip()
        if tail:
            buf = (buf + " " + tail).strip() if buf else tail
    flush()
    return out


def _textrank_scores(sentences):
    """短文使用完整相似度图，长文仅保留共享词项的近邻，避免建立稠密方阵。"""
    n = len(sentences)
    if n < 2:
        return [1.0] * n
    tokens = [Counter(_tokenize(s["sentence"])) for s in sentences]
    norms = [math.sqrt(sum(v * v for v in row.values())) or 1.0 for row in tokens]
    links = [{} for _ in sentences]
    postings = defaultdict(lambda: deque(maxlen=32 if n > 160 else None))
    for i, row in enumerate(tokens):
        products = Counter()
        for term, freq in row.items():
            for j, other in postings[term]:
                products[j] += freq * other
            postings[term].append((i, freq))
        pairs = ((weight / (norms[i] * norms[j]), j) for j, weight in products.items())
        for value, j in nlargest(12, pairs) if n > 160 else pairs:
            links[i][j] = links[j][i] = value
    # 对称加权图上的 PageRank。无边节点的分数均摊给所有句子。
    sums = [sum(row.values()) for row in links]
    scores = [1.0 / n] * n
    for _ in range(60):
        missing = sum(scores[i] for i, total in enumerate(sums) if not total)
        updated = [(0.15 + 0.85 * missing) / n] * n
        for i, row in enumerate(links):
            if row:
                amount = 0.85 * scores[i] / sums[i]
                for j, value in row.items():
                    updated[j] += amount * value
        if sum(abs(a - b) for a, b in zip(scores, updated)) < 1e-6:
            return updated
        scores = updated
    return scores


def grouped_summary(text, language, ratio=0.2, limit=18):
    """展示层按语种独立抽句，每组至少保留一句，重复页眉只出现一次。"""
    groups = defaultdict(list)
    seen = set()
    for item in _split_sentences(text):
        sentence = item["sentence"]
        key = "".join(sentence.casefold().split())
        if key in seen or not any(c.isalpha() for c in sentence):
            continue
        seen.add(key)
        lang = language(sentence)
        groups[lang].append({**item, "language": lang})
    selected = []
    for group in groups.values():
        keep = min(limit, max(1, math.ceil(len(group) * ratio)))
        scores = _textrank_scores(group)
        ranked = sorted(range(len(group)), key=lambda i: (-scores[i], i))[:keep]
        selected.extend(group[i] for i in sorted(ranked))
    return selected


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
