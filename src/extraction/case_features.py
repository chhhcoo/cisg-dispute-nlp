"""Bilingual rule extraction (English + Chinese). Facts are source sentences, not legal conclusions."""
import re
from src.retrieval.tokenizer import tokenize, _EXTRA_CN, zh_en_mapping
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
    top_keywords = _rank_keywords(evidence, keywords, top_n=5)
    # 面向中文用户：英文案情的展示词翻成中文术语；仅影响展示，keywords 全文仍供检索
    from src.reasoning.zh_localize import localize_display_keywords
    top_keywords = localize_display_keywords(top_keywords)
    return {"keywords": keywords, "top_keywords": top_keywords,
            "facts": facts, "evidence": evidence,
            "text": text, "notes": "facts 为原文事实或主张句；缺失条件与诉求未推断。"}


# 展示用关键词：按领域重要性排序，只取前 N 个。
# 检索仍使用完整的 keywords 字段，本字段只供前端摘要展示，不影响召回。
_FIELD_WEIGHT = {
    "issue": 3.0,
    "remedy_mention": 3.0,
    "domain_term": 2.0,
    "article": 1.2,
    "time": 1.0,
    "negation": 0.5,
    "role": 0.2,
}

# 只有争议/救济/术语/条款四类命中才作为"核心关键词"展示。
# 角色词几乎每案必现，没有区分度，不再占用展示位。
_DISPLAY_FIELDS = {"issue", "remedy_mention", "domain_term", "article"}

# 跨案例高频的通用词：展示层排除，检索层仍保留，不影响召回。
_DISPLAY_STOP = {
    "买方", "卖方", "申请人", "被申请人", "原告", "被告", "双方", "一方",
    "当事人", "本案", "合同", "货物", "公司", "签订", "交付", "支付",
    "约定", "主张", "要求", "认为", "表示", "发出", "通知", "请求", "拒绝",
    "case", "contract", "goods", "company", "parties", "buyer", "seller",
    "claimant", "respondent", "plaintiff", "defendant", "court",
}

# 领域短语词表：来自领域词典的中文侧 + tokenizer 的补充词。
# 整词优先于正则碎片——"迟延交货/货物不符"比"迟延/不符"更能说明案件。
def _domain_terms():
    terms = set(_EXTRA_CN)
    for entry in TERMS or []:
        if not isinstance(entry, str):
            continue
        for part in entry.split("|")[:1] if "|" not in entry else entry.split("|")[1:]:
            word = part.strip()
            if re.fullmatch(r"[\u3400-\u9fff]{2,}", word):
                terms.add(word)
    return {w for w in terms if w not in _DISPLAY_STOP}


_DOMAIN_TERMS = _domain_terms()


def _is_generic(word):
    w = str(word or "").strip().lower()
    return not w or w in STOP or w in _DISPLAY_STOP


def _rank_keywords(evidence, keywords, top_n=5):
    """挑最能描述案件的 3-5 个领域关键词（最多 5 个）。

    排序原则（优先级从高到低）：
    1. 领域整词优先：迟延交货/质量瑕疵/预付款 这类短语胜过 迟延/瑕疵 这类碎片；
       整词会把其碎片（"瑕疵"→"质量瑕疵"）的得分吸收，而不是让碎片占位；
    2. 争议与救济类（issue/remedy_mention）权重高于时间/条款等一般要素；
    3. 词越长、出现次数越多，越靠前；
    4. 过滤买方/卖方/合同等跨案例高频泛词。
    检索完全不使用本字段；本函数只决定报告里"核心关键词"如何展示。
    """
    frag_scores = {}
    for item in evidence or []:
        if item.get("field") not in _DISPLAY_FIELDS:
            continue
        word = (item.get("text") or "").strip()
        if _is_generic(word):
            continue
        weight = _FIELD_WEIGHT.get(item.get("field"), 0.8)
        frag_scores[word] = frag_scores.get(word, 0.0) + weight

    # 领域整词：把自身及子串碎片的得分合并，短语越长加成越高
    pool = []
    consumed = set()
    for word in keywords or []:
        if word not in _DOMAIN_TERMS or _is_generic(word) or len(word) < 2:
            continue
        score = 2.0 + len(word) * 0.3
        for frag, frag_score in frag_scores.items():
            if frag == word or frag in word:
                score += frag_score
                consumed.add(frag)
        pool.append((word, score, 1))

    # 未被任何整词吸收的碎片保留（如"解除"），但排在整词之后
    for word, score in frag_scores.items():
        if word not in consumed:
            pool.append((word, score, 0))

    pool.sort(key=lambda row: (-row[2], -row[1], -len(row[0]), row[0]))
    ranked = [w for w, _, _ in pool[:top_n]]

    # 兜底：几乎没有领域词时用较长的分词补足，仍过滤泛词
    if len(ranked) < 2:
        for word in keywords or []:
            if len(ranked) >= top_n:
                break
            if _is_generic(word) or word in ranked or len(word) < 2:
                continue
            ranked.append(word)

    return ranked[:top_n]


def keywords_from_matches(features, results, top_n=5):
    """按"实际命中案例的检索词"反查中文术语，作为报告展示关键词。

    先用全部检索词匹配案例，再把命中案例的英文词通过领域词典反查回
    中文术语（迟延交货/货物不符等）。这样用户看到的关键词与案例卡片上的
    "命中依据"是同一批词，不再出现展示词与命中依据对不上的情况。
    无命中或无法反查时返回 None，由调用方回退到 _rank_keywords 的文本抽取结果。
    """
    if not features or not results:
        return None
    keywords = features.get("keywords") or []
    mapping = zh_en_mapping(keywords)
    # 英文 token -> 中文术语（一个英文词可能对应多个术语，取登记的术语）
    en2zh = {}
    for zh, ens in mapping.items():
        for en in ens:
            en2zh.setdefault(en, zh)

    hits = {}
    for row in results:
        for word in (row.get("matched_terms") or []):
            zh = en2zh.get(word)
            if zh and not _is_generic(zh):
                hits[zh] = hits.get(zh, 0) + 1

    if not hits:
        return None
    ranked = [w for w, _ in sorted(hits.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))]
    return ranked[:top_n] or None
