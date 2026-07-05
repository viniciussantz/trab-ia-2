from __future__ import annotations

import json
from pathlib import Path

from .model import KnowledgeBase


class KnowledgeBaseStore:
    def load(self, path: str | Path) -> KnowledgeBase:
        file_path = Path(path)
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        return KnowledgeBase.from_dict(payload)

    def save(self, kb: KnowledgeBase, path: str | Path) -> None:
        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(
            json.dumps(kb.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
