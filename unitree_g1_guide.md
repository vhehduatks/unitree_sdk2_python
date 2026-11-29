# 유니트리 휴머노이드 로봇 기본 조작 가이드 (HCI 연구용)

기준일: 2026-11-25 · 원본: Claude Docs "유니트리 휴머노이드 로봇 기본 조작 가이드 (HCI 연구용)"

---

## Claude Code 작업 지침

이 파일은 Claude Code가 읽고 설치·실행을 진행하기 위한 가이드다. 아래 규칙을 따른다.

1. **실행 환경 확인부터**: 이 가이드는 Ubuntu 20.04/22.04 기준이다. Windows라면 WSL2(Ubuntu 22.04)에서 진행한다. `uname -a`, `python3 --version`, `nvidia-smi`(선택)로 환경을 먼저 보고한다.
   - WSL2에서 MuJoCo 창을 띄우려면 WSLg(Windows 11 기본 포함)가 필요하다.
   - WSL2에서 **실물 로봇**과 DDS 통신을 하려면 NAT 네트워크로는 멀티캐스트가 막히므로 `.wslconfig`에 `networkingMode=mirrored` 설정이 필요하다. 안정적인 실물 실험은 네이티브 Ubuntu PC를 권장한다.
2. **단계별 진행**: 아래 "설치 체크리스트"의 단계를 순서대로 실행하고, 각 단계가 끝나면 검증 명령 결과를 보고한 뒤 다음 단계로 넘어간다.
3. **`sudo` 명령과 실물 로봇 명령은 실행 전에 사용자에게 확인**받는다. 실물 로봇에 보내는 명령(걷기·동작·음성)은 사용자가 로봇 주변 안전을 확인했다고 답한 뒤에만 실행한다.
4. **시뮬레이터 한계**: unitree_mujoco는 저수준(모터) 메시지만 지원한다. `LocoClient`, `G1ArmActionClient`, `AudioClient` 같은 고수준 명령은 시뮬레이터에서 응답하지 않는다(타임아웃은 정상). 시뮬레이터에서 이를 "버그"로 고치려 하지 않는다.
5. 작업 디렉터리 예시: `~/unitree_ws` (모든 저장소를 이 아래에 클론).

### 설치 체크리스트

- [ ] 1. 시스템 패키지: `sudo apt install -y python3-pip git libglfw3-dev`
- [ ] 2. `unitree_sdk2_python` 클론 및 `pip3 install -e .` → 검증: `python3 -c "import unitree_sdk2py; print('ok')"`
- [ ] 3. `pip3 install mujoco pygame` → 검증: `python3 -c "import mujoco; print(mujoco.__version__)"`
- [ ] 4. `unitree_mujoco` 클론, `simulate_python/config.py`를 G1용으로 수정
- [ ] 5. 시뮬레이터 실행 → G1 모델이 뜨는지 확인
- [ ] 6. 저수준 연결 테스트 (`unitree_hg` 메시지 기준으로 수정한 테스트 스크립트)
- [ ] 7. (실물) 네트워크 설정 후 예제 스크립트를 `scripts/`에 생성
- [ ] 8. (실물) 사용자 확인 후 `Damp` → `Squat2StandUp` → 걷기·동작·음성 순서로 테스트

---

## 개요

HCI 실험에 필요한 걷기·제스처·TTS·카메라는 모두 **unitree_sdk2_python의 고수준 클라이언트 4~5개**로 해결되며, 관절 단위 제어는 필요 없다. 단, **unitree_mujoco 시뮬레이터는 저수준(모터) 메시지만 지원**하므로 고수준 명령(걷기, 손 흔들기, 음성)은 실물 로봇에서만 동작한다는 점이 가장 중요한 제약이다.

- **대상 로봇**: Unitree **G1(EDU)** 기준. G1은 SDK상 걷기·팔 동작·오디오 클라이언트를 모두 제공한다. H1은 걷기(LocoClient)만 제공한다.
- **범위**: 경로 지정 걷기, 사전 정의 동작(손 흔들기·악수·박수 등), 헤드 카메라 접근, 스피커(TTS·WAV)·마이크·LED 접근.
- **범위 밖**: 관절 토크/PD 제어, 강화학습 보행 정책, 손가락(Dex3) 제어.
- **기준 코드**: 2026-11-25 시점 GitHub `main` 브랜치의 `unitree_mujoco`, `unitree_sdk2`, `unitree_sdk2_python`.

## 소프트웨어 구성

연구 코드는 `unitree_sdk2_python` 하나만 쓰면 된다. 이 SDK가 로봇과 CycloneDDS로 통신하며, 기능은 두 층으로 나뉜다.

```
HCI 실험 스크립트 (연구용 PC)
        │
unitree_sdk2_python
 ├─ 고수준 RPC 클라이언트: LocoClient · G1ArmActionClient · AudioClient
 └─ DDS 토픽 발행·구독: rt/lf/odommodestate · rt/lowcmd · rt/lowstate
        │
        ├── 실물 G1 EDU (domain 0, 예: enp3s0)  ← RPC + DDS 모두 동작
        │     PC1 192.168.123.161: 보행·팔 동작·음성 서비스
        │     PC2 192.168.123.164: RealSense D435i, SSH 접근
        │
        └── unitree_mujoco 시뮬레이터 (domain 1, lo)  ← DDS 저수준만
              지원: LowCmd · LowState · SportModeState
              미지원: 보행·팔 동작·음성 등 고수준 서비스
```

- **고수준(이 문서의 범위)**: 로봇 내장 서비스에 RPC를 보낸다. `LocoClient`(보행), `G1ArmActionClient`(제스처), `AudioClient`(음성·LED). 균형과 보행은 내장 제어기가 맡는다.
- **저수준**: `rt/lowcmd`로 모터마다 위치·토크를 직접 보낸다. 내장 보행을 끄고 직접 제어기를 짤 때만 필요하다.
- **unitree_mujoco**: 저수준 메시지(`LowCmd`, `LowState`, `SportModeState`, G1의 `rt/secondary_imu`)만 흉내 낸다.
- C++(`unitree_sdk2`)와 ROS2(`unitree_ros2`)도 같은 기능을 제공하지만, 실험 스크립트 작성에는 Python이 가장 빠르다.

## 환경 설정

시뮬레이터와 실물 제어는 같은 코드로 돌릴 수 있다. 차이는 `ChannelFactoryInitialize(도메인 ID, 네트워크 인터페이스)` 한 줄뿐이다.

### 1) SDK와 시뮬레이터 설치 (Python 기준)

```bash
mkdir -p ~/unitree_ws && cd ~/unitree_ws

# unitree_sdk2_python
git clone https://github.com/unitreerobotics/unitree_sdk2_python.git
cd unitree_sdk2_python && pip3 install -e . && cd ..
# "Could not locate cyclonedds" 오류 시 CYCLONEDDS_HOME 설정 (저장소 README 참고)

# MuJoCo + 게임패드(선택)
pip3 install mujoco pygame

# unitree_mujoco
git clone https://github.com/unitreerobotics/unitree_mujoco.git
cd unitree_mujoco/simulate_python
```

### 2) G1을 시뮬레이터에 띄우기

`simulate_python/config.py`에서 다음 값을 바꾼다.

| 설정 | 값 | 이유 |
| --- | --- | --- |
| `ROBOT` | `"g1"` | G1 MJCF 모델 로드 (`unitree_robots/g1`) |
| `DOMAIN_ID` | `1` | 실물 로봇(기본 0)과 충돌 방지 |
| `INTERFACE` | `"lo"` | 로컬 루프백으로만 통신 |
| `USE_JOYSTICK` | `0` | 게임패드가 없으면 0 |
| `ENABLE_ELASTIC_BAND` | `True` | 휴머노이드를 가상 로프로 매달아 시작 (키 9: 로프 걸기/해제, 7: 내리기, 8: 올리기) |

```bash
python3 ./unitree_mujoco.py            # 터미널 1: 시뮬레이터
python3 ./test/test_unitree_sdk2.py    # 터미널 2: 연결 테스트
```

테스트 스크립트는 `unitree_go` 메시지를 보내므로, G1에서는 `unitree_hg` 메시지로 바꿔야 한다. G1·H1-2는 `unitree_hg`, Go2·H1은 `unitree_go` IDL을 쓴다. C++ 버전(`simulate/`, `config.yaml`)이 권장되지만 설정 항목은 동일하다.

### 3) 실물 G1에 연결

1. 연구용 PC를 G1에 유선 이더넷으로 연결하고 PC IP를 `192.168.123.x` 대역(예: `192.168.123.222/24`)으로 고정한다.
2. 내부 컴퓨터 주소: 운동 제어용 PC1 `192.168.123.161`(접근 불가), 사용자 개발용 PC2 Jetson Orin NX `192.168.123.164`(EDU 한정, SSH 접속 가능).
3. `ip a`로 로봇에 연결된 랜카드 이름(예: `enp3s0`)을 확인하고 스크립트 인자로 넘긴다.

```python
import sys
from unitree_sdk2py.core.channel import ChannelFactoryInitialize

if len(sys.argv) < 2:
    ChannelFactoryInitialize(1, "lo")          # 시뮬레이터
else:
    ChannelFactoryInitialize(0, sys.argv[1])   # 실물 (예: enp3s0)
```

## 걷기·이동 명령

걷기는 `LocoClient.Move(vx, vy, vyaw)` 속도 명령 하나로 한다. SDK에는 "좌표로 가라"는 API가 없으므로, 경로 보행은 **웨이포인트를 속도 명령으로 바꾸는 작은 루프**를 직접 짠다.

### 핵심 API (`unitree_sdk2py.g1.loco.g1_loco_client.LocoClient`)

| 메서드 | 동작 | 비고 |
| --- | --- | --- |
| `Move(vx, vy, vyaw, continous_move=False)` | 전진(m/s)·측면(m/s)·회전(rad/s) | 기본값은 1초 동안만 유효. 루프에서 계속 보내거나 `continous_move=True` |
| `StopMove()` | 속도 0 | 정지 |
| `SetVelocity(vx, vy, omega, duration)` | 지정 시간 동안 이동 | `Move`의 내부 호출 |
| `Damp()` → `Squat2StandUp()` | 자세 잡고 일어서기 | 공식 예제는 Damp 후 0.5초 대기 |
| `Sit()`, `StandUp2Squat()`, `Lie2StandUp()` | 앉기·쪼그려 앉기·누운 상태에서 기상 | Lie2StandUp은 단단하고 평평한 바닥에서만 |
| `HighStand()`, `LowStand()` | 서 있는 높이 변경 | |
| `ZeroTorque()` | 모터 힘 해제 | 매달지 않은 상태면 넘어진다 |

### 방법 A: 시간 기반(오픈 루프) 경로

가장 간단하지만 미끄럼·오차가 누적된다. 파일럿 실험이나 2~3m 짧은 경로에 적합하다.

```python
import sys, time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient

ChannelFactoryInitialize(0, sys.argv[1])
loco = LocoClient(); loco.SetTimeout(10.0); loco.Init()

# (vx, vy, vyaw, 지속시간 s)
route = [(0.3, 0, 0, 4.0),    # 1.2m 전진
         (0, 0, 0.5, 3.1),    # 약 90° 좌회전
         (0.3, 0, 0, 3.0)]    # 0.9m 전진
for vx, vy, wz, dur in route:
    t0 = time.time()
    while time.time() - t0 < dur:
        loco.Move(vx, vy, wz)
        time.sleep(0.1)       # 10Hz로 재전송
loco.StopMove()
```

### 방법 B: 오도메트리 기반(폐루프) 웨이포인트

G1은 위치·속도·자세를 DDS 토픽 `rt/odommodestate`(500Hz)와 `rt/lf/odommodestate`(20Hz)로 발행한다. State Estimator 1.0.0.1 이상이 필요하다. 이를 구독해 목표점까지 헤딩을 맞추며 걷는다.

```python
import math, sys, time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient

ChannelFactoryInitialize(0, sys.argv[1])
pose = {}
def on_odom(msg):
    pose['x'], pose['y'] = msg.position[0], msg.position[1]
    pose['yaw'] = msg.imu_state.rpy[2]
sub = ChannelSubscriber("rt/lf/odommodestate", SportModeState_); sub.Init(on_odom, 10)

loco = LocoClient(); loco.SetTimeout(10.0); loco.Init()
waypoints = [(1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]   # 출발 지점 기준 (m)
while 'x' not in pose: time.sleep(0.05)
x0, y0 = pose['x'], pose['y']
for gx, gy in waypoints:
    while True:
        dx, dy = gx + x0 - pose['x'], gy + y0 - pose['y']
        dist = math.hypot(dx, dy)
        if dist < 0.15: break                       # 도착 허용 오차
        err = math.atan2(dy, dx) - pose['yaw']
        err = math.atan2(math.sin(err), math.cos(err))
        vx = 0.0 if abs(err) > 0.5 else min(0.3, dist)  # 크게 틀어지면 제자리 회전
        loco.Move(vx, 0, max(-0.6, min(0.6, 1.2 * err)))
        time.sleep(0.05)
loco.StopMove()
```

메시지 타입은 공식 Python 예제와 같이 `unitree_go`의 `SportModeState_`를 썼다. C++ SDK의 G1 래퍼는 `unitree_hg` 타입을 쓰므로, 수신이 안 되면 펌웨어 버전에 맞는 IDL을 확인해야 한다. 방 크기의 실험에서 오도메트리 드리프트가 문제되면 바닥 마커나 외부 모션캡처로 위치를 보정한다.

**시뮬레이터 주의**: unitree_mujoco에는 내장 보행 제어기(loco 서비스)가 없어 위 코드가 동작하지 않는다. 시뮬에서 걷기를 보려면 `unitree_rl_gym` 등의 보행 정책을 저수준 `LowCmd`로 구동해야 하는데, 이는 이 문서 범위 밖이다.

## 특정 행동 수행

사전 정의 제스처는 `G1ArmActionClient.ExecuteAction(id)`로 16종을 호출할 수 있다. 상체 동작이라 서 있거나 걷는 중에도 쓸 수 있어, 인사·거절·칭찬 같은 사회적 신호 실험에 바로 쓸 수 있다.

| 동작 (`action_map` 키) | ID | HCI에서의 예시 용도 |
| --- | --- | --- |
| `shake hand` | 27 | 악수 제안 |
| `high five` | 18 | 칭찬·보상 |
| `hug` | 19 | 친밀감 표현 |
| `high wave` / `face wave` | 26 / 25 | 인사·주의 끌기 |
| `clap` | 17 | 박수·축하 |
| `heart` / `right heart` | 20 / 21 | 긍정 정서 |
| `two-hand kiss` / `left kiss` / `right kiss` | 11 / 12 / 13 | 긍정 정서 |
| `hands up` / `right hand up` | 15 / 23 | 항복·질문·손들기 |
| `reject` | 22 | 거절·제지 |
| `x-ray` | 24 | 포즈(엑스자) |
| `release arm` | 99 | 팔을 기본 자세로 복귀 (각 동작 뒤 호출) |

```python
import sys, time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from unitree_sdk2py.g1.arm.g1_arm_action_client import G1ArmActionClient, action_map

ChannelFactoryInitialize(0, sys.argv[1])
arm = G1ArmActionClient(); arm.SetTimeout(10.0); arm.Init()

arm.ExecuteAction(action_map["high wave"])
time.sleep(3)
arm.ExecuteAction(action_map["release arm"])
print(arm.GetActionList())   # 펌웨어가 지원하는 동작 목록 확인
```

`LocoClient`에도 단축 동작이 있다. `WaveHand()`는 제자리에서 손을 흔들고, `WaveHand(True)`는 돌아서며 흔든다. `ShakeHand()`는 두 번 호출해야 한다(팔 내밀기 → 거두기). 호출이 실패하면 로봇이 팔 동작을 허용하는 FSM 상태인지 확인한다. 공식 코드 주석은 `rt/sportmodestate`를 구독해 FSM ID를 보라고 안내한다.

사전 정의에 없는 새 제스처(가리키기 등)가 필요하면 `rt/arm_sdk` 토픽으로 팔 관절만 제어하는 `g1_arm7_sdk_dds_example.py`를 출발점으로 삼는다. 이 경우 하체 균형은 내장 제어기가 계속 맡는다.

## 카메라 접근

G1 머리에는 Intel RealSense D435i가 달려 있다. Go2·B2와 달리 unitree_sdk2(파이썬·C++)에는 **G1용 카메라 클라이언트가 없다**. 저장소의 `VideoClient`와 `front_camera` 예제는 Go2·B2 전용이다. 따라서 카메라는 RealSense SDK로 직접 열고, 필요하면 네트워크로 연구용 PC에 스트리밍한다.

| 방식 | 어디서 실행 | 난이도 | 적합한 경우 |
| --- | --- | --- | --- |
| PC2(Jetson)에서 `pyrealsense2`로 직접 읽기 | 로봇 내부 PC2 (`ssh unitree@192.168.123.164`) | 낮음 | 온보드 인식(얼굴·제스처 검출)을 로봇에서 돌릴 때 |
| PC2에서 영상을 압축해 연구용 PC로 전송 (ZMQ 등) | PC2 서버 + 외부 PC 클라이언트 | 중간 | 실험자 화면에 로봇 시점 표시·녹화 |
| `xr_teleoperate`의 `image_server` 재사용 | PC2 | 중간 | 이미 구현된 스트리밍 서버를 쓰고 싶을 때 |
| 헤드 카메라 USB를 외부 PC에 직접 연결 | 외부 PC | 낮음(배선 변경) | GPU PC에서 무거운 비전 모델을 돌릴 때 |

```python
# PC2(Jetson)에서 실행: pip install pyrealsense2 opencv-python
import pyrealsense2 as rs, numpy as np, cv2

pipe = rs.pipeline(); cfg = rs.config()
cfg.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
cfg.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
pipe.start(cfg)
try:
    frames = pipe.wait_for_frames()
    color = np.asanyarray(frames.get_color_frame().get_data())
    depth_m = frames.get_depth_frame().get_distance(320, 240)  # 화면 중앙까지 거리(m)
    cv2.imwrite("head_cam.jpg", color)
    print("center distance:", depth_m)
finally:
    pipe.stop()
```

헤드 카메라 외에 Livox MID-360 LiDAR도 있다(별도 드라이버 필요). 사람과의 거리 측정·대인 거리(proxemics) 실험에는 D435i 뎁스만으로 충분한 경우가 많다. 참가자 영상을 저장한다면 IRB 동의서에 촬영·보관 범위를 명시해야 한다.

## 스피커·오디오 접근

`AudioClient` 하나로 TTS, WAV 재생, 볼륨, 머리 LED를 제어한다. 마이크 음성은 UDP 멀티캐스트로, 내장 음성인식(ASR) 결과는 DDS 토픽으로 받는다.

| 기능 | 호출 | 비고 |
| --- | --- | --- |
| TTS 발화 | `TtsMaker(text, speaker_id)` | 공식 예제는 중국어 문장 + `speaker_id=0`. 한국어 TTS 지원 여부는 펌웨어에서 직접 확인 필요 |
| 볼륨 | `GetVolume()`, `SetVolume(0~100)` | 예제는 85 |
| WAV/PCM 재생 | `PlayStream(app_name, stream_id, pcm_bytes)`, `PlayStop(app_name)` | **16kHz·모노·16bit** WAV만 허용 |
| 머리 LED | `LedControl(R, G, B)` | 0~255. 로봇 상태 표시(듣는 중/말하는 중)에 유용 |
| 마이크 원음 | UDP 멀티캐스트 `239.168.123.161:5555` | 16kHz·16bit PCM. C++ 예제 `g1_audio_client_example.cpp`의 `thread_mic` 참고 |
| 음성인식 결과 | DDS 토픽 `rt/audio_msg` (String) | 로봇 내장 ASR 텍스트 |

```python
import sys, time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from unitree_sdk2py.g1.audio.g1_audio_client import AudioClient

ChannelFactoryInitialize(0, sys.argv[1])
audio = AudioClient(); audio.SetTimeout(10.0); audio.Init()

audio.SetVolume(70)
audio.LedControl(0, 255, 0)          # 초록: 발화 중
audio.TtsMaker("Hello, nice to meet you.", 0)
time.sleep(4)
audio.LedControl(0, 0, 255)          # 파랑: 대기
```

사전 녹음 음성을 쓰려면 저장소의 `example/g1/audio/g1_audio_client_play_wav.py`를 그대로 쓴다(`python3 g1_audio_client_play_wav.py enp3s0 hello.wav`). 한국어 음성이 필요하면 외부 TTS로 16kHz 모노 WAV를 만든 뒤 `PlayStream`으로 재생하는 방식이 가장 확실하다. `TtsMaker`는 발화가 끝날 때까지 기다리지 않고 바로 반환되므로, 공식 예제처럼 `time.sleep()`으로 기다린다.

## HCI 연구 적용 체크리스트

실물 실험 전에 아래 항목을 확인한다. 시뮬레이터는 동작 시나리오 검토용이고, 고수준 명령의 실제 검증은 실물에서만 가능하다.

- [ ] 로봇 모델이 G1 **EDU**인지 확인 (일반형은 SDK 개발·PC2 접근 제한)
- [ ] 연구용 PC를 `192.168.123.x`로 고정하고 랜카드 이름 확인
- [ ] 리모컨 비상정지(댐핑)와 코드의 `Damp()`·`StopMove()` 동작을 참가자 없이 먼저 시험
- [ ] 첫 실행은 현수대(로봇을 매다는 프레임)에 매단 상태로, 속도는 0.3m/s 이하에서 시작
- [ ] 참가자와 로봇 사이 최소 거리와 보행 구역을 바닥에 표시하고, 실험자 1명은 항상 리모컨을 들고 있기
- [ ] 로봇이 등을 대고 누운 상태에서, 단단하고 평평한 바닥일 때만 `Lie2StandUp()` 사용
- [ ] TTS 언어 지원과 사전 정의 동작 목록(`GetActionList()`)을 로봇 펌웨어에서 직접 확인
- [ ] 카메라·마이크 데이터 수집 범위를 IRB 동의서에 명시

**실험 설계 팁**: 동작·발화·LED를 하나의 "행동 스크립트"(예: 접근 → 멈춤 → 인사 → 발화)로 묶고 각 단계의 타임스탬프를 로그로 남기면, 조건 간 비교와 영상 코딩이 쉬워진다. Wizard-of-Oz 실험이라면 실험자가 키보드 키 하나로 각 동작을 호출하는 작은 콘솔(공식 `g1_loco_client_example.py`의 메뉴 구조)을 만들어 쓰면 된다.

## 출처

- [unitree_mujoco](https://github.com/unitreerobotics/unitree_mujoco): README, `simulate_python/config.py`
- [unitree_sdk2_python](https://github.com/unitreerobotics/unitree_sdk2_python): `unitree_sdk2py/g1/{loco,arm,audio}`, `example/g1`
- [unitree_sdk2](https://github.com/unitreerobotics/unitree_sdk2): `example/g1/audio/g1_audio_client_example.cpp` (마이크 멀티캐스트, ASR 토픽)
- [Unitree G1 오도메터 서비스 인터페이스](https://support.unitree.com/home/en/G1_developer/odometer_service_interface)
- [Unitree G1 뎁스 카메라 안내](https://support.unitree.com/home/en/G1_developer/depth_camera_instruction)
- [Weston Robot G1 사용자 가이드](https://westonrobot.github.io/docs-legacy/robot_user_guide/unitree/g1.html): 온보드 컴퓨터 IP
