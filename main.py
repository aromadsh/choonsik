# mini git
import hashlib
import json
import os
import re
import shlex
import tempfile
import time
import zlib
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path



# ============================================================================
# 1. 공통 자료구조 및 오류 정의 (기본 과제/공통)
# ============================================================================
class RepositoryError(Exception):
    """학습용 저장소가 올바르지 않거나 손상되었을 때 발생하는 예외."""


@dataclass(frozen=True)
class Commit:
    """변경할 수 없는 커밋 메타데이터 노드이며 부모는 다른 커밋의 SHA-1 해시로 참조합니다."""
    hash: str
    message: str
    author: str
    timestamp: datetime
    parents: tuple[str, ...]
    sequence: int = 0



# ============================================================================
# 2. 기본 과제: 병합 정렬 (표준 정렬 API 사용 금지)
# ============================================================================
# [기본 과제: LOG의 날짜·작성자 정렬]
def merge_sort(items, key=lambda x: x):
    """안정 병합 정렬: 평균·최악 O(n log n), 추가 메모리 O(n)."""
    items = list(items)
    if len(items) < 2:
        return items
    middle = len(items) // 2
    left, right = merge_sort(items[:middle], key), merge_sort(items[middle:], key)
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    return result + left[i:] + right[j:]



# ============================================================================
# 3. 보너스 과제: 삽입 정렬 및 줄 단위 DIFF 알고리즘
# ============================================================================
# [보너스 과제: BENCHMARK 비교 정렬]
def insertion_sort(items, key=lambda x: x):
    """안정 삽입 정렬: 최선 O(n), 평균·최악 O(n²)."""
    items = list(items)
    for i in range(1, len(items)):
        item, j = items[i], i - 1
        while j >= 0 and key(items[j]) > key(item):
            items[j + 1] = items[j]
            j -= 1
        items[j + 1] = item
    return items


# [보너스 과제: DIFF]
def diff_lines(before, after):
    """최장 공통 부분 수열(LCS)을 이용한 줄 단위 비교: 시간·공간 O(N*M). 파일 이력은 추적하지 않습니다."""
    a = Path(before).read_text(encoding='utf-8').splitlines()
    b = Path(after).read_text(encoding='utf-8').splitlines()
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            dp[i][j] = 1 + dp[i + 1][j + 1] if a[i] == b[j] else max(dp[i + 1][j], dp[i][j + 1])
    i = j = 0
    result = []
    while i < n and j < m:
        if a[i] == b[j]:
            result.append('  ' + a[i]); i += 1; j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            result.append('- ' + a[i]); i += 1
        else:
            result.append('+ ' + b[j]); j += 1
    while i < n:
        result.append('- ' + a[i]); i += 1
    while j < m:
        result.append('+ ' + b[j]); j += 1
    return result



# ============================================================================
# 4. 추가 기능: 영속성 파일 처리, 객체 저장 및 SHA-1/zlib
# ============================================================================
def atomic_write(path, data):
    """임시 파일에 기록한 뒤 기존 파일을 원자적으로 교체합니다."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix='.mini-git-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


class ObjectStore:
    """Git 형태의 느슨한 객체 저장 구조를 사용하며 본문 JSON은 Mini Git 전용 형식입니다."""
    def __init__(self, git_dir):
        """객체 저장 폴더의 경로를 설정합니다."""
        self.git_dir = Path(git_dir)
        self.objects = self.git_dir / 'objects'

    @staticmethod
    def encode(kind, payload):
        """객체 종류·바이트 길이·본문을 결합하며 zlib 압축 전에 해시를 계산합니다."""
        return f'{kind} {len(payload)}\0'.encode('ascii') + payload

    @staticmethod
    def valid_hash(value):
        """SHA-1 해시가 40자리 소문자 16진수인지 검사합니다."""
        return bool(re.fullmatch(r'[0-9a-f]{40}', value))

    def object_path(self, object_hash):
        """SHA-1 앞 두 자리로 하위 폴더를 만드는 객체 경로를 반환합니다."""
        if not self.valid_hash(object_hash):
            raise RepositoryError(f'Unknown commit: {object_hash}')
        return self.objects / object_hash[:2] / object_hash[2:]

    def write(self, kind, payload):
        """커밋 데이터를 SHA-1 해시로 식별하고 zlib으로 압축해 저장합니다."""
        raw = self.encode(kind, payload)
        object_hash = hashlib.sha1(raw).hexdigest()
        location = self.object_path(object_hash)
        if location.exists():
            if self.read(object_hash) != (kind, payload):
                raise RepositoryError('SHA-1 collision or corrupted object.')
            return object_hash
        atomic_write(location, zlib.compress(raw))
        return object_hash

    def read(self, object_hash):
        """zlib 압축을 풀고 SHA-1과 객체 길이를 검증해 원본을 반환합니다."""
        try:
            raw = zlib.decompress(self.object_path(object_hash).read_bytes())
            if hashlib.sha1(raw).hexdigest() != object_hash:
                raise RepositoryError(f'Object hash mismatch: {object_hash}')
            header, payload = raw.split(b'\0', 1)
            kind_bytes, size_bytes = header.split(b' ', 1)
            size = int(size_bytes)
            if size < 0 or size != len(payload):
                raise ValueError('Invalid object length')
            return kind_bytes.decode('ascii'), payload
        except (OSError, ValueError, zlib.error, UnicodeError) as error:
            raise RepositoryError(f'Cannot read object {object_hash}: {error}') from error

    def hashes(self):
        """객체 폴더를 순회하여 저장된 40자리 SHA-1 해시를 생성합니다."""
        if not self.objects.is_dir():
            raise RepositoryError('Missing objects directory.')
        for folder in self.objects.iterdir():
            if not folder.is_dir() or not re.fullmatch(r'[0-9a-f]{2}', folder.name):
                continue
            for item in folder.iterdir():
                object_hash = folder.name + item.name
                if item.is_file() and self.valid_hash(object_hash):
                    yield object_hash


def valid_branch(name):
    """브랜치 이름에서 경로 탐색 공격과 특수 참조 이름을 차단합니다."""
    return bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', name)) and '..' not in name and not name.endswith('.') and not name.endswith('.lock')



# ============================================================================
# 5. MiniGit: 기본 과제와 보너스·확장 기능 통합 저장소 클래스
#    메서드마다 [기본 과제], [보너스 과제], [추가 기능] 표기
# ============================================================================
class MiniGit:
    """저장소 상태, 메모리의 커밋 DAG, 역색인 및 영속성을 관리합니다."""
    MARKER = 'mini-git-educational-v1'

    def __init__(self, root=None):
        """저장소 상태를 초기화하고 저장소가 있으면 파일에서 복원합니다."""
        self.root = Path(root if root is not None else Path.cwd()).resolve()
        self.git_dir = self.root / 'git'
        self.store = ObjectStore(self.git_dir)
        self.initialized = False
        self.user = None
        self.commits = {}
        self.branches = {}
        self.current_branch = None
        self.keyword_index = {}
        self.author_index = {}
        self.children = {}
        self.counter = 0
        if self.git_dir.exists():
            self.load()

    # [공통]
    def ready(self):
        """INIT 실행 여부를 확인하고 미초기화 상태라면 안내합니다."""
        if not self.initialized:
            print('Repository not initialized.')
            return False
        return True

    # [기본 과제]
    def init(self, user):
        """git/ 저장소를 최초 한 번만 생성하고 기존 데이터는 보호합니다."""
        if self.git_dir.exists():
            print('Repository already exists. INIT refused to protect existing data.')
            return
        try:
            self.store.objects.mkdir(parents=True)
            heads = self.git_dir / 'refs' / 'heads'
            heads.mkdir(parents=True)
            atomic_write(self.git_dir / 'config', json.dumps({'format': self.MARKER, 'user': user}, ensure_ascii=False).encode('utf-8'))
            atomic_write(self.git_dir / 'HEAD', b'ref: refs/heads/main\n')
            atomic_write(heads / 'main', b'')
            self.load()
        except (OSError, RepositoryError) as error:
            print(f'Repository error: {error}')
            return
        print('Initialized repository.')
        print('Current branch: main')
        print(f'Current user: {user}')

    # [추가 기능]
    def load(self):
        """저장된 객체를 읽고 참조와 DAG를 검증한 뒤 역색인을 다시 구성합니다."""
        try:
            config = json.loads((self.git_dir / 'config').read_text(encoding='utf-8'))
            if config.get('format') != self.MARKER or not isinstance(config.get('user'), str):
                raise RepositoryError('Existing git/ is not a Mini Git repository; refusing to modify it.')
            head = (self.git_dir / 'HEAD').read_text(encoding='utf-8').strip()
            if not head.startswith('ref: refs/heads/'):
                raise RepositoryError('Invalid HEAD reference.')
            active = head[len('ref: refs/heads/'):]
            if not valid_branch(active):
                raise RepositoryError('Invalid HEAD branch.')
            heads_dir = self.git_dir / 'refs' / 'heads'
            branches = {}
            for ref in heads_dir.iterdir():
                if not ref.is_file() or not valid_branch(ref.name):
                    raise RepositoryError('Invalid branch reference.')
                value = ref.read_text(encoding='utf-8').strip()
                if value and not self.store.valid_hash(value):
                    raise RepositoryError(f'Invalid commit hash in branch {ref.name}')
                branches[ref.name] = value or None
            if active not in branches or 'main' not in branches:
                raise RepositoryError('Missing HEAD/main branch reference.')
            commits = {}
            for object_hash in self.store.hashes():
                kind, payload = self.store.read(object_hash)
                if kind != 'commit':
                    raise RepositoryError(f'Unsupported object type: {kind}')
                obj = json.loads(payload.decode('utf-8'))
                parents = obj['parents']
                timestamp = datetime.fromisoformat(obj['timestamp'])
                sequence = obj['sequence']
                if (not isinstance(obj['message'], str) or not isinstance(obj['author'], str)
                        or not isinstance(parents, list) or not all(isinstance(p, str) and self.store.valid_hash(p) for p in parents)
                        or not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 1):
                    raise RepositoryError('Invalid commit metadata.')
                commits[object_hash] = Commit(object_hash, obj['message'], obj['author'], timestamp, tuple(parents), sequence)
            children = {h: set() for h in commits}
            for h, c in commits.items():
                if h in c.parents or len(c.parents) != len(set(c.parents)):
                    raise RepositoryError('Invalid commit parent list.')
                for parent in c.parents:
                    if parent not in commits:
                        raise RepositoryError(f'Missing parent object: {parent}')
                    children[parent].add(h)
            for branch_name, tip in branches.items():
                if tip is not None and tip not in commits:
                    raise RepositoryError(f'Branch {branch_name} points to a missing commit.')
            # 칸(Kahn) 알고리즘으로 저장된 그래프에 순환이 없는지 검사합니다.
            degree = {h: len(c.parents) for h, c in commits.items()}
            queue = deque(h for h, count in degree.items() if count == 0)
            visited = 0
            while queue:
                h = queue.popleft(); visited += 1
                for child in children[h]:
                    degree[child] -= 1
                    if degree[child] == 0:
                        queue.append(child)
            if visited != len(commits):
                raise RepositoryError('Cycle detected in stored commit DAG.')
            keyword_index, author_index = {}, {}
            for h, c in commits.items():
                for word in set(token.lower() for token in c.message.split()):
                    keyword_index.setdefault(word, set()).add(h)
                author_index.setdefault(c.author.lower(), set()).add(h)
            # 모든 검증이 끝난 뒤에만 저장소 상태를 메모리에 반영합니다.
            self.commits, self.children = commits, children
            self.branches, self.current_branch = branches, active
            self.keyword_index, self.author_index = keyword_index, author_index
            self.user = config['user']
            self.counter = max((c.sequence for c in commits.values()), default=0)
            self.initialized = True
        except RepositoryError:
            raise
        except (OSError, ValueError, TypeError, KeyError, UnicodeError, json.JSONDecodeError) as error:
            raise RepositoryError(f'Invalid Mini Git repository: {error}') from error

    # [기본 과제]
    def add_commit(self, message, parents):
        """내용 기반 해시 객체를 저장한 다음 브랜치 참조와 메모리를 순서대로 갱신합니다."""
        for parent in parents:
            if parent not in self.commits:
                raise RepositoryError(f'Unknown commit: {parent}')
        sequence = self.counter + 1
        timestamp = datetime.now(timezone.utc)
        while True:
            payload = json.dumps({
                'message': message, 'author': self.user,
                'timestamp': timestamp.isoformat(), 'parents': list(parents),
                'sequence': sequence,
            }, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
            raw = self.store.encode('commit', payload)
            h = hashlib.sha1(raw).hexdigest()
            if h not in self.commits and not self.store.object_path(h).exists():
                break
            sequence += 1
        # 브랜치 참조 갱신 시 새 커밋이 이력에 나타납니다.
        # 도중에 실패해 참조되지 않는 객체가 남아도 기존 브랜치 이력은 유지됩니다.
        stored = self.store.write('commit', payload)
        if stored != h:
            raise RepositoryError('Object hash mismatch on save.')
        atomic_write(self.git_dir / 'refs' / 'heads' / self.current_branch, (h + '\n').encode('ascii'))
        c = Commit(h, message, self.user, timestamp, tuple(parents), sequence)
        self.commits[h] = c
        self.children[h] = set()
        for parent in parents:
            self.children[parent].add(h)
        for word in set(token.lower() for token in message.split()):
            self.keyword_index.setdefault(word, set()).add(h)
        self.author_index.setdefault(self.user.lower(), set()).add(h)
        self.branches[self.current_branch] = h
        self.counter = sequence
        return c

    # [기본 과제]
    def commit(self, message):
        """현재 브랜치의 최신 커밋을 부모로 새 커밋을 생성합니다."""
        if not self.ready(): return
        head = self.branches[self.current_branch]
        c = self.add_commit(message, () if head is None else (head,))
        print(f'[{self.current_branch} {c.hash}] {message}')

    # [기본 과제]
    def branch(self, name):
        """현재 커밋을 가리키는 브랜치를 추가하고 참조 파일을 생성합니다."""
        if not self.ready(): return
        if not valid_branch(name):
            print('Invalid args'); return
        if name in self.branches:
            print(f'Branch already exists: {name}'); return
        tip = self.branches[self.current_branch]
        atomic_write(self.git_dir / 'refs' / 'heads' / name, (tip + '\n' if tip else '').encode('ascii'))
        self.branches[name] = tip
        print(f'Created branch: {name}')

    # [기본 과제]
    def switch(self, name):
        """HEAD가 가리키는 브랜치를 변경하고 파일에 반영합니다."""
        if not self.ready(): return
        if name not in self.branches:
            print(f'Unknown branch: {name}'); return
        atomic_write(self.git_dir / 'HEAD', f'ref: refs/heads/{name}\n'.encode('ascii'))
        self.current_branch = name
        print(f'Switched to branch: {name}')

    # [기본 과제]
    def topo(self):
        """칸(Kahn) 위상 정렬로 부모를 먼저 출력하며 동률은 병합 정렬로 사전순 처리합니다."""
        degree = {h: len(c.parents) for h, c in self.commits.items()}
        queue = merge_sort(h for h, count in degree.items() if count == 0)
        result = []
        while queue:
            h = queue.pop(0)
            result.append(self.commits[h])
            for child in merge_sort(self.children[h]):
                degree[child] -= 1
                if degree[child] == 0:
                    index = 0
                    while index < len(queue) and queue[index] < child:
                        index += 1
                    queue.insert(index, child)
        if len(result) != len(self.commits):
            raise RepositoryError('Cycle detected.')
        return result

    # [기본 과제]
    def log(self, sort_by=None):
        """기본은 부모 우선 출력, 옵션 사용 시 날짜·작성자 기준으로 정렬합니다."""
        if not self.ready(): return
        if sort_by is None:
            values = self.topo()
        elif sort_by == 'date':
            values = merge_sort(self.commits.values(), lambda c: (c.timestamp, c.hash))
        elif sort_by == 'author':
            values = merge_sort(self.commits.values(), lambda c: (c.author.lower(), c.hash))
        else:
            print('Invalid args'); return
        if not values:
            print('No commits.'); return
        for c in values:
            tags = merge_sort(n for n, tip in self.branches.items() if tip == c.hash)
            suffix = ' [' + ', '.join(tags) + ']' if tags else ''
            print(f'commit {c.hash} ({c.author}, {c.timestamp:%Y-%m-%d %H:%M:%S}){suffix}')
            print(c.message)

    # [기본 과제]
    def neighbors(self, h):
        """PATH 탐색 시 부모와 자식의 연결을 무방향 간선으로 취급합니다."""
        return merge_sort(set(self.commits[h].parents) | self.children[h])

    # [기본 과제]
    def path(self, start, end):
        """이웃을 사전순으로 방문하는 BFS로 최단 경로 중 사전순 최소 경로를 찾습니다."""
        if not self.ready(): return
        for h in (start, end):
            if h not in self.commits:
                print(f'Unknown commit: {h}'); return
        queue = deque([start]); previous = {start: None}
        while queue:
            h = queue.popleft()
            if h == end: break
            for nxt in self.neighbors(h):
                if nxt not in previous:
                    previous[nxt] = h
                    queue.append(nxt)
        if end not in previous:
            print('No path'); return
        route, h = [], end
        while h is not None:
            route.append(h)
            h = previous[h]
        route.reverse()
        print('Path: ' + ' -> '.join(route))

    # [기본 과제]
    def ancestors(self, h):
        """부모 간선을 반복형 DFS로 탐색하며 각 조상을 한 번만 방문합니다."""
        if not self.ready(): return
        if h not in self.commits:
            print(f'Unknown commit: {h}'); return
        seen, stack = set(), list(self.commits[h].parents)
        while stack:
            node = stack.pop()
            if node in seen: continue
            seen.add(node)
            stack.extend(self.commits[node].parents)
        print(f'Ancestors of {h}: {len(seen)}')
        for node in merge_sort(seen):
            print(f'- {node}: {self.commits[node].message}')

    # [기본 과제]
    def search(self, query, author=False):
        """키워드·작성자 역색인으로 검색하며 여러 단어는 모두 포함하는 AND 조건으로 처리합니다."""
        if not self.ready(): return
        if author:
            candidates = self.author_index.get(query.lower(), set())
        else:
            words = query.lower().split()
            candidates = set(self.keyword_index.get(words[0], set())) if words else set()
            for word in words[1:]:
                candidates.intersection_update(self.keyword_index.get(word, set()))
        values = merge_sort((self.commits[h] for h in candidates), lambda c: (c.timestamp, c.hash))
        print(f'Found {len(values)} commit(s):')
        for c in values:
            print(f'- {c.hash} ({c.author}): {c.message}')

    # [보너스 과제]
    def merge(self, name):
        """보너스 기능: 부모가 두 개인 병합 커밋을 생성하며 파일 충돌은 해결하지 않습니다."""
        if not self.ready(): return
        if name not in self.branches:
            print(f'Unknown branch: {name}'); return
        if name == self.current_branch:
            print('Cannot merge a branch into itself.'); return
        a, b = self.branches[self.current_branch], self.branches[name]
        if a is None or b is None:
            print('Cannot merge an empty branch.'); return
        if a == b:
            print('Already up to date.'); return
        seen, stack = set(), [a]
        while stack:
            h = stack.pop()
            if h in seen: continue
            seen.add(h)
            stack.extend(self.commits[h].parents)
        if b in seen:
            print('Already up to date.'); return
        message = f"Merge branch '{name}' into {self.current_branch}"
        c = self.add_commit(message, (a, b))
        print(f'[{self.current_branch} {c.hash}] {message}')

    # [추가 기능]
    def cat_file(self, object_hash):
        """추가 학습용 명령어: zlib으로 압축된 객체 내용을 확인합니다."""
        if not self.ready(): return
        if object_hash not in self.commits:
            print(f'Unknown commit: {object_hash}'); return
        kind, payload = self.store.read(object_hash)
        print(f'Object: {object_hash} ({kind})')
        obj = json.loads(payload.decode('utf-8'))
        for name in ('author', 'timestamp', 'message', 'parents', 'sequence'):
            print(f'{name}: {obj[name]}')

    # [추가 기능]
    def show_head(self):
        """추가 학습용 명령어: 현재 HEAD와 브랜치 참조를 출력합니다."""
        if not self.ready(): return
        print(f'HEAD -> refs/heads/{self.current_branch}')
        print(f'Commit: {self.branches[self.current_branch] or "(none)"}')



# ============================================================================
# 6. 보너스 과제: 정렬 알고리즘 성능 비교
# ============================================================================
# [보너스 과제: 정렬 실행 시간 비교]
def benchmark():
    """같은 역순 데이터를 대상으로 파일 입출력을 제외한 메모리 정렬 시간을 비교합니다."""
    print('N | Merge(ms) | Insertion(ms) | Equal')
    for n in (100, 500, 1000, 2000):
        data = list(range(n, 0, -1))
        start = time.perf_counter(); a = merge_sort(data)
        merge_ms = (time.perf_counter() - start) * 1000
        start = time.perf_counter(); b = insertion_sort(data)
        insertion_ms = (time.perf_counter() - start) * 1000
        print(f'{n} | {merge_ms:.3f} | {insertion_ms:.3f} | {a == b}')



# ============================================================================
# 7. CLI 공통: 기본·보너스·확장 명령어를 REPL에서 실행
# ============================================================================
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
    """REPL을 실행하며 재시작 시 현재 작업 디렉토리의 git/을 복원합니다."""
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
