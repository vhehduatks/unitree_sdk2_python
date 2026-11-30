"""Step 0 (read-only, no motion): verify DDS + high-level services on the real G1.

Checks:
  1. rt/lowstate (unitree_hg)       -> joint/IMU state arrives
  2. rt/lf/odommodestate (20Hz)     -> odometry arrives (State Estimator >= 1.0.0.1)
  3. sport / arm / voice RPC        -> GetFsmId, GetActionList, GetVolume respond

Usage: python 00_check_connection.py <iface>
"""
import time

from unitree_sdk2py.core.channel import ChannelSubscriber
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_
from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient
from unitree_sdk2py.g1.arm.g1_arm_action_client import G1ArmActionClient
from unitree_sdk2py.g1.audio.g1_audio_client import AudioClient

from g1_common import base_parser, init_dds

received = {}


def main():
    args = base_parser(__doc__.splitlines()[0]).parse_args()
    init_dds(args)

    ChannelSubscriber("rt/lowstate", LowState_).Init(lambda m: received.setdefault("lowstate", m), 10)
    ChannelSubscriber("rt/lf/odommodestate", SportModeState_).Init(lambda m: received.setdefault("odom", m), 10)

    print("Listening for 3 s ...")
    time.sleep(3.0)
    ok_all = True

    if "lowstate" in received:
        s = received["lowstate"]
        print(f"[OK]   rt/lowstate          quat={[round(v, 3) for v in s.imu_state.quaternion]}")
    else:
        ok_all = False
        print("[FAIL] rt/lowstate          no data (check NIC name, IP 192.168.123.x/24, cable)")

    if "odom" in received:
        o = received["odom"]
        print(f"[OK]   rt/lf/odommodestate  pos={[round(v, 3) for v in o.position]}")
    else:
        print("[WARN] rt/lf/odommodestate  no data (needs State Estimator >= 1.0.0.1; IDL may differ by firmware)")

    loco = LocoClient(); loco.SetTimeout(3.0); loco.Init()
    code, fsm = loco.GetFsmId()
    print(f"[{'OK' if code == 0 else 'FAIL':4}] sport  GetFsmId        code={code} fsm_id={fsm}")
    ok_all &= code == 0

    arm = G1ArmActionClient(); arm.SetTimeout(3.0); arm.Init()
    code, actions = arm.GetActionList()
    print(f"[{'OK' if code == 0 else 'FAIL':4}] arm    GetActionList   code={code} actions={actions}")
    ok_all &= code == 0

    audio = AudioClient(); audio.SetTimeout(3.0); audio.Init()
    code, vol = audio.GetVolume()
    print(f"[{'OK' if code == 0 else 'FAIL':4}] voice  GetVolume       code={code} volume={vol}")
    ok_all &= code == 0

    print("\nRESULT:", "ALL OK" if ok_all else "SOME CHECKS FAILED")


if __name__ == "__main__":
    main()
