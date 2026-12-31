# 这次下降值得复测吗？

## 好任务

同一时间序列的多个采样点不能当独立重复。轻微下降可能与读数区间相容；极端样本也可能是真实差异。报告必须指出复核对象、原始出处及其对结论的影响。

## 好作品

[独立作品和复算入口](https://github.com/xuehb5/reaction-workbench-skills/tree/main/trace-diagnostics)

第二版的 labcheck.py 为原始轨迹、成对预测和阈值复核提供独立脚本。用 python example_lab.py > lab.json 和 python labcheck.py lab.json 生成模拟结果。对 81 组已知斜率与截距、两个选段逐项验算。模拟曲线的拟合上限改变时斜率从 2 变为 1.4；一条位置回退单列，一条缺值保留失败行。配对预测两份划分的平均差为零，去掉任一划分变成 ±0.5；检测到重复测试对象以及故意注入的训练测试交叠。以上只是本地模拟验证，不证明实际异常的原因。

解释实验结果、异常读数与曲线变化。分离独立重复和有序采样，保留缺失及异常点，计算稳健偏离、区间反转和敏感性，生成逐项证据与复测建议。

在 Python 3.10+ 下运行，仅用标准库。令 S 为本 Skill 安装目录，通常为 /skills/weekly-skill。在可写工作目录执行以下命令，以实际输入替换模拟文件。

```sh
python "$S/diagnose.py" --demo > example.json
python "$S/diagnose.py" example.json > audit.json
```

diagnose.py 读取数组，每行给 id、source、metric、unit、value。可交换样本给 group，有序采样给 series、position、lo、hi。输出 groups、series、missing。默认仅对至少五个观测且 MAD 非零的组标记绝对修正 Z 大于 3.5 的值，这是探索性阈值。MAD 为零时只提示检查分辨率。位置重复需先分清身份。

inversion.py 取自自研工作台 dose_frontier 的区间比较。它枚举早期下界高于后期上界的点对。长序列先用全分辨率计算原指标，再对有依据的特征点比较，单序列上限 1500 点。

## 好效果

用 python sensitivity.py --demo > paired.json 和 python sensitivity.py paired.json 演示批次影响。模拟的五条中一条未配对，保留为缺失。四对变化为 +1、+1、+1、−2，按行平均为 +0.25，两个组等权则为 −0.5。按严格大于 5 的规则，具体翻转对象为 0、2、3。差异揭示结论对权重的依赖，不能说明任何组出错。python check_sensitivity.py 在 100 张不同大小的模拟表上用精确分数及分组总数独立核对留组结果、符号翻转和跨阈值 ID。

模拟组 9、10、10、11、12、26 另含一条缺失。中位数 10.5，MAD 为 1，标记 26，含该点均值 13，留一均值 10.4。序列 0.60 与 0.59 的 ±0.02 区间重叠，0.60 到 0.45 的区间间隔为 0.11。只报告两对明确下降，不把它们当作两次独立失败。

以上均为本地模拟自检。正式三例及基础 Agent 对照由平台运行。保留脚本、来源与版本，在规则或输入变化时逐行重算。
