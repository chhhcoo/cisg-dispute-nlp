"""新案情分析页面（学术风重设计）。负责人：C（调用 B 与 C 的接口）。

流程：案情输入 -> 分阶段进度展示 -> 要素摘要 -> 相似案例卡片 -> 候选方案 -> PDF 报告下载。
关键词仅展示 top_keywords（3-5 个），完整 keywords 仍供检索使用；
字符级证据定位折叠收纳，不占用报告主体。
"""
import html
import json
import time
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

import streamlit as st

from src.extraction.case_features import extract_case_features
from src.retrieval.search_service import get_service
from src.reasoning.solution_builder import build_solution

try:
    from src.case_library import get_case_detail
except ImportError:
    get_case_detail = None

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parents[3]
REVIEW_DIR = PROJECT_ROOT / "data" / "review"
REVIEW_FILE = REVIEW_DIR / "review_records.jsonl"


def save_review_record(record):
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    with open(REVIEW_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# =========================
# 学术风样式（只注入一次）
# =========================
_STYLE = """
<style>
.rpt { font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif; color:#1f2d3d; }
.rpt-head { background:linear-gradient(135deg,#15324f 0%,#2b5c86 100%); color:#fff;
    padding:24px 28px; border-radius:12px; box-shadow:0 6px 18px rgba(21,50,79,.18); }
.rpt-head h1 { margin:0; font-size:23px; letter-spacing:.5px; font-weight:700; }
.rpt-head .sub { margin-top:6px; font-size:13px; color:#c9dcec; }
.rpt-head .meta { margin-top:14px; display:flex; gap:26px; flex-wrap:wrap; font-size:12px; color:#dce8f2; }
.rpt-head .meta b { color:#fff; font-weight:600; }
.card { background:#fff; border:1px solid #e4eaf2; border-radius:11px; padding:18px 22px;
    margin:14px 0; box-shadow:0 2px 10px rgba(28,58,92,.05); }
.sec-title { display:flex; align-items:center; gap:11px; font-size:17px; font-weight:700;
    color:#15324f; margin:0 0 14px 0; }
.sec-no { display:inline-flex; align-items:center; justify-content:center; width:26px; height:26px;
    background:#15324f; color:#fff; border-radius:50%; font-size:13px; font-weight:700; flex:none; }
.sec-rule { flex:1; height:1px; background:linear-gradient(90deg,#d7e2ee,transparent); }
.kw { display:inline-block; background:#eaf3fb; color:#1b4f7c; border:1px solid #cfe1f2;
    border-radius:14px; padding:4px 13px; margin:4px 7px 4px 0; font-size:13px; font-weight:600; }
.fact-item { position:relative; padding:7px 0 7px 24px; font-size:13.5px; line-height:1.6;
    border-bottom:1px dashed #eef2f7; }
.fact-item:last-child { border-bottom:none; }
.fact-item:before { content:""; position:absolute; left:6px; top:15px; width:7px; height:7px;
    background:#c9a227; border-radius:50%; }
.case-grid { display:grid; grid-template-columns:repeat(2,1fr); gap:13px; }
.cc { position:relative; border:1px solid #e2e9f2; border-radius:9px; padding:14px 15px 13px;
    background:linear-gradient(180deg,#fbfdff,#fff); }
.cc-top { display:flex; align-items:flex-start; gap:9px; padding-right:34px; }
.rank { position:absolute; top:13px; right:13px; width:27px; height:27px; border-radius:50%;
    background:#15324f; color:#fff; font-size:13px; font-weight:700; display:flex;
    align-items:center; justify-content:center; }
.cc-id { font-family:Consolas,monospace; font-size:12px; color:#2b5c86; font-weight:700; }
.cc-name { font-size:14px; font-weight:600; color:#1f2d3d; line-height:1.4; margin:2px 0 6px; }
.tag { display:inline-block; font-size:11px; padding:2px 9px; border-radius:10px; margin-right:6px;
    background:#eef4fa; color:#3a6488; border:1px solid #dce8f3; }
.tag.gold { background:#fbf5e2; color:#8a6d1f; border-color:#efe0b0; }
.bar-wrap { margin:10px 0 8px; }
.bar-lab { display:flex; justify-content:space-between; font-size:11px; color:#6b7c8f; margin-bottom:4px; }
.bar { height:6px; background:#edf2f8; border-radius:3px; overflow:hidden; }
.bar > i { display:block; height:100%; background:linear-gradient(90deg,#2b5c86,#4a86c4); border-radius:3px; }
.cc-body { font-size:12.5px; color:#45566a; line-height:1.65; }
.cc-body .lbl { color:#8293a6; font-size:11px; }
.hit { display:inline-block; font-size:11px; background:#f0f5fa; color:#45698c;
    border-radius:8px; padding:1px 8px; margin:4px 5px 0 0; }
.sol { border:1px solid #e4eaf2; border-left:3px solid #7b9bb8; background:#fbfcfe;
    border-radius:0 8px 8px 0; padding:11px 15px; margin:10px 0; }
.st-badge { display:inline-block; font-size:11px; padding:2px 10px; border-radius:10px; font-weight:600; }
.st-ok { background:#eaf3fb; color:#2b5c86; }
.st-mid { background:#eef2f7; color:#5c6f82; }
.concl { background:#f4f8fc; border:1px solid #d9e5f0; border-left:4px solid #2b5c86;
    border-radius:0 10px 10px 0; padding:16px 20px; margin:6px 0 18px; }
.concl-title { font-size:15px; font-weight:700; color:#15324f; margin-bottom:8px; }
.concl-text { font-size:13.5px; line-height:1.85; color:#2b3d50; }
.concl-basis { font-size:11px; color:#8494a6; margin-top:9px; border-top:1px dashed #d9e5f0; padding-top:7px; }
.flow { display:flex; align-items:center; justify-content:center; gap:0; margin:8px 0 4px; }
.fstep { text-align:center; width:120px; }
.fdot { width:38px; height:38px; border-radius:50%; margin:0 auto 7px; display:flex;
    align-items:center; justify-content:center; font-size:15px; font-weight:700;
    background:#eef2f7; color:#9aa9ba; border:2px solid #e0e7ef; }
.fstep.done .fdot { background:#2b5c86; color:#fff; border-color:#2b5c86; }
.fstep.active .fdot { background:#fff; color:#2b5c86; border-color:#2b5c86;
    animation:pulse 1s ease-in-out infinite; }
.flabel { font-size:12px; color:#7b8b9d; }
.fstep.done .flabel,.fstep.active .flabel { color:#2b5c86; font-weight:600; }
@keyframes pulse { 0%,100%{box-shadow:0 0 0 0 rgba(43,92,134,.25)} 50%{box-shadow:0 0 0 8px rgba(43,92,134,0)} }
.prog { height:5px; background:#eef2f7; border-radius:3px; overflow:hidden; margin:18px 30px 6px; }
.prog > i { display:block; height:100%; background:linear-gradient(90deg,#2b5c86,#4a86c4);
    transition:width .4s ease; }
.rpt-note { font-size:12px; color:#8494a6; line-height:1.6; }
</style>
"""


def _esc(value):
    return html.escape(str(value or ""))


def _inject_style():
    st.markdown(_STYLE, unsafe_allow_html=True)


def _render_flow(current):
    """分阶段进度：current 为 1..4，前 current-1 步已完成。"""
    steps = ["要素提取", "相似度检索", "相关性排序", "方案推理"]
    dots = []
    for i, label in enumerate(steps, 1):
        state = "done" if i < current else ("active" if i == current else "")
        mark = "✓" if i < current else str(i)
        dots.append(
            f'<div class="fstep {state}"><div class="fdot">{mark}</div>'
            f'<div class="flabel">{label}</div></div>'
        )
    st.markdown(
        '<div class="rpt"><div class="card">'
        '<div class="sec-title"><span class="sec-no">↻</span>'
        '分析进行中<span class="sec-rule"></span></div>'
        '<div class="flow">' + "".join(dots) + "</div>"
        f'<div class="prog"><i style="width:{int((current - 1) / 3 * 100)}%"></i></div>'
        '<div style="text-align:center;color:#8293a6;font-size:12px;">'
        '系统正在逐步处理，请稍候…</div></div></div>',
        unsafe_allow_html=True,
    )


def _render_head(case_id, mode, features, results):
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
    method = "BM25 基线检索" if mode == "M0" else "BM25 扩展检索"
    st.markdown(
        '<div class="rpt"><div class="rpt-head">'
        "<h1>CISG 国际贸易纠纷智能辅助分析报告</h1>"
        "<div class='sub'>基于领域检索与案例推理的案情要素、相似判例与裁判措施分析</div>"
        "<div class='meta'>"
        f"<span>报告编号 <b>{_esc(case_id)}</b></span>"
        f"<span>生成时间 <b>{_esc(now)}</b></span>"
        f"<span>检索方式 <b>{_esc(method)}</b></span>"
        "</div></div></div>",
        unsafe_allow_html=True,
    )
    # 概览指标：与报告头留出呼吸感，并整体收窄居中
    st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)
    _, k1, k2, k3, _ = st.columns([1, 2, 2, 2, 1])
    k1.metric("提取事实", f"{len(features.get('facts', []))} 条")
    k2.metric("匹配案例", f"{len(results)} 条")
    k3.metric("候选方案", f"{len(st.session_state.get('an_candidates', []))} 条")


def _render_elements(features):
    st.markdown(
        '<div class="card rpt"><div class="sec-title">'
        '<span class="sec-no">1</span>案情要素摘要'
        '<span class="sec-rule"></span></div>',
        unsafe_allow_html=True,
    )
    top = features.get("top_keywords") or features.get("keywords", [])[:5]
    if top:
        tags = "".join(f'<span class="kw">{_esc(w)}</span>' for w in top if w)
        st.markdown(
            f'<div style="font-size:12px;color:#7b8b9d;margin-bottom:6px;">核心关键词</div>'
            f"{tags}",
            unsafe_allow_html=True,
        )
    facts = features.get("facts", [])
    if facts:
        items = "".join(
            f'<div class="fact-item">{_esc(f)}</div>' for f in facts[:6]
        )
        st.markdown(
            f'<div style="font-size:12px;color:#7b8b9d;margin:12px 0 4px;">'
            f'识别到的事实与主张（{len(facts)} 条）</div>{items}',
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)
    # 证据定位折叠收纳
    evidence = features.get("evidence", [])
    if evidence:
        with st.expander(f"字符级证据定位明细（共 {len(evidence)} 条，供核验）", expanded=False):
            for item in evidence:
                st.caption(
                    f"{item.get('field', '未知')} · “{item.get('text', '')}” · "
                    f"位置 {item.get('start', '')}—{item.get('end', '')}"
                )


def _case_summary(case_id):
    """取案例概要（事实/争点/年份/管辖），供卡片展示"这个案子讲什么"。"""
    fallback = {"fact": "", "issue": "", "date": "", "jur": ""}
    if not get_case_detail:
        return fallback
    try:
        d = get_case_detail(case_id) or {}
    except Exception:
        return fallback
    facts = d.get("facts") or []
    issues = d.get("issues") or []
    return {
        "fact": str(facts[0])[:120] if facts else "",
        "issue": str(issues[0])[:100] if issues else "",
        "date": d.get("decision_date") or "",
        "jur": d.get("jurisdiction") or "",
    }


def _render_cases(results):
    st.markdown(
        '<div class="card rpt"><div class="sec-title">'
        '<span class="sec-no">2</span>相似历史案例'
        '<span class="sec-rule"></span></div>',
        unsafe_allow_html=True,
    )
    st.caption(
        f"从案例库按 BM25 相关性降序匹配，得分大于 0 的案例最多返回 5 条；"
        f"本次命中 {len(results)} 条。匹配度为相对最高分的归一化展示。"
    )
    max_score = max(
        (r.get("score", r.get("base_score", 0)) or 0) for r in results
    ) or 1.0
    for row_start in range(0, len(results), 2):
        cols = st.columns(2)
        for col_offset, (col, result) in enumerate(
            zip(cols, results[row_start:row_start + 2])
        ):
            rank_no = row_start + col_offset + 1
            with col:
                score = result.get("score", result.get("base_score", 0)) or 0
                pct = int(score / max_score * 100) if max_score else 0
                summ = _case_summary(result.get("case_id"))
                name = result.get("case_name") or "未标注案名"
                matched = result.get("matched_terms", [])[:6]
                hit_tags = "".join(
                    f'<span class="hit">{_esc(t)}</span>' for t in matched
                ) or '<span style="font-size:11px;color:#9aa9ba;">无显著命中词</span>'
                meta_bits = " ".join(
                    f'<span class="tag">{_esc(x)}</span>'
                    for x in [summ["jur"], summ["date"]] if x
                )
                fact_line = (
                    f'<div class="cc-body" style="margin-top:8px;">'
                    f'<span class="lbl">案情概要：</span>{_esc(summ["fact"]) or "该案例未抽取到事实章节。"}</div>'
                )
                st.markdown(
                    f'<div class="cc"><div class="rank">{rank_no}</div>'
                    f'<div class="cc-top"><div style="flex:1;">'
                    f'<div class="cc-id">{_esc(result.get("case_id"))}</div>'
                    f'<div class="cc-name">{_esc(name)}</div>'
                    f'<div>{meta_bits}</div></div></div>'
                    f'<div class="bar-wrap"><div class="bar-lab">'
                    f'<span>相对匹配度</span><span>{pct}%</span></div>'
                    f'<div class="bar"><i style="width:{pct}%"></i></div></div>'
                    f"{fact_line}"
                    f'<div class="cc-body" style="margin-top:4px;">'
                    f'<span class="lbl">命中依据：</span>{hit_tags}</div>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                if result.get("source_url"):
                    st.markdown(
                        f'[查看原文 ↗]({result["source_url"]})',
                        unsafe_allow_html=True,
                    )
    st.markdown("</div>", unsafe_allow_html=True)


def _render_solutions(candidates):
    st.markdown(
        '<div class="card rpt"><div class="sec-title">'
        '<span class="sec-no">3</span>候选裁判方案'
        '<span class="sec-rule"></span></div>',
        unsafe_allow_html=True,
    )
    if not candidates:
        st.info("检索到的案例暂无已核验的对应措施，未生成候选方案。")
        st.markdown("</div>", unsafe_allow_html=True)
        return
    # 诊断型结果：无措施时给出可解释说明，而非空白
    if candidates[0].get("kind") == "diagnostic":
        diag = candidates[0]
        st.markdown(
            '<div style="background:#fff8ed;border:1px solid #f0dcb4;border-radius:8px;'
            'padding:14px 16px;margin:4px 0;">'
            '<div style="font-size:14px;font-weight:600;color:#9a6b12;">'
            '未生成具体方案 · 原因说明</div>'
            f'<div class="cc-body" style="margin-top:8px;">{_esc(diag.get("remedy_text"))}</div>'
            f'<div class="rpt-note" style="margin-top:8px;line-height:1.7;">'
            f'{_esc(diag.get("note"))}</div></div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)
        return
    # 整合结论：放在最前面，用户第一眼就能看到核心建议
    from src.reasoning.conclusion import build_conclusion
    conclusion = build_conclusion(candidates, st.session_state.get("an_features"),
                                  st.session_state.get("an_results"))
    st.markdown(
        '<div class="concl"><div class="concl-title">分析结论与建议</div>'
        f'<div class="concl-text">{_esc(conclusion["text"])}</div>'
        f'<div class="concl-basis">依据：{_esc(conclusion["basis"])}</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div style="font-size:13px;color:#5c6f82;font-weight:600;margin:14px 0 6px;">'
        f"参考措施明细（共 {len(candidates)} 项）</div>",
        unsafe_allow_html=True,
    )
    for i, c in enumerate(candidates, 1):
        st.markdown(
            f'<div class="sol"><div style="font-size:14px;font-weight:600;color:#15324f;">'
            f"措施 {i}</div>"
            f'<div class="cc-body" style="margin-top:6px;">'
            f'<span class="lbl">历史裁判措施：</span>{_esc(c.get("remedy_text"))}</div>'
            f'<div class="cc-body" style="margin-top:3px;">'
            f'<span class="lbl">适用条件：</span>{_esc(c.get("condition")) or "未注明"}</div>'
            f'<div class="rpt-note" style="margin-top:6px;">来源：{_esc(c.get("source"))}</div>'
            "</div>",
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)


def render_case_page():
    _inject_style()
    st.markdown(
        '<div class="main-title" style="font-size:24px;margin-bottom:18px;">'
        "新案情分析</div>",
        unsafe_allow_html=True,
    )

    phase = st.session_state.get("an_phase", "input")

    # ---------- 输入区（分析后折叠） ----------
    with st.expander("案情输入", expanded=(phase == "input")):
        case_text = st.text_area(
            label="案情描述",
            placeholder="请输入新案情（支持中文、英文或中英混排）",
            height=150,
            label_visibility="collapsed",
            key="case_text",
        )
        method = st.radio(
            "检索方式",
            ["BM25基线搜索", "BM25扩展搜索"],
            horizontal=True,
            label_visibility="visible",
            key="search_method",
        )
        if st.button("开始分析", key="analyze_button", type="primary"):
            if not (case_text or "").strip():
                st.warning("请输入案情描述后再开始分析。")
            else:
                st.session_state.current_case_text = case_text
                st.session_state.current_search_method = method
                st.session_state.case_analysis_id = "CASE-" + uuid.uuid4().hex[:12]
                st.session_state.an_phase = "extract"
                st.rerun()

    # ---------- 分阶段执行（每阶段一次 rerun，呈现真实进度） ----------
    if phase == "extract":
        _render_flow(1)
        time.sleep(0.35)
        features = extract_case_features(st.session_state.current_case_text)
        if features.get("ok") is False:
            st.error(features.get("error", "案情解析失败。"))
            st.session_state.an_phase = "input"
            return
        st.session_state.an_features = features
        st.session_state.an_phase = "retrieve"
        st.rerun()

    elif phase == "retrieve":
        _render_flow(2)
        time.sleep(0.35)
        mode = "M0" if st.session_state.current_search_method == "BM25基线搜索" else "M2"
        st.session_state.an_mode = mode
        try:
            service = get_service(need_model=(mode in {"M2", "M3"}))
            explanation = service.explain({
                **st.session_state.an_features, "mode": mode, "top_k": 5,
            })
            st.session_state.an_results = explanation["results"]
        except Exception as e:
            st.error(f"检索失败：{e}")
            st.session_state.an_phase = "input"
            return
        st.session_state.an_phase = "reason"
        st.rerun()

    elif phase == "reason":
        _render_flow(3)
        time.sleep(0.35)
        try:
            cands = build_solution(
                st.session_state.an_results, st.session_state.an_features
            )
        except Exception as e:
            st.error(f"方案推理失败：{e}")
            cands = []
        st.session_state.an_candidates = cands
        st.session_state.candidate_solutions = cands
        st.session_state.an_phase = "done"
        st.rerun()

    # ---------- 完成：输出报告 ----------
    if phase == "done":
        features = st.session_state.an_features
        results = st.session_state.an_results
        cands = st.session_state.an_candidates
        mode = st.session_state.an_mode
        case_id = st.session_state.case_analysis_id

        _render_flow(4)
        _render_head(case_id, mode, features, results)

        # 下载按钮
        try:
            from src.app.components.report_pdf import build_report_pdf
            pdf_bytes = build_report_pdf(case_id, mode, features, results, cands)
            st.download_button(
                "下载 PDF 报告",
                data=pdf_bytes,
                file_name=f"{case_id}_分析报告.pdf",
                mime="application/pdf",
                type="primary",
                key="download_pdf",
            )
        except Exception as e:
            st.caption(f"PDF 导出暂不可用：{e}")

        st.markdown("---")
        _render_elements(features)
        _render_cases(results)
        _render_solutions(cands)

        # 人工审核（折叠收纳，保留功能）
        with st.expander("人工审核与方案修订（可选）", expanded=False):
            if not cands:
                st.info("当前没有候选方案可供审核。")
            else:
                for i, cand in enumerate(cands, 1):
                    cid = cand.get("candidate_id", f"{case_id}-C{i}")
                    remedy = cand.get("remedy_text", "暂无措施内容")
                    with st.container(border=True):
                        st.markdown(f"**方案 {i}**")
                        st.caption(remedy)
                        action = st.selectbox(
                            "审核操作",
                            ["accept", "edit", "reject"],
                            format_func=lambda x: {"accept": "接受", "edit": "修改", "reject": "拒绝"}[x],
                            key=f"action_{case_id}_{cid}",
                        )
                        after = st.text_area(
                            "修订后的方案", value=remedy,
                            key=f"after_{case_id}_{cid}",
                        ) if action == "edit" else remedy
                        reviewer = st.text_input("审核人员", key=f"reviewer_{case_id}_{cid}")
                        note = st.text_area("审核意见", key=f"note_{case_id}_{cid}")
                        if st.button("提交审核", key=f"submit_{case_id}_{cid}"):
                            if not reviewer.strip():
                                st.warning("请填写审核人员。")
                            else:
                                save_review_record({
                                    "timestamp": datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
                                    "case_analysis_id": case_id,
                                    "candidate_id": cid,
                                    "source_case_id": cand.get("source_case_id"),
                                    "source_remedy_id": cand.get("source_remedy_id"),
                                    "action": action, "before": remedy, "after": after,
                                    "reviewer": reviewer, "note": note,
                                })
                                st.success("审核记录已保存。")
                st.caption("审核记录仅本地保存，不自动修改措施库 solutions.jsonl。")

        st.markdown(
            '<div class="rpt-note" style="margin-top:16px;text-align:center;">'
            "免责声明：本系统分析结果仅供参考，不构成法律意见；"
            "所有候选方案均须经专业人员人工审核。</div>",
            unsafe_allow_html=True,
        )
