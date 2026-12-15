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
