"""分析报告 PDF 导出。

使用 reportlab 生成结构化中文报告；优先用内置 STSong-Light CID 字体
（无需外部字体文件），失败时回退到系统宋体。返回 PDF 字节供前端下载。
"""
from datetime import datetime, timezone, timedelta
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#15324f")
BLUE = colors.HexColor("#2b5c86")
GOLD = colors.HexColor("#c9a227")
GREY = colors.HexColor("#6b7c8f")
LIGHT = colors.HexColor("#eef2f7")

_FONT = "STSong-Light"


def _register_font():
    """注册中文字体，返回可用的中文字体名。"""
    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        return "STSong-Light"
    except Exception:
        pass
    # 回退到系统宋体
    for path in ("C:/Windows/Fonts/simsun.ttc", "C:/Windows/Fonts/simhei.ttf"):
        try:
            from reportlab.pdfbase.ttfonts import TTFont
            pdfmetrics.registerFont(TTFont("CJK", path))
            return "CJK"
        except Exception:
            continue
    return "Helvetica"


def _styles(font):
    ss = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "t", parent=ss["Title"], fontName=font, fontSize=18,
            leading=24, textColor=colors.white, alignment=TA_CENTER, spaceAfter=4,
        ),
        "sub": ParagraphStyle(
            "s", fontName=font, fontSize=9, leading=13,
            textColor=colors.HexColor("#c9dcec"), alignment=TA_CENTER,
        ),
        "meta": ParagraphStyle(
            "m", fontName=font, fontSize=8.5, leading=12,
            textColor=colors.white, alignment=TA_CENTER,
        ),
        "h": ParagraphStyle(
            "h", fontName=font, fontSize=12.5, leading=17,
            textColor=NAVY, spaceBefore=10, spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "b", fontName=font, fontSize=9.5, leading=15,
            textColor=colors.HexColor("#1f2d3d"), alignment=TA_LEFT,
        ),
        "small": ParagraphStyle(
            "sm", fontName=font, fontSize=8.5, leading=12,
            textColor=GREY,
        ),
        "bullet": ParagraphStyle(
            "bu", fontName=font, fontSize=9.5, leading=14,
            textColor=colors.HexColor("#1f2d3d"), leftIndent=10, bulletIndent=2,
        ),
    }


def _header_block(meta, st):
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
    method = "BM25 基线检索" if meta.get("mode") == "M0" else "BM25 扩展检索"
    data = [[Paragraph("CISG 国际贸易纠纷智能辅助分析报告", st["title"])],
            [Paragraph("基于领域检索与案例推理的案情要素、相似判例与裁判措施分析", st["sub"])],
            [Paragraph(
                f"报告编号 {meta.get('case_id', '')}　|　生成时间 {now}　|　检索方式 {method}",
                st["meta"],
            )]]
    t = Table(data, colWidths=[170 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TOPPADDING", (0, 0), (-1, 0), 14),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def build_report_pdf(case_id, mode, features, results, candidates):
    """生成分析报告 PDF，返回 bytes。"""
    font = _register_font()
    st = _styles(font)
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=14 * mm, bottomMargin=16 * mm,
        title="CISG 智能辅助分析报告", author="NLP 课程项目组",
    )
    W = 170 * mm
    flow = []
    flow.append(_header_block({"case_id": case_id, "mode": mode}, st))
    flow.append(Spacer(1, 8))

    # 概览
    flow.append(Paragraph(
        f"分析概览：提取事实 {len(features.get('facts', []))} 条，"
        f"匹配相似案例 {len(results)} 条，生成候选方案 {len(candidates)} 条。",
        st["body"],
    ))
    flow.append(HRFlowable(width="100%", color=LIGHT, spaceBefore=6, spaceAfter=4))

    # 一、案情要素
    flow.append(Paragraph("一、案情要素摘要", st["h"]))
    top = features.get("top_keywords") or features.get("keywords", [])[:5]
    if top:
        flow.append(Paragraph(
            "<b>核心关键词：</b>" + "、".join(str(w) for w in top if w), st["body"],
        ))
    facts = features.get("facts", [])
    for i, fact in enumerate(facts[:6], 1):
        flow.append(Paragraph(f"{i}. {fact}", st["bullet"]))
    if not facts:
        flow.append(Paragraph("未识别到明确的案情要素。", st["small"]))

    # 二、相似案例
    flow.append(Paragraph("二、相似历史案例", st["h"]))
    if results:
        max_score = max(
            (r.get("score", r.get("base_score", 0)) or 0) for r in results
        ) or 1.0
        rows = [[
            Paragraph("<b>序</b>", st["small"]),
            Paragraph("<b>案例编号 / 名称</b>", st["small"]),
            Paragraph("<b>匹配度</b>", st["small"]),
            Paragraph("<b>命中依据</b>", st["small"]),
        ]]
        for i, r in enumerate(results, 1):
            score = r.get("score", r.get("base_score", 0)) or 0
            pct = int(score / max_score * 100) if max_score else 0
            matched = "、".join(r.get("matched_terms", [])[:6]) or "无"
            rows.append([
                Paragraph(str(i), st["small"]),
                Paragraph(
                    f"{r.get('case_id', '')}<br/>{r.get('case_name', '')}", st["small"],
                ),
                Paragraph(f"{pct}%", st["small"]),
                Paragraph(matched, st["small"]),
            ])
        tbl = Table(rows, colWidths=[10 * mm, 78 * mm, 18 * mm, 64 * mm], repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dce8f3")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8d6e4")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        flow.append(tbl)
        flow.append(Paragraph(
            "匹配度按 BM25 相关性得分相对于最高分归一化展示；得分大于 0 的案例最多返回 5 条。",
            st["small"],
        ))
    else:
        flow.append(Paragraph("未匹配到相似历史案例。", st["small"]))

    # 三、分析结论与建议（放在方案明细之前，作为核心结论）
    from src.reasoning.conclusion import build_conclusion
    conclusion = build_conclusion(candidates, features, results)
    conclusion_style = ParagraphStyle(
        "concl", fontName=font, fontSize=10, leading=17,
        textColor=colors.HexColor("#1f2d3d"), borderColor=BLUE,
        borderWidth=0, leftIndent=6,
    )
    flow.append(Paragraph("三、分析结论与建议", st["h"]))
    flow.append(Paragraph(conclusion["text"], conclusion_style))
    flow.append(Paragraph(conclusion["basis"], st["small"]))
    flow.append(Spacer(1, 6))

    # 四、候选方案明细
    flow.append(Paragraph("四、参考措施明细", st["h"]))
    if candidates and candidates[0].get("kind") == "diagnostic":
        diag = candidates[0]
        flow.append(Paragraph(
            "未生成具体方案 · 原因说明", st["body"],
        ))
        flow.append(Paragraph(
            diag.get("remedy_text", ""), st["bullet"],
        ))
        flow.append(Paragraph(diag.get("note", ""), st["small"]))
    elif candidates:
        for i, c in enumerate(candidates, 1):
            flow.append(Paragraph(
                f"<b>措施 {i}</b>", st["body"],
            ))
            flow.append(Paragraph(
                f"历史裁判措施：{c.get('remedy_text', '')}", st["bullet"],
            ))
            flow.append(Paragraph(
                f"适用条件：{c.get('condition') or '未注明'}", st["bullet"],
            ))
            flow.append(Paragraph(
                f"来源：{c.get('source', '')}", st["small"],
            ))
            flow.append(Spacer(1, 3))
    else:
        flow.append(Paragraph("检索到的案例暂无已核验的对应措施，未生成候选方案。", st["small"]))

    flow.append(Spacer(1, 10))
    flow.append(HRFlowable(width="100%", color=LIGHT, spaceBefore=2, spaceAfter=6))
    flow.append(Paragraph(
        "免责声明：本报告由 NLP 辅助分析系统自动生成，结果仅供参考，不构成法律意见。"
        "所有候选方案均须经专业人员人工审核后方可采用。",
        st["small"],
    ))

    doc.build(flow)
    return buf.getvalue()
