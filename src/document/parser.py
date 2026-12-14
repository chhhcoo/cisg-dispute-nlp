"""PDF / DOCX 文本解析。负责人：A

PDF 优先用 PyMuPDF，未安装时回退 pypdf；DOCX 优先用 python-docx，
未安装时直接读取 OOXML（zip + XML），因此不装额外依赖也能跑通。
保留原文与章节结构，统一交给 preprocessing 清洗 / 切分。
"""

import importlib.util
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from .preprocessing import clean_text, split_sections

_W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _read_pdf(path):
    """按页读取 PDF，返回 (backend, pages)。"""
    try:
        import fitz  # PyMuPDF

        doc = fitz.open(str(path))
        try:
            pages = [page.get_text("text") for page in doc]
        finally:
            doc.close()
        return "PyMuPDF", pages
    except ImportError:
        pass

    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "pypdf", pages
    except ImportError as exc:
        raise RuntimeError("解析 PDF 需要安装 PyMuPDF 或 pypdf 之一") from exc


def _docx_paragraphs(path):
    """读取 DOCX 段落，返回 [(文本, 样式名), ...]。"""
    try:
        from docx import Document
        from docx.text.paragraph import Paragraph

        doc = Document(str(path))
        result = []
        # 按 XML 正文顺序读取表格内的段落，保留夹在两段文字间的案情和证据。
        for element in doc.element.body.iter(_W_NS + "p"):
            p = Paragraph(element, doc)
            style = p.style.name if p.style else ""
            # 若样式未在 styles.xml 正式定义（如合成用例），python-docx 会读成
            # Normal；此时回退到原始 pStyle val，与 OOXML 路径保持一致。
            if style in ("Normal", ""):
                ppr = p._p.pPr
                if ppr is not None:
                    pstyle = ppr.find(_W_NS + "pStyle")
                    if pstyle is not None:
                        style = pstyle.get(_W_NS + "val", "") or style
            result.append((p.text, style))
        return result
    except ImportError:
        pass

    # 回退：直接解析 OOXML，避免环境里没有 python-docx 时整个模块不可用
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    out = []
    for para in root.iter(_W_NS + "p"):
        text = "".join(node.text or "" for node in para.iter(_W_NS + "t"))
        style = ""
        ppr = para.find(_W_NS + "pPr")
        if ppr is not None:
            pstyle = ppr.find(_W_NS + "pStyle")
            if pstyle is not None:
                style = pstyle.get(_W_NS + "val", "")
        out.append((text, style))
    return out


def _is_docx_heading(style):
    style = (style or "").lower()
    return style.startswith("heading") or style in {"title", "subtitle", "标题", "副标题"}


def _sections_from_docx(paragraphs):
    """按 Word 标题样式切分；没有标题样式时返回 []，交给正则切分。"""
    if not any(_is_docx_heading(style) for _, style in paragraphs):
        return []

    sections, title, buf = [], "全文", []

    def flush():
        body = clean_text("\n".join(buf))
        if body:
            sections.append(
                {
                    "title": title,
                    "text": body,
                    "source_loc": title,
                    "page_start": None,
                    "page_end": None,
                }
            )

    for text, style in paragraphs:
        line = (text or "").strip()
        if not line:
            continue
        if _is_docx_heading(style):
            flush()
            title = line
            buf = []
        else:
            buf.append(line)
    flush()
    return sections


def parse_document(path):
    """返回 dict：text, sections, source（另有 format / backend 便于追溯）。"""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError("找不到文件：%s" % path)

    ext = path.suffix.lower()
    if ext == ".pdf":
        backend, pages = _read_pdf(path)
        raw = "\n".join("--- PAGE %d ---\n%s" % (i, text) for i, text in enumerate(pages, 1))
        text = clean_text(raw)
        sections = split_sections(text)
    elif ext == ".docx":
        paragraphs = _docx_paragraphs(path)
        text = clean_text("\n".join(t for t, _ in paragraphs))
        sections = _sections_from_docx(paragraphs) or split_sections(text)
        backend = "python-docx" if importlib.util.find_spec("docx") else "ooxml-zip"
    elif ext in {".txt", ".md"}:
        text = clean_text(path.read_text(encoding="utf-8", errors="replace"))
        sections = split_sections(text)
        backend = "plain-text"
    else:
        raise ValueError("不支持的格式：%s；仅支持 .pdf / .docx / .txt / .md" % ext)

    return {
        "text": text,
        "sections": sections,
        "source": str(path),
        "format": ext.lstrip("."),
        "backend": backend,
    }
