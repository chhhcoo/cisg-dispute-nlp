"""案例库浏览、组合筛选与原文查询。"""

import streamlit as st

from src.app.components.ui import case_card, desc, hero, info_counts, part
from src.case_library import (
    DISPUTE_TYPE_LABELS,
    get_case_detail,
    get_filter_options,
    get_library,
    get_library_stats,
    get_solutions_count,
    query_cases,
    search_cases,
)
from src.case_library.reading import LANG, place, title
from src.extraction.terms import topics


def _clear():
    for key in ["lib_type", "lib_year", "lib_place", "lib_language"]:
        st.session_state[key] = "全部"
    st.session_state.lib_keyword = ""


def _filter(cases, keyword):
    if not keyword.strip():
        return list(cases)
    # 可直接按案号、英文案名、中文标题搜索，也可使用双语主题。
    query = keyword.strip().lower()
    labels = set(topics(query))
    raw_query = query if not labels else ""
    hits = {c["case_id"]: c for c in search_cases(raw_query, limit=len(cases), cases=cases)}
    matches = {}
    for c in cases:
        content = "\n".join(c["facts"] + c["issues"])
        matches[c["case_id"]] = len(labels.intersection(topics(content))) if labels else 0
        if (
            query in title(c).lower()
            or query in c["case_id"].lower()
            or query in c["case_name"].lower()
            or query in content.lower()
            or matches[c["case_id"]]
        ):
            hits[c["case_id"]] = c
    return sorted(
        hits.values(),
        key=lambda c: (
            query not in c["case_id"].lower(),
            query not in title(c).lower(),
            -matches[c["case_id"]],
        ),
    )


def render_library():
    hero(
        "历史案例库",
        "按争议类型、裁判年份、管辖地区与文书语种查找案例，查看事实、争点及历史措施。",
        "03　案例查阅",
    )
    stats = get_library_stats()
    with st.container(key="libraryStats"):
        info_counts(
            [
                ("案例记录", stats["total"]),
                ("纠纷组", stats["dispute_groups"]),
                ("含事实摘录", stats["with_facts"]),
                ("历史措施", get_solutions_count()),
            ]
        )
        with st.expander("查看案例分布与字段覆盖"):
            a, b, c = st.columns(3)
            for section, label, pairs in [
                (
                    a,
                    "争议类型",
                    [
                        (DISPUTE_TYPE_LABELS.get(k, k), v)
                        for k, v in stats["by_dispute_type"].items()
                    ]
                    + [("含争点的记录", stats["with_issues"])],
                ),
                (b, "裁判年份", [(k or "未标注", v) for k, v in stats["by_year"].items()]),
                (
                    c,
                    "主要管辖地区",
                    [(place({"jurisdiction": k}), v) for k, v in stats["by_jurisdiction"].items()][
                        :10
                    ],
                ),
            ]:
                with section:
                    part(label)
                    for name, n in pairs:
                        desc(f"{name}　{n} 条")
    options = get_filter_options()
    records = get_library()
    with st.container(key="filters"):
        part("筛选案例", "可组合使用多个条件")
        a, b, c, d = st.columns(4)
        with a:
            category = st.selectbox(
                "争议类型",
                ["全部", *options["dispute_types"]],
                format_func=lambda k: DISPUTE_TYPE_LABELS.get(k, k),
                key="lib_type",
            )
        with b:
            year = st.selectbox("裁判年份", ["全部", *reversed(options["years"])], key="lib_year")
        with c:
            region = st.selectbox(
                "管辖地区", ["全部"] + sorted({place(c) for c in records}), key="lib_place"
            )
        with d:
            language = st.selectbox(
                "文书语种",
                ["全部", *options["languages"]],
                format_func=lambda k: LANG.get(k, k),
                key="lib_language",
            )
        a, b = st.columns([5, 1], vertical_alignment="bottom")
        with a:
            keyword = st.text_input(
                "搜索案例",
                placeholder="输入案号、案名或争点，例如 4973、预付款、迟延交货",
                key="lib_keyword",
                label_visibility="collapsed",
            )
        with b:
            st.button("重置筛选", on_click=_clear, width="stretch")
    rows = query_cases(dispute_type=category, year=year, language=language)
    if region != "全部":
        rows = [r for r in rows if place(r) == region]
    rows = _filter(rows, keyword)
    if not rows:
        st.info("没有符合条件的案例，试试减少筛选条件或换一个检索词。")
        return
    per_page = 6
    total = (len(rows) + per_page - 1) // per_page
    signature = (category, year, region, language, keyword)
    if st.session_state.get("lib_sig") != signature:
        st.session_state.lib_sig = signature
        st.session_state["lib_page"] = 1
    a, b = st.columns([4, 1], vertical_alignment="center")
    with a:
        part(f"找到 {len(rows)} 条记录")
    with b:
        page = st.selectbox(
            "结果页",
            range(1, total + 1),
            format_func=lambda n: f"第 {n} / {total} 页",
            key="lib_page",
            label_visibility="collapsed",
        )
    for c in rows[(page - 1) * per_page : page * per_page]:
        with st.container(key="paper_lib_" + c["case_id"]):
            case_card(get_case_detail(c["case_id"]), show_solutions=True)
