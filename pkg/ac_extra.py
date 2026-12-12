# -*- coding: utf-8 -*-
"""本单专属断言探针。工单 AC3 是「报名人数达到目标 50% 时第④步自动跳过并记录原因」，
通用 verify 里没有这一组（它只知道截止时间与取消），所以写在这里，由 verify 通用调用。
"""
import engine as E


def cond_skip():
    """三态对照：50%（恰好触线）跳过、51%（上界）跳过、49%（差一）仍生成。"""
    rows = []

    def probe(num, den):
        i = E.on_event(E.make_event())
        E.complete_step(i, "S03", {"checklist_all_confirmed": True})
        E.enroll(i, num, den)
        s = E.step_of(i, "S04")
        return s["status"], s.get("skip_reason") or "", ("S04" in i["skipped"])

    st50, why50, in50 = probe(50, 100)
    st51, _, _ = probe(51, 100)
    st49, _, _ = probe(49, 100)
    st0, _, _ = probe(0, 100)
    rows.append(("P01 报名恰好 50% 时第④步 skipped", st50 == "skipped" and in50,
                 "50/100 -> status=%s in_skipped=%s" % (st50, in50)))
    rows.append(("P02 跳过原因逐字等于模板声明", why50 ==
                 "报名人数已达到目标人数的 50%，无需加推，条件步骤自动跳过",
                 "原因=%r" % why50))
    rows.append(("P03 反证：51% 也跳过（上界）", st51 == "skipped", "51/100 -> %s" % st51))
    rows.append(("P04 反证：49% 仍 pending（差一）", st49 == "pending", "49/100 -> %s" % st49))
    rows.append(("P05 反证：0% 仍 pending（下界）", st0 == "pending", "0/100 -> %s" % st0))
    rows.append(("P06 已跳过的步骤不能再被完成", _cannot_complete(), "step_not_pending=%s" % _cannot_complete()))
    return rows


def _cannot_complete():
    i = E.on_event(E.make_event())
    E.complete_step(i, "S03", {"checklist_all_confirmed": True})
    E.enroll(i, 80, 100)
    ok, code, _ = E.complete_step(i, "S04", {"checklist_all_confirmed": True})
    return (not ok) and code == "step_not_pending"


PROBES = {"cond_skip": cond_skip}
