"""显示候选前，检查新案与每一项原案措施的争点。只判断是否值得参照。"""

from src.extraction.terms import topics

# 依据本版措施原文及适用条件编写。独立于案例索引，不用裁判结果参与案例排名。
_FOCUS = {
    "6675-R1": "不方便法院 法院选择条款 管辖权条款 管辖权 驳回起诉申请",
    "7354-R1": "未交货 数量不符 部分交货 履行障碍 不可抗力",
    "7354-R2": "损害赔偿 经济损失 利润损失",
    "7408-R1": "解除合同 转售 许可要求 返还货款",
    "7408-R2": "返还货款 返还预付款 利息 迟延利息",
    "7408-R3": "律师费",
    "7408-R4": "仲裁费 仲裁费争议",
    "4973-R1": "迟延交货 交货期限 解除合同 根本违约",
    "4973-R2": "货物不符 质量瑕疵 不符通知 通知期限 扣留付款 拒付货款 减价 质量检验",
    "4973-R3": "拒付货款 未付款 扣留付款 请求支付价款 迟延付款 分期付款",
    "4973-R4": "解除合同 拒付货款 请求支付价款",
    "6264-R1": "仲裁条款 仲裁协议 不完整仲裁条款 强制仲裁申请",
    "6264-R2": "驳回起诉申请 欺诈诱导 侵占",
}


def select_for_review(candidates, text):
    """按措施筛选。新入库的措施没有主题标记时，依据其原文、条件与证据取词。"""
    query = list(dict.fromkeys(topics(text)))
    selected = []
    for item in candidates:
        key = item["source_remedy_id"].removeprefix("CISG-")
        if key in _FOCUS:
            focus = set(_FOCUS[key].split())
        else:
            from src.extraction.terms import CATEGORY

            content = " ".join(item.get(k) or "" for k in ("remedy_text", "condition", "evidence"))
            focus = {
                t
                for t in topics(content)
                if CATEGORY.get(t) in {"争议", "救济"} and t not in {"分批交货", "通知", "合理期限"}
            }
        hits = [word for word in query if word in focus]
        if hits:
            selected.append({**item, "review_topics": hits})
    return selected
