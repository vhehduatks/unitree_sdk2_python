# G1 개발 환경 설치 가이드 (Windows)

기준일: 2026-11-29 · 관련 문서: [unitree_g1_guide.md](unitree_g1_guide.md), [unitree_g1_simulator.md](unitree_g1_simulator.md)

---

## 0. 어떤 방식으로 설치할까

| 방식 | 권장 | 시뮬레이터 | 실물 로봇 | 비고 |
| --- | --- | --- | --- | --- |
| **A. WSL2 + Ubuntu 22.04** | ✅ 권장 | 동작 (WSLg로 창 표시) | 동작 (mirrored 네트워크 필요) | 원본 가이드(Ubuntu)와 명령이 같다. SDK 수정 불필요 |
| B. 네이티브 Windows (conda) | 실험적 | 패키지는 설치됨, 동작 미검증 | 미검증 | DDS 인터페이스 이름·경로 문제 가능 |
| C. 네이티브 Ubuntu PC (듀얼부팅) | 실물 실험용 최선 | 동작 | 가장 안정적 | 장시간·실물 실험에 권장 |
| D. 네이티브 Windows + PyTorch 보행 정책 | 걷기 시뮬레이션용 | **Windows에서 검증됨** (DDS 없음) | 해당 없음 | 학습된 RL 정책으로 G1(29/12자유도)을 걷게 한다. 아래 D 섹션 |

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

## D. PyTorch 보행 정책 시뮬레이션 (네이티브 Windows, 검증됨)

시뮬레이터에는 실물 G1의 보행 서비스가 없어서 `LocoClient`로는 걷지 않는다. 대신 Unitree가 공개한 **학습된 RL 보행 정책**을 PyTorch로 불러 MuJoCo의 G1을 직접 걷게 한다. 물리·PD 제어·정책 추론이 한 프로세스에서 돌고 **DDS를 쓰지 않으므로** 네이티브 Windows의 인터페이스 문제(B-3)와 무관하다.

정책은 두 가지가 들어 있다.

| `--model` | 정책 출처 | 로봇 모델 | 제어 관절 | 관측 | 명령 범위 (전진 / 옆 / 회전) |
| --- | --- | --- | --- | --- | --- |
| `29dof` (기본) | `unitree_rl_lab` "Unitree-G1-29dof-Velocity" (Apache-2.0) | `scene_29dof.xml` (실물과 같은 29자유도) | 29개 전부 (다리·허리·팔) | 96개 × 최근 5스텝 = 480 | -0.4~1.0 m/s / ±0.3 m/s / ±0.2 rad/s |
| `12dof` | `unitree_rl_gym` `motion.pt` (BSD-3) | `scene_12dof.xml` (상체 고정) | 다리 12개 | 47 (보행 위상 포함) | -0.6~1.0 m/s / ±0.5 m/s / ±1.0 rad/s |

> 검증: 2026-12-07, Windows 11, conda env `unitree`(Python 3.10.22), `torch 2.14.1+cpu`, `onnxruntime 1.23.2`, `mujoco 3.17.0`. 헤드리스 15초 실행 결과(측정값은 시작 2초 이후 평균):
>
> | 모델 | 명령 | 측정 | 결과 |
> | --- | --- | --- | --- |
> | 29dof | 전진 0.5 m/s | 0.48 m/s, 6.9 m 이동 | 넘어지지 않음, 골반 약 0.78 m |
> | 29dof | 전진 1.0 m/s | 0.95 m/s | 넘어지지 않음 |
> | 29dof | 옆 0.3 m/s | 0.24 m/s | 넘어지지 않음 |
> | 29dof | 전진 0.3 + 회전 0.2 rad/s | 0.27 m/s, 0.14 rad/s | 넘어지지 않음 |
> | 29dof | 후진 0.4 m/s | 0.33 m/s | 넘어지지 않음 |
> | 29dof | 명령 0 | 제자리 | 넘어지지 않음 |
> | 12dof | 전진 0.5 m/s | 0.48 m/s | 넘어지지 않음, 골반 약 0.77 m |
>
> 29dof 정책은 PyTorch(`.pt`)와 onnxruntime(`.onnx`)의 결과가 같았다. 뷰어 모드는 오류 없이 실행·종료까지 확인했다(키 조작은 사람이 직접 확인 필요).

### D-1. 설치 (Anaconda Prompt 또는 PowerShell)

```bat
conda create -y -n unitree -c conda-forge python=3.10 pip
conda activate unitree
pip install mujoco pygame pyyaml numpy
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install onnxruntime          :: 선택: .onnx 정책을 그대로 쓰거나 변환 결과를 확인할 때
```

- 정책이 작아서 **CPU 버전 torch로 충분**하고, 배치 1 추론은 CPU가 오히려 빠르다(29dof 실시간 대비 약 20배). GPU로 돌리려면 CUDA 버전 torch를 설치하고(`--index-url https://download.pytorch.org/whl/cu121` 등) `--device cuda`를 붙인다.
- 이 기능만 쓸 때는 `unitree_sdk2_python` 설치가 필요 없다(DDS 미사용).

### D-2. 실행

```bat
cd unitree_mujoco\simulate_python
python rl_policy_sim.py                      :: 29자유도 + 뷰어 + 키보드 조작
python rl_policy_sim.py --model 12dof        :: 12자유도 정책
python rl_policy_sim.py --cmd 0.5 0 0        :: 0.5 m/s로 앞으로 걷기 시작
python rl_policy_sim.py --gamepad            :: 게임패드: 왼쪽 스틱 = 전후/좌우, 오른쪽 스틱 x = 회전
python rl_policy_sim.py --headless --duration 10 --cmd 0.5 0 0   :: 창 없이 자가 점검 (넘어지면 종료 코드 1)
python rl_policy_sim.py --policy policies\g1_29dof\velocity\v0\exported\policy.onnx   :: onnxruntime으로 실행
```

macOS에서는 `python` 대신 `mjpython rl_policy_sim.py`로 실행한다.

29dof는 시작할 때 로봇을 정책의 기본 자세(무릎·팔꿈치를 살짝 굽힌 자세)로 놓고 0.5초 동안 그 자세를 유지한 뒤 정책으로 넘어간다.

### D-3. 뷰어 키 (창을 먼저 클릭)

| 키 | 동작 |
| --- | --- |
| `↑` / `↓` 또는 숫자패드 `8` / `2` | 전진 / 후진 속도 +/- 0.1 m/s |
| `←` / `→` 또는 숫자패드 `4` / `6` | 좌회전 / 우회전 (29dof 0.05 rad/s, 12dof 0.2 rad/s 단위) |
| `,` / `.` 또는 숫자패드 `7` / `9` | 좌 / 우 옆걸음 |
| `Home` 또는 숫자패드 `5` | 정지 (명령 0) |
| `Backspace` | 초기 상태로 리셋 (로봇 자세와 정책 상태를 함께 초기화) |

명령 범위는 위 표와 같고 범위 밖으로는 올라가지 않는다. 12dof 정책은 명령 0에서도 제자리걸음을 하고(보행 위상 입력), 29dof 정책은 명령 0이면 서 있는다.

**29dof는 느린 명령에서 걷지 않는다.** 전진·옆 속도 합이 약 0.25 m/s 미만이면 발을 떼지 않고 몸만 기울인다(헤드리스 확인: 전진 0.2, 옆 0.2, 회전만 0.2 모두 제자리). 그래서 29dof에서는 `↑`/`↓`/`,`/`.`를 처음 누르면 0에서 바로 ±0.3 m/s로 올라가고, 0.3에서 더 줄이면 0이 된다(`g1_29dof.yaml`의 `min_walk_speed: 0.3`). 게임패드의 작은 스틱 입력도 0.3으로 올린다. 제자리 회전은 하지 않으므로 회전은 걸으면서 한다.

### D-4. 구성 파일

| 파일 | 내용 |
| --- | --- |
| `simulate_python/rl_policy_sim.py` | 실행 스크립트 (500Hz 물리, 50Hz 정책). 두 정책 형식을 모두 처리 |
| `simulate_python/policies/g1_29dof/g1_29dof.yaml` | 29dof 실행 설정 (정책 경로, 장면, 시작 자세, 후진 상한 -0.4) |
| `simulate_python/policies/g1_29dof/velocity/v0/exported/policy.onnx` | 공식 정책 원본 (unitree_rl_lab, 변경 없음) |
| `simulate_python/policies/g1_29dof/velocity/v0/exported/policy.pt` | 위 ONNX를 TorchScript로 변환한 것 (PyTorch용, 오차 약 1e-5) |
| `simulate_python/policies/g1_29dof/velocity/v0/params/deploy.yaml` | 공식 배포 설정 원본: 관절 순서 매핑, PD 게인, 기본 자세, 관측 구성, 명령 범위 |
| `simulate_python/policies/g1_29dof/LICENSE` | unitree_rl_lab 라이선스 (Apache-2.0) |
| `simulate_python/tools/onnx_to_torchscript.py` | ONNX → TorchScript 변환과 결과 비교 (`pip install onnx onnx2torch onnxruntime` 필요) |
| `simulate_python/policies/g1/motion.pt`, `g1.yaml` | 12dof 정책과 설정 (unitree_rl_gym) |
| `unitree_robots/g1/g1_12dof.xml`, `scene_12dof.xml` | 12dof 정책을 학습한 모델과 평지 장면 |

### D-5. 제한 사항

- **정책과 모델을 짝지어 써야 한다.** 12dof 정책을 29자유도 모델에 쓰면 넘어진다(확인함). 29dof 정책은 액추에이터가 29개인 모델이 필요하다.
- **29dof는 시작 자세가 중요하다.** 다리를 편 초기 자세에서 기본 자세로 천천히 바꾸면 서 있는 상태에서 앞으로 넘어진다(확인함). 실물에서는 이 과정(FixStand)을 현수대에 매단 채 한다. 그래서 시뮬레이터에서는 기본 자세로 바로 놓고 시작한다(`init_default_pose`).
- **29dof 후진은 -0.4 m/s로 제한했다.** 학습 범위는 -0.5까지지만, 서 있다가 바로 -0.5를 주면 넘어졌다. -0.4에서는 안정적이었다.
- 평지에서 시험했다. 계단·요철 장면에서는 보장되지 않는다.
- 이 경로는 DDS를 쓰지 않으므로 `scripts/`의 SDK 스크립트나 `mock_sport_service.py`와 연동되지 않는다. 실물 로봇의 보행은 Unitree 내장 컨트롤러가 담당하며, 이 정책을 실물에 올리는 것(공식 C++ `g1_ctrl`)은 이 문서의 범위가 아니다.
- 다른 정책은 `--policy`, `--config`로 바꿀 수 있다. unitree_rl_lab 형식이면 `deploy.yaml`만 맞으면 되고, unitree_rl_gym 형식이면 `rl_policy_sim.py`의 `RlGymController`가 47개 관측 구성을 가정한다.

### D-6. 팔 제스처와 물체 가리키기 (29dof)

> 사용법 전체(명령, 제스처 추가, 손 모듈, 문제 해결)는 `../unitree_mujoco/simulator_manual.md`에 정리했다.

실물 G1의 `rt/arm_sdk`와 같은 구조다. 다리와 허리는 보행 정책이 계속 맡고, 팔 14관절(어깨 3, 팔꿈치 1, 손목 3 × 양쪽)만 제스처 목표로 덮어쓴다. 덮어쓰는 정도는 0~1 비율로 섞는데, 실물에서 `motor_cmd[29].q`가 하는 역할과 같다. 손은 현재 모델이 고무 손이라 손목까지만 움직이고, 손가락 손은 나중에 끼울 수 있게 자리만 만들어 두었다(`upper_body/hand.py`).

```bat
python rl_policy_sim.py --scene pointing        :: 가리킬 물체가 있는 장면. 실행 후 터미널에 명령 입력
python rl_policy_sim.py --scene pointing --headless --duration 12 --script "1:point red; 5:wave_right; 10:release"
```

명령은 터미널에 입력하거나 `--script "시각:명령; ..."`으로 시간에 맞춰 실행한다(실험 재현용). 키보드 속도 조작은 viewer 창에서 그대로 쓴다.

| 명령 | 동작 |
| --- | --- |
| `list` | 제스처와 가리킬 대상 목록 |
| `point red` / `point green left` | 이름 붙은 물체를 가리킴. 팔은 물체가 있는 쪽이 자동 선택되고, 뒤에 `left`/`right`로 지정할 수 있다 |
| `point 2 1 1.5` | 월드 좌표(m)를 가리킴 |
| `wave_right`, `wave_left` | 손 흔들기 (끝나면 자동 해제) |
| `hands_up`, `arms_out`, `offer` | 두 팔 들기(옆으로 V자), T자세, 오른손 내밀기 (`release`까지 유지) |
| `release` | 팔을 보행 정책에 돌려줌 |
| `status` | 현재 상태. 가리키는 중이면 실제 손 방향의 오차와 대상 방위각 |
| `walk 0.4 0 0` / `stop` | 보행 명령 |

- **가리키기**: 역기구학으로 팔을 대상 쪽으로 뻗고, 손의 긴 축(손목 끝 링크의 x축)이 대상을 향하게 한다. 로봇이 걷거나 돌아도 매 제어 주기(50Hz)마다 다시 계산해서 따라간다.
- **새 제스처**: `upper_body/gestures.yaml`에 자세(관절 각도)와 키프레임을 추가하면 된다. 관절 부호는 파일 머리말에 적어 두었다. 다른 파일은 `--gestures 파일.yaml`로 쓸 수 있다.
- **대상 추가**: 장면 MJCF에 `target_<이름>` site를 넣으면 `point <이름>`으로 쓸 수 있다(`unitree_robots/g1/scene_29dof_pointing.xml` 참고).

> 검증(2026-12-07, 헤드리스):
> - 서서 빨강·초록·파랑·노랑 물체를 차례로 가리킴: 실제 손 방향 오차 0.3~0.9°. 넘어지거나 밀려나지 않음(위치 변화 0.15 m, 서 있기만 할 때와 같음).
> - 모든 제스처: 서서, 그리고 0.5 m/s 전진·후진 중에 실행·해제해도 넘어지지 않음.
> - 0.4 m/s로 지나가면서 옆 물체를 가리킴: 오차 6~15°로 따라감.

시뮬레이터에서 정한 세 가지 방식(실물과 다를 수 있음):
- **정책 관측 바꾸기**: 팔을 덮어쓰는 동안 보행 정책에는 "자기가 내린 팔 동작"을 관측값으로 넣는다. 실제 팔 자세를 그대로 보여주면 정책이 낯선 자세에 반응해 발을 계속 움직이고(3 m 밀려남), 결국 넘어졌다. 팔 무게 이동은 물리로 그대로 남는다(`arm_mask_obs`).
- **중력 보상 토크**: 팔 관절에 중력 보상 토크를 더한다. 이게 없으면 팔 PD 게인(kp 40)이 낮아서 가리키기 오차가 8~15°였다(`arm_gravity_comp`). 실물에서는 `rt/arm_sdk`의 `tau`나 게인으로 같은 효과를 내야 하며, 아직 확인하지 않았다.
- **속도 제한**: 팔 목표는 2.5 rad/s를 넘지 않게 움직이고, 해제할 때도 먼저 정책 자세로 천천히 돌아간 뒤 비율을 낮춘다. **두 팔을 동시에 빠르게 앞으로 들면 반동으로 넘어진다**(1.5초에 머리 위로: 넘어짐, 4초: 안정). 그래서 `hands_up`은 옆으로 드는 자세로 바꿨다.
- 걸으면서 물체 바로 옆(0.3 m 안)을 지나가면 팔이 물체에 닿고 오차가 크게 벌어진다. 몸 뒤쪽 대상은 팔 가동 범위 밖이라 `status`가 `out of reach`로 표시한다.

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
| `rl_policy_sim.py`에서 로봇이 바로 넘어짐 | `--xml`로 장면을 바꿨다면 정책과 모델의 짝을 확인한다(29dof ↔ `scene_29dof.xml`, 12dof ↔ `scene_12dof.xml`). D-5 참고 |
| `onnxruntime is not installed` | `.onnx` 정책을 지정했다. `pip install onnxruntime` 또는 `.pt` 정책을 쓴다 |
| `CUDA requested but torch.cuda.is_available() is False` | CPU 버전 torch가 설치되어 있다. `--device` 없이 실행하거나 CUDA 버전 torch를 설치한다 |
| 뷰어에서 화살표 키가 반응하지 않음 | 키 입력 전에 MuJoCo 창을 클릭해 포커스를 준다. 노트북은 숫자패드 대신 화살표 키와 `,` `.` `Home`을 쓴다 |
