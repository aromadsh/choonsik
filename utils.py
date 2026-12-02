"""저장소 공통 예외와 파일 저장·입력 검증 기능."""
import os
import re
import tempfile
from pathlib import Path

class RepositoryError(Exception):
    """학습용 저장소가 올바르지 않거나 손상되었을 때 발생하는 예외."""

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

def valid_branch(name):
    """브랜치 이름에서 경로 탐색 공격과 특수 참조 이름을 차단합니다."""
    return bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', name)) and '..' not in name and not name.endswith('.') and not name.endswith('.lock')
