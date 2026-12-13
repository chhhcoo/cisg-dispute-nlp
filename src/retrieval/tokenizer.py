"""Bilingual tokenization (English + Chinese); preserves negation, numbers and articles.

English behaviour is unchanged from the original implementation. Chinese text is
tokenized by whole-word matching against the CISG domain dictionary first, with
2-gram fallback for any remaining span, so the same terms feed BM25 indexing and
Chinese case-feature extraction.
"""
import re
import unicodedata

from src.extraction.domain_dictionary import TERMS

_EN_RE = re.compile(r"[a-z]+(?:'[a-z]+)?|\d+(?:\.\d+)?")
_CJK_RE = re.compile(r"[\u3400-\u9fff]+")

# 单字停用词：用于在 2-gram 兜底时过滤无实义组合
_CN_STOP = set(
    "的了和与及或在是有也都不而并且为对以从到将被把这那其此该等中上下内外"
    "年月日第条款项案本按经由于所可未已无一至百千万"
)

# 常见裁判/程序/救济词，补充领域词典未覆盖的高频表达
_EXTRA_CN = [
    "买方", "卖方", "货物", "合同", "交付", "付款", "通知", "解除",
    "损害赔偿", "根本违约", "质量瑕疵", "争议焦点", "合理时间", "迟延交货",
    "货物不符", "减价", "返还", "预付款", "利息", "违约金", "仲裁条款",
    "不可抗力", "举证责任", "风险转移", "检验报告", "中止履行", "公约",
    "国际货物销售", "合同无效", "宣告合同无效", "替代交易", "宽限期",
]


def _cn_terms():
    """Extract Chinese terms from 'English | 中文' dictionary entries."""
    terms = list(_EXTRA_CN)
    for entry in TERMS or []:
        if not isinstance(entry, str) or "|" not in entry:
            continue
        cn = entry.split("|", 1)[1].strip()
        for part in cn.split("/"):
            word = part.strip()
            if word and re.fullmatch(r"[\u3400-\u9fff]+", word):
                terms.append(word)
    # 长词优先，避免“合同”先于“合同解除”命中
    return sorted(set(terms), key=len, reverse=True)


_CN_TERMS = _cn_terms()


def _tokenize_cn(seq):
    """Whole-word domain terms first, 2-gram fallback for the rest."""
    out, i = [], 0
    length = len(seq)
    while i < length:
        hit = None
        for term in _CN_TERMS:
            if seq.startswith(term, i):
                hit = term
                break
        if hit:
            out.append(hit)
            i += len(hit)
            continue
        j = i + 1
        while j < length and not any(seq.startswith(t, j) for t in _CN_TERMS):
            j += 1
        chunk = seq[i:j]
        for k in range(len(chunk) - 1):
            gram = chunk[k:k + 2]
            if gram[0] not in _CN_STOP and gram[1] not in _CN_STOP:
                out.append(gram)
        i = j
    return out


def tokenize(text):
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    norm = unicodedata.normalize("NFKC", text).lower().replace("’", "'")
    tokens = _EN_RE.findall(norm)
    for seq in _CJK_RE.findall(norm):
        tokens.extend(_tokenize_cn(seq))
    return tokens


# 中文术语 -> 英文对应词：案例库以英文为主，中文查询需此映射才能命中实质案例。
# 来自领域词典的 "en | 中文" 条目（含 / 分隔的多个中文译法）。
def _build_zh2en():
    mapping = {}
    for entry in TERMS or []:
        if not isinstance(entry, str) or "|" not in entry:
            continue
        en, zh = entry.split("|", 1)
        en = en.strip()
        if not re.search(r"[A-Za-z]", en):
            continue
        for part in zh.split("/"):
            word = part.strip()
            if re.fullmatch(r"[\u3400-\u9fff]{2,}", word):
                mapping[word] = en
    return mapping


_ZH2EN = _build_zh2en()


def bilingual_terms(tokens):
    """给定中文/混合 token，返回其英文对应词（用于跨语言检索扩展）。

    只映射领域词典里明确登记的术语，不做机器翻译；返回顺序稳定、去重。
    """
    extra = []
    for token in tokens or []:
        en = _ZH2EN.get(str(token).strip())
        if en:
            extra.extend(tokenize(en))
    return list(dict.fromkeys(extra))


def zh_en_mapping(tokens):
    """返回 {中文术语: [英文检索词]}，用于把命中案例的英文词反查回中文术语。"""
    mapping = {}
    for token in tokens or []:
        en = _ZH2EN.get(str(token).strip())
        if en:
            mapping[str(token).strip()] = tokenize(en)
    return mapping
