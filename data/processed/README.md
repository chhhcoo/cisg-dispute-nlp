# 结构化数据与快照说明（A 维护）

- `cases.jsonl`：标准化历史案例，字段见 `docs/schema.md`。
- `solutions.jsonl`：经核验的历史措施与条件，以 `case_id` 关联。
- `snapshots/`：版本化数据快照（如 `v1/`），第 2 周 B 的检索实验、C 的方案评测必须在**同一快照**上跑，保证可复现。

每次冻结快照时在此记录：快照名、案例数、带核验措施数、冻结日期、负责人。

## 当前版本（2026-12-08）

`cases.jsonl` 为 **133 条正式案例**（A 采集 125 条 + C 补充 8 条，2026-12-08 入库）。生成链路（仓库根目录顺序执行）：

```bash
python scripts/import_collected_cases.py   # metadata + PDF → sources_A.csv（125 行）
python scripts/parse_cases.py              # 135 个 PDF → data/interim/extracted_text/*.txt
python scripts/deduplicate_cases.py        # 125 案例 → 109 纠纷组（13 组多次裁决）
python scripts/build_cases.py              # 文本+元数据 → cases.jsonl（125 条）
python scripts/validate_dataset.py         # 校验，报告在 data/interim/validation_report.txt
```

### C 补充案例入库（2026-12-08）

C 提交的 8 条（见 `data/metadata/case_additions_C.jsonl`）经 A 按 `docs/case_contribution_guide.md` 校验后入库：

- **schema 校验**：8/8 通过（13 字段齐全、日期格式合法、`dispute_id` 已归一为 `DISPUTE-CISG-<编号>`）；
- **查重**：与原有 125 条按 `case_id`、归一化案名、当事方关键词三重比对，**无重复**；
- **争议类型**：`CISG-256` 为 `other`，其余 7 条为 `late_delivery`；
- **溯源限制（重要）**：这 8 条均来自 cisg-online 公开案例，但 **PDF 未本地留存**，官网访问需额外验证，因此 `facts`/`issues`/`evidence` **未能逐字回原文核验**。已在每条 `notes` 末尾标注"A入库标注：……未逐字回原文核验，使用前须人工复核"。B/C 做实验时应将这 8 条视为**低置信度**，或直接从实验集中排除。

质量现状（2026-12-08 入库后；仍须人工核对后才能作为正式实验数据）：

| 指标 | 数量 |
| --- | --- |
| 正式案例 | 133（A 125 + C 8） |
| 有 facts | 98（含抽检后清空、原文直引补录、C 补充 8 条） |
| 有 issues | 74 |
| facts / issues 为空 | 35 / 59 |
| 有 fullText / 仅摘要 | 105 / 28（C 补充 8 条均无本地全文） |
| 纠纷组 | 117（原 109 + C 新增 8） |
| 争议类型 | `other` 88 / `goods_nonconformity` 33 / `late_delivery` 12 |

校验报告 **0 ERROR / 102 WARNING**（均为待核对项）。抽检明细见 `docs/data_audit_report.md`，抽检前快照在 `snapshots/pre_audit_2026-12-03/`。冻结 `snapshots/v1/` 前请沿用该报告的 B/C 使用建议。
