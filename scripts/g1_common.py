"""Shared helpers for the G1 HCI example scripts.

- DDS initialization (real robot: domain 0 + NIC name)
- Interactive safety confirmation before any motion
- Velocity clamping
- JSONL event log with timestamps (for HCI condition comparison / video coding)
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime

from unitree_sdk2py.core.channel import ChannelFactoryInitialize

# Conservative limits for first tests (guide: start at <= 0.3 m/s on a gantry)
MAX_VX = 0.3     # m/s forward/backward
MAX_VY = 0.2     # m/s lateral
MAX_VYAW = 0.6   # rad/s

# Override with G1_LOG_DIR (e.g. for simulator/dev tests) so real experiment logs stay untouched.
LOG_DIR = os.environ.get("G1_LOG_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")


def base_parser(description: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=description)
    p.add_argument("iface", help="NIC connected to the robot (e.g. enp3s0, en5, eth1). Check with `ip a` / `ifconfig`.")
    p.add_argument("--domain", type=int, default=None,
                   help="DDS domain id. Default: 1 for loopback (lo/lo0 = simulator), 0 otherwise (real robot)")
    p.add_argument("--yes", action="store_true", help="skip the interactive safety prompt (only when an operator holds the remote)")
    return p


LOOPBACK = ("lo", "lo0")


def init_dds(args) -> None:
    """Resolve the domain (loopback -> simulator domain 1) and initialize DDS."""
    args.is_sim = args.iface in LOOPBACK
    if args.domain is None:
        args.domain = 1 if args.is_sim else 0
    elif args.is_sim and args.domain == 0:
        print("[WARN] loopback interface with domain 0: the simulator uses domain 1 (config.py DOMAIN_ID).")
    target = "SIMULATOR" if args.is_sim else "REAL ROBOT"
    print(f"[DDS] domain {args.domain} / {args.iface} ({target})")
    ChannelFactoryInitialize(args.domain, args.iface)


def confirm_safety(args, what: str) -> None:
    """Abort unless the operator explicitly confirms the area is safe."""
    if args.yes:
        return
    print("=" * 60)
    print(f"[SAFETY] About to send to the {'SIMULATOR' if getattr(args, 'is_sim', False) else 'REAL robot'}: {what}")
    print("  - Robot is on a gantry or the area is clear of people/obstacles")
    print("  - An operator holds the remote controller (damping = emergency stop)")
    print("=" * 60)
    if input("Type 'yes' to continue: ").strip().lower() != "yes":
        print("Aborted.")
        sys.exit(1)


# FSM ids defined by the G1 SDK (unitree_sdk2py/g1/loco/g1_loco_client.py).
# Anything else (e.g. lock stand) is NOT defined for G1 and needs a second confirmation.
SDK_FSM_IDS = {
    0: "ZeroTorque",
    1: "Damp",
    3: "Sit",
    500: "Start (main operation control)",
    702: "Lie2StandUp",
    706: "Squat2StandUp / StandUp2Squat",
}


def confirm_unverified_fsm(fsm_id: int) -> None:
    """Second, non-skippable confirmation for FSM ids the G1 SDK does not define.

    Deliberately ignores --yes: an unknown id may put the robot in an unexpected state.
    """
    if fsm_id in SDK_FSM_IDS:
        return
    print("!" * 60)
    print(f"[UNVERIFIED] FSM id {fsm_id} is NOT defined in the G1 SDK.")
    print("  Its behaviour on this firmware is unknown. Only continue if you have")
    print("  confirmed this id with diag_fsm.py (e.g. by watching the remote controller).")
    print("!" * 60)
    if input(f"Type 'yes' again to send FSM {fsm_id}: ").strip().lower() != "yes":
        print("Aborted.")
        sys.exit(1)


def clamp(v: float, lim: float) -> float:
    return max(-lim, min(lim, v))


def clamp_velocity(vx: float, vy: float, vyaw: float):
    return clamp(vx, MAX_VX), clamp(vy, MAX_VY), clamp(vyaw, MAX_VYAW)


def check(code, what: str) -> bool:
    """RPC calls return 0 on success. 3104 etc. usually means timeout / no service."""
    if code == 0:
        return True
    print(f"[WARN] {what} failed: code={code}")
    return False


class EventLog:
    """Append-only JSONL log: one line per event with wall-clock and monotonic time."""

    def __init__(self, name: str):
        os.makedirs(LOG_DIR, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = os.path.join(LOG_DIR, f"{name}_{stamp}.jsonl")
        self._f = open(self.path, "a", encoding="utf-8")
        self._t0 = time.monotonic()
        print(f"[LOG] {self.path}")

    def event(self, kind: str, **data) -> None:
        rec = {
            "time": datetime.now().isoformat(timespec="milliseconds"),
            "t": round(time.monotonic() - self._t0, 3),
            "event": kind,
            **data,
        }
        self._f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self._f.flush()
        print(f"[{rec['t']:8.3f}] {kind} {data if data else ''}")

    def close(self) -> None:
        self._f.close()
