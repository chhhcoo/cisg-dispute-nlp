"""统一数据结构定义。负责人：A

所有跨模块字段在此定义，第 1 天冻结，后续变更须在 docs/api_contract.md 登记。
参考 docs/schema.md 中的 case_id / dispute_id / facts / issues 等字段。
"""

CASE_FIELDS = ["case_id", "dispute_id", "case_name", "facts", "issues", "source"]
