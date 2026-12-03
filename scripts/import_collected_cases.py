"""导入已采集的 CISG-online 2023-2026 案例元数据，生成 sources_A.csv 登记清单。负责人：A

用法（仓库根目录）：python scripts/import_collected_cases.py

输入：data/metadata/cisg_online_2023_2026_metadata.csv（786 条案例元数据）
      data/raw/pdfs/（实际落盘的 135 个 PDF，按文件名聚合）
输出：data/metadata/sources_A.csv（125 个有 PDF 的案例登记行）

只做登记，不生成 cases.jsonl 的 facts/issues —— 争议焦点与措施须人工核对原文后填写。
"""

import csv
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
META = ROOT / "data/metadata/cisg_online_2023_2026_metadata.csv"
OUT = ROOT / "data/metadata/sources_A.csv"
PDF_DIR = ROOT / "data/raw/pdfs"

HEADER = [
    "source_id", "clout_no", "case_name", "court", "decision_date",
    "dispute_type", "page_url", "pdf_url", "language", "pages",
    "download_status", "owner", "notes",
]

# 文件名：CISG<CISG号>_<类型>_<语种>_<CISG号>_<站点哈希>.pdf
# 注意：采集脚本把 CISG-online 编号(cisg_no)写进了文件名的两个数字位，
# 并非 metadata 里的站点内部 case_id（如 14774）。关联一律用 cisg_no。
PDF_NAME_RE = re.compile(r"CISG(\d+)_(\w+)_(\w+)_(\d+)_\d+\.pdf")


def parse_date(text):
    """'31 May 2023' -> '2023-05-31'；缺失返回空串。"""
    text = (text or "").strip()
    if not text:
        return ""
    for fmt in ("%d %B %Y", "%d %b %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return ""


def collect_pdfs():
    """按 CISG 编号聚合实际落盘 PDF，返回 {cisg_no: [(type, lang, filename), ...]}。"""
    by_cisg_no = {}
    for path in sorted(PDF_DIR.glob("*.pdf")):
        match = PDF_NAME_RE.match(path.name)
        if not match:
            continue
        cisg_no, ftype, lang, _repeat_no = match.groups()
        by_cisg_no.setdefault(cisg_no, []).append((ftype, lang, path.name))
    return by_cisg_no


def main():
    rows = list(csv.DictReader(META.open(encoding="utf-8-sig")))
    pdfs = collect_pdfs()

    out_rows = []
    for row in rows:
        if int(row.get("kept_files") or 0) <= 0:
            continue  # 站点未上传 PDF 的案例不进入检索库

        case_id = row["case_id"]
        cisg_no = row.get("cisg_no") or ""
        files = pdfs.get(cisg_no, [])
        if not files:
            continue

        # 主文件优先 fullText + en；多个文件用分号分隔，全部记录
        ordered = sorted(files, key=lambda f: (0 if f[0] == "fullText" else 1,
                                               0 if f[1] == "en" else 1))
        langs = sorted({f[1] for f in files})
        types = sorted({f[0] for f in files})
        pdf_urls = ";".join("data/raw/pdfs/" + f[2] for f in ordered)

        if "fullText" in types:
            quality_note = "有 fullText，方案抽取优先用全文；abstract 缺裁判理由"
        else:
            quality_note = "仅 abstract/translation，缺裁判理由，不进入方案抽取"

        notes = (
            "CISG-online 2023-2026 采集；访问日期 2026-11-28；"
            "case_id=%s；cisg_no=%s；jurisdiction=%s；文件=%s；语种=%s；%s；"
            "争议类型待人工分类；原始 PDF 仅本地保存不入库"
            % (
                case_id,
                cisg_no,
                row.get("jurisdiction") or "未标注",
                "/".join(types),
                "/".join(langs),
                quality_note,
            )
        )

        out_rows.append({
            "source_id": "CISG-" + cisg_no,
            "clout_no": "",  # 这批来自 CISG-online，非 CLOUT 编号
            "case_name": row.get("case_name") or "",
            "court": row.get("court") or "",
            "decision_date": parse_date(row.get("date_of_decision")),
            "dispute_type": "",  # 留空，禁止自动猜测
            "page_url": row.get("page_url") or "",
            "pdf_url": pdf_urls,
            "language": "/".join(langs),
            "pages": "",
            "download_status": "downloaded",
            "owner": "A",
            "notes": notes,
        })

    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(out_rows)

    print("写入 %s：%d 行登记（元数据 %d 条，落盘 PDF %d 个）"
          % (OUT.relative_to(ROOT), len(out_rows), len(rows), sum(len(v) for v in pdfs.values())))


if __name__ == "__main__":
    main()
