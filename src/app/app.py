"""Streamlit 入口。负责人：C

启动：streamlit run src/app/app.py
两个入口：文档分析页 / 新案情分析页。
"""
import streamlit as st

# =========================
# 1. 页面基本配置
# =========================

st.set_page_config(
    page_title="CISG 国际贸易纠纷 NLP 辅助分析系统",
    page_icon="⚖️",
    layout="wide"
)

# =========================
# 2. CSS 页面样式
# =========================

st.markdown("""
<style>

/* 页面整体 */
.stApp {
    background-color: #f5f7fa;
}

/* 主标题 */
.main-title {
    text-align: center;
    font-size: 32px;
    font-weight: bold;
    color: #243b53;
    margin-top: 15px;
    margin-bottom: 35px;
}

/* 功能选择卡片 */
div.stButton > button {
    width: 80%;
    height: 40px;
    min-height:40px;
    padding:0;
    margin: 0 auto;
    border-radius: 100px;
    border: 1px solid #d9e2ec;
    background-color: rgba(211,211,211,0.1);
    color: #243b53;
    font-size: 30px !important;
    font-weight: 1000 !important;
    display:flex;
    align-items:center;
    justify-content:center;
    transition: 0.2s;
}

div.stButton button p {
    font-size: 20px !important;
    font-weight: 500 !important;
    color: #243b53 !important;
    line-height: 1.2 !important;
    margin:0;
}

div.stButton > button:hover {
    border: 2px solid #4a90e2;
    color: #2874c7;
    background-color: #edf5ff;
}

/* 免责声明 */
.disclaimer {
    text-align: center;
    color: #9099a5;
    font-size: 13px;
    border-top: 1px solid #e1e7ef;
    padding-top: 18px;
    margin-top: 50px;
}

/* 隐藏 Streamlit 默认页脚 */
footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# =========================
# 3. 初始化页面状态
# =========================

if "current_page" not in st.session_state:
    st.session_state.current_page = None

# =========================
# 4. 系统标题
# =========================

st.markdown(
    '<div class="main-title">'
    'CISG 国际贸易纠纷 NLP 辅助分析系统'
    '</div>',
    unsafe_allow_html=True
)


# =========================
# 5. 功能选择界面
# =========================

col1, col2 = st.columns([1,1],gap="small")

with col1:
    if st.button("专业文档分析", key="document_button",use_container_width=True):
        st.session_state.current_page = "document"
        st.session_state.document_uploaded = False
        st.rerun()

with col2:
    if st.button("新案情分析", key="case_button",use_container_width=True):
        st.session_state.current_page = "case"
        st.session_state.case_analyzed = False
        st.rerun()
        
# =========================
# 6. 页面调用
# =========================
if st.session_state.current_page == "document":

    from src.app.pages.document_page import render_document_page

    render_document_page()


elif st.session_state.current_page == "case":

    from src.app.pages.case_page import render_case_page

    render_case_page()

# =========================
# 7. 页面底部免责声明
# =========================

st.markdown("""
<div class="disclaimer">
    免责声明：本系统分析结果仅供参考，不构成法律意见。
    所有候选方案均须经过专业人员人工审核。
</div>
""", unsafe_allow_html=True)