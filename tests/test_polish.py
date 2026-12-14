"""双语术语、检索、摘要和审核的回归用例。使用合成材料，不写正式审核文件。"""

import json
from unittest.mock import patch

import pytest

from src.app.components import case_page
from src.app.components.document_page import DOC_SAMPLE, analyze_document, language
from src.app.pages.case_library import _filter
from src.case_library import get_case_detail, get_library
from src.case_library.reading import HEADINGS, REMEDIES, title
from src.document import parse_document, split_sections
from src.document.summary import _textrank_scores, grouped_summary
from src.extraction.case_features import extract_case_features
from src.extraction.terms import ranked_terms, topics
from src.retrieval.aligned import AlignedSearch, get_aligned_service


def test_chinese_keywords_are_phrases():
    features = extract_case_features("买方收到设备后发现质量问题，卖方迟延交货，买方要求退款。")
    assert {k["label"] for k in features["topics"]} == {"迟延交货", "返还货款", "设备", "质量瑕疵"}
    assert {"备后", "后发", "合同", "设备后发现"}.isdisjoint(features["keywords"])


def test_forms_share_count_and_preserve_original_words():
    rows = ranked_terms("迟延交付、延期交货。Late delivery. A delayed delivery.")
    assert rows[0]["label"] == "迟延交货" and rows[0]["count"] == 4
    assert "Late delivery" in rows[0]["forms"]
    assert topics("interestingly, the batterymaker is a repairman.") == []


def test_evidence_offsets_and_negation():
    text = (
        "  买方未及时通知。\nThe seller did not notify the buyer until 3 days later. See Art. 39."
    )
    f = extract_case_features(text)
    assert all(text[e["start"] : e["end"]] == e["text"] for e in f["evidence"])
    assert any(e["field"] == "negation" for e in f["evidence"])
    assert "未通知" not in topics(text)
    assert "第39条" in topics(text) and "迟延通知" in topics(text)


def test_english_to_chinese_and_chinese_to_english():
    cases = [
        dict(case_id="one", facts=["The seller requested damages."], issues=[], language="en"),
        dict(case_id="two", facts=[], issues=["电池存在质量问题。"], language="zh"),
        dict(case_id="three", facts=[], issues=[], case_name="defective batteries", language="en"),
    ]
    service = AlignedSearch(cases)
    assert [r["case_id"] for r in service.explain("请求损害赔偿")["results"]] == ["one"]
    assert [r["case_id"] for r in service.explain("defective batteries")["results"]] == ["two"]
    assert service.explain("defective batteries", language="en")["results"] == []
    assert service.explain("双方签订合同。")["results"] == []


def test_out_of_vocabulary_material():
    index = AlignedSearch([dict(case_id="x", facts=["saffron"], issues=[])])
    assert index.explain("saffron")["results"][0]["case_id"] == "x"


def test_examples_and_remedy_filter():
    chemicals, batteries, corn = [case_page.analyze(s[-1], "aligned") for s in case_page.SAMPLES]
    assert [r["results"][0]["case_id"] for r in [chemicals, batteries, corn]] == [
        "CISG-4973",
        "CISG-8192",
        "CISG-1405",
    ]
    assert len(chemicals["candidates"]) == 4
    assert all(
        item["review_topics"] and item["status"] == "unknown" for item in chemicals["candidates"]
    )
    assert not corn["candidates"] and corn["filtered_count"] > 0
    assert not batteries["candidates"]


def test_existing_lexical_modes():
    for mode in ("M0", "M1"):
        result = case_page.analyze(case_page.SAMPLES[2][-1], mode)
        assert result["mode"] == mode and result["results"]
        assert all(r["score"] > 0 for r in result["results"])


def test_library_identifiers_topics_and_original():
    library = get_library()
    assert [c["case_id"] for c in _filter(library, "4973")] == ["CISG-4973"]
    assert "CISG-1405" in [c["case_id"] for c in _filter(library, "出口许可")]
    assert "CISG-4973" in [c["case_id"] for c in _filter(library, "late delivery")]
    assert all(title(c) for c in library)
    assert set(HEADINGS).issubset({c["case_id"] for c in library})
    assert all(
        s["remedy_id"].removeprefix("CISG-") in REMEDIES
        for c in library
        for s in get_case_detail(c["case_id"])["solutions"]
    )
    assert len(get_aligned_service().lexical.cases) <= len(library)


def test_summary_uses_separate_language_groups():
    r = analyze_document(DOC_SAMPLE, split_sections(DOC_SAMPLE), "双语材料", "demo")
    assert len(r["chapters"]) == 3
    assert {s["language"] for s in r["summary"]} == {"中文", "英文"}
    for s in r["summary"]:
        assert s["sentence"] in DOC_SAMPLE
        assert "二、验货" not in s["sentence"]
        assert s["source_loc"] != "全文"
    assert language("买方 requested replacement of the defective goods，卖方拒绝。") == "中英混排"


def test_punctuation_and_page():
    source = "--- PAGE 7 ---\nFACTS\nThe buyer requested damages under Art. 74 CISG."
    summary = grouped_summary(source, language)
    assert len(summary) == 1 and "Art. 74" in summary[0]["sentence"]
    assert summary[0]["source_loc"] == "p.7 · FACTS"
    with pytest.raises(ValueError):
        analyze_document("--- PAGE 1 ---", [], "empty.pdf", "test")


def test_long_summary_scores_are_normalized():
    sentences = [dict(sentence=f"交易编号{i}。卖方迟延交付了设备。") for i in range(300)]
    assert sum(_textrank_scores(sentences)) == pytest.approx(1.0)


def test_table_in_docx(tmp_path):
    from docx import Document

    doc = Document()
    doc.add_heading("争议焦点", level=1)
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "买方请求返还预付款。"
    doc.add_paragraph("The buyer requested replacement.")
    path = tmp_path / "trade.docx"
    doc.save(path)
    parsed = parse_document(path)
    assert "返还预付款" in parsed["text"]


def test_review_record_in_temporary_location(tmp_path):
    item = case_page.analyze(case_page.SAMPLES[0][-1], "aligned")["candidates"][0]
    with pytest.raises(ValueError):
        case_page.review_record(item, "sample", "accept", " ", "", "")
    with pytest.raises(ValueError):
        case_page.review_record(item, "sample", "edit", "同学", "", "")
    record = case_page.review_record(item, "sample", "edit", "同学", "修订文本", "依据原件")
    tmp = tmp_path / "records.jsonl"
    with patch.object(case_page, "REVIEW_FILE", tmp):
        case_page.save_review_record(record)
    saved = json.loads(tmp.read_text(encoding="utf-8"))
    assert saved["source_remedy_id"] == item["source_remedy_id"]
    assert saved["after"] == "修订文本" and saved["case_analysis_id"] == "sample"
