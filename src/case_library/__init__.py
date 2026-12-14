"""案例库查询模块。提供历史案例浏览、筛选、检索与统计的后端逻辑。"""

from .service import (
    DISPUTE_TYPE_LABELS,
    get_library,
    query_cases,
    get_case_detail,
    get_library_stats,
    get_filter_options,
    get_solutions_count,
    search_cases,
)

__all__ = [
    "DISPUTE_TYPE_LABELS",
    "get_library",
    "query_cases",
    "get_case_detail",
    "get_library_stats",
    "get_filter_options",
    "get_solutions_count",
    "search_cases",
]
