"""프롬프트 파일 로더(stage-68 · V3-04) — `prompts/<name>.md`를 읽는 잎 모듈.

규약
- 인코딩·개행: `read_text(encoding="utf-8")`만 쓴다(범용 개행 — 작업본이 CRLF여도 `\\n`으로 읽힌다).
- 끝 개행: 모든 파일은 `\\n` 1개로 끝난다. `load`는 끝의 `\\n` 정확히 1개만 떼어 반환하고,
  `\\n`으로 끝나지 않으면 예외(편집기 사고 탐지). 원 문자열이 `\\n`으로 끝나던 곳은 호출부가 `+ "\\n"`을 붙인다.
- 자리표시자: `{{key}}`(`[a-z_]+`)만 · 1회 통과 함수 치환(끼워 넣은 값은 다시 훑지 않는다).
  템플릿의 자리표시자 집합 ≠ 넘긴 키 집합이면 예외(누락·잉여 모두).
- 캐시 없음(매 호출 읽기) · import 시점 로딩 없음 · 경로 기준 = `BASE_DIR`(cwd 무관).
"""
import re
from pathlib import Path

from database import BASE_DIR
from exceptions import ValidationAppError

PROMPTS_DIR = BASE_DIR / "prompts"

_PLACEHOLDER = re.compile(r"\{\{([a-z_]+)\}\}")


def load(name: str) -> str:
    path: Path = PROMPTS_DIR / f"{name}.md"
    if not path.is_file():
        raise ValidationAppError(
            f"prompts/{name}.md 프롬프트 파일을 찾을 수 없습니다", detail={"path": str(path)}
        )
    text = path.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        raise ValueError(f"prompts/{name}.md는 개행 1개로 끝나야 합니다")
    return text[:-1]


def render(name: str, **values: str) -> str:
    template = load(name)
    found = set(_PLACEHOLDER.findall(template))
    given = set(values)
    if found != given:
        raise ValueError(
            f"prompts/{name}.md 자리표시자 불일치 — 누락={sorted(found - given)} 잉여={sorted(given - found)}"
        )
    return _PLACEHOLDER.sub(lambda m: values[m.group(1)], template)
