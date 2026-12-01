# 建仓与三人协作流程（A 维护）

## 1. GitHub 建仓填写项（截图对应）

| 项 | 填写 |
| --- | --- |
| Owner | `chhhcoo`（你的账号，三个 h） |
| Repository name | `cisg-dispute-nlp`（截图显示可用） |
| Description | 见下方“仓库简介” |
| Visibility | Private（私有，避免公开传播案例数据与未定稿代码） |
| Add README | **关闭**（本地已写好 README.md，避免冲突） |
| Add .gitignore | **关闭**（本地已按数据合规定制） |
| Add license | No license（课程作业，未指定开源许可） |

然后点 **Create repository**，得到仓库地址（下称 `<URL>`，本项目实际为 `https://github.com/chhhcoo/cisg-dispute-nlp.git`）。

## 2. 仓库简介（Description 文案，直接复制）

**中文版：**
面向国际贸易纠纷的 NLP 课程项目：基于 CISG 案例库，提供专业文档摘要与英文案情检索双入口，采用 BM25 基线、词向量语义查询扩展与案例推理（CBR）生成附来源的候选方案。中文界面，第 14 天交付可交互演示。

**英文版（备选）：**
An NLP course project on international trade disputes: a CISG case base with dual entry points for document summarization and case retrieval, using BM25, semantic query expansion, and case-based reasoning to produce source-grounded candidate solutions.

## 3. A 首次推送脚手架

```bash
cd <本地脚手架目录>/cisg-dispute-nlp
git init -b main
git add -A
git commit -m "chore: 初始化项目脚手架、接口契约与协作文档"
git remote add origin <URL>
git push -u origin main
```

## 4. 建三个分支（每人一条，从 main 切出）

```bash
git branch role-a-data-doc      # A：环境 / 数据 / 文档分析
git branch role-b-retrieval     # B：案情提取 / 检索 / 评测
git branch role-c-cbr-web       # C：CBR / 网页 / 联调
git push origin role-a-data-doc role-b-retrieval role-c-cbr-web
```

也可在网页 Code → main 分支下拉框输入分支名创建，重复三次。
约定：`main` 只放可运行版本，任何人不得直接 push 到 main；各自在本人分支开发，用 Pull Request 合并（模板见 `.github/pull_request_template.md`），A 负责 review。

## 5. 邀请两位组员

GitHub 仓库页面 → **Settings** → 左侧 **Collaborators** → **Add people** → 输入 B、C 的 GitHub 用户名或邮箱 → 邀请。权限选 **Write**（可推送分支、可建 PR）。
Accept 后他们会收到邮件，点接受即可。若 B/C 没有 GitHub 账号，先让其注册。

## 6. 组员上手（发给 B、C）

```bash
git clone <URL>
cd cisg-dispute-nlp
git switch role-b-retrieval       # B 用自己分支；C 换成 role-c-cbr-web
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

第 1 天按 `docs/schema.md` 与 `docs/api_contract.md` 用固定样例各自验证接口，每天提交到本人分支；第 7 天冻结字段并联调，第 14 天现场复现。
