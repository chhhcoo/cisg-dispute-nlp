"""从元数据与解析文本生成正式 cases.jsonl。负责人：A

用法（仓库根目录）：python scripts/build_cases.py

原则（选题报告要求）：
- facts / issues 只从原文已标注的章节中抽取句子，逐条标注来源页码，不新增事实。
- 作者观点与已发生事实分开：只取事实性章节（FACTUAL BACKGROUND / 案情概要），
  不取法院认定与理由章节作为 facts。
- 抽取不到时留空并在 notes 注明原因，禁止用模板臆造。
- 争议类型 dispute_type 仅做关键词初判并标为待核对，须人工确认后定稿。

输入：sources_A.csv、dispute_groups.csv、data/interim/extracted_text/*.txt
输出：data/processed/cases.jsonl
"""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "data/metadata/sources_A.csv"
GROUPS = ROOT / "data/metadata/dispute_groups.csv"
TEXT_DIR = ROOT / "data/interim/extracted_text"
OUT = ROOT / "data/processed/cases.jsonl"

# 事实章节标题（英文主要为仲裁裁决书，中文为典型案例分析）
FACT_HEADINGS = [
    r"FACTUAL BACKGROUND", r"STATEMENT OF FACTS", r"BACKGROUND",
    r"FACTS", r"案情概要", r"案件事实", r"基本案情",
]
ISSUE_HEADINGS = [
    r"THE PARTIES.? CLAIMS", r"THE PARTIES.? POSITIONS", r"ISSUES?",
    r"DISCUSSION", r"ANALYSIS", r"争议焦点", r"仲裁请求", r"诉辩意见",
]
# 遇到以下章节即停止抽取，避免把法院认定混入事实
STOP_HEADINGS = [
    r"REASONS FOR THE (?:FINAL )?AWARD", r"PROCEDURAL (?:BACKGROUND|HISTORY)",
    r"FINAL AWARD", r"CONCLUSION", r"仲裁庭意见", r"裁决", r"法院认为",
]
PAGE_MARK = re.compile(r"^--- PAGE (\d+) ---\s*$", re.M)


def sections_with_pages(text):
    """返回 [(章标题, 正文, 起始页码), ...]，用于按章节定位。"""
    lines = text.splitlines()
    current_page = 1
    marks = []
    for i, line in enumerate(lines):
        match = PAGE_MARK.match(line.strip())
        if match:
            current_page = int(match.group(1))
        marks.append((line, current_page))

    # 标题可有可无编号前缀（很多裁决书标题就是纯大写词）
    heading_re = re.compile(
        r"^\s*(?:(?:[IVX]+\.|[A-Z]\.|\d+[、.])\s*)?"
        r"(?:" + "|".join(FACT_HEADINGS + ISSUE_HEADINGS + STOP_HEADINGS) + r")\b",
        re.I,
    )
    sections = []
    start = None
    title = None
    for i, (line, page) in enumerate(marks):
        if heading_re.match(line):
            if start is not None:
                sections.append((title, "\n".join(l[0] for l in marks[start:i]), marks[start][1]))
            start, title = i, line.strip()
    if start is not None:
        sections.append((title, "\n".join(l[0] for l in marks[start:]), marks[start][1]))
    return sections


def extract_sentences(section_text, kind, limit=5):
    """从章节正文中抽取代表性句子；只取原文，不改写。"""
    if not section_text:
        return []
    # 去掉目录行（含大量点号）与纯空行
    lines = [l.strip() for l in section_text.splitlines()
             if l.strip() and "..." not in l and not l.strip().startswith("--- PAGE")]
    candidates = []
    for line in lines:
        # 章节标题本身不做句子
        if re.match(r"^(?:(?:[IVX]+\.|[A-Z]\.|\d+[、.])\s*)", line) and len(line) < 90:
            continue
        parts = re.split(r"(?<=[.!?。])\s+", line)
        for part in parts:
            part = part.strip()
            if 35 <= len(part) <= 400:
                candidates.append(part)
    # 优先含关键词的句子，保持原文顺序
    keywords = (r"contract|goods|deliver|payment|breach|defect|damage|buyer|seller|"
                r"合同|货物|交付|付款|违约|质量|损失|买方|卖方")
    # 排除裁判理由/程序性表述，避免把法院观点当事实
    reasoning = (r"the court (?:holds|finds|concludes)|we (?:hold|find|conclude)|"
                 r"in conclusion|the tribunal (?:finds|holds)|"
                 r"法院认为|仲裁庭认为|本庭认为")
    candidates = [s for s in candidates if not re.search(reasoning, s, re.I)]
    ranked = sorted(candidates, key=lambda s: (0 if re.search(keywords, s, re.I) else 1))
    return ranked[:limit]


def guess_dispute_type(text):
    """仅做初判，结果须人工核对；判断依据写入 notes。"""
    head = text[:12000].lower()
    if re.search(r"late delivery|delay(?:ed)? deliver|迟延交货|逾期交货", head):
        return "late_delivery", "关键词命中迟延交货"
    if re.search(r"non.?conform|defect|quality|不符合合同|质量瑕疵|货物质量", head):
        return "goods_nonconformity", "关键词命中货物不符/质量"
    return "other", "未命中明显关键词"


def main():
    sources = {r["source_id"]: r for r in csv.DictReader(SOURCES.open(encoding="utf-8"))}
    groups = {r["case_id"]: r for r in csv.DictReader(GROUPS.open(encoding="utf-8"))}

    records, stats = [], {"facts": 0, "issues": 0, "nofact": 0, "noissue": 0}
    for source_id, src in sorted(sources.items()):
        case_id = "CISG-" + src["source_id"].split("-", 1)[1]
        group = groups.get(case_id.split("-", 1)[1], {})  # 按 metadata 的 case_id 归并
        # dispute_groups 用 metadata case_id，从 notes 里取
        note_case = re.search(r"case_id=(\d+)", src["notes"])
        if note_case:
            group = groups.get(note_case.group(1), group)

        pdf_names = [n for n in src["pdf_url"].split(";") if n]
        is_fulltext = "fullText" in src["notes"]
        text_path = None
        for name in pdf_names:
            candidate = TEXT_DIR / (Path(name).stem + ".txt")
            if "fullText" in candidate.name or not is_fulltext:
                if candidate.exists():
                    text_path = candidate
                    break
        if text_path is None:
            continue

        text = text_path.read_text(encoding="utf-8")
        sections = sections_with_pages(text)

        facts, issues = [], []
        for title, body, page in sections:
            if any(re.search(h, title, re.I) for h in FACT_HEADINGS):
                facts.extend({"text": s, "page": page} for s in extract_sentences(body, "facts"))
            elif any(re.search(h, title, re.I) for h in ISSUE_HEADINGS):
                issues.extend({"text": s, "page": page} for s in extract_sentences(body, "issues"))
        # 兜底：无章节标题时，用启发式从正文抽取——只取含明确事实信号的句子，
        # 且必须落在正文前 40%（通常是案情陈述），避免抽到裁判理由。
        if not facts:
            body_lines = [l for l in text.splitlines()
                          if l.strip() and not l.strip().startswith("--- PAGE")
                          and "..." not in l]
            head = "\n".join(body_lines[:max(10, len(body_lines) // 3)])
            fact_signal = re.compile(
                r"\b(?:on \d{1,2} \w+ \d{4}|the parties|pursuant to|the contract|"
                r"the buyer|the seller|delivered|shipped|paid|货物|合同|双方|申请|被申请)", re.I)
            facts = [{"text": s, "page": 1}
                     for s in extract_sentences(head, "facts", limit=5)
                     if fact_signal.search(s)][:5]
            if facts:
                notes_fallback = True
            else:
                notes_fallback = False
        else:
            notes_fallback = False

        facts, issues = facts[:5], issues[:5]
        stats["facts"] += bool(facts)
        stats["issues"] += bool(issues)
        if not facts:
            stats["nofact"] += 1
        if not issues:
            stats["noissue"] += 1

        dispute_type, type_reason = guess_dispute_type(text)
        lang = src["language"]
        language = "en" if lang == "en" else ("zh" if lang == "zh" else "en/zh")

        notes = [
            "CISG-online 2023-2026；争议类型初判：%s（%s），须人工核对" % (dispute_type, type_reason),
            "事实/争议焦点为原文章节抽取，附页码，须人工核对后用于实验",
        ]
        if not is_fulltext:
            notes.append("仅 abstract/translation，缺裁判理由，不进入方案抽取")
        if notes_fallback:
            notes.append("无明确事实章节，facts 为正文前段事实句启发式抽取，须重点核对")
        elif not facts:
            notes.append("原文无可定位事实章节，facts 留空")
        if not issues:
            notes.append("原文无可定位争议焦点章节，issues 留空")

        records.append({
            "case_id": case_id,
            "dispute_id": group.get("dispute_id") or ("DISPUTE-" + case_id),
            "case_name": src["case_name"],
            "jurisdiction": (re.search(r"jurisdiction=([^；]+)", src["notes"]).group(1)
                             if re.search(r"jurisdiction=([^；]+)", src["notes"]) else ""),
            "decision_date": src["decision_date"],
            "dispute_type": dispute_type,
            "facts": [f["text"] for f in facts],
            "issues": [i["text"] for i in issues],
            "language": language,
            "source_url": src["page_url"],
            "pdf_url": ";".join(pdf_names),
            # page_ref 去重并按页码排序，避免同一页重复出现
            "page_ref": ";".join(
                sorted({"facts:p%d" % f["page"] for f in facts}
                       | {"issues:p%d" % i["page"] for i in issues},
                       key=lambda s: int(s.rsplit("p", 1)[1]))
            ),
            "notes": "；".join(notes),
        })

    with OUT.open("w", encoding="utf-8") as handle:
        for rec in records:
            handle.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print("写入 %s：%d 条" % (OUT.relative_to(ROOT), len(records)))
    print("有 facts %d 条，有 issues %d 条；facts 空 %d 条，issues 空 %d 条"
          % (stats["facts"], stats["issues"], stats["nofact"], stats["noissue"]))


if __name__ == "__main__":
    import json

    main()
