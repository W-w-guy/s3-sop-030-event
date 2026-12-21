# -*- coding: utf-8 -*-
"""S3-SOP-030 活动全流程 · 模板引擎。

口径（与 docs/steps.md、docs/steps.csv、spec.json 的 want_due 三处同源）：
  workday   第 N 个工作日（不含起点当日；与平台工作日日历 S3-SOP-006 一致）
  start_before  以活动开始 start_at 为基准**向前**推第 N 个工作日（不含开始日当天）
  start_day 活动开始当天 09:00
  end_after 以活动结束 end_at 为基准向后推第 N 个工作日
条件步骤：S04 只在报名人数低于目标人数 50% 时生成；达到 50% 自动跳过并记录原因。
"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sopkernel as K  # noqa: E402

ROLE_OPS = "运营专员"
ROLE_MKT = "市场专员"
ROLE_SUP = "运营主管"

SPEC = {
    "pid": 2591,
    "code": "S3-SOP-030",
    "template_id": "sop.templates.event",
    "version": "1.0.0",
    "trigger_event": "event.created",
    "bind_object": "event",
    "owner_role": ROLE_OPS,
    "owner_field": "owner_ops",
    "cancel_on": "event.cancelled",
    "roles": [ROLE_OPS, ROLE_MKT, ROLE_SUP],
    "work": [9, 18],
    "holidays": [],
    "min_steps": 7,
    "base": datetime(2026, 5, 8, 10, 0),      # 虚构：周五 10:00 收到 event.created
    "smoke_owner": "虚拟运营专员甲",
    "metric": "到场率 = 实际到场人数 / 报名人数；会后商机数 = 会后 30 天内登记商机条数",
    "steps": [
        {"id": "S01", "name": "立项确认", "role": ROLE_OPS, "support": [ROLE_SUP],
         "tmode": "workday", "basis": "trigger", "sla": 1,
         "sla_desc": "触发后 1 个工作日内完成",
         "outputs": ["活动目标", "目标人群标签", "预算区间分档",
                     "活动类型（公开 / 会员专享 / 闭门会）"],
         "checklist": ["主管是否已确认", "活动类型是否在公开/会员专享/闭门会三档之内",
                       "预算区间是否已分档"],
         "gate": ["活动目标", "活动类型（公开 / 会员专享 / 闭门会）"]},
        {"id": "S02", "name": "嘉宾与议程", "role": ROLE_OPS, "support": [ROLE_MKT],
         "tmode": "workday", "basis": "start_before", "sla": 15,
         "sla_desc": "开始前 15 个工作日完成",
         "outputs": ["议程附件", "嘉宾名单"],
         "checklist": ["议程附件是否已上传", "嘉宾名单是否已确认到场意向"]},
        {"id": "S03", "name": "宣传与报名开启", "role": ROLE_MKT, "support": [ROLE_OPS],
         "tmode": "workday", "basis": "start_before", "sla": 10,
         "sla_desc": "开始前 10 个工作日完成",
         "outputs": ["报名开启时间", "宣传渠道"],
         "checklist": ["报名入口是否已开启", "宣传渠道是否已排期"]},
        {"id": "S04", "name": "报名进度检查", "role": ROLE_OPS, "support": [ROLE_SUP],
         "tmode": "workday", "basis": "start_before", "sla": 3,
         "sla_desc": "开始前 3 个工作日完成（条件步骤）",
         "outputs": ["报名人数与目标人数对比", "加推或延期建议"],
         "checklist": ["报名比例是否已算出", "主管决定是否已记录"],
         "cond": {"ratio_key": "enroll_ratio", "lt": 0.5},
         "skip_reason": "报名人数已达到目标人数的 50%，无需加推，条件步骤自动跳过"},
        {"id": "S05", "name": "场地与物料", "role": ROLE_OPS, "support": [ROLE_MKT],
         "tmode": "workday", "basis": "start_before", "sla": 2,
         "sla_desc": "开始前 2 个工作日完成",
         "outputs": ["场地预订记录", "物料清单", "签到二维码"],
         "checklist": ["场地已预订", "物料清单已确认", "签到二维码已生成"]},
        {"id": "S06", "name": "现场签到", "role": ROLE_OPS, "support": [ROLE_MKT],
         "tmode": "start_day", "basis": "start_day", "sla": 0,
         "sla_desc": "活动当天（开始时间）",
         "outputs": ["实际到场人数（默认读取签到数）", "修正原因（修正时必填）"],
         "checklist": ["到场人数是否已记录", "修正时是否写了原因"]},
        {"id": "S07", "name": "会后总结与跟进", "role": ROLE_OPS, "support": [ROLE_SUP],
         "tmode": "workday", "basis": "end_after", "sla": 3,
         "sla_desc": "结束后 3 个工作日内完成",
         "outputs": ["总结附件", "会后商机数", "问卷回收率"],
         "checklist": ["总结附件是否已上传", "会后商机数是否已录入",
                       "问卷回收率是否已算出"]},
    ],
    "gates": {"S01": ["活动目标", "活动类型（公开 / 会员专享 / 闭门会）"]},
    "scripts": [
        {"id": "T01", "scene": "活动邀约", "channel": "微信群", "version": "正式版",
         "vars": ["企业名称", "联系人"],
         "body": "{联系人}您好，{企业名称}本月有一场会员专属闭门会，"
                 "名额 30 位，想先给您留一个位置，方便的话回我一句。"},
        {"id": "T02", "scene": "报名催办", "channel": "电话", "version": "正式版",
         "vars": ["企业名称", "联系人"],
         "body": "{联系人}您好，{企业名称}的活动报名还差几天截止，"
                 "目前名额还剩一些，您这边有想带同事一起来吗？"},
        {"id": "T03", "scene": "会后跟进", "channel": "电话", "version": "正式版",
         "vars": ["企业名称", "联系人"],
         "body": "{联系人}您好，感谢{企业名称}来参加上周的活动。"
                 "现场您提到想对接的两类资源，我这边整理了两家，方便约个时间聊聊吗？"},
    ],
}

EV_START = datetime(2026, 6, 19, 14, 0)   # 虚构：周五 14:00 开始
EV_END = datetime(2026, 6, 19, 17, 30)

G = K.build(SPEC)
globals().update(G)

STEPS = G["STEPS"]; ROLES = G["ROLES"]; SCRIPTS = G["SCRIPTS"]; GATES = G["GATES"]
WORK = G["WORK"]; HOLIDAYS = G["HOLIDAYS"]; TRIGGER_EVENT = G["TRIGGER"]
BIND_OBJECT = G["BIND"]; OWNER_ROLE = G["OWNER_ROLE"]; CANCEL_ON = G["CANCEL_ON"]
TEMPLATE_ID = G["TPL_ID"]; TEMPLATE_VERSION = SPEC["version"]; CODE = G["CODE"]
METRIC = G["METRIC"]; BASE = SPEC["base"]; KX = K
OWNER_FIELD = SPEC["owner_field"]

on_event = G["on_event"]; complete_step = G["complete_step"]
cancel_instance = G["cancel_instance"]; refresh_due = G["refresh_due"]
step_of = G["step_of"]; rows = G["rows"]; fmt = K.fmt
evaluate_conditions = G["evaluate_conditions"]; skip_step = K.skip_step
call_mock = G["call_mock"]; mock_calls = G["mock_calls"]; reset_mock = G["reset_mock"]
pending_count = G["pending_count"]; template = G["template"]
lint_template = G["lint_template"]; publish = G["publish"]


def due_of(step, ctx):
    return K.due_of(step, ctx, WORK, HOLIDAYS)


def ctx_default():
    """虚构基准：2026-05-08（周五）10:00 报名创建，2026-06-19（周五）14:00 开始。"""
    return {"trigger_at": BASE, "start_at": EV_START, "end_at": EV_END, "step_done": {}}


def due_table():
    return rows(ctx_default())


def make_event(owner=None, at=None, obj_id="EV-2026-0001",
               start_at=None, end_at=None, **extra):
    """构造虚构触发事件（测试、verify、文档示例共用同一构造）。"""
    obj = {"id": obj_id, "name": "虚构产业沙龙第六期",
           "owner_ops": SPEC["smoke_owner"] if owner is None else owner,
           "start_at": start_at or EV_START, "end_at": end_at or EV_END}
    obj.update(extra)
    return {"type": TRIGGER_EVENT, "at": at or BASE, BIND_OBJECT: obj}


def enroll(inst, num, den):
    """把报名进度写进实例上下文并重新评估条件步骤（AC3 的驱动入口）。"""
    inst["ctx"]["enroll_num"] = num
    inst["ctx"]["enroll_den"] = den
    return evaluate_conditions(inst)


def attendance_rate(inst):
    """度量口径：到场率 = 实际到场 / 报名人数（无报名时返回 None，不假装 0）。"""
    den = inst["ctx"].get("enroll_num") or 0
    act = (step_of(inst, "S06")["payload"] or {}).get("到场人数")
    if not den or act is None:
        return None
    return round(float(act) / float(den), 4)


# 单专属断言探针（供 tools/verify.py 通用调用）
try:
    from ac_extra import PROBES  # noqa: E402,F401
except Exception:            # 探针缺失不应让引擎起不来
    PROBES = {}
