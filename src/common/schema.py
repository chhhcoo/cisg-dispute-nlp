"""统一数据结构定义与单条校验。负责人：A

所有跨模块字段在此定义，第 1 天冻结，后续变更须在 docs/api_contract.md 登记。
字段说明以 docs/schema.md 为准；本模块只做“单条记录”的类型/枚举校验，
跨文件一致性（来源、PDF、去重组）由 scripts/validate_dataset.py 负责。
"""

import re

SCHEMA_VERSION = "2026-12-03"

# cases.jsonl：与 docs/schema.md 顺序一致
CASE_FIELDS = [
    "case_id",
    "dispute_id",
    "case_name",
    "jurisdiction",
    "decision_date",
    "dispute_type",
    "facts",
    "issues",
    "language",
    "source_url",
    "pdf_url",
    "page_ref",
    "notes",
]

# solutions.jsonl：C 产出，以 case_id 关联
SOLUTION_FIELDS = [
    "case_id",
    "remedy_id",
    "remedy_text",
    "condition",
    "status",
    "evidence",
    "source_ref",
]

VALID_DISPUTE_TYPES = {"goods_nonconformity", "late_delivery", "other"}
VALID_LANGUAGES = {"en", "zh", "en/zh"}
VALID_SOLUTION_STATUS = {"verified", "unverified"}

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_CASE_STR_FIELDS = [
    "case_id", "dispute_id", "case_name", "jurisdiction", "language",
    "source_url", "pdf_url", "page_ref", "notes",
]
_CASE_NONEMPTY_FIELDS = ["case_id", "dispute_id", "case_name"]
_SOLUTION_STR_FIELDS = [
    "case_id", "remedy_id", "remedy_text", "condition", "status",
    "evidence", "source_ref",
]
_SOLUTION_NONEMPTY_FIELDS = ["case_id", "remedy_id", "remedy_text"]


def _require_dict(record, label):
    if not isinstance(record, dict):
        return ["%s 记录不是 dict，实际为 %s" % (label, type(record).__name__)]
    return []


def _check_missing(record, fields, label):
    return ["%s 缺少字段：%s" % (label, field)
            for field in fields if field not in record]


def _check_strings(record, fields, label):
    errors = []
    for field in fields:
        if field not in record:
            continue
        value = record[field]
        if value is not None and not isinstance(value, str):
            errors.append("%s.%s 应为 str，实际为 %s"
                          % (label, field, type(value).__name__))
    return errors


def _check_nonempty(record, fields, label):
    errors = []
    for field in fields:
        value = record.get(field)
        if isinstance(value, str) and not value.strip():
            errors.append("%s.%s 不能为空字符串" % (label, field))
    return errors


def validate_case(record):
    """校验单条案例，返回错误列表；空列表表示通过。"""
    errors = _require_dict(record, "case")
    if errors:
        return errors
    label = "case[%s]" % record.get("case_id", "?")

    errors += _check_missing(record, CASE_FIELDS, label)
    errors += _check_strings(record, _CASE_STR_FIELDS, label)
    errors += _check_nonempty(record, _CASE_NONEMPTY_FIELDS, label)

    date = record.get("decision_date")
    if date is not None:
        if not isinstance(date, str) or not _DATE_RE.fullmatch(date):
            errors.append("%s.decision_date 应为 YYYY-MM-DD 或 null，实际为 %r" % (label, date))

    dispute_type = record.get("dispute_type")
    if dispute_type is not None and dispute_type not in VALID_DISPUTE_TYPES:
        errors.append("%s.dispute_type 非法：%r" % (label, dispute_type))

    language = record.get("language")
    if language is not None and language not in VALID_LANGUAGES:
        errors.append("%s.language 非法：%r（允许 en / zh / en/zh）" % (label, language))

    for field in ("facts", "issues"):
        if field not in record:
            continue
        value = record[field]
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            errors.append("%s.%s 应为 list[str]" % (label, field))

    return errors


def validate_solution(record):
    """校验单条措施，返回错误列表；空列表表示通过。"""
    errors = _require_dict(record, "solution")
    if errors:
        return errors
    label = "solution[%s]" % record.get("remedy_id", "?")

    errors += _check_missing(record, SOLUTION_FIELDS, label)
    errors += _check_strings(record, _SOLUTION_STR_FIELDS, label)
    errors += _check_nonempty(record, _SOLUTION_NONEMPTY_FIELDS, label)

    status = record.get("status")
    if status is not None and status not in VALID_SOLUTION_STATUS:
        errors.append("%s.status 非法：%r" % (label, status))
    return errors
