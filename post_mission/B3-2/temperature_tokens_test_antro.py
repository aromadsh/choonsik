import os

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("AI_API_KEY")
API_URL = "https://copa.codyssey.kr/v1/messages"

TEMPERATURE = 1.0
MAX_TOKENS = 50

PROMPT = "아메리카노 광고 카피 1줄 설명 없이 작성해 줘."

if not API_KEY:
    raise SystemExit(
        "[ERROR] .env의 ANTHROPIC_API_KEY를 확인하세요."
    )

payload = {
    "model": "claude-sonnet-4",
    "max_tokens": MAX_TOKENS,
    "messages": [
        {
            "role": "user",
            "content": PROMPT
        }
    ]
}

if TEMPERATURE is not None:
    payload["temperature"] = TEMPERATURE

print(f"test_Question> {PROMPT}")

try:
    response = requests.post(
        API_URL,
        headers={
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        },
        json=payload,
        timeout=30
    )

    if response.ok:
        data = response.json()

        answer = "".join(
            block["text"]
            for block in data["content"]
            if block["type"] == "text"
        )

        print(f"test_Answer> {answer or '[빈 응답]'}")

        if data.get("stop_reason") == "max_tokens":
            print("[INFO] 최대 토큰 제한에 도달했습니다.")

    else:
        print(
            f"test_Answer> [ERROR] HTTP {response.status_code}: "
            f"{response.text.replace(API_KEY, '[REDACTED]')}"
        )

except (
    requests.RequestException,
    ValueError,
    KeyError,
    IndexError,
    TypeError
) as e:
    print(
        f"test_Answer> [ERROR] "
        f"{str(e).replace(API_KEY, '[REDACTED]')}"
    )