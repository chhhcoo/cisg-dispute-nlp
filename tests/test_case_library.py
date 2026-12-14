"""案例库查询服务的单元测试。负责人：A

使用内存中的合成案例，避免测试依赖真实数据文件；真实数据读取另有
集成级别的检查（见 test_integration.py）。
"""

from src.case_library.service import (
    query_cases,
    search_cases,
    get_library_stats,
    get_filter_options,
    _year_of,
)


SAMPLE = [
    {
        "case_id": "CISG-1",
        "dispute_id": "D-1",
        "case_name": "Alpha v. Beta",
        "jurisdiction": "USA",
        "decision_date": "2023-05-01",
        "dispute_type": "goods_nonconformity",
        "facts": ["The buyer received defective goods."],
        "issues": ["Whether the goods conform to the contract."],
        "language": "en",
    },
    {
        "case_id": "CISG-2",
        "dispute_id": "D-2",
        "case_name": "Gamma v. Delta",
        "jurisdiction": "China",
        "decision_date": "2024-08-20",
        "dispute_type": "late_delivery",
        "facts": ["Seller delivered two weeks late."],
        "issues": [],
        "language": "zh",
    },
    {
        "case_id": "CISG-3",
        "dispute_id": "D-1",
        "case_name": "Epsilon v. Zeta",
        "jurisdiction": "USA",
        "decision_date": None,
        "dispute_type": "other",
        "facts": [],
        "issues": ["Forum selection clause dispute."],
        "language": "en",
    },
]


def test_query_cases_no_filter_returns_all():
    assert [c["case_id"] for c in query_cases(cases=SAMPLE)] == [
        "CISG-1", "CISG-2", "CISG-3"
    ]


def test_query_cases_by_dispute_type():
    rows = query_cases(dispute_type="goods_nonconformity", cases=SAMPLE)
    assert [c["case_id"] for c in rows] == ["CISG-1"]


def test_query_cases_by_year():
    rows = query_cases(year="2024", cases=SAMPLE)
    assert [c["case_id"] for c in rows] == ["CISG-2"]


def test_query_cases_by_jurisdiction_and_language():
    rows = query_cases(jurisdiction="USA", language="en", cases=SAMPLE)
    assert [c["case_id"] for c in rows] == ["CISG-1", "CISG-3"]


def test_query_cases_keyword_matches_facts_and_name():
    assert [c["case_id"] for c in query_cases(keyword="defective", cases=SAMPLE)] == ["CISG-1"]
    assert [c["case_id"] for c in query_cases(keyword="gamma", cases=SAMPLE)] == ["CISG-2"]


def test_query_cases_all_filter_combined():
    rows = query_cases(
        dispute_type="other", year="全部", jurisdiction="USA", keyword="forum", cases=SAMPLE
    )
    assert [c["case_id"] for c in rows] == ["CISG-3"]


def test_query_cases_empty_result():
    assert query_cases(dispute_type="late_delivery", jurisdiction="USA", cases=SAMPLE) == []


def test_search_cases_ranks_by_hits():
    rows = search_cases("buyer defective", cases=SAMPLE)
    assert rows[0]["case_id"] == "CISG-1"
    assert search_cases("nonexistent-word", cases=SAMPLE) == []
    assert search_cases("   ", cases=SAMPLE) == []


def test_library_stats():
    stats = get_library_stats(cases=SAMPLE)
    assert stats["total"] == 3
    assert stats["dispute_groups"] == 2
    assert stats["by_dispute_type"]["goods_nonconformity"] == 1
    assert stats["by_year"]["2023"] == 1
    assert stats["with_facts"] == 2
    assert stats["with_issues"] == 2


def test_filter_options():
    options = get_filter_options(cases=SAMPLE)
    assert options["dispute_types"] == ["goods_nonconformity", "late_delivery", "other"]
    assert options["years"] == ["2023", "2024"]
    assert "USA" in options["jurisdictions"]
    assert "en" in options["languages"]


def test_year_of_handles_missing_date():
    assert _year_of({"decision_date": "2025-01-02"}) == "2025"
    assert _year_of({"decision_date": None}) == ""
    assert _year_of({}) == ""
