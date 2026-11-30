"""TextRank 抽取式摘要 + 章节总结。负责人：A

只抽原文句子并标注出处，不新增事实；作者观点与裁判事实分开标记。
"""


def summarize(text, ratio=0.2):
    """返回 [dict(sentence, source_loc), ...]。"""
    raise NotImplementedError("A：待实现")
