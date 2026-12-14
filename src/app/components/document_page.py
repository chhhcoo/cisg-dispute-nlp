"""文档导读与抽取式摘要。主题用中文显示，原句按语言分开并附来源。"""

import re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from src.document import parse_document, split_sections
from src.document.translation import EXAMPLE, LOCAL, SOURCES, fill_translations
from src.document.keywords import keyword_details
from src.document.preprocessing import _PAGE_MARKER_RE
from src.document.summary import grouped_summary
from src.extraction.terms import WEAK, topics

from .ui import desc, group, guide, hero, part, quote

DOC_SAMPLE = """一、交易背景
双方签订设备买卖合同，约定分批交货。买方已支付预付款。卖方迟延交付首批设备。
二、验货与通知
买方在验货时发现设备存在质量瑕疵，随后发出书面通知。买方要求更换设备并主张损害赔偿。
三、争议焦点
The seller disputed the inspection report. The buyer requested replacement and damages under the sales contract. The parties disagreed about whether the buyer gave notice within a reasonable time."""
LANGS = ("中文", "英文", "中英混排", "其他")


def language(text):
    if re.search(r"[ぁ-ヿ가-힣]", text):
        return "其他"
    if any(ch.isalpha() and not re.match(r"[A-Za-z㐀-鿿]", ch) for ch in text):
        return "其他"
    zh = len(re.findall(r"[\u3400-\u9fff]", text))
    en = len(re.findall(r"[A-Za-z]+", text))
    if zh and (en >= 2 or re.search(r"[a-z]{4,}", text)):
        return "中英混排"
    if zh and (not en or zh >= 4):
        return "中文"
    if en and re.search(r"\b(le|la|les|des|du|und|der|die|das|dem|ein|el|los|las|del|gli|della|que|pour|una|avec|den)\b", text.lower()) and not re.search(r"\b(the|was|shall|were|under)\b",text.lower()):
        return "其他"
    return "英文" if en else "其他"


def analyze_document(text, sections, filename, source_id):
    if not any(c.isalpha() for c in _PAGE_MARKER_RE.sub("", text)):
        raise ValueError("没有读到可分析的文字。扫描件请先进行文字识别。")
    if len(text) > 700000:
        raise ValueError("正文过长，请按章节拆成较小的文档。")
    # 用 Word 自带的标题样式重建分章边界，PDF 保留原始页码标记。
    content = text
    if filename.lower().endswith(".docx") and sections:
        content = "\n\n".join("# " + s["title"] + "\n" + s["text"] for s in sections)
    keywords = keyword_details(content, 18, sections)
    summary = grouped_summary(content, language)
    chapters = []
    if len(sections) > 1:
        for section in sections:
            sentences = grouped_summary(section["text"], language, limit=4)
            for item in sentences:
                if item["source_loc"] == "全文":
                    item["source_loc"] = section["source_loc"]
            if sentences:
                chapters.append({"title": section["title"], "sentences": sentences})
    return dict(
        filename=filename,
        source_id=source_id,
        translations=dict(EXAMPLE) if text==DOC_SAMPLE else {},
        text=text,
        keywords=keywords,
        summary=summary,
        chapters=chapters,
        section_count=len(sections),
    )


def _translation_controls(result, items, scope, label):
    cache = result["translations"]
    pending = {i["sentence"] for i in items if i["language"] != "中文" and i["sentence"] not in cache}
    if not pending:
        return
    source = "auto"
    if LOCAL:
        st.caption("点击后由本机 LibreTranslate 服务翻译所选摘录。")
    else:
        options = ["Google · 自动识别"] + ["MyMemory · " + name for name in SOURCES]
        # Source selection can always be overridden for multilingual documents.
        sample = " ".join(sorted(pending))[:2000]
        likely = next((name for name,pattern in [
            ("日语",r"[ぁ-ヿ]"),("韩语",r"[가-힣]"),("俄语",r"[А-Яа-я]"),
            ("法语",r"\b(?:les|une|vendeur|acheteur|marchandises|contrat)\b"),
            ("德语",r"\b(?:der|die|das|verkäufer|käufer|ware)\b"),
            ("西班牙语",r"\b(?:los|las|vendedor|comprador|contrato)\b"),
            ("英语",r"\b(?:the|and|buyer|seller|received|shall|was)\b"),
        ] if re.search(pattern, sample, re.I)), None)
        index = options.index("MyMemory · " + likely) if likely else 0
        provider = st.selectbox("翻译服务与原文语种", options, index=index,
                                key="provider_"+scope+"_"+result["source_id"])
        source = SOURCES.get(provider.split(" · ")[1],"auto")
        st.caption("仅用于公开材料。点击后将本范围内待译的外文和混排摘录发给所选服务，第三方可能保存文本。请勿发送敏感信息。")
    if st.button(label + f"（待译{len(pending)}句）", icon=":material/translate:",
                 key="translate_"+scope+"_"+result["source_id"]):
        with st.spinner("正在逐句翻译…"):
            failed = fill_translations(items, cache, source)
        if failed:
            st.warning(f"{failed}句未能取得中文译文。原句已保留，请检查网络或切换翻译服务后重试。")
        else:
            st.rerun()
    if len(pending)>12:
        st.caption("每次最多翻译12句，点击可继续。全文摘要和章节中重复的原句共用译文。")


def _excerpt(item, result):
    sentence = item["sentence"]
    quote(sentence, item["source_loc"])
    translated = result["translations"].get(sentence)
    if translated:
        with st.container(border=True):
            st.caption("中文译文 · 示例对照" if result["source_id"]=="example" else "中文译文 · 机器翻译，请核对原文")
            st.text(translated)


def _show(result):
    rows = result["keywords"]
    summary = result["summary"]
    main = [r for r in rows if r["group"] != "原文词" and r["label"] not in WEAK][:10]
    with st.container(key="glossary"):
        part("中文主题导读", f"{result['section_count']} 个章节　{len(summary)} 句摘要")
        desc(result["filename"])
        if main:
            for kind, label in (
                ("争议", "争议线索"),
                ("救济", "救济线索"),
                ("交易", "交易要素"),
                ("条款", "条款提及"),
            ):
                group(
                    label,
                    [r["label"] for r in main if r["group"] == kind],
                    "warm" if kind == "救济" else "",
                )
        else:
            desc("未提取到明确的贸易争议主题，可在下方查看原文高频词和摘要。")
        if rows:
            with st.expander("关键词权重与原文用词"):
                st.dataframe(
                    [
                        {
                            "中文主题": r["label"] if r["group"] != "原文词" else "其他原词",
                            "原文表述": "、".join(r["forms"][:5]),
                            "出现次数": r["count"],
                            "权重": r["score"],
                        }
                        for r in rows
                        if r["label"] not in WEAK or not main
                    ],
                    hide_index=True,
                    width="stretch",
                )
                desc("同义表述合并计次，按章节词频与逆文档频率加权。表中保留原词，便于核对。")
    if result["translations"] and result["source_id"]!="example":
        if st.button("清除本篇译文",key="clear_translations"):
            result["translations"].clear()
            st.rerun()
    overview, chapters, original = st.tabs(["全文摘要", "章节总结", "文档原文"])
    with overview:
        with st.container(key="paper_summary"):
            part("原句摘要", "按原文顺序排列")
            _translation_controls(result, summary, "summary", "翻译全文摘要")
            available = [name for name in LANGS if any(i["language"] == name for i in summary)]
            if available:
                chosen = (
                    st.segmented_control(
                        "摘要原文语种",
                        available,
                        default=next((name for name in available if name != "中文"), available[0]),
                        selection_mode="single",
                        required=True,
                        key="summary_" + result["source_id"],
                    )
                    if len(available) > 1
                    else available[0]
                )
                excerpts = [item for item in summary if item["language"] == chosen]
                desc(f"按摘录语种分组，当前为{chosen}原句，共{len(excerpts)}句。")
                for item in excerpts[:12]:
                    _excerpt(item, result)
                if len(excerpts) > 12:
                    with st.expander(f"展开其余{len(excerpts) - 12}句"):
                        for item in excerpts[12:]:
                            _excerpt(item, result)
            else:
                desc("未找到可摘录的正文句子。")
    with chapters:
        if not result["chapters"]:
            desc("这份材料没有可单独划分的章节，请查看全文摘要。")
        sections = result["chapters"]
        start = 0
        if len(sections) > 10:
            start = st.selectbox(
                "选择章节范围",
                list(range(0, len(sections), 10)),
                format_func=lambda n: f"第 {n + 1} 至 {min(n + 10, len(sections))} 节",
                key="section_" + result["source_id"],
            )
        visible = sections[start : start + 10]
        _translation_controls(result, [i for section in visible for i in section["sentences"]],
                              f"chapter{start}", "翻译本页章节总结")
        for i, section in enumerate(visible, start + 1):
            labels = list(
                dict.fromkeys(topics(" ".join(s["sentence"] for s in section["sentences"])))
            )
            with st.expander(f"第{i}节　" + ("、".join(labels[:3]) or "原文摘录")):
                quote(section["title"], "原始标题")
                for lang in LANGS:
                    lines = [s for s in section["sentences"] if language(s["sentence"]) == lang]
                    if lines:
                        part(lang + "摘录")
                        for sentence in lines:
                            _excerpt(sentence, result)
    with original:
        st.text_area(
            "解析后的原始文本",
            value=result["text"],
            height=380,
            disabled=True,
            key="raw_" + result["source_id"],
        )


def _discard_result():
    st.session_state.pop("document_result", None)


def render_document_page():
    hero(
        "专业文档分析",
        "从判决、仲裁裁决或专业报告中提取主题和关键原句，按页码与章节回查。",
        "02　文档阅读",
    )
    state = st.session_state
    left, right = st.columns([2.15, 1], gap="medium")
    with left, st.container(key="upload"):
        part("上传专业文档", "文件仅在本机解析")
        file = st.file_uploader(
            "选择PDF或Word文档",
            type=["pdf", "docx"],
            key="upload_doc",
            label_visibility="collapsed",
            on_change=_discard_result,
            max_upload_size=50,
        )
        a, b = st.columns([1, 1])
        with a:
            run = st.button(
                "分析文档", type="primary", icon=":material/description:", width="stretch"
            )
        with b:
            demo = st.button(
                "试读示例文档",
                icon=":material/menu_book:",
                width="stretch",
                disabled=file is not None,
            )
    with right, st.container(key="docguide"):
        part("阅读方式")
        guide(
            [
                ("先看中文主题", "把不同语言的同义术语归在一起。"),
                ("中外文对照", "全文摘要和章节总结可逐句查看中文译文。"),
                ("回到文档核对", "按页码或章节定位需要复查的表述。"),
            ]
        )
    if demo or run:
        state.pop("document_result", None)
        try:
            with st.spinner("正在整理文档主题与原句…"):
                if demo:
                    result = analyze_document(
                        DOC_SAMPLE, split_sections(DOC_SAMPLE), "中英双语示例材料", "example"
                    )
                elif file:
                    current = sha256(file.getbuffer()).hexdigest()
                    if file.size > 50 * 1024 * 1024:
                        raise ValueError("请上传不超过50MB的文档。")
                    with TemporaryDirectory() as d:
                        path = Path(d) / ("input" + Path(file.name).suffix.lower())
                        path.write_bytes(file.getbuffer())
                        parsed = parse_document(path)
                    result = analyze_document(
                        parsed["text"], parsed["sections"], file.name, current
                    )
                else:
                    raise ValueError("请先上传文档，或点击“试读示例文档”。")
                state.document_result = result
        except (ValueError, RuntimeError) as exc:
            st.warning(str(exc))
        except Exception:
            st.error("无法读取该文档，请确认文件格式正确、未加密且能正常打开。")
    if state.get("document_result"):
        _show(state.document_result)
        st.button("清除分析结果", on_click=_discard_result)
