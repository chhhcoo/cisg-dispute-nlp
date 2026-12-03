"""统一案例读取。负责人：A

读取 data/processed/cases.jsonl 与 solutions.jsonl，向 B / C 提供一致的数据访问接口。
默认严格模式：任何一行 JSON 解析失败、schema 校验失败或主键重复都会抛 ValueError，
并列出前 20 条错误，避免“带病数据”静默进入实验。
"""

import json
from collections import Counter
from pathlib import Path

from .schema import validate_case, validate_solution

_MAX_ERRORS_SHOWN = 20


def _format_errors(label, errors):
    text = "\n".join(errors[:_MAX_ERRORS_SHOWN])
    if len(errors) > _MAX_ERRORS_SHOWN:
        text += "\n... 其余 %d 项省略" % (len(errors) - _MAX_ERRORS_SHOWN)
    return "%s 校验失败（%d 项）：\n%s" % (label, len(errors), text)


def _scan_jsonl(path, validator, label, id_field):
    """扫描 JSONL，返回 (有效记录, 错误列表, 总行数)。"""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError("找不到%s文件：%s" % (label, path))

    records, errors, seen = [], [], set()
    total = 0
    with path.open(encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, 1):
            if not line.strip():
                continue
            total += 1
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append("第 %d 行 JSON 解析失败：%s" % (lineno, exc.msg))
                continue

            row_errors = validator(record)
            identifier = record.get(id_field) if isinstance(record, dict) else None
            if identifier is not None:
                if identifier in seen:
                    row_errors.append("%s 重复：%r" % (id_field, identifier))
                seen.add(identifier)

            if row_errors:
                errors.extend("第 %d 行 %s" % (lineno, msg) for msg in row_errors)
                continue
            records.append(record)
    return records, errors, total


def load_cases(path, strict=True):
    """返回案例字典列表（按文件顺序）。strict=False 时跳过坏行。"""
    records, errors, _ = _scan_jsonl(path, validate_case, "案例数据", "case_id")
    if errors and strict:
        raise ValueError(_format_errors("cases.jsonl", errors))
    return records


def load_solutions(path, strict=True):
    """返回措施字典列表（按 case_id 关联）。strict=False 时跳过坏行。"""
    records, errors, _ = _scan_jsonl(path, validate_solution, "措施数据", "remedy_id")
    if errors and strict:
        raise ValueError(_format_errors("solutions.jsonl", errors))
    return records


def case_stats(records):
    """返回案例库统计，便于实验记录与数据质量报告引用。"""
    return {
        "total": len(records),
        "by_dispute_type": dict(Counter(r.get("dispute_type") for r in records)),
        "by_language": dict(Counter(r.get("language") for r in records)),
        "with_facts": sum(bool(r.get("facts")) for r in records),
        "with_issues": sum(bool(r.get("issues")) for r in records),
    }
