from __future__ import annotations

import json
from pathlib import Path

from .models import Document


def load_documents(path: Path) -> list[Document]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [Document(**item) for item in payload]
