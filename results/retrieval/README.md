# B 检索结果

运行 scripts/run_retrieval.py 生成 rankings.jsonl、retrieval_labels.csv、config.json。人工填标并复核后，evaluate_retrieval.py 生成指标。smoke 目录仅为合成样例输出，dev/test 使用真实分组查询。

当前提交不含真实实验指标。错误分析需列至少 3–5 个实际失败查询。

| query_id | 配置 | 预期案例与依据 | 实际排名 | 错误原因 | 改进方向 |
| --- | --- | --- | --- | --- | --- |
| 待实验后填写 | | | | | |

上传审阅过的开发/测试结果、标注和环境版本。索引正文和大型模型保留本地。
