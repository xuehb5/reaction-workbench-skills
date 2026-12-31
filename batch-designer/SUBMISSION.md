# 先预留验证样本，再安排筛选

## 好任务

筛选往往先花光试剂，最后才发现需要额外对照和独立验证。把它们列为硬约束，能在开工前指出哪些设计实际上回答不了研究问题。

## 好作品

[独立作品和复算入口](https://github.com/xuehb5/reaction-workbench-skills/tree/main/batch-designer)

新增 contrast.py 以分数消元验证预设对比是否落入设计矩阵行空间，并在允许的补点中找出最小可估修复。运行 python contrast.py --demo > matrix.json 和 python contrast.py matrix.json。四个模拟单位中处理和批次完全重合，设计秩为 2，两个水平虽都有观测，处理效应却不可单独估计。增加第二批对照或第一批处理均能解除混杂，重复原对照无效。新增 campaign.py 对计划做连续档期与验证资源复算，可运行 python example_campaign.py 自检。

为有明确目标、对照要求、设备和材料约束的小型实验制定可验证方案。枚举候选组合，预留独立验证组，生成分块顺序和带修订证据的执行表。

在 Python 3.10+ 下运行，仅用标准库。令 S 为本 Skill 安装目录，通常为 /skills/weekly-skill。在可写工作目录执行以下命令，以实际输入替换模拟文件。

```sh
python "$S/design.py" --demo > example.json
python "$S/design.py" example.json > audit.json
```

design.py 读取 arms，含唯一 id、独立重复数 rep、每次用量 qty 和费用 fee、覆盖标签 covers、阶段 phase（screen 或 validation）。mandatory 必选组，required 必覆标签，exclude 互斥集合，limit 给出成本、时间与库存上限。machine 见 SKILL.md。输出 evaluations 全表、最低成本可行组合及固定 seed 的分阶段区组顺序，空集返回 no_design。

沿用工作台 booking.py 的批量计费方法。最多 16 组，示例为等时同机位、单库存和统一预约。阶段必须分开预约、批间损耗或另有价格档次时独立计费。重复数和科学充分性须有外部依据。

## 好效果

五个候选组共 31 个非空子集，只有 control、A、B、verify 同时满足要求。共 8 个样本，四批各 10 分钟，准备 5 分钟，计费 45 加固定费 3 和耗材 10 得 58。换用 C 需 64，超过 62 的限额。删除验证组即使更便宜也被排除。

以上均为本地模拟自检。正式三例及基础 Agent 对照由平台运行。保留脚本、来源与版本，在规则或输入变化时逐行重算。
