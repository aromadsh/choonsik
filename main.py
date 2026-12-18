import argparse
import subprocess
from pathlib import Path

class GitCollector:

    # Git 명령어 실행
    def run_command(self, command):
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace"
        )

        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip())

        return result.stdout

    # Git 프로젝트 루트 확인
    def check_repository(self):
        if not Path(".git").exists():
            raise RuntimeError("Git 프로젝트 루트에서 실행해주세요.")

    # 변경된 파일 목록 수집
    def get_status(self):
        return self.run_command(["git", "status", "--porcelain", "--untracked-files=all"])

    # 변경된 코드 수집
    def get_diff(self):
        unstaged = self.run_command(["git", "diff"])
        staged = self.run_command(["git", "diff", "--cached"])

        return staged + unstaged


    def main():
        parser = argparse.ArgumentParser(description="AI Git 커밋 및 PR 생성기")
        parser.add_argument("command", choices=["commit", "pr"])
        arg = parser.parse_args()
        collector = GitCollector()

        try:
            collector.check_repository()
            status = collector.get_status()

            if not status.strip():
                print("[INFO] 변경 사항이 없습니다.")
                return

            diff = collector.get_diff()

            print(f"")


