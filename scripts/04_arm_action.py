"""Predefined upper-body gestures via G1ArmActionClient.

Runs the action, waits, then 'release arm' (99) to return to the default pose.
If a call fails, check that the robot is in an FSM state that allows arm actions
(e.g. standing; see `01_posture.py ... standup`).

Usage:
  python 04_arm_action.py <iface> --list               # actions in SDK + robot's list
  python 04_arm_action.py <iface> "high wave"          # run one action
  python 04_arm_action.py <iface> "shake hand" --hold 5
"""
import time

from unitree_sdk2py.g1.arm.g1_arm_action_client import G1ArmActionClient, action_map

from g1_common import base_parser, init_dds, confirm_safety, check, EventLog


def main():
    p = base_parser("G1 predefined arm actions")
    p.add_argument("action", nargs="?", choices=sorted(k for k in action_map if k != "release arm"))
    p.add_argument("--hold", type=float, default=3.0, help="seconds before 'release arm'")
    p.add_argument("--list", action="store_true", help="print SDK action_map and robot GetActionList()")
    args = p.parse_args()
    init_dds(args)

    arm = G1ArmActionClient(); arm.SetTimeout(10.0); arm.Init()

    if args.list or not args.action:
        for name, aid in sorted(action_map.items(), key=lambda kv: kv[1]):
            print(f"  {aid:3d}  {name}")
        code, robot_list = arm.GetActionList()
        print("robot GetActionList():", code, robot_list)
        return

    confirm_safety(args, f"arm action '{args.action}'")
    log = EventLog("arm_action")
    try:
        log.event("action", name=args.action, id=action_map[args.action])
        check(arm.ExecuteAction(action_map[args.action]), args.action)
        time.sleep(args.hold)
    except KeyboardInterrupt:
        log.event("interrupted")
    finally:
        log.event("release_arm")
        check(arm.ExecuteAction(action_map["release arm"]), "release arm")
        log.close()


if __name__ == "__main__":
    main()
