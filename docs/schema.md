# 统一数据字段（A 维护，第 1 天冻结）

> 所有跨模块字段以本文为准。任何变更须先改本文 + `api_contract.md`，并在群里说明，避免 B/C 返工。
> 约定：空值用 `null`；语种 `en` / `zh`；编号缺失留空字符串并在备注说明；错误返回统一 `{"ok": false, "error": "..."}`。

## cases.jsonl（A 产出，B/C 读取）

每个历史案例一行 JSON。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| case_id | str | 唯一案例 ID，如 `CLOUT-123` 或 `CISG-6919` |
| dispute_id | str | 同一纠纷的归并 ID，用于去重与分组评测 |
| case_name | str | 案名 / 法院案号 |
| jurisdiction | str | 司法辖区 |
| decision_date | str | 裁判日期 YYYY-MM-DD，未知为 `null` |
| dispute_type | str | `goods_nonconformity` / `late_delivery` / `other` |
| facts | list[str] | 主要事实 |
| issues | list[str] | 争议焦点 |
| language | str | `en` / `zh` |
| source_url | str | 案例详情页链接 |
| pdf_url | str | PDF 下载地址 |
| page_ref | str | 原文定位（页码 / 段落号） |
| notes | str | 备注（如“摘要缺裁判理由”） |

## solutions.jsonl（C 产出，供方案生成）

每条历史措施一行 JSON，以 `case_id` 关联 cases.jsonl。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| case_id | str | 关联案例 |
| remedy_id | str | 措施唯一 ID |
| remedy_text | str | 措施原文 / 概括 |
| condition | str | 适用条件文本 |
| status | str | 核验状态：`verified` / `unverified` |
| evidence | str | 原文证据片段 |
| source_ref | str | 出处定位 |

## sources_*.csv（A/B/C 各自登记，A 合并为 sources.csv）

`source_id, clout_no, case_name, court, decision_date, dispute_type, page_url, pdf_url, language, pages, download_status, owner, notes`

## retrieval_labels.csv（B 维护）

`query_id, case_id, relevance, annotator, note` —— relevance 取 0 / 1 / 2 三级。

## remedy_labels.csv（C 维护）

`case_id, remedy_id, evidence_support, condition_fit, completeness, readability, annotator` —— 各维度 0–2 分。

## 接口字段速查（第 1 天冻结）

- B 案情提取返回：`keywords`、`facts`、`evidence`
- B 检索返回：`case_id`、`score`、`matched_terms`、`expansion_terms`
- C 方案读入：上述措施字段 + 案情要素，输出候选方案列表（每条含来源与采用条件）
