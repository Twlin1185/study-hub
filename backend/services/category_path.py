"""분류 경로 정규화 — 잎 모듈(stage-71 V3-07 PR-B). `convert_service.py`에서 옮겨 왔다(본문 무변).
"""
from __future__ import annotations

import re
import unicodedata
from typing import List, Optional

from exceptions import ValidationAppError


# ---------------------------------------------------------------------------
# 분류 경로 미리 지정 (S13 F40-③, 설계 §4.11 `category_path?`)
# ---------------------------------------------------------------------------
CATEGORY_PATH_MAX_DEPTH = 5
CATEGORY_PATH_MAX_SEGMENT = 60


def normalize_category_path(raw: Optional[str]) -> Optional[str]:
    """`category_path` 검증·정규화 — 최대 5단계·단계당 60자·앞뒤 공백 정리·빈 단계 금지.
    미지정(None·공백)은 None을 반환해 기존 동작(LLM 추론)을 그대로 둔다. 위반은 422."""
    if raw is None:
        return None
    text = raw.strip()
    if not text:
        return None
    segments: List[str] = []
    for seg in text.split("/"):
        clean = seg.strip()
        if not clean:
            raise ValidationAppError(
                "분류 경로에 빈 단계가 있습니다(예: 품질경영기사/필기/2022년 2회)",
                detail={"category_path": raw},
            )
        if len(clean) > CATEGORY_PATH_MAX_SEGMENT:
            raise ValidationAppError(
                f"분류 경로의 각 단계는 {CATEGORY_PATH_MAX_SEGMENT}자 이하여야 합니다",
                detail={"category_path": raw, "segment": clean[:80]},
            )
        segments.append(clean)
    if len(segments) > CATEGORY_PATH_MAX_DEPTH:
        raise ValidationAppError(
            f"분류 경로는 최대 {CATEGORY_PATH_MAX_DEPTH}단계까지 지정할 수 있습니다",
            detail={"category_path": raw, "depth": len(segments)},
        )
    return "/".join(segments)


# B4-S4/S6(설계 §4.11 추기) — 구분자 이형(`>`·`＞`·`»`·`≫`·`\`·`::`) → `/` 치환.
_LENIENT_CATEGORY_SEPARATOR_RE = re.compile(r"::|[>＞»≫\\]")


def normalize_category_path_lenient(path: Optional[str]) -> Optional[str]:
    """LLM `suggest_categories` 제안 경로의 **관대** 정규화(B4-S4/S6, 설계 §4.11 추기).

    사용자가 직접 입력한 `category_path`를 검증하는 `normalize_category_path`(엄격·422)와
    달리, 여기서는 위반해도 예외를 올리지 않고 `None`을 반환한다 — 호출부(`import_service`)가
    실패분만 조용히 버리고 그 항목을 통째로 error로 만들지 않게 하기 위해서다(§4.17 ⑤
    "부분 반입" 정신 — 분류 하나가 이상하다고 문서 전체를 반입에서 빠뜨리지 않는다).

    `>`·`＞`·`»`·`≫`·`\\`·`::` 같은 구분자 이형을 전부 `/`로 통일한 뒤, 각 세그먼트를
    NFC 정규화·strip하고 빈 세그먼트는 제거한다. 5단·60자 상한은 엄격 버전과 동일하게
    적용하되, 위반은 예외 대신 None이다."""
    if not path:
        return None
    text = _LENIENT_CATEGORY_SEPARATOR_RE.sub("/", path)
    segments: List[str] = []
    for seg in text.split("/"):
        clean = unicodedata.normalize("NFC", seg).strip()
        if not clean:
            continue
        if len(clean) > CATEGORY_PATH_MAX_SEGMENT:
            return None
        segments.append(clean)
    if not segments or len(segments) > CATEGORY_PATH_MAX_DEPTH:
        return None
    return "/".join(segments)
