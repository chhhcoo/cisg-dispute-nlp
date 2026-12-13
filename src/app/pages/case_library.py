"""案例库浏览页。Streamlit 多页面入口，显示在左侧导航栏。

负责人：A（前端，调用 src.case_library 后端服务）。
提供统计概览、条件筛选、自由文本检索、案例列表与详情查看。
"""

import streamlit as st

from src.case_library import (
    get_library_stats,
    get_filter_options,
    query_cases,
    search_cases,
    get_case_detail,
    get_solutions_count,
    DISPUTE_TYPE_LABELS,
)


def _type_label(value):
    return DISPUTE_TYPE_LABELS.get(value, value or "未标注")


st.set_page_config(page_title="案例库浏览", page_icon="📚", layout="wide")

st.markdown(
    '<div class="main-title" style="font-size:26px;">📚 案例库浏览与历史查询</div>',
    unsafe_allow_html=True,
)

st.caption(
    "数据来源：CISG-online 2023–2026 案例，已去重并按统一 schema 校验。"
    "事实与争议焦点为原文抽取，须人工核验后用于实验。"
)

# =========================
# 1. 统计概览
# =========================
stats = get_library_stats()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("案例总数", stats["total"])
c2.metric("纠纷组", stats["dispute_groups"])
c3.metric("含事实", stats["with_facts"])
c4.metric("含争点", stats["with_issues"])
c5.metric("裁判措施", get_solutions_count())

with st.expander("查看数据分布"):
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.write("**按争议类型**")
        for key, count in stats["by_dispute_type"].items():
            st.write(f"- {_type_label(key)}：{count}")
    with col_b:
        st.write("**按年份**")
        for key, count in stats["by_year"].items():
            st.write(f"- {key or '未标注'}：{count}")
    with col_c:
        st.write("**主要管辖地区（前 10）**")
        for key, count in list(stats["by_jurisdiction"].items())[:10]:
            st.write(f"- {key}：{count}")

st.divider()

# =========================
# 2. 查询方式：条件筛选 / 自由检索
# =========================
options = get_filter_options()
tab_filter, tab_search = st.tabs(["条件筛选", "自由文本检索"])

selected = []

with tab_filter:
    with st.container(border=True):
        fc1, fc2, fc3, fc4 = st.columns(4)
        with fc1:
            dispute_type = st.selectbox(
                "争议类型", ["全部"] + options["dispute_types"],
                format_func=lambda x: "全部" if x == "全部" else _type_label(x),
                key="lib_dispute_type",
            )
        with fc2:
            year = st.selectbox(
                "裁判年份", ["全部"] + options["years"], key="lib_year"
            )
        with fc3:
            jurisdiction = st.selectbox(
                "管辖地区", ["全部"] + options["jurisdictions"],
                key="lib_jurisdiction",
            )
        with fc4:
            language = st.selectbox(
                "语言", ["全部"] + options["languages"], key="lib_language"
            )
        keyword = st.text_input(
            "关键词（编号 / 名称 / 事实 / 争点）",
            placeholder="例如：fertilizer、delivery、买方",
            key="lib_keyword",
        )
        if st.button("查询案例", key="lib_query", type="primary"):
            st.session_state.lib_result = query_cases(
                dispute_type=dispute_type,
                year=year,
                jurisdiction=jurisdiction,
                language=language,
                keyword=keyword,
            )
            st.session_state.lib_mode = "filter"
    selected = st.session_state.get("lib_result", [])

with tab_search:
    with st.container(border=True):
        query_text = st.text_input(
            "输入检索词（空格分隔多个词）",
            placeholder="例如：buyer defective goods",
            key="lib_search_text",
        )
        sc1, sc2 = st.columns([1, 4])
        with sc1:
            if st.button("检索", key="lib_search_btn", type="primary"):
                st.session_state.lib_result = search_cases(query_text, limit=30)
                st.session_state.lib_mode = "search"
        selected = st.session_state.get("lib_result", [])

st.divider()

# =========================
# 3. 结果列表
# =========================
if not st.session_state.get("lib_result"):
    st.info("请设置查询条件并执行查询，默认展示空结果。")
else:
    st.subheader(f"查询结果：{len(selected)} 条")
    for case in selected:
        with st.expander(
            f"{case.get('case_id', '')} ｜ {_type_label(case.get('dispute_type'))} ｜ "
            f"{case.get('decision_date') or '日期未标注'} ｜ "
            f"{case.get('case_name', '')[:70]}"
        ):
            detail = get_case_detail(case.get("case_id"))
            if not detail:
                st.warning("未找到该案例详情。")
                continue
            st.write(f"**案件名称：** {detail.get('case_name', '')}")
            st.write(f"**争议类型：** {detail.get('dispute_type_label', '')}")
            st.write(f"**管辖地区：** {detail.get('jurisdiction') or '未标注'}")
            st.write(f"**裁判日期：** {detail.get('decision_date') or '未标注'}")
            st.write(f"**语言：** {detail.get('language') or '未标注'}")
            st.write(f"**纠纷组：** {detail.get('dispute_id', '')}")

            st.markdown("**事实（facts）**")
            facts = detail.get("facts") or []
            if facts:
                for i, fact in enumerate(facts, 1):
                    st.write(f"{i}. {fact}")
            else:
                st.caption("该案例未抽取到可定位的事实章节。")

            st.markdown("**争议焦点（issues）**")
            issues = detail.get("issues") or []
            if issues:
                for i, issue in enumerate(issues, 1):
                    st.write(f"{i}. {issue}")
            else:
                st.caption("该案例未抽取到可定位的争议焦点章节。")

            st.markdown("**历史裁判措施（solutions）**")
            solutions = detail.get("solutions") or []
            if solutions:
                for s in solutions:
                    st.write(
                        f"- [{s.get('status', 'unverified')}] "
                        f"{s.get('remedy_text', '')} "
                        f"（来源：{s.get('source_ref', '未提供')}）"
                    )
            else:
                st.caption("该案例暂无已入库的历史措施。")

            source_url = detail.get("source_url")
            if source_url:
                st.markdown(f"**原文链接：** {source_url}")
            page_ref = detail.get("page_ref")
            if page_ref:
                st.caption(f"原文定位：{page_ref}")
            if detail.get("notes"):
                st.caption(f"备注：{detail['notes']}")

st.caption(
    "检索与统计均基于本地已校验数据，不调用外部模型；"
    "结果仅供辅助参考，不构成法律意见。"
)
