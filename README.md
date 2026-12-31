# Reaction Workbench Skills

独立的实验设计与数据核验工具。每个子目录可单独下载，包含中文调用说明、Python 源码和可重跑的示例。不需要工作台数据库、账号、网络或商业计算软件。示例均为模拟数据，不能替代实验验证。

## [有约束的实验参数选择](reaction-constraints/)

[使用步骤与字段字典](reaction-constraints/SKILL.md) · [方法与验证记录](reaction-constraints/SUBMISSION.md)

在该目录下，使用 Python 3.10 或更高版本执行以下命令。重定向的 JSON 按 UTF-8 保存。

```sh
python check.py
python example_campaign.py > campaign.json
python campaign.py campaign.json
python robust.py --test
```

推荐的复核次序是先核每版占用与库存，再比较可行前沿，最后核对资源或测量区间改变时推荐是否仍成立。未给的批准、费用或响应须保留为未知。
