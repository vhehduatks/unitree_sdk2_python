# G1 실물 로봇 연결·테스트 수동 매뉴얼

기준일: 2026-11-29 · 대상: Unitree G1 EDU · 연구용 PC: macOS (conda env `unitree`)
관련 문서: [unitree_g1_guide.md](unitree_g1_guide.md) · [scripts/README.md](scripts/README.md) · [unitree_g1_simulator.md](unitree_g1_simulator.md)

이 문서는 설치 체크리스트 7~8번(실물 네트워크 설정과 테스트)을 **사람이 직접 순서대로 실행**하기 위한 절차서다. 각 단계에는 실행 명령, 정상 결과, 실패 시 조치가 있다. 단계를 건너뛰지 않는다.

> **주의**: 아래 스크립트는 로봇 없이 작성되었고 시뮬레이터에서는 읽기 전용 점검까지만 확인했다. 실물에서는 이 매뉴얼의 0단계 점검부터 시작한다.

---

## 0. 시작 전 준비

### 인원과 장비

- [ ] 인원 최소 2명: **조작자**(PC에서 명령 입력)와 **안전 담당**(리모컨을 들고 로봇만 주시)
- [ ] 현수대(로봇을 매다는 프레임)와 로프. 첫 테스트는 반드시 매단 상태에서 한다.
- [ ] 유선 이더넷 케이블. 맥에 이더넷 포트가 없으면 USB-C 이더넷 어댑터를 쓴다.
- [ ] 리모컨 충전, 로봇 배터리 충전
- [ ] 단단하고 평평한 바닥, 반경 2m 이상 비운 공간. 보행 구역을 바닥 테이프로 표시한다.

### 리모컨 비상정지 숙지

- [ ] **리모컨 댐핑(비상정지) 버튼 조합을 로봇 사용설명서에서 확인**하고 안전 담당이 외워 둔다. 이 문서에는 펌웨어마다 다를 수 있어 적지 않았다.
- [ ] 코드보다 리모컨이 우선이다. 이상하면 망설이지 말고 리모컨으로 댐핑한다.

### 연구용 PC

```bash
conda activate unitree
cd ~/Documents/GitHub/unitree_sdk2_python/scripts
python -c "import unitree_sdk2py; print('sdk ok')"
```

---

## 1. 네트워크 연결 (체크리스트 7번)

### 1-1. 물리 연결

1. 로봇 전원을 켜고 부팅이 끝날 때까지 기다린다(약 1분).
2. 맥과 로봇 등 쪽의 이더넷 포트를 케이블로 연결한다.

### 1-2. 맥 IP 고정

**시스템 설정 → 네트워크 → (USB LAN / Ethernet 어댑터) → 세부사항 → TCP/IP**

| 항목 | 값 |
| --- | --- |
| IPv4 구성 | 수동 |
| IP 주소 | `192.168.123.222` |
| 서브넷 마스크 | `255.255.255.0` |
| 라우터 | (비움) |

같은 대역에 다른 장비가 `.222`를 쓰고 있으면 `.100`~`.200` 중 하나로 바꾼다. 로봇 내부 주소인 `.161`, `.164`는 피한다.

### 1-3. 인터페이스 이름 확인

```bash
ifconfig | awk '/^[a-z]/{i=$1; sub(":","",i)} /inet 192\.168\.123\./{print i}'
```

출력이 `en5`이면 인터페이스 이름은 **`en5`** 이다. 이하 `<iface>` 자리에 이 이름을 넣는다. 아무것도 출력되지 않으면 1-2의 IP 설정이 적용되지 않은 것이다.

> **`<iface>`를 그대로 입력하지 않는다.** zsh는 `<`를 입력 리다이렉트로 해석해 `zsh: parse error near '\n'` 오류를 낸다. 반드시 실제 이름으로 바꾼다. 예: `python 00_check_connection.py en5`
>
> 매번 입력하기 번거로우면 변수로 저장해 쓴다.
> ```bash
> export IFACE=$(ifconfig | awk '/^[a-z]/{i=$1; sub(":","",i)} /inet 192\.168\.123\./{print i}')
> echo $IFACE                      # en5 등이 나오는지 확인
> python 00_check_connection.py $IFACE
> ```

### 1-4. 통신 확인

```bash
ping -c 3 192.168.123.161     # PC1 (운동 제어)
ping -c 3 192.168.123.164     # PC2 (사용자 개발용, EDU)
```

| 결과 | 판단 |
| --- | --- |
| 둘 다 응답 | 정상 → 2단계 |
| `.164`만 응답 없음 | PC2 미부팅이거나 EDU가 아님. 2단계는 진행 가능하지만 카메라(8단계)는 불가 |
| 둘 다 응답 없음 | 케이블, 어댑터, IP 설정을 확인한다. 어댑터의 `ifconfig` 상태가 `status: active`인지 본다 |

### 1-5. macOS 방화벽

처음 실행할 때 "python이 들어오는 네트워크 연결을 허용하겠습니까?" 창이 뜨면 **허용**을 누른다. 거부했다면 시스템 설정 → 네트워크 → 방화벽 → 옵션에서 python을 허용으로 바꾼다.

---

## 2. 읽기 전용 점검 (로봇이 움직이지 않음)

```bash
python 00_check_connection.py <iface>
```

정상 출력 예:

```
[OK]   rt/lowstate          quat=[...]
[OK]   rt/lf/odommodestate  pos=[...]
[OK]   sport  GetFsmId        code=0 fsm_id=...
[OK]   arm    GetActionList   code=0 actions=...
[OK]   voice  GetVolume       code=0 volume=...
RESULT: ALL OK
```

| 증상 | 조치 |
| --- | --- |
| `rt/lowstate` FAIL | ping이 되는데 DDS가 안 됨 → 인터페이스 이름, 방화벽(1-5), Wi-Fi를 끄고 재시도 |
| `rt/lf/odommodestate` WARN | State Estimator 버전이 낮거나 IDL 차이. 걷기 방법 B(6단계)만 영향, 나머지는 진행 가능 |
| RPC `code=3102` / `3104` | 서비스 응답 없음. 로봇 부팅 완료 여부, 리모컨이 다른 모드를 점유하고 있지 않은지 확인 |

- [ ] 기록: `fsm_id` = ______ · 지원 동작 목록 = ______ · 볼륨 = ______

---

## 3. 안전 상태 확인: 댐핑

로봇을 현수대에 매단 상태에서 진행한다.

```bash
python 01_posture.py <iface> damp
```

- 정상: 관절이 저항감 있게 천천히 처진다(힘이 완전히 빠지지는 않음). 로그 마지막 줄 `fsm_now`가 `fsm_id=1`이다.
- [ ] **리모컨 댐핑도 한 번 시험**해 같은 상태가 되는지 확인한다.

---

## 4. 일어서기

### 4-A. 현수대에 매단 상태 (권장, 쪼그려 앉는 동작 없음)

`standup`(706)은 쪼그려 앉은 자세에서 일어서는 동작이라, 매달린 상태에서는 거부되거나 스탠드에 부딪힐 수 있다. 매달린 상태에서는 다음 순서로 기동한다.

1. **서서 고정 FSM 번호 확인** (최초 1회, 읽기 전용): `python diag_fsm.py <iface> --watch 60`을 켜 둔 채 리모컨으로 "서서 고정(Lock Stand)"에 진입시키고, 로그의 `fsm_id`를 기록한다. 기록값: ______
2. `python 01_posture.py <iface> damp`
3. `python 01_posture.py <iface> lockstand --lock-id <1에서 확인한 값>`: 다리가 펴진 자세로 고정된다. 균형 제어는 하지 않는다. SDK에 없는 번호라 `yes`를 **두 번** 입력해야 한다(부록 A-6).
4. 로프를 내려 **두 발이 바닥에 닿게** 한다.
5. `python 01_posture.py <iface> start`: FSM 500, 균형 제어를 켜고 선다. 이 상태에서 걷기·제스처가 가능하다.
6. 안정적으로 서 있으면 로프를 약간 느슨하게 한다(여전히 걸린 상태).

각 명령 뒤 `[WARN] FSM is ..., expected ...`가 나오면 전환이 거부된 것이다. 자세나 발 접지 상태를 확인한다.

### 4-B. 바닥에 쪼그려 앉은 상태

**안전 담당 확인**: 현수대에 매달렸고, 발이 바닥에 닿아 있으며, 주변에 사람이 없다.

```bash
python 01_posture.py <iface> standup      # 'yes' 입력
```

- 정상: 0.5초 댐핑 후 스스로 일어선다. 다 선 뒤 로프를 약간 느슨하게 한다(여전히 걸린 상태).
- 실패(`[WARN] Squat2StandUp failed`)이거나 동작이 이상하면 `damp` 명령 또는 리모컨으로 댐핑한다.
- 앉히기: `python 01_posture.py <iface> squat`
- 높이 변경(선택): `... high` / `... low`

- [ ] 일어서기 성공 · 소요 시간 ____ 초

---

## 5. 걷기 A: 시간 기반 경로 (현수대)

처음에는 `02_walk_timed.py`의 `ROUTE`를 짧게 줄여서 실행한다. 예: `[(0.2, 0.0, 0.0, 2.0)]`

```bash
python 02_walk_timed.py <iface>           # 'yes' 입력, Ctrl+C = 즉시 정지
```

- 정상: 제자리 또는 로프 범위 안에서 걸음을 내딛고, 끝나면 `StopMove`로 멈춘다.
- [ ] 현수대 보행 확인 → 로프를 풀고 표시한 구역 안에서 원래 `ROUTE`로 재실행
- [ ] 기록: 목표 1.2m 전진 시 실제 이동 ____ m, 90° 회전 시 실제 ____ °

> 이동량이 다르면 `ROUTE`의 지속시간을 보정한다. 바닥 재질에 따라 미끄러짐이 다르다.

---

## 6. 걷기 B: 오도메트리 웨이포인트

2단계에서 `rt/lf/odommodestate`가 **OK**였을 때만 진행한다. 처음에는 `WAYPOINTS`를 `[(0.5, 0.0)]`처럼 짧게 둔다.

```bash
python 03_walk_waypoints.py <iface>
```

- 정상: 목표점 15cm 안에 도착하면 `waypoint_reached`가 기록되고 멈춘다.
- odometry가 0.5초 이상 끊기면 `odom_stale_abort`로 스스로 멈춘다.
- [ ] 기록: 목표 (0.5, 0) → 실제 도착 위치 (____, ____)

---

## 7. 팔 제스처

서 있는 상태에서 진행한다. 팔이 닿는 범위(약 1m)에 사람이 없어야 한다.

```bash
python 04_arm_action.py <iface> --list            # 로봇이 지원하는 목록 확인 (움직이지 않음)
python 04_arm_action.py <iface> "high wave"       # 'yes' → 3초 후 자동 release arm
python 04_arm_action.py <iface> "shake hand" --hold 5
```

| 확인할 제스처 | 결과 |
| --- | --- |
| `high wave` (26) | ☐ 성공 ☐ 실패 |
| `face wave` (25) | ☐ 성공 ☐ 실패 |
| `shake hand` (27) | ☐ 성공 ☐ 실패 |
| `clap` (17) | ☐ 성공 ☐ 실패 |
| `reject` (22) | ☐ 성공 ☐ 실패 |
| `hug` (19) | ☐ 성공 ☐ 실패 |

`ExecuteAction failed`가 나오면 로봇이 서 있는 상태(4단계 완료)인지 확인한다.

---

## 8. 음성·LED

```bash
python 05_audio.py <iface> volume                 # 현재 볼륨 확인
python 05_audio.py <iface> volume 70
python 05_audio.py <iface> led 0 255 0            # 초록
python 05_audio.py <iface> tts "Hello, nice to meet you."
python 05_audio.py <iface> tts "안녕하세요, 만나서 반갑습니다."   # 한국어 지원 여부 확인
python 05_audio.py <iface> wav ../example/g1/audio/test.wav
python 05_audio.py <iface> led 0 0 255            # 파랑 (대기)
```

- [ ] 영어 TTS ☐ 정상 · 한국어 TTS ☐ 정상 ☐ 무음/오류 · WAV ☐ 정상 · LED ☐ 정상
- 한국어 TTS가 안 되면 외부 TTS로 16kHz·모노·16bit WAV를 만들어 `wav`로 재생한다.

---

## 9. 헤드 카메라 (PC2, EDU 전용)

1-4에서 `.164`가 응답할 때만 진행한다. 연구용 PC에서 스크립트를 PC2로 복사한 뒤 SSH로 실행한다.

```bash
scp 06_head_camera_pc2.py unitree@192.168.123.164:~/
ssh unitree@192.168.123.164
# --- PC2 안 ---
pip install pyrealsense2 opencv-python       # 최초 1회 (PC2 인터넷 연결 필요)
python3 06_head_camera_pc2.py --frames 5 --out head_cam
exit
# --- 연구용 PC ---
scp -r unitree@192.168.123.164:~/head_cam ./
```

- [ ] 이미지 저장 확인 · 중앙 거리 값이 실제 거리와 비슷한지 확인 (____ m)
- PC2 비밀번호는 로봇 문서를 참고한다.

---

## 10. Wizard-of-Oz 콘솔 통합 테스트

7~8단계가 모두 통과한 뒤에 진행한다.

```bash
python 07_woz_console.py <iface>
```

| 키 | 동작 |
| --- | --- |
| `w` / `s` / `a` / `d` | 전진 / 후진 / 좌회전 / 우회전 (입력 1회당 약 1초 이동) |
| `space` + Enter | 정지 |
| `1`~`4` | 인사 / 악수 / 박수 / 거절 |
| `5`, `6` | 인사말 / 작별 인사 발화 |
| `b` | LED 파랑 |
| `z` | 댐핑 (소프트 비상정지) |
| `m` | 로그에 메모 남기기 |
| `q` | 종료 (`StopMove` 전송) |

- [ ] 실험 시나리오(예: 접근 → 멈춤 → 인사 → 발화)를 한 번 끝까지 실행하고 `scripts/logs/woz_*.jsonl`에 기록이 남는지 확인

---

## 11. 종료 절차

1. `python 01_posture.py <iface> squat` → 쪼그려 앉기
2. 로봇을 현수대에 다시 건다.
3. `python 01_posture.py <iface> damp`
4. 로봇 전원을 끈다(사용설명서 절차를 따른다).
5. `scripts/logs/`의 로그를 실험 날짜 폴더로 백업한다.

---

## 비상 상황 대응

| 상황 | 즉시 조치 |
| --- | --- |
| 예상과 다른 동작, 넘어질 것 같음 | **리모컨 댐핑** (1순위) |
| 걷기 중 멈추지 않음 | 스크립트 터미널에서 `Ctrl+C` → 안 되면 리모컨 댐핑 |
| 통신 끊김 (스크립트 오류·멈춤) | 리모컨 댐핑. `Move()` 명령은 약 1초 뒤 자동으로 만료되지만 의존하지 않는다 |
| 넘어짐 | 댐핑 상태로 둔 채 손상을 확인한다. 등을 대고 누웠고 평평한 바닥일 때만 `01_posture.py <iface> lie2stand` |

---

## 테스트 기록표

| 항목 | 날짜 | 결과 | 메모 |
| --- | --- | --- | --- |
| 1 네트워크 (ping .161/.164) | | | |
| 2 읽기 전용 점검 | | | fsm_id / odom |
| 3 댐핑 (코드·리모컨) | | | |
| 4 일어서기 | | | |
| 5 걷기 A (현수대 → 바닥) | | | 이동 오차 |
| 6 걷기 B (웨이포인트) | | | 도착 오차 |
| 7 팔 제스처 | | | 지원 목록 |
| 8 음성·LED | | | 한국어 TTS |
| 9 헤드 카메라 | | | |
| 10 WoZ 통합 | | | |

문제가 생기면 [unitree_g1_simulator.md](unitree_g1_simulator.md) 8번 섹션 형식(증상 | 원인 / 해결)으로 기록해 두면 이후 정리하기 쉽다.

---

## 부록 A. G1 SDK에 정의된 자세 (`LocoClient`)

출처: `unitree_sdk2py/g1/loco/g1_loco_client.py`. 자세 전환은 모두 `SetFsmId(id)`로 FSM 번호를 보내는 방식이다.

### A-1. FSM 상태 전환

| 메서드 | FSM ID | 의미 | 사용 조건 / 주의 | `01_posture.py` 명령 |
| --- | --- | --- | --- | --- |
| `ZeroTorque()` | 0 | 모터 힘 완전 해제 | 매달지 않으면 즉시 넘어짐. 전원 직후 상태도 0 | (위험해서 제공 안 함) |
| `Damp()` | 1 | 댐핑. 안전 상태 | 비상정지 용도. 실물에서 동작 확인 | `damp` |
| `Sit()` | 3 | 앉기 | 진입 조건 미확인 | `sit` |
| `Start()` | 500 | 주 운동 모드: 균형, 보행, 팔 동작 | **두 발이 바닥에 닿은 상태**에서만 | `start` |
| `Lie2StandUp()` | 702 | 누운 자세에서 일어서기 | 등을 대고 누운 상태, 단단하고 평평한 바닥 | `lie2stand` |
| `Squat2StandUp()` | 706 | 쪼그린 자세에서 일어서기 | 바닥에 쪼그린 상태. 매달린 상태에서는 거부됨(실물 확인) | `standup` (Damp → 0.5초 → 706) |
| `StandUp2Squat()` | 706 | 선 자세에서 쪼그리기 | `Squat2StandUp`과 같은 번호(상태에 따라 방향이 바뀌는 토글로 보임) | `squat` |

### A-2. 서 있는 상태의 보조 설정

| 메서드 | API ID | 의미 | `01_posture.py` 명령 |
| --- | --- | --- | --- |
| `HighStand()` | 7104 `SetStandHeight(2³²−1)` | 서 있는 높이 최대 | `high` |
| `LowStand()` | 7104 `SetStandHeight(0)` | 서 있는 높이 최소 | `low` |
| `SetBalanceMode(mode)` / `BalanceStand(mode)` | 7102 | 균형 모드 (값 정의 없음) | - |
| `SetSpeedMode(mode)` | 7107 | 속도 모드 (값 정의 없음) | - |
| `SwitchToInternalCtrl(mode)` | 7111 | 내장 제어 복귀: `LAST`(0) / `PASSIVE`(1) / `WALKRUN`(2) | - |
| `SwitchToUserCtrl()` | 7110 | 사용자(저수준) 제어로 전환 | - |

### A-3. 상태 조회

| 메서드 | API ID | 비고 |
| --- | --- | --- |
| `GetFsmId()` | 7001 | 현재 FSM 번호. 실물 동작 확인 |
| (래퍼 없음) | 7002 FSM mode, 7003 balance mode, 7005 stand height | `diag_fsm.py`가 직접 호출 |

### A-4. 자세가 아닌 팔 동작 (참고)

| 메서드 | 내용 |
| --- | --- |
| `WaveHand(turn_flag=False)` | 손 흔들기. `True`면 돌아서며 흔듦 |
| `ShakeHand()` | 악수: 내밀기와 거두기를 번갈아 함 (두 번 호출) |

### A-5. SDK에 없는 자세: 서서 고정 (Lock Stand)

G1 SDK에는 정의가 없다. 같은 SDK의 다른 로봇 정의는 다음과 같다.

| 로봇 | FSM 4 | Start |
| --- | --- | --- |
| H2 | `StandUp()` = 4 | 601 |
| R1 | `Stance()` = 4 | 811 |
| H1 | `StandUp()` = 2 (체계가 다름) | 204 |
| G1 | **정의 없음** | 500 |

0 / 1 / 3이 G1·H2·R1에서 같으므로 G1도 **4일 가능성이 높지만 확정이 아니다.** `diag_fsm.py`로 리모컨 동작을 관찰해 확인한 뒤 `01_posture.py <iface> lockstand --lock-id <번호>`로 사용한다.

### A-6. 안전 확인 규칙

| 경우 | 확인 |
| --- | --- |
| `damp` | 확인 없음 (비상 시 즉시 실행) |
| SDK에 정의된 FSM (0, 1, 3, 500, 702, 706)과 높이 설정 | `yes` 1회 (`--yes`로 생략 가능) |
| **SDK에 없는 FSM** (`lockstand`, `diag_fsm.py --send <정의 안 된 번호>`) | `yes` 1회 + **`yes` 1회 더**. 두 번째는 `--yes`로도 생략 불가 |
| `standup`을 FSM 0/1이 아닌 상태에서 실행 | **실행 거부**. 서 있는 로봇에 Damp가 먼저 들어가 주저앉는 것을 막는다 |
