# 模块接口契约（A 维护，第 1 天冻结）

> 第 7 天验收时冻结字段名与返回样例；编号、空值、语种和错误返回一起检查。
> 三人各自用固定样例验证自己的接口，不等待他人完成。

## A → B / C：数据接口

- `load_cases(path, strict=True) -> list[dict]`：按 `docs/schema.md` 的 cases.jsonl 字段返回。
- `load_solutions(path, strict=True) -> list[dict]`：按 solutions.jsonl 字段返回，以 `case_id` 关联。
- 两者已实现（2026-12-03）：默认 `strict=True`，JSON 解析失败、schema 校验失败或主键重复会抛 `ValueError` 并列出前 20 条错误；`strict=False` 跳过坏行。`src/common/schema.py` 提供 `validate_case()` / `validate_solution()` 做单条校验，`case_stats(records)` 返回全库统计。
- 数据版本：以 `data/processed/` 下的快照为准；第二周 A 发布版本化快照，B/C 在同一快照上跑实验。
- 来源登记脚本（2026-12-03 新增）：`python scripts/import_collected_cases.py`，读 `data/metadata/cisg_online_2023_2026_metadata.csv` + `data/raw/pdfs/`，重写 `sources_A.csv`（125 行）。关联键为 `cisg_no`（PDF 文件名两个数字位均为 cisg_no，非站点 case_id），不改动 `cases.jsonl`。

### 文档分析接口（A，2026-12-03）

```python
# src/document/
parse_document(path) -> {"text": str, "sections": [dict], "source": str,
                         "format": str, "backend": str}
clean_text(text) -> str
split_sections(text) -> [{"title", "text", "source_loc", "page_start", "page_end"}]
extract_keywords(text, top_k=10) -> [(term, weight), ...]
summarize(text, ratio=0.2) -> [{"sentence": str, "source_loc": str}, ...]
summarize_sections(text, ratio=0.2) -> [{"title", "source_loc", "sentences": [...]}, ...]
```

支持 `.pdf` / `.docx` / `.txt` / `.md`；按截图不单独展示“实体”，实体信息并入关键词。摘要句均来自原文，带页码/章节定位；无标题文档归入“全文”。

## B → C：案情提取与检索接口

```python
# src/extraction/case_features.py
extract_case_features(text: str) -> dict
# => {"keywords": [...], "facts": [...], "evidence": [...]}

# src/retrieval/search_service.py
search(query: dict) -> list[dict]
# => [{"case_id": str, "score": float,
#      "matched_terms": [...], "expansion_terms": [...]}]
```

缺失或无法确定的字段返回 `null` 并在 `notes` / `error` 说明，不得臆造。

## C：方案生成接口

```python
# src/reasoning/solution_builder.py
build_solution(retrieved_cases: list[dict], case_features: dict) -> list[dict]
# => [{"remedy_text": str, "condition": str, "source": str,
#      "status": "satisfied|unsatisfied|unknown", "note": str}]
```

条件三态：满足 / 不满足 / 未知。关键事实缺失时保留条件分支，不强行组合；超出案例库与规则覆盖范围时返回明确说明“无法形成完整方案”。

## 网页集成约定（C）

- 文档页调用 A 的 `document` 模块，展示关键词、实体、摘要与章节总结，摘要句可定位原文。
- 案情页调用 B 的提取 / 检索与 C 的方案生成，展示：要素、扩展词、命中依据、相关性排序、逐案解读、候选方案与来源。
- 必须保留人工审核与修订记录；显著位置标注“仅供参考，不构成法律意见”。

## 变更流程

1. 在本文登记变更（字段、示例、影响方）。
2. 群里通知，相关方确认后再改代码。
3. 第 7 天冻结后非必要不改；确需改动须同步更新 `docs/schema.md` 与测试。

## B 实现补充登记 2026 年 12 月 5 日

既有成功返回结构保持契约。extract_case_features 的 facts 为 list[str]，evidence 为带字符定位的对象列表，附加 text 和 notes。search(query) 默认 M1，可传 mode 与 top_k；M0 要求原始 text。错误遵守 schema.md 返回 {ok:false,error:...}。新增 SearchService.explain 提供独立扩展审计，用于空结果时仍显示过滤原因。详见 retrieval_experiment.md，供 C 联调核对。

B 新增 scripts/run_retrieval.py、evaluate_retrieval.py、retrieval_agreement.py 及 tests/fixtures/b_* 合成样例，分别负责批量对照、指标、一致性和接口检查。未修改 A/C 的实现文件。requirements.txt 由 A 统一维护，已包含 Python 解释器版本注释及可选依赖说明。
