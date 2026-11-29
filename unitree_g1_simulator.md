# G1 MuJoCo 시뮬레이터 사용 가이드 (macOS)

기준일: 2026-11-29 · 환경: macOS (Apple Silicon), conda env `unitree` · 관련 문서: [unitree_g1_guide.md](unitree_g1_guide.md)

---

## 1. 구성 요약

| 항목 | 값 |
| --- | --- |
| conda env | `unitree` (Python 3.10) |
| 주요 패키지 | `unitree_sdk2py` 1.0.1 (editable), `cyclonedds` 0.10.2, `mujoco` 3.17.0, `pygame` 2.6.1 |
| SDK 경로 | `~/Documents/GitHub/unitree_sdk2_python` |
| 시뮬레이터 경로 | `~/Documents/GitHub/unitree_mujoco/simulate_python` |
| 로봇 모델 | `unitree_robots/g1/scene.xml` → `g1_29dof.xml` (모터 29개) |
| DDS 도메인 / 인터페이스 | `1` / `lo0` (실물 로봇은 `0` / 이더넷 랜카드) |

```
연구 스크립트 ──(DDS, domain 1, lo0)──▶ unitree_mujoco.py ──▶ MuJoCo 물리 + 뷰어
   rt/lowcmd  ───────────────────────▶  (모터 PD/토크 적용)
   rt/lowstate, rt/sportmodestate ◀──   (관절·IMU·위치 발행)
```

---

## 2. 실행 방법

### 터미널 1: 시뮬레이터

```bash
conda activate unitree
cd ~/Documents/GitHub/unitree_mujoco/simulate_python
mjpython ./unitree_mujoco.py
```

- macOS에서는 반드시 **`mjpython`** 으로 실행한다. `python`으로 실행하면 `launch_passive` 뷰어가 뜨지 않는다.
- 실행하면 링크·관절·센서 목록이 출력되고, G1이 가상 로프에 매달린 채 창이 뜬다.
- 종료: 뷰어 창을 닫는다.

### 터미널 2: 연결 테스트

```bash
conda activate unitree
cd ~/Documents/GitHub/unitree_mujoco/simulate_python
python test/test_unitree_sdk2_g1.py          # 인터페이스 기본값: macOS lo0, Linux lo
```

정상 출력 예:

```
Waiting for rt/lowstate on domain 1 / lo0 ...
OK: LowState received
quat: [1.0, -0.0, 0.024, -0.003] acc: [-0.52, -0.0, 9.8] | L_hip_pitch q: 0.024 | waist_yaw q: 0.0
```

- `acc`의 z축 ≈ 9.8 (중력)이면 IMU가 정상이다.
- 이 스크립트는 시작 시점의 관절 각도를 약한 PD 게인(kp=40, kd=1)으로 유지한다. `Ctrl+C`로 종료한다.
- 5초 안에 `LowState`를 받지 못하면 `FAIL`을 출력한다. 그럴 때는 시뮬레이터가 실행 중인지, `config.py`의 `ROBOT`이 `"g1"`인지 확인한다.

---

## 3. 뷰어 조작

### 가상 로프 (Elastic Band)

`ENABLE_ELASTIC_BAND = True`일 때 G1 몸통(`torso_link`)이 높이 3m 지점에 스프링으로 매달린다.

| 키 | 동작 |
| --- | --- |
| `9` | 로프 걸기 / 해제 (토글) |
| `7` | 로프 짧게 (로봇 올리기, -0.1m) |
| `8` | 로프 길게 (로봇 내리기, +0.1m) |

> 제어기 없이 로프를 해제하면 로봇은 그대로 넘어진다. 보행이나 균형 제어 코드를 시험할 때는 `8`로 발이 바닥에 닿을 때까지 내린 뒤 `9`로 해제한다.

### MuJoCo 기본 조작

| 입력 | 동작 |
| --- | --- |
| 마우스 왼쪽 드래그 | 카메라 회전 |
| 마우스 오른쪽 드래그 | 카메라 이동 |
| 스크롤 | 확대 / 축소 |
| `Space` | 시뮬레이션 일시정지 / 재개 |
| `Backspace` | 초기 상태로 리셋 |
| 더블클릭 후 `Ctrl` + 드래그 | 바디를 선택해 힘 가하기 |
| `Tab` / `Shift+Tab` | 좌·우 패널 숨기기 |

---

## 4. 설정 파일 (`simulate_python/config.py`)

| 설정 | 현재 값 | 설명 |
| --- | --- | --- |
| `ROBOT` | `"g1"` | 로봇 모델 (`go2`, `b2`, `h1`, `g1` 등) |
| `ROBOT_SCENE` | `../unitree_robots/g1/scene.xml` | 29DoF 모델. 23DoF는 `scene_23dof.xml`로 변경 |
| `DOMAIN_ID` | `1` | 실물 로봇(0)과 겹치지 않게 1을 쓴다 |
| `INTERFACE` | `"lo0"` | macOS 루프백 (Linux는 `"lo"`) |
| `USE_JOYSTICK` | `0` | 게임패드가 있으면 1 (`JOYSTICK_TYPE`: `xbox` / `switch`) |
| `PRINT_SCENE_INFORMATION` | `True` | 시작할 때 관절·센서 인덱스 출력 |
| `ENABLE_ELASTIC_BAND` | `True` | 가상 로프 사용 |
| `SIMULATE_DT` | `0.005` | 물리 스텝 (200Hz) |
| `VIEWER_DT` | `0.02` | 화면 갱신 (50fps) |

---

## 5. 시뮬레이터가 지원하는 DDS 토픽

| 토픽 | 방향 | 타입 | 내용 |
| --- | --- | --- | --- |
| `rt/lowcmd` | 스크립트 → 시뮬 | `unitree_hg` `LowCmd_` | 모터별 `q, dq, kp, kd, tau` |
| `rt/lowstate` | 시뮬 → 스크립트 | `unitree_hg` `LowState_` | 관절 `q, dq, tau_est`, IMU `quaternion, gyroscope, accelerometer` |
| `rt/sportmodestate` | 시뮬 → 스크립트 | `unitree_go` `SportModeState_` | 몸통 `position`, `velocity` |
| `rt/wirelesscontroller` | 시뮬 → 스크립트 | `unitree_go` `WirelessController_` | 게임패드 입력 (`USE_JOYSTICK=1`일 때) |

시뮬레이터는 모터마다 다음 토크를 적용한다.

```
tau_applied = tau + kp * (q_des - q) + kd * (dq_des - dq)
```

### 주의사항

- **IMU `rpy`는 항상 0이다.** 시뮬레이터는 `quaternion`(w, x, y, z)만 채운다. 자세각이 필요하면 quaternion에서 직접 변환한다.
- **G1은 `unitree_hg` IDL을 쓴다.** 원본 `test/test_unitree_sdk2.py`는 Go2용(`unitree_go`)이라 G1에서는 동작하지 않는다. `test/test_unitree_sdk2_g1.py`를 사용한다.
- **고수준 서비스는 없다.** `LocoClient`(걷기), `G1ArmActionClient`(제스처), `AudioClient`(TTS·LED), `MotionSwitcherClient`는 시뮬레이터에서 응답하지 않는다. 타임아웃이 나는 것이 정상이며, 이 기능들은 실물 로봇에서만 검증할 수 있다.

---

## 6. G1 관절 인덱스 (29DoF)

| 인덱스 | 관절 | 인덱스 | 관절 |
| --- | --- | --- | --- |
| 0 | L_hip_pitch | 15 | L_shoulder_pitch |
| 1 | L_hip_roll | 16 | L_shoulder_roll |
| 2 | L_hip_yaw | 17 | L_shoulder_yaw |
| 3 | L_knee | 18 | L_elbow |
| 4 | L_ankle_pitch | 19 | L_wrist_roll |
| 5 | L_ankle_roll | 20 | L_wrist_pitch |
| 6 | R_hip_pitch | 21 | L_wrist_yaw |
| 7 | R_hip_roll | 22 | R_shoulder_pitch |
| 8 | R_hip_yaw | 23 | R_shoulder_roll |
| 9 | R_knee | 24 | R_shoulder_yaw |
| 10 | R_ankle_pitch | 25 | R_elbow |
| 11 | R_ankle_roll | 26 | R_wrist_roll |
| 12 | waist_yaw | 27 | R_wrist_pitch |
| 13 | waist_roll | 28 | R_wrist_yaw |
| 14 | waist_pitch | | |

시뮬레이터를 시작할 때 출력되는 목록과 `unitree_robots/g1/g1_joint_index_dds.md`에서도 확인할 수 있다.

---

## 7. 내 스크립트를 시뮬/실물 겸용으로 작성하기

인자 없이 실행하면 시뮬레이터에, 랜카드 이름을 주면 실물 로봇에 연결되도록 작성한다.

```python
import sys, platform
from unitree_sdk2py.core.channel import ChannelFactoryInitialize

if len(sys.argv) < 2:
    ChannelFactoryInitialize(1, "lo0" if platform.system() == "Darwin" else "lo")  # 시뮬레이터
else:
    ChannelFactoryInitialize(0, sys.argv[1])                                      # 실물 (예: en5)
```

최소 저수준 제어 루프 예시 (오른쪽 어깨를 천천히 들기):

```python
import math, time
from unitree_sdk2py.core.channel import ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.utils.crc import CRC

state = {}
ChannelSubscriber("rt/lowstate", LowState_).Init(lambda m: state.update(msg=m), 10)
pub = ChannelPublisher("rt/lowcmd", LowCmd_); pub.Init()
crc, cmd = CRC(), unitree_hg_msg_dds__LowCmd_()

while "msg" not in state: time.sleep(0.01)
q0 = [state["msg"].motor_state[i].q for i in range(29)]

t0 = time.time()
while time.time() - t0 < 5.0:
    for i in range(29):
        m = cmd.motor_cmd[i]
        m.mode, m.q, m.dq, m.tau, m.kp, m.kd = 1, q0[i], 0.0, 0.0, 60.0, 1.5
    cmd.motor_cmd[22].q = q0[22] - 1.0 * min(1.0, (time.time() - t0) / 3.0)  # R_shoulder_pitch
    cmd.crc = crc.Crc(cmd)
    pub.Write(cmd)
    time.sleep(0.002)  # 500Hz
```

> 공식 예제(`example/g1/low_level/g1_low_level_example.py`, `high_level/g1_arm7_sdk_dds_example.py`)는 domain 0을 쓰고 시작할 때 `MotionSwitcherClient`(고수준 RPC)를 호출한다. 시뮬레이터에서 쓰려면 위처럼 초기화를 `(1, "lo0")`로 바꾸고 `MotionSwitcherClient` 부분을 제거해야 한다. `rt/arm_sdk` 토픽도 시뮬레이터 브리지가 처리하지 않으므로 팔 제어는 `rt/lowcmd`로 보낸다.

---

## 8. 문제 해결

| 증상 | 원인 / 해결 |
| --- | --- |
| 뷰어 창이 안 뜨거나 `launch_passive` 오류 | macOS에서는 `python`이 아닌 `mjpython`으로 실행 |
| `dlsym(RTLD_DEFAULT, timerfd_create): symbol not found` | Linux 전용 `timerfd` 문제. `unitree_sdk2py/utils/thread.py`의 macOS 대체 타이머가 적용되어 있는지 확인 (아직 커밋되지 않은 로컬 수정) |
| 키 `7`/`8`/`9`를 누르면 시뮬레이터가 멈추고 `AttributeError: module 'mujoco' has no attribute 'glfw'` | mujoco 3.x에서 `mujoco.glfw`가 없어졌다. `unitree_sdk2py_bridge.py`의 `MujuocoKeyCallback`에서 `glfw.KEY_7/8/9`를 `ord("7")/ord("8")/ord("9")`로 바꾼다 (로컬 clone에 적용됨) |
| 키 `7`/`8`의 방향이 `unitree_g1_guide.md` 설명과 반대 | 원본 가이드의 오기. 코드 기준으로 `7` = 로프 짧게(올리기), `8` = 로프 길게(내리기) |
| 테스트가 `FAIL: no LowState received` | 시뮬레이터 미실행, `ROBOT` ≠ `"g1"`, 또는 도메인·인터페이스 불일치 (`1` / `lo0`) |
| 원본 `test/test_unitree_sdk2.py`로 G1 데이터가 안 들어옴 | Go2용 `unitree_go` IDL을 쓰는 스크립트. G1은 `unitree_hg`이므로 `test/test_unitree_sdk2_g1.py`를 사용 |
| IMU `rpy`가 항상 `[0.0, 0.0, 0.0]` | 시뮬레이터 브리지가 `rpy`를 채우지 않는다(버그 아님). `imu_state.quaternion`을 쓰거나 직접 변환 |
| 로봇이 바로 넘어짐 | 로프가 해제된 상태(`9`로 다시 걸기)이거나 `kp`가 0인 명령을 보내는 중 |
| `LocoClient` 등이 타임아웃 | 정상. 시뮬레이터에는 고수준 서비스가 없다 |
| 백그라운드 실행 시 로그가 비어 있음 | 파이썬 출력 버퍼링 때문. `python -u`로 실행 |
| 클론할 때 `terrain.STL` / `terrain.stl` 경고 | macOS 파일시스템이 대소문자를 구분하지 않아 생기는 go2w 모델 충돌. G1과는 무관 |
