"""OpenAPI 스냅숏 정규화 — `frontend/openapi.json` 생성용 [S77].

`app.openapi()`에서 `description`·`summary` 주석 키를 제거해 직렬화한다 — 라우터 docstring·
Field(description) 변동이 스냅숏 → 생성 타입 → dist 재빌드로 연쇄되지 않게 하려는 정규화다.
스크립트(`backend/scripts/dump_openapi.py`)와 테스트만 사용하며 앱은 import하지 않는다.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

SNAPSHOT_PATH = Path(__file__).resolve().parent.parent / "frontend" / "openapi.json"

_DOC_KEYS = ("description", "summary")


def _strip(node: Any) -> Any:
    if isinstance(node, dict):
        out: dict[str, Any] = {}
        for key, value in node.items():
            if key in _DOC_KEYS and not isinstance(value, (dict, list)):
                continue
            if key == "properties" and isinstance(value, dict):
                # 맵의 키는 필드 이름 — 보존하고 값(필드 스키마)만 재귀 정규화
                out[key] = {name: _strip(sub) for name, sub in value.items()}
            else:
                out[key] = _strip(value)
        return out
    if isinstance(node, list):
        return [_strip(item) for item in node]
    return node


def canonical_openapi(app: Any) -> str:
    spec = copy.deepcopy(app.openapi())
    spec = _strip(spec)
    return json.dumps(spec, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
