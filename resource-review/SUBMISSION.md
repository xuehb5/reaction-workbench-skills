# 实验开工前的七项审查

## 好任务

一份看似塞得进日程的计划，可能重复占用同一台设备，或把两次单独计费的预约合并了。审查员需要能定位阻断点并在修订后核销。

## 好作品

优先用 SKILL.md 的主流程逐个复算真实版本，工具按需选用。METHODS.md 保留专用核算接口和适用边界。

[独立作品和复算入口](https://github.com/xuehb5/reaction-workbench-skills/tree/main/resource-review)

新增 repair.py，把口头的“换个时间”变成版本受控的修复试算。运行 python repair.py --demo > options.json 及 python repair.py options.json。模拟场景按 132 积分、6 单位库存核算后，比较原版和四种改期，44 分钟仍有冲突，45 和 50 分钟可排，70 分钟超期。最小改动为推迟 5 分钟，但审批等证据仍缺时保持待核。把预算改为 131 后任何移动都无法弥补超支。另有 campaign.py 和 example_campaign.py 自检整包采购与连续预约。

逐版本审查实验方案的资源可行性。核对证据、设备预约、物料到位时间、费用、审批和风险，输出冲突明细、最小修复条件及复核记录。

在 Python 3.10+ 下运行，仅用标准库。令 S 为本 Skill 安装目录，通常为 /skills/weekly-skill。在可写工作目录执行以下命令，以实际输入替换模拟文件。

```sh
python "$S/review.py" --demo > example.json
python "$S/review.py" example.json > audit.json
```

review.py 每次读一个版本，version 为版本号，tasks 每项含 id、source、machine、start、run、pull，可填 after 前置 ID。run.n 为样品数，pull 为该项总用量。分钟共用同一时间原点。windows 是设备可用时段，stock 每项记 amount、ready、unit_fee。fixed 为总固定费。evidence 按 METHODS.md 七个英文键给 status（pass、fail、na 或 unknown）、source、reason。输出 schedule、used、known_cost、conflicts 和 unconfirmed。checked 仅表示输入规则内无未决项。

booking.py 承接工作台的整批核算。仅适用于独占设备预约、非负线性费用和一次到货。多次入库、阶梯报价和人员共用须另建分段账本。

## 好效果

示例两个预约各占用 45 分钟，从第 0 与第 40 分钟开始，重叠 5 分钟。每次按 60 分钟结算，材料 6 × 2，合计 132，比预算多 2，且库存差 1。一次核出三项冲突，并保留七项尚未提供的证据。只加预算仍不能通过。

以上均为本地模拟自检。正式三例及基础 Agent 对照由平台运行。保留脚本、来源与版本，在规则或输入变化时逐行重算。

## 怎样复查有限域决策

在 Python 3.10+ 中运行下列标准库示例。数据是模拟的，不含真实案例答案。

```sh
python witness.py --demo > trial.json
python witness.py trial.json > result.json
python verify.py
```

9 个设置包含 1、2、3 个验证样本和 10、20、30 分钟三档。总费用为 20 加每样本 20 再加时长数值，总时间为 10 加样本数乘时长。限额 80、时限 60、至少两份验证样本，按较长时长优先。只按验证数量和时间看，3×10 也能做，但其费用 90 已越界。逐项联审仅 2×10 与 2×20 通过，首选 2×20。从 1×10 开始只改一项的最近方案是 2×10，说明最小修改和全局优选不同。把预算调至 69 后，即便最便宜的双样也要 70，费用与样本下限冲突。把原限额恢复而将所有 ready 留空，会有两个待核方案，不能宣判无解。

verify.py 独立用 63 档预算与 5 档时限穷举，逐一核对可行计数、最优并列、三个原版的最小修改和每项不可删的冲突证据，315 种组合一致。另测严格边界、跨界区间、缺证与禁止修改。决策工具不替代原文抽取，不接受未核实的优先级；改变设置键的划分也会改变“修改几项”的含义。
