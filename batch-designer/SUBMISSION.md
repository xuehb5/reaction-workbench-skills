# 先预留验证样本，再安排筛选

## 好任务

筛选往往先花光试剂，最后才发现需要额外对照和独立验证。把它们列为硬约束，能在开工前指出哪些设计实际上回答不了研究问题。

## 好作品

优先用 SKILL.md 的主流程逐个复算真实版本，工具按需选用。METHODS.md 保留专用核算接口和适用边界。

[独立作品和复算入口](https://github.com/xuehb5/reaction-workbench-skills/tree/main/batch-designer)

新增 contrast.py 以分数消元验证预设对比是否落入设计矩阵行空间，并在允许的补点中找出最小可估修复。运行 python contrast.py --demo > matrix.json 和 python contrast.py matrix.json。四个模拟单位中处理和批次完全重合，设计秩为 2，两个水平虽都有观测，处理效应却不可单独估计。增加第二批对照或第一批处理均能解除混杂，重复原对照无效。新增 campaign.py 对计划做连续档期与验证资源复算，可运行 python example_campaign.py 自检。

为有明确目标、对照要求、设备和材料约束的小型实验制定可验证方案。枚举候选组合，预留独立验证组，生成分块顺序和带修订证据的执行表。

在 Python 3.10+ 下运行，仅用标准库。令 S 为本 Skill 安装目录，通常为 /skills/weekly-skill。在可写工作目录执行以下命令，以实际输入替换模拟文件。

```sh
python "$S/design.py" --demo > example.json
python "$S/design.py" example.json > audit.json
```

design.py 读取 arms，含唯一 id、独立重复数 rep、每次用量 qty 和费用 fee、覆盖标签 covers、阶段 phase（screen 或 validation）。mandatory 必选组，required 必覆标签，exclude 互斥集合，limit 给出成本、时间与库存上限。machine 见 METHODS.md。输出 evaluations 全表、最低成本可行组合及固定 seed 的分阶段区组顺序，空集返回 no_design。

沿用工作台 booking.py 的批量计费方法。最多 16 组，示例为等时同机位、单库存和统一预约。阶段必须分开预约、批间损耗或另有价格档次时独立计费。重复数和科学充分性须有外部依据。

## 好效果

五个候选组共 31 个非空子集，只有 control、A、B、verify 同时满足要求。共 8 个样本，四批各 10 分钟，准备 5 分钟，计费 45 加固定费 3 和耗材 10 得 58。换用 C 需 64，超过 62 的限额。删除验证组即使更便宜也被排除。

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


## 随包核对示例

运行 python test_delivery.py。模拟任务的案例编号 T、版本 v1、金额 25 同时来自任务和明细。改成另一版 ID、空方案、缺文件、错误枚举、布尔型金额或相差 0.1，在 0.01 容差下相应检查都会报错。差 0.001 时数值核对通过。重复键与非有限数会被拒绝。这是对结构和关联值的检查，不能发现源数据提取本身有误。

令 S 为本目录。python "$S/delivery.py" /input/case.json 可生成有文件摘要的清单。python "$S/delivery.py" /input/case.json /app/output confirm.json 可检查交付物，错误时退出码非零。下面是 confirm.json 的模拟结构，按实际合同改字段和路径。keys 列出额外要求的结果顶层键，ids 要在指定 ID 字段中出现。checks 每一项把主结果的 JSON 指针与一处原始材料或独立计算文件对照。root 为 input 时相对案例所在目录，为 output 时相对产物目录。atol 是绝对数值容差，必须有依据，省略即逐值比较。字段名中的斜线和波浪线分别转义为 ~1 与 ~0。

```json
{"files":["totals.json"],"keys":["method"],"ids":["v1"],"id_keys":["id"],"checks":[
 {"dest":"/plans/0/id","root":"input","file":"case.json","source":"/version"},
 {"dest":"/plans/0/cost","root":"output","file":"totals.json","source":"/cost","atol":0.01}
]}
```

仅自动核对明确列出的键、常见单类型、枚举、最小行数、指定 ID 和值。集合覆盖、错位映射、任务自定义协议与自然语言条件仍须手工或用专用断言核验。


## 一个可以逐分钟核对的反例

运行 python capacity.py --demo > rota.json 与 python capacity.py rota.json。模拟例中场地始终能容纳两组，人员前 30 分钟只有一人、之后有两人。空白在 [0,25)，筛选在 [20,40)，验证在 [40,60)。总需求 65 人分钟，可用 90 人分钟，但第 20 至 25 分钟有两组同时需要唯一在岗者。程序报告 5 人分钟超量和两项占用 ID。若允许将筛选的起点改为 25，同时保留 20 分钟工时，应把终点一起移到 45，后五分钟有两人在岗，资源检查可通过；若验证必须等筛选完成，则另须调整依赖和截止时间。

calendars 映射资源到一组不重叠的 [开始,结束,同时可用数量]，左闭右开。明确日历外容量为零，未知日历给 null。jobs 逐项含 id、source、start、end、needs，后者按资源名列同时占用数。采用同一原点非负整数分钟和整数容量。输出每段占用、余量、冲突对象和累计超量。累计超量不等于必须延期的分钟数。该检查不处理价格、依赖和换批，分别按实际合同另核。

运行 python test_capacity.py，在 300 份模拟日程中，逐分钟独立计算 2 类资源、每类 81 个时点，核对活动任务、容量及累计超量。另测首尾相接和日历未知。
