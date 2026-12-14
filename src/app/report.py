"""Build an editable, in-memory report from the current analysis only."""
import re
from io import BytesIO
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from src.case_library import get_case_detail
from src.case_library.reading import title, remedy

ACTIONS = {"accept": "接受", "edit": "修改", "reject": "拒绝"}
STATUS = {"satisfied": "条件满足", "unknown": "条件待核对", "unsatisfied": "条件不满足"}


def join(values):
    return "、".join(dict.fromkeys(str(v) for v in values if v))


def overview(result):
    rows, items = result["results"], result["candidates"]
    topics = join(t["label"] for t in result["features"]["topics"] if t["group"] == "争议")
    start = f"案情涉及{topics}。" if topics else "尚未识别出明确的争议主题。"
    if not rows:
        return start + "未找到匹配案例。建议补充交易标的、履约时间及争议经过。"
    lead = rows[0]
    text = start + f"检索返回{len(rows)}份裁判，首位为{lead['case_id']}《{title(lead)}》。"
    if items:
        pending = sum(i["status"] == "unknown" for i in items)
        return text + f"筛出{len(items)}条候选措施，其中{pending}条的适用条件仍需核对。"
    if result["filtered_count"]:
        return text + "检出的历史措施与当前案情缺少共同争点，没有保留候选措施。"
    return text + "本次未筛出可供复核的历史措施，请结合原案事实核对。"


def word_report(result, mode_name, reviews):
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.left_margin = section.right_margin = Cm(2.2)
    section.top_margin = section.bottom_margin = Cm(2)
    for style, size in [("Normal", 11), ("Heading 1", 15), ("Heading 2", 12), ("Title", 22)]:
        st = doc.styles[style]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.color.rgb = RGBColor.from_string("163F3B" if style != "Normal" else "263D39")
        st.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "微软雅黑")
        st.paragraph_format.line_spacing = 1.22
        st.paragraph_format.space_after = Pt(5)

    def safe(value):
        return re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", "", str(value or ""))
    def line(label, text):
        if text:
            p = doc.add_paragraph()
            p.add_run(label + "　").bold = True
            p.add_run(safe(text))
    def table(headers, data, widths):
        tbl = doc.add_table(rows=0, cols=len(headers))
        tbl.style = "Table Grid"
        tbl.autofit = False
        for col, width in zip(tbl.columns, widths):
            col.width = Cm(width)
        for n, vals in enumerate([headers] + data):
            row = tbl.add_row()
            if n == 0:
                row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
            for cell, value, width in zip(row.cells, vals, widths):
                cell.width = Cm(width)
                fill = OxmlElement("w:shd")
                fill.set(qn("w:fill"), "16574E" if not n else "EEF6F3" if n % 2 else "FFFFFF")
                cell._tc.get_or_add_tcPr().append(fill)
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(4)
                r = p.add_run(safe(value))
                r.font.size = Pt(10)
                if not n:
                    r.bold = True
                    r.font.color.rgb = RGBColor.from_string("FFFFFF")

    section.header.paragraphs[0].text = "CISG    /    国际货物买卖纠纷辅助分析系统"
    foot = section.footer.paragraphs[0]
    foot.add_run("案例研究材料    ·    请结合原文核对适用条件                         ")
    page = OxmlElement("w:fldSimple")
    page.set(qn("w:instr"), "PAGE")
    foot._p.append(page)
    doc.add_heading("新案情分析报告", 0)
    line("分析时间", result.get("created_at"))
    line("检索方式", mode_name)
    doc.add_paragraph(safe(overview(result)))
    f = result["features"]
    doc.add_heading("1　案情与争点", 1)
    doc.add_paragraph(safe(f["text"]))
    for kind in ("争议", "救济", "交易", "条款"):
        line(kind, join(t["label"] for t in f["topics"] if t["group"] == kind))
    for key, label in (("role","当事人"),("time","时间"),("negation","否定表述")):
        line(label, join(e["text"] for e in f["evidence"] if e["field"] == key))
    line("关联主题", join(result.get("related", [])))
    doc.add_heading("2　案例排序与匹配依据", 1)
    hits = result["results"]
    if hits:
        data = []
        for j, hit in enumerate(hits, 1):
            extra = join(hit.get("matched_expansion_terms", []))
            words = join(hit.get("matched_terms", [])) or "无直接匹配"
            if extra:
                words += "\n关联项　" + extra
            data.append([str(j), hit["case_id"]+"\n"+title(hit), f"{hit['score']:.3f}", words])
        table(["排名","案例与中文导读","得分","匹配词项"],data,[1.4,6.4,2.1,6.7])
        doc.add_paragraph("得分用于本次排序，不代表胜诉概率。")
    else:
        doc.add_paragraph("本次没有匹配案例。")
    doc.add_heading("3　候选措施与审核意见", 1)
    if not result["candidates"]:
        doc.add_paragraph("本次未保留候选措施。")
    for n, item in enumerate(result["candidates"],1):
        review = reviews.get(result["id"]+"_"+item["candidate_id"])
        lead, check = remedy(item)
        doc.add_heading(f"3.{n}　{item['source_remedy_id']}　{STATUS[item['status']]}",2)
        line("共同争点",join(item["review_topics"]))
        line("原案处理",lead)
        line("复核提示",check)
        line("历史措施原文",item["remedy_text"])
        line("适用条件原文",item["condition"])
        line("原案证据",item["evidence"])
        line("出处",item["source"])
        line("审核状态",ACTIONS[review["action"]] if review else "尚未审核")
        if review:
            line("审核人",review["reviewer"])
            if review["action"]=="edit":
                line("修订内容",review["after"])
            line("审核意见",review["note"])
    if hits:
        doc.add_heading("4　裁判来源", 1)
        for h in hits:
            c = get_case_detail(h["case_id"]) or h
            line(h["case_id"],join([c.get("case_name"),c.get("page_ref"),c.get("source_url")]) or "请查阅案例库")
    out = BytesIO()
    doc.save(out)
    return out.getvalue()
