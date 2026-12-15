# 클라우드 자원 점검 및 정리 체크리스트

- 리전: 아시아 태평양(서울) `ap-northeast-2`
- 시각은 AWS 출력이 UTC라서 UTC 뒤에 KST를 괄호로 같이 적었다.

| 절 | 내용 | 미션 요구사항 |
|---|---|---|
| [1](#1-자원-점검-체크리스트) | 자원 점검 체크리스트 — 식별자·생성 시각·과금 시작 시점·정리 후 조회 결과 | 2절 산출물 1 |
| [2](#2-자원별-과금-시작-시점과-비용-발생-여부) | 자원별 과금 시작 시점과 비용 발생 여부 (직접 조사) | 4절 5번 |
| [3](#3-정리-과정) | 정리 과정 — 종료·삭제 명령과 로컬 키 파일 삭제 | 4절 5번 |
| [4](#4-정리-후-다시-조회한-결과) | 정리 후 다시 조회한 결과 — 콘솔 목록 개수 표시와 명령 출력 | 2절 산출물 1 |
| [5](#5-cloudtrail-이벤트-기록) | CloudTrail 생성·종료 이벤트 2건 | 2절 산출물 1 |


## 1. 자원 점검 체크리스트

| 자원 | 식별자 | 생성 시각 | 과금 시작 시점 | 정리 후 조회 결과 |
|---|---|---|---|---|
| EC2 인스턴스 | `i-06220d0c26746d45d` | 2026-12-15T11:54:35Z (20:54:35 KST) | 실행 상태가 된 때부터 초 단위로 과금 (최소 1분). 중지하면 멈춤 | `terminated` (종료됨 상태로 목록에 남음) |
| 키페어 | `m3-1-key` (`key-0a7fe774971a83090`) | 2026-12-15T11:51:56Z (20:51:56 KST) | 과금 없음 | `InvalidKeyPair.NotFound` — 조회되지 않음 |
| EBS 볼륨 | `vol-0852c78013c3cccff` (8GiB, gp3) | 2026-12-15T11:54:36Z (20:54:36 KST) | 만들어진 때부터 지울 때까지. 인스턴스를 꺼 둬도 계속 나감 | `InvalidVolume.NotFound` — 볼륨 목록 0개 |
| 보안 그룹 | `m3-1-sg` (`sg-0846473d2c2017ddc`) | 해당 없음 | 과금 없음 | `InvalidGroup.NotFound` — 조회되지 않음 |
| 공인 IPv4 주소 | `43.201.99.182` | 해당 없음 | 할당된 때부터 시간당 과금 | 인스턴스 종료로 회수됨. `PublicIpAddress`가 `null` |
| IAM 사용자 (추가로 생성) | `codyssey-practice` | 2026-12-14T14:31:08Z (2026-12-14 23:31:08 KST) | 과금 없음 | `NoSuchEntity` — 조회되지 않음 |

- 보안 그룹 생성 시각을 `해당 없음`으로 적은 이유는 조회 출력에 시각 필드가 아예 없기
  때문이다. 확인한 필드 목록은 `['Description', 'GroupId', 'GroupName', 'IpPermissions',
  'IpPermissionsEgress', 'OwnerId', 'SecurityGroupArn', 'VpcId']`로, 생성 시각이 없다.
- 공인 IPv4 주소는 식별자 칸에 주소를 적었다. 자동 할당받은 주소라서 별도 식별자와
  생성 시각이 없다. 적은 값 `43.201.99.182`는 보너스 과제로 인스턴스를 껐다 켠 뒤의
  주소다. 처음 받았던 주소는 `15.164.169.222`였고 재시작하면서 회수됐다
  ([run-log.md](run-log.md) 5절 참고).
- IAM 사용자는 미션 표에 없는 항목이지만 이번 실습을 위해 만든 자원이라 "추가로 생성한 자원"으로 표에 넣었다. 요금은 붙지 않지만 콘솔 로그인 비밀번호와
  EC2 권한을 가진 계정이라 실습이 끝나면 지우는 것이 맞다고 봤다.
- Elastic IP(고정 IP)는 할당하지 않았다. 확인한 출력은 아래와 같이 비어 있다.

```
$ aws ec2 describe-addresses --region ap-northeast-2 --output text
$
```

## 2. 자원별 과금 시작 시점과 비용 발생 여부

요금은 AWS Pricing API로 서울 리전 값을 직접 조회했다. 콘솔의 비용 탐색기와 예산 조회는
상위 조직의 서비스 제어 정책에 막혀 있어서 쓸 수 없었다
([troubleshooting.md](troubleshooting.md) 3번).

```
$ EC2 t3.micro (서울, Linux)
0.0130000000 per Hrs | $0.013 per On Demand Linux t3.micro Instance Hour

$ EBS gp3 (서울)
0.0912000000 per GB-Mo | $0.0912 per GB-month of General Purpose (gp3) provisioned storage - Asia Pacific (Seoul)

$ 공인 IPv4 (서울)
0.0050000000 per Hrs | $0.005 per Idle public IPv4 address per hour
0.0050000000 per Hrs | $0.005 per In-use public IPv4 address per hour
```

정리하면 이렇다.

| 자원 | 과금 단위 | 언제부터 나가는가 | 끄면 멈추는가 |
|---|---|---|---|
| EC2 인스턴스 | $0.013 / 시간 | 실행 상태가 된 때부터 | 멈춘다 |
| EBS 볼륨 | $0.0912 / GB-월 | 볼륨을 만든 때부터 | **안 멈춘다.** 지워야 멈춘다 |
| 공인 IPv4 주소 | $0.005 / 시간 | 주소를 할당받은 때부터 | 자동 할당 주소는 꺼지면 회수되어 멈춘다 |
| 키페어 | 없음 | — | — |
| 보안 그룹 | 없음 | — | — |

여기서 중요한 건 **꺼도 계속 나가는 자원이 있다**는 점이다. 인스턴스를 중지하면 인스턴스
시간 요금은 멈추지만 EBS 볼륨은 그대로 붙어 있어 계속 과금된다. 보너스 과제에서 인스턴스를
중지했을 때도 볼륨 상태가 `in-use`였던 것이 그 근거다.

공인 IPv4 요금에 `Idle`과 `In-use`가 둘 다 $0.005로 같은 것도 눈여겨볼 부분이다.
Elastic IP를 받아 두고 아무 데도 안 붙여 놔도 요금이 똑같이 나간다는 뜻이다. 그래서
이번 실습에서는 Elastic IP를 아예 할당하지 않고 자동 할당 주소를 썼다.

### 이번 실습에 실제로 나간 비용

CloudTrail에 남은 시각으로 가동 시간을 계산했다(5절 참고).

| 구간 | 시각 | 길이 |
|---|---|---|
| 실행 | 20:54:35 → 21:16:21 (중지) | 21분 46초 |
| 중지 | 21:16:21 → 21:17:02 | 41초 |
| 실행 | 21:17:02 → 21:21:41 (종료) | 4분 39초 |
| **실행 상태 합계** | | **26분 25초 = 0.4403시간** |
| 볼륨 존재 시간 | 20:54:36(생성) → 21:21:41(삭제) | 27분 5초 = 0.4514시간 |

| 자원 | 계산 | 금액 |
|---|---|---|
| EC2 t3.micro | 0.4403시간 × $0.013 | $0.005724 |
| EBS gp3 8GiB | 8GiB × $0.0912 ÷ 720시간 × 0.4514시간 | $0.000457 |
| 공인 IPv4 | 0.4403시간 × $0.005 | $0.002201 |
| **합계** | | **$0.008382** (환율 1,470원 기준 약 12원) |

인스턴스 요금과 공인 IPv4 요금은 중지한 41초를 빼고 계산했고, 볼륨은 중지 중에도 과금되므로
생성부터 삭제까지 전체 시간으로 계산했다. 세 자원의 과금 구간이 서로 다르다는 것이
이 계산에서 드러난다.

## 3. 정리 과정

인스턴스 종료는 콘솔에서 실습용 사용자 `codyssey-practice`로 했다. 생성을 그 사용자로
했으니 종료도 같은 사용자로 해야 CloudTrail 기록의 앞뒤가 맞기 때문이다.

종료 전에 루트 볼륨의 자동 삭제 설정부터 확인했다. 이 값이 `false`면 인스턴스를 지워도
볼륨만 남아 계속 과금되기 때문이다.

```
$ aws ec2 describe-instances --region ap-northeast-2 --instance-ids i-06220d0c26746d45d \
    --query 'Reservations[].Instances[].BlockDeviceMappings[].{Device:DeviceName,Vol:Ebs.VolumeId,DeleteOnTermination:Ebs.DeleteOnTermination,Attached:Ebs.AttachTime}'
[
    {
        "Device": "/dev/sda1",
        "Vol": "vol-0852c78013c3cccff",
        "DeleteOnTermination": true,
        "Attached": "2026-12-15T11:54:36+00:00"
    }
]
```

종료한 뒤 키페어와 보안 그룹을 지웠다.

```
$ aws ec2 delete-key-pair --region ap-northeast-2 --key-name m3-1-key
{
    "Return": true,
    "KeyPairId": "key-0a7fe774971a83090"
}

$ aws ec2 delete-security-group --region ap-northeast-2 --group-id sg-0846473d2c2017ddc
```

로컬에 받아 둔 프라이빗 키 파일도 지웠다. 클라우드에 등록된 키페어만 지우고 로컬 파일을
남겨 두면, 그 파일이 더는 쓸 데가 없으면서 유출 위험만 남기 때문이다.

```
$ ls -l ~/.ssh/m3-1-key.pem
-r--------@ 1 ych  staff  1678 12월 15 20:51 /Users/ych/.ssh/m3-1-key.pem
$ rm -f ~/.ssh/m3-1-key.pem
$ ls -l ~/.ssh/m3-1-key.pem
ls: /Users/ych/.ssh/m3-1-key.pem: No such file or directory
```

실습용 IAM 사용자도 지웠다. IAM 사용자는 콘솔 로그인 프로필과 연결된 정책을 먼저 떼야
삭제된다.

```
$ aws iam delete-login-profile --user-name codyssey-practice
$ aws iam detach-user-policy --user-name codyssey-practice --policy-arn arn:aws:iam::aws:policy/AmazonEC2FullAccess
$ aws iam detach-user-policy --user-name codyssey-practice --policy-arn arn:aws:iam::aws:policy/AWSCloudShellFullAccess
$ aws iam detach-user-policy --user-name codyssey-practice --policy-arn arn:aws:iam::aws:policy/AWSCloudTrail_ReadOnlyAccess
$ aws iam list-access-keys --user-name codyssey-practice --query 'AccessKeyMetadata[].AccessKeyId' --output text

$ aws iam delete-user --user-name codyssey-practice
```

액세스 키 조회 결과가 비어 있는 것은 이 사용자에게 장기 액세스 키를 발급한 적이 없기
때문이다. 콘솔과 CloudShell로만 작업해서 키가 필요 없었다.

## 4. 정리 후 다시 조회한 결과

### 4-1. 콘솔 목록 화면

콘솔의 각 목록에서 개수 표시와 상태를 옮겨 적었다.

```
EC2 > 인스턴스
  인스턴스 (2)
  m3-1-practice   i-06220d0c26746d45d   종료됨    t3.micro   ap-northeast-2c   퍼블릭 IPv4 주소 –
  m3-2-web        i-0d0ada21ca43533ce   실행 중   t3.micro   ap-northeast-2a   54.180.246.159

EC2 > 볼륨
  볼륨 (1)
  m3-2-web-root   vol-01a3d9f5365fe94ab   gp3   8 GiB   2026/12/15 21:47 GMT+9

EC2 > 키 페어
  키 페어 (5)
  cloud-key        rsa   2026/09/22 15:05 GMT+9
  MyFirstKepair    rsa   2026/09/15 13:07 GMT+9
  WindowsKeyPair   rsa   2026/09/15 15:41 GMT+9
  m3-2-key         rsa   2026/12/15 21:47 GMT+9
  cloudclasskey    rsa   2026/09/08 15:17 GMT+9

EC2 > 보안 그룹
  보안 그룹 (9)
  sg-0d1bc8ef361d1583c   default
  sg-0bd79458701357c55   default
  sg-04f94a2a43dc8a7a5   launch-wizard-3
  sg-0560d97c752f34db7   launch-wizard-5
  sg-097006cb8ce4ebe35   launch-wizard-6
  sg-048eb57127eaf3530   launch-wizard-2
  sg-078d63fc2420209a2   launch-wizard-4
  sg-05b28a66f73927067   m3-2-web-sg
  sg-036063ae50c9494f8   launch-wizard-1
```

읽는 법은 자원마다 다르다.

| 자원 | 어떻게 확인했나 |
|---|---|
| 인스턴스 | 개수가 아니라 **상태**로 확인. `m3-1-practice`가 `종료됨`이고 퍼블릭 IPv4 칸이 비어 있다 |
| EBS 볼륨 | 목록에 이번 미션의 `vol-0852c78013c3cccff`가 **없다** |
| 키 페어 | 목록에 `m3-1-key`가 **없다** |
| 보안 그룹 | 목록에 `m3-1-sg`가 **없다**. 기본 보안 그룹 `default`는 계정에 원래 있어 지울 수 없다 |
| 공인 IPv4 주소 | 조회할 목록이 없으므로 인스턴스의 `종료됨` 상태와 빈 퍼블릭 IPv4 칸으로 대신 확인 |

개수가 0이 되지 않는 이유는 두 가지다. 하나는 종료한 인스턴스가 한동안 `종료됨` 상태로
목록에 남기 때문이고, 다른 하나는 이 계정에 **이번 미션과 무관한 자원이 함께 있기**
때문이다. `cloud-key`, `MyFirstKepair`, `WindowsKeyPair`, `cloudclasskey`와
`launch-wizard-*` 보안 그룹은 전부터 있던 것이고, 이름이 `m3-2-`로 시작하는
인스턴스·볼륨·키페어·보안 그룹은 이 미션을 끝낸 뒤(2026-12-15 21:47) 다음 미션을 하면서
만든 것이다. 아래 4-2의 명령 출력은 정리 직후에 조회한 것이라 그때는 볼륨이 0개,
키페어가 4개, 보안 그룹이 7개였다. **조회 시점이 다르면 개수는 달라지지만, 이번 미션에서
만든 자원이 하나도 남아 있지 않다는 결과는 같다.**

### 4-2. 명령으로 조회한 결과 (정리 직후)


#### 인스턴스

```
$ aws ec2 describe-instances --region ap-northeast-2 --instance-ids i-06220d0c26746d45d \
    --query 'Reservations[].Instances[].[InstanceId,State.Name]' --output text
i-06220d0c26746d45d	terminated

$ aws ec2 describe-instances --region ap-northeast-2 \
    --filters Name=instance-state-name,Values=pending,running,stopping,stopped \
    --query 'length(Reservations[].Instances[])' --output text
0
```

종료한 인스턴스는 한동안 `terminated` 상태로 목록에 남는다. 그래서 목록 개수가 아니라
상태로 확인했고, 실행 중이거나 중지 상태인 인스턴스는 0개다.

#### EBS 볼륨

```
$ aws ec2 describe-volumes --region ap-northeast-2 --volume-ids vol-0852c78013c3cccff
An error occurred (InvalidVolume.NotFound) when calling the DescribeVolumes operation:
The volume 'vol-0852c78013c3cccff' does not exist.

$ aws ec2 describe-volumes --region ap-northeast-2 --query 'length(Volumes)' --output text
0
```

인스턴스 종료와 함께 자동으로 삭제됐고, 이 리전에 남은 볼륨은 0개다.

#### 키페어

```
$ aws ec2 describe-key-pairs --region ap-northeast-2 --key-names m3-1-key
An error occurred (InvalidKeyPair.NotFound) when calling the DescribeKeyPairs operation:
The key pair 'm3-1-key' does not exist

$ aws ec2 describe-key-pairs --region ap-northeast-2 --query 'KeyPairs[].KeyName' --output text
cloud-key	MyFirstKepair	WindowsKeyPair	cloudclasskey
```

목록에 남은 키페어 4개는 이번 미션과 무관하게 전부터 이 계정에 있던 것이고, 이번에 만든
`m3-1-key`는 목록에 없다.

#### 보안 그룹

```
$ aws ec2 describe-security-groups --region ap-northeast-2 --group-ids sg-0846473d2c2017ddc
An error occurred (InvalidGroup.NotFound) when calling the DescribeSecurityGroups operation:
The security group 'sg-0846473d2c2017ddc' does not exist

$ aws ec2 describe-security-groups --region ap-northeast-2 --query 'SecurityGroups[].GroupName' --output text
default	launch-wizard-3	launch-wizard-5	launch-wizard-6	launch-wizard-2	launch-wizard-4	launch-wizard-1
```

기본 보안 그룹 `default`는 계정에 원래 있는 것이라 지울 수 없고, `launch-wizard-*` 6개도
전부터 있던 것이다. 이번에 만든 `m3-1-sg`가 목록에 없는 것으로 정리를 확인했다.

#### 공인 IPv4 주소와 Elastic IP

```
$ aws ec2 describe-instances --region ap-northeast-2 --instance-ids i-06220d0c26746d45d \
    --query 'Reservations[].Instances[].{ID:InstanceId,State:State.Name,PublicIP:PublicIpAddress}'
[
    {
        "ID": "i-06220d0c26746d45d",
        "State": "terminated",
        "PublicIP": null
    }
]

$ aws ec2 describe-addresses --region ap-northeast-2 --query 'length(Addresses)' --output text
0
```

공인 IPv4 주소는 따로 조회할 목록이 없어서 인스턴스의 종료 상태로 대신 확인했다.
`PublicIpAddress`가 `null`이므로 주소는 회수됐다. Elastic IP는 애초에 할당하지 않았고
남은 것도 0개다.

#### IAM 사용자

```
$ aws iam get-user --user-name codyssey-practice
An error occurred (NoSuchEntity) when calling the GetUser operation:
The user with name codyssey-practice cannot be found.

$ aws iam list-users --query 'Users[].UserName' --output text
ych
```

남은 사용자 `ych`는 이 계정에 전부터 있던 관리자 권한 사용자다.

## 5. CloudTrail 이벤트 기록

콘솔의 CloudTrail 이벤트 기록에서 리소스 이름으로 이 인스턴스를 걸어 조회한 화면이다.

```
CloudTrail > 이벤트 기록 (속성 조회: 리소스 이름 = i-06220d0c26746d45d)
  이벤트 기록 (4)
  TerminateInstances   12월 15, 2026, 21:21:41 (UTC+09:00)   codyssey-practice   ec2.amazonaws.com   AWS::EC2::Instance   i-06220d0c26746d45d
  StartInstances       12월 15, 2026, 21:17:02 (UTC+09:00)   ych                 ec2.amazonaws.com   AWS::EC2::Instance   i-06220d0c26746d45d
  StopInstances        12월 15, 2026, 21:16:21 (UTC+09:00)   ych                 ec2.amazonaws.com   AWS::EC2::Instance   i-06220d0c26746d45d
  RunInstances         12월 15, 2026, 20:54:35 (UTC+09:00)   codyssey-practice   ec2.amazonaws.com   AWS::EC2::Snapshot, AW...   snap-057bfda6e8a5b8794, vpc-0f51047f1605d372b, ami-092b1329d209924aa, eni-0ec21012354829509, i-06220d0c26746d45d, m3-1-key, sg-0846473d2c2017ddc, m3-1...
```

`RunInstances` 한 건의 리소스 이름 칸에 인스턴스뿐 아니라 스냅샷, VPC, AMI, 네트워크
인터페이스, 키페어 `m3-1-key`, 보안 그룹 `sg-0846473d2c2017ddc`가 함께 들어 있다.
인스턴스를 한 번 시작할 때 여러 자원이 같이 만들어진다는 뜻이고, 정리할 때 무엇을 찾아
지워야 하는지도 이 목록이 알려 준다.

같은 내용을 명령으로도 조회했다. 미션이 요구한 생성과 종료 이벤트 2건이다.

```
$ aws cloudtrail lookup-events --region ap-northeast-2 \
    --lookup-attributes AttributeKey=ResourceName,AttributeValue=i-06220d0c26746d45d \
    --query 'Events[?EventName==`RunInstances` || EventName==`TerminateInstances`].{Time:EventTime,Event:EventName,User:Username,Resource:Resources[?ResourceType==`AWS::EC2::Instance`].ResourceName|[0]}' \
    --output table
-------------------------------------------------------------------------------------------------
|                                         LookupEvents                                          |
+--------------------+----------------------+-----------------------------+---------------------+
|        Event       |      Resource        |            Time             |        User         |
+--------------------+----------------------+-----------------------------+---------------------+
|  TerminateInstances|  i-06220d0c26746d45d |  2026-12-15T21:21:41+09:00  |  codyssey-practice  |
|  RunInstances      |  i-06220d0c26746d45d |  2026-12-15T20:54:35+09:00  |  codyssey-practice  |
+--------------------+----------------------+-----------------------------+---------------------+
```

| 이벤트 | 시각 (KST) | 사용자 | 인스턴스 ID |
|---|---|---|---|
| `RunInstances` | 2026-12-15 20:54:35 | `codyssey-practice` | `i-06220d0c26746d45d` |
| `TerminateInstances` | 2026-12-15 21:21:41 | `codyssey-practice` | `i-06220d0c26746d45d` |

`RunInstances`의 시각 20:54:35은 앞에서 조회한 인스턴스의 `LaunchTime`
`2026-12-15T11:54:35Z`와 같은 시각이다(UTC와 KST 차이 9시간).

### 같은 인스턴스의 다른 이벤트

이름으로 거르지 않고 이 인스턴스의 이벤트를 전부 보면 4건이 나온다.

```
$ aws cloudtrail lookup-events --region ap-northeast-2 \
    --lookup-attributes AttributeKey=ResourceName,AttributeValue=i-06220d0c26746d45d \
    --query 'Events[].{Time:EventTime,Event:EventName,User:Username}' --output table
--------------------------------------------------------------------------
|                              LookupEvents                              |
+--------------------+-----------------------------+---------------------+
|        Event       |            Time             |        User         |
+--------------------+-----------------------------+---------------------+
|  TerminateInstances|  2026-12-15T21:21:41+09:00  |  codyssey-practice  |
|  StartInstances    |  2026-12-15T21:17:02+09:00  |  ych                |
|  StopInstances     |  2026-12-15T21:16:21+09:00  |  ych                |
|  RunInstances      |  2026-12-15T20:54:35+09:00  |  codyssey-practice  |
+--------------------+-----------------------------+---------------------+
```

가운데 두 건은 보너스 과제로 인스턴스를 껐다 켠 기록이고, 사용자가 `ych`로 찍혀 있다.
이 계정에 원래 있던 관리자 권한 사용자이고, 내 노트북 AWS CLI에 설정돼 있던 프로필이
그 사용자라서 중지와 시작을 그 프로필로 실행했기 때문이다. 미션이 기록을 요구한 생성과
종료는 실습용 사용자 `codyssey-practice`로 했다.

같은 인스턴스를 건드려도 누가 했는지가 이벤트마다 따로 남는다는 것이 이 출력에서 드러난다.
CloudTrail을 보면 "누가, 언제, 무엇을" 했는지 추적할 수 있다는 뜻이고, 반대로 말하면
권한을 나눠 두지 않으면 사고가 났을 때 책임 소재를 가리기 어렵다는 뜻이기도 하다.
