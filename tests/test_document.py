"""文档解析/关键词/摘要测试。负责人：A

两种运行方式都可以：
    python -m unittest tests.test_document -v
    pytest tests/test_document.py -v
"""

import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from src.document import (
    clean_text,
    extract_keywords,
    parse_document,
    split_sections,
    summarize,
    summarize_sections,
)

SAMPLE = """--- PAGE 1 ---
FACTS
The seller delivered nonconforming goods to the buyer. The buyer gave notice of the lack of conformity within a reasonable time.

--- PAGE 2 ---
ISSUES
Whether the buyer may avoid the contract under CISG Article 49. The seller argues that the notice was late and the contract should remain in force.
"""


def _write_docx(path, paragraphs):
    """生成一个最小 DOCX：paragraphs 为 [(文本, 样式名), ...]。"""
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<w:document xmlns:w="%s"><w:body>' % ns]
    for text, style in paragraphs:
        ppr = '<w:pPr><w:pStyle w:val="%s"/></w:pPr>' % style if style else ""
        body.append(
            '<w:p>%s<w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>'
            % (ppr, escape(text))
        )
    body.append("<w:sectPr/></w:body></w:document>")

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", "".join(body))


def _write_pdf(path, lines):
    """生成一个最小单页 PDF，文本用 Helvetica 写入，便于 pypdf 提取。"""
    stream = ["BT", "/F1 12 Tf", "72 720 Td"]
    for line in lines:
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream.extend(["(%s) Tj" % escaped, "0 -16 Td"])
    stream.append("ET")
    payload = "\n".join(stream).encode("latin-1", "ignore")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(payload)).encode() + b" >>\nstream\n"
        + payload + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += ("%d 0 obj\n" % number).encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += ("xref\n0 %d\n" % (len(objects) + 1)).encode()
    out += b"0000000000 65535 f \n"
    out += b"".join(("%010d 00000 n \n" % offset).encode() for offset in offsets)
    out += (
        "trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
        % (len(objects) + 1, xref)
    ).encode()
    path.write_bytes(out)


class DocumentModuleTests(unittest.TestCase):
    def test_clean_text_keeps_page_markers_and_paragraphs(self):
        raw = "---  page 1 ---\r\n  inter-\nnational  \x00  \r\n\r\n\r\nOK  "
        cleaned = clean_text(raw)
        self.assertIn("--- PAGE 1 ---", cleaned)
        self.assertIn("international", cleaned)
        self.assertNotIn("\x00", cleaned)
        self.assertNotIn("\n\n\n", cleaned)

    def test_split_sections_detects_headings_and_pages(self):
        sections = split_sections(SAMPLE)
        self.assertEqual([s["title"] for s in sections], ["FACTS", "ISSUES"])
        self.assertEqual([s["source_loc"] for s in sections], ["p.1", "p.2"])
        self.assertIn("nonconforming goods", sections[0]["text"])
        self.assertNotIn("--- PAGE", sections[0]["text"])

    def test_split_sections_chinese_headings(self):
        text = "一、案情\n卖方交付的货物存在质量瑕疵。\n二、争议焦点\n买方是否有权解除合同？"
        sections = split_sections(text)
        self.assertEqual([s["title"] for s in sections], ["案情", "争议焦点"])

    def test_extract_keywords(self):
        keywords = extract_keywords(SAMPLE, top_k=10)
        self.assertEqual(len(keywords), 10)
        terms = [term for term, _ in keywords]
        self.assertIn("buyer", terms)
        self.assertIn("CISG", terms)
        self.assertNotIn("page", terms)
        self.assertGreaterEqual(keywords[0][1], keywords[-1][1])
        self.assertEqual(extract_keywords("", 5), [])

    def test_summarize_uses_original_sentences_with_source(self):
        summary = summarize(SAMPLE, ratio=0.5)
        self.assertTrue(summary)
        for item in summary:
            self.assertIn(item["sentence"], SAMPLE.replace("\n", " "))
            self.assertIn("p.", item["source_loc"])
        self.assertEqual(summary, sorted(summary, key=lambda x: x["source_loc"]))

    def test_summarize_sections(self):
        sections = summarize_sections(SAMPLE, ratio=0.5)
        self.assertEqual([s["title"] for s in sections], ["FACTS", "ISSUES"])
        for section in sections:
            self.assertTrue(section["sentences"])
            self.assertEqual(section["sentences"][0]["source_loc"], section["source_loc"])

    def test_parse_document_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.pdf"
            _write_pdf(path, ["FACTS", "The seller delivered the goods to the buyer."])
            result = parse_document(path)
        self.assertEqual(result["format"], "pdf")
        self.assertIn("The seller delivered", result["text"])
        self.assertTrue(result["sections"])

    def test_parse_document_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.docx"
            _write_docx(
                path,
                [
                    ("案例分析报告", "Title"),
                    ("FACTS", "Heading 1"),
                    ("The buyer paid the price to the seller.", ""),
                    ("ISSUES", "Heading 1"),
                    ("Whether the goods were conforming.", ""),
                ],
            )
            result = parse_document(path)
        self.assertEqual(result["format"], "docx")
        self.assertIn("The buyer paid", result["text"])
        self.assertEqual([s["title"] for s in result["sections"]], ["FACTS", "ISSUES"])

    def test_parse_document_txt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.txt"
            path.write_text("FACTS\nThe notice was given in time.", encoding="utf-8")
            result = parse_document(path)
        self.assertEqual(result["format"], "txt")
        self.assertEqual(result["sections"][0]["title"], "FACTS")


if __name__ == "__main__":
    unittest.main()
