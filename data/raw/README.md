# 原始 PDF 存放说明（本地保存，不入库）

- `pdfs/`：放原始案例 PDF（CISG-online / CLOUT 下载），文件名遵循案例来源命名规则。
- `interim/extracted_text/`（在 `data/interim/` 下）：放 PDF 解析出的全文，合刊按案号与页码切分。

## 已落盘数据（2026-12-03）

`pdfs/` 下已有 **135 个 CISG-online 2023–2026 案例 PDF**（英文 125、中文 10），无需重新下载。

- 命名：`CISG<CISG号>_<类型>_<语种>_<CISG号>_<哈希>.pdf`；类型 `fullText` / `abstract` / `translation`。
- 元数据与来源登记在 `../metadata/cisg_online_2023_2026_metadata.csv` 和 `../metadata/sources_A.csv`（125 行）。
- 重新生成登记表：`python scripts/import_collected_cases.py`（仓库根目录运行）。
- 只有 105 个案例有 fullText，其余 20 个仅摘要，后者不能用于方案抽取。

**注意**：这两个目录的内容已在 `.gitignore` 中排除，不会被提交到 GitHub。仓库只提交脚本、采集清单、结构化数据与自制标注。

参考文献：案例来源、访问日期、版本与版权条件记录在 `data/metadata/sources.csv`（见 `docs/data_collection.md`）。
