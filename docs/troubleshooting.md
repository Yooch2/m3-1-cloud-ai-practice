# 오류 및 조치 기록

실습하면서 실제로 받은 오류 메시지 원문과, 그때 한 조치를 짝으로 적었다.

## 1. 새 AWS 계정을 만들려다 받은 멀티 세션 오류

**상황**

처음에는 개인 AWS 계정을 새로 만들려고 했다. 쓰던 계정이 수업에서 받은 조직 하위 계정이라
예산 알림 설정 같은 결제 관련 작업이 막혀 있었기 때문이다. 콘솔에 이미 로그인한 상태에서
가입 페이지를 열었더니 아래 메시지가 나왔다.

**오류 메시지 원문**

```
Multi-session is not supported
You are trying to create a new AWS account with multi-session feature enabled.
We recommend using AWS Organizations for creating multiple AWS accounts.

To continue, disable the multi-session feature. You can enable the multi-session
feature again after you finish creating the account.

By disabling multi-session support, all active sessions will be signed out.
```

**원인**

브라우저에 멀티 세션 기능이 켜진 채로 다른 계정을 새로 만들려고 해서 막힌 것이다.
코드나 권한 문제가 아니라 브라우저의 로그인 세션 상태 때문에 생긴 오류다.

**조치**

안내문대로 멀티 세션을 끄면 쓰던 계정 세션까지 전부 로그아웃되기 때문에, 세션이 분리되는
시크릿 창을 새로 열어 가입 페이지를 다시 열었다. 거기서는 같은 오류가 나지 않았다.

다만 가입을 끝까지 진행하지는 않았다. 쓰던 계정으로도 미션의 대부분을 할 수 있는지
먼저 확인해 보니 EC2, CloudShell, CloudTrail, 리전 선택이 전부 되고 결제 관련 작업만
막혀 있어서, 막히는 항목은 그 사실을 기록으로 남기고 쓰던 계정으로 진행하기로 했다.
막힌 내용은 아래 3번과 [cleanup-checklist.md](cleanup-checklist.md)에 적었다.

## 2. 프라이빗 키 파일 권한 때문에 SSH 접속 거부

**상황**

콘솔 마법사에서 받은 `m3-1-key.pem`을 `~/.ssh/`로 옮기고 바로 접속을 시도했다.
받은 직후의 권한은 `-rw-r--r--`(0644)였다.

**오류 메시지 원문**

```
$ ls -l ~/.ssh/m3-1-key.pem
-rw-r--r--@ 1 ych  staff  1678 12월 15 20:51 /Users/ych/.ssh/m3-1-key.pem

$ ssh -i ~/.ssh/m3-1-key.pem ubuntu@15.164.169.222 hostname
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
Permissions 0644 for '/Users/ych/.ssh/m3-1-key.pem' are too open.
It is required that your private key files are NOT accessible by others.
This private key will be ignored.
Load key "/Users/ych/.ssh/m3-1-key.pem": bad permissions
ubuntu@15.164.169.222: Permission denied (publickey).
```

**원인**

0644는 그룹과 다른 사용자도 파일을 읽을 수 있는 권한이다. 프라이빗 키가 남에게 읽히면
그 키로 누구든 인스턴스에 들어올 수 있기 때문에, SSH는 키 파일이 소유자 외에 읽히는
상태면 그 키를 아예 쓰지 않는다. 마지막 줄의 `Permission denied (publickey)`만 보면
키가 틀린 것처럼 보이지만, 바로 위의 `bad permissions`가 실제 원인이다.

**조치**

소유자 읽기만 남기고 권한을 400으로 바꾼 뒤 다시 접속했더니 들어갔다.

```
$ chmod 400 ~/.ssh/m3-1-key.pem
$ ls -l ~/.ssh/m3-1-key.pem
-r--------@ 1 ych  staff  1678 12월 15 20:51 /Users/ych/.ssh/m3-1-key.pem
$ ssh -i ~/.ssh/m3-1-key.pem ubuntu@15.164.169.222 hostname
ip-172-31-43-246
```

## 3. 비용과 예산 조회가 서비스 제어 정책에 막힘

**상황**

미션 준비 단락의 요금 플랜 확인과 예산 알림 설정을 하려고 비용 조회와 예산 조회를
실행했더니 둘 다 거부됐다.

**오류 메시지 원문**

```
$ aws ce get-cost-and-usage --time-period Start=2026-12-01,End=2026-12-15 \
    --granularity MONTHLY --metrics UnblendedCost
An error occurred (AccessDeniedException) when calling the GetCostAndUsage operation:
User: arn:aws:iam::344530146249:user/ych is not authorized to perform:
ce:GetCostAndUsage on resource: arn:aws:ce:us-east-1:344530146249:/GetCostAndUsage
with an explicit deny in a service control policy:
arn:aws:organizations::556073117288:policy/o-atbedhir51/service_control_policy/p-jrm12yg4

$ aws budgets describe-budgets --account-id 344530146249
An error occurred (AccessDeniedException) when calling the DescribeBudgets operation:
User: arn:aws:iam::344530146249:user/ych is not authorized to perform:
budgets:ViewBudget on resource: arn:aws:budgets::344530146249:budget/*
with an explicit deny in a service control policy:
arn:aws:organizations::556073117288:policy/o-atbedhir51/service_control_policy/p-jrm12yg4
```

**원인**

메시지의 `explicit deny in a service control policy`가 원인을 그대로 말해 준다.
IAM 정책이 모자라서가 아니라 상위 조직이 걸어 둔 서비스 제어 정책(SCP)이 이 계정에서
비용과 예산 관련 호출 자체를 금지하고 있다. SCP로 막힌 작업은 계정 안에서 권한을
아무리 더 줘도 통과하지 못한다.

**조치**

이 계정에서는 해결할 수 없는 항목이라 우회하지 않고, 대신 다음 두 가지로 대체했다.

1. 자원별 요금은 AWS Pricing API로 직접 조회해서 근거를 남겼다. 계산 내역은
   [cleanup-checklist.md](cleanup-checklist.md)에 있다.
2. 실습을 길게 끌지 않고 인스턴스를 바로 정리하는 쪽으로 비용을 관리했다.

예산 알림 자체는 설정하지 못했으므로, 못 했다는 사실과 위 오류 원문을 그대로 남긴다.
