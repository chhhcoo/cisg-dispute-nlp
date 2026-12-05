"""Combine lexical and expansion BM25 scores, with stable ties."""


def rerank(candidates, weights):
    weight = float(weights.get("expansion_weight",0.3))
    if not 0 <= weight <= 1:
        raise ValueError("expansion_weight must be between 0 and 1")
    rows = [{**c,"score":c["base_score"]+weight*c["expansion_score"]} for c in candidates]
    return sorted((c for c in rows if c["score"]>0),key=lambda c:(-c["score"],c["case_id"]))
