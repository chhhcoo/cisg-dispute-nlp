import argparse
import csv
import json
from collections import Counter


def main():
    parser = argparse.ArgumentParser(description="Cohen kappa on independent judgments")
    parser.add_argument("first")
    parser.add_argument("second")
    args = parser.parse_args()
    datasets = []
    for path in (args.first, args.second):
        rows = {}
        with open(path, encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                key = row["query_id"], row["case_id"]
                if key in rows or row["relevance"] not in {"0", "1", "2"}:
                    raise ValueError("Duplicate or missing grade")
                rows[key] = int(row["relevance"])
        datasets.append(rows)
    a, b = datasets
    if not a or a.keys() != b.keys():
        raise ValueError("Provide the same nonempty independently labeled pair set")
    n = len(a)
    observed = sum(a[k] == b[k] for k in a) / n
    ca, cb = Counter(a.values()), Counter(b.values())
    expected = sum(ca[g] * cb[g] for g in range(3)) / n ** 2
    print(json.dumps({"pairs": n, "agreement": observed,
                      "kappa": (observed - expected) / (1 - expected) if expected < 1 else None}))


if __name__ == "__main__":
    main()
