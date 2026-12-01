# 队友上手指南（A 维护）

仓库：`https://github.com/chhhcoo/cisg-dispute-nlp.git`（Private，需接受邀请）
文件都已建好：`.py` 内含负责人、接口说明和 `NotImplementedError`，填空即可，不用新建目录；只有放原始 PDF 和结果的目录用 `.gitkeep` 占位。

## 1. 分支与分工

| 分支 | 负责人 | 任务 |
| --- | --- | --- |
| `main` | 无人直推 | 只收 PR，A 审核 |
| `role-a-data-doc` | A | 环境/接口、案例采集入库、文档解析/关键词/摘要 |
| `role-b-retrieval` | B | 案情要素提取、BM25、词向量扩展、检索评测 |
| `role-c-cbr-web` | C | 措施抽取、条件判断、方案生成、Streamlit、联调 |

## 2. 文件目录（方括号内为负责人）

```
cisg-dispute-nlp/
├── README.md [A] · requirements.txt [A] · .gitignore [A]
├── config/       app.yaml[C] · retrieval.yaml[B]
├── docs/         schema.md[A] · api_contract.md[A] · data_collection.md[A]
│                 team_workflow.md[A] · for_teammates.md[A]
│                 retrieval_experiment.md[B] · cbr_rules.md[C]
├── data/
│   raw/          README.md[A] · pdfs/.gitkeep[A]
│   interim/      extracted_text/.gitkeep[A]
│   processed/    cases.jsonl[A] · solutions.jsonl[C] · snapshots/[A] · README.md[A]
│   metadata/     sources_A.csv[A] · sources_B.csv[B] · sources_C.csv[C] · sources.csv[A 合并]
│   annotations/  retrieval_labels.csv[B] · remedy_labels.csv[C] · README.md[B/C]
│   review/       README.md[C] · .gitkeep[C]
├── src/
│   common/       schema.py[A] · data_loader.py[A]
│   document/     parser.py, preprocessing.py, keywords.py, summary.py [A]
│   extraction/   case_features.py[B] · domain_dictionary.py[C，供 B 调用]
│   retrieval/    tokenizer, bm25_search, query_expansion, hybrid_ranker, search_service [B]
│   reasoning/    remedy_schema, remedy_extractor, condition_checker, solution_builder [C]
│   app/          app.py[C] · pages/document_page.py[C] · pages/case_page.py[C]
├── scripts/      fetch_cases[A] · parse_cases[A] · deduplicate_cases[A] · validate_dataset[A] · build_index[B]
├── tests/        test_document[A] · test_extraction[B] · test_retrieval[B]
│                 test_reasoning[C] · test_integration[C 主导，三人参与]
├── results/      document/[A] · retrieval/[B] · cbr/[C]
└── .github/      pull_request_template.md[A]
```

## 3. 第一次准备（只做一次）

```bash
git clone https://github.com/chhhcoo/cisg-dispute-nlp.git
cd cisg-dispute-nlp
git switch role-b-retrieval      # B 用这条；C 换 role-c-cbr-web，A 换 role-a-data-doc
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
git config --global http.sslBackend openssl
```

## 4. 每次做任务（固定五步）

```bash
git switch 你的分支
git pull --rebase origin 你的分支
# 改自己负责的文件；新增文件须登记到 docs/api_contract.md
git add -A
git commit -m "feat: 做了什么"
git push origin 你的分支
```

第五步之后在网页开 PR：New pull request → compare 选你的分支、base 选 `main` → 按模板填写 → Create pull request，由 A 审核合并。

## 5. 规则

- 不直接 push `main`，每人只改自己的文件；合并统一走 PR。
- push 报 TLS 错就重试；报 non-fast-forward 先 `git pull --rebase`。
- 第 1 天冻结字段（`docs/schema.md`、`docs/api_contract.md`），第 7 天联调，第 14 天现场演示。
- 原始 PDF 不入库；实验结果写各自的 `results/`；法律输出标注"仅供参考，不构成法律意见"，审核记入 `data/review/`。
