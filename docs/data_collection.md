# 数据来源与采集说明（A 维护）

## 1. 来源与范围

| 来源 | 用途 | 链接 |
| --- | --- | --- |
| UNCITRAL CLOUT | 基础检索库，按 CISG 条款筛选摘要 | https://uncitral.un.org/en/texts/salegoods/caselaw/cisg |
| CISG-online | 补充全文 / 译本与元信息 | https://cisg-online.org/search-for-cases |
| UNCITRAL Digest | 辅助争点归类与裁判条件整理 | https://uncitral.un.org/ |
| 用户提供报告 / 公开文献 | 文档分析测试（观点与裁判事实隔离） | 登记题名与出处 |

首版优先覆盖两类争议：**货物不符合同**（CISG 第 35 条）、**迟延交货**。目标 40–60 个去重检索案例，其中 12–18 个带核验措施与条件。

## 2. 分工下载（第 1 周）

| 成员 | 下载任务 | 交给 A 的材料 |
| --- | --- | --- |
| A | 20–24 个候选（两类争议） | `sources_A.csv`、原始文件 |
| B | 12–18 个货物不符合同 | `sources_B.csv`、原始文件 |
| C | 12–18 个迟延交货 | `sources_C.csv`、原始文件 |

A 分配互不重叠的 CLOUT 号段 / 清单行，避免重复；三份清单由 A 合并为 `data/metadata/sources.csv` 并去重。

## 3. 登记字段

每条登记：`source_id, clout_no, case_name, court, decision_date, dispute_type, page_url, pdf_url, language, pages, download_status, owner, notes`。
摘要缺裁判理由时，C 按 CLOUT 编号或案名到 CISG-online 查全文，登记稳定的案例号与个案页。

## 4. 采集流程（半自动）

1. 手工确认公开直链 → 写入 CSV。
2. `python scripts/fetch_cases.py`：读 CSV、顺序下载、校验是否 PDF、跳过已下载、输出成功 / 失败日志。
3. `python scripts/parse_cases.py`：PDF 转文本，合刊按案号与页码切分 → `data/interim/extracted_text/`。
4. `python scripts/deduplicate_cases.py`：按 `dispute_id` / 案号去重。
5. `python scripts/validate_dataset.py`：检查编号、空值、语种、来源字段。
6. 人工核对英文原文、争点与来源后写入 `data/processed/cases.jsonl`。

## 5. 合规

- 记录原始链接、访问日期、文档版本与版权使用条件；公开可读不等于可无限制批量抓取或再分发。
- 原始 PDF 与解析全文仅本地保存，不进 GitHub（见 `.gitignore`）；仓库只提交采集清单、脚本、结构化数据与自制标注。
- 禁止来源不明、侵犯隐私或违反平台协议的数据；学术观点与司法事实隔离保存。
