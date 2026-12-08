# 新案例补充指南（A 维护，供 C 使用）

> 适用：C 在 CISG-online / CLOUT 上新找到案例，想补进项目。
> 一句话结论：**原始 PDF 不上传 GitHub；登记表和结构化数据提交到 C 自己的分支 `role-c-cbr-web`；`cases.jsonl` 由 A 统一合并，C 不要直接改。**

---

## 1. 三类材料分别放到哪里

| 你手上的东西 | 放哪里 | 要不要上传 GitHub | 谁最终合并 |
| --- | --- | --- | --- |
| 案例原始 PDF | 本地 `data/raw/pdfs/` | **不要**（`.gitignore` 已排除，传不上去也别强传） | A 只收文件，不收进仓库 |
| 来源登记表 | `data/metadata/sources_C.csv` | **要**，提交到 `role-c-cbr-web` | A 合并进 `sources.csv` |
| 新增案例的结构化条目 | `data/metadata/case_additions_C.jsonl`（新建，一行一条） | **要**，提交到 `role-c-cbr-web` | A 校验、去重后写入 `cases.jsonl` |
| 措施与适用条件 | `data/processed/solutions.jsonl` | **要**，提交到 `role-c-cbr-web` | C 自己维护，A 只做 schema 把关 |
| 措施人工标注 | `data/annotations/remedy_labels.csv` | **要**，提交到 `role-c-cbr-web` | C 自己维护 |

**绝对不要做的事**：直接在 C 分支改 `data/processed/cases.jsonl`。那是 A 的产物，C 改了会在合并时冲突，而且会绕过去重和校验。新案例一律先写进 `case_additions_C.jsonl`，由 A 入库。

---

## 2. 案例本体格式（`case_additions_C.jsonl`）

一行一个 JSON 对象，字段共 13 个，**一个都不能少**；字段顺序按下面写。空值规则：字符串字段用 `""`，日期未知用 `null`，`facts` / `issues` 没有内容用 `[]`，不要用 `"无"`、`"N/A"` 之类。

| 字段 | 类型 | 填写规则 |
| --- | --- | --- |
| `case_id` | str | 唯一 ID，用 **`CISG-<官网CISG编号>`**（如 `CISG-6264`）；无 CISG 编号时用 `CLOUT-<编号>`。**不要用网站内部的 caseId 数字**（如 `14589`），这是目前最容易错的地方 |
| `dispute_id` | str | 同一纠纷的归并 ID，写 `DISPUTE-<case_id>`；若新案例是已有案例的同一纠纷另一份裁决，必须填**已有那条**的 `dispute_id`，由 A 去重 |
| `case_name` | str | 案名 / 法院案号，照原文抄 |
| `jurisdiction` | str | 辖区，如 `China`、`U.S.A.`；原文没写就 `""` |
| `decision_date` | str/null | `YYYY-MM-DD`，不确定写 `null`，不要写 `2023` 或 `2023/05/31` |
| `dispute_type` | str | 只能三选一：`goods_nonconformity`（货物不符）、`late_delivery`（迟延交货）、`other`。**自己读原文判断，不要靠关键词猜** |
| `facts` | list[str] | 主要事实，每条一句，**必须是原文逐字片段**，不要改写、不要脑补；没有就 `[]` |
| `issues` | list[str] | 争议焦点，同样是原文逐字片段；没有就 `[]` |
| `language` | str | 只能 `en` / `zh` / `en/zh`（中英对照，用斜杠，与 `schema.py` 一致） |
| `source_url` | str | 案例详情页直链，如 `https://cisg-online.org/search-for-cases?caseId=14186` |
| `pdf_url` | str | 本地相对路径，如 `data/raw/pdfs/CISG6264_fullText_en_6264_14589.pdf`；多个文件用 `;` 分隔 |
| `page_ref` | str | 原文定位，如 `p.3-4` / `Page 8, Conclusion`，找不到写 `""` |
| `notes` | str | 备注：来源、访问日期、是否只有摘要、是否需人工核对等 |

完整示例（复制后替换成你自己的案例）：

```json
{"case_id": "CISG-12345", "dispute_id": "DISPUTE-CISG-12345", "case_name": "[...] v. [...]", "jurisdiction": "Germany", "decision_date": "2024-06-12", "dispute_type": "late_delivery", "facts": ["The seller did not deliver the goods by the agreed date."], "issues": ["Whether the buyer was entitled to avoid the contract under Article 49."], "language": "en", "source_url": "https://cisg-online.org/search-for-cases?caseId=99999", "pdf_url": "data/raw/pdfs/CISG12345_fullText_en_12345_99999.pdf", "page_ref": "p.2-3", "notes": "C 补充；访问日期 2026-12-07；有全文，措施已人工核对"}
```

PDF 文件命名请沿用 A 的写法：`CISG<cisg_no>_<fullText|abstract>_<语种>_<cisg_no>_<站点caseId>.pdf`。

---

## 3. 措施与适用条件格式（`data/processed/solutions.jsonl`）

一行一条措施，7 个字段。这个文件**是 C 负责的**，A 只按 schema 把关。

| 字段 | 类型 | 填写规则 |
| --- | --- | --- |
| `case_id` | str | **必须和 `cases.jsonl` 的 `case_id` 完全一致**，即 `CISG-<编号>`，不能填站点数字 ID |
| `remedy_id` | str | 全局唯一，建议 `<case_id>-R1`、`-R2` 递增；**同一 ID 不能出现两次** |
| `remedy_text` | str | 裁判给出的措施 / 救济，原文或忠实概括，不能为空 |
| `condition` | str | 适用条件，写清"在什么事实下才用这个措施"；没有就 `""` |
| `status` | str | 只能 `verified`（已逐字核对原文）或 `unverified`（待核对）；**不要写 `supported` 等自造值** |
| `evidence` | str | 支撑该措施的原文片段，必须能在 PDF 里找到 |
| `source_ref` | str | 出处定位，如 `CISG6264.pdf, Page 8, Conclusion`；页码要写具体 |

示例：

```json
{"case_id": "CISG-6264", "remedy_id": "CISG-6264-R1", "remedy_text": "The court denies the motion to dismiss for forum non conveniens.", "condition": "The existence of a valid forum-selection clause was in doubt.", "status": "verified", "evidence": "With the existence of the forum-selection in doubt, the burden of proving the clause lay with the defendant.", "source_ref": "CISG6264.pdf, Page 8, Conclusion"}
```

标注文件 `data/annotations/remedy_labels.csv` 表头保持不变：
`case_id,remedy_id,evidence_support,condition_fit,completeness,readability,annotator`，各维度 0–2 分。

---

## 4. 来源登记表（`data/metadata/sources_C.csv`）

CSV 表头固定 13 列，顺序不能改：

```csv
source_id,clout_no,case_name,court,decision_date,dispute_type,page_url,pdf_url,language,pages,download_status,owner,notes
```

- `source_id` 填 `CISG-<编号>` 或 `CLOUT-<编号>`，与案例 `case_id` 一致。
- `clout_no` 没有就留空；`pdf_url` 填本地相对路径；`download_status` 填 `downloaded` / `failed`。
- `owner` 填 `C`；`notes` 写访问日期、文件类型（fullText / abstract）、版权或使用限制。
- 只有摘要、缺裁判理由的案例也要登记，但在 `notes` 注明"不进入方案抽取"。

---

## 5. ID 对照：网站 caseId ≠ 项目 case_id

CISG-online 详情页 URL 里的 `caseId=14589` 是**网站内部编号**，项目统一用官网的 **CISG No.**（如 `CISG-6675`）。查映射：

```bash
python - <<'PY'
import csv
site_id = "14589"   # 换成你要查的 caseId
with open("data/metadata/cisg_online_2023_2026_metadata.csv", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if str(r.get("case_id")) == site_id:
            print("case_id:", r["case_id"], "-> CISG No.:", r["cisg_no"], "case_name:", r.get("case_name"))
PY
```

如果查不到，说明这个案例不在 2023–2026 数据集中：去官网页面正文找 CISG No.，按 `CISG-<编号>` 自己编；同时在 `notes` 写"数据集外，C 补充"。

**你当前 `solutions.jsonl` 里已知需要改的 ID**（A 已核对过映射，直接替换即可）：

| 现在的 `case_id` | 应改为 |
| --- | --- |
| `14178` | `CISG-6264` |
| `14589` | `CISG-6675` |
| `14917` | `CISG-7003` |
| `15271` | `CISG-7354` |
| `15274` | `CISG-7357` |
| `15325` | `CISG-7408` |
| `8037`、`8470`、`12887`、`13836` | 不在 2023–2026 数据集中，请查官网 CISG No. 后改写，或在 `notes` 明确说明并保留待 A 处理 |

同时请检查并修掉：一条 `status: "supported"` 的非法值，以及重复的 `remedy_id: 14178-R2`。

---

## 6. 上传到哪里、怎么上传

只提交**文本类文件**（CSV / JSONL / 代码 / 文档）。原始 PDF 私发给我，我放到本地 `data/raw/pdfs/`，不进仓库。

```bash
git switch role-c-cbr-web
git pull --rebase origin role-c-cbr-web

# 把改好的文件放到对应目录，然后：
git add data/metadata/sources_C.csv \
        data/metadata/case_additions_C.jsonl \
        data/processed/solutions.jsonl \
        data/annotations/remedy_labels.csv
git commit -m "feat: add supplementary CISG cases and remedies"
git push origin role-c-cbr-web
```

规则：

- **不要 push `main`**，不要切到 A/B 分支改文件。
- 如果 push 报 `non-fast-forward`，先 `git pull --rebase origin role-c-cbr-web` 再推。
- 如果 Git 报 TLS 握手错误，执行 `git config --global http.sslBackend openssl` 后重试。
- 新增了文档里没有的文件，记得在 `docs/api_contract.md` 登记一行。

---

## 7. 提交前自检（复制就能跑）

在仓库根目录执行，会逐行调用 A 写好的 schema 校验，输出有问题的行号：

```bash
python - <<'PY'
import json
from src.common.schema import validate_case, validate_solution

def check(path, validator):
    bad = 0
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except FileNotFoundError:
        print("SKIP", path, "（文件不存在）")
        return
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except Exception as e:
            print("BAD JSON", path, "line", i, e); bad += 1; continue
        errs = validator(rec)
        if errs:
            print("INVALID", path, "line", i, errs); bad += 1
    print(path, "checked", len(lines), "lines, invalid:", bad)

check("data/metadata/case_additions_C.jsonl", validate_case)
check("data/processed/solutions.jsonl", validate_solution)
PY
```

必须做到 `invalid: 0` 才能提交。另外人工确认三件事：

1. `solutions.jsonl` 的每个 `case_id` 都能在 `cases.jsonl` 或 `case_additions_C.jsonl` 里找到；
2. 每条 `evidence` 都能在对应 PDF 里逐字找到；
3. 新案例没有和已有 125 条重复（同案名 / 同纠纷不同裁决要用同一个 `dispute_id`）。

---

## 8. A 收到后会做什么

1. 用 `src/common/schema.py` 逐条校验 `case_additions_C.jsonl`；
2. 用 `scripts/deduplicate_cases.py` 的逻辑按 `dispute_id` 去重、归并纠纷组；
3. 把通过的条目追加进 `data/processed/cases.jsonl`，重跑 `validate_dataset.py`，更新 `data/processed/README.md` 的统计；
4. 合并进 `main` 后统一冻结新的 `snapshots/`，供 B 建索引、C 评测使用。

因此 C 提交时只要保证**格式正确、ID 对得上、证据可回原文**，入库这一步由 A 完成，不需要 C 自己跑入库脚本。
