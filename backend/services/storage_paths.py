"""경로 상수·파일명 정화 — 잎 모듈(stage-71 V3-07 PR-B). `convert_service.py`에서 옮겨 왔다(본문 무변).

이 모듈이 가진 상수의 자리만 정한다 — 다른 모듈의 같은 값 상수(`import_service.SOURCES_DIR` 등)와 합치지 않는다.
"""
from __future__ import annotations

from pathlib import Path

from database import BASE_DIR


PROMPTS_DIR = BASE_DIR / "prompts"
CONVERT_PROMPT_PATH = PROMPTS_DIR / "convert.md"
CONVERT_TMP_DIR = BASE_DIR / "convert_tmp"

SOURCES_DIR = BASE_DIR / "sources"
SOURCES_IMAGES_DIR = SOURCES_DIR / "images"


def _safe_name(name: str) -> str:
    base = Path(name).name.replace("\\", "_").replace("/", "_").strip()
    return base or "source"
