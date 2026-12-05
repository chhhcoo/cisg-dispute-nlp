"""P@5 and pooled nDCG@5 with explicit complete top-five judgments."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path


def metrics(results, judgments, k=5):
    ids = [r["case_id"] for r in results[:k]]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate case in ranking")
    missing = set(ids) - judgments.keys()
    if missing:
        raise ValueError(f"Unjudged retrieved cases: {sorted(missing)}")
    grades = [judgments[i] for i in ids]
    dcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(grades))
    ideal = sorted(judgments.values(), reverse=True)[:k]
    idcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(ideal))
    return {"P@5": sum(g >= 1 for g in grades) / k,
            "P@5_strict": sum(g == 2 for g in grades) / k,
            "pooled_nDCG@5": dcg / idcg if idcg else 0.0,
            "no_positive_in_pool": idcg == 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rankings", type=Path, required=True)
    parser.add_argument("--qrels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    qrels = defaultdict(dict)
    with args.qrels.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["relevance"] not in {"0", "1", "2"}:
                raise ValueError("Every grade must be filled with 0, 1 or 2.")
            if row["case_id"] in qrels[row["query_id"]]:
                raise ValueError("Resolve duplicate judgments before evaluation.")
            qrels[row["query_id"]][row["case_id"]] = int(row["relevance"])
    runs = [json.loads(s) for s in args.rankings.read_text(encoding="utf-8").splitlines() if s.strip()]
    per_query, seen = [], set()
    coverage = defaultdict(set)
    for run in runs:
        key = run["query_id"], run["mode"]
        if key in seen or run["query_id"] not in qrels:
            raise ValueError("Duplicate run or missing judgments for query.")
        seen.add(key)
        coverage[run["mode"]].add(run["query_id"])
        per_query.append({"query_id": key[0], "mode": key[1],
                          **metrics(run["results"], qrels[key[0]])})
    if not coverage or any(s != next(iter(coverage.values())) for s in coverage.values()):
        raise ValueError("Every mode must cover the same nonempty query set.")
    summary = {}
    for mode in sorted(coverage):
        subset = [r for r in per_query if r["mode"] == mode]
        summary[mode] = {metric: sum(r[metric] for r in subset) / len(subset)
                         for metric in ("P@5", "P@5_strict", "pooled_nDCG@5")}
        summary[mode]["queries"] = len(subset)
        summary[mode]["no_positive_in_pool"] = sum(r["no_positive_in_pool"] for r in subset)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"summary": summary, "per_query": per_query}, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
