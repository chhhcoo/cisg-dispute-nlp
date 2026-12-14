"""新案情，从主题检索到人工复核。每次有效查询独立保存，避免旧候选串入新案。"""

import json
import uuid
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec

import streamlit as st

from src.app.report import overview, word_report
from src.case_library import get_case_detail
from src.case_library.reading import remedy
from src.reasoning.relevance import select_for_review
from src.reasoning.solution_builder import build_solution
from src.retrieval.aligned import get_aligned_service
from src.retrieval.search_service import get_service, read_config

from .ui import (
    ROOT,
    case_card,
    desc,
    esc,
    group,
    hero,
    html,
    note,
    part,
    quote,
    source_link,
)

REVIEW_FILE = ROOT / "data/review/review_records.jsonl"
SAMPLES = [
    (
        "分批交货与拒付货款",
        ":material/local_shipping:",
        "双方约定分批交付化学品，卖方首批迟延交货。买方发现货物的化学成分和粒度与合同不符，发出异议通知后拒付货款。卖方要求买方支付已交批次的价款。",
    ),
    (
        "设备缺陷与更换请求",
        ":material/manufacturing:",
        "买方收到设备后在验货时发现质量瑕疵，部分电池无法使用。买方在三天内通知卖方，要求更换货物并主张损害赔偿。",
    ),
    (
        "出口许可与不可抗力",
        ":material/public:",
        "A seller agreed to export corn in several shipments. After the first shipment, the seller could not obtain an export license and failed to deliver the remaining goods. The seller invoked force majeure.",
    ),
]
MODES = {
    "aligned": "双语术语检索",
    "M0": "原文检索 · M0",
    "M1": "关键词检索 · M1",
    "M2": "词向量扩展 · M2",
    "M3": "领域过滤 · M3",
}
DESCRIPTIONS = {
    "aligned": "匹配中英文争议术语，优先返回有共同主题的案例。",
    "M0": "按输入原文分词，使用 BM25 基线排序。",
    "M1": "用筛选后的原文关键词检索同语言案例。",
    "M2": "从本地英文词向量中提取近邻词，补充原文查询。",
    "M3": "在向量扩展基础上，只保留同一领域组的候选词。",
}


def save_review_record(record):
    REVIEW_FILE.parent.mkdir(parents=True, exist_ok=True)
    with REVIEW_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def review_record(item, analysis_id, action, reviewer, after, note_text):
    if not reviewer.strip():
        raise ValueError("请填写审核人。")
    if action == "edit" and not after.strip():
        raise ValueError("请填写修订后的内容。")
    return dict(
        timestamp=datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
        case_analysis_id=analysis_id,
        candidate_id=item["candidate_id"],
        source_case_id=item["source_case_id"],
        source_remedy_id=item["source_remedy_id"],
        action=action,
        before=item["remedy_text"],
        after=after if action == "edit" else item["remedy_text"],
        reviewer=reviewer.strip(),
        note=note_text.strip(),
    )


def _review(item, analysis_id):
    prefix = analysis_id + "_" + item["candidate_id"]
    with st.expander("记录审核意见"):
        prior = st.session_state.get("saved_reviews", {}).get(prefix)
        actions = {"accept": "接受", "edit": "修改", "reject": "拒绝"}
        if prior:
            st.success(f"已保存审核记录　{actions[prior['action']]}")
            return
        action = st.radio(
            "处理方式", list(actions), format_func=actions.get, horizontal=True, key="act_" + prefix
        )
        after = item["remedy_text"]
        if action == "edit":
            after = st.text_area("修订内容", value=remedy(item)[0], key="new_" + prefix)
        reviewer = st.text_input("审核人", key="by_" + prefix, max_chars=60)
        opinion = st.text_area("审核意见", key="note_" + prefix, height=88)
        if st.button("保存审核", type="primary", key="save_" + prefix):
            try:
                record = review_record(item, analysis_id, action, reviewer, after, opinion)
                save_review_record(record)
                st.session_state.setdefault("saved_reviews", {})[prefix] = record
                st.rerun()
            except ValueError as e:
                st.warning(str(e))
            except OSError:
                st.error("无法写入审核记录，请检查项目目录的写入权限。")


def _fill(text):
    st.session_state["case_input"] = text
    st.session_state["case_draft"] = text
    st.session_state.pop("analysis", None)


def analyze(text, mode):
    if mode == "aligned":
        result = get_aligned_service().explain(text)
    else:
        service = get_service(need_model=mode in {"M2", "M3"})
        result = service.explain({"text": text, "mode": mode, "top_k": 5})
    result["id"] = uuid.uuid4().hex
    result["created_at"] = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M  UTC+8")
    verified = build_solution(result["results"], result["features"])
    result["candidates"] = select_for_review(verified, text)
    result["filtered_count"] = len(verified) - len(result["candidates"])
    return result


def _candidate(item, analysis_id):
    citation = get_case_detail(item["source_case_id"])
    summary, check = remedy(item)
    status = {"satisfied": "条件满足", "unknown": "条件待核对", "unsatisfied": "条件不满足"}.get(
        item["status"], "条件待核对"
    )
    with st.container(key="paper_" + item["candidate_id"]):
        part("原案处理　" + item["source_remedy_id"], status)
        group("共同争点", item["review_topics"])
        html(f'<div class="bodyCopy">{esc(summary)}</div>')
        note(check)
        with st.expander("核对历史措施原文与证据"):
            quote(item["remedy_text"], "历史措施")
            quote(item["condition"], "原案条件")
            quote(item["evidence"], "证据片段")
            desc(item["source"])
            if citation:
                source_link(citation)
        _review(item, analysis_id)


def _show_result(result):
    features = result["features"]
    rows = result["results"]
    candidates = result["candidates"]
    with st.container(key="paper_report"):
        intro, download = st.columns([3.4, 1.4], vertical_alignment="center")
        with intro:
            part("新案情分析报告", "Word · 可编辑")
            desc(overview(result))
        with download:
            reviews = st.session_state.get("saved_reviews", {})
            st.download_button(
                "下载分析报告",
                data=word_report(result, MODES[result["mode"]], reviews),
                file_name=f"新案情分析报告_{result['id'][:8]}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                type="primary", icon=":material/download:", width="stretch", on_click="ignore",
                key="report_"+result["id"],
            )
            st.caption("含原案证据及本次已保存的审核意见")
    with st.container(key="focus"):
        part("案情要点", MODES[result["mode"]])
        labels = {"争议": "争议线索", "救济": "救济线索", "交易": "交易要素", "条款": "条款提及"}
        for key, label in labels.items():
            group(
                label,
                [r["label"] for r in features["topics"] if r["group"] == key],
                "warm" if key == "救济" else "",
            )
        if not features["topics"]:
            desc("未识别出明确的领域主题。可以补充货物名称、履约经过或具体诉求。")
        if any(e["field"] == "negation" for e in features["evidence"]):
            desc("原文含有否定或拒绝表述。主题只表示文中提及的内容，请结合原句核对。")
        with st.expander("案情原句与提取依据"):
            quote(features["text"], "本次输入")
            fields = {
                "role": "当事人",
                "issue": "争议线索",
                "remedy_mention": "救济线索",
                "time": "时间",
                "article": "条款",
                "negation": "否定表述",
                "domain_term": "交易用语",
            }
            for key, label in fields.items():
                group(label, [e["text"] for e in features["evidence"] if e["field"] == key], "dim")
            if features["evidence"]:
                st.dataframe(
                    [
                        {
                            "要素": fields[e["field"]],
                            "原词": e["text"],
                            "起始位置": e["start"],
                            "结束位置": e["end"],
                            "所在原句": e["context"],
                        }
                        for e in features["evidence"]
                    ],
                    hide_index=True,
                    width="stretch",
                )
    cases, solutions, how = st.tabs(
        [f"相关案例（{len(rows)}）", f"候选措施（{len(candidates)}）", "检索依据"]
    )
    with cases:
        if not rows:
            st.info("未检索到匹配案例。请尝试具体的争议描述或切换检索方式。")
        for i, hit in enumerate(rows, 1):
            c = get_case_detail(hit["case_id"]) or hit
            with st.container(key=f"paper_case{i}"):
                case_card(
                    c, i, hit, result["mode"] == "aligned" and bool(result.get("query_topics"))
                )
    with solutions:
        if not candidates:
            if result["filtered_count"]:
                st.info(
                    "命中的历史措施与新案缺少共同争点，暂未列为候选。可在案例库按案号查阅原案。"
                )
            else:
                st.info("本次命中的案例没有可供复用的已核验措施。可在案例库对照原文。")
        else:
            desc(
                "以下措施与本案存在共同争点。请根据每条措施下方的提示核对事实和证据，再记录审核意见。"
            )
            for item in candidates:
                _candidate(item, result["id"])
    with how:
        with st.container(key="readout"):
            part("本次排序依据")
            desc(DESCRIPTIONS[result["mode"]])
            if result["mode"] == "aligned":
                group("查询主题", result.get("query_topics"))
                group("关联主题", result.get("related"), "dim")
                if result["query_topics"]:
                    desc(
                        "在案例事实和争点中匹配同一术语。关联词的分数乘以0.3，再与直接匹配分相加。仅含关联词的结果排在直接匹配之后。"
                    )
                else:
                    desc("未匹配到领域词，按原文中的补充词检索。")
            elif result["mode"] != "M0":
                group("原文词项", features["keywords"], "dim")
            if result["expansion_audit"]:
                reasons = {
                    "accepted": "采用",
                    "domain_mismatch": "领域不符",
                    "low_similarity": "相似度不足",
                    "below_threshold": "相似度不足",
                    "duplicate": "重复",
                    "protected": "保护词",
                    "top_k_limit": "超过数量上限",
                    "OOV": "词表外",
                    "invalid_token": "格式不符",
                }
                st.dataframe(
                    [
                        {
                            "原词": x["source"],
                            "近邻词": x["term"],
                            "相似度": x["sim"],
                            "筛选结果": reasons.get(x["reason"], "未采用"),
                        }
                        for x in result["expansion_audit"]
                    ],
                    hide_index=True,
                    width="stretch",
                )
            if rows:
                st.dataframe(
                    [
                        {
                            "案例编号": r["case_id"],
                            "直接匹配分": round(r["base_score"], 3),
                            "扩展原始分": round(r["expansion_score"], 3),
                            "相关分": round(r["score"], 3),
                        }
                        for r in rows
                    ],
                    hide_index=True,
                    width="stretch",
                )
            desc("相关分只用于比较本次查询中的案例排序。分数不表示胜诉概率或措施适用程度。")
            desc(
                f"候选措施只取自已核验记录。按每条措施的争点再次核对，保留 {len(candidates)} 条，排除 {result['filtered_count']} 条缺少共同争点的措施。"
            )


def render_case_page():
    hero(
        "新案情分析",
        "输入交易经过与争议焦点，查找相似案例，核对历史措施的适用条件。",
        "01　案例检索",
    )
    state = st.session_state
    cfg = read_config(ROOT / "config/retrieval.yaml")
    model = ROOT / cfg["query_expansion"]["model_path"]
    has_vec = model.is_file() and find_spec("gensim") is not None
    available = list(MODES) if has_vec else list(MODES)[:3]
    left, right = st.columns([2.15, 1], gap="medium")
    with left, st.container(key="entry"):
        part("描述案情", "支持中文、英文或混合输入")
        if "case_input" not in state:
            state.case_input = state.get("case_draft", "")
        text = st.text_area(
            "案情描述",
            placeholder="例如，双方约定分批交货。卖方逾期交付首批货物，买方验货后发现质量问题，要求退还预付款。",
            height=149,
            key="case_input",
            max_chars=6000,
            label_visibility="collapsed",
        )
        state.case_draft = text
        c1, c2, c3 = st.columns([2.2, 1, 1.38], vertical_alignment="center")
        with c1:
            if "method" not in state and state.get("last_method") in available:
                state.method = state.last_method
            mode = st.selectbox(
                "检索方式",
                available,
                format_func=MODES.get,
                key="method",
                label_visibility="collapsed",
            )
            state.last_method = mode
        with c2:
            st.button("清空", key="clear", on_click=_fill, args=("",), width="stretch")
        with c3:
            submit = st.button(
                "开始分析", key="analyze", icon=":material/search:", type="primary", width="stretch"
            )
        feedback = st.empty()
    with right, st.container(key="examples"):
        part("试用示例", "点击填入")
        for i, (name, icon, sample) in enumerate(SAMPLES):
            st.button(
                name, key=f"sample_{i}", on_click=_fill, args=(sample,), icon=icon, width="stretch"
            )
        desc("填入后可直接修改案情，再开始分析。")
    result = state.get("analysis")
    if result and (text.strip() != result["features"]["text"] or mode != result["mode"]):
        state.pop("analysis", None)
    if submit:
        state.pop("analysis", None)
        state.saved_reviews = {}
        if not text.strip():
            st.warning("请输入案情，或选用右侧示例。")
        else:
            try:
                with st.spinner("正在匹配案例并核对措施来源…"):
                    state.analysis = analyze(text.strip(), mode)
            except (
                ValueError,
                FileNotFoundError,
                ImportError,
                OSError,
                KeyError,
                RuntimeError,
            ) as exc:
                st.error("未能完成本次分析，请检查输入或切换至双语术语检索。")
                with st.expander("错误详情"):
                    st.text(str(exc))
    if state.get("analysis"):
        with feedback:
            desc(
                f"已找到 {len(state.analysis['results'])} 个案例和 {len(state.analysis['candidates'])} 条候选措施，详见下方分析。"
            )
        _show_result(state.analysis)
    else:
        with feedback:
            desc(DESCRIPTIONS[mode])
        with st.expander("检索方式与数据范围"):
            for m in MODES:
                html(f'<p class="bodyCopy"><b>{MODES[m]}</b>　{DESCRIPTIONS[m]}</p>')
            if not has_vec:
                desc(
                    "本地未配置英文词向量或其加载组件，暂不提供两种向量模式。双语术语检索可直接使用。"
                )
            indices = get_aligned_service()
            lexical = len(indices.lexical.cases)
            aligned = len(indices.index.cases) if indices.index is not None else 0
            desc(
                f"案例库共 {len(indices.original)} 条记录，其中 {lexical} 条有可检索的事实或争点，{aligned} 条含双语词表可识别的主题。每次最多返回 5 条，原文和出处可在各案下方查看。"
            )
