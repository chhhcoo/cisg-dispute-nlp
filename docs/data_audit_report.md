# 案例数据抽检报告（2026-12-03）

抽检人：A　｜　范围：两类争议各 10 条　｜　对象：`data/processed/cases.jsonl`（125 条）
方法：逐条打开 `data/interim/extracted_text/` 原文，核对三点——① 争议类型判定是否符合原文实质争点；② `facts` / `issues` 是否为原文事实与争点；③ 页码 `page_ref` 与补录内容是否有原文依据。不臆造、不改写原文。

## 一、结论摘要

| 项 | 结果 |
|---|---|
| 抽检条数 | 20（货物不符 10 + 迟延交货 10；其中迟延类 4 条原标注 + 6 条全文候选补抽） |
| 争议类型误判 | **8 条**（原标注迟延交货 4 条中 3 条错、货物类 1 条错；另有 4 条 `other` 漏判为迟延交货） |
| facts/issues 错位 | **16 条**（抽到裁判理由、格式条款、页眉、证据规则、法律规则） |
| 漏抽（原文有清晰事实却全空） | **3 条**，已按原文直引补录 |
| 原文脱敏不可用 | 1 条（CISG-7987），建议实验剔除 |
| 校验结果 | ERROR 0，WARNING 93（均为"待人工核对"提示，非错误） |

**核心判断：自动抽取的 `facts`/`issues` 不可直接作为实验真值。** 它按章节标题抓段，遇到美国判例常见的 "Memorandum and Order" 格式（无 `FACTUAL BACKGROUND` 标题）就全空；抓到标题后又容易把裁判理由、证据规则、页眉当成事实。抽检后已对明显错误做"清空待人工重抽"处理，宁缺勿假。

## 二、争议类型改判（8 条）

| case_id | 案名 | 原类型 → 新类型 | 依据（原文争点） |
|---|---|---|---|
| CISG-8055 | American Hygienics v. TwinMed | goods_nonconformity → **other** | motion to dismiss + 加州 4 年诉讼时效，非货物不符 |
| CISG-6356 | Sandhu Farm v. A&P Fruit Growers | late_delivery → **other** | personal jurisdiction / forum non conveniens（管辖权） |
| CISG-6362 | Alcala v. Verbruggen | late_delivery → **other** | 工伤赔偿 + statutory co-employee（法定共同雇员） |
| CISG-6675 | Robert Weed v. Canusa Wood | late_delivery → **other** | forum-selection clause / venue（法院选择条款） |
| CISG-8109 | Ukrainian Armor v. Brooklyn AC-DELCO | other → **late_delivery** | 明确认定交货期限 10 Sep 2023，计算 delay in shipment 每周罚款 |
| CISG-7475 | Fevisa v. MSK Covertech | other → **late_delivery** | 索赔含 delay in delivery and installation 的利润损失，并专节讨论其时效 |
| CISG-8176 | DSS v. RKW Strategic Services | other → **late_delivery** | 技术检验迟延致交货迟延构成根本违约，产生解除权 |
| CISG-7465 | Equipment for animal feed case | other → **late_delivery** | 摘要明言 delays in delivery 致买方解约并返还预付款 |

另有 4 条类型存疑但**未改**，只在 `notes` 标记：`CISG-6264`（本案争点为仲裁管辖）、`CISG-6425`（付款+质量混合）、`CISG-8185`（主争点为设备不符/欺诈）、`CISG-7987`（脱敏严重）。`CISG-7536`、`CISG-7354` 经核对确认非交货迟延主诉因，类型保留。

## 三、逐条抽检明细

### 货物不符合同类（10 条）

| case_id | 案名（简） | 类型判定 | facts/issues 判定 | 处理 |
|---|---|---|---|---|
| CISG-6682 | Tex-Isle v. Tecnotubi | 正确 | 错位：facts 抽到格式条款，issues 反而是交付事实 | 清空待重抽 |
| CISG-6264 | Elara v. Heze Ju Xin | 存疑 | facts 可用（手套交付/押金），issues 空 | 保留 + 标记 |
| CISG-6392 | Shenzen Synergy v. Mingtel | 正确 | 漏抽全空，原文第 1 页有完整事实 | 原文直引补录 |
| CISG-6971 | Dickinson v. FPS (2023) | 正确 | 漏抽全空，原文第 1 页有性能不达标事实 | 补录 facts，issues 待人工 |
| CISG-7202 | Dickinson v. FPS (2024) | 正确 | facts 空，issues 为诉讼请求可作争点 | 保留 + 标记 |
| CISG-6331 | Dominion Denmark v. Polytex | 正确 | facts 来自 abstract 可用，issues 空 | 保留 + 标记 |
| CISG-6425 | Fotmer v. Tilray | 存疑 | 错位：facts 混入争点，issues 混入无关机构名 | 清空待重抽 |
| CISG-7194 | Shaphar v. Baiqi | 正确 | 漏抽全空，中文判决书开头有当事人与诉请 | 原文直引补录 |
| CISG-7987 | Mozzarella case | 存疑 | 原文 ■ 脱敏，仅剩编号与程序段 | 保留空 + 建议剔除 |
| CISG-8055 | American Hygienics v. TwinMed | **误判** | 错位：facts/issues 均为裁判理由与法律规则 | 改类型 + 清空待重抽 |

### 迟延交货类（10 条）

| case_id | 案名（简） | 类型判定 | facts/issues 判定 | 处理 |
|---|---|---|---|---|
| CISG-6356 | Sandhu Farm v. A&P | **误判** | 唯一 facts 是孤立交付片段 | 改类型 + 清空 |
| CISG-6362 | Alcala v. Verbruggen | **误判** | facts/issues 围绕工伤与既判力 | 改类型 + 清空待重抽 |
| CISG-6675 | Robert Weed v. Canusa | **误判** | facts 是法律规则，issues 是裁判理由 | 改类型 + 清空待重抽 |
| CISG-8185 | Multiactivos v. Eco Green | 存疑 | 有延后交货期限，但主争点为设备不符/欺诈 | 保留 + 标记 |
| CISG-8109 | Ukrainian Armor v. AC-DELCO | **漏判** | facts 含交货期限条款可用；issues 抽到 CISG 法律适用 | 改类型 + 清 issues |
| CISG-7475 | Fevisa v. MSK | **漏判** | facts 是证据规则，issues 是页眉 | 改类型 + 清空待重抽 |
| CISG-8176 | DSS v. RKW | **漏判** | facts 抽到目录标题片段 | 改类型 + 清空 |
| CISG-7536 | Weihai Lianqiao v. A Base | 正确（非迟延） | facts 是庭审证词与裁判理由 | 清空待重抽 |
| CISG-7354 | Coöperatieve v. Ceva | 正确（非主诉因） | facts 是裁判理由 | 清空待重抽 |
| CISG-7465 | Equipment for animal feed | **漏判** | facts 来自 abstract 可用，issues 空 | 改类型 + 保留 |

## 四、已落地的修改

1. **`data/processed/cases.jsonl`**：8 条类型改判；13 条 facts、9 条 issues 做清空或原文直引补录；每条 affected 记录的 `notes` 追加 `【抽检2026-12-03】` 说明；`page_ref` 同步重建。
2. **`data/review/case_audit_labels.csv`**：20 条机器可读标注（改判前后类型、facts/issues 数量变化、判定、理由、抽检人、日期）。
3. **`data/processed/snapshots/pre_audit_2026-12-03/cases.jsonl`**：抽检前原始快照，可回滚。
4. **`scripts/apply_audit.py`**：修正逻辑固化为脚本，可复现。

## 五、给 B / C 的使用建议

- **检索实验（B）**：`facts` / `issues` 现为"部分可用 + 部分空"状态，**不要把空字段当作负例**。构建查询建议直接用 `case_name` + `dispute_type` + 原文全文（`data/interim/extracted_text/` 本地文件），或对已补录/保留的字段单独做一组对照。
- **方案评测（C）**：`solutions.jsonl` 的措施核验必须逐条看原文证据，不能依赖 `facts` 自动结果。
- **两类争议样本量**：改判后全库 `late_delivery` 为 5 条（原 4 条中 3 条改出、4 条 `other` 改入）、`goods_nonconformity` 为 33 条；迟延交货样本仍偏少，实验时可把 `other` 中标记"迟延相关"的 `CISG-7354`、`CISG-7536` 纳入人工分析，但不要混入指标计算。
- **后续**：本次是抽检（20/125）。若要冻结 `snapshots/v1/` 作为实验基准，建议再抽检剩余 105 条中随机 15 条确认错误率，或接受当前"初稿数据 + 标注表"状态并在报告中如实说明数据质量限制。

## 六、诚实说明

抽检发现的问题比预期多，**这不是脚本 bug，而是法律文书自动抽取的固有难点**：判例格式不统一、事实与裁判理由混排、部分脱敏。我们在课程报告里应把这一点作为"局限与人工审核环节"的一部分来写，而不是掩盖。

## 七、失败案例与质量统计（可直接写进课程报告）

| 环节 | 统计 | 依据 |
| --- | --- | --- |
| PDF 解析 | 135 个 PDF，失败 **0** | `data/interim/parse_log.txt`：`(无失败)` |
| 去重归并 | 125 案例 → **109** 纠纷组，**13** 组存在多次裁决 | `data/metadata/dispute_groups.csv` |
| 结构校验 | **0 ERROR / 93 WARNING**（均为待人工核对项，非错误） | `data/interim/validation_report.txt` |
| 争议类型抽检 | 20 条中误判 **8** 条（3 条迟延误判、1 条货物误判、4 条 other 漏判迟延） | 本报告第二节 |
| facts/issues 质量 | 20 条中错位 **16** 条、漏抽 **3** 条、脱敏不可用 **1** 条（CISG-7987） | 本报告第三节 |
| 全库最终状态 | 125 条；facts 有 **90**、issues 有 **67**；`other` 87 / `goods_nonconformity` 33 / `late_delivery` 5 | `data/processed/cases.jsonl`，可用 `src.common.data_loader.case_stats()` 复现 |

一句话结论：**解析层没有失败案例，问题集中在“法律语义抽取”层**——类型判别和事实/争点抽取需要人工审核，不宜直接当实验真值。课程报告建议把这一节放在“数据质量与局限”部分。

## 八、C 补充案例入库核对（2026-12-08）

C 提交的 8 条案例（`data/metadata/case_additions_C.jsonl`）按 `docs/case_contribution_guide.md` 的流程由 A 核对后入库，结果如下：

| 检查项 | 结果 |
| --- | --- |
| schema 校验（13 字段、日期格式、枚举） | **8/8 通过**，0 条非法 |
| 按 `case_id` 查重 | 8 条均为新 ID，与现有 125 条无冲突 |
| 归一化案名查重 | 8 条案名均无匹配 |
| 当事方关键词模糊查重（≥3 个实词重合） | 8 条均无命中 |
| `dispute_id` 归并 | 已归一为 `DISPUTE-CISG-<编号>`；8 条分属 8 个新纠纷组，无错误归并 |
| PDF / 原文逐字核验 | **未通过**：8 条 PDF 均不在 `data/raw/pdfs/`，cisg-online 官网访问需额外验证，`facts`/`issues`/`evidence` 无法逐字回原文核对 |
| 处理方式 | 入库但在每条 `notes` 标注溯源限制，实验时按**低置信度**处理或排除 |

入库后全库：**133 条**（A 125 + C 8），纠纷组 **117**，facts **98**、issues **74**，类型 `other` 88 / `goods_nonconformity` 33 / `late_delivery` 12；结构校验 **0 ERROR / 102 WARNING**。快照 `snapshots/v2_2026-12-08/`。

**结论**：C 补充案例的格式和去重没问题，但证据链不完整——这 8 条只能作为"待核验补充数据"，不能当实验真值。若课程报告要计入这 8 条，必须注明"来源为 cisg-online 公开案例、原文未本地留存、未经逐字核验"。
