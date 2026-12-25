import argparse
from dotenv import load_dotenv
from git_manager import GitCollector, mask_sensitive
from ai_manager import PromptBuilder, AIClient, OutputValidator


# .env 파일의 API Key를 환경변수로 로드
load_dotenv()


# AI 생성 결과 출력
def print_result(command, result):
    if command == "commit":
        print("[DONE] 커밋 메시지 생성 완료")
    else:
        print("[DONE] PR 초안 생성 완료")

    print("\n--- Change Summary ---")
    print(result["summary"])

    if command == "commit":
        print("\n--- Commit Message ---")
        print(result["title"])
        print()
        for item in result["body"]:
            print(f"- {item}")
    else:
        print("\n--- PR Title ---")
        print(result["title"])
        print("\n--- PR Body ---")
        for heading, field in [
            ("Why", "why"), ("What", "what"), ("How to Test", "how_to_test")
        ]:
            print(f"\n## {heading}")
            for item in result[field]:
                print(f"- {item}")

    print("\n----------------------")
    print("[INFO] 생성된 결과를 검토한 후 직접 적용해주세요.")


# CLI 실행
def main():
    parser = argparse.ArgumentParser(description="AI Git 커밋 및 PR 생성기")
    parser.add_argument("command", choices=["commit", "pr"])
    parser.add_argument("--model", "-model", default="claude-sonnet-4")
    parser.add_argument("--temperature", "-temperature", type=float, default=0.2)
    parser.add_argument("--max-tokens", "-max-tokens", type=int, default=None)
    parser.add_argument("--context", default="")
    parser.add_argument("--safe-mode", "-safe-mode", action=argparse.BooleanOptionalAction, default=None)

    args = parser.parse_args()
    if not 0 <= args.temperature <= 2:
        parser.error("temperature는 0~1 사이의 값이어야 합니다.")
        
    # 명령어에 따라 최대 출력 토큰 기본값 설정
    if args.max_tokens is None:
        if args.command == "commit":
            args.max_tokens = 1024
        else:
            args.max_tokens = 4096
    elif args.max_tokens <= 0:
        parser.error("max-tokens는 양수여야 합니다.")

    client = None
    try:
        # 1. Git 변경 사항 수집
        collector = GitCollector()
        collector.check_repository()
        status = collector.get_status()
        if not status.strip():
            print("[INFO] 변경 사항이 없습니다.")
            return 0

        diff = collector.get_diff()
        print(f"[INFO] Git status 수집 완료: {len(status.splitlines())}개 항목")
        print(f"[INFO] Git diff 수집 완료: {len(diff.splitlines())}줄")
        print("\n--- Changed Files ---")
        print(mask_sensitive(status, args.safe_mode))

        if any(line.startswith("??") for line in status.splitlines()):
            print("[WARN] 추적되지 않은 파일은 파일명만 수집됩니다.")
        
        # 2. 안전 모드
        masking_report = {}

        if args.safe_mode:
            print("[INFO] 안전 모드: ON")
        else:
            print("[INFO] 안전 모드: OFF")
            print("[WARN] 민감정보가 외부 서버에 전송될 수 있습니다.")

        # 3. 프롬프트 생성
        system_prompt, user_prompt = PromptBuilder().build(
            args.command, status, diff, args.context, args.safe_mode, masking_report
        )

        # 실제 마스킹 결과 출력
        if masking_report:
            print("[INFO] 민감정보 마스킹 적용")
            print("\n--- Masking Result ---")

            for name, count in masking_report.items():
                print(f"- {name}: {count}건")

            print(f"총 마스킹 처리: {sum(masking_report.values())}건")
            print("----------------------\n")

        elif args.safe_mode:
            print("[INFO] 마스킹 대상이 발견되지 않았습니다.")

        # 4. AI API 요청
        client = AIClient(args.model, args.temperature, args.max_tokens)
        result = client.generate(system_prompt, user_prompt)

        # 5. AI 생성 결과 검증 및 후처리
        result = OutputValidator().validate(args.command, result)
        print("[INFO] 출력 형식 검증 완료")

        # 6. 최종 결과 출력
        print_result(args.command, result)
        return 0

    except (RuntimeError, OSError) as error:
        print(f"[ERROR] {mask_sensitive(str(error), args.safe_mode)}")
        return 1

    finally:
        if client is not None:
            print(f"[INFO] API 호출 횟수: {client.call_count}")


# 프로그램 실행
if __name__ == "__main__":
    raise SystemExit(main())
