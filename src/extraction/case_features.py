"""B rule extraction. Facts are source sentences, not legal conclusions."""
import re
from src.retrieval.tokenizer import tokenize
from src.extraction.domain_dictionary import TERMS

STOP = set("a an the and or to of in on at by for from with as is are was were be been "
           "it its this that these those which who has have had would could should".split())
PATTERNS = {
    "role": r"\b(?:buyer|seller|claimant|respondent)\b",
    "issue": r"\b(?:defective|defect|damaged|contaminated|counterfeit|non[- ]conform\w*|delay\w*|late)\b",
    "remedy_mention": r"\b(?:refund|replacement|repair|damages|price reduction|avoidance|termination)\b",
    "time": r"\b(?:\d+|one|two|three|six)\s+(?:days?|weeks?|months?)\b",
    "negation": r"\b(?:not|no|never|without|denied|rejected)\b",
    "article": r"\b(?:article|art\.?)\s*\d+(?:\(\d+\))?(?:\([a-z]\))?",
}


def extract_case_features(text):
    if not isinstance(text, str) or not re.search(r"[A-Za-z]", text):
        return {"ok": False, "error": "请输入非空英文案情。"}
    evidence = []
    patterns = dict(PATTERNS)
    if isinstance(TERMS, dict):
        words = [w for w in TERMS if isinstance(w, str) and w]
        if words:
            patterns["domain_term"] = r"\b(?:" + "|".join(map(re.escape, words)) + r")\b"
    facts = []
    for sentence in re.finditer(r"[^.!?\n]+(?:[.!?]|$)", text):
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
