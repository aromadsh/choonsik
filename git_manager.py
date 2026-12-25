import os
import re
import subprocess
from pathlib import Path


# Git 변경 사항 수집
class GitCollector:
    def run_command(self, command):
        result = subprocess.run(
            command, capture_output=True, text=True,
            encoding="utf-8", errors="replace"
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip())
        return result.stdout

    def check_repository(self):
        if not Path(".git").exists():
            raise RuntimeError("Git 프로젝트 루트에서 실행해주세요.")

    def get_status(self):
        return self.run_command([
            "git", "status", "--porcelain", "--untracked-files=all"
        ])

    def get_diff(self):
        unstaged = self.run_command([
            "git", "diff", "--no-ext-diff", "--no-textconv", "--no-color"
        ])
        staged = self.run_command([
            "git", "diff", "--cached", "--no-ext-diff",
            "--no-textconv", "--no-color"
        ])
        return staged + unstaged


# 안전 모드 및 민감정보 마스킹
def mask_sensitive(text, enabled=True, report=None):

    # 안전 모드 비활성화 시 즉시 반환
    if not enabled:
        return text

    # 마스킹 건수 기록
    def record(name, count):
        if report is not None and count > 0:
            report[name] = report.get(name, 0) + count

    # 현재 사용 중인 API Key는 항상 마스킹
    api_key = os.getenv("AI_API_KEY")

    if api_key:
        count = text.count(api_key)
        text = text.replace(api_key, "[REDACTED]")
        record("AI_API_KEY --> [REDACTED]", count)

    # 이메일 마스킹
    text, count = re.subn(
        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
        "[REDACTED_EMAIL]", text
    )

    record("EMAIL --> [REDACTED_EMAIL]", count)

    # API Key, 비밀번호, 토큰 등의 값 마스킹
    def replace_secret(match):
        value = match.group(0)[len(match.group(1)):].strip().strip('"\'')

        # 이미 마스킹된 값은 중복 집계하지 않음
        if value != "[REDACTED]":
            name = match.group(2).upper()
            record(f"{name} --> [REDACTED]", 1)

        return match.group(1) + "[REDACTED]"
    
    text = re.sub(
        r'(?i)((api[_-]?key|password|secret|token)'
        r'["\']?\s*[:=]\s*)[^\r\n]+',
        replace_secret, text
    )
    return text
