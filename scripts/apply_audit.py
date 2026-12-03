# -*- coding: utf-8 -*-
"""应用 2026-12-03 人工抽检结论到 cases.jsonl，并写出机器可读标注表。

抽检范围：货物不符合同 10 条 + 迟延交货 10 条。
原则：
  1. 争议类型误判 —— 有原文明确依据才改，模糊项只加标记。
  2. facts/issues —— 抽到裁判理由、格式条款、页眉、法律规则的，清空并标记待人工重抽（宁缺勿假）。
  3. 原文开头有清晰事实却被漏抽的，用原文直引补录，不改写、不臆造。
  4. 全部结论写入 data/review/case_audit_labels.csv，可追溯。

运行：python scripts/apply_audit.py
维护：A（角色 A）
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "data/processed/cases.jsonl"
LABELS = ROOT / "data/review/case_audit_labels.csv"
AUDIT_DATE = "2026-12-03"

# 每个键为 case_id；值为本条抽检结论与处理动作。
# type: None=不改；字符串=改为该类型
# facts/issues: None=保留；"clear"=清空；list=用原文直引替换
# flag: 追加到 notes 的说明
AUDIT = {
    # ===== 货物不符合同类（goods_nonconformity）10 条 =====
    "CISG-6682": {
        "type": None, "facts": "clear", "issues": "clear",
        "verdict": "类型正确；抽取错位",
        "reason": "facts 抽到格式条款（acknowledges that it has read and accepted Buyer's terms）；issues 反而是交付事实句（Alessio pipe delivered to Port of Corpus Christi）。",
        "flag": "抽检判定抽取错位，facts/issues 已清空待人工重抽",
    },
    "CISG-6264": {
        "type": None, "facts": None, "issues": None,
        "verdict": "类型存疑；facts 部分可用",
        "reason": "本案裁判焦点是 motion to compel arbitration（仲裁管辖），货物不符仅为背景事实；facts 抽到手套交付与押金事实，可用。",
        "flag": "类型存疑：本案争点为仲裁管辖，货物不符为背景事实",
    },
    "CISG-6392": {
        "type": None,
        "facts": [
            "Mingtel, a Texas-based company, ordered two batches of computer tablets from Shenzen Synergy Digital, a Chinese company, hoping to resell them through the Home Shopping Network («HSN»). The first batch bombed on HSN, with customers complaining about slow speeds and flawed screens. Mingtel then rejected the second batch out of hand.",
            "In the summer of 2017, Mingtel contracted with HSN to sell 60,000-70,000 tablets on HSN’s website. Mingtel sent two purchase orders to Synergy on August 28, 2017: Order MT0559 («Order 59») and Order MT0560 («Order 60»). Order 59 was for 10,000 Model G1058S tablets – a 32GB model. Each tablet cost $76.32 for a total of $763,200. Order 60 was for 10,000 Model G1058A tablets – an otherwise identical 16GB model. Each tablet cost $73.03 for a total of $730,300.",
        ],
        "issues": [
            "Synergy sued for breach of contract; Mingtel countersued, alleging Synergy provided nonconforming goods. The district court sided with Synergy. We affirm.",
        ],
        "verdict": "类型正确；漏抽已补录",
        "reason": "原文第 1 页开头即有完整事实摘要，因无 FACTUAL BACKGROUND 标题被抽成全空；已按原文直引补录 facts/issues。",
        "flag": "抽检补录：原文第 1 页开头段直引，未改写",
    },
    "CISG-6971": {
        "type": None,
        "facts": [
            "Dickinson Frozen Foods, Inc. purchased an industrial-grade freezer from FPS Food Process Solutions Corporation. Dickinson also contracted with Kemper Northwest, Inc. to design and install a refrigeration system to power the freezer.",
            "The freezer from FPS was supposed to produce 8,000 pounds of frozen diced and shredded potatoes an hour but failed to perform as expected – it froze only 4,000 pounds an hour. And it only worked for six hours at a time before it stopped working due to excessive ice and frost buildup.",
        ],
        "issues": None,
        "verdict": "类型正确；facts 漏抽已补录，issues 待人工",
        "reason": "原文第 1 页开头有清晰事实（冷藏设备性能不达标），被抽成全空；已直引补录 facts，争点仍需从裁判理由段人工提取。",
        "flag": "抽检补录 facts（原文第 1 页直引）；issues 待人工提取",
    },
    "CISG-7202": {
        "type": None, "facts": None, "issues": None,
        "verdict": "类型正确；部分可用",
        "reason": "与 CISG-6971 为同一纠纷的不同裁决阶段；issues 抽到的是双方诉讼请求与反诉，可作为争点；facts 为空。",
        "flag": "抽检：facts 为空，issues 为诉讼请求（可作争点）",
    },
    "CISG-6331": {
        "type": None, "facts": None, "issues": None,
        "verdict": "类型正确；facts 可用，issues 待人工",
        "reason": "CISG-online abstract 案例，facts 抽到烟囱 GPR 衬里开裂等事实，可用；issues 为空。",
        "flag": "抽检：facts 来自 abstract，issues 待人工提取",
    },
    "CISG-6425": {
        "type": None, "facts": "clear", "issues": "clear",
        "verdict": "类型存疑；抽取错位",
        "reason": "争议为 RMPA 付款与 cannabis 质量混合；facts 混入争点句（whether the quality of the product delivered met...），issues 混入无关内容（Alberta Motor Association）与条款列表。",
        "flag": "类型存疑（付款+质量混合）；抽检判定抽取错位，已清空待人工重抽",
    },
    "CISG-7194": {
        "type": None,
        "facts": [
            "夏发集团公司（ShaphargroupLLC,以下简称夏发公司）与被告佰启控股（中国）有限公司（以下简称佰启公司）国际货物买卖合同纠纷一案，本院于2022年4月18日立案。",
            "夏发公司向法院起诉，未声明双方有仲裁协议，故本案应由法院主管。",
        ],
        "issues": [
            "夏发公司向本院提出诉讼请求，请求法院判令：1.佰启公司返还夏发公司向其支付的、针对第1个集装箱货物的货款315000美元，以及以315000美元为基数，从2021年5月20日起算至实际支付…",
        ],
        "verdict": "类型正确；漏抽已补录",
        "reason": "中文判决书，案由明确为国际货物买卖合同纠纷，原文开头有当事人与诉讼请求，被抽成全空；已直引补录并保留简繁原貌。",
        "flag": "抽检补录：中文判决书原文开头段直引",
    },
    "CISG-7987": {
        "type": None, "facts": None, "issues": None,
        "verdict": "类型存疑；原文脱敏严重，不可用",
        "reason": "荷兰仲裁裁决，当事方与关键事实被 ■ 脱敏，原文仅剩编号 1.1–1.7 与程序段，无法可靠提取事实；全空属合理。",
        "flag": "抽检：原文脱敏严重，类型与事实均不可可靠判定，建议实验剔除",
    },
    "CISG-8055": {
        "type": "other",
        "facts": "clear", "issues": "clear",
        "verdict": "类型误判（已改）；抽取错位",
        "reason": "实际争点为 motion to dismiss 与诉讼时效（California 4 年），非货物不符；facts 抽到裁判理由（facts separate and apart from those alleged），issues 抽到法律规则（statute of limitations）。",
        "flag": "抽检改判：goods_nonconformity→other（诉讼程序/时效）；抽取错位已清空待人工重抽",
    },
    # ===== 迟延交货类（late_delivery）10 条 =====
    "CISG-6356": {
        "type": "other",
        "facts": "clear", "issues": None,
        "verdict": "类型误判（已改）",
        "reason": "实际争点为 personal jurisdiction 与 forum non conveniens（管辖权），与交货迟延无关；唯一 facts 句是蓝莓送达加拿大加工厂的孤立片段。",
        "flag": "抽检改判：late_delivery→other（管辖权争点）；facts 已清空",
    },
    "CISG-6362": {
        "type": "other",
        "facts": "clear", "issues": "clear",
        "verdict": "类型误判（已改）；抽取错位",
        "reason": "实际争点为工伤赔偿与 statutory co-employee（法定共同雇员），非交货迟延；facts/issues 均围绕伤残与既判力。",
        "flag": "抽检改判：late_delivery→other（工伤/共同雇员）；抽取错位已清空待人工重抽",
    },
    "CISG-6675": {
        "type": "other",
        "facts": "clear", "issues": "clear",
        "verdict": "类型误判（已改）；抽取错位",
        "reason": "实际争点为 forum-selection clause 与 venue（法院选择条款/审判地）；facts 抽到法律规则（A court ordinarily assumes...），issues 抽到裁判理由。",
        "flag": "抽检改判：late_delivery→other（管辖条款）；抽取错位已清空待人工重抽",
    },
    "CISG-8185": {
        "type": None, "facts": None, "issues": None,
        "verdict": "类型存疑；部分可用",
        "reason": "确有约定延后交货期限（September 30, 2015），但主争点为设备不符、欺诈与惩罚性赔偿；facts/issues 与设备争议相关，可保留但需标注。",
        "flag": "类型存疑：主争点为设备不符/欺诈，交货迟延仅为背景",
    },
    "CISG-8109": {
        "type": "late_delivery",
        "facts": None, "issues": "clear",
        "verdict": "类型漏判（已改）；issues 错位",
        "reason": "仲裁庭明确计算 delay in shipment 每周罚款并认定 delivery deadline（until 10 September 2023），属真正交货迟延案；facts 含交货期限条款可用，issues 抽到 CISG 法律适用规则。",
        "flag": "抽检改判：other→late_delivery（明确交货迟延罚款）；issues 已清空待人工重抽",
    },
    "CISG-7475": {
        "type": "late_delivery",
        "facts": "clear", "issues": "clear",
        "verdict": "类型漏判（已改）；抽取错位",
        "reason": "仲裁请求含 loss of profit caused by the delay in the delivery and installation，并有专节讨论其诉讼时效，属交货迟延案；facts 抽到证据规则，issues 抽到页眉（Document 14-2 Filed...）。",
        "flag": "抽检改判：other→late_delivery（交货/安装迟延索赔）；抽取错位已清空待人工重抽",
    },
    "CISG-8176": {
        "type": "late_delivery",
        "facts": "clear", "issues": None,
        "verdict": "类型漏判（已改）；facts 错位",
        "reason": "仲裁庭认定 failure to carry out the technical inspection and resulting delay in delivering the Goods 构成根本违约并产生解除权，属交货迟延案；facts 抽到目录标题片段。",
        "flag": "抽检改判：other→late_delivery（检验迟延致交货迟延/解除）；facts 已清空待人工重抽",
    },
    "CISG-7536": {
        "type": None, "facts": "clear", "issues": None,
        "verdict": "类型判定正确（非迟延）；facts 错位",
        "reason": "主争点为 420 万美元未付货款，迟延交货仅见于 debit note 的 chargeback；facts 抽到庭审证词与裁判理由（The Court cannot conclude...）。",
        "flag": "抽检：确认非交货迟延案；facts 已清空待人工重抽",
    },
    "CISG-7354": {
        "type": None, "facts": "clear", "issues": None,
        "verdict": "类型判定正确（非核心诉因）；facts 错位",
        "reason": "确有 late delivery of 397,750 / 732,000 doses，但属损害赔偿计算要素而非核心诉因；facts 抽到裁判理由（Ceva is correct in invoking...）。",
        "flag": "抽检：迟延交货仅为损失计算要素；facts 已清空待人工重抽",
    },
    "CISG-7465": {
        "type": "late_delivery",
        "facts": None, "issues": None,
        "verdict": "类型漏判（已改）；facts 可用",
        "reason": "摘要明确 due to delays in delivery...buyer requested the termination of the contract，属真正交货迟延案；facts 来自 abstract，可用；issues 为空。",
        "flag": "抽检改判：other→late_delivery（交货迟延致解除）；facts 来自 abstract，issues 待人工",
    },
}


def page_ref_for(facts, issues, old_ref, backfilled_facts=False, backfilled_issues=False):
    """按保留下来的字段重建 page_ref，避免清空后仍留页码。

    仅对"原文直引补录"的字段标 p1（引文均取自第 1 页开头段）；
    "保留但原本页码为空"的字段继续留空，不臆造页码。
    """
    parts = []
    if facts:
        if "facts:" in old_ref:
            parts.append("facts:" + old_ref.split("facts:")[1].split(";")[0])
        elif backfilled_facts:
            parts.append("facts:p1")
    if issues:
        if "issues:" in old_ref:
            parts.append("issues:" + old_ref.split("issues:")[1].split(";")[0])
        elif backfilled_issues:
            parts.append("issues:p1")
    return ";".join(parts)


def main():
    rows = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()]
    index = {r["case_id"]: r for r in rows}
    labels = []

    for case_id, decision in AUDIT.items():
        if case_id not in index:
            raise SystemExit("抽检 case_id 不在 cases.jsonl 中：%s" % case_id)
        r = index[case_id]
        before_type = r["dispute_type"]
        before_f = len(r["facts"])
        before_i = len(r["issues"])

        if decision["type"]:
            r["dispute_type"] = decision["type"]

        if decision["facts"] == "clear":
            r["facts"] = []
        elif isinstance(decision["facts"], list):
            r["facts"] = decision["facts"]

        if decision["issues"] == "clear":
            r["issues"] = []
        elif isinstance(decision["issues"], list):
            r["issues"] = decision["issues"]

        r["page_ref"] = page_ref_for(
            r["facts"], r["issues"], r.get("page_ref", ""),
            backfilled_facts=isinstance(decision["facts"], list),
            backfilled_issues=isinstance(decision["issues"], list),
        )
        note_flag = "【抽检%s】%s" % (AUDIT_DATE, decision["flag"])
        if note_flag not in r.get("notes", ""):
            r["notes"] = (r.get("notes", "") + "；" + note_flag).strip("；")

        labels.append({
            "case_id": case_id,
            "sample_group": ("goods_nonconformity" if before_type == "goods_nonconformity" else "late_delivery"),
            "type_before": before_type,
            "type_after": r["dispute_type"],
            "facts_before": before_f,
            "facts_after": len(r["facts"]),
            "issues_before": before_i,
            "issues_after": len(r["issues"]),
            "verdict": decision["verdict"],
            "reason": decision["reason"],
            "auditor": "A（人工抽检）",
            "audit_date": AUDIT_DATE,
        })

    CASES.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )
    with LABELS.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(labels[0].keys()))
        writer.writeheader()
        writer.writerows(labels)

    print("抽检结论已应用：%d 条；标注表 %s" % (len(labels), LABELS.relative_to(ROOT)))
    print("类型改判：%d 条；facts 清空/补录：%d 条；issues 清空/补录：%d 条" % (
        sum(1 for x in labels if x["type_before"] != x["type_after"]),
        sum(1 for x in labels if x["facts_before"] != x["facts_after"]),
        sum(1 for x in labels if x["issues_before"] != x["issues_after"]),
    ))


if __name__ == "__main__":
    main()
