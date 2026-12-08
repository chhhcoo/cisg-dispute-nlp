"""Explicit local pretrained vectors; auditable M2/M3 expansion."""
import re
from src.extraction.domain_dictionary import TERMS

DEFAULT_GROUPS = {
    "quality": ["defective","defects","defect","faulty","damaged","contaminated","contamination","counterfeit","quality","conformity"],
    "delivery": ["delivery","delay","delayed","late","shipment","shipping"],
    "notice": ["notice","notification","notify","notified","inspection","inspect"],
    "remedy": ["refund","replacement","replace","repair","damages","reduction"],
}
PROTECTED = set("not no never without neither nor buyer seller claimant respondent article articles denied rejected".split())


def load_vectors(path, model_format="word2vec-text"):
    from gensim.models import KeyedVectors
    if model_format == "fasttext-bin":
        from gensim.models.fasttext import load_facebook_vectors
        return load_facebook_vectors(str(path))
    if model_format not in {"word2vec-text","word2vec-bin"}:
        raise ValueError("Unsupported vector format")
    return KeyedVectors.load_word2vec_format(str(path),binary=model_format=="word2vec-bin")


def expand_query(tokens, top_k=5, threshold=0.75, *, model=None, domain_filter=True, groups=None):
    if model is None:
        raise ValueError("M2/M3 require an explicit local pretrained vector model")
    if top_k < 1 or not 0 <= threshold <= 1:
        raise ValueError("Invalid expansion parameters")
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
