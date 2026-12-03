"""数据质量检查：编号、空值、语种、来源字段。负责人：A

用法（仓库根目录）：python scripts/validate_dataset.py

检查对象：
- data/metadata/sources_A.csv：来源登记
- data/metadata/dispute_groups.csv：去重归并
- data/processed/cases.jsonl：结构化案例
- data/raw/pdfs/ 与 data/interim/extracted_text/：PDF 与解析文本对应

输出：data/interim/validation_report.txt；发现 ERROR 时以非零码退出，便于脚本化。
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "data/metadata/sources_A.csv"
GROUPS = ROOT / "data/metadata/dispute_groups.csv"
CASES = ROOT / "data/processed/cases.jsonl"
PDF_DIR = ROOT / "data/raw/pdfs"
TEXT_DIR = ROOT / "data/interim/extracted_text"
REPORT = ROOT / "data/interim/validation_report.txt"

REQUIRED_CASE_FIELDS = [
    "case_id", "dispute_id", "case_name", "jurisdiction", "decision_date",
    "dispute_type", "facts", "issues", "language", "source_url", "pdf_url",
    "page_ref", "notes",
]
VALID_LANG = {"en", "zh", "en/zh"}
VALID_DISPUTE = {"goods_nonconformity", "late_delivery", "other"}


def main():
    errors, warnings = [], []
    lines = ["数据质量检查报告"]

    # 1. 来源登记
    sources = list(csv.DictReader(SOURCES.open(encoding="utf-8"))) if SOURCES.exists() else []
    lines.append("\n[1] sources_A.csv：%d 行" % len(sources))
    if not sources:
        errors.append("sources_A.csv 为空或不存在")
    source_ids = [r["source_id"] for r in sources]
    dup_ids = [k for k, v in Counter(source_ids).items() if v > 1]
    if dup_ids:
        errors.append("source_id 重复：%s" % dup_ids[:5])
    for r in sources:
        if not r.get("page_url", "").startswith("https://"):
            warnings.append("来源链接异常：%s" % r["source_id"])
        if r.get("language") and r["language"] not in VALID_LANG:
            warnings.append("语种标记异常：%s %s" % (r["source_id"], r["language"]))

    # 2. 去重归并
    groups = list(csv.DictReader(GROUPS.open(encoding="utf-8"))) if GROUPS.exists() else []
    lines.append("[2] dispute_groups.csv：%d 行，%d 个纠纷组"
                 % (len(groups), len({r["dispute_id"] for r in groups})))
    if not groups:
        errors.append("dispute_groups.csv 为空或不存在")

    # 3. 结构化案例
    cases = []
    if CASES.exists():
        for i, line in enumerate(CASES.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    cases.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    errors.append("cases.jsonl 第 %d 行 JSON 解析失败：%s" % (i, exc))
    lines.append("[3] cases.jsonl：%d 条" % len(cases))
    if not cases:
        errors.append("cases.jsonl 为空")
    placeholders = [c.get("case_id") for c in cases if "EXAMPLE" in str(c.get("case_id", "")).upper()]
    if placeholders:
        errors.append("cases.jsonl 仍含示例占位行：%s" % placeholders[:5])
    case_ids = [c.get("case_id") for c in cases]
    dup_cases = [k for k, v in Counter(case_ids).items() if v > 1]
    if dup_cases:
        errors.append("case_id 重复：%s" % dup_cases[:5])
    for c in cases:
        cid = c.get("case_id", "<unknown>")
        missing = [f for f in REQUIRED_CASE_FIELDS if f not in c]
        if missing:
            errors.append("%s 缺字段：%s" % (cid, missing))
        if c.get("language") not in VALID_LANG:
            warnings.append("%s 语种异常：%s" % (cid, c.get("language")))
        if c.get("dispute_type") and c["dispute_type"] not in VALID_DISPUTE:
            warnings.append("%s 争议类型异常：%s" % (cid, c["dispute_type"]))
        if not isinstance(c.get("facts"), list) or not c["facts"]:
            warnings.append("%s facts 为空" % cid)
        if not isinstance(c.get("issues"), list) or not c["issues"]:
            warnings.append("%s issues 为空" % cid)
        if not c.get("source_url"):
            warnings.append("%s 缺来源链接" % cid)

    # 4. PDF 与解析文本对应
    pdfs = {p.name for p in PDF_DIR.glob("*.pdf")}
    texts = {p.name[:-4] for p in TEXT_DIR.glob("*.txt")}
    lines.append("[4] PDF %d 个，解析文本 %d 个" % (len(pdfs), len(texts)))
    missing_text = sorted(p[:-4] for p in pdfs if p[:-4] not in texts)
    if missing_text:
        errors.append("未解析的 PDF：%s" % missing_text[:5])
    for c in cases:
        url = c.get("pdf_url") or ""
        for name in [n for n in url.split(";") if n]:
            pdf_name = Path(name).name
            if pdf_name and pdf_name not in pdfs:
                warnings.append("%s 引用 PDF 不存在：%s" % (c.get("case_id"), pdf_name))

    # 汇总
    lines.append("\n[汇总] ERROR %d 条，WARNING %d 条" % (len(errors), len(warnings)))
    lines.append("\n-- ERRORS --")
    lines.extend(errors or ["(无)"])
    lines.append("\n-- WARNINGS --")
    lines.extend(warnings[:50] or ["(无)"])
    if len(warnings) > 50:
        lines.append("...其余 %d 条警告省略" % (len(warnings) - 50))

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:8]))
    print("完整报告：%s" % REPORT.relative_to(ROOT))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
