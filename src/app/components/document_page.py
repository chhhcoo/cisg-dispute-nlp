"""文档分析页面。负责人：C（调用 A 的 document 模块）

展示关键词、重要实体、摘要、章节总结；摘要句可定位原文。
"""
"""专业文档分析页面。负责人：C（调用 A 的 document 模块）"""

import streamlit as st
import tempfile
from pathlib import Path

# 调用 A 组提供的文档分析接口
from src.document import (
    parse_document,
    extract_keywords,
    summarize,
    summarize_sections
)


def render_document_page():

    st.markdown(
        '<div class="section-title">专业文档分析</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        "上传 CISG 国际贸易纠纷相关文档，"
        "系统将自动提取关键词、生成全文摘要和章节总结。"
    )

    # =========================
    # 1. 文件上传
    # =========================

    with st.container(border=True):

        uploaded_file = st.file_uploader(
            "上传专业文档",
            type=["pdf", "docx"],
            help="支持 PDF 和 DOCX 格式"
        )

        analyze_clicked = st.button(
            "开始分析",
            use_container_width=True,
            key="document_analyze"
        )

    # =========================
    # 2. 执行文档分析
    # =========================

    if analyze_clicked:

        if uploaded_file is None:

            st.warning("请先上传文件。")

            st.session_state.document_analyzed = False

        else:

            try:

                with st.spinner("正在解析文档并提取关键信息..."):

                    # 使用临时文件保存上传内容
                    suffix = Path(uploaded_file.name).suffix.lower()

                    with tempfile.NamedTemporaryFile(
                        delete=False,
                        suffix=suffix
                    ) as temp_file:

                        temp_file.write(uploaded_file.getbuffer())

                        temp_path = Path(temp_file.name)

                    try:

                        # 调用 A 组文档解析接口
                        parsed_result = parse_document(temp_path)

                    finally:

                        # 删除临时文件
                        temp_path.unlink(missing_ok=True)

                    # 获取解析后的全文
                    document_text = parsed_result["text"]

                    if not document_text.strip():

                        raise ValueError("未能从文档中提取到有效文本。")

                    # 调用 A 组关键词提取接口
                    keywords = extract_keywords(
                        document_text,
                        top_k=10
                    )

                    # 调用 A 组全文摘要接口
                    summary = summarize(
                        document_text,
                        ratio=0.2
                    )

                    # 调用 A 组章节总结接口
                    section_summaries = summarize_sections(
                        document_text,
                        ratio=0.2
                    )

                # 保存分析结果，防止页面重新运行后丢失
                st.session_state.document_result = {
                    "filename": uploaded_file.name,
                    "format": parsed_result["format"],
                    "backend": parsed_result["backend"],
                    "text": document_text,
                    "sections": parsed_result["sections"],
                    "keywords": keywords,
                    "summary": summary,
                    "section_summaries": section_summaries
                }

                st.session_state.document_analyzed = True

                st.success("文档分析完成！")

            except Exception as e:

                st.session_state.document_analyzed = False

                st.error(f"文档分析失败：{str(e)}")

    # =========================
    # 3. 展示分析结果
    # =========================

    if st.session_state.get("document_analyzed", False):

        result = st.session_state.document_result

        st.markdown("---")

        st.markdown("### 一、文档基本信息")

        col1, col2 = st.columns(2)

        with col1:

            st.write("**文件名称：**", result["filename"])

            st.write("**文件格式：**", result["format"].upper())

        with col2:

            st.write("**解析方式：**", result["backend"])

            st.write("**识别章节数：**", len(result["sections"]))

        # =========================
        # 4. 关键词提取
        # =========================

        st.markdown("### 二、关键词提取")

        keywords = result["keywords"]

        if keywords:

            keyword_data = [
                {
                    "关键词": term,
                    "权重": weight
                }
                for term, weight in keywords
            ]

            st.dataframe(
                keyword_data,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("没有提取到关键词。")

        # =========================
        # 5. 全文摘要
        # =========================

        st.markdown("### 三、全文摘要")

        summary = result["summary"]

        if summary:

            for index, item in enumerate(summary, 1):

                with st.container(border=True):

                    st.write(f"**摘要 {index}**")

                    st.write(item["sentence"])

                    st.caption(
                        f"原文位置：{item['source_loc']}"
                    )

        else:

            st.info("未能生成全文摘要。")

        # =========================
        # 6. 章节总结
        # =========================

        st.markdown("### 四、章节总结")

        section_summaries = result["section_summaries"]

        if section_summaries:

            for index, section in enumerate(
                section_summaries,
                1
            ):

                with st.expander(
                    f"{index}. {section['title']}"
                ):

                    st.caption(
                        f"章节位置：{section['source_loc']}"
                    )

                    for sentence in section["sentences"]:

                        st.write(
                            "• " + sentence["sentence"]
                        )

                        st.caption(
                            f"原文位置：{sentence['source_loc']}"
                        )

        else:

            st.info("没有识别到有效章节总结。")

        # =========================
        # 7. 原文查看
        # =========================

        with st.expander("查看文档解析后的全文"):

            st.text_area(
                "解析文本",
                value=result["text"],
                height=400,
                disabled=True,
                key="document_full_text"
            )

        st.caption(
            "文档分析结果仅供参考，摘要内容来自原文抽取，"
            "请结合原始文档进行人工核验。"
        )