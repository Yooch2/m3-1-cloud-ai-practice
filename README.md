# m3-1 클라우드에 내 작업 공간 만들고 AI 붙여 보기

AWS 서울 리전(`ap-northeast-2`)에 EC2 인스턴스 1대를 만들어 SSH로 접속하고, 인스턴스
안에서 웹 서버 응답과 AI API 호출을 확인한 뒤 자원을 전부 정리한 기록이다.
실습일은 2026-12-15이고, 인스턴스는 20:54:35에 시작해 21:21:41에 종료했다
(실행 상태 26분 25초, 중간에 보너스 과제로 41초 중지). 실제로 나간 비용은 약 $0.0084다.

## 문서

| 파일 | 내용 |
|---|---|
| [docs/run-log.md](docs/run-log.md) | 실습 전 준비, IAM 사용자 접근, 인스턴스 생성·접속, 웹 서버 응답, AI API 호출, **보너스 과제** |
| [docs/cleanup-checklist.md](docs/cleanup-checklist.md) | 자원 목록과 과금 시작 시점, 정리 과정, 정리 후 재조회 결과, CloudTrail 이벤트 |
| [docs/troubleshooting.md](docs/troubleshooting.md) | 실습 중 받은 오류 메시지 원문과 그때 한 조치 4건 |
| [call_once.py](call_once.py) | AI API를 한 번 호출해 상태 코드와 응답 본문 원문을 출력하는 스크립트 |

## 미션 요구사항과 기록 위치

### 4절 기능 요구 사항

| 요구사항 | 한 일 | 기록 위치 |
|---|---|---|
| 준비 — 루트 사용자 MFA 설정 | `AccountMFAEnabled: 1` 확인 (조직이 설정한 것이라 확인까지만) | [run-log 0-1](docs/run-log.md#0-1-계정과-루트-사용자-mfa) |
| 준비 — 요금 플랜과 예상 비용 확인 | 조직 SCP가 비용·예산 조회를 거부 → Pricing API로 단가 직접 조회 | [run-log 0-2](docs/run-log.md#0-2-요금-플랜과-예상-비용-확인) · [troubleshooting 3](docs/troubleshooting.md) |
| 준비 — AI API 키 발급과 데이터 사용 정책 확인 | Google AI Studio 선택, 무료 등급의 데이터 사용 조항 확인 | [run-log 0-3](docs/run-log.md#0-3-ai-api-서비스-선택과-데이터-사용-정책-확인) |
| 1 — IAM 사용자 생성과 권한 부여 | `codyssey-practice` + 관리형 정책 3개 | [run-log 1-1](docs/run-log.md#1-1-사용자-생성과-권한-부여) |
| 1 — 루트가 아닌 IAM 사용자로 콘솔 접속 | 계정 메뉴와 리전 선택기 화면 | [run-log 1-2](docs/run-log.md#1-2-콘솔-접근-확인) |
| 1 — CloudShell에서 계정 번호와 ARN 확인 | `aws sts get-caller-identity` | [run-log 1-3](docs/run-log.md#1-3-계정-번호와-사용자-arn-확인) |
| 2 — `t3.micro` 인스턴스 1개 생성 | `i-06220d0c26746d45d`, Ubuntu 26.04.1 LTS | [run-log 2-1](docs/run-log.md#2-1-생성한-인스턴스) |
| 2 — 키페어 이름·보관 위치·생성 시각 | `m3-1-key`, `~/.ssh/`, 20:51:56 KST | [run-log 2-2](docs/run-log.md#2-2-키페어) |
| 2 — 키 파일 권한을 본인으로 제한 | `0644` → `400` (거부 오류 겪고 조치) | [run-log 2-3](docs/run-log.md#2-3-접속-전-확인--키-파일-권한) · [troubleshooting 2](docs/troubleshooting.md) |
| 2 — SSH 22를 자신의 IP에서만 허용 | `112.166.158.21/32`, 내 공인 IP와 대조 | [run-log 2-4](docs/run-log.md#2-4-접속-전-확인--보안-그룹-ssh-22tcp-허용-출처) |
| 2 — 인스턴스 내부에서 명령어 실행 | `hostname`, `whoami`, OS 확인 | [run-log 2-5](docs/run-log.md#2-5-원격-접속-후-명령어-실행) |
| 3 — 웹 서버 설치와 실행 | Nginx 1.28.3, `systemctl` 상태와 80번 포트 확인 | [run-log 3-1](docs/run-log.md#3-1-설치와-실행) |
| 3 — 응답할 페이지 구성 | `/var/www/html/index.html` 201바이트 | [run-log 3-2](docs/run-log.md#3-2-응답할-페이지-구성) |
| 3 — 인스턴스 내부에서 HTTP 200 확인 | `HTTP/1.1 200 OK`, `Server: nginx/1.28.3 (Ubuntu)` | [run-log 3-3](docs/run-log.md#3-3-http-200-응답-확인) |
| 4 — 키를 환경변수로 설정, 코드·제출물에 노출 금지 | 파일(600) + 세션 환경변수, 코드에는 키 없음 | [run-log 4-1](docs/run-log.md#4-1-키를-환경변수로-다룬-방법) |
| 4 — 설정 방법 선택과 키가 저장될 수 있는 곳 설명 | 선택지 4개 비교표 + 남을 수 있는 자리 5가지 | [run-log 4-2](docs/run-log.md#4-2-이-방법을-고른-이유와-키-값이-남을-수-있는-자리) |
| 4 — 인스턴스 내부에서 호출, 상태 코드와 본문 원문 | 상태 200, 모델 `gemini-3.5-flash-lite`, 35토큰 | [run-log 4-3](docs/run-log.md#4-3-호출-결과) |
| 4 — 실습 후 남은 키 값 확인과 제거 | 검출 1건(`~/.ai_api_key`)만, `shred -u`로 제거 | [run-log 4-4](docs/run-log.md#4-4-실습-후-키-값-제거) |
| 5 — 자원 5종의 식별자와 생성 시각 정리 | 6종(IAM 사용자 추가). 출력에 시각 없는 자원은 `해당 없음` | [checklist 1](docs/cleanup-checklist.md#1-자원-점검-체크리스트) |
| 5 — 인스턴스 종료와 불필요한 자원 삭제 | 인스턴스·볼륨·키페어·보안그룹·IAM 사용자·로컬 키 파일 | [checklist 3](docs/cleanup-checklist.md#3-정리-과정) |
| 5 — 다시 조회해 정리 여부 확인 | 콘솔 목록 개수 표시 + 명령 출력 | [checklist 4](docs/cleanup-checklist.md#4-정리-후-다시-조회한-결과) |
| 5 — CloudTrail 생성·종료 이벤트의 시각·사용자·인스턴스 ID | 2건 모두 `codyssey-practice` | [checklist 5](docs/cleanup-checklist.md#5-cloudtrail-이벤트-기록) |
| 5 — 자원별 과금 시작 시점을 직접 조사해 설명 | Pricing API 조회 + 꺼도 과금되는 자원 구분 | [checklist 2](docs/cleanup-checklist.md#2-자원별-과금-시작-시점과-비용-발생-여부) |

### 2절 산출물 기준

| 기준 | 지킨 방법 |
|---|---|
| 스크린샷 대신 출력 원문을 코드 블록에 | 이미지 파일 0개. 콘솔 화면도 화면에 뜬 글자를 옮겨 적었다 |
| 자원 식별자를 실행 기록과 체크리스트에서 동일하게 | 6개 식별자를 두 문서에서 대조 확인 |
| 보너스로 바뀐 공인 IPv4는 다시 켠 뒤 값을 체크리스트에 | 체크리스트 표에 `43.201.99.182`(재시작 후) |
| API 키·비밀번호·키 파일을 저장소에 넣지 않기 | `.gitignore`로 `*.pem` 차단, 커밋 히스토리 전체를 키 값으로 검색해 0건 |

## 보너스 과제 — 껐다 켠 사이에 무엇이 남고 무엇이 사라지는가

요구사항 5의 정리를 하기 전에, 요구사항 2에서 만든 같은 인스턴스를 중지했다가 다시 켜고
중지 전과 재시작 후를 같은 항목으로 비교했다. **전체 비교 표(16개 항목)는
[run-log 5절](docs/run-log.md#5-보너스-인스턴스를-껐다-켠-뒤-남은-것과-사라진-것)에 있다.**

한 줄로 요약하면 **디스크에 쓴 것은 남고, 메모리에 있던 것과 자동으로 할당받은 공인 IP는
사라진다.**

| | 항목 |
|---|---|
| **남은 것** | 인스턴스 ID, 프라이빗 IP, 호스트명, 가용 영역, EBS 볼륨 ID, 루트 디스크 UUID, 홈 디렉터리 파일, 웹 페이지 파일, Nginx 서비스와 자동 시작 설정, HTTP 200 응답 |
| **사라진 것** | 공인 IPv4 주소 (`15.164.169.222` → `43.201.99.182`), 환경변수, uptime |
| **갱신된 것** | 부팅 시각, AWS `LaunchTime` |

중지 상태에서 조회하면 공인 IP 칸이 `null`이 되고, **볼륨은 중지 중에도 `in-use`로 붙어
있다.** 그래서 끄는 것만으로는 볼륨 요금이 멈추지 않는다.

표 뒤에 [서버를 오래 켜 두게 될 때 먼저 확인할 것 5가지](docs/run-log.md#서버를-오래-켜-두게-될-때-먼저-확인할-것)를
정리했다 — 공인 IP가 바뀌어도 되는 구조인지, 꺼도 나가는 요금이 뭔지, `t3.micro`의 CPU
크레딧, 열어 둔 포트와 접근 출처, 보안 업데이트다.

## 실습 환경

| 항목 | 값 |
|---|---|
| 클라우드 | AWS, 서울 리전 `ap-northeast-2` |
| 접근 계정 | 실습용 IAM 사용자 `codyssey-practice` (루트 아님, 실습 후 삭제) |
| 인스턴스 | EC2 `t3.micro` 1대, `i-06220d0c26746d45d` |
| 운영체제 | Ubuntu 26.04.1 LTS (`ami-092b1329d209924aa`) |
| 스토리지 | EBS gp3 8GiB, `vol-0852c78013c3cccff` |
| 웹 서버 | Nginx 1.28.3 |
| 프로그래밍 언어 | Python 3.14.4, 표준 라이브러리만 사용 |
| AI API | Google AI Studio, 모델 `gemini-3.5-flash-lite` |

## 결과 요약

| 확인한 것 | 결과 |
|---|---|
| 루트가 아닌 IAM 사용자로 접근 | `arn:aws:iam::344530146249:user/codyssey-practice` |
| SSH 22번 허용 출처 | `112.166.158.21/32` (내 노트북 공인 IP 하나만) |
| 키 파일 권한 | `-r--------` (400) |
| 인스턴스 내부 HTTP 응답 | `HTTP/1.1 200 OK`, `Server: nginx/1.28.3 (Ubuntu)` |
| AI API 호출 | 상태 코드 `200`, 모델 `gemini-3.5-flash-lite`, 합계 35토큰 |
| 자원 정리 | 인스턴스 `terminated`, 볼륨 0개, 키페어·보안 그룹·IAM 사용자 조회 안 됨 |
| CloudTrail | `RunInstances` 20:54:35 / `TerminateInstances` 21:21:41, 둘 다 `codyssey-practice` |
| 실제 비용 | $0.008382 (약 12원) — Pricing API 단가 × CloudTrail 시각 기준 가동 시간 |

## 이 실습에서 알게 된 것

- **꺼도 돈이 계속 나가는 자원이 있다.** 인스턴스를 중지하면 인스턴스 시간 요금은 멈추지만
  EBS 볼륨은 붙어 있는 동안 계속 과금된다. 중지 상태에서 조회했을 때 볼륨이 여전히
  `in-use`였던 것이 그 근거다.
- **껐다 켜면 공인 IPv4 주소가 바뀐다.** 고정이 필요하면 Elastic IP를 써야 하는데,
  Pricing API를 보면 `Idle`과 `In-use` 요금이 둘 다 시간당 $0.005로 같다. 받아 두고 안 쓰면
  그냥 돈만 나간다.
- **오류는 상태 코드부터 읽으면 범위가 좁혀진다.** AI API가 404를 돌려줬을 때 401(키)도
  403(권한)도 429(한도)도 아니라는 것에서 키 문제가 아님을 먼저 알 수 있었고, 메시지가
  지목한 모델 이름을 바꾸니 바로 해결됐다. SSH 거부도 마지막 줄의
  `Permission denied (publickey)`가 아니라 그 위의 `bad permissions`가 진짜 원인이었다.
- **권한을 적게 주면 화면에도 드러난다.** 실습용 사용자에게 EC2·CloudShell·CloudTrail
  권한만 줬더니 콘솔 계정 메뉴의 계정 이름 칸이 `액세스 거부됨`으로 나왔다.

## 저장소에 넣지 않은 것

- 프라이빗 키 파일(`*.pem`) — `.gitignore`로 차단했고, 실습이 끝난 뒤 클라우드에 등록된
  키페어와 로컬 파일을 모두 삭제했다.
- AI API 키 값 — 인스턴스 안에서 권한 600인 파일과 환경변수로만 다뤘고, 실습 후 지웠다.
  저장소 작업 트리와 커밋 히스토리 전체를 키 값으로 검색해 0건인 것을 확인했다.
