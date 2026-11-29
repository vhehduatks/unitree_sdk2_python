# G1 개발 환경 설치 가이드 (Windows)

기준일: 2026-11-29 · 관련 문서: [unitree_g1_guide.md](unitree_g1_guide.md), [unitree_g1_simulator.md](unitree_g1_simulator.md)

---

## 0. 어떤 방식으로 설치할까

| 방식 | 권장 | 시뮬레이터 | 실물 로봇 | 비고 |
| --- | --- | --- | --- | --- |
| **A. WSL2 + Ubuntu 22.04** | ✅ 권장 | 동작 (WSLg로 창 표시) | 동작 (mirrored 네트워크 필요) | 원본 가이드(Ubuntu)와 명령이 같다. SDK 수정 불필요 |
| B. 네이티브 Windows (conda) | 실험적 | 패키지는 설치됨, 동작 미검증 | 미검증 | DDS 인터페이스 이름·경로 문제 가능 |
| C. 네이티브 Ubuntu PC (듀얼부팅) | 실물 실험용 최선 | 동작 | 가장 안정적 | 장시간·실물 실험에 권장 |

> **검증 범위**: 이 문서의 명령은 macOS에서 구성·검증한 환경(conda env `unitree`, Python 3.10)을 기준으로 Windows/WSL2에 맞게 옮긴 것이며, **Windows 기기에서 직접 실행해 보지는 않았다.** 다음 항목은 확인했다.
> - PyPI에 `cyclonedds==0.10.2`, `mujoco 3.17.0`, `pygame 2.6.1`의 `win_amd64`(cp310) wheel과 `cyclonedds` Linux x86_64 wheel이 있다. 소스 빌드가 필요 없다.
> - SDK의 `RecurrentThread`는 Linux 전용 `timerfd`를 쓴다. WSL2(Linux)에서는 그대로 동작하고, 네이티브 Windows에서는 로컬 수정한 대체 타이머가 쓰인다.

---

## A. WSL2 + Ubuntu 22.04 (권장)

### A-1. 요구 사항

- Windows 11 (WSLg 기본 포함, MuJoCo 창 표시에 필요). Windows 10은 GUI 표시가 번거로우므로 권장하지 않는다.
- 실물 로봇 연결까지 하려면 **Windows 11 22H2 이상** (mirrored 네트워킹 모드).
- GPU 드라이버를 최신으로 업데이트해 두면 WSLg OpenGL 성능이 좋다(필수는 아님).

### A-2. WSL2와 Ubuntu 설치 (PowerShell, 관리자 권한)

```powershell
wsl --install -d Ubuntu-22.04
# 재부팅 후 Ubuntu 창이 뜨면 사용자 이름/비밀번호 설정
wsl --update
wsl -l -v          # VERSION 이 2 인지 확인
```

### A-3. Ubuntu 안에서 기본 패키지

이하 명령은 모두 **Ubuntu(WSL) 터미널**에서 실행한다.

```bash
sudo apt update
sudo apt install -y git wget libglfw3-dev libgl1-mesa-dri mesa-utils
glxinfo -B | grep "OpenGL renderer"    # WSLg 그래픽 확인 (D3D12 또는 llvmpipe)
```

### A-4. conda 설치 (Miniforge)

```bash
cd ~
wget https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh
bash Miniforge3-Linux-x86_64.sh -b -p ~/miniforge3
~/miniforge3/bin/conda init bash
exec bash
conda --version
```

### A-5. conda env 생성과 SDK 설치

```bash
conda create -y -n unitree -c conda-forge python=3.10 pip
conda activate unitree

mkdir -p ~/unitree_ws && cd ~/unitree_ws
git clone https://github.com/unitreerobotics/unitree_sdk2_python.git
cd unitree_sdk2_python && pip install -e . && cd ..
pip install mujoco pygame
```

검증:

```bash
python -c "import unitree_sdk2py, cyclonedds; from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_; print('sdk ok')"
python -c "import mujoco; print('mujoco', mujoco.__version__)"
```

> 저장소는 Windows 드라이브(`/mnt/c/...`)가 아니라 **WSL 홈(`~`) 아래**에 둔다. `/mnt/c`는 파일 접근이 느리고 권한 문제가 생긴다. Windows 탐색기에서는 `\\wsl$\Ubuntu-22.04\home\<사용자>\unitree_ws`로 열 수 있고, VS Code는 "WSL" 확장으로 연결한다.

### A-6. unitree_mujoco 설치와 G1 설정

```bash
cd ~/unitree_ws
git clone https://github.com/unitreerobotics/unitree_mujoco.git
cd unitree_mujoco/simulate_python

sed -i -e 's/^ROBOT = "go2"/ROBOT = "g1"/' \
       -e 's/^USE_JOYSTICK = 1/USE_JOYSTICK = 0/' \
       -e 's/^ENABLE_ELASTIC_BAND = False/ENABLE_ELASTIC_BAND = True/' config.py
head -12 config.py

# mujoco 3.x에는 mujoco.glfw가 없어 로프 키(7/8/9)를 누르면 시뮬레이터가 멈춘다 → 키 코드를 ASCII로 교체
sed -i -e '/glfw = mujoco.glfw.glfw/d' \
       -e 's/key == glfw.KEY_7/key == ord("7")/' \
       -e 's/key == glfw.KEY_8/key == ord("8")/' \
       -e 's/key == glfw.KEY_9/key == ord("9")/' unitree_sdk2py_bridge.py
grep -n 'ord("' unitree_sdk2py_bridge.py      # 3줄이 나오면 적용 완료
```

> 네이티브 Windows(B)에서는 `sed`가 없으므로 `unitree_sdk2py_bridge.py`의 `MujuocoKeyCallback`을 편집기로 같은 내용으로 고친다.

| 설정 | 값 | 비고 |
| --- | --- | --- |
| `ROBOT` | `"g1"` | |
| `DOMAIN_ID` | `1` | 기본값 그대로 |
| `INTERFACE` | `"lo"` | **WSL2는 Linux이므로 `lo` 그대로** (macOS만 `lo0`) |
| `USE_JOYSTICK` | `0` | 게임패드를 WSL에서 쓰려면 usbipd가 필요하므로 기본 0 |
| `ENABLE_ELASTIC_BAND` | `True` | 키 9/7/8로 로프 조작 |

### A-7. G1용 연결 테스트 스크립트 만들기

원본 `test/test_unitree_sdk2.py`는 Go2용(`unitree_go`)이다. G1은 `unitree_hg`를 쓰므로 아래 파일을 만든다.

```bash
cat > test/test_unitree_sdk2_g1.py <<'EOF'
"""G1 low-level connection test for unitree_mujoco (unitree_hg IDL)."""
import sys, time, platform
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.utils.crc import CRC

G1_NUM_MOTOR = 29
state = {}

if __name__ == "__main__":
    iface = sys.argv[1] if len(sys.argv) > 1 else ("lo0" if platform.system() == "Darwin" else "lo")
    ChannelFactoryInitialize(1, iface)
    ChannelSubscriber("rt/lowstate", LowState_).Init(lambda m: state.update(msg=m), 10)
    pub = ChannelPublisher("rt/lowcmd", LowCmd_); pub.Init()
    crc = CRC()

    print(f"Waiting for rt/lowstate on domain 1 / {iface} ...")
    t0 = time.time()
    while "msg" not in state:
        if time.time() - t0 > 5:
            sys.exit("FAIL: no LowState received. Is the simulator (ROBOT='g1') running?")
        time.sleep(0.05)
    q_hold = [state["msg"].motor_state[i].q for i in range(G1_NUM_MOTOR)]
    print("OK: LowState received")

    cmd = unitree_hg_msg_dds__LowCmd_()
    last = 0.0
    while True:
        for i in range(G1_NUM_MOTOR):
            m = cmd.motor_cmd[i]
            m.mode, m.q, m.dq, m.tau, m.kp, m.kd = 1, q_hold[i], 0.0, 0.0, 40.0, 1.0
        cmd.crc = crc.Crc(cmd)
        pub.Write(cmd)
        if time.time() - last > 1.0:
            s = state["msg"]
            print("quat:", [round(v, 3) for v in s.imu_state.quaternion],
                  "acc:", [round(v, 2) for v in s.imu_state.accelerometer],
                  "| L_hip_pitch q:", round(s.motor_state[0].q, 3))
            last = time.time()
        time.sleep(0.002)
EOF
```

### A-8. 실행과 확인

```bash
# 터미널 1 (Ubuntu)
conda activate unitree && cd ~/unitree_ws/unitree_mujoco/simulate_python
python ./unitree_mujoco.py              # Linux/WSL은 mjpython 불필요

# 터미널 2 (Ubuntu)
conda activate unitree && cd ~/unitree_ws/unitree_mujoco/simulate_python
python test/test_unitree_sdk2_g1.py
```

정상이면 G1 창이 Windows 바탕화면에 뜨고, 터미널 2에 `OK: LowState received`와 `acc: [..., ..., 9.8]`이 출력된다. 뷰어 조작, 토픽, 관절 인덱스는 [unitree_g1_simulator.md](unitree_g1_simulator.md)를 참고한다(모든 명령에서 `mjpython` → `python`, `lo0` → `lo`로 바꿔 읽는다).

### A-9. (실물 로봇) WSL2 네트워크 설정

WSL2 기본 NAT 모드에서는 DDS 멀티캐스트가 로봇까지 가지 않는다. **mirrored 모드**로 바꾼다.

1. Windows 쪽 `%UserProfile%\.wslconfig` 파일을 만들거나 수정한다.

   ```ini
   [wsl2]
   networkingMode=mirrored
   ```

2. PowerShell(관리자)에서 Hyper-V 방화벽의 인바운드를 허용하고 WSL을 재시작한다.

   ```powershell
   Set-NetFirewallHyperVVMSetting -Name '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -DefaultInboundAction Allow
   wsl --shutdown
   ```

3. Windows "네트워크 연결"에서 로봇과 연결한 유선 랜카드의 IPv4를 `192.168.123.222`, 서브넷 `255.255.255.0`으로 고정한다.
4. Ubuntu에서 해당 랜카드 이름을 확인하고 통신을 확인한다.

   ```bash
   ip -br a | grep 192.168.123      # 예: eth1  UP  192.168.123.222/24
   ping -c 3 192.168.123.164        # PC2 (EDU)
   ```

5. 스크립트에는 이 이름을 넘긴다: `python script.py eth1`

> 실물 로봇에 명령을 보내기 전에 [unitree_g1_guide.md](unitree_g1_guide.md)의 "HCI 연구 적용 체크리스트"(현수대, 리모컨 비상정지, 0.3m/s 이하)를 먼저 확인한다. 장시간 실물 실험은 네이티브 Ubuntu PC(방식 C)를 권장한다.

---

## B. 네이티브 Windows (실험적, 미검증)

WSL을 쓸 수 없을 때만 시도한다. 필요한 패키지는 모두 wheel로 설치되지만, 아래 항목은 실제 Windows에서 확인해야 한다.

### B-1. 설치 (Miniforge Prompt)

1. [Miniforge](https://github.com/conda-forge/miniforge) Windows x86_64 설치 파일을 받아 설치한다.
2. 시작 메뉴의 **Miniforge Prompt**를 연다.

```bat
conda create -y -n unitree -c conda-forge python=3.10 pip git
conda activate unitree
mkdir %USERPROFILE%\unitree_ws && cd %USERPROFILE%\unitree_ws
git clone https://github.com/unitreerobotics/unitree_sdk2_python.git
cd unitree_sdk2_python && pip install -e . && cd ..
pip install mujoco pygame
git clone https://github.com/unitreerobotics/unitree_mujoco.git
```

### B-2. 필요한 SDK 수정

공식 SDK의 `unitree_sdk2py/utils/thread.py`는 Linux 전용 `timerfd`를 import하므로 Windows에서는 SDK import가 실패한다. 이 저장소의 로컬 수정(대체 타이머, 아직 커밋 안 됨)을 같은 파일에 적용해야 한다. 수정 내용은 `timerfd` import를 `try/except Exception`으로 감싸고, 실패하면 `time.monotonic()` 기반 주기 루프를 쓰는 것이다.

### B-3. 알려진 위험 요소

| 항목 | 내용 | 대응 |
| --- | --- | --- |
| 네트워크 인터페이스 이름 | Windows에는 `lo`가 없다. CycloneDDS가 Windows 어댑터 이름("이더넷" 등)을 어떻게 인식하는지 확인되지 않았다 | `config.py`의 `INTERFACE`와 스크립트 인자에 어댑터 이름을 넣어 시도해 본다 |
| 로그 경로 | SDK의 DDS 설정이 추적 로그를 `/tmp/cdds.LOG`에 쓴다 | 오류가 나면 `unitree_sdk2py/core/channel_config.py`의 `OutputFile` 경로를 Windows 경로로 바꾼다 |
| 방화벽 | Windows Defender가 Python의 UDP 통신을 막을 수 있다 | 첫 실행 때 뜨는 방화벽 팝업에서 "개인 네트워크" 허용 |
| 뷰어 | Windows에서는 `python ./unitree_mujoco.py`로 실행한다(`mjpython` 불필요) | |

---

## 문제 해결 (공통)

| 증상 | 원인 / 해결 |
| --- | --- |
| WSL에서 MuJoCo 창이 안 뜸 | Windows 11, `wsl --update` 확인. `echo $DISPLAY`가 `:0`인지 확인. 렌더링이 깨지면 `export LIBGL_ALWAYS_SOFTWARE=1` 후 재실행 |
| `Could not locate cyclonedds` | `cyclonedds==0.10.2` wheel이 없는 Python 버전이다. **Python 3.10** env를 사용한다 |
| `FAIL: no LowState received` | 시뮬레이터 미실행, `ROBOT` ≠ `"g1"`, 또는 도메인·인터페이스 불일치 (`1` / `lo`) |
| `LocoClient`, `AudioClient` 등이 타임아웃 | 정상. 시뮬레이터에는 고수준 서비스가 없다 |
| 실물 로봇 `ping`은 되는데 DDS가 안 됨 | WSL이 NAT 모드인 경우. A-9의 mirrored 설정과 Hyper-V 방화벽 설정을 확인한다 |
| `timerfd_create` 관련 오류 (네이티브 Windows) | B-2의 SDK 수정을 적용한다 |
