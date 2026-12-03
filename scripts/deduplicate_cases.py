"""按 dispute_id / 案名去重。负责人：A

用法（仓库根目录）：python scripts/deduplicate_cases.py

输入：data/metadata/cisg_online_2023_2026_metadata.csv（786 条）
输出：data/metadata/dispute_groups.csv（归并组表）

规则：
- 只处理有 PDF 的案例（kept_files > 0），无 PDF 的不入检索库。
- 同一纠纷的不同裁决阶段（当事方相同、日期不同）归并为一个 dispute_id，
  用组内最早的 cisg_no 作为编号，保证稳定可复现。
- 同一 CISG 号下的 fullText / abstract 不是重复案例，只作为同一案例的不同来源文件。
- 归并用于评测分组（避免同一纠纷同时出现在训练集和测试集），不删除任何案例记录。
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
META = ROOT / "data/metadata/cisg_online_2023_2026_metadata.csv"
OUT = ROOT / "data/metadata/dispute_groups.csv"

# 归并时对案名影响小的通用词，避免它们干扰相似度
STOPWORDS = {"v", "versus", "et", "al", "inc", "ltd", "corp", "gmbh", "co", "the", "llc", "s a"}


def normalize_name(name):
    """案名归一化：小写、去标点与通用词、压缩空白。"""
    text = (name or "").lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    words = [w for w in text.split() if w not in STOPWORDS]
    return re.sub(r"\s+", " ", " ".join(words)).strip()


def parse_date(text):
    from datetime import datetime

    for fmt in ("%d %B %Y", "%d %b %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime((text or "").strip(), fmt).date()
        except ValueError:
            continue
    return None


def main():
    rows = list(csv.DictReader(META.open(encoding="utf-8-sig")))
    candidates = [r for r in rows if int(r.get("kept_files") or 0) > 0]

    groups = defaultdict(list)
    for row in candidates:
        key = normalize_name(row.get("case_name"))
        if not key:
            key = "cisg_" + (row.get("cisg_no") or row["case_id"])
        groups[key].append(row)

    out_rows = []
    for key, members in sorted(groups.items()):
        # 组内按日期排序，最早者确定 dispute_id
        members.sort(key=lambda r: (parse_date(r.get("date_of_decision")) or parse_date("9999 12 31")))
        primary = min(members, key=lambda r: int(r["cisg_no"] or 99999))
        dispute_id = "DISPUTE-CISG-" + primary["cisg_no"]
        for member in members:
            out_rows.append({
                "case_id": member["case_id"],
                "cisg_no": member["cisg_no"],
                "case_name": member["case_name"],
                "decision_date": member.get("date_of_decision") or "",
                "dispute_id": dispute_id,
                "role": "primary" if member is primary else "related",
                "group_size": len(members),
            })

    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "case_id", "cisg_no", "case_name", "decision_date",
            "dispute_id", "role", "group_size",
        ])
        writer.writeheader()
        writer.writerows(out_rows)

    n_disputes = len({r["dispute_id"] for r in out_rows})
    n_multi = sum(1 for members in groups.values() if len(members) > 1)
    print("案例 %d 个 → 归并纠纷 %d 组（其中 %d 组含多次裁决），写出 %s"
          % (len(out_rows), n_disputes, n_multi, OUT.relative_to(ROOT)))


if __name__ == "__main__":
    main()
