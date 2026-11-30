"""Wizard-of-Oz console: one key per robot behaviour, every command logged with a timestamp.

Edit BEHAVIOURS below to match your study conditions. Velocity keys send a
single Move() which the robot holds for ~1 s, so press repeatedly (or hold) to keep moving.

Usage: python 07_woz_console.py <iface>
"""
import time

from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient
from unitree_sdk2py.g1.arm.g1_arm_action_client import G1ArmActionClient, action_map
from unitree_sdk2py.g1.audio.g1_audio_client import AudioClient

from g1_common import base_parser, init_dds, confirm_safety, clamp_velocity, check, EventLog


def main():
    args = base_parser("G1 Wizard-of-Oz console").parse_args()
    init_dds(args)
    loco = LocoClient(); loco.SetTimeout(10.0); loco.Init()
    arm = G1ArmActionClient(); arm.SetTimeout(10.0); arm.Init()
    audio = AudioClient(); audio.SetTimeout(10.0); audio.Init()

    def move(vx, vy, wz):
        return lambda: loco.Move(*clamp_velocity(vx, vy, wz))

    def gesture(name, hold=3.0):
        def run():
            check(arm.ExecuteAction(action_map[name]), name)
            time.sleep(hold)
            check(arm.ExecuteAction(action_map["release arm"]), "release arm")
        return run

    def say(text, led=(0, 255, 0)):
        def run():
            audio.LedControl(*led)
            check(audio.TtsMaker(text, 0), "TtsMaker")
        return run

    # key: (label, action)
    BEHAVIOURS = {
        "w": ("forward 0.3 m/s", move(0.3, 0, 0)),
        "s": ("backward 0.2 m/s", move(-0.2, 0, 0)),
        "a": ("turn left", move(0, 0, 0.5)),
        "d": ("turn right", move(0, 0, -0.5)),
        " ": ("STOP", loco.StopMove),
        "1": ("greet: high wave", gesture("high wave")),
        "2": ("offer handshake", gesture("shake hand", hold=5.0)),
        "3": ("praise: clap", gesture("clap")),
        "4": ("refuse: reject", gesture("reject")),
        "5": ("say hello", say("Hello, nice to meet you.")),
        "6": ("say goodbye", say("Thank you. Goodbye.")),
        "b": ("LED blue (idle)", lambda: audio.LedControl(0, 0, 255)),
        "z": ("DAMP (soft e-stop)", lambda: loco.SetFsmId(1)),
    }

    confirm_safety(args, "Wizard-of-Oz console (walking, gestures, speech)")
    log = EventLog("woz")
    print("\nKeys:")
    for k, (label, _) in BEHAVIOURS.items():
        print(f"  [{'space' if k == ' ' else k}] {label}")
    print("  [m] add a free-text marker to the log   [q] quit (stops robot)\n")

    try:
        while True:
            key = input("> ")
            key = " " if key == " " else key.strip().lower()[:1]
            if key == "q":
                break
            if key == "m":
                log.event("marker", note=input("note: "))
                continue
            if key not in BEHAVIOURS:
                print("unknown key")
                continue
            label, action = BEHAVIOURS[key]
            log.event("command", key=key, label=label)
            action()
    except (KeyboardInterrupt, EOFError):
        log.event("interrupted")
    finally:
        loco.StopMove()
        log.event("stop")
        log.close()


if __name__ == "__main__":
    main()
