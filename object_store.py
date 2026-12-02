"""SHA-1 객체 식별과 zlib 압축 저장 및 무결성 검증."""
import hashlib
import re
import zlib
from pathlib import Path

from utils import RepositoryError, atomic_write

class ObjectStore:
    """Git 형태의 느슨한 객체 저장 구조를 사용하며 본문 JSON은 Mini Git 전용 형식입니다."""
    def __init__(self, git_dir):
        self.git_dir = Path(git_dir)
        self.objects = self.git_dir / 'objects'

    @staticmethod
    def encode(kind, payload):
        """객체 종류·바이트 길이·본문을 결합하며 zlib 압축 전에 해시를 계산합니다."""
        return f'{kind} {len(payload)}\0'.encode('ascii') + payload

    @staticmethod
    def valid_hash(value):
        return bool(re.fullmatch(r'[0-9a-f]{40}', value))

    def object_path(self, object_hash):
        if not self.valid_hash(object_hash):
            raise RepositoryError(f'Unknown commit: {object_hash}')
        return self.objects / object_hash[:2] / object_hash[2:]

    def write(self, kind, payload):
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
        if not self.objects.is_dir():
            raise RepositoryError('Missing objects directory.')
        for folder in self.objects.iterdir():
            if not folder.is_dir() or not re.fullmatch(r'[0-9a-f]{2}', folder.name):
                continue
            for item in folder.iterdir():
                object_hash = folder.name + item.name
                if item.is_file() and self.valid_hash(object_hash):
                    yield object_hash
