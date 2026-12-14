# m3-1 클라우드에 내 작업 공간 만들고 AI 붙여 보기

AWS 서울 리전(`ap-northeast-2`)에 EC2 인스턴스 1대를 만들어 SSH로 접속하고,
웹 서버 응답과 AI API 호출을 확인한 뒤 자원을 정리한 기록이다.

## 문서

| 파일 | 내용 |
|---|---|
| [docs/run-log.md](docs/run-log.md) | IAM 사용자 접근, 인스턴스 생성·접속, 웹 서버 응답, AI API 호출 기록 |
| [docs/cleanup-checklist.md](docs/cleanup-checklist.md) | 자원 목록과 과금 시작 시점, 정리 후 조회 결과, CloudTrail 이벤트 |
| [docs/troubleshooting.md](docs/troubleshooting.md) | 실습 중 받은 오류 메시지와 그때 한 조치 |

## 실습 환경

- 클라우드: AWS, 서울 리전 `ap-northeast-2`
- 인스턴스: EC2 `t3.micro` 1대
- 웹 서버: Nginx
- AI API: Google AI Studio (Gemini)

## 저장소에 넣지 않은 것

- 프라이빗 키 파일(`*.pem`) — `.gitignore`로 차단
- AI API 키 값 — 인스턴스 안에서 환경변수로만 다뤘다
