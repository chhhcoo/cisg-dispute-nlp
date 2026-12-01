# 给 B / C 的上手说明（A 维护）

仓库：`https://github.com/chhhcoo/cisg-dispute-nlp.git`（Private，需接受邀请后访问）

## 三条分支，一人一条

| 分支 | 负责人 | 主线任务 |
| --- | --- | --- |
| `main` | 无人直推 | 只接收 PR，放可运行版本；A 负责 review |
| `role-a-data-doc` | A | 环境/接口、案例采集入库、专业文档分析 |
| `role-b-retrieval` | B | 案情要素提取、BM25 检索、词向量查询扩展、检索评测 |
| `role-c-cbr-web` | C | 措施抽取、三值条件判断、方案生成、Streamlit 网页与联调 |

## 每人先读什么

- 三人必读：`README.md`、`docs/schema.md`、`docs/api_contract.md`（第 1 天冻结，改字段要先在这里登记）
- B 重点：`docs/retrieval_experiment.md`（M0–M3 对照、nDCG@5、开发/测试查询分离）
- C 重点：`docs/cbr_rules.md`（三值条件、冲突检查、人工审核留痕）
- 数据口径：`docs/data_collection.md`（采集链接、访问日期、版本、版权）与 `data/processed/README.md`（快照）

## 分工边界

- A 产出 `data/processed/cases.jsonl`、`src/document/*`、`src/common/*`，B/C 通过 `data_loader.py` 读取，不要各自另建字段。
- B 产出 `src/extraction/case_features.py`、`src/retrieval/*`、`data/annotations/retrieval_labels.csv`、`results/retrieval/*`；`src/extraction/domain_dictionary.py` 由 C 提供词表，B 负责调用。
- C 产出 `data/processed/solutions.jsonl`、`src/reasoning/*`、`src/app/*`、`data/review/*`、`results/cbr/*`。
- `tests/test_integration.py` 由 C 主导，三人都要参加；`results/` 各写各的目录，不交叉覆盖。

## 上手命令

```bash
git clone https://github.com/chhhcoo/cisg-dispute-nlp.git
cd cisg-dispute-nlp
git switch role-b-retrieval       # B 用这条；C 换成 role-c-cbr-web
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 协作规则

1. 只往本人分支提交，不直接 push 到 `main`；合并走 Pull Request，模板在 `.github/pull_request_template.md`。
2. 第 1 天用固定样例验证接口；第 7 天冻结字段并联调；第 14 天现场复现两条链。
3. 检索实验和方案评测必须在同一份 `data/processed/snapshots/` 快照上跑，随机种子与超参数写进结果目录。
4. 所有法律相关输出标注“仅供参考，不构成法律意见”，人工审核记录写入 `data/review/`。
5. 原始 PDF 和解析全文不入库（`.gitignore` 已排除），只提交脚本、清单、结构化数据与标注。
