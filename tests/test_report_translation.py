from io import BytesIO

from docx import Document
import pytest

from src.app.components import case_page as app
from src.app.components.document_page import DOC_SAMPLE, analyze_document, language
from src.app.report import word_report, overview
from src.document import split_sections, translation


@pytest.mark.parametrize("mode",["aligned","M0","M1"])
def test_report_download(mode):
    r = app.analyze(app.SAMPLES[0][-1], mode)
    doc = Document(BytesIO(word_report(r,app.MODES[mode],{})))
    assert r["results"][0]["case_id"] in doc.tables[0].cell(1,1).text
    assert len(doc.tables[0].rows)==len(r["results"])+1
    assert app.SAMPLES[0][-1] in [p.text for p in doc.paragraphs]


def test_review_in_report():
    r = app.analyze(app.SAMPLES[0][-1],"aligned")
    i = r["candidates"][0]
    key = r["id"]+"_"+i["candidate_id"]
    review = app.review_record(i,r["id"],"edit","同学","更新的内容","复核意见")
    data = word_report(r,"双语术语",{key:review})
    text = "\n".join(p.text for p in Document(BytesIO(data)).paragraphs)
    assert "更新的内容" in text and "复核意见" in text and i["evidence"] in text
    assert "更新的内容" not in "\n".join(p.text for p in Document(BytesIO(word_report(r,"双语术语",{}))).paragraphs)


def test_no_hits():
    r = app.analyze("zzzzqqqqxxxxvvv","M0")
    assert "未找到" in overview(r)
    assert not Document(BytesIO(word_report(r,"原文",{}))).tables


def test_example_offline():
    result = analyze_document(DOC_SAMPLE, split_sections(DOC_SAMPLE), "demo", "example")
    for items in (result["summary"], result["chapters"][-1]["sentences"]):
        foreign=[i for i in items if i["language"]!="中文"]
        assert foreign and all(result["translations"][i["sentence"]] for i in foreign)


def test_session_dedup_and_failure(monkeypatch):
    calls = []
    def stub(s,source):
        calls.append((s,source))
        if s=="bad!":
            raise TimeoutError
        return "买方已付款。"
    monkeypatch.setattr(translation,"translate",stub)
    lines=["中文原句。","Покупатель оплатил товар.","Покупатель оплатил товар.","bad!"]
    items=[dict(sentence=s,language=language(s)) for s in lines]
    cache={}
    assert translation.fill_translations(items,cache,"ru")==1
    assert cache=={lines[1]:"买方已付款。"} and len(calls)==2
    translation.fill_translations(items[:3],cache,"ru")
    assert len(calls)==2
    assert analyze_document(lines[1], [], "test", "file")["summary"][0]["language"]!="中文"


def test_translation_transport(monkeypatch):
    class Fake:
        def get(self,url,**kw):
            assert kw["params"]["langpair"]=="fr|zh-CN"
            return self
        def raise_for_status(self): pass
        def json(self): return {"responseStatus":200,"responseData":{"translatedText":"卖方。","match":0.9},"matches":[{"segment":"Le vendeur.","translation":"卖方。"},{"segment":"Le vendeur expédie les biens.","translation":"卖方发货。"}]}
    monkeypatch.setattr(translation,"LOCAL","")
    monkeypatch.setattr(translation,"session",lambda:Fake())
    assert translation.translate("Le vendeur expédie les biens.","fr")=="卖方发货。"
