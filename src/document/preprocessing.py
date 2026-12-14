"""文本清洗与分段。负责人：A

正则清洗无关字符；按章节标题与段落结构切分长文档。
页码标记（--- PAGE n ---）会被保留为定位信息，不进入正文。
"""

import re

_PAGE_MARKER_RE = re.compile(r"^---\s*PAGE\s*(\d+)\s*---$", re.I | re.M)
_MARKDOWN_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*$")
_CN_NUM = "零一二三四五六七八九十百千两"
_NUM_PREFIX_RE = re.compile(
    r"^\s*(?:第["
    + _CN_NUM
    + r"\d]+[章节篇部]|["
    + _CN_NUM
    + r"]+[、.]|\(?\d+(?:\.\d+)*[.)、]?)\s*(.+?)\s*$"
)
_EN_HEADINGS = {
    "ABSTRACT",
    "INTRODUCTION",
    "BACKGROUND",
    "SUMMARY",
    "CONCLUSION",
    "FACTS",
    "PROCEDURE",
    "PARTIES",
    "ISSUES",
    "ISSUE",
    "DISPUTE",
    "ANALYSIS",
    "REASONING",
    "JUDGMENT",
    "DECISION",
    "AWARD",
    "HOLDING",
    "HEADNOTE",
    "OPINION",
    "COMMENT",
    "TERMS",
    "REMEDY",
    "REMEDIES",
}
_CN_HEADING_KEYWORDS = (
    "摘要",
    "引言",
    "绪论",
    "背景",
    "案情",
    "事实",
    "程序",
    "当事人",
    "争议焦点",
    "争议",
    "焦点",
    "分析",
    "裁判理由",
    "理由",
    "判决",
    "裁决",
    "结论",
    "救济",
    "适用法",
    "法律适用",
    "合同",
    "货物",
    "交付",
    "付款",
    "通知",
    "解除",
)
_SENT_END_CHARS = ".!?。！？；;"


def clean_text(text):
    """清洗控制字符与多余空白，保留段落换行和页码标记。"""
    if not text:
        return ""
    text = str(text).replace("\r\n", "\n").replace("\r", "\n")
    # 去掉不可见控制字符，保留 \n
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    # PDF 换行断词：inter-\nnational -> international
    text = re.sub(r"(\w)-\n(?=\w)", r"\1", text)
    # 统一页码标记写法
    text = _PAGE_MARKER_RE.sub(lambda m: "--- PAGE %d ---" % int(m.group(1)), text)
    # 行内空白压缩，行尾空白去掉
    text = re.sub(r"[^\S\n]+", " ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _strip_heading_prefix(line):
    """去掉 markdown / 编号前缀，返回标题核心文本。"""
    text = line.strip()
    match = _MARKDOWN_HEADING_RE.match(text)
    if match:
        text = match.group(1).strip()
    match = _NUM_PREFIX_RE.match(text)
    if match:
        text = match.group(1).strip()
    return text.rstrip(":：").strip()


def _is_heading_line(line):
    """判断一行是否像章节标题；句子末标点的一律不当标题。"""
    text = line.strip()
    if not text or _PAGE_MARKER_RE.match(text) or len(text) > 80:
        return False
    match = _MARKDOWN_HEADING_RE.match(text)
    if match:
        return bool(match.group(1).strip())

    core = _strip_heading_prefix(text)
    if not core or core[-1] in ".。!！?？,，;；":
        return False
    if core.upper() in _EN_HEADINGS:
        return True
    if (
        len(core) <= 32
        and re.match(r"^(?:第[" + _CN_NUM + r"\d]+[章节篇部]|[" + _CN_NUM + r"]+[、.])", text)
        and not re.search(r"[,，。；]", core)
    ):
        return True
    if core in _CN_HEADING_KEYWORDS or (
        len(core) <= 18
        and any(
            core.endswith(key) for key in ("背景", "争议焦点", "裁判理由", "法律分析", "基本事实")
        )
    ):
        return True
    # 全大写短行，如 "CHAPTER 1  FACTS"
    if re.fullmatch(r"[A-Z][A-Z\s&/\-]{2,60}", core):
        return True
    return False


def split_sections(text):
    """切分章节，返回 [{title, text, source_loc, page_start, page_end}, ...]。"""
    text = clean_text(text)
    if not text:
        return []

    sections, title, buf = [], "全文", []
    pages, page, has_page = [], None, False

    def flush():
        body = clean_text("\n".join(buf))
        if not body:
            return
        if has_page and pages:
            start, end = min(pages), max(pages)
            loc = "p.%d" % start if start == end else "p.%d-%d" % (start, end)
        else:
            start = end = None
            loc = title
        sections.append(
            {
                "title": title,
                "text": body,
                "source_loc": loc,
                "page_start": start,
                "page_end": end,
            }
        )

    for line in text.split("\n"):
        stripped = line.strip()
        marker = _PAGE_MARKER_RE.match(stripped)
        if marker:
            has_page = True
            page = int(marker.group(1))
            continue
        if _is_heading_line(stripped):
            flush()
            title = _strip_heading_prefix(stripped) or "全文"
            buf, pages = [], []
            if page is not None:
                pages.append(page)
            continue
        buf.append(stripped)
        if page is not None:
            pages.append(page)
    flush()

    if not sections:
        sections = [
            {
                "title": "全文",
                "text": text,
                "source_loc": "全文",
                "page_start": None,
                "page_end": None,
            }
        ]
    return sections
