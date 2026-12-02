"""커밋 정보를 저장하는 데이터 클래스."""
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class Commit:
    """변경할 수 없는 커밋 메타데이터 노드이며 부모는 다른 커밋의 SHA-1 해시로 참조합니다."""
    hash: str
    message: str
    author: str
    timestamp: datetime
    parents: tuple[str, ...]
    sequence: int = 0
