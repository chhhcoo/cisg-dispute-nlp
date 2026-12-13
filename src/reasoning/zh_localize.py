"""措施与展示文本的中文本地化。负责人：A

背景：措施库(solutions.jsonl)里有部分英文案例的 verified 措施是英文原文，
系统面向中文用户，输入即使是英文，报告输出也应为中文。

本模块提供两类能力：
1. localize_solutions: 把英文措施原文(remedy_text/condition)替换为人工核对的中文译文，
   同时保留英文字段(*_en)供溯源；条件判断只读 remedy_id 和 condition 是否为空，不受影响。
2. localize_display_keywords / EN2ZH: 把展示用英文关键词映射回中文领域术语，
   仅影响展示，不参与检索（检索在更早阶段已完成）。
"""
from src.extraction.domain_dictionary import TERMS

# 词典未登记但演示案情高频的英文词，仅用于展示层
_EXTRA_EN2ZH = {
    "defective": "货物瑕疵",
    "defect": "货物瑕疵",
    "conformity": "符合合同",
    "nonconformity": "不符合同",
    "goods": "货物",
    "surreply": "答辩补充意见",
}

# 9 条英文 verified 措施的精确中文译文（remedy_id -> (中文措施, 中文适用条件)）
_VERDICT_ZH = {
    "CISG-6675-R1": (
        "基于上述理由，法院驳回 Canusa Wood 以不方便法院为由提出的驳回起诉动议"
        "（不影响其再次提出），并驳回 Robert Weed 提交答辩后补充意见的申请。",
        "Robert Weed 的异议使有效管辖协议条款是否存在产生疑问，因此 Canusa Wood "
        "须证明该管辖条款确实成立。……《公约》属于联邦法律，其条款表明适用于本合同，"
        "故《公约》构成本案的合同实体法依据。",
    ),
    "CISG-7354-R1": (
        "法院认为，Ceva 部分未履行其在协议项下的义务，CFE 已充分证明其因此遭受损失。"
        "Ceva 应对 CFE 主张的部分损害赔偿承担责任，其余赔偿请求不予支持。"
        "Ceva 关于其中一份协议应予撤销的主张、以及其援引不可控制障碍（不可抗力）的抗辩"
        "均不成立；但 Ceva 援引协议中责任限制条款的主张成立。"
        "Ceva 解除两份协议的行为属违法解除。",
        "CFE 与 Ceva 之间（及其他方）签订了两份协议，约定由 Ceva 向 CFE 出售并交付貂疫苗。"
        "CFE 主张 Ceva 未履行协议义务，请求其赔偿损失。",
    ),
    "CISG-7354-R2": (
        "法院部分支持 CFE 的诉讼请求，判令 Ceva 赔偿 CFE 主张的部分损失；"
        "Ceva 作为败诉较多的一方，须承担 CFE 的诉讼费用。",
        "法院认为，Ceva 部分未履行其在协议项下的义务，CFE 已充分证明其因此遭受损失。",
    ),
    "CISG-4973-R1": (
        "因此，被告不得以该理由逃避其付款义务。",
        "被告本可为原告履行交货义务另行指定一段时间；若该迟延交货构成根本违约，"
        "被告本可据此宣告合同无效（《公约》第47条、第49条第1款b项）。"
        "但被告始终未宣告合同无效。",
    ),
    "CISG-4973-R2": (
        "但被告在任何情况下均无权拒付货款。",
        "尽管被告已遵守《维也纳公约》第38条的要求，及时（在具体情况允许的最短期间内）"
        "安排其客户检验货物，并在合理时间内发出货物不符通知，"
        "但这并不妨碍其支付已交付货物的价款。",
    ),
    "CISG-4973-R3": (
        "因此，被告提出的各项抗辩均不足以使其拒付已交付货物的价款，"
        "被告依合同负有支付该价款的义务。",
        "对10月17日起草的文本及此后双方往来函件的分析表明，"
        "由于分期付款的时间安排仍存在争议，双方最终并未达成协议。",
    ),
    "CISG-4973-R4": (
        "原告请求判令被告支付美元〔……〕（即合同已解除部分项下已交付货物的价款）"
        "的主张不予支持。",
        "原告就争议批次及后续批次宣告合同无效是正当的。……依《维也纳公约》第81条第1款，"
        "双方就相应批次免除合同项下义务；特别是被告免除支付争议且已解除批次货款的义务。",
    ),
    "CISG-6264-R1": (
        "驳回被告提出的强制仲裁动议。",
        "被告无法说明该协议的条款内容，因为相关条款以未完成的句子结尾。"
        "……由于 JXY 无法提供仲裁协议的全部实质性条款，不能强制双方将本争议提交仲裁。",
    ),
    "CISG-6264-R2": (
        "被告提出的驳回起诉动议部分获准、部分驳回。",
        "被告提出动议，请求强制仲裁本争议，并驳回 Elara 对其提出的四项诉请中的三项。",
    ),
}

# 英文术语 -> 中文（从领域词典构建，用于关键词展示，不参与检索）
EN2ZH = {}
for _entry in TERMS:
    if isinstance(_VERDICT_ZH, dict) and isinstance(_entry, str) and " | " in _entry:
        _en, _zh = _entry.split(" | ", 1)
        EN2ZH.setdefault(_en.strip().lower(), _zh.strip())
for _en, _zh in _EXTRA_EN2ZH.items():
    EN2ZH.setdefault(_en, _zh)


def is_english(text):
    """字母数多于汉字数即视为英文文本。"""
    s = str(text or "")
    n_en = sum("a" <= c.lower() <= "z" for c in s)
    n_zh = sum("\u4e00" <= c <= "\u9fff" for c in s)
    return n_en > 0 and n_en > n_zh


def localize_solutions(solutions):
    """把措施列表里的英文 remedy_text/condition 换成中文，保留英文字段供溯源。"""
    out = []
    for item in solutions or []:
        row = dict(item)
        rid = str(row.get("remedy_id", ""))
        remedy = str(row.get("remedy_text", ""))
        cond = str(row.get("condition", ""))
        zh = _VERDICT_ZH.get(rid)
        if zh:
            if is_english(remedy):
                row["remedy_text_en"] = remedy
                row["remedy_text"] = zh[0]
            if is_english(cond):
                row["condition_en"] = cond
                row["condition"] = zh[1]
        out.append(row)
    return out


def _term_to_zh(term):
    """把一个英文术语翻成中文：整词优先，其次按空格拆词，未登记返回 None。"""
    w = str(term or "").strip().lower()
    if not w:
        return None
    if w in EN2ZH:
        return EN2ZH[w]
    parts = w.split()
    if len(parts) > 1 and all(p in EN2ZH for p in parts):
        return "".join(EN2ZH[p] for p in parts)
    # 常见复数形式回退
    if w.endswith("s") and w[:-1] in EN2ZH:
        return EN2ZH[w[:-1]]
    return None


def localize_display_keywords(keywords):
    """把展示用英文关键词翻成中文术语，中文词原样保留，去重保序。"""
    out = []
    for word in keywords or []:
        w = str(word or "").strip()
        if not w:
            continue
        zh = _term_to_zh(w)
        value = zh if zh else w
        if value not in out:
            out.append(value)
    return out
