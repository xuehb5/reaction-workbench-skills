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

## 同一测试对象出现多次怎么办

运行 python paired.py --demo > folds.json 与 python paired.py folds.json。模拟五次划分各有两个测试对象，同一个 u 出现五次。共 10 次测试，只有 4 个不同对象。按每次测试等权，方法 A 相对 B 高 20 个百分点。若先在每个已测试对象内平均再对四个对象等权，差为 −25 个百分点。两种统计回答不同问题，不能为了排名换指标。也不能据此断言某种算法更好。

输入 splits 采用 labcheck.py 的定义。需要两种方法对同一划分的真实逐行预测、真值、训练与测试 ID。输出顺序以 split_results.order 为准。保留每个真实标签、每个测试事件、划分间的测试交集与按事件计算的混淆计数，不从汇总准确率倒推预测。仅适用每个 ID 对应一个固定类别的分类任务。未进入测试的样本不在等 ID 均值内。若同一 ID 的真值变动，先核对标签历史。python test_paired.py 用分数权重另外计算两法准确率后相减，在 128 组模拟测试中复核三种平均方式、混淆计数、标签冲突和一组方向翻转。

## 好效果

运行 python cells.py 输入.xlsx cells.jsonl > sheets.json，其中 cells.jsonl 应为新路径。标准库读取工作表 XML，保留坐标、公式、原始值、错误、样式索引和合并区域，汇总表级缺缓存位置。不解释日期格式，不重算公式，不处理旧式 .xls。可选的 python test_cells.py 用 openpyxl 3.1.5 写模拟簿并独立读回。12 表均能定位到错误值、合并范围、零值与布尔值，隐藏表未遗漏。12 个公式中 1 个有缓存、11 个缺缓存，核对一致。仅该测试需要额外安装 openpyxl。

用 python sensitivity.py --demo > paired.json 和 python sensitivity.py paired.json 演示批次影响。模拟的五条中一条未配对，保留为缺失。四对变化为 +1、+1、+1、−2，按行平均为 +0.25，两个组等权则为 −0.5。按严格大于 5 的规则，具体翻转对象为 0、2、3。差异揭示结论对权重的依赖，不能说明任何组出错。python check_sensitivity.py 在 100 张不同大小的模拟表上用精确分数及分组总数独立核对留组结果、符号翻转和跨阈值 ID。

模拟组 9、10、10、11、12、26 另含一条缺失。中位数 10.5，MAD 为 1，标记 26，含该点均值 13，留一均值 10.4。序列 0.60 与 0.59 的 ±0.02 区间重叠，0.60 到 0.45 的区间间隔为 0.11。只报告两对明确下降，不把它们当作两次独立失败。

以上均为本地模拟自检。正式三例及基础 Agent 对照由平台运行。保留脚本、来源与版本，在规则或输入变化时逐行重算。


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
