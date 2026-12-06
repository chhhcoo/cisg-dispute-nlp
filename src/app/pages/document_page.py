"""文档分析页面。负责人：C（调用 A 的 document 模块）

展示关键词、重要实体、摘要、章节总结；摘要句可定位原文。
"""
import streamlit as st


# ==========================================
# 1. 虚拟文档分析接口
# 后续接入 A 组模块时，只需要替换这个函数
# ==========================================

def mock_document_analysis(file):
    """
    虚拟文档分析接口。

    当前仅返回模拟数据，不进行真正的 PDF/DOCX 内容解析。
    后续替换为 A 组的实际文档分析函数。
    """

    return {
        "filename": file.name,

        "keywords": [
            "CISG",
            "International Sales Contract",
            "Breach of Contract",
            "Damages",
            "Delivery Obligations"
        ],

        "summary": (
            "This document concerns an international sales dispute "
            "involving contractual obligations, delivery issues and "
            "the application of the CISG. The parties have raised "
            "disputes regarding contractual performance and possible remedies."
        ),

        "paragraph_summaries": [
            {
                "title": "第一部分：案件背景",
                "content": (
                    "介绍合同双方的基本情况、合同订立过程以及争议产生的背景。"
                )
            },
            {
                "title": "第二部分：争议焦点",
                "content": (
                    "围绕合同履行、货物交付以及双方争议展开分析。"
                )
            },
            {
                "title": "第三部分：法律分析",
                "content": (
                    "分析相关合同义务以及 CISG 在本案中的适用情况。"
                )
            },
            {
                "title": "第四部分：裁判结果",
                "content": (
                    "展示法院或仲裁机构对相关争议作出的处理结果。"
                )
            }
        ]
    }


# ==========================================
# 2. 专业文档分析页面
# ==========================================

def render_document_page():

    st.markdown(
        '<div class="section-title">专业文档分析</div>',
        unsafe_allow_html=True
    )

    st.write(
        "上传 CISG 国际贸易纠纷相关文档，"
        "系统将提取关键词、生成案例摘要并进行分段总结。"
    )

    # --------------------------------------
    # 文件上传区域
    # --------------------------------------

    with st.container(border=True):

        st.markdown("### 上传专业文档")

        uploaded_file = st.file_uploader(
            "请选择 PDF 或 DOCX 文件",
            type=["pdf", "docx"],
            key="document_file"
        )

        if uploaded_file is not None:

            st.success(f"已选择文件：{uploaded_file.name}")

            st.caption(
                f"文件大小：{uploaded_file.size / 1024:.2f} KB"
            )

    # --------------------------------------
    # 开始分析按钮
    # --------------------------------------

    with st.container():

        col1, col2, col3 = st.columns([1, 1, 1])

        with col2:
            analyze_clicked = st.button(
                "开始分析",
                key="document_analyze_button",
                use_container_width=True
            )

    # --------------------------------------
    # 执行虚拟分析
    # --------------------------------------

    if analyze_clicked:

        if uploaded_file is None:

            st.warning("请先上传 PDF 或 DOCX 文件。")

        else:

            with st.spinner("正在分析文档，请稍候..."):

                try:
                    result = mock_document_analysis(uploaded_file)

                    st.session_state.document_result = result
                    st.session_state.document_uploaded = True

                except Exception as e:

                    st.error(f"文档分析失败：{str(e)}")

    # --------------------------------------
    # 展示分析报告
    # --------------------------------------

    if st.session_state.get("document_uploaded", False):

        result = st.session_state.get("document_result")

        if result:

            st.markdown("---")

            st.markdown("## 文档分析报告")

            st.caption(
                f"分析文件：{result['filename']}"
            )

            # 关键词

            with st.container(border=True):

                st.markdown("### 一、关键词")

                keywords_html = ""

                for keyword in result["keywords"]:

                    keywords_html += (
                        f'<span class="keyword-tag">'
                        f'{keyword}</span> '
                    )

                st.markdown(
                    keywords_html,
                    unsafe_allow_html=True
                )

            # 案例摘要

            with st.container(border=True):

                st.markdown("### 二、案例摘要")

                st.write(result["summary"])

            # 分段总结

            with st.container(border=True):

                st.markdown("### 三、分段总结")

                for index, paragraph in enumerate(
                    result["paragraph_summaries"],
                    start=1
                ):

                    st.markdown(
                        f"**{index}. {paragraph['title']}**"
                    )

                    st.write(paragraph["content"])

                    if index != len(result["paragraph_summaries"]):
                        st.markdown("---")