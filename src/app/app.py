"""在仓库根目录执行 python -m streamlit run src/app/app.py。"""

import sys
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
if str(HERE.parents[1]) not in sys.path:
    sys.path.insert(0, str(HERE.parents[1]))

from src.app.components.case_page import render_case_page
from src.app.components.document_page import render_document_page
from src.app.components.ui import html
from src.app.pages.case_library import render_library

st.set_page_config(
    page_title="国际货物买卖纠纷辅助分析系统",
    page_icon="⚖",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.html(HERE / "style.css")
pages = [
    st.Page(render_case_page, title="新案情分析", default=True),
    st.Page(render_document_page, title="专业文档分析", url_path="documents"),
    st.Page(render_library, title="案例库", url_path="library"),
]
page = st.navigation(pages, position="hidden")
with st.container(key="mast"):
    cols = st.columns([5.8, 1.6, 1.8, 1.15], vertical_alignment="center")
    with cols[0]:
        html("""<div class="brand"><svg viewBox="0 0 32 32" fill="none" stroke="#ffedd1" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.6">
        <path d="M16 4v22M10 27h12M5 10l11-3 11 3M7 10l-5 10h10L7 10zm18 0-5 10h10l-5-10zM2 20q5 6 10 0m8 0q5 6 10 0"/>
        <circle cx="16" cy="7" r="1.7" fill="#ffedd1"/></svg><strong>CISG</strong><span>国际货物买卖纠纷辅助分析系统</span></div>""")
    for col, item in zip(cols[1:], pages):
        with col:
            st.page_link(item, width="stretch")
page.run()
html(
    '<div class="foot"><span>资料来源　CISG-online 公开案例库</span><span>仅供案例研究，候选措施须结合原始材料和适用条件复核。</span></div>'
)
