# Reaction Workbench Skills

四个可以独立运行的实验工作台工具。点击下表进入对应目录，下载该目录中的所有文件。每份 SKILL.md 给出完整工作步骤，SUBMISSION.md 说明适用边界和模拟自检。脚本使用 Python 3.10+ 标准库，计算不需要访问网络或工作台数据库。处理原始论文、仪器文件或电子表格时，还要按文件格式选择本地读取工具。

|你要做的决定|入口|进入该目录后先运行|
|---|---|---|
|同一目标下，怎么选参数并说明放弃其他选择的代价？|[实验参数优化](reaction-constraints/SKILL.md)|`python check.py` 和 `python robust.py --test`|
|如何同时保留对照、区组和独立验证？|[实验方案生成](batch-designer/SKILL.md)|`python design.py --demo`|
|现有哪个版本可行，改动几项才能恢复？|[可行性审查](resource-review/SKILL.md)|`python repair.py --demo`|
|调整测量口径或批次权重后，哪些结论会翻转？|[异常分析](trace-diagnostics/SKILL.md)|`python check_sensitivity.py`|

## 十分钟内检查一次决策

前三个目录都含 witness.py 和 verify.py。在所选目录运行以下命令，用同一个模拟算例区分两种问题。命令行示例使用 UTF-8，Windows PowerShell 5.1 可用下方的 Python 写文件，避免默认的 UTF-16 重定向。

```sh
python -c "import json,witness,pathlib;pathlib.Path('trial.json').write_text(json.dumps(witness.demo()),encoding='utf8')"
python witness.py trial.json
python verify.py
```

在 result 的 winner 项里查全局优选 2x20。在 nearest_allowed 的 original-0 中查最小修改 2x10。把 trial.json 中 spec.cost.bound 改为 69 后，重新计算并查看 irreducible_conflict，能看到最低验证样本数和预算无法兼得。如果仅缺批准，应保留待核状态。

## 在实际材料上复用

- 先把原始数据与合同分开，记录每个数字的文件、行号、单位和适用范围。使用工作目录副本，单独保存改动记录。
- 确认原版、备选、修订的定义及允许改动范围。再按对应目录的方法生成输入、重算、核对临界条件。
- 示例均为软件自检。真实实验的设备、样本、风险和审批以本次证据为准。不要把预测当作测量，或把通过计算检查当作开工许可。
