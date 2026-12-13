"""案例库查询服务。负责人：A（后端逻辑）

只依赖 data_loader 读取已校验的案例与措施数据，不依赖 Streamlit，
便于单元测试和后续被网页、命令行等多种前端复用。

主要接口：
    get_library()              加载全部案例（带进程内缓存）
    query_cases(...)           按争议类型/年份/管辖/语言/关键词组合筛选
    search_cases(...)          自由文本检索（在编号、名称、事实、争点中匹配）
    get_case_detail(case_id)   单条案例详情，并附带关联的历史措施
    get_library_stats()        统计摘要（总数、类型/年份/管辖分布等）
    get_filter_options()       供前端下拉框使用的可选项
"""

from collections import Counter
from functools import lru_cache
from pathlib import Path

from ..common.data_loader import load_cases, load_solutions

# 仓库根目录：src/case_library/service.py -> parents[2] = 仓库根
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CASES_PATH = PROJECT_ROOT / "data" / "processed" / "cases.jsonl"
SOLUTIONS_PATH = PROJECT_ROOT / "data" / "processed" / "solutions.jsonl"

DISPUTE_TYPE_LABELS = {
    "goods_nonconformity": "货物不符",
    "late_delivery": "迟延交货",
    "other": "其他",
}


@lru_cache(maxsize=1)
def get_library():
    """返回全部案例（按文件顺序），进程内缓存，避免每次交互重复读盘。"""
    return tuple(load_cases(CASES_PATH))


@lru_cache(maxsize=1)
def _get_solutions():
    return tuple(load_solutions(SOLUTIONS_PATH))


def get_solutions_count():
    """返回已入库的历史裁判措施总数。"""
    return len(_get_solutions())


def _year_of(case):
    """从 decision_date 取年份；无效或空值返回空字符串。"""
    date = case.get("decision_date") or ""
    return date[:4] if len(date) >= 4 and date[:4].isdigit() else ""


def _text_of(case):
    """把案例中可供检索的文本拼成一个小写字符串。"""
    parts = [
        case.get("case_id", ""),
        case.get("case_name", ""),
        case.get("jurisdiction", ""),
        case.get("dispute_id", ""),
        " ".join(case.get("facts") or []),
        " ".join(case.get("issues") or []),
    ]
    return " ".join(str(p) for p in parts if p).lower()


def query_cases(
    dispute_type=None,
    year=None,
    jurisdiction=None,
    language=None,
    keyword=None,
    cases=None,
):
    """按条件筛选案例，返回列表（保持原始顺序）。

    参数均可为 None 表示不限制；keyword 在编号、名称、管辖、事实、争点中
    做不区分大小写的子串匹配。cases 可传入自定义记录集，便于测试。
    """
    records = list(cases if cases is not None else get_library())
    keyword_l = str(keyword).strip().lower() if keyword else ""

    result = []
    for case in records:
        if dispute_type and dispute_type != "全部" and case.get("dispute_type") != dispute_type:
            continue
        if year and year != "全部" and _year_of(case) != str(year):
            continue
        if jurisdiction and jurisdiction != "全部" and case.get("jurisdiction") != jurisdiction:
            continue
        if language and language != "全部" and case.get("language") != language:
            continue
        if keyword_l and keyword_l not in _text_of(case):
            continue
        result.append(case)
    return result


def search_cases(query, limit=20, cases=None):
    """自由文本检索，按命中次数简单排序，返回前 limit 条。"""
    terms = [t.lower() for t in str(query or "").split() if t.strip()]
    if not terms:
        return []
    scored = []
    for case in (cases if cases is not None else get_library()):
        text = _text_of(case)
        hits = sum(text.count(term) for term in terms)
        if hits:
            scored.append((hits, case))
    scored.sort(key=lambda item: (-item[0], item[1].get("case_id", "")))
    return [case for _, case in scored[:limit]]


def get_case_detail(case_id):
    """按 case_id 返回案例详情；附带该案例的历史措施列表。找不到返回 None。"""
    for case in get_library():
        if case.get("case_id") == case_id:
            solutions = [
                s for s in _get_solutions() if s.get("case_id") == case_id
            ]
            detail = dict(case)
            detail["solutions"] = solutions
            detail["dispute_type_label"] = DISPUTE_TYPE_LABELS.get(
                case.get("dispute_type"), case.get("dispute_type", "")
            )
            detail["year"] = _year_of(case)
            return detail
    return None


def get_library_stats(cases=None):
    """返回统计摘要：总数、类型/年份/管辖分布、有无事实与争点的数量。"""
    records = list(cases if cases is not None else get_library())
    return {
        "total": len(records),
        "by_dispute_type": dict(Counter(r.get("dispute_type") for r in records)),
        "by_year": dict(sorted(Counter(_year_of(r) for r in records).items())),
        "by_jurisdiction": dict(
            Counter(r.get("jurisdiction") for r in records).most_common()
        ),
        "with_facts": sum(bool(r.get("facts")) for r in records),
        "with_issues": sum(bool(r.get("issues")) for r in records),
        "dispute_groups": len({r.get("dispute_id") for r in records}),
    }


def get_filter_options(cases=None):
    """返回前端下拉框选项：争议类型、年份、管辖、语言。"""
    records = list(cases if cases is not None else get_library())
    types = sorted({r.get("dispute_type") for r in records if r.get("dispute_type")})
    years = sorted({_year_of(r) for r in records if _year_of(r)})
    jurisdictions = sorted(
        {r.get("jurisdiction") for r in records if r.get("jurisdiction")}
    )
    languages = sorted({r.get("language") for r in records if r.get("language")})
    return {
        "dispute_types": types,
        "years": years,
        "jurisdictions": jurisdictions,
        "languages": languages,
    }
