# -*- coding: utf-8 -*-
"""AC2 / AC3 / AC4 集成测试。全部虚构活动与虚构企业，不含真实信息。"""
import copy
import json
import os
import sys
from datetime import datetime

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import engine as E  # noqa: E402

SHIPPED = os.path.join(ROOT, "sop", "templates", "event.json")
OWNER = E.SPEC["smoke_owner"]

# AC2 的期望截止时刻：手写字面量，完全不读引擎常量。
# 基准：2026-05-08（周五）10:00 创建；开始 2026-06-19（周五）14:00；结束 17:30。
WANT_DUE = {
    "S01": "2026-05-11T10:00",   # 触发后 1 个工作日（不含触发当日）
    "S02": "2026-05-29T14:00",   # 开始前 15 个工作日
    "S03": "2026-06-05T14:00",   # 开始前 10 个工作日
    "S04": "2026-06-16T14:00",   # 开始前 3 个工作日
    "S05": "2026-06-17T14:00",   # 开始前 2 个工作日
    "S06": "2026-06-19T09:00",   # 活动当天
    "S07": "2026-06-24T17:30",   # 结束后 3 个工作日（不含结束当日）
}


def inst(ev=None):
    return E.on_event(copy.deepcopy(ev or E.make_event()))


# ---------------- AC2 ----------------
def test_ac2_event_creates_instance_with_seven_steps():
    i = inst()
    assert i["bind"] == "event" and i["bind_id"] == "EV-2026-0001"
    assert [s["step_id"] for s in i["steps"]] == \
        ["S01", "S02", "S03", "S04", "S05", "S06", "S07"]
    assert i["owner_role"] == "运营专员"


def test_ac2_due_times_equal_handwritten_table():
    i = inst()
    got = {s["step_id"]: s["due_at"] for s in i["steps"]}
    assert got == WANT_DUE, got


@pytest.mark.parametrize("sid,want", sorted(WANT_DUE.items()))
def test_ac2_each_step_due_individually(sid, want):
    assert E.step_of(inst(), sid)["due_at"] == want


def test_ac2_start_relative_steps_move_with_start_at():
    """反向对照：把开始时间整体挪一周，S02~S06 必须跟着挪，S01 不能动。
    若 S02 被写成「触发后 N 天」，这条会红。"""
    ev = E.make_event(start_at=datetime(2026, 6, 26, 14, 0),
                      end_at=datetime(2026, 6, 26, 17, 30))
    i = E.on_event(ev)
    assert E.step_of(i, "S01")["due_at"] == "2026-05-11T10:00"
    assert E.step_of(i, "S02")["due_at"] == "2026-06-05T14:00"
    assert E.step_of(i, "S06")["due_at"] == "2026-06-26T09:00"


def test_ac2_before_and_after_use_different_directions():
    """边界：开始前的步骤必须早于开始时间，结束后的步骤必须晚于结束时间。"""
    i = inst()
    for sid in ("S02", "S03", "S04", "S05"):
        assert E.step_of(i, sid)["due_at"] < "2026-06-19T14:00", sid
    assert E.step_of(i, "S07")["due_at"] > "2026-06-19T17:30"


def test_ac2_shipped_json_matches():
    t = json.load(open(SHIPPED, encoding="utf-8"))
    assert len(t["steps"]) == 7
    assert t["trigger"]["event"] == "event.created"
    assert t["cancel_on"] == "event.cancelled"
    assert [s["id"] for s in t["steps"]] == list(WANT_DUE)


def test_ac2_csv_matches_handwritten():
    import csv
    p = os.path.join(ROOT, "docs", "steps.csv")
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    assert {r["step_id"]: r["expected_due"] for r in rows} == WANT_DUE


# ---------------- AC3：报名达 50% 时第④步自动跳过并记录原因 ----------------
def _after_signup(num, den):
    i = inst()
    ok, code, _ = E.complete_step(i, "S03", {"checklist_all_confirmed": True})
    assert ok, code
    E.enroll(i, num, den)
    return i


def test_ac3_at_fifty_percent_skips():
    i = _after_signup(50, 100)
    s = E.step_of(i, "S04")
    assert s["status"] == "skipped", s["status"]
    assert s["skip_reason"], s["skip_reason"]
    assert "S04" in i["skipped"]


def test_ac3_above_fifty_percent_skips():
    i = _after_signup(51, 100)
    assert E.step_of(i, "S04")["status"] == "skipped"


def test_ac3_below_fifty_percent_stays_pending():
    """反向对照：49% 必须仍然生成（条件步骤的意义就在这一侧）。"""
    i = _after_signup(49, 100)
    assert E.step_of(i, "S04")["status"] == "pending"


def test_ac3_exactly_zero_percent_stays_pending():
    i = _after_signup(0, 100)
    assert E.step_of(i, "S04")["status"] == "pending"


def test_ac3_unknown_target_keeps_step_pending():
    """边界：目标人数未知时保守生成，不能凭空跳过。"""
    i = _after_signup(10, 0)
    assert E.step_of(i, "S04")["status"] == "pending"


def test_ac3_skip_reason_is_recorded_verbatim():
    i = _after_signup(80, 100)
    want = "报名人数已达到目标人数的 50%，无需加推，条件步骤自动跳过"
    assert E.step_of(i, "S04")["skip_reason"] == want


def test_ac3_skipped_step_cannot_be_completed():
    i = _after_signup(50, 100)
    ok, code, _ = E.complete_step(i, "S04", {"checklist_all_confirmed": True})
    assert not ok and code == "step_not_pending"


def test_ac3_shipped_json_marks_s04_conditional():
    t = json.load(open(SHIPPED, encoding="utf-8"))
    s04 = [s for s in t["steps"] if s["id"] == "S04"][0]
    assert s04["conditional"] == {"ratio_key": "enroll_ratio", "lt": 0.5}
    assert s04["skip_reason"]


# ---------------- AC4：event.cancelled ----------------
def test_ac4_cancelled_event_name():
    t = json.load(open(SHIPPED, encoding="utf-8"))
    assert t["cancel_on"] == "event.cancelled"
    assert E.on_cancel_event({"type": "event.cancelled"}) is True
    assert E.on_cancel_event({"type": "event.finished"}) is False


def test_ac4_cancel_makes_all_pending_cancelled():
    i = inst()
    E.cancel_instance(i, "活动取消")
    assert i["status"] == "cancelled"
    assert [s["status"] for s in i["steps"]] == ["cancelled"] * 7
    assert E.pending_count(i) == 0


def test_ac4_done_and_skipped_states_survive_cancel():
    """边界：取消只影响 pending；已完成与被跳过的步骤不应被改写。"""
    i = inst()
    ok, code, _ = E.complete_step(i, "S01", {"checklist_all_confirmed": True,
                                             "活动目标": "本期拉新 30 家",
                                             "活动类型（公开 / 会员专享 / 闭门会）": "闭门会"})
    assert ok, code
    E.enroll(i, 90, 100)          # S04 → skipped
    assert E.step_of(i, "S04")["status"] == "skipped"
    E.cancel_instance(i, "活动取消")
    assert E.step_of(i, "S01")["status"] == "done"
    assert E.step_of(i, "S04")["status"] == "skipped"
    assert E.step_of(i, "S02")["status"] == "cancelled"


def test_ac2_owner_comes_from_event_not_constant():
    """反向对照：换一个运营专员，第①步必须跟着换。写死常量时这条会红。"""
    i = E.on_event(E.make_event(owner="虚拟运营专员乙"))
    assert i["steps"][0]["assignee"] == "虚拟运营专员乙"


def test_ac2_missing_owner_raises():
    import pytest as _p
    with _p.raises(ValueError, match="owner_ops_missing"):
        E.on_event(E.make_event(owner=""))


def test_ac2_gate_rejects_empty_string():
    """边界：S01 门禁字段传空串必须被拒。"""
    i = inst()
    ok, code, _ = E.complete_step(i, "S01", {"活动目标": "", "活动类型（公开 / 会员专享 / 闭门会）": "闭门会",
                                             "checklist_all_confirmed": True})
    assert not ok and code == "missing_required_fields", code
