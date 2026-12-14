"""B index uses ONLY A's facts and issues; stdlib Okapi BM25."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from src.retrieval.tokenizer import tokenize


class BM25Index:
    def __init__(self, cases, k1=1.5, b=0.75, *, analyzer=tokenize):
        if k1 <= 0 or not 0 <= b <= 1:
            raise ValueError("Invalid k1 or b")
        self.k1, self.b, self.cases, documents = k1, b, [], []
        seen = set()
        for case in cases:
            cid = case.get("case_id")
            if not isinstance(cid, str) or not cid or cid in seen:
                raise ValueError("case_id must be unique nonempty strings")
            seen.add(cid)
            # Bilingual: index any case that has indexable facts/issues,
            # regardless of language. Language remains a stored field only.
            fields = []
            for name in ("facts", "issues"):
                values = case.get(name)
                if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
                    raise ValueError(f"{cid}: {name} must be list[str]")
                fields.extend(values)
            words = analyzer("\n".join(fields))
            if not words:
                continue
            self.cases.append(case)
            documents.append(words)
        if not documents:
            raise ValueError("没有可索引的 facts/issues（中英文均可）。请提供 A 的正式结构化 cases.jsonl。")
        self.counts = [Counter(d) for d in documents]
        self.lengths = [len(d) for d in documents]
        self.avgdl = sum(self.lengths) / len(documents)
        df = Counter(w for c in self.counts for w in c)
        self.idf = {w: math.log1p((len(documents)-n+0.5)/(n+0.5)) for w,n in df.items()}

    def scores(self, tokens):
        scores = []
        for counts, length in zip(self.counts, self.lengths):
            norm = self.k1 * (1-self.b+self.b*length/self.avgdl)
            matched = [w for w in dict.fromkeys(tokens) if w in counts]
            score = sum(self.idf[w]*counts[w]*(self.k1+1)/(counts[w]+norm) for w in matched)
            scores.append((score, matched))
        return scores


def search_bm25(query, index, top_k=10):
    if top_k < 1:
        raise ValueError("top_k must be positive")
    tokens = tokenize(query) if isinstance(query, str) else query
    rows = []
    for case, (score, matched) in zip(index.cases, index.scores(tokens)):
        if score > 0:
            rows.append({"case_id": case["case_id"], "score": score, "matched_terms": matched})
    return sorted(rows, key=lambda r: (-r["score"], r["case_id"]))[:top_k]


def load_index(path):
    artifact = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if artifact.get("format") != "b-bm25-v1":
        raise ValueError("Unsupported index format")
    return BM25Index(artifact["cases"], **artifact["bm25"])


def build_index(cases_path, output, k1=1.5, b=0.75):
    raw = Path(cases_path).read_bytes()
    cases = [json.loads(line) for line in raw.decode("utf-8-sig").splitlines() if line.strip()]
    index = BM25Index(cases, k1, b)
    # Store only allowed schema fields; never copy raw full text into index.
    keep = ("case_id", "dispute_id", "case_name", "facts", "issues", "language", "source_url", "page_ref")
    artifact = {"format":"b-bm25-v1", "source_sha256":hashlib.sha256(raw).hexdigest(),
                "bm25":{"k1":k1,"b":b}, "input_count":len(cases),
                "cases":[{k:c.get(k) for k in keep} for c in index.cases]}
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix+".tmp")
    temp.write_text(json.dumps(artifact, ensure_ascii=False, indent=2),encoding="utf-8")
    temp.replace(target)
    return {"indexed":len(index.cases), "input":len(cases), "source_sha256":artifact["source_sha256"]}
