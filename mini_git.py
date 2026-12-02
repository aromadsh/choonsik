"""저장소 상태·명령어·커밋 DAG·역색인 관리 클래스."""
import hashlib
import json
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

from algorithms import merge_sort
from commit import Commit
from object_store import ObjectStore
from utils import RepositoryError, atomic_write, valid_branch

class MiniGit:
    """저장소 상태, 메모리의 커밋 DAG, 역색인 및 영속성을 관리합니다."""
    MARKER = 'mini-git-educational-v1'

    def __init__(self, root=None):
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

    def ready(self):
        if not self.initialized:
            print('Repository not initialized.')
            return False
        return True

    def init(self, user):
        """git 저장소를 처음 한 번만 생성하고 기존 저장소는 덮어쓰지 않습니다."""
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

    def commit(self, message):
        if not self.ready(): return
        head = self.branches[self.current_branch]
        c = self.add_commit(message, () if head is None else (head,))
        print(f'[{self.current_branch} {c.hash}] {message}')

    def branch(self, name):
        if not self.ready(): return
        if not valid_branch(name):
            print('Invalid args'); return
        if name in self.branches:
            print(f'Branch already exists: {name}'); return
        tip = self.branches[self.current_branch]
        atomic_write(self.git_dir / 'refs' / 'heads' / name, (tip + '\n' if tip else '').encode('ascii'))
        self.branches[name] = tip
        print(f'Created branch: {name}')

    def switch(self, name):
        if not self.ready(): return
        if name not in self.branches:
            print(f'Unknown branch: {name}'); return
        atomic_write(self.git_dir / 'HEAD', f'ref: refs/heads/{name}\n'.encode('ascii'))
        self.current_branch = name
        print(f'Switched to branch: {name}')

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

    def log(self, sort_by=None):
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

    def neighbors(self, h):
        """PATH 탐색 시 부모와 자식의 연결을 무방향 간선으로 취급합니다."""
        return merge_sort(set(self.commits[h].parents) | self.children[h])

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

    def show_head(self):
        """추가 학습용 명령어: 현재 HEAD와 브랜치 참조를 출력합니다."""
        if not self.ready(): return
        print(f'HEAD -> refs/heads/{self.current_branch}')
        print(f'Commit: {self.branches[self.current_branch] or "(none)"}')
