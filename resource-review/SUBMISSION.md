# 实验开工前的七项审查

## 好任务

一份看似塞得进日程的计划，可能重复占用同一台设备，或把两次单独计费的预约合并了。审查员需要能定位阻断点并在修订后核销。

## 好作品

[独立作品和复算入口](https://github.com/xuehb5/reaction-workbench-skills/tree/main/resource-review)

新增 repair.py，把口头的“换个时间”变成版本受控的修复试算。运行 python repair.py --demo > options.json 及 python repair.py options.json。模拟场景按 132 积分、6 单位库存核算后，比较原版和四种改期，44 分钟仍有冲突，45 和 50 分钟可排，70 分钟超期。最小改动为推迟 5 分钟，但审批等证据仍缺时保持待核。把预算改为 131 后任何移动都无法弥补超支。另有 campaign.py 和 example_campaign.py 自检整包采购与连续预约。

逐版本审查实验方案的资源可行性。核对证据、设备预约、物料到位时间、费用、审批和风险，输出冲突明细、最小修复条件及复核记录。

在 Python 3.10+ 下运行，仅用标准库。令 S 为本 Skill 安装目录，通常为 /skills/weekly-skill。在可写工作目录执行以下命令，以实际输入替换模拟文件。

```sh
python "$S/review.py" --demo > example.json
python "$S/review.py" example.json > audit.json
```

review.py 每次读一个版本，version 为版本号，tasks 每项含 id、source、machine、start、run、pull，可填 after 前置 ID。run.n 为样品数，pull 为该项总用量。分钟共用同一时间原点。windows 是设备可用时段，stock 每项记 amount、ready、unit_fee。fixed 为总固定费。evidence 按 SKILL.md 七个英文键给 status（pass、fail、na 或 unknown）、source、reason。输出 schedule、used、known_cost、conflicts 和 unconfirmed。checked 仅表示输入规则内无未决项。

booking.py 承接工作台的整批核算。仅适用于独占设备预约、非负线性费用和一次到货。多次入库、阶梯报价和人员共用须另建分段账本。

## 好效果

示例两个预约各占用 45 分钟，从第 0 与第 40 分钟开始，重叠 5 分钟。每次按 60 分钟结算，材料 6 × 2，合计 132，比预算多 2，且库存差 1。一次核出三项冲突，并保留七项尚未提供的证据。只加预算仍不能通过。

以上均为本地模拟自检。正式三例及基础 Agent 对照由平台运行。保留脚本、来源与版本，在规则或输入变化时逐行重算。
