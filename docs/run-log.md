# 클라우드 인스턴스 및 AI API 실행 기록

- 실습일: 2026-12-15
- 리전: 아시아 태평양(서울) `ap-northeast-2`
- 시각은 AWS 출력이 UTC라서 UTC 뒤에 KST를 괄호로 같이 적었다.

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
