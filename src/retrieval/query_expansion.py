"""Explicit local pretrained vectors; auditable M2/M3 expansion."""
import re
from src.extraction.domain_dictionary import TERMS

DEFAULT_GROUPS = {
    "quality": ["defective","defects","defect","faulty","damaged","contaminated","contamination","counterfeit","quality","conformity",
                "瑕疵","质量","不符","缺陷","损坏","污染"],
    "delivery": ["delivery","delay","delayed","late","shipment","shipping",
                 "迟延","延迟","交货","送货","交付"],
    "notice": ["notice","notification","notify","notified","inspection","inspect",
               "通知","检验","检验人","告知"],
    "remedy": ["refund","replacement","replace","repair","damages","reduction",
               "减价","退款","返还","修理","更换","损害赔偿","解除合同"],
}
PROTECTED = set("not no never without neither nor buyer seller claimant respondent article articles denied rejected".split())


def _dictionary_expand(tokens, top_k, groups):
    """离线近义词扩展：同一领域组内的词互为近义词。

    不依赖外部词向量文件，供无 model 时回退使用，保证扩展搜索开箱即用。
    返回与词向量路径相同结构的 audit，便于实验记录。
    """
    domain = {w: g for g, words in (groups or DEFAULT_GROUPS).items() for w in words}
    group_words = {}
    for g, words in (groups or DEFAULT_GROUPS).items():
        group_words[g] = list(dict.fromkeys(words))
    original, used, audit = set(tokens), set(), []
    for seed in dict.fromkeys(tokens):
        g = domain.get(seed)
        if not g or seed in PROTECTED:
            continue
        count = 0
        for term in group_words[g]:
            reason = "accepted"
            if term == seed:
                reason = "self"
            elif term in PROTECTED:
                reason = "protected"
            elif term in original or term in used:
                reason = "duplicate"
            elif count >= top_k:
                reason = "top_k_limit"
            accepted = reason == "accepted"
            audit.append({
                "source": seed, "term": term if reason != "self" else None,
                "sim": 1.0 if accepted else None, "accepted": accepted,
                "reason": reason,
            })
            if accepted:
                used.add(term)
                count += 1
    return audit


def load_vectors(path, model_format="word2vec-text"):
    from gensim.models import KeyedVectors
    if model_format == "fasttext-bin":
        from gensim.models.fasttext import load_facebook_vectors
        return load_facebook_vectors(str(path))
    if model_format not in {"word2vec-text","word2vec-bin"}:
        raise ValueError("Unsupported vector format")
    return KeyedVectors.load_word2vec_format(str(path),binary=model_format=="word2vec-bin")


def expand_query(tokens, top_k=5, threshold=0.75, *, model=None, domain_filter=True, groups=None):
    if top_k < 1 or not 0 <= threshold <= 1:
        raise ValueError("Invalid expansion parameters")
    # 无词向量模型时，回退到领域词典近义词扩展（开箱即用）。
    if model is None:
        return _dictionary_expand(tokens, top_k, groups)
    domain = {w:g for g,words in (groups or DEFAULT_GROUPS).items() for w in words}
    # C 的 TERMS 既可能是 dict（term->category），也可能是 list（"en | 中文"）。
    # 两种形态都兼容，避免 M2/M3 因队友词典格式不同而崩溃。
    if isinstance(TERMS, dict):
        domain.update({w:g for w,g in TERMS.items() if isinstance(w,str) and isinstance(g,str)})
    else:
        for entry in TERMS or []:
            if not isinstance(entry,str):
                continue
            parts=[p.strip() for p in entry.split("|",1)]
            if len(parts)==2 and parts[0]:
                domain.setdefault(parts[0].lower(),"domain")
    original, used, audit = set(tokens), set(), []
    for seed in dict.fromkeys(tokens):
        if seed not in domain or seed in PROTECTED:
            continue
        try:
            candidates = model.most_similar(seed,topn=max(20,top_k*4))
        except KeyError:
            audit.append({"source":seed,"term":None,"sim":None,"accepted":False,"reason":"OOV"})
            continue
        count = 0
        for term, sim in candidates:
            reason = "accepted"
            if not re.fullmatch("[a-z]+",term): reason="invalid_token"
            elif term in PROTECTED: reason="protected"
            elif term in original or term in used: reason="duplicate"
            elif sim < threshold: reason="below_threshold"
            elif domain_filter and domain.get(term)!=domain[seed]: reason="domain_mismatch"
            elif count>=top_k: reason="top_k_limit"
            accepted = reason=="accepted"
            audit.append({"source":seed,"term":term,"sim":float(sim),"accepted":accepted,"reason":reason})
            if accepted:
                used.add(term)
                count+=1
    return audit
