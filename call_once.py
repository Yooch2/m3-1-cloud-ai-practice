"""AI API를 한 번 호출해 상태 코드와 응답 본문 원문을 그대로 출력한다.

API 키는 코드에 적지 않고 환경변수 AI_API_KEY에서만 읽는다.
표준 라이브러리만 사용한다 (Python 3.10 이상).

    $ export AI_API_KEY="$(cat ~/.ai_api_key)"
    $ python3 call_once.py
"""

import json
import os
import sys
import urllib.error
import urllib.request

API_KEY = os.environ.get("AI_API_KEY")
MODEL = os.environ.get("AI_MODEL", "gemini-3.5-flash-lite")
PROMPT = "한 문장으로 자기소개를 써 주세요"

URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"


def main() -> int:
    if not API_KEY:
        print("환경변수 AI_API_KEY가 비어 있다. export 하고 다시 실행할 것.", file=sys.stderr)
        return 2

    body = json.dumps({"contents": [{"parts": [{"text": PROMPT}]}]}).encode("utf-8")
    request = urllib.request.Request(
        URL,
        data=body,
        method="POST",
        headers={
            # 키를 쿼리스트링이 아니라 헤더로 보낸다.
            # 쿼리스트링에 넣으면 셸 기록과 서버 접근 로그에 키가 그대로 남는다.
            "x-goog-api-key": API_KEY,
            "Content-Type": "application/json",
        },
    )

    print(f"[요청] {PROMPT}")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            print(f"[상태 코드] {response.status}")
            print("[응답 본문 원문]")
            print(response.read().decode("utf-8"))
        return 0
    except urllib.error.HTTPError as error:
        # 401은 키 문제, 403은 권한이나 크레딧 문제, 429는 호출 한도 초과다.
        print(f"[상태 코드] {error.code}", file=sys.stderr)
        print("[응답 본문 원문]", file=sys.stderr)
        print(error.read().decode("utf-8"), file=sys.stderr)
        return 1
    except urllib.error.URLError as error:
        print(f"[요청 실패] {error.reason}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
