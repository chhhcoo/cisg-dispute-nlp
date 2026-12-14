"""从中英文原文提取同一套主题。词典是检索桥梁，不用替换后的文本冒充译文。"""

import re
from collections import Counter, defaultdict
from functools import lru_cache
from math import log, sqrt

from .domain_dictionary import TERMS

# 第一列为中文显示名，其余为中英文表达。同义表达合并，易混淆的救济方式分开。
_GROUPS = {
    "争议": """
卖方责任|liability of the seller|seller's liability
未交货|refused to deliver|refuses to deliver|refusal to deliver|未按约交货|拒绝交货|拒绝交付|一直没有交付|没有交货|不交付货物|拒不交货|拒绝发货|尚未交货|未能发货|迟迟没有发货|迟迟不发货|一直未发货|不交货|未履行交付义务|never delivered|has not delivered|did not supply|not delivered|was not delivered|未能交货|未交付|未发货|未履行交货义务|未能交付|failure to deliver|failed to deliver|non-delivery|did not deliver|failed to supply|failure to supply
未付款|failed to fully pay|failed to pay in full|未付清价款|未付清尾款|未支付价款|没有支付货款|未付货款|未支付尾款|拖欠尾款|未结清货款|未付清货款|未支付余款|拖欠价款|has not paid|had not paid|did not make payment|未支付货款|未付清|non-payment|nonpayment|failed to pay|failure to pay|did not pay|unpaid|outstanding amount
数量不符|not been delivered in the specified quantities|没有按约定数量交货|数量与约定不符|数量不足|短交|短缺|交货不足|shortfall|shortage|insufficient quantity
条款并入|条款纳入|incorporated into the parties’ contract|incorporated into the contract|incorporation by reference
仲裁申请|request for arbitration|申请仲裁
合同履行|履行合同|履行义务|performed its obligations|discharged its obligations|performance of the contract
信息披露|披露义务|disclose material information|disclosure of information
准据法|适用法|法律适用|适用法律|governing law|applicable law|choice of law|law governing|cisg governs
合同成立|whether there was a contract|whether a contract was formed|合同是否成立|合同的成立|成立合同|formation of contract|contract formation|formation of the contract
签约权限|authority to sign|authority to make|签订合同的权限
驳回起诉申请|motions to dismiss|motion to dismiss
缺席判决|default judgment|judgment by default
仲裁程序|arbitral proceedings|arbitration proceedings|仲裁庭|arbitral tribunal
无法正常使用|无法正常运行|无法使用|不能正常使用|机器无法运转|inoperable|unusable|not operational
机器故障|设备故障|机械故障|故障|malfunction|malfunctioning
合同效力|validity of the contract|contract was valid|合同有效|无效合同
迟延交货|延误交付|交货晚了|迟交货物|交货超期|发货延迟|发货迟延|迟延发货|逾期送达|逾期交付|未能如期交付|没有按时交货|没有按时交付|未能按时交货|未按时发货|未如期交货|逾期未交货|未如期交付|did not deliver on time|failed to deliver on time|late supply|delays in delivery|delays in shipment|delivery was delayed|deliveries were late|迟延交付|交付迟延|交货迟延|延迟交货|延期交货|逾期交货|延迟交付|交货延误|交货延迟|交货延期|延迟发货|延期交付|未按时交货|未按期交付|未按时交付|未按期交货|逾期发货|late delivery|late deliveries|delayed delivery|delay in delivery|delay in shipment|delivery delay|delivered late|delivered later|late shipment|delayed shipment|delivery was late|delay in delivering|failure to deliver on time
迟延付款|逾期支付货款|迟付货款|逾期支付价款|迟延支付货款|逾期未付款|逾期未付|逾期支付尾款|payment delay|delay in payment|逾期付款|逾期支付|拖欠货款|欠付货款|payment overdue|late payment|overdue payment|unpaid invoices|outstanding balance
拒付货款|拒绝支付尾款|拒付尾款|拒付价款|拒绝支付价款|拒不支付货款|拒不付款|拒绝支付货款|拒付余款|拒绝给付货款|refused payment|refuses to pay|拒付|拒绝支付|拒绝付款|refused to pay|refusal to pay|refusing payment
质量瑕疵|质量不达标|质量有问题|质量出现问题|存在质量问题|质量不符合要求|品质不良|品质问题|残次品|poor quality|quality issues|quality problems|defective products|质量缺陷|质量不合格|质量问题|存在瑕疵|存在缺陷|产品缺陷|质量不符|货物瑕疵|瑕疵|缺陷|质量存在问题|质量存在严重问题|有质量问题|不合格|defects|defect|defective goods|defective|faulty|deficient quality|quality defects|manufacturing defect
货物不符|规格不一致|与合同约定不符|与约定不一致|不符合约定标准|不符合质量标准|货物不符合约定|wrong goods|did not comply with the contract|non conformity|non conforming goods|不符合同约定|不符合约定|货物不符合合同|不符合合同约定|与合同不符|不符合合同|与约定不符|货不对板|不符合同|不符点|non-conforming goods|nonconforming goods|lack of conformity|non-conformity|nonconformity|non-conforming|nonconforming|did not conform|not conform|not in conformity|does not conform
未通知|没有发出通知|未作通知|no notification|没有通知|未发出通知|未告知|did not notify|failed to notify|no notice|failure to notify
迟延通知|未及时通知|未能及时通知|逾期通知|未在合理期限内通知|未及时告知|notice was late|failed to notify in time|通知过迟|迟延异议|late notice|late complaints|notification too late
仲裁条款|arbitration clause
仲裁费争议|仲裁费用分担
包装不当|包装不合格|包装破损|improper packaging|inadequate packaging
出口禁令|禁止出口|export ban|export prohibition
欺诈或错误撤销|因欺诈和/或错误撤销|annulment due to fraud and/or error
交货期限|交货期|交付期限|交付日期|交货日期|delivery deadline|delivery deadlines|delivery date|contracted delivery date|delivery period|time of delivery
分批交货|分批交付|分批发货|分批装运|分期交付|分批履行|instalment contract|installment contract|successive deliveries|several shipments|multiple shipments|in instalments|in installments
部分交货|部分交付|partial delivery|partial shipment|partial deliveries
拒绝收货|拒收|rejected the goods|refused to take delivery|refusal to accept
货物损坏|货损|损坏|受损|破损|damaged goods|damage to the goods|damaged
质量标准|质量要求|质量约定|quality standards|quality requirements|quality control requirements
质量检验|检验货物|验货|质检|检验|检视|inspection|inspected|examined|examination|inspect|examine
检验报告|检测报告|inspection report|assay report|test report
不符通知|瑕疵通知|质量异议|异议通知|notice of non-conformity|notice of nonconformity|notice of defects|notice of the lack of conformity|notice of lack of conformity
通知期限|异议期限|通知期间|notice period|period of notice
合理期限|合理期间|合理时间|reasonable time|reasonable period
通知|告知|发出通知|notice|notification|notified|notify|notifies
根本违约|根本性违约|根本违反合同|fundamental breach|fundamental breach of contract
违反合同|合同违约|违约|breach|breach of contract|breached
扣留付款|暂扣货款|暂扣价款|扣留货款|withhold payment|withheld payment|withholding payment
不可抗力|force majeure
风险转移|转移风险|passing of risk|transfer of risk
出口许可|出口许可证|export license|export licence|export permit
仲裁协议|arbitration agreement|agreement to arbitrate
违约责任|liability for breach|contractual liability
管辖权|jurisdiction
诉讼时效|时效抗辩|limitation period|statute of limitations
举证责任|burden of proof
不当得利|unjust enrichment
""",
    "救济": """
解除合同|解除购销合同|解除本合同|解除销售合同|终止买卖合同|取消合同|解除双方合同|解约|termination of contract|declare the contract avoided|avoidance of sales contract|rescinded the contract|合同解除|解除买卖合同|终止合同|宣告合同无效|解除权|avoidance of contract|avoidance of the contract|avoid the contract|terminate the contract|termination of the contract|contract avoided|declared the contract avoided|avoidance|termination|terminated|rescission|cancel the contract
返还预付款|预付款返还|返还已付预付款|退还全部预付款|退还预付价款|退还预付金|退还预付款项|返还预付金|退预付款|refund of advance payment|refund of the advance payment|return the prepayment|退还预付款|返还预付货款|退还预付货款|退回预付款|return of the advance|return of the prepayment|return of part of the prepayment|repayment of the advance|refund of the prepayment
返还货款|退还已付货款|返还已付货款|退回价款|退回已付款项|退回货款|返还已付款|返还价金|退回款项|退回全部货款|返还全部货款|退还全部货款|reimbursement of the purchase price|退还货款|退还价款|返还价款|退款|退钱|refund|refunded|refunds|return of the purchase price
退货|退回货物|退回商品|return of goods|return the goods|return of the goods
更换货物|重新交货|更换产品|替换产品|要求换货|replacement goods|replacement of the goods|替代交付|替换货物|交付替代物|更换|换货|replacement|substitute goods|replace|replaced
损害赔偿|赔付损失|赔偿金|赔偿全部损失|赔付|赔偿实际损失|recovery of damages|award of damages|赔偿损失|赔偿经济损失|经济赔偿|索赔|损失赔偿|赔偿|damages|compensation|compensate|compensated|indemnification
约定赔偿金|liquidated damages
请求支付价款|要求支付货款|要求支付价款
减价|降低价款|降价|减少价款|price reduction|reduction of the price|reduce the price
修理|维修|修复|修补|repair|repairs|repaired
继续履行|实际履行|specific performance
利润损失|预期利润|可得利益损失|lost profit|lost profits|loss of profits|loss of profit
经济损失|economic loss|economic losses
违约金|逾期罚款|penalty|penalties|penalty charge
利息|interest|interests
律师费|attorney fees|attorney's fees|attorneys' fees|legal fees
仲裁费|arbitration fees|arbitration costs
减损义务|减轻损失|mitigation|mitigate|duty to mitigate
""",
    "交易": """
设备|机器|机械|工业设备|生产线|生产设备|machinery and equipment|机器设备|机械设备|equipment|machinery|machine|machines
水貂疫苗|distemink|biocom-p|mink vaccines
集装箱|货柜|shipping containers|shipping container|containers|container
合同总价|合同总金额|合同总额|total value of the contract|total contract value|the contract set the total value
供货安排|delivery schedule|delivery before|to be delivered in|scheduled delivery
发票|invoices|invoice
合同磋商|合同谈判|合同事项进行紧密沟通|contract negotiations
部分付款|partial payment|partial payments|部分货款
尾款|余款|剩余价款|balance of the price|final instalment|final installment|outstanding balance of the price
纺织品|纺织面料|textile|textiles
玻璃纤维增强聚酯|glass-reinforced polyester|gpr lining
仓储费用|仓储费|storage costs|storage charges
废水处理|wastewater treatment
通风空调系统|hvac
支付价款|支付货款|货款支付|支付合同价款|pay the price|payment of the price|pay for the goods|payment for the goods|purchase price
货款|价款|payment|payments|paid
预付款|预付货款|预付|advance payment|advance|prepayment|prepaid|down payment
分期付款|installment payments|payment in instalments
保证金|deposit|deposits
定金|earnest money
信用证|letter of credit|documentary credit
销售合同|买卖合同|货物买卖合同|合同买卖|sales contract|contract of sale|sale agreement|sale of goods contract
样品|sample|samples
工业冷冻机|冷冻机|冷冻设备|freezer|industrial-grade freezer
化学品|化学物质|化工原料|化学原料|chemical substances|chemicals|chemical substance
粒度|粒径|grain size|granulometry
化学成分|成分|chemical composition|composition
电池|batteries|battery
玉米|corn|maize
葡萄汁|concentrated grape must|grape must
手套|gloves|glove
口罩机|mask machine
口罩|face masks|masks|mask
平板电脑|computer tablets|tablets
木材|lumber|timber
宝石|stones|jewelry|gemstones
钢材|steel
铝板|aluminum sheets
疫苗|vaccines|vaccine
化肥|肥料|fertilizer
服装|apparel|garments|clothing
番茄制品|tomato-related goods
洗手液|hand sanitizer
装运|shipment|shipments|shipping|shipped
交付|交货|deliver|delivers|delivered|delivery|deliveries
""",
    "主体": """
买方|买家|购买方|买受人|采购方|buyer|buyers|purchaser
卖方|卖家|销售方|出卖人|seller|sellers|vendor
申请人|claimant|claimants|petitioner
被申请人|respondent|respondents
原告|plaintiff|plaintiffs
被告|defendant|defendants
""",
    "背景": """
合同|合约|contract|contracts|agreement|agreements
货物|商品|产品|goods|products
公约|CISG|联合国国际货物销售合同公约|国际货物销售合同公约|united nations convention on contracts for the international sale of goods
""",
}
WEAK = {
    "买方",
    "卖方",
    "申请人",
    "被申请人",
    "原告",
    "被告",
    "合同",
    "货物",
    "公约",
    "交付",
    "装运",
    "货款",
    "违反合同",
    "销售合同",
}
ALIASES, CATEGORY = {}, {}
for group, block in _GROUPS.items():
    for row in block.strip().splitlines():
        label, *aliases = row.split("|")
        CATEGORY[label] = group
        for word in (label, *aliases):
            ALIASES[word.lower()] = label
for row in TERMS:
    left, right = row.split(" | ", 1)
    if "和/或" in right:
        continue
    label = ALIASES.get(left.lower(), ALIASES.get(right.split("/")[0], right.split("/")[0]))
    CATEGORY.setdefault(label, "交易")
    for alias in left.split(" / ") + right.split("/"):
        ALIASES.setdefault(alias.strip().lower(), label)
for group, labels in {
    "争议": "法院选择条款 管辖权条款 合同责任限制 不完整交货 未经许可转售 非法终止 预期违约 商标侵权 不可抗力条款 许可要求 中止付款 扣留交货 不完整仲裁条款 不方便法院 格式条款冲突 欺诈诱导 侵占 域外适用 正式通知 未减轻其损失 强制仲裁申请 驳回起诉申请 商标侵权请求",
    "救济": "法定利息 迟延利息 约定赔偿金 返还 催收费用 佣金损失 商誉补偿 无效运输费用 饲养费用 请求支付价款",
    "主体": "批发商 代理人 催收机构 独立检验人 经销商 进口商 荷兰水貂养殖者伞形组织 跨国动物保健公司 买方运输商",
}.items():
    for label in labels.split():
        CATEGORY[label] = group
WEAK.update(label for label, group in CATEGORY.items() if group == "主体")
WEAK.update({"IDT不履行", "预定交接给买方运输商", "其不可控制的障碍", "交易过程"})


# 英文只在单词边界尝试匹配，按首字母分组以减少长文档的正则回溯。
def _by_initial(words):
    groups = defaultdict(list)
    for word in sorted(words, key=lambda w: (-len(w), w)):
        groups[word[0]].append(re.escape(word[1:]).replace(r"\ ", r"\s+"))
    return "|".join(re.escape(c) + "(?:" + "|".join(tails) + ")" for c, tails in groups.items())


_CN = r"[一二三四五六七八九十百\d]+"
_ART = rf"(?<![a-z])(?:articles?|art\.?|cisg(?:\s+art\.?)?)\s*\d{{1,3}}(?:\(\d+\))?(?:\([a-z]\))?(?!\d)|第{_CN}条(?:第{_CN}款)?"
_EN_WORDS = _by_initial(w for w in ALIASES if w[0].isascii())
_ZH_WORDS = _by_initial(w for w in ALIASES if not w[0].isascii())
PATTERN = re.compile(
    rf"(?P<article>{_ART})|(?<![a-z])(?:{_EN_WORDS})(?![a-z])|{_ZH_WORDS}", re.I | re.ASCII
)


def mentions(text):
    """按最长匹配，保留原始字符位置。"""
    for m in PATTERN.finditer(text):
        raw = m.group()
        if m.lastgroup:
            label = re.sub(r"(?i)^(?:articles?|art\.?|cisg(?:\s+art\.?)?)\s*(\d+)", r"第\1条", raw)
            yield label, "条款", m
        else:
            label = ALIASES[re.sub(r"\s+", " ", raw.lower())]
            if label == "未通知" and re.match(
                r"(?:\s+(?:the\s+)?(?:buyer|seller|vendor|purchaser|them|him|her|us))?\s+until\b",
                text[m.end() : m.end() + 48],
                re.I,
            ):
                label = "通知"
            if label == "未付款" and re.match(r"\s+until\b", text[m.end() : m.end() + 18], re.I):
                label = "货款"
            yield label, CATEGORY[label], m


def topics(text, include_weak=False):
    return [label for label, _, _ in mentions(text) if include_weak or label not in WEAK]


def ranked_terms(text, sections=None):
    """按概念汇总同义词，采用章节平滑IDF与对数词频。保留原词，便于回查。"""
    counts, spellings, kinds = Counter(), defaultdict(Counter), {}
    for label, group, hit in mentions(text):
        counts[label] += 1
        spellings[label][hit.group()] += 1
        kinds[label] = group
    if not counts:
        return []
    docs = sections or [text]
    df = Counter()
    if not sections:
        df.update(counts.keys())
    else:
        for doc in docs:
            df.update(set(topics(doc, include_weak=True)))
    rows = []
    for key, n in counts.items():
        idf = 1 + log((len(docs) + 1) / (df.get(key, 1) + 1))
        priority = 0.36 if key in WEAK else 1.35 if kinds[key] in ("争议", "救济", "条款") else 1
        if key == "公约":
            priority = 0.85
        score = (1 + log(n)) * idf * priority
        rows.append(
            dict(
                label=key,
                group=kinds[key],
                count=n,
                score=score,
                forms=[term for term, _ in spellings[key].most_common()],
            )
        )
    norm = sqrt(sum(r["score"] ** 2 for r in rows))
    for row in rows:
        row["score"] = round(row["score"] / norm, 4)
    return sorted(rows, key=lambda r: -r["score"])


_STOP = set(
    """the and not for that this was were are being had have would could should may might
did does any but all through their these those they his her its them why what whom where when
which from into above has there then after until later whereas whether between upon with within
other than such every each before also one two three five days months hours weeks years times
said made been requested request requests requesting received claimed claims claim claimant filed
following court case issue issues facts background law parties party plaintiff defendant shall same
considered therefore about against under both found been further first last caused into without just
can then some that very given only out many xxx more second however here paper page cannot use
appellant appellee paragraphs paragraph chapter judgment decision abstract section stated order
www http https org pdf com online applicant respondent cisg after hereinafter said regards
argued argued thus per therein did delivered sent told asked arose according agreed each
also plaintiff defendants defendant said alleges alleged already still during buyer seller""".split()
)
_TRIVIAL = set(
    "双方 公司 请求 发现 要求 存在 认为 主张 涉及 关于 相关 造成 收到 进行 一批 约定 及时 严重 问题 案件 本案 本院 法院 判决 原文 情况 第三 合同 交易 协商 当事人 情形 国家 其中 因此 无法 按照 材料 人民币 货物 时间 内容 约定 货品 支持 对方 产品 行为 国际 结果 中国 规定 发生 发出 收取 公司 通知 方式 方面 原告 被告 买方 卖方 两国 造成 我们 以下 本文 通过 研究".split()
)


@lru_cache(maxsize=1)
def _segmenter():
    try:
        import jieba.posseg as pseg

        return pseg.cut
    except ImportError:
        return None


def residual_words(text):
    """只从未覆盖文本提取补充词，避免截取跨词汉字片段。"""
    rest = PATTERN.sub(" ", re.sub(r"https?://\S+|(?<![\w.+-])[\w.+-]+@[\w.-]+", " ", text))
    for w in re.findall(r"[a-z]{4,}", rest.lower()):
        if w not in _STOP:
            yield w
    if re.search(r"[\u3400-\u9fff]", rest):
        cut = _segmenter()
        if cut:
            for word, pos in cut(rest, HMM=False):
                if (
                    pos in {"n", "nz", "ns", "nt", "vn"}
                    and 2 <= len(word) <= 12
                    and word not in _TRIVIAL
                ):
                    yield word
