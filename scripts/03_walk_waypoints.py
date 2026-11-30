"""Walking, method B: odometry-based (closed-loop) waypoints.

Subscribes rt/lf/odommodestate (20 Hz, State Estimator >= 1.0.0.1) and steers
toward each waypoint (metres, relative to the start pose, in the odom frame).
Stops if odometry goes stale for > 0.5 s. Ctrl+C stops the robot.

Note: uses unitree_go SportModeState_ like the official Python example. If no
odometry arrives, check which IDL your firmware publishes (C++ G1 uses unitree_hg).

Usage: python 03_walk_waypoints.py <iface>
"""
import math
import time

from unitree_sdk2py.core.channel import ChannelSubscriber
from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient

from g1_common import base_parser, init_dds, confirm_safety, clamp_velocity, EventLog

WAYPOINTS = [(1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]  # edit for your room
ARRIVE_TOL = 0.15      # m
TURN_IN_PLACE = 0.5    # rad: heading error above this -> rotate without moving forward
K_YAW = 1.2
STALE_SEC = 0.5

pose = {}


def on_odom(msg: SportModeState_):
    pose["x"], pose["y"] = msg.position[0], msg.position[1]
    pose["yaw"] = msg.imu_state.rpy[2]
    pose["stamp"] = time.monotonic()


def main():
    args = base_parser("G1 odometry waypoint walk").parse_args()
    init_dds(args)
    ChannelSubscriber("rt/lf/odommodestate", SportModeState_).Init(on_odom, 10)
    loco = LocoClient(); loco.SetTimeout(10.0); loco.Init()

    print("Waiting for odometry ...")
    t0 = time.time()
    while "x" not in pose:
        if time.time() - t0 > 5:
            raise SystemExit("No odometry on rt/lf/odommodestate (see note in docstring).")
        time.sleep(0.05)

    confirm_safety(args, f"waypoint walk {WAYPOINTS}")
    log = EventLog("walk_waypoints")
    x0, y0 = pose["x"], pose["y"]
    log.event("start_pose", x=x0, y=y0, yaw=pose["yaw"])
    try:
        for i, (gx, gy) in enumerate(WAYPOINTS):
            log.event("waypoint_start", idx=i, gx=gx, gy=gy)
            while True:
                if time.monotonic() - pose["stamp"] > STALE_SEC:
                    log.event("odom_stale_abort")
                    return
                dx, dy = gx + x0 - pose["x"], gy + y0 - pose["y"]
                dist = math.hypot(dx, dy)
                if dist < ARRIVE_TOL:
                    log.event("waypoint_reached", idx=i, x=pose["x"] - x0, y=pose["y"] - y0)
                    break
                err = math.atan2(dy, dx) - pose["yaw"]
                err = math.atan2(math.sin(err), math.cos(err))
                vx = 0.0 if abs(err) > TURN_IN_PLACE else min(0.3, dist)
                vx, _, wz = clamp_velocity(vx, 0.0, K_YAW * err)
                loco.Move(vx, 0.0, wz)
                time.sleep(0.05)
        log.event("route_done")
    except KeyboardInterrupt:
        log.event("interrupted")
    finally:
        loco.StopMove()
        log.event("stop")
        log.close()


if __name__ == "__main__":
    main()
