"""新案情分析页面。负责人：C（调用 B 与 C 的接口）

展示要素提取、扩展词、命中依据、相关性排序、候选方案与来源、人工审核。
"""
import streamlit as st

from src.extraction.case_features import extract_case_features
from src.retrieval.search_service import get_service
from src.reasoning.solution_builder import build_solution
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
import uuid
# =========================
# 人工审核记录保存
# =========================

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parents[3]

REVIEW_DIR = PROJECT_ROOT / "data" / "review"
REVIEW_FILE = REVIEW_DIR / "review_records.jsonl"


def save_review_record(record):

    REVIEW_DIR.mkdir(parents=True, exist_ok=True)

    with open(REVIEW_FILE, "a", encoding="utf-8") as f:
        f.write(
            json.dumps(record, ensure_ascii=False) + "\n"
        )
def render_case_page():

    st.markdown(
        '<div class="section-title">新案情分析</div>',
        unsafe_allow_html=True
    )

    # =========================
    # 1. 案情输入区域
    # =========================

    with st.container(border=True):

        case_text = st.text_area(
            label="案情描述",
            placeholder="请输入新案例情况",
            height=220,
            label_visibility="collapsed",
            key="case_text"
        )

        st.markdown(
            "<div style='text-align:right;color:#7b8794;"
            "font-size:13px;margin-top:5px;'>搜索方式</div>",
            unsafe_allow_html=True
        )

        search_method = st.radio(
            "搜索方式",
            ["BM25基线搜索", "BM25扩展搜索"],
            horizontal=True,
            label_visibility="collapsed",
            key="search_method"
        )

    # =========================
    # 2. 开始分析按钮
    # =========================

    with st.container(key="analyze_button_container"):

        analyze_clicked = st.button(
            "开始分析",
            key="analyze_button",
            use_container_width=False
        )

    if analyze_clicked:

        if not case_text.strip():

            st.warning("请输入新案例情况。")

            st.session_state.case_analyzed = False

        else:

            st.session_state.case_analyzed = True

            st.session_state.current_case_text = case_text
            st.session_state.current_search_method = search_method
        # 为本次案件分析生成唯一编号
        st.session_state.case_analysis_id = (
            "CASE-" + uuid.uuid4().hex[:12]
        )
    # =========================
    # 3. 分析报告
    # =========================

    if st.session_state.get("case_analyzed", False):

        case_text = st.session_state.current_case_text
        search_method = st.session_state.current_search_method

        st.divider()

        st.markdown(
            '<div class="section-title">新案情分析报告</div>',
            unsafe_allow_html=True
        )

        # =========================
        # 3.1 当前案件基本信息
        # =========================

        st.markdown("### 一、当前案件基本信息")

        with st.container(border=True):

            st.write("**案件描述：**")
            st.write(case_text)

            st.write(f"**检索方式：** {search_method}")

        # =========================
        # 3.2 案情要素提取
        # =========================

        st.markdown("### 二、案情要素提取")

        try:

            with st.spinner("正在提取案情要素..."):

                features = extract_case_features(case_text)

            if features.get("ok") is False:

                st.error(features["error"])
                return

            # 关键词
            st.markdown("**提取关键词：**")

            keywords = features.get("keywords", [])

            if keywords:

                keyword_html = "".join(
                    f'<span class="keyword-tag">{word}</span>'
                    for word in keywords
                )

                st.markdown(
                    keyword_html,
                    unsafe_allow_html=True
                )

            else:

                st.write("未提取到关键词。")

            # 事实
            st.markdown("**识别到的事实或主张句：**")

            facts = features.get("facts", [])

            if facts:

                for i, fact in enumerate(facts, 1):
                    st.write(f"{i}. {fact}")

            else:

                st.info("未识别到包含预设领域特征的事实句。")

            # 证据定位
            st.markdown("**证据定位：**")

            evidence = features.get("evidence", [])

            if evidence:

                for item in evidence:

                    st.write(
                        f"- 字段：{item.get('field', '未知')}；"
                        f"匹配内容：{item.get('text', '')}；"
                        f"字符位置：{item.get('start', '')}"
                        f"—{item.get('end', '')}"
                    )

            else:

                st.write("暂无证据定位信息。")

            if features.get("notes"):
                st.caption(features["notes"])

            # =========================
            # 3.3 历史案例检索
            # =========================

            st.markdown("### 三、历史案例检索结果")

            if search_method == "BM25基线搜索":
                mode = "M0"
            else:
                mode = "M2"

            query = {
                **features,
                "mode": mode,
                "top_k": 5
            }

            with st.spinner("正在检索历史案例..."):

                service = get_service(
                    need_model=(mode in {"M2", "M3"})
                )

                explanation = service.explain(query)

                results = explanation["results"]

            if not isinstance(results, list):
                st.error("检索模块返回的数据格式不正确。")
                return

            if not results:

                st.warning("暂未检索到相关历史案例。")

            else:

                st.success(
                    f"检索完成，共找到 {len(results)} 条相关案例。"
                )

                for i, result in enumerate(results, 1):

                    with st.container(border=True):

                        st.markdown(f"#### 历史案例 {i}")

                        st.write(
                            f"**案例编号：** "
                            f"{result.get('case_id', '暂无数据')}"
                        )

                        st.write(
                            f"**案例名称：** "
                            f"{result.get('case_name', '暂无数据')}"
                        )

                        score = result.get(
                            "score",
                            result.get("base_score", 0)
                        )

                        st.write(f"**相关性得分：** {score}")

                        st.write(
                            f"**命中关键词：** "
                            f"{', '.join(result.get('matched_terms', [])) or '无'}"
                        )

                        st.write(
                            f"**扩展词：** "
                            f"{', '.join(result.get('expansion_terms', [])) or '无'}"
                        )

                        st.write(
                            f"**证据来源：** "
                            f"{result.get('source_url') or '暂无来源链接'}"
                        )

                        st.write(
                            f"**原文定位：** "
                            f"{result.get('page_ref') or '暂无定位信息'}"
                        )

            # =========================
            # 3.4 CBR 候选方案生成
            # =========================

            st.markdown("### 四、候选方案")

            if not results:

                st.info(
                    "没有检索到历史案例，暂时无法生成候选方案。"
                )

            else:

                with st.spinner("正在进行案例推理并生成候选方案..."):

                    candidate_solutions = build_solution(
                        results,
                        features
                    )
                # 保存候选方案，供后面的人工审核区域使用
                st.session_state.candidate_solutions = candidate_solutions
                if not candidate_solutions:

                    st.warning(
                        "检索到历史案例，但没有找到符合当前条件的"
                        "已核验历史措施。"
                    )

                else:

                    st.success(
                        f"CBR 推理完成，共生成 "
                        f"{len(candidate_solutions)} 条候选方案。"
                    )

                    for i, candidate in enumerate(
                        candidate_solutions,
                        1
                    ):

                        with st.container(border=True):

                            st.markdown(f"#### 候选方案 {i}")

                            # 历史措施
                            st.write("**历史裁判措施：**")

                            st.write(
                                candidate.get(
                                    "remedy_text",
                                    "暂无措施内容"
                                )
                            )

                            # 适用条件
                            st.write("**措施适用条件：**")

                            st.write(
                                candidate.get(
                                    "condition",
                                    "未提供明确条件"
                                )
                            )

                            # 条件判断
                            status = candidate.get(
                                "status",
                                "unknown"
                            )

                            if status == "satisfied":

                                st.success("条件判断：已满足")

                            elif status == "unsatisfied":

                                st.error("条件判断：不满足")

                            else:

                                st.warning("条件判断：未知，需人工核验")

                            # 判断说明
                            st.write("**判断说明：**")

                            st.write(
                                candidate.get(
                                    "note",
                                    "暂无判断说明"
                                )
                            )

                            # 证据来源
                            st.write("**证据来源：**")

                            st.write(
                                candidate.get(
                                    "source",
                                    "暂无来源信息"
                                )
                            )

                    st.info(
                        "以上候选方案均来自已核验的历史措施记录。"
                        "条件未知的方案仅作为附条件参考，"
                        "不能直接认定其适用于当前案件。"
                    )

        except Exception as e:

            st.error(f"分析过程中出现错误：{e}")

    # =========================
    # 4. 人工审核与修改
    # =========================

        # =========================
    # 4. 人工审核与修改
    # =========================

    if st.session_state.get("case_analyzed", False):

        st.markdown("### 五、人工审核与修改")

        # 本次案件分析编号
        case_analysis_id = st.session_state.case_analysis_id

        # 检查候选方案是否存在
        if "candidate_solutions" in st.session_state:

            candidates = st.session_state.candidate_solutions

        else:

            candidates = []

        if not candidates:

            st.info("当前没有候选方案可供审核。")

        else:

            for i, candidate in enumerate(candidates, 1):

                # 候选方案编号
                candidate_id = candidate.get(
                    "candidate_id",
                    f"{case_analysis_id}-C{i}"
                )

                remedy_text = candidate.get(
                    "remedy_text",
                    "暂无措施内容"
                )

                with st.container(border=True):

                    st.markdown(f"#### 候选方案 {i}")

                    st.write("**原始候选方案：**")
                    st.write(remedy_text)

                    # 审核操作
                    action = st.selectbox(
                        "审核操作",
                        ["accept", "edit", "reject"],
                        format_func=lambda x: {
                            "accept": "接受",
                            "edit": "修改",
                            "reject": "拒绝"
                        }[x],
                        key=f"action_{case_analysis_id}_{candidate_id}"
                    )

                    # 修改后的方案
                    if action == "edit":

                        after = st.text_area(
                            "修改后的方案内容",
                            value=remedy_text,
                            key=f"after_{case_analysis_id}_{candidate_id}"
                        )

                    else:

                        after = remedy_text

                    # 审核人员
                    reviewer = st.text_input(
                        "审核人员",
                        key=f"reviewer_{case_analysis_id}_{candidate_id}"
                    )

                    # 审核意见
                    note = st.text_area(
                        "审核意见",
                        key=f"note_{case_analysis_id}_{candidate_id}"
                    )

                    if st.button(
                        "提交审核",
                        key=f"submit_{case_analysis_id}_{candidate_id}"
                    ):

                        if not reviewer.strip():

                            st.warning("请填写审核人员。")

                        elif action == "edit" and not after.strip():

                            st.warning("修改后的方案不能为空。")

                        else:

                            record = {
                                "timestamp": datetime.now(
                                    timezone(timedelta(hours=8))
                                ).isoformat(timespec="seconds"),

                                "case_analysis_id": case_analysis_id,

                                "candidate_id": candidate_id,

                                "source_case_id": candidate.get(
                                    "source_case_id"
                                ),

                                "source_remedy_id": candidate.get(
                                    "remedy_id"
                                ),

                                "action": action,

                                "before": remedy_text,

                                "after": after,

                                "reviewer": reviewer,

                                "note": note
                            }

                            save_review_record(record)

                            st.success("审核记录保存成功！")

                            st.json(record)

        st.caption(
            "人工审核记录仅用于保存本次审核结果，"
            "不会自动修改历史措施库 solutions.jsonl。"
        )