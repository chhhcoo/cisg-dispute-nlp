"""案情要素、检索词与原文证据。证据偏移始终相对原始输入。"""

import re
from collections import Counter

from .terms import WEAK, mentions, ranked_terms, residual_words

_TIME = re.compile(
    r"(?<![a-z])(?:\d+|one|two|three|four|five|six|seven|ten)\s*(?:days?|weeks?|months?|years?)\b|[零一二三四五六七八九十百\d]+\s*(?:个?月|天|日|周|年)|合理时间|合理期间|合理期限",
    re.I,
)
_NEG = re.compile(
    r"(?<![a-z])(?:not|no|never|without|denied|rejected|neither|nor)(?![a-z])|没有|未曾|未能|未|拒绝|否认|并非|不曾|从未|并未|不(?=同意|承认|存在|承担|接受|付款|支付|交货|构成)",
    re.I,
)
_SENT = re.compile(r".+?(?:[!?。！？；;\n]+|(?<!\b[Aa]rt)\.(?=\s|$)|\Z)", re.S)
_KIND = {"主体": "role", "争议": "issue", "救济": "remedy_mention", "条款": "article"}


# 扩展模式仍使用原始检索词。展示主题与时间、否定等定位信息分别保存。
def extract_case_features(text):
    if not isinstance(text, str) or not re.search(r"[A-Za-z\u3400-\u9fff]", text):
        return {"ok": False, "error": "请输入中文或英文案情，至少写明一项争议事实。"}
    evidence, facts, terms = [], [], []
    for sentence in _SENT.finditer(text):
        raw = sentence.group()
        hits = [(_KIND.get(group, "domain_term"), m, label) for label, group, m in mentions(raw)]
        for field, pattern in (("time", _TIME), ("negation", _NEG)):
            hits.extend((field, m, m.group()) for m in pattern.finditer(raw))
        if not hits:
            continue
        facts.append(raw.strip())
        for field, m, label in sorted(hits, key=lambda h: h[1].start()):
            evidence.append(
                {
                    "field": field,
                    "text": m.group(),
                    "label": label,
                    "start": sentence.start() + m.start(),
                    "end": sentence.start() + m.end(),
                    "context": raw.strip(),
                }
            )
            if field != "time":
                terms.append(m.group().lower())
    ranked = ranked_terms(text)
    highlights = [x for x in ranked if x["label"] not in WEAK]
    if len(highlights) < 2:
        terms.extend(t for t, _ in Counter(residual_words(text)).most_common(8))
    return {
        "keywords": list(dict.fromkeys(terms)),
        "topics": highlights[:12],
        "facts": facts,
        "evidence": evidence,
        "text": text,
        "notes": "要素对应原文表述，否定和时间关系请结合上下文核对。",
    }
