"""Bilingual rule extraction (English + Chinese). Facts are source sentences, not legal conclusions."""
import re
from src.retrieval.tokenizer import tokenize
from src.extraction.domain_dictionary import TERMS

STOP = set("a an the and or to of in on at by for from with as is are was were be been "
           "it its this that these those which who has have had would could should".split())
# 英文模式保持不变，新增中文模式
PATTERNS = {
    "role": r"\b(?:buyer|seller|claimant|respondent)\b|买方|卖方|申请人|被申请人|原告|被告",
    "issue": (r"\b(?:defective|defect|damaged|contaminated|counterfeit|non[- ]conform\w*|delay\w*|late)\b"
              r"|瑕疵|不符|质量|损坏|污染|迟延|延迟|缺陷"),
    "remedy_mention": (r"\b(?:refund|replacement|repair|damages|price reduction|avoidance|termination)\b"
                       r"|减价|退款|返还|修理|更换|损害赔偿|解除合同|解除|宣告合同无效|终止"),
    "time": r"\b(?:\d+|one|two|three|six)\s+(?:days?|weeks?|months?)\b|\d+\s*(?:天|日|周|月|年)|合理时间|合理期间",
    "negation": r"\b(?:not|no|never|without|denied|rejected)\b|未|没有|拒绝|否认",
    "article": r"\b(?:article|art\.?)\s*\d+(?:\(\d+\))?(?:\([a-z]\))?|第[一二三四五六七八九十百\d]+条",
}
# 中文断句标点 + 英文，句子切分兼容中英
_SENT_RE = re.compile(r"[^.!?。！？；;\n]+(?:[.!?。！？；;]|$)")


def _domain_pattern():
    """从领域词典构造术语正则（兼容 list 'en | 中文' 与 dict 两种形态）。"""
    words = []
    if isinstance(TERMS, dict):
        words = [w for w in TERMS if isinstance(w, str) and w]
    else:
        for entry in TERMS or []:
            if not isinstance(entry, str):
                continue
            for part in entry.split("|"):
                word = part.strip()
                if word and re.search(r"[A-Za-z\u3400-\u9fff]", word):
                    words.append(word)
    words = [w for w in words if " " not in w]  # 短语留给上方模式，避免过长正则
    if not words:
        return None
    return r"(?:" + "|".join(re.escape(w) for w in sorted(set(words), key=len, reverse=True)) + r")"


def extract_case_features(text):
    # 支持中文或英文：只要含英文字母或中日韩文字即可
    if not isinstance(text, str) or not re.search(r"[A-Za-z\u3400-\u9fff]", text):
        return {"ok": False, "error": "请输入非空的中文或英文案情。"}
    evidence = []
    patterns = dict(PATTERNS)
    domain = _domain_pattern()
    if domain:
        patterns["domain_term"] = domain
    facts = []
    for sentence in _SENT_RE.finditer(text):
        value = sentence.group().strip()
        if not value:
            continue
        hits = []
        for field, pattern in patterns.items():
            for match in re.finditer(pattern, sentence.group(), re.I):
                hits.append({"field": field, "text": match.group(),
                             "start": sentence.start() + match.start(),
                             "end": sentence.start() + match.end(),
                             "context": value})
        evidence.extend(hits)
        if hits:
            facts.append(value)
    keywords = list(dict.fromkeys(w for w in tokenize(text) if w not in STOP))
    return {"keywords": keywords, "facts": facts, "evidence": evidence,
            "text": text, "notes": "facts 为原文事实或主张句；缺失条件与诉求未推断。"}
