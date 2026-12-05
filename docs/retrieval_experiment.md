# B 检索模块运行和联调

本版填入仓库已有 B 文件。输入输出遵守 docs/schema.md，extract_case_features 的 facts 是原句列表，search(query) 成功返回排序列表，错误返回 {"ok": false, "error": "..."}。所有 case_id 原样沿用 A 的 cases.jsonl，并用它关联 C 的措施。

## 当前状态

B 代码的 12 项测试通过。真实实验、相关性标注和向量下载由组员完成。A 的 data/processed/cases.jsonl 当前只有空示例，src/common/data_loader.py、C 页面和推理模块仍为占位。B 建索引时直接读取 JSONL，不依赖未实现的 A 读取函数。正式入口在无有效 facts/issues 时明确报错。

## 安装和检查

在仓库根目录运行，建议 Python 3.11 或 3.12。

~~~powershell
python -m pip install PyYAML pytest gensim
python -B -m pytest tests/test_extraction.py tests/test_retrieval.py -q
~~~

主 requirements.txt 中的 python>=3.10 已改成注释，因为 Python 解释器不能作为普通 pip 依赖安装。B 的 BM25 沿用此前验证过的标准库实现，采用正值 IDF 的 Okapi 公式，k1=1.5、b=0.75；不依赖 rank_bm25。统一分词保留否定、数字及条款，不做词形还原。

## 合成样例联调

tests/fixtures/b_cases_demo.jsonl 与 b_queries_demo.jsonl 明确为合成数据，仅用于验证接口。

~~~powershell
python scripts/build_index.py --cases tests/fixtures/b_cases_demo.jsonl
python scripts/run_retrieval.py --queries tests/fixtures/b_queries_demo.jsonl --split smoke --modes M0 M1 --output results/retrieval/smoke
~~~

该命令会把默认索引设为合成数据。运行正式实验前必须用下一节命令重新建正式索引。实际模块不自动降级为合成数据。

## 正式数据和索引

A 提供英文案例，每条至少有唯一字符串 case_id、language=en、facts 和 issues 两个字符串列表。B 仅对 facts/issues 打分。空事实和争点记录跳过，全文与裁判结果不自动进入索引。dispute_id 用于评测分组。

~~~powershell
python scripts/build_index.py
~~~

默认读取 data/processed/cases.jsonl，输出 data/interim/extracted_text/bm25_index.json。索引记录原始快照 SHA256、参数和参与检索的允许字段。也可使用 --cases、--output、--config。

A 先前 metadata.csv 的站点 case_id 与仓库案例 ID 规则不同。B 的来源表已改用 source_id=CISG-编号，并在 notes 保留站点内部 ID，正式检索 ID 只由 A 的 cases.jsonl 决定。C 必须使用同一 ID 关联措施。

## C 网页调用

~~~python
from src.extraction.case_features import extract_case_features
from src.retrieval.search_service import search, get_service

features = extract_case_features("The buyer received defective goods and requested replacement.")
if features.get("ok") is not False:
    rows = search({**features, "mode": "M1", "top_k": 5})
    if isinstance(rows, dict) and rows.get("ok") is False:
        print(rows["error"])
    else:
        print(rows)
~~~

M0 必须提供原始 text；提取结果已有 text 扩展字段。M1/M2/M3 可用 keywords 和 facts。facts 是原句，包括当事人主张，不代表事实已被裁判认定。evidence 每条给出 field、text、start、end、context，字符区间为左闭右开。缺失条件未推断，也不输出具有法律效力的适用结论。

search 每条结果包含契约四字段 case_id、score、matched_terms、expansion_terms，并附 matched_expansion_terms、来源、基础分和扩展分。相关分不能当成适用概率。若网页需要没有检索结果时也显示扩展审计，调用 get_service(need_model=True).explain(query)，返回 features、expansion_audit、results。

默认 mode=M1。调用 M2/M3 前下载真实向量并配置路径。服务会缓存索引与模型，以路径和修改时间检测更新。

## 四组对照及词向量

M0 原案情 BM25。M1 通过案情要素规则形成展示结构，同时去固定功能词、保留其他内容词来构造查询。M2 在 M1 上加低权重的真实词向量候选。M3 在 M2 上按人工领域组过滤。总分为原查询 BM25 分 + 0.3 × 扩展查询 BM25 分。

M2/M3 共用领域种子、保护词、近邻数量与相似度阈值。M3 额外检查候选与种子在同一组。默认词组放在 B 的 query_expansion.py，C 的 TERMS 若提供 term 到字符串类别映射会覆盖同名词。C 当前 TERMS 为空不妨碍运行。需在正式测试前冻结该词表。组内词也不保证同义，保留负面案例用于解释局限。

模型入口 https://fasttext.cc/docs/en/english-vectors.html 。下载并解压 wiki-news-300d-1M.vec.zip，把 .vec 放在 config/retrieval.yaml 指定路径，或填写本机绝对路径。文件很大，确保足够内存。文本向量 OOV 写入审计，原生 FastText bin 用 model_format=fasttext-bin。没有真实模型时 M2/M3 明确报错，不以人工同义词伪装向量结果。

~~~powershell
python scripts/run_retrieval.py --queries tests/fixtures/b_queries_demo.jsonl --split smoke --modes M0 M1 M2 M3 --output results/retrieval/smoke_all
~~~

## 数据划分和指标

自己准备约 8 条开发查询和 16 条测试查询，每行 query_id、text、dispute_id。分别保存在本地 dev_queries.jsonl、test_queries.jsonl。按同一纠纷及近重复案情分组，同一纠纷不能跨开发/测试。使用事实描述编写查询，避免复制摘要或带入裁判结果。脚本校验 dispute_id 非空，跨文件分组需团队核对。

~~~powershell
python scripts/run_retrieval.py --queries dev_queries.jsonl --split dev --modes M0 M1 M2 M3 --output results/retrieval/dev
python scripts/run_retrieval.py --queries test_queries.jsonl --split test --modes M0 M1 M2 M3 --output results/retrieval/test
~~~

只在开发集调 config/retrieval.yaml 的 threshold、top_k、expansion_weight，测试前冻结。模型、查询、索引哈希和实际参数写入每次输出的 config.json，保存 pip freeze。此实现不含随机训练，排序并列按 case_id，random_seed 为流程预留。

每次输出 rankings.jsonl，以及契约格式的 retrieval_labels.csv。该表是各方法前 5 名候选并集，不包含方法名。两人复制后独立按 relevance=0/1/2 填写并附原文依据，0 不相关、1 部分相关、2 争点和关键事实均高度相关。计算 Kappa 后协商最终标签。新增配置检索出的池外案例需补标。

~~~powershell
python scripts/retrieval_agreement.py labels_person1.csv labels_person2.csv
python scripts/evaluate_retrieval.py --rankings results/retrieval/test/rankings.jsonl --qrels data/annotations/retrieval_labels.csv --output results/retrieval/test/metrics.json
~~~

全空标注、重复对、前 5 名未标注及不同查询集合会报错。P@5 同时报 relevance≥1 和 relevance=2 两种阈值，分母固定为 5。pooled_nDCG@5 的理想排序来自已标注池，报告明确池范围。池中无相关例的查询记 0 并单独统计；不报告全库 Recall。M3/M0 为主实验，M1/M0、M2/M1、M3/M2 分别检查三项改进贡献。

数据集量小，表现可能持平或下降。列出至少 3–5 个真实失败查询，记录 query_id、case_id、排名、原文依据和原因。当前没有生成正式实验指标。文本否定仅保留并未做逻辑推理，多词术语按词拆分，结构化查询的规则和停用词也需要实证验证。

## 引用

BM25 公式 https://nlp.stanford.edu/IR-book/html/htmledition/okapi-bm25-a-non-binary-model-1.html
词向量查询扩展 https://aclanthology.org/P16-1035/
fastText 模型及 CC BY-SA 3.0 许可 https://fasttext.cc/docs/en/english-vectors.html
Gensim 加载接口 https://radimrehurek.com/gensim/models/keyedvectors.html
