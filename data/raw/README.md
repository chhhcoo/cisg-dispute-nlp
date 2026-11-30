# 原始 PDF 存放说明（本地保存，不入库）

- `pdfs/`：放原始案例 PDF（CISG-online / CLOUT 下载），文件名遵循案例来源命名规则。
- `interim/extracted_text/`（在 `data/interim/` 下）：放 PDF 解析出的全文，合刊按案号与页码切分。

**注意**：这两个目录的内容已在 `.gitignore` 中排除，不会被提交到 GitHub。仓库只提交脚本、采集清单、结构化数据与自制标注。

参考文献：案例来源、访问日期、版本与版权条件记录在 `data/metadata/sources.csv`（见 `docs/data_collection.md`）。
