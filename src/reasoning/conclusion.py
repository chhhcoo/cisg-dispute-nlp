"""把候选裁判措施整合成一段可直接阅读的分析结论。负责人：C

设计目标：用户打开报告第一眼就看到"分析结论与建议"，而不是五张分散卡片。
做法：按争议/救济类型把措施归并、去重，用连贯句式生成一段中文结论。
结论为规则归纳，仅供参考，不构成法律意见。
"""
import re

# 救济类型 -> (识别关键词, 结论中的规范表述)
_REMEDY_TYPES = [
    ("返还货款", ["返还", "退还", "restitution", "refund", "repay"], "返还已付货款"),
    ("支付价款", ["支付价款", "支付货款", "价款", "payment of the price", "pay the price", "pay USD", "withhold payment", "obligation of pay"], "支付应付价款"),
    ("损害赔偿", ["损害赔偿", "赔偿损失", "赔偿", "damages", "compensation", "loss"], "赔偿相应损失"),
    ("减价", ["减价", "price reduction", "reduce the price", "price reduction"], "主张减价"),
    ("利息", ["利息", "interest"], "计付相应利息"),
    ("解除合同", ["解除合同", "宣告合同无效", "avoidance", "termination"], "解除合同"),
    ("律师费仲裁费", ["律师费", "仲裁费", "费用", "costs", "fees"], "承担合理费用"),
]


def _clean(text):
    text = re.sub(r"^（[一二三四五六七八九十\d]+）", "", str(text or "")).strip()
    text = re.sub(r"\s+", " ", text)
    return text


def _classify(text):
    t = str(text or "").lower()
    for name, kws, _ in _REMEDY_TYPES:
        if any(k.lower() in t for k in kws):
            return name
    return "其他"


def build_conclusion(candidates, features=None, results=None):
    """生成一段整合后的分析结论。

    Returns:
        dict: {"text": 结论段落, "bullets": 分类后的建议要点, "basis": 依据说明}
    """
    if not candidates:
        return {
            "text": "本次检索到的历史案例尚未登记可复用的已核验裁判措施，暂无法给出具体建议；"
                    "系统已列出相似案例及其命中依据，可供人工进一步查阅。",
            "bullets": [], "basis": "无可用候选措施",
        }
    if candidates[0].get("kind") == "diagnostic":
        return {
            "text": candidates[0].get("remedy_text", "暂无可给出的具体建议。"),
            "bullets": [], "basis": "候选措施库未覆盖当前案例",
        }

    grouped = {}
    for c in candidates:
        name = _classify(c.get("remedy_text", ""))
        grouped.setdefault(name, []).append(c)

    # 结论段落：用规范表述串成一句话，细节放到 bullets 里
    phrases = [phrase for name, _, phrase in _REMEDY_TYPES if name in grouped]
    bullets = []
    for name, kws, phrase in _REMEDY_TYPES:
        if name not in grouped:
            continue
        texts = list(dict.fromkeys(_clean(x.get("remedy_text", "")) for x in grouped[name]))
        bullets.append({"type": name, "phrase": phrase, "texts": texts})

    n_case = len(results) if results else 0
    n_plan = len(candidates)
    if phrases:
        core = "、".join(phrases[:5])
        body = (
            f"综合 {n_case} 个相似历史案例的可核验裁判措施，"
            f"本案处理可重点考虑{core}。"
        )
    else:
        body = f"综合 {n_case} 个相似历史案例的裁判措施，可参考既往裁决思路。"

    first = bullets[0]["texts"][0].rstrip("。.；;") if bullets else ""
    if first:
        body += f"其中，主要可参考的做法是：{first}。"
    if len(bullets) > 1:
        others = "、".join(b["phrase"] for b in bullets[1:])
        body += f"此外还可结合案情考虑{others}。"

    text = (
        body
        + f"以上共归纳 {n_plan} 项候选措施，均来源于已登记的历史案例。"
        "本结论由系统自动归纳，仅供辅助参考，不构成法律意见；"
        "具体适用须结合本案证据由专业人员复核。"
    )
    basis = (
        f"基于 {n_case} 个相似案例、{n_plan} 项已核验措施自动归纳；"
        "按返还/赔偿/减价/解除等救济类型归并去重。"
    )
    return {"text": text, "bullets": bullets, "basis": basis}
