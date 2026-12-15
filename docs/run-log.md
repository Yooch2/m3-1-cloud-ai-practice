# 클라우드 인스턴스 및 AI API 실행 기록

- 실습일: 2026-12-15
- 리전: 아시아 태평양(서울) `ap-northeast-2`
- 시각은 AWS 출력이 UTC라서 UTC 뒤에 KST를 괄호로 같이 적었다.

| 절 | 내용 | 미션 요구사항 |
|---|---|---|
| [0](#0-실습-전-준비) | 실습 전 준비 — 루트 MFA, 요금 플랜, 데이터 사용 정책 | 4절 준비 단락 |
| [1](#1-실습용-iam-사용자-접근) | 실습용 IAM 사용자 접근 — 계정 번호와 ARN | 4절 1번 |
| [2](#2-인스턴스-생성과-키-접속) | 인스턴스 생성과 키 접속 — 식별자, 키 권한, SSH 허용 출처 | 4절 2번 |
| [3](#3-인스턴스-내부-응답-확인) | 인스턴스 내부 응답 확인 — 실행 명령어와 HTTP 200 상태줄 | 4절 3번 |
| [4](#4-ai-api-호출과-키-관리) | AI API 호출과 키 관리 — 요청 1건, 응답 원문, 환경변수 | 4절 4번 |
| [5](#5-보너스-인스턴스를-껐다-켠-뒤-남은-것과-사라진-것) | **보너스 — 껐다 켠 뒤 남은 것과 사라진 것 (표 한 장)** | **5절 보너스** |


## 0. 실습 전 준비

### 0-1. 계정과 루트 사용자 MFA

실습에 쓴 계정은 수업에서 받아 쓰던 AWS 계정(`344530146249`)이다. 처음에는 개인 계정을
새로 만들려다가, 쓰던 계정으로 미션에 필요한 작업(EC2, CloudShell, CloudTrail, 리전 선택)이
전부 되는 것을 확인하고 그대로 쓰기로 했다. 막힌 항목은 숨기지 않고 기록으로 남겼다
([troubleshooting.md](troubleshooting.md) 1번, 3번).

루트 사용자의 MFA 설정 여부를 확인했다.

```
$ aws iam get-account-summary --query "SummaryMap.AccountMFAEnabled" --output text
1
```

`1`은 루트 사용자에 MFA가 설정돼 있다는 뜻이다. 다만 이 계정은 상위 조직
(`arn:aws:organizations::556073117288:organization/o-atbedhir51`)의 멤버 계정이고 루트
자격 증명을 내가 갖고 있지 않아서, 이 MFA는 내가 건 것이 아니라 조직 쪽에서 설정한 것이다.
내가 한 일은 설정 여부를 확인한 것까지다.

### 0-2. 요금 플랜과 예상 비용 확인

요금 플랜과 예산 알림은 이 계정에서 확인할 수 없었다. 상위 조직의 서비스 제어 정책이
비용·예산 관련 호출을 막고 있기 때문이다(오류 원문은 [troubleshooting.md](troubleshooting.md)
3번). 멤버 계정이라 결제가 조직의 관리 계정으로 통합되는 구조이기도 하다.

대신 쓸 자원의 단가를 AWS Pricing API로 직접 조회해서 예상 비용을 계산했다. 계산 내역과
자원별 과금 시작 시점은 [cleanup-checklist.md](cleanup-checklist.md) 2절에 있다.
한두 시간 켜 두는 기준으로 몇 센트 수준이어서, 예산 알림 대신 실습을 끝내는 대로 바로
자원을 정리하는 쪽으로 비용을 관리했다.

### 0-3. AI API 서비스 선택과 데이터 사용 정책 확인

Google AI Studio(Gemini)를 골랐다. 결제 수단을 등록하지 않고 키를 받을 수 있고, 응답
본문에 모델 이름과 사용량이 함께 들어 있어 미션이 읽으라고 한 항목을 그대로 확인할 수
있기 때문이다.

키를 받기 전에 약관의 데이터 사용 정책을 확인했다. 확인한 내용은 이렇다.

- 무료 할당량으로 쓰는 경우, 내가 보낸 프롬프트와 받은 응답을 Google이 제품과 서비스,
  머신러닝 기술을 제공·개선·개발하는 데 사용한다.
- 품질 관리를 위해 **사람인 검토자가 입력과 출력을 읽고 주석을 달 수 있다.** 검토 전에
  Google 계정, API 키, 클라우드 프로젝트와의 연결은 끊는다고 돼 있다.
- 그래서 약관이 직접 "민감한 정보, 기밀 정보 또는 개인 정보를 무료 서비스에 제출하지
  마세요"라고 적어 두었다.
- 유료로 쓰는 경우에는 이 조항이 다르게 적용된다. 다만 유럽 경제 지역·스위스·영국
  사용자는 무료로 쓰더라도 유료 서비스 쪽 조항이 적용된다.

이 정책 때문에 실습용 프롬프트를 `"한 문장으로 자기소개를 써 주세요"`로 정했다. 내 정보나
이 계정에 관한 내용을 한 글자도 넣지 않아도 호출이 되는지 확인할 수 있는 문장이어서다.
API 호출을 시험해 보는 것이 목적이지 내 데이터를 넣어 보는 것이 목적이 아니므로,
사람이 읽어도 문제가 없는 내용만 보냈다.

## 1. 실습용 IAM 사용자 접근

### 1-1. 사용자 생성과 권한 부여

루트 계정으로 실습하지 않기 위해 실습 전용 IAM 사용자 `codyssey-practice`를 만들었다.
생성 시각은 2026-12-14T14:31:08Z (2026-12-14 23:31:08 KST)이다.

미션에서 필요한 작업이 EC2 조작, CloudShell 사용, CloudTrail 이벤트 조회라서
관리형 정책 3개만 붙였다. 관리자 권한을 통째로 주지 않은 이유는, 이 사용자로 할 일이
정해져 있어서 그 범위를 넘는 권한은 받을 필요가 없기 때문이다.

```
$ aws iam list-attached-user-policies --user-name codyssey-practice --output table
--------------------------------------------------------------------------------------------
|                                 ListAttachedUserPolicies                                 |
+------------------------------------------------------------------------------------------+
||                                    AttachedPolicies                                    ||
|+-------------------------------------------------------+--------------------------------+|
||                       PolicyArn                       |          PolicyName            ||
|+-------------------------------------------------------+--------------------------------+|
||  arn:aws:iam::aws:policy/AmazonEC2FullAccess          |  AmazonEC2FullAccess           ||
||  arn:aws:iam::aws:policy/AWSCloudShellFullAccess      |  AWSCloudShellFullAccess       ||
||  arn:aws:iam::aws:policy/AWSCloudTrail_ReadOnlyAccess |  AWSCloudTrail_ReadOnlyAccess  ||
|+-------------------------------------------------------+--------------------------------+|
```

### 1-2. 콘솔 접근 확인

`codyssey-practice`로 콘솔에 로그인한 뒤 계정 메뉴에서 확인한 내용이다.

```
계정 ID
3445-3014-6249
계정 이름
액세스 거부됨
계정 색상
액세스 거부됨
IAM 사용자
codyssey-practice
```

요약하면 **`codyssey-practice @ 3445-3014-6249`** 로 접근한 것이다.

계정 이름과 계정 색상이 `액세스 거부됨`으로 나오는데, 이 사용자에게는 계정 정보를 읽는
권한을 주지 않았기 때문이다. 권한을 필요한 만큼만 줬다는 것이 화면에서도 드러난다.

리전 선택기에서 고른 리전이다.

```
리전 선택
 아시아 태평양
  서울
  ap-northeast-2
```

### 1-3. 계정 번호와 사용자 ARN 확인

서울 리전 CloudShell에서 실행했다.

```
~ $ aws sts get-caller-identity
{
    "UserId": "AIDAVAN4Y2PEZC6B3Y3QS",
    "Account": "344530146249",
    "Arn": "arn:aws:iam::344530146249:user/codyssey-practice"
}
```

`Arn`이 `user/codyssey-practice`로 끝나므로 루트가 아니라 실습용 IAM 사용자로 접근한 것이
맞다. 루트로 접근했다면 ARN이 `arn:aws:iam::344530146249:root`로 나온다.

## 2. 인스턴스 생성과 키 접속

### 2-1. 생성한 인스턴스

콘솔의 인스턴스 시작 마법사로 만들었다. 미션 지정대로 유형은 `t3.micro`,
운영체제는 Ubuntu LTS를 골랐다.

```
$ aws ec2 describe-instances --region ap-northeast-2 \
    --query 'Reservations[].Instances[].{ID:InstanceId,State:State.Name,Type:InstanceType,AZ:Placement.AvailabilityZone,Launch:LaunchTime,PublicIP:PublicIpAddress,PrivateIP:PrivateIpAddress,Key:KeyName,AMI:ImageId,SG:SecurityGroups[0].GroupName,SGID:SecurityGroups[0].GroupId}'
[
    {
        "ID": "i-06220d0c26746d45d",
        "State": "running",
        "Type": "t3.micro",
        "AZ": "ap-northeast-2c",
        "Launch": "2026-12-15T11:54:35+00:00",
        "PublicIP": "15.164.169.222",
        "PrivateIP": "172.31.43.246",
        "Key": "m3-1-key",
        "AMI": "ami-092b1329d209924aa",
        "SG": "m3-1-sg",
        "SGID": "sg-0846473d2c2017ddc"
    }
]
```

- 인스턴스 식별자: `i-06220d0c26746d45d`
- 시작 시각: 2026-12-15T11:54:35Z (2026-12-15 20:54:35 KST)

사용한 AMI가 Ubuntu LTS가 맞는지 이름으로 확인했다.

```
$ aws ec2 describe-images --region ap-northeast-2 --image-ids ami-092b1329d209924aa \
    --query 'Images[].{Name:Name,Arch:Architecture}'
[
    {
        "Name": "ubuntu/images/hvm-ssd-gp3/ubuntu-resolute-26.04-amd64-server-20261211",
        "Arch": "x86_64"
    }
]
```

연결된 EBS 볼륨이다. 미션 개발 환경이 8~10GiB라서 기본값 8GiB를 그대로 썼다.

```
$ aws ec2 describe-volumes --region ap-northeast-2 \
    --filters Name=attachment.instance-id,Values=i-06220d0c26746d45d \
    --query 'Volumes[].{ID:VolumeId,Size:Size,Type:VolumeType,Created:CreateTime,State:State}'
[
    {
        "ID": "vol-0852c78013c3cccff",
        "Size": 8,
        "Type": "gp3",
        "Created": "2026-12-15T11:54:36.352000+00:00",
        "State": "in-use"
    }
]
```

### 2-2. 키페어

```
$ aws ec2 describe-key-pairs --region ap-northeast-2 --key-names m3-1-key \
    --query 'KeyPairs[].{Name:KeyName,ID:KeyPairId,Created:CreateTime,Type:KeyType}'
[
    {
        "Name": "m3-1-key",
        "ID": "key-0a7fe774971a83090",
        "Created": "2026-12-15T11:51:56.252000+00:00",
        "Type": "rsa"
    }
]
```

- 이름: `m3-1-key` (키페어 ID `key-0a7fe774971a83090`)
- 생성 시각: 2026-12-15T11:51:56Z (2026-12-15 20:51:56 KST)
- 보관 위치: 내 노트북의 `~/.ssh/` 아래에 두었다. 마법사에서 받으면 브라우저 다운로드
  폴더에 떨어지는데, 거기는 다른 파일과 섞이고 실수로 옮기거나 지우기 쉬워서 SSH 키를
  모아 두는 `~/.ssh/`로 옮겼다. 프라이빗 키는 다시 받을 수 없으므로 이 저장소에는
  올리지 않았고 `.gitignore`에 `*.pem`을 넣어 실수로 커밋되지 않게 막았다.

### 2-3. 접속 전 확인 — 키 파일 권한

처음 받은 상태 그대로는 접속이 거부됐다. 오류 원문과 조치는
[troubleshooting.md](troubleshooting.md) 1번에 적었다. 권한을 고친 뒤의 상태다.

```
$ ls -l ~/.ssh/m3-1-key.pem
-r--------@ 1 ych  staff  1678 12월 15 20:51 /Users/ych/.ssh/m3-1-key.pem
```

소유자에게 읽기만 남기고(400) 그룹과 다른 사용자의 권한은 모두 없앴다.

### 2-4. 접속 전 확인 — 보안 그룹 SSH 22/tcp 허용 출처

```
$ aws ec2 describe-security-groups --region ap-northeast-2 --group-ids sg-0846473d2c2017ddc \
    --query 'SecurityGroups[].IpPermissions[].{Proto:IpProtocol,From:FromPort,To:ToPort,Cidr:IpRanges[].CidrIp}'
[
    {
        "Proto": "tcp",
        "From": 22,
        "To": 22,
        "Cidr": [
            "112.166.158.21/32"
        ]
    }
]
```

인바운드 규칙은 22/tcp 하나뿐이고 출처가 `112.166.158.21/32`다. 내 노트북의 공인 IP와
같은지 따로 확인했다.

```
$ curl -s https://checkip.amazonaws.com
112.166.158.21
```

`/32`는 주소 하나만 가리키므로 이 IP에서만 SSH가 열려 있다. `0.0.0.0/0`으로 두면
인터넷 전체에서 22번 포트에 접근할 수 있게 되어 로그인 시도를 계속 받게 된다.

### 2-5. 원격 접속 후 명령어 실행

```
$ ssh -i ~/.ssh/m3-1-key.pem ubuntu@15.164.169.222
Warning: Permanently added '15.164.169.222' (ED25519) to the list of known hosts.
$ hostname
ip-172-31-43-246
$ whoami
ubuntu
$ cat /etc/os-release | head -3
PRETTY_NAME="Ubuntu 26.04.1 LTS"
NAME="Ubuntu"
VERSION_ID="26.04"
$ uptime
 11:56:16 up 1 min,  1 user,  load average: 0.08, 0.05, 0.01
```

`hostname`이 `ip-172-31-43-246`으로 나오는데 앞에서 조회한 프라이빗 IP `172.31.43.246`과
같다. 내 노트북이 아니라 인스턴스 안에서 실행한 것이 이 값으로 확인된다.
접속 계정은 Ubuntu 이미지의 기본 계정인 `ubuntu`다.

## 3. 인스턴스 내부 응답 확인

웹 서버는 Nginx를 골랐다. Ubuntu 저장소에 패키지가 있어서 설치 한 번으로 서비스 등록까지
끝나고, 기본 문서 루트(`/var/www/html`)에 파일만 두면 바로 응답하기 때문이다.

### 3-1. 설치와 실행

```
$ sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq nginx
$ nginx -v
nginx version: nginx/1.28.3 (Ubuntu)
```

패키지 설치만으로 서비스가 시작되고 부팅 시 자동 시작까지 켜져서 `systemctl start`를
따로 치지 않아도 됐다.

```
$ systemctl is-active nginx
active

$ systemctl status nginx --no-pager | head -6
● nginx.service - A high performance web server and a reverse proxy server
     Loaded: loaded (/usr/lib/systemd/system/nginx.service; enabled; preset: enabled)
     Active: active (running) since Tue 2026-12-15 11:58:35 UTC; 26s ago
 Invocation: f620d46801694a6d9502833b331cc848
       Docs: man:nginx(8)
    Process: 1652 ExecStartPre=/usr/sbin/nginx -t -q -g daemon on; master_process on; (code=exited, status=0/SUCCESS)
```

80번 포트를 실제로 듣고 있는지도 확인했다.

```
$ ss -tlnp | grep :80
LISTEN 0      511          0.0.0.0:80        0.0.0.0:*
LISTEN 0      511             [::]:80           [::]:*
```

### 3-2. 응답할 페이지 구성

기본 안내 페이지 대신 이 실습용 페이지를 문서 루트에 두었다.

```
$ sudo tee /var/www/html/index.html > /dev/null <<'HTML'
<!DOCTYPE html>
<html lang="ko">
<head><meta charset="utf-8"><title>m3-1 practice</title></head>
<body>
  <h1>m3-1 practice server</h1>
  <p>EC2 t3.micro / Ubuntu 26.04 LTS / nginx</p>
</body>
</html>
HTML

$ ls -l /var/www/html/index.html
-rw-r--r-- 1 root root 201 Dec 15 11:58 /var/www/html/index.html
```

### 3-3. HTTP 200 응답 확인

인스턴스 안에서 자기 자신에게 요청했다.

```
$ curl -sI http://localhost
HTTP/1.1 200 OK
Server: nginx/1.28.3 (Ubuntu)
Date: Tue, 15 Dec 2026 11:59:01 GMT
Content-Type: text/html
Content-Length: 201
Last-Modified: Tue, 15 Dec 2026 11:58:47 GMT
Connection: keep-alive
ETag: "6b212b77-c9"
Accept-Ranges: bytes
```

- 상태줄: `HTTP/1.1 200 OK`
- Server 줄: `Server: nginx/1.28.3 (Ubuntu)`
- `Content-Length: 201`이 방금 둔 `index.html`의 크기(201바이트)와 같아서, 기본 안내
  페이지가 아니라 내가 둔 페이지가 응답된 것이 확인된다.

본문도 받아서 확인했다.

```
$ curl -s http://localhost
<!DOCTYPE html>
<html lang="ko">
<head><meta charset="utf-8"><title>m3-1 practice</title></head>
<body>
  <h1>m3-1 practice server</h1>
  <p>EC2 t3.micro / Ubuntu 26.04 LTS / nginx</p>
</body>
</html>
```

확인은 `http://localhost`로만 했고 보안 그룹에 80번 포트는 열지 않았다. 미션이 요구한
것이 인스턴스 내부에서의 응답 확인이고, 외부에 열 필요가 없는 포트를 열어 두면 그만큼
공격받을 자리가 늘기 때문이다. 그래서 인바운드는 내 IP의 22번 하나만 열려 있다.

## 4. AI API 호출과 키 관리

AI API는 Google AI Studio(Gemini)를 골랐다. 결제 수단을 등록하지 않고 키를 받을 수 있고,
응답 본문에 모델 이름(`modelVersion`)과 사용량(`usageMetadata`)이 같이 들어 있어서
미션이 함께 읽으라고 한 항목을 그대로 확인할 수 있기 때문이다.

### 4-1. 키를 환경변수로 다룬 방법

키는 인스턴스 홈에 권한 600인 파일 하나로 두고, 쓸 때만 현재 셸 세션의 환경변수로
올리는 방식을 택했다.

```
$ ls -l ~/.ai_api_key
-rw------- 1 ubuntu ubuntu 53 Dec 15 12:13 /home/ubuntu/.ai_api_key

$ export AI_API_KEY="$(cat ~/.ai_api_key)"

$ printenv | grep -c AI_API_KEY
1
```

`printenv`를 그냥 치면 키 값이 화면에 찍히므로 `grep -c`로 개수만 확인했다.
값이 1이므로 환경변수가 올라간 것은 확인되고 값은 노출되지 않는다.

키를 내 노트북에서 인스턴스로 옮길 때도 명령줄에 값을 적지 않고 표준입력으로만 넘겼다.

```
$ cat ~/.gemini_key | ssh -i ~/.ssh/m3-1-key.pem ubuntu@15.164.169.222 \
    'umask 077 && cat > ~/.ai_api_key && chmod 600 ~/.ai_api_key'
```

명령줄에 키를 적으면 `ps`로 같은 호스트의 다른 사용자에게 보이고 셸 기록에도 남는다.
표준입력으로 넘기면 양쪽 모두에 값이 남지 않는다.

### 4-2. 이 방법을 고른 이유와, 키 값이 남을 수 있는 자리

생각해 본 선택지는 네 가지였다.

| 방법 | 문제 |
|---|---|
| 코드에 직접 적기 | 저장소에 올라간다. 공개 저장소면 그 순간 키가 유출된다 |
| `~/.bashrc`에 `export` 적기 | 로그인할 때마다 자동으로 올라가서 편하지만, 평문으로 계속 남고 그 셸에서 실행되는 모든 프로그램이 값을 물려받는다 |
| URL 쿼리스트링(`?key=`)으로 보내기 | 셸 기록에 남고, 중간 프록시와 서버 접근 로그에 URL이 통째로 기록될 수 있다 |
| **파일(600) + 쓸 때만 export** | 선택. 값이 있는 곳이 파일 하나로 좁혀져서 실습이 끝나면 그 파일만 지우면 된다 |

그래서 호출할 때도 키를 쿼리스트링이 아니라 `x-goog-api-key` 헤더로 보냈다
([call_once.py](../call_once.py) 참고).

정리하면 키 값이 남을 수 있는 자리는 이렇다.

1. 셸 기록(`~/.bash_history`) — 명령줄에 키를 적었을 때
2. 프로세스 목록(`ps`)과 `/proc/<PID>/environ` — 명령줄 인자나 환경변수로 들고 있을 때
3. 파일 — 키를 적어 둔 파일, `.bashrc` 같은 설정 파일
4. 서버 접근 로그 — 키를 URL에 넣어 보냈을 때
5. 코드 저장소 — 코드에 적어 두고 커밋했을 때

### 4-3. 호출 결과

인스턴스 내부에서 실행했다.

```
$ python3 --version
Python 3.14.4

$ python3 call_once.py
[요청] 한 문장으로 자기소개를 써 주세요
[상태 코드] 200
[응답 본문 원문]
{
  "candidates": [
    {
      "content": {
        "parts": [
          {
            "text": "끊임없이 배우고 성장하며 가치를 만들어내는 개발자(혹은 직무명) [이름]입니다.",
            "thoughtSignature": "EqQBCqEBAVjVB3tiKKT5zMyZZjc7RNngp3YWlsbYYeV1dCMkcB9pv1Wn3MBayXcRPoYFPrt2ixhyjiklgNybF4YOlC7DQxtYW7Ba0LcP/2wPXCuwh8VwCHZ3ONymROB0ZTm+gp4+2dQf/jS/QIahtcjrwMsFYAcsIqD/6GOMs1EpjHOSET8kLuJAKPhAYd1f46v2W2HG5gbQ2JV7iQser7xWk4Lo5bY="
          }
        ],
        "role": "model"
      },
      "finishReason": "STOP",
      "index": 0
    }
  ],
  "usageMetadata": {
    "promptTokenCount": 9,
    "candidatesTokenCount": 26,
    "totalTokenCount": 35,
    "promptTokensDetails": [
      {
        "modality": "TEXT",
        "tokenCount": 9
      }
    ],
    "serviceTier": "standard"
  },
  "modelVersion": "gemini-3.5-flash-lite",
  "responseId": "DS8ha-2PB5PH1e8PmaGEuA4"
}
```

- 상태 코드: `200`
- 모델 이름: `"modelVersion": "gemini-3.5-flash-lite"`
- 사용량: 프롬프트 9토큰, 응답 26토큰, 합계 35토큰

처음 호출한 모델(`gemini-2.5-flash`)은 404가 떠서 응답이 안내한 모델로 바꿔 다시 호출했다.
오류 원문과 조치는 [troubleshooting.md](troubleshooting.md) 4번에 있다.

### 4-4. 실습 후 키 값 제거

키가 남아 있는 자리를 먼저 찾고 지웠다. 검색할 때 키 값을 명령줄에 적지 않으려고
패턴을 파일에서 읽게 하고(`-f`), 검출된 파일 이름만 출력했다(`-l`).

```
$ grep -rlF -f ~/.ai_api_key ~ 2>/dev/null
/home/ubuntu/.ai_api_key

$ ls -l ~/.bash_history
ls: cannot access '/home/ubuntu/.bash_history': No such file or directory

$ grep -cF -f ~/.ai_api_key ~/call_once.py
0
```

키 값이 들어 있는 파일은 `~/.ai_api_key` 하나뿐이었고, 코드에는 들어 있지 않았다.
셸 기록 파일은 아예 만들어지지 않았는데, 이번 작업을 모두 SSH로 명령을 넘겨 실행해서
대화형 셸이 뜨지 않았기 때문이다. 대화형으로 접속해 키를 명령줄에 쳤다면
`~/.bash_history`에 남았을 것이다.

```
$ shred -u ~/.ai_api_key
$ ls -l ~/.ai_api_key
ls: cannot access '/home/ubuntu/.ai_api_key': No such file or directory

$ ls -la ~
total 32
drwxr-x--- 4 ubuntu ubuntu 4096 Dec 15 12:14 .
drwxr-xr-x 3 root   root   4096 Dec 15 11:54 ..
-rw-r--r-- 1 ubuntu ubuntu  220 Feb 13  2026 .bash_logout
-rw-r--r-- 1 ubuntu ubuntu 3771 Feb 13  2026 .bashrc
drwx------ 2 ubuntu ubuntu 4096 Dec 15 11:56 .cache
-rw-r--r-- 1 ubuntu ubuntu  807 Feb 13  2026 .profile
drwx------ 2 ubuntu ubuntu 4096 Dec 15 11:54 .ssh
-rw-r--r-- 1 ubuntu ubuntu 2084 Dec 15 12:13 call_once.py
```

`rm` 대신 `shred -u`를 쓴 이유는 파일 내용을 덮어쓰고 지우기 때문이다. 다만 이 인스턴스의
EBS 볼륨은 실습이 끝나면 통째로 삭제하므로 어느 쪽이든 결과는 같다.
환경변수는 그 셸 세션에만 있었으므로 접속이 끊기면서 같이 사라진다.

## 5. (보너스) 인스턴스를 껐다 켠 뒤 남은 것과 사라진 것

요구사항 2에서 만든 인스턴스 `i-06220d0c26746d45d`를 정리하기 전에 그대로 중지했다가
다시 시작했다. 중지 전과 재시작 후의 값을 같은 항목으로 나란히 확인했다.

| 항목 | 중지 전 | 재시작 후 | 결과 |
|---|---|---|---|
| 인스턴스 ID | `i-06220d0c26746d45d` | `i-06220d0c26746d45d` | 남음 |
| 가용 영역 | `ap-northeast-2c` | `ap-northeast-2c` | 남음 |
| **공인 IPv4** | `15.164.169.222` | **`43.201.99.182`** | **사라지고 새로 받음** |
| 프라이빗 IPv4 | `172.31.43.246` | `172.31.43.246` | 남음 |
| 호스트명 | `ip-172-31-43-246` | `ip-172-31-43-246` | 남음 (프라이빗 IP에서 따옴) |
| EBS 볼륨 ID | `vol-0852c78013c3cccff` | `vol-0852c78013c3cccff` | 남음 |
| 루트 디스크 UUID | `c87739a3-68b6-41b3-a743-d1dc7bcb5025` | 같음 | 남음 (같은 디스크) |
| 홈 디렉터리 파일 | `call_once.py` | `call_once.py` | 남음 |
| 웹 페이지 파일 | `/var/www/html/index.html` 201바이트, Dec 15 11:58 | 같음 | 남음 |
| Nginx 서비스 | `active` / 자동시작 `enabled` | `active` / 자동시작 `enabled` | 남음 (자동시작이라 다시 뜸) |
| HTTP 응답 | `HTTP/1.1 200 OK` | `HTTP/1.1 200 OK` | 남음 |
| 환경변수 `AI_API_KEY` | 세션에만 올렸음 | `printenv \| grep -c` → `0` | 사라짐 |
| 부팅 시각 | `2026-12-15 11:54:40` | `2026-12-15 12:17:07` | 갱신됨 |
| uptime | up 21 minutes | up 0 minutes | 초기화됨 |
| AWS `LaunchTime` | `2026-12-15T11:54:35Z` | `2026-12-15T12:17:02Z` | 갱신됨 |
| 중지 상태의 볼륨 | — | 중지 중에도 `State: in-use` | 계속 붙어 있음 |

중지 상태에서 조회했을 때 공인 IP 칸은 `null`이었다.

```
$ aws ec2 describe-instances --region ap-northeast-2 --instance-ids i-06220d0c26746d45d \
    --query 'Reservations[].Instances[].{State:State.Name,PublicIP:PublicIpAddress,PrivateIP:PrivateIpAddress,Vol:BlockDeviceMappings[0].Ebs.VolumeId}'
[
    {
        "State": "stopped",
        "PublicIP": null,
        "PrivateIP": "172.31.43.246",
        "Vol": "vol-0852c78013c3cccff"
    }
]
```

정리하면 **디스크에 쓴 것은 남고, 메모리에 있던 것과 자동으로 할당받은 공인 IP는 사라진다.**
홈 디렉터리 파일과 웹 페이지, 설치한 Nginx는 EBS 볼륨에 들어 있어서 그대로 있었고,
환경변수와 uptime처럼 켜져 있는 동안에만 유지되던 값은 초기화됐다.
공인 IP는 인스턴스가 꺼질 때 AWS가 회수하고 다시 켤 때 새로 배정하기 때문에 바뀐다.

### 서버를 오래 켜 두게 될 때 먼저 확인할 것

1. **공인 IP가 바뀌어도 괜찮은 구조인지** — 주소를 어딘가에 적어 두고 쓰고 있었다면
   재시작 한 번에 전부 어긋난다. 고정이 필요하면 Elastic IP를 붙여야 하는데, Elastic IP는
   인스턴스에 붙어 있든 놀고 있든 시간당 요금이 붙는다. 이번 실습은 주소를 적어 둘 데가
   없어서 자동 할당 그대로 뒀다.
2. **꺼 두면 무엇이 공짜가 되고 무엇이 계속 나가는지** — 중지하면 인스턴스 시간 요금은
   멈추지만 EBS 볼륨은 붙어 있는 동안 계속 과금된다. 위 표에서 중지 중에도 볼륨 상태가
   `in-use`였던 것이 그 근거다. 오래 안 쓸 거면 끄는 것만으로는 부족하고 볼륨까지
   지워야 한다.
3. **t3.micro의 CPU 크레딧** — 기본이 Unlimited 모드라서 기준선을 넘겨 CPU를 계속 쓰면
   그만큼 추가 요금이 붙는다. 평소에는 한가하다가 가끔 몰리는 작업이면 크레딧 잔량과
   초과 사용분을 먼저 봐야 한다.
4. **열어 둔 포트와 접근 출처** — SSH 22를 내 IP로만 열어 뒀는데, 내 쪽 공인 IP는
   인터넷 회선 사정으로 바뀔 수 있다. 오래 켜 둘 서버라면 접속이 막혔을 때 보안 그룹부터
   확인해야 하고, 반대로 귀찮다고 `0.0.0.0/0`으로 열어 두면 로그인 시도를 계속 받게 된다.
5. **보안 업데이트** — 오래 켜 둘수록 패키지가 낡는다. 켜 둔 채 방치하면 공개된 취약점이
   그대로 남으므로 업데이트 적용 계획이 있어야 한다.
