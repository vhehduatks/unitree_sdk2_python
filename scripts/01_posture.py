"""Posture / FSM commands: damp, standup, sit, squat, lie2stand, high, low.

Two ways to get standing:
  A) robot hanging on a gantry (no squat motion):
       damp -> lockstand (legs straighten, no balance) -> lower until feet touch -> start
  B) robot squatting on the floor:
       damp -> standup

  - damp     : FSM 1   motors damped (safe state; also the remote's e-stop)
  - lockstand: FSM --lock-id (default 4, UNVERIFIED -- confirm with diag_fsm.py first)
  - start    : FSM 500 main operation control (balance + walking). Feet must touch the floor.
  - standup  : Damp, wait 0.5 s, then Squat2StandUp (FSM 706). Needs a squatting robot.
  - squat    : StandUp2Squat (FSM 706, toggles back to squat)
  - sit      : FSM 3
  - lie2stand: FSM 702, ONLY when lying on its back on a hard, flat floor
  - high/low : stand height

Usage: python 01_posture.py <iface> {damp,lockstand,start,standup,squat,sit,lie2stand,high,low}
       python 01_posture.py <iface> lockstand --lock-id 4
"""
import time

from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient

from g1_common import base_parser, init_dds, confirm_safety, confirm_unverified_fsm, check, EventLog

FSM = {"damp": 1, "sit": 3, "squat": 706, "lie2stand": 702, "start": 500}
WATCH_SEC = 3.0  # how long to watch for the FSM transition after a command


def main():
    p = base_parser("G1 posture commands")
    p.add_argument("cmd", choices=["damp", "lockstand", "start", "standup", "squat", "sit", "lie2stand", "high", "low"])
    p.add_argument("--lock-id", type=int, default=4, help="FSM id of 'lock stand' on your firmware (verify with diag_fsm.py)")
    args = p.parse_args()
    init_dds(args)
    FSM["lockstand"] = args.lock_id

    loco = LocoClient(); loco.SetTimeout(10.0); loco.Init()
    log = EventLog("posture")
    code, fsm_before = loco.GetFsmId()
    log.event("fsm_before", code=code, fsm_id=fsm_before)
    if code != 0:
        log.event("no_service", code=code)
        log.close()
        hint = ("start unitree_mujoco.py AND mock_sport_service.py (domain 1)" if args.is_sim
                else "check cable / IP 192.168.123.x / NIC name, and run 00_check_connection.py")
        raise SystemExit(f"[ERROR] sport service did not answer (code={code}) on domain {args.domain} / {args.iface}: {hint}")

    # standup sends Damp first: on a robot that is already standing (e.g. FSM 500) the legs
    # would go limp and it would collapse. Only allow it from the damped / zero-torque state.
    if args.cmd == "standup" and fsm_before not in (0, 1):
        log.event("refused", reason="standup requires FSM 0/1", fsm_id=fsm_before)
        log.close()
        raise SystemExit(f"[REFUSED] standup only runs from damp/zero-torque (FSM 0/1); current FSM is {fsm_before}.")

    if args.cmd != "damp":  # damping is the safe state; never block it behind a prompt
        confirm_safety(args, f"posture '{args.cmd}'")
    if args.cmd in FSM:
        confirm_unverified_fsm(FSM[args.cmd])  # 2nd prompt for ids not defined in the G1 SDK

    if args.cmd == "standup":
        log.event("damp")
        check(loco.SetFsmId(1), "Damp")
        time.sleep(0.5)
        log.event("squat2standup")
        check(loco.SetFsmId(706), "Squat2StandUp")
    elif args.cmd in ("high", "low"):
        log.event(f"{args.cmd}_stand")
        check(loco.SetStandHeight((1 << 32) - 1 if args.cmd == "high" else 0), f"{args.cmd} stand")
    else:
        log.event(args.cmd, fsm_id=FSM[args.cmd])
        check(loco.SetFsmId(FSM[args.cmd]), args.cmd)

    # Watch for the transition instead of a single check (some transitions take time)
    last, t0 = fsm_before, time.time()
    while time.time() - t0 < WATCH_SEC:
        code, fsm = loco.GetFsmId()
        if fsm != last:
            log.event("fsm_changed", code=code, fsm_id=fsm)
            last = fsm
        time.sleep(0.1)
    log.event("fsm_now", fsm_id=last)
    if args.cmd in FSM and last != FSM[args.cmd]:
        print(f"[WARN] FSM is {last}, expected {FSM[args.cmd]}: the robot did not accept the transition "
              f"in this state (posture / feet contact / mode). See diag_fsm.py.")
    log.close()


if __name__ == "__main__":
    main()
