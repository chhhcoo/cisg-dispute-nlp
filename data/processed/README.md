# 结构化数据与快照说明（A 维护）

- `cases.jsonl`：标准化历史案例，字段见 `docs/schema.md`。
- `solutions.jsonl`：经核验的历史措施与条件，以 `case_id` 关联。
- `snapshots/`：版本化数据快照（如 `v1/`），第 2 周 B 的检索实验、C 的方案评测必须在**同一快照**上跑，保证可复现。

每次冻结快照时在此记录：快照名、案例数、带核验措施数、冻结日期、负责人。

## 当前版本（2026-12-03）

`cases.jsonl` 已从占位行替换为 **125 条正式案例**，生成链路（仓库根目录顺序执行）：

```bash
python scripts/import_collected_cases.py   # metadata + PDF → sources_A.csv（125 行）
python scripts/parse_cases.py              # 135 个 PDF → data/interim/extracted_text/*.txt
python scripts/deduplicate_cases.py        # 125 案例 → 109 纠纷组（13 组多次裁决）
python scripts/build_cases.py              # 文本+元数据 → cases.jsonl（125 条）
python scripts/validate_dataset.py         # 校验，报告在 data/interim/validation_report.txt
```

质量现状（2026-12-03 抽检修正后；仍须人工核对后才能作为正式实验数据）：

| 指标 | 数量 |
| --- | --- |
| 正式案例 | 125 |
| 有 facts | 90（含抽检后清空和原文直引补录，notes 已标记） |
| 有 issues | 67 |
| facts / issues 为空 | 35 / 58 |
| 有 fullText / 仅摘要 | 105 / 20 |
| 争议类型 | `other` 87 / `goods_nonconformity` 33 / `late_delivery` 5 |

`dispute_type` 经 20 条抽检后修正 8 条误判，其余仍为关键词初判、标注"须人工核对"；`facts`/`issues` 均为原文抽取并附 `page_ref` 页码，未新增事实。校验报告 0 ERROR / 93 WARNING（均为待核对项）。抽检明细见 `docs/data_audit_report.md`，抽检前快照在 `snapshots/pre_audit_2026-12-03/`。冻结 `snapshots/v1/` 前请沿用该报告的 B/C 使用建议。
