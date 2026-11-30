"""Diagnose FSM transitions on the real G1 (why does standup not happen?).

Default is READ-ONLY: polls the locomotion service and lowstate for --watch seconds
and prints every change of fsm_id / fsm_mode, plus knee angles and mode_machine
(to see whether the robot is physically squatting, hanging, or standing).

With --send <fsm_id> it sends ONE SetFsmId (after the safety prompt) and keeps
watching, so you can see whether and when the robot leaves the current state.

Usage:
  python diag_fsm.py en9                      # watch only (no motion)
  python diag_fsm.py en9 --send 706 --watch 10
"""
import json
import time

from unitree_sdk2py.core.channel import ChannelSubscriber
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient
from unitree_sdk2py.g1.loco.g1_loco_api import ROBOT_API_ID_LOCO_GET_FSM_MODE, ROBOT_API_ID_LOCO_GET_STAND_HEIGHT

from g1_common import base_parser, init_dds, confirm_safety, confirm_unverified_fsm, EventLog

L_KNEE, R_KNEE = 3, 9
low = {}


def get_json(loco, api_id):
    code, data = loco._Call(api_id, "{}")
    if code != 0:
        return code, None
    try:
        return code, json.loads(data).get("data")
    except (ValueError, AttributeError):
        return code, data


def snapshot(loco):
    _, fsm_id = loco.GetFsmId()
    _, fsm_mode = get_json(loco, ROBOT_API_ID_LOCO_GET_FSM_MODE)
    _, stand_h = get_json(loco, ROBOT_API_ID_LOCO_GET_STAND_HEIGHT)
    s = low.get("msg")
    knees = (round(s.motor_state[L_KNEE].q, 2), round(s.motor_state[R_KNEE].q, 2)) if s else None
    mm = s.mode_machine if s else None
    return {"fsm_id": fsm_id, "fsm_mode": fsm_mode, "stand_height": stand_h, "knee_q": knees, "mode_machine": mm}


def main():
    p = base_parser("G1 FSM diagnostics")
    p.add_argument("--send", type=int, help="send one SetFsmId(<id>) after the prompt (e.g. 706)")
    p.add_argument("--watch", type=float, default=5.0, help="seconds to watch")
    args = p.parse_args()
    init_dds(args)
    ChannelSubscriber("rt/lowstate", LowState_).Init(lambda m: low.update(msg=m), 10)
    loco = LocoClient(); loco.SetTimeout(3.0); loco.Init()
    time.sleep(0.5)

    log = EventLog("diag_fsm")
    prev = snapshot(loco)
    log.event("initial", **prev)

    if args.send is not None:
        confirm_safety(args, f"SetFsmId({args.send})")
        confirm_unverified_fsm(args.send)
        code = loco.SetFsmId(args.send)
        log.event("sent", fsm_id=args.send, code=code)

    t0 = time.time()
    while time.time() - t0 < args.watch:
        cur = snapshot(loco)
        if (cur["fsm_id"], cur["fsm_mode"], cur["mode_machine"]) != (prev["fsm_id"], prev["fsm_mode"], prev["mode_machine"]):
            log.event("changed", **cur)
        prev = cur
        time.sleep(0.1)
    log.event("final", **snapshot(loco))
    log.close()


if __name__ == "__main__":
    main()
