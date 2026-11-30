# CISG 国际贸易纠纷 NLP 辅助分析系统

> 基于语义查询扩展与案例推理（CBR）的国际贸易纠纷解决方案辅助生成原型

## 一句话简介

双入口 Web 原型：**专业文档分析**（关键词 / 实体 / 摘要 / 章节总结）与**新案情分析**（案情要素提取、BM25 + 语义扩展检索、历史措施条件适配生成候选方案）。中文界面，英文 CISG 语料与案情输入，所有中间结果可追溯、可人工审核。

## 项目目标

1. 验证受控语义查询扩展是否改善历史案例检索（主指标 nDCG@5，对照 M0 基线）。
2. 验证条件约束与冲突检查是否减少方案组合错误（人工评测 0–2 分）。
3. 交付可在网页现场执行代码、两入口闭环、结果可复现的课程大作业原型。

## 功能与技术栈

| 功能 | 技术 | 负责人 |
| --- | --- | --- |
| 环境与接口、案例采集入库、文档解析 / 关键词 / 摘要 | PyMuPDF、python-docx、正则、TF-IDF、TextRank | A |
| 案情要素提取、BM25 检索、词向量查询扩展与评测 | 领域词典、rank_bm25、Gensim(FastText/Word2Vec)、nDCG@5 | B |
| 历史措施抽取、三值条件判断、方案生成、网页集成 | CBR 规则、约束检查、Streamlit | C |

## 目录结构

```
cisg-dispute-nlp/
├── README.md                  # 项目总说明（A）
├── requirements.txt           # Python 依赖（A）
├── .gitignore                 # 忽略原始 PDF、环境文件（A）
├── config/                    # app.yaml（C）/ retrieval.yaml（B）
├── docs/                      # schema / api_contract / data_collection / team_workflow（A）
│                              # retrieval_experiment（B）/ cbr_rules（C）
├── data/
│   ├── raw/pdfs/              # 原始 PDF，本地保存，不入库
│   ├── interim/extracted_text/# 解析全文，本地保存，不入库
│   ├── processed/             # cases.jsonl（A）/ solutions.jsonl（C）/ snapshots（版本快照）
│   ├── metadata/              # sources_A/B/C.csv + sources.csv
│   ├── annotations/           # retrieval_labels.csv（B）/ remedy_labels.csv（C）
│   └── review/                # 人工审核与修订记录（C）
├── src/
│   ├── common/                # schema.py / data_loader.py（A）
│   ├── document/              # 文档分析（A）
│   ├── extraction/            # 案情要素（B）+ domain_dictionary（C）
│   ├── retrieval/             # BM25 / 扩展 / 排序（B）
│   ├── reasoning/             # 措施 / 条件 / 方案（C）
│   └── app/                   # Streamlit 两个页面（C）
├── scripts/                   # 采集 / 解析 / 去重 / 校验（A）、建索引（B）
├── tests/                     # 各模块测试（A/B/C）+ 集成（C 主导）
├── results/                   # document(A) / retrieval(B) / cbr(C)
└── .github/pull_request_template.md
```

## 成员分工

| 角色 | 负责内容 |
| --- | --- |
| **A（仓库 Owner）** | Python 环境与目录、统一字段与接口、案例采集 / 去重 / 入库、三份来源清单合并、专业文档解析与摘要、README 与数据文档、最终提交 |
| **B** | CISG 领域要素抽取、英文分词、BM25 基线、词向量查询扩展与过滤、相关性标注、检索实验与结果分析 |
| **C** | 历史措施核验、三值条件判断与冲突检查、候选方案生成、Streamlit 两页面与联调、方案人工评测 |

原始 PDF 与解析全文仅本地保存，仓库只提交脚本、清单、结构化数据与自制标注。

## 快速开始

```bash
# 1. 建环境
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. 准备数据（原始 PDF 不随仓库分发，按 docs/data_collection.md 获取）
#    结构化数据放在 data/processed/cases.jsonl 与 solutions.jsonl

# 3. 建检索索引（B）
python scripts/build_index.py

# 4. 启动网页（C，从仓库根目录运行）
python -m streamlit run src/app/app.py

# 5. 跑测试
pytest -q
```

## 数据来源

- UNCITRAL CLOUT CISG 案例摘要（按条款筛选）
- CISG-online 案例详情与可用全文 / 译本
- UNCITRAL《CISG 判例摘要汇编》（Digest，辅助争点归类）
- 用户提供的合法公开报告 / 学术文献（仅用于文档分析测试，观点与裁判事实隔离保存）

所有语料登记原始链接、访问日期、文档版本与版权使用条件，详见 `docs/data_collection.md`。

## 评测设计

- 检索：M0 原始查询 BM25 → M1 结构化查询 → M2 加低权重近邻 → M3 加领域过滤；nDCG@5 主指标、P@5 辅指标，三级相关性标注（0/1/2）。
- 方案：固定检索案例与已核验措施，对比直接复用 vs 条件 / 冲突检查；两名组员独立按证据支持、条件适用、完整性与可读性评分。

## 免责声明

本系统输出**仅供学习与研究参考，不构成法律意见**。方案须经人工审核，涉及缺失事实的问题保留条件分支或明确说明无法形成完整方案；不得对外作为法律意见传播。

## AI 使用说明

文献梳理与文本润色使用 AI 工具辅助；引用真实性、核心代码、实验设计与结果分析均由组员人工核查与完成。

## 许可与致谢

本项目为课程作业，未指定开源许可证（GitHub 创建时保持 No license）。第三方库与预训练模型的许可与版本在 `requirements.txt` 中记录，使用时遵守其协议。
