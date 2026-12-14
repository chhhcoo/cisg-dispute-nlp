"""共享界面。动态文本转义后再进入 HTML，原文证据与中文导读分开显示。"""

from html import escape
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st

from src.case_library import DISPUTE_TYPE_LABELS
from src.case_library.reading import GUIDES, LANG, place, remedy, title
from src.extraction.terms import topics

ROOT = Path(__file__).resolve().parents[3]


def esc(value):
    return escape(str(value), quote=True)


def html(content):
    st.markdown(content, unsafe_allow_html=True)


def hero(heading, description, eyebrow):
    art = (ROOT / "src/app/harbour.svg").read_text(encoding="utf-8")
    # markdown 的空行会结束 HTML 块，保持内联图形一体。
    art = "".join(line.strip() for line in art.splitlines())
    html(
        f'<section class="hero">{art}<div class="kicker">{esc(eyebrow)}</div><h1>{esc(heading)}</h1><div class="desc">{esc(description)}</div></section>'
    )


def part(label, note=""):
    html(f'<div class="part"><h2>{esc(label)}</h2><small>{esc(note)}</small></div>')


def desc(s):
    html(f'<div class="intro">{esc(s)}</div>')


def note(s):
    html(f'<div class="note">{esc(s)}</div>')


def tags(values, kind=""):
    return (
        '<div class="chips">'
        + "".join(f'<span class="tag {kind}">{esc(t)}</span>' for t in dict.fromkeys(values))
        + "</div>"
    )


def group(label, values, kind=""):
    if values:
        html(f'<div class="keyrow"><b>{esc(label)}</b>{tags(values, kind)}</div>')


def guide(rows):
    html(
        "".join(
            f'<div class="guide"><span>{i:02}</span><div><b>{esc(t)}</b><p>{esc(d)}</p></div></div>'
            for i, (t, d) in enumerate(rows, 1)
        )
    )


def quote(text, label=""):
    if text:
        html(f'<div class="source">{esc(label)}</div><div class="quote">{esc(text)}</div>')


def info_counts(items):
    html(
        '<div class="counts">'
        + "".join(f"<div><span>{esc(k)}</span><big>{esc(v)}</big></div>" for k, v in items)
        + "</div>"
    )


def source_link(c):
    url = c.get("source_url") or ""
    if urlparse(url).scheme == "https" and urlparse(url).hostname in {
        "cisg-online.org",
        "www.cisg-online.org",
    }:
        html(
            f'<div class="source"><a href="{esc(url)}" target="_blank" rel="noopener noreferrer">在 CISG-online 查看原始记录 ↗</a></div>'
        )


def original(c, hit=None):
    quote(c.get("case_name"), "原始案名")
    if hit:
        for key, name in (("matched_terms", "直接匹配"), ("matched_expansion_terms", "扩展匹配")):
            if hit.get(key):
                group(name, hit[key], "dim")
    for key, name in (("facts", "事实摘录"), ("issues", "争点摘录")):
        quote("\n".join(c.get(key, [])), name)
    if not (c.get("facts") or c.get("issues")):
        desc("该记录暂缺可用的事实和争点摘录，可通过来源链接核查原文。")
    if c.get("page_ref"):
        desc("原文位置　" + str(c["page_ref"]))
    if c.get("dispute_id"):
        desc("纠纷组　" + c["dispute_id"])
    if c.get("notes"):
        quote(c["notes"], "入库备注")
    source_link(c)


def case_card(c, rank=None, hit=None, aligned=False, show_solutions=False):
    n = f'<span class="rank">{rank:02d}</span>' if rank else ""
    score = f'<span class="points">相关分　{hit["score"]:.2f}</span>' if hit else ""
    metadata = [
        c["case_id"],
        place(c),
        c.get("decision_date") or "日期待核",
        "原文为" + LANG.get(c.get("language"), "未标注语种"),
    ]
    dispute = DISPUTE_TYPE_LABELS.get(c.get("dispute_type"), "其他")
    if dispute != "其他":
        metadata.append("入库分类 · " + dispute)
    formatted = "".join(f"<span>{esc(i)}</span>" for i in metadata)
    html(
        f'<div class="itemTitle"><h3>{n}{esc(title(c))}</h3>{score}</div><div class="meta">{formatted}</div>'
    )
    if c["case_id"] in GUIDES:
        html(f'<div class="bodyCopy">{esc(GUIDES[c["case_id"]])}</div>')
    if hit and aligned:
        group("共同主题", hit.get("matched_terms", []))
        group("关联主题", hit.get("matched_expansion_terms", []), "dim")
    elif hit:
        words = topics(" ".join(hit.get("matched_terms", [])), True)
        group("命中主题", list(dict.fromkeys(words))[:7])
        group("扩展主题", topics(" ".join(hit.get("matched_expansion_terms", [])), True), "dim")
    else:
        group(
            "文书主题",
            list(dict.fromkeys(topics("\n".join(c.get("facts", []) + c.get("issues", [])))))[:6],
        )
    if "未逐字" in c.get("notes", ""):
        desc("补充记录，事实及证据尚待对照原文逐字核验。")
    if not (c.get("facts") or c.get("issues")):
        desc("暂无事实和争点摘录，可展开查看原始案名和来源。")
    if show_solutions and c.get("solutions"):
        with st.expander(f"历史措施与请求（{len(c['solutions'])}）"):
            for i, item in enumerate(c["solutions"], 1):
                status = "已核验" if item["status"] == "verified" else "待核验"
                summary, check = remedy(item)
                html(f'<div class="bodyCopy"><b>{i}　{status}</b>　{esc(summary)}</div>')
                desc(check)
                quote(item.get("remedy_text"), "记录原文")
                quote(item.get("condition"), "原案条件")
                quote(item.get("evidence"), "证据摘录")
                desc(item.get("source_ref") or "未登记位置")
    with st.expander("原文、命中依据与出处" if hit else "查看原文与出处"):
        original(c, hit)
