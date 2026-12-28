import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPEN_AI_API_KEY")
API_URL = "https://copa.codyssey.kr/v1/chat/completions"

TEMPERATURE = 2.0
MAX_TOKENS = 50

PROMPT = "아메리카노 광고 카피 1줄 설명 없이 작성해 줘."

if not API_KEY:
    raise SystemExit("[ERROR] .env의 AI_API_KEY를 확인하세요.")

payload = {
    "model": "gpt-5.4-mini",
    "messages": [{"role": "user", "content": PROMPT}]
}

if TEMPERATURE is not None:
    payload["temperature"] = TEMPERATURE

if MAX_TOKENS is not None:
    payload["max_tokens"] = MAX_TOKENS

print(f"test_Question> {PROMPT}")

try:
    response = requests.post(
        API_URL,
        headers={"Authorization": f"Bearer {API_KEY}"},
        json=payload,
        timeout=30
    )

    if response.ok:
        answer = response.json()["choices"][0]["message"].get("content")
        print(f"test_Answer> {answer or '[빈 응답]'}")
    else:
        print(f"test_Answer> [ERROR] HTTP {response.status_code}: "
              f"{response.text.replace(API_KEY, '[REDACTED]')}")

except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as e:
    print(f"test_Answer> [ERROR] {str(e).replace(API_KEY, '[REDACTED]')}")
