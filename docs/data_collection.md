# 数据来源与采集说明（A 维护）

## 1. 来源与范围

| 来源 | 用途 | 链接 |
| --- | --- | --- |
| UNCITRAL CLOUT | 基础检索库，按 CISG 条款筛选摘要 | https://uncitral.un.org/en/texts/salegoods/caselaw/cisg |
| CISG-online | 补充全文 / 译本与元信息 | https://cisg-online.org/search-for-cases |
| UNCITRAL Digest | 辅助争点归类与裁判条件整理 | https://uncitral.un.org/ |
| 用户提供报告 / 公开文献 | 文档分析测试（观点与裁判事实隔离） | 登记题名与出处 |

首版优先覆盖两类争议：**货物不符合同**（CISG 第 35 条）、**迟延交货**。目标 40–60 个去重检索案例，其中 12–18 个带核验措施与条件。

### 已到位的 CISG-online 2023–2026 数据集（A 采集，2026-11-28）

已采集并落盘，可直接作为全文库使用，无需重新下载：

| 内容 | 数量 | 本地位置 | 是否入库 |
| --- | --- | --- | --- |
| 案例元数据 | 786 条 | `data/metadata/cisg_online_2023_2026_metadata.csv` | 是 |
| 案例 ID 清单 | 786 条 | `data/metadata/case_ids_2023_2026.txt` | 是 |
| 原始 PDF | 135 个（英文 125 / 中文 10） | `data/raw/pdfs/` | 否（`.gitignore` 排除） |
| 来源登记 | 125 个有 PDF 的案例 | `data/metadata/sources_A.csv` | 是 |

- 125 个案例中：**105 个有 fullText**（可作检索与方案抽取主库）、**20 个仅 abstract/translation**（缺裁判理由，只入检索库、不入方案抽取）。
- 年份：2023 年 48、2024 年 34、2025 年 33、2026 年 10；辖区以 USA（64）、中国（10）、荷兰（9）为主，11 条辖区空值。
- 字段映射脚本：`python scripts/import_collected_cases.py`（读 metadata + 聚合本地 PDF → 重写 `sources_A.csv`）。**注意**：PDF 文件名里的两个数字都是 `cisg_no`，不是 metadata 里的站点内部 `case_id`，关联必须用 `cisg_no`。
- 这批案例 `dispute_type` 与 `facts`/`issues` 尚未标注，需人工阅读原文后填入 `cases.jsonl`；不得自动猜测。与 CLOUT 摘要库的关系：CLOUT 作基础检索库，本批 CISG-online 作全文补充，二者用 `dispute_id` 归并去重。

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
