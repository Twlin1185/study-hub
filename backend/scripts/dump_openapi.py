"""OpenAPI 스냅숏 덤프 [S77] — 서버 없이 `frontend/openapi.json`을 재생성한다.

실행 (cwd 무관):
    python-embed\\python.exe backend\\scripts\\dump_openapi.py
    python backend/scripts/dump_openapi.py
이어서 `cd frontend && npm run gen:api` 로 타입을 재생성한다.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import app  # noqa: E402 - sys.path 보정 뒤에 임포트해야 한다
from openapi_export import SNAPSHOT_PATH, canonical_openapi  # noqa: E402


def main() -> None:
    text = canonical_openapi(app)
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SNAPSHOT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    paths = len(json.loads(text).get("paths", {}))
    print(f"openapi snapshot: {SNAPSHOT_PATH} | {len(text.encode('utf-8'))} bytes | {paths} paths")


if __name__ == "__main__":
    main()
