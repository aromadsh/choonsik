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
def mask_sensitive(text, enabled=True):
    # 현재 사용 중인 API Key는 항상 마스킹

#============================================================================= 
    # api_key = os.getenv("AI_API_KEY")
    api_key = os.getenv("OPEN_AI_API_KEY")
#============================================================================= 

    if api_key:
        text = text.replace(api_key, "[REDACTED]")

    if not enabled:
        return text

    # 이메일 마스킹
    text = re.sub(
        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
        "[REDACTED_EMAIL]", text
    )
    # API Key, 비밀번호, 토큰 등의 값 마스킹
    text = re.sub(
        r'(?i)((?:api[_-]?key|password|secret|token)'
        r'["\']?\s*[:=]\s*)[^\r\n]+',
        r"\1[REDACTED]", text
    )
    return text
