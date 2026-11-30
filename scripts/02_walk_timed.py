"""Walking, method A: time-based (open-loop) route.

Simple but slip/drift accumulates; fine for pilot runs and 2-3 m paths.
Each segment is (vx m/s, vy m/s, vyaw rad/s, duration s); velocities are clamped
to g1_common.MAX_*. Ctrl+C stops the robot immediately.

Usage: python 02_walk_timed.py <iface>
"""
import time

from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient

from g1_common import base_parser, init_dds, confirm_safety, clamp_velocity, EventLog

# Edit this route for your experiment.
ROUTE = [
    (0.3, 0.0, 0.0, 4.0),   # ~1.2 m forward
    (0.0, 0.0, 0.5, 3.1),   # ~90 deg left turn
    (0.3, 0.0, 0.0, 3.0),   # ~0.9 m forward
]
RESEND_HZ = 10  # Move() without continous_move is valid for 1 s, so resend in a loop


def main():
    args = base_parser("G1 timed route walk").parse_args()
    init_dds(args)
    loco = LocoClient(); loco.SetTimeout(10.0); loco.Init()

    confirm_safety(args, f"timed walk, {len(ROUTE)} segments")
    log = EventLog("walk_timed")
    try:
        for i, (vx, vy, wz, dur) in enumerate(ROUTE):
            vx, vy, wz = clamp_velocity(vx, vy, wz)
            log.event("segment_start", idx=i, vx=vx, vy=vy, vyaw=wz, duration=dur)
            t0 = time.time()
            while time.time() - t0 < dur:
                loco.Move(vx, vy, wz)
                time.sleep(1.0 / RESEND_HZ)
        log.event("route_done")
    except KeyboardInterrupt:
        log.event("interrupted")
    finally:
        loco.StopMove()
        log.event("stop")
        log.close()


if __name__ == "__main__":
    main()
