# G1 HCI 예제 스크립트 (실물 로봇용)

[unitree_g1_guide.md](../unitree_g1_guide.md) 체크리스트 7번의 예제 스크립트다. 모두 **실물 G1 EDU** 기준(DDS domain 0)이다. 고수준 서비스(보행·팔 동작·음성)는 시뮬레이터에 없으므로 시뮬레이터에서는 RPC가 `code=3102`로 실패하는 것이 정상이다.

## 준비

```bash
conda activate unitree
cd ~/Documents/GitHub/unitree_sdk2_python/scripts
```

- PC 유선 랜 IP를 `192.168.123.222/24`로 고정하고 로봇과 연결한다.
- 랜카드 이름을 확인한다. macOS는 `ifconfig`(예: `en5`), Linux는 `ip a`(예: `enp3s0`), WSL2 mirrored 모드는 예: `eth1`. 아래 `<iface>` 자리에 넣는다.
- **`<iface>`를 글자 그대로 입력하면 안 된다.** zsh가 `<`를 리다이렉트로 읽어 `parse error near '\n'`이 난다. 예: `python 00_check_connection.py en5`
- 인터페이스가 `lo`/`lo0`(루프백)이면 시뮬레이터로 보고 **자동으로 domain 1**을 쓴다. 그 외에는 domain 0(실물)이다. `--domain`으로 직접 지정할 수도 있다.
- 시뮬레이터에서 자세 명령(`01_posture.py`, `diag_fsm.py`)을 쓰려면 `unitree_mujoco/simulate_python/mock_sport_service.py`를 함께 띄운다([unitree_g1_simulator.md](../unitree_g1_simulator.md) 9번 섹션). 가짜 서비스 없이 `00_check_connection.py lo0`을 돌리면 상태 수신만 OK이고 RPC는 실패하는 것이 정상이다.

```bash
# macOS: 로봇 대역 IP가 잡힌 인터페이스 이름을 변수로 저장
export IFACE=$(ifconfig | awk '/^[a-z]/{i=$1; sub(":","",i)} /inet 192\.168\.123\./{print i}')
python 00_check_connection.py $IFACE
```

## 실행 순서 (체크리스트 8번)

| 순서 | 명령 | 동작 여부 | 내용 |
| --- | --- | --- | --- |
| 1 | `python 00_check_connection.py <iface>` | 없음 (읽기 전용) | DDS 상태·오도메트리·sport/arm/voice 서비스 응답 확인 |
| 2 | `python 01_posture.py <iface> damp` | 댐핑 | 안전 상태로 전환 (확인 질문 없음) |
| 3 | `python 01_posture.py <iface> standup` | 일어서기 | Damp → 0.5초 → Squat2StandUp |
| 4 | `python 02_walk_timed.py <iface>` | 걷기 | 시간 기반 경로 (방법 A) |
| 5 | `python 03_walk_waypoints.py <iface>` | 걷기 | 오도메트리 웨이포인트 (방법 B) |
| 6 | `python 04_arm_action.py <iface> --list`<br>`python 04_arm_action.py <iface> "high wave"` | 팔 | 사전 정의 제스처 + 자동 `release arm` |
| 7 | `python 05_audio.py <iface> volume 70`<br>`python 05_audio.py <iface> led 0 255 0`<br>`python 05_audio.py <iface> tts "Hello"`<br>`python 05_audio.py <iface> wav hello.wav` | 음성·LED | TTS, 16kHz 모노 WAV 재생, 볼륨, 머리 LED |
| 8 | `python 07_woz_console.py <iface>` | 전체 | Wizard-of-Oz 키보드 콘솔 |
| - | `06_head_camera_pc2.py` | 카메라 | **로봇 PC2(Jetson)에서** 실행 (`ssh unitree@192.168.123.164`) |

## 안전 장치

- 동작 명령을 보내는 스크립트는 실행 전에 `yes`를 입력해야 진행된다. 리모컨을 든 운영자가 있을 때만 `--yes`로 생략한다. `damp`는 비상 시 바로 써야 하므로 묻지 않는다.
- 속도 상한은 `g1_common.py`의 `MAX_VX=0.3`, `MAX_VY=0.2`, `MAX_VYAW=0.6`이다. 첫 실험은 현수대에 매단 상태에서 이 값으로 시작한다.
- 걷기 스크립트와 WoZ 콘솔은 `Ctrl+C`를 누르거나 종료할 때 항상 `StopMove()`를 보낸다. 웨이포인트 보행은 오도메트리가 0.5초 이상 끊기면 멈춘다.
- 코드는 보조 수단일 뿐이다. 비상정지는 **리모컨 댐핑**이 우선이다.

## 실험 로그

모든 명령은 `scripts/logs/<이름>_<날짜시각>.jsonl`에 한 줄씩 기록된다(git 제외). WoZ 콘솔에서 `m`을 누르면 자유 메모를 남길 수 있다.

```json
{"time": "2026-11-29T15:02:11.204", "t": 3.512, "event": "command", "key": "1", "label": "greet: high wave"}
```

`time`(벽시계)으로 영상과 맞추고, `t`(시작 후 경과 초)로 조건 간 타이밍을 비교한다.

## 실험에 맞게 고칠 곳

| 파일 | 수정할 값 |
| --- | --- |
| `02_walk_timed.py` | `ROUTE` (vx, vy, vyaw, 지속시간) |
| `03_walk_waypoints.py` | `WAYPOINTS` (출발점 기준 m), `ARRIVE_TOL` |
| `07_woz_console.py` | `BEHAVIOURS` (키 ↔ 동작·발화) |
| `g1_common.py` | 속도 상한 |

## 미검증 사항

로봇 없이 작성했으므로 실물에서 다음을 먼저 확인한다.

- `rt/lf/odommodestate`가 `unitree_go` `SportModeState_` 타입으로 들어오는지 (`00_check_connection.py`의 WARN 여부). 안 들어오면 펌웨어의 IDL을 확인한다.
- `GetActionList()`에 원하는 제스처가 있는지, `TtsMaker`가 한국어를 지원하는지
- `ExecuteAction`이 실패하면 FSM 상태(서 있는지)를 확인한다.
