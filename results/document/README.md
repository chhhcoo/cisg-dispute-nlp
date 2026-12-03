# document 结果目录

放本模块的实验输出与可复现命令记录。专业文档分析模块按前端截图实现：
**上传 PDF/DOCX → 关键词（含实体信息，不单独展示）→ 文档摘要 → 章节总结**。

## 代码位置

| 功能 | 文件 | 入口 |
| --- | --- | --- |
| PDF/DOCX 上传解析 | `src/document/parser.py` | `parse_document(path)` |
| 清洗 / 章节切分 | `src/document/preprocessing.py` | `clean_text(text)`, `split_sections(text)` |
| TF-IDF 关键词 | `src/document/keywords.py` | `extract_keywords(text, top_k=10)` |
| TextRank 摘要 / 章节总结 | `src/document/summary.py` | `summarize(text, ratio=0.2)`, `summarize_sections(text, ratio=0.2)` |
| 批量 PDF 转文本 | `scripts/parse_cases.py` | `python scripts/parse_cases.py` |
| 单元测试 | `tests/test_document.py` | `python -m unittest tests.test_document -v` |

> 按截图要求不新增 `entities.py`：人名、机构、条款号等作为关键词词条展示，不做独立实体栏。

## 复现命令

```bash
# 仓库根目录
python -m unittest tests.test_document -v
python scripts/parse_cases.py

# 单份文档分析（PDF / DOCX / TXT 均可）
python - <<'PY'
from src.document import parse_document, extract_keywords, summarize, summarize_sections
doc = parse_document("data/interim/extracted_text/CISG6272_abstract_en_6272_86569371.txt")
print("章节:", [(s["title"], s["source_loc"]) for s in doc["sections"]])
print("关键词:", extract_keywords(doc["text"], 10))
print("文档摘要:", summarize(doc["text"], 0.15))
print("章节总结:", summarize_sections(doc["text"], 0.15))
PY
```

## 样例输出（CISG6272 摘要文本）

```text
章节: [('全文', 'p.1-2')]

关键词:
[('CISG', 22.0), ('seller', 17.0), ('arbitral', 16.0), ('tribunal', 16.0),
 ('buyer', 15.0), ('article', 10.0), ('contract', 8.0), ('law', 8.0)]

文档摘要（TextRank 原文句，带出处）:
- "A company with place of business in Italy (buyer) and a company with
  place of business in Egypt (seller) concluded ... a contract for the sale
  of diammonium phosphate (DAP) ..."        [p.1-2]
- "However, the seller only delivered part of the amount agreed upon and
  notified the buyer ..."                   [p.1-2]

章节总结:
[{'title': '全文', 'source_loc': 'p.1-2', 'sentences': [...]}]
```

## 说明

- 摘要只抽取原文句子，不生成新事实；每句带 `source_loc`（页码 + 章节）。
- 没有标题的文档归入“全文”；`--- PAGE n ---` 标记由 `parse_cases.py` 写入，用于定位。
- 环境未装 scikit-learn / networkx / python-docx 时会自动回退到标准库实现，功能不中断。
