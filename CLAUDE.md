# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Context

Fork (`vhehduatks/unitree_sdk2_python`) of Unitree's Python SDK (`unitree_sdk2py`, CycloneDDS-based). Active work is on branch `g1-dev-env`, which adds G1 HCI-research material on top of upstream `master`. The sibling repo `../unitree_mujoco` (also on `g1-dev-env`) is the simulator these scripts run against.

The target robot is a **Unitree G1 EDU** (29 DoF, `unitree_hg` IDL). The G1 docs in this repo are written in Korean (UTF-8; read them with the Read tool, because PowerShell console output garbles them):
- `unitree_g1_guide.md`: overview and setup checklist, including working rules for Claude Code (below)
- `unitree_g1_simulator.md`: simulator usage, topics, joint table, mock sport service (written for macOS)
- `unitree_g1_windows_setup.md`: Windows setup (WSL2 recommended, native experimental). Section D covers the PyTorch walking-policy sim (`../unitree_mujoco/simulate_python/rl_policy_sim.py`), which needs no DDS and is verified on native Windows. Section D-6 covers arm gestures/pointing. The full user manual for that simulator is `../unitree_mujoco/simulator_manual.md`.
- `unitree_g1_real_robot_manual.md`: step-by-step real-robot procedure; Appendix A lists the G1 FSM IDs
- `scripts/README.md`: the HCI example scripts

### Working rules (from `unitree_g1_guide.md`)
- Before running any `sudo` command, and before any command that sends motion, gestures or voice to the **real robot**, ask the user. Only send it after the user confirms the area around the robot is safe.
- Go through the setup checklist one step at a time, and report the verification output after each step.
- In the simulator, high-level clients (`LocoClient`, `G1ArmActionClient`, `AudioClient`, `MotionSwitcherClient`) time out (`code=3102`). That is expected; don't "fix" it.

## Platform setup

Common: conda env `unitree` with **Python 3.10**. `cyclonedds==0.10.2` has wheels for it; other Python versions fail with "Could not locate cyclonedds". Then:
```bash
pip install -e .
pip install mujoco pygame   # for the simulator
python -c "import unitree_sdk2py; from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_; print('ok')"
```
On `g1-dev-env`, `utils/thread.py` `RecurrentThread` falls back to a `time.monotonic()` sleep loop when Linux-only `timerfd` can't be imported. That is what lets the SDK import on macOS and native Windows, so keep the fallback.

### macOS (the platform the docs were verified on)
- Simulator loopback interface: `lo0`. Real-robot NIC: e.g. `en5` (use `ifconfig`).
- Set the PC's wired IP to `192.168.123.222/24`. Allow Python through the macOS firewall.
- zsh treats `<iface>` as a redirect, so always pass a real name (`python 00_check_connection.py en5`).

### Windows (not yet verified on a Windows machine)
- **WSL2 + Ubuntu 22.04 (recommended).** It behaves as plain Linux:
  - Loopback is `lo`.
  - Keep clones under `~/unitree_ws`, not `/mnt/c`.
  - For the real robot, put `networkingMode=mirrored` in `%UserProfile%\.wslconfig`, allow Hyper-V firewall inbound traffic, then run `wsl --shutdown`. The robot NIC then appears as e.g. `eth1` (`ip -br a | grep 192.168.123`).
- **Native Windows (experimental).**
  - There is no `lo` adapter, and it is unknown how CycloneDDS accepts Windows adapter names.
  - `core/channel_config.py` writes the DDS log to `/tmp/cdds.LOG`. Change `OutputFile` if it errors.
  - Allow Python UDP traffic in Windows Defender.
  - `utils/crc.py` uses the slow pure-Python CRC, because the bundled `.so` files are Linux-only.

## Commands

There is no pytest suite. `unitree_sdk2py/test/` and `example/` are runnable scripts (e.g. `python unitree_sdk2py/test/crc/test_crc.py`, `python example/helloworld/publisher.py` + `subscriber.py`).

HCI scripts, run from `scripts/` (`<iface>` = `lo0` on macOS, `lo` on WSL, or the robot NIC):
```bash
python 00_check_connection.py <iface>          # read-only: state, odometry, sport/arm/voice service replies
python 01_posture.py <iface> damp|standup|lockstand|start|squat|sit|high|low
python 02_walk_timed.py <iface>                # ROUTE list
python 03_walk_waypoints.py <iface>            # WAYPOINTS relative to start; stops if odometry drops > 0.5 s
python 04_arm_action.py <iface> --list | "high wave"
python 05_audio.py <iface> volume 70 | led 0 255 0 | tts "Hello" | wav file.wav   # 16 kHz mono WAV
python 07_woz_console.py <iface>               # Wizard-of-Oz keyboard console (BEHAVIOURS map)
python diag_fsm.py <iface>                     # FSM / mode diagnostics
# 06_head_camera_pc2.py runs ON the robot's PC2 (ssh unitree@192.168.123.164)
```
- `lo`/`lo0` selects domain 1 (simulator) automatically; any other interface selects domain 0 (real robot). Override with `--domain`.
- In sim, the posture scripts need `../unitree_mujoco/simulate_python/mock_sport_service.py` running.
- Logs go to `scripts/logs/<name>_<timestamp>.jsonl` (git-ignored). `time` is wall clock (to sync with video) and `t` is seconds since start.

### Safety layers in the scripts (keep them when editing)
- Motion commands ask for a typed `yes`, which `--yes` skips.
- FSM IDs the SDK doesn't define (e.g. `lockstand` = assumed ID 4, or `diag_fsm.py --send <undefined>`) ask for a **second** `yes` that `--yes` cannot skip.
- `damp` never asks.
- `standup` is refused unless the FSM is 0/1, so a standing robot can't be damped and collapse.
- Velocity clamps are in `g1_common.py` (`MAX_VX=0.3`, `MAX_VY=0.2`, `MAX_VYAW=0.6`).
- Walking scripts always send `StopMove()` on exit or Ctrl+C.
- In a real emergency, the remote's damping takes priority over code.

## Architecture

- `core/channel.py`:
  - `ChannelFactoryInitialize(domain, nic)`: a process-wide singleton, so call it once.
  - `ChannelPublisher`/`ChannelSubscriber(topic, IdlType)`: `Init(handler, queueLen)` dispatches callbacks on a reader thread.
  - `core/channel_config.py` holds the CycloneDDS XML (NIC name substituted, or autodetect when it is empty).
- `idl/`: generated CycloneDDS dataclasses. `unitree_go` (quadrupeds, H1; 20 motors), `unitree_hg` (G1, H1-2, H2, AS2, R1; 35 motors), `unitree_api` (RPC envelope), and ROS-style `std_msgs`/`geometry_msgs`/…. Use the default constructors in `idl/default.py` (e.g. `unitree_hg_msg_dds__LowCmd_()`).
- `rpc/`: request/response over the topics `rt/api/<service>/request|response` (`core/channel_name.py`), with an optional lease. `rpc/server.py` is what the sim's mock sport service builds on.
- Per-robot high-level clients (`g1/loco`, `g1/arm`, `g1/audio`, `go2/sport`, `h1/loco`, `h2/loco`, `b2/*`, `comm/motion_switcher`, …):
  - each subclasses `rpc.client.Client`;
  - `*_api.py` defines the service name, API version and API IDs;
  - `Init()` registers each ID with `_RegistApi`, and methods JSON-encode params and call `_Call`/`_CallNoReply`.
  - To add an API: add the ID constant, register it, and add the method.
  - G1 posture changes are all `LocoClient.SetFsmId(id)`: 0 ZeroTorque, 1 Damp, 3 Sit, 500 Start (feet must be on the ground), 702 Lie2StandUp, 706 Squat2StandUp/StandUp2Squat (a toggle). Lock Stand has no G1 definition; 4 is assumed from H2/R1.
- `utils/crc.py`: the real robot drops a `LowCmd` without a valid CRC, so set `cmd.crc = CRC().Crc(cmd)` before every publish. It packs each IDL with a hard-coded `struct` format string, which must be updated if an IDL struct changes.
- `utils/thread.py` `RecurrentThread`: fixed-rate loop (timerfd on Linux, sleep fallback elsewhere).
- `scripts/g1_common.py`: shared argparse (iface positional, `--domain`, `--yes`), DDS init (loopback → domain 1), velocity clamps, JSONL logger.

### Sim-to-real convention
Simulator = domain 1 on loopback; real robot = domain 0 on the NIC wired to `192.168.123.x` (PC1 `.161` runs the loco/arm/voice services, PC2 `.164` is the Jetson with the RealSense camera). Official `example/g1/*` scripts use domain 0 and call `MotionSwitcherClient` first. To run one in sim, switch to `(1, loopback)` and remove the motion-switcher call. The sim bridge ignores `rt/arm_sdk`, so send arm control via `rt/lowcmd` there. Odometry for waypoints comes from `rt/lf/odommodestate` (type `unitree_go` `SportModeState_`; not yet verified on hardware).
