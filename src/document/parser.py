"""PDF / DOCX 文本解析。负责人：A

PDF 用 PyMuPDF，DOCX 用 python-docx；保留原文与章节结构。
"""


def parse_document(path):
    """返回 dict：text, sections, source。"""
    raise NotImplementedError("A：待实现")
