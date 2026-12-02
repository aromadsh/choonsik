"""Mini Git 명령어를 입력·실행하는 CLI 진입점.

실행: python main.py
"""
import json
import shlex

from algorithms import benchmark, diff_lines
from mini_git import MiniGit
from utils import RepositoryError

COMMANDS = {
    'INIT', 'BRANCH', 'SWITCH', 'COMMIT', 'LOG', 'PATH', 'ANCESTORS',
    'SEARCH', 'DIFF', 'MERGE', 'BENCHMARK', 'CAT-FILE', 'SHOW-HEAD', 'HELP'
}


def parse_command(line):
    """따옴표로 묶인 인자를 처리하고 명령어 이름만 대문자로 정규화합니다."""
    try:
        parts = shlex.split(line)
    except ValueError:
        print('Invalid args')
        return None, None
    return (parts[0].upper(), parts[1:]) if parts else (None, None)

def execute_command(git, command, args):
    """CLI 인자 문법을 검증하고 각 명령어의 처리 함수를 호출합니다."""
    if command not in COMMANDS:
        print(f'Unknown command: {command}'); return
    if command in {'INIT', 'BRANCH', 'SWITCH', 'COMMIT', 'ANCESTORS', 'MERGE', 'CAT-FILE'}:
        if len(args) != 1 or not args[0].strip():
            print('Invalid args'); return
    elif command in {'PATH', 'DIFF'}:
        if len(args) != 2 or not all(args):
            print('Invalid args'); return
    elif command == 'LOG':
        if len(args) > 1 or (args and args[0].lower() not in {'--sort-by=date', '--sort-by=author'}):
            print('Invalid args'); return
    elif command == 'SEARCH':
        if len(args) != 1 or not args[0].strip():
            print('Invalid args'); return
        if args[0].startswith('--') and not args[0].lower().startswith('--author='):
            print('Invalid args'); return
        if args[0].lower().startswith('--author=') and not args[0].split('=', 1)[1].strip():
            print('Invalid args'); return
    elif args:
        print('Invalid args'); return
    try:
        if command == 'INIT': git.init(args[0])
        elif command == 'BRANCH': git.branch(args[0])
        elif command == 'SWITCH': git.switch(args[0])
        elif command == 'COMMIT': git.commit(args[0])
        elif command == 'LOG': git.log(args[0].split('=', 1)[1].lower() if args else None)
        elif command == 'PATH': git.path(*args)
        elif command == 'ANCESTORS': git.ancestors(args[0])
        elif command == 'SEARCH':
            if args[0].lower().startswith('--author='):
                git.search(args[0].split('=', 1)[1], author=True)
            else:
                git.search(args[0])
        elif command == 'MERGE': git.merge(args[0])
        elif command == 'CAT-FILE': git.cat_file(args[0])
        elif command == 'SHOW-HEAD': git.show_head()
        elif command == 'DIFF':
            lines = diff_lines(*args)
            print("Diff ('  ' unchanged, '- ' removed, '+ ' added):")
            for line in lines: print(line)
        elif command == 'BENCHMARK': benchmark()
        elif command == 'HELP':
            print('INIT <user> | BRANCH <name> | SWITCH <name> | COMMIT <message>')
            print('LOG [--sort-by=date|author] | PATH <hash1> <hash2> | ANCESTORS <hash>')
            print('SEARCH <keyword> | SEARCH --author=<name>')
            print('DIFF <file1> <file2> | MERGE <branch> | BENCHMARK')
            print('CAT-FILE <hash> | SHOW-HEAD | HELP | EXIT/QUIT')
    except (RepositoryError, OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f'Repository error: {error}' if not isinstance(error, OSError) else f'File error: {error}')

def main():
    """REPL을 실행하며 재시작 시 현재 작업 디렉토리의 git/ 저장소를 복원합니다."""
    try:
        git = MiniGit()
    except RepositoryError as error:
        print(f'Repository error: {error}')
        return
    print('Welcome to Mini Git! Type HELP for commands; EXIT/QUIT to close.')
    if git.initialized:
        print(f'Restored repository: {git.current_branch} ({len(git.commits)} commit(s))')
    while True:
        try:
            line = input('mini-git> ')
        except (EOFError, KeyboardInterrupt):
            print('\nGoodbye!'); break
        if line.strip().lower() in {'exit', 'quit'}:
            print('Goodbye!'); break
        command, args = parse_command(line)
        if command is not None:
            execute_command(git, command, args)


if __name__ == '__main__':
    main()
