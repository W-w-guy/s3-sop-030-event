# ACCEPTANCE — 逐条验收标准判定

每条 AC 的四元组：**原文 / 判定方式 / 复核命令 / 实际输出原文**。
「实际输出原文」是 `python tools/verify.py` 在交付包内的真实 stdout，逐字抄录、未经修改。

## AC1

**原文**：sop-lint 检查通过，导入后可以成功发布

**判定方式**：sop-lint 检查通过，导入后可以成功发布 —— 另用两条独立验证路径：路径一跑 tools/sop_lint.py 命令行，路径二用引擎 lint_template() 重算（V03）；边界压在 E03 取 2 个步骤（下限 7，差 5）与 E04 取 1 条检查项（下限 2，差一）上；反向对照：把检查器改成恒返回无错后 test_ac1_lint_e01_missing_field 必须变红（变异 M9 实测 CAUGHT）；全称断言：13 类规则 E01~E13 逐条各有一条反例、四个断言逐个比对。

**复核命令**：`python tools/verify.py`

**实际输出原文**：

[PASS] [AC1] V01 sop-lint 0 error rc=0 lint=LINT 0 error / 0 warn
[PASS] [AC1] V02 发布成功 PUBLISH OK {"version": "1.0.0", "warns": 0}
[PASS] [AC1] V03 模板零 error（引擎自算） errors=0
[PASS] [AC1] V04 lint 正反向用例 lint pytest 19 passed 0 failed
[PASS] [AC1] V40 全量 pytest 46 passed / 0 failed
[PASS] [AC1] V50 PII 扫描 0 命中 hits=0

## AC2

**原文**：以虚构活动开始时间计算的 7 个步骤截止时间与本单列表一致（测试）

**判定方式**：以虚构活动开始时间计算的 7 个步骤截止时间与本单列表一致 —— 另用两条独立验证路径：路径一引擎重算 7 个截止时刻（V20），路径二读 docs/steps.csv 这个独立数据源逐行比对（V21）并断言两源互相一致（V22）；口径：工作日**不含起点当日**——「触发后 1 个工作日」2026-05-08 周五 10:00 触发 → 2026-05-11 周一 10:00；「结束后 3 个工作日」2026-06-19 周五 17:30 结束 → 2026-06-24 周三 17:30；开始前的 4 步（05-29 / 06-05 / 06-16 / 06-17）不含开始当日保持不变；边界压在「开始时间整体挪一周」与「原开始时间」两个值上（S02~S06 必须跟着挪、S01 不动）；反向对照：把 S02 的 start_before 改成 trigger（变异 M2 实测 CAUGHT）或把 workday 改回含起点当日（变异 M13 实测 CAUGHT）后 V20 必须变红；全称断言：7 个步骤逐条比对、两两不同。

**复核命令**：`python tools/verify.py`

**实际输出原文**：

[PASS] [AC2] V20 引擎重算 == 手写字面量表 steps=7 不一致=0 
[PASS] [AC2] V21 CSV 期望值 == 手写字面量表 csv 行数=7 不一致=0
[PASS] [AC2] V22 两个源之间互相一致（CSV 与引擎） 两侧相同=True
[PASS] [AC2] V23 时间基准参与推算（基准挪 1 天后截止必须变化） 触发基准步骤=1 未变化=0 

## AC3

**原文**：报名人数达到目标 50% 时第④步自动跳过并记录原因（测试）

**判定方式**：报名人数达到目标 50% 时第④步自动跳过并记录原因 —— 另用两条独立验证路径：路径一读实例里 S04 的 status，路径二读 skip_reason 原文与 i['skipped'] 列表（P01/P02）；边界压在报名 50%（恰好触线）与 49%（差一）两个值上，另测 51%（上界）与 0%（下界）两端；反向对照：把阈值 0.5 改成 0.25 后 P04「49% 仍 pending」必须变红（变异 M3 实测 CAUGHT）；全称断言：7 个步骤逐个断言状态、跳过原因逐字相等。

**复核命令**：`python tools/verify.py`

**实际输出原文**：

[PASS] [AC3] P01 报名恰好 50% 时第④步 skipped 50/100 -> status=skipped in_skipped=True
[PASS] [AC3] P02 跳过原因逐字等于模板声明 原因='报名人数已达到目标人数的 50%，无需加推，条件步骤自动跳过'
[PASS] [AC3] P03 反证：51% 也跳过（上界） 51/100 -> skipped
[PASS] [AC3] P04 反证：49% 仍 pending（差一） 49/100 -> pending
[PASS] [AC3] P05 反证：0% 仍 pending（下界） 0/100 -> pending
[PASS] [AC3] P06 已跳过的步骤不能再被完成 step_not_pending=True

## AC4

**原文**：发送 event.cancelled 后实例被取消、未完成待办变为 cancelled（测试）

**判定方式**：发送 event.cancelled 后实例被取消、未完成待办变为 cancelled —— 另用两条独立验证路径：路径一读实例 status（V30），路径二逐个读 7 条待办状态（V31）并断言已完成步骤保持 done（V32）；边界压在「全部 pending」与「已完成一步后取消」两种情况上；反向对照：把取消改成只改实例状态、不改待办后 V31 必须变红（变异 M8 实测 CAUGHT）；全称断言：7 个待办逐个断言为 cancelled、剩余 pending 剩余 0。

**复核命令**：`python tools/verify.py`

**实际输出原文**：

[PASS] [AC4] V30 取消后实例状态 cancelled cancelled
[PASS] [AC4] V31 未完成待办全部 cancelled（done/skipped 不改写） 待办状态=['cancelled', 'cancelled', 'cancelled', 'cancelled', 'cancelled', 'cancelled', 'cancelled'] 剩余pending=0
[PASS] [AC4] V32 已完成步骤保持 done（不篡改历史） done
[PASS] [AC4] V33 cancel_on 与工单一致 cancel_on=event.cancelled

## 汇总

```
SUMMARY 25/25 PASS
MUTATION SUMMARY  CAUGHT 13 / MISSED 0 / INVALID 0
```
