"""LLM 출력 파싱·오류 문구 — 잎 모듈(stage-71 V3-07 PR-B). `convert_service.py`에서 옮겨 왔다(본문 무변).
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

from exceptions import AppError, ConflictError, ValidationAppError
from services import llm_runner
from services.fetchers.base import AdapterServiceError, ParseFailedError, UnsupportedFormatError
from services.format_detect import DocParseFailedError, TooLargeError

_LOGGER = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 텍스트 파싱 유틸 (기존 유지)
# ---------------------------------------------------------------------------
class InvalidLlmOutputError(ValidationAppError):
    """LLM 출력이 완결된 **순수** JSON이 아님 (S13 F40-④ / S15 §8.2 v1.1, 설계 §4.11
    `invalid_output`).

    같은 파일로 재시도하면 같은 실패이므로 "잠시 후 다시 시도"는 오안내다 — 원본 분할·
    엔진 교체를 안내한다. **원문(잘린 출력·raw)은 detail에도 담지 않는다**(로그에만).
    `impure=True`는 JSON 자체는 완결이지만 코드펜스·전후 잡문이 섞인 경우(§8.2 v1.1).

    S20(F46, 설계 §4.22 ①): `raw_output`은 사용자 응답(detail)에는 절대 실리지 않지만,
    잡 실패 처리부(`_process_job`)가 실패 사례 수집 훅에 전달하는 내부 통로다 — 사례
    레코드의 `{case_id}.output.txt`(로그 전용 — API 미노출)로만 저장된다."""

    def __init__(
        self, message: str, *, truncated: bool, impure: bool = False, raw_output: Optional[str] = None
    ) -> None:
        super().__init__(message, detail=None)
        self.truncated = truncated
        self.impure = impure
        self.raw_output = raw_output


# 문항이 많은 기출은 출력 상한에서 잘리는 것이 실제 실패 원인이다. 토큰 수를 직접 알 수
# 없으므로 문자 수로 대략 환산해(한국어 혼합 텍스트 ≈ 2자/토큰) 상한 근접을 추정한다.
_CHARS_PER_TOKEN = 2
_TRUNCATION_RATIO = 0.9


def _looks_truncated(cleaned: str) -> bool:
    """출력이 '중간에 잘린' 모양인지 추정 — 상한 근접이거나 JSON이 열린 채 끝났는가."""
    stripped = cleaned.rstrip()
    if not stripped:
        return False
    if len(cleaned) >= llm_runner.API_MAX_OUTPUT_TOKENS * _CHARS_PER_TOKEN * _TRUNCATION_RATIO:
        return True
    if stripped[-1] not in "}]":
        return True
    return stripped.count("{") > stripped.count("}") or stripped.count("[") > stripped.count("]")


def _looks_impure(cleaned: str) -> bool:
    """"JSON은 완결인데 코드펜스·전후 잡문이 섞였다"를 판별 — 안내 문구 분기 전용
    (§8.2 v1.1: 관대한 벗겨내기는 하지 않는다)."""
    if cleaned.startswith("```"):
        return True
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end <= start:
        return False
    if start == 0 and end == len(cleaned) - 1:
        return False  # 앞뒤 잡문 없음 — 그냥 깨진 JSON
    try:
        json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError:
        return False
    return True


def _parse_json_payload(text: str) -> Any:
    """LLM 출력을 **순수 JSON으로만** 받아들인다 (§8.2 v1.1 / 설계 §4.17 ⑤ — PoC I1).

    코드펜스·전후 잡문을 벗겨내는 관대한 처리는 제거됐다(규율 이완 금지): 출력이 통째로
    파싱되지 않으면 `InvalidLlmOutputError`(`error_info.kind:'invalid_output'`)로 실패한다.
    원문은 서버 로그에만 남기고 사용자 응답에는 싣지 않는다(설계 §4.11 원칙)."""
    cleaned = text.strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        _raise_invalid_output(cleaned, reason=str(exc))


def _raise_invalid_output(cleaned: str, *, reason: str) -> None:
    impure = _looks_impure(cleaned)
    truncated = False if impure else _looks_truncated(cleaned)
    _LOGGER.warning(
        "LLM 출력 파싱 실패(truncated=%s, impure=%s, %d자): %s | raw(앞 500자)=%r",
        truncated,
        impure,
        len(cleaned),
        reason,
        cleaned[:500],
    )
    if impure:
        raise InvalidLlmOutputError(
            "LLM 응답이 순수 JSON이 아닙니다 — 코드펜스·설명 문장이 섞여 있습니다",
            truncated=False,
            impure=True,
            raw_output=cleaned,
        )
    # 이 파서는 변환(convert·fetch)과 F30 재생성이 공유한다 — "문항이 많아"처럼 반입에만
    # 맞는 표현 대신 경로 중립 문구를 쓰고, 경로별 다음 행동은 `_invalid_output_action`이
    # 담당한다(재생성 실패에 "과목·회차 단위로 나눠 올리기"가 뜨던 문제).
    message = (
        "LLM 응답이 완결된 JSON이 아닙니다 — 출력이 중간에 잘렸을 수 있습니다"
        if truncated
        else "LLM 응답이 올바른 JSON이 아닙니다"
    )
    raise InvalidLlmOutputError(message, truncated=truncated, raw_output=cleaned)


def _invalid_output_action(*, truncated: bool, job_kind: str) -> str:
    """`invalid_output` 안내 문구 — **실제로 제공되는 행동만** 지시한다.

    ① 엔진 교체를 권하지 않는다: API 경로의 출력 상한(`API_MAX_OUTPUT_TOKENS`)은 CLI와
       비대칭을 없애려고 맞춘 값이라 엔진을 바꿔도 잘림 한계가 넓어지지 않는다. 게다가
       이 error_info는 `fallback_available=False`라 [API로 재시도] 버튼 자체가 렌더되지
       않는다(문구와 버튼 불일치 = 오안내).
    ② 경로별 문맥: 반입(convert·fetch)은 원본 분할이 유효하지만, F30 재생성은 문서 1건
       재작성이라 "원본을 과목·회차 단위로 나눠 올리기"가 성립하지 않는다.
    ③ S19(F45, 설계 §4.21, 검토 지적 ③): 응용 모의고사 생성(`applied_exam`)은 "원본"이
       아니라 범위 문서·요청 문항 수가 입력이라 "과목·회차 단위로 나눠 올리기" 문구가
       성립하지 않는다 — 범위·문항 수 조정 안내로 분기한다.
    ④ S20(F46, 설계 §4.22, 검토 지적 ③): 반입 개선 제안 생성(`improve_proposal`)·회귀
       재검증(`improve_regression`)도 "원본"이 아니라 선택한 실패 사례 조합이 입력이라
       "과목·회차 단위로 나눠 올리기"가 성립하지 않는다 — 사례 수·조합 조정 안내로 분기.
    ⑤ S23(F49, 설계 §4.25): 분할 정밀 분석(`split_analyze`)도 "원본"이 아니라 휴리스틱
       후보 오프셋·발췌가 입력이고, LLM이 후보 밖 오프셋을 창작하면 이 kind로 실패한다 —
       "과목·회차 단위로 나눠 올리기"는 이미 분할 진행 중인 화면에서 성립하지 않는다."""
    if job_kind == "regenerate":
        return (
            "재생성 요청(사유)을 더 짧고 구체적으로 적어 다시 시도해 보세요."
            if truncated
            else "재생성을 한 번 더 시도해 보세요. 반복되면 재생성 사유를 더 구체적으로 적어 보세요."
        )
    if job_kind == "applied_exam":
        return (
            "문항 수를 줄이거나 범위를 좁혀 다시 생성해 보세요."
            if truncated
            else "범위를 좁히거나 문항 수를 줄여 다시 시도해 보세요."
        )
    if job_kind in ("improve_proposal", "improve_regression"):
        return (
            "사례 수를 줄이거나 다른 사례 조합으로 다시 생성해 보세요."
            if truncated
            else "다시 생성해 보세요. 반복되면 사례 수를 줄이거나 다른 사례 조합으로 시도해 보세요."
        )
    if job_kind == "explain_extra":
        return "추가 해설을 한 번 더 요청해 보세요. 반복되면 다른 엔진으로 시도해 보세요."
    if job_kind == "split_analyze":
        return (
            "정밀 분석을 한 번 더 시도해 보세요. 반복되면 휴리스틱 분할안을 그대로 쓰거나 "
            "분할안 화면에서 조각을 직접 다듬어 보세요."
        )
    return (
        "원본을 과목·회차 단위로 나눠 올려 다시 변환해 보세요."
        if truncated
        else "같은 원본으로 다시 변환하거나, 원본을 과목·회차 단위로 나눠 올려 보세요."
    )


def _fallback_error_info(exc: Exception, *, job_kind: str = "convert") -> dict:
    """엔진 실패가 아닌 그 외 예외(JSON 파싱 실패·다운로드 오류·사이트 파싱 실패)용 error_info.

    `job_kind`는 잡 종류(convert·fetch·regenerate) — 같은 파싱 실패라도 사용자가 있는
    화면이 달라 안내 문구가 달라진다(반입 위저드 vs 문서 상세 재생성 패널)."""
    if isinstance(exc, UnsupportedFormatError):
        # S14: 첨부에 변환 가능한 PDF가 없음 — **조용한 스킵 금지**. 원본은 이미 sources/에
        # 저장했고, 포맷별 다음 행동(압축 해제·한글→PDF 변환)을 안내한다(설계 §4.13).
        # S16 검토 5(§4.18 ⑥ v1.19 확정): convert 잡(파일·URL 반입)에서 발생한 분은
        # alternatives=[] — 실패한 반입 경로 자신([파일로 반입] → 같은 화면 회귀)은
        # 대안이 아니다. fetch 잡(qnet) 발생분은 기존 기본값을 그대로 쓴다.
        alts = [] if job_kind == "convert" else exc.alternatives
        return {
            "kind": "unsupported_format",
            "limit_kind": None,
            "resets_at": None,
            "message": exc.public_message,
            "action": exc.action,
            "fallback_available": False,
            "alternatives": alts,
        }
    if isinstance(exc, AdapterServiceError):
        # S14: 쿼터 초과·서비스키 오류·토큰 만료처럼 원인과 다음 행동이 분명한 실패 —
        # "사이트 구조 변경"(parse_failed)으로 오안내하지 않는다. 원문 XML/JSON 미포함.
        return {
            "kind": "other",
            "limit_kind": None,
            "resets_at": None,
            "message": exc.public_message,
            "action": exc.action,
            "fallback_available": False,
            "alternatives": exc.alternatives,
        }
    if isinstance(exc, ParseFailedError):
        # 사이트 어댑터 파싱/수집 실패 — 원문 노출 금지, 대안 안내(설계 §4.13).
        alts = exc.alternatives or ["url_import"]
        parts = []
        if "url_import" in alts:
            parts.append("공개 자료 URL이 있다면 [URL로 반입]으로 시도하세요")
        if "other_adapter" in alts:
            parts.append("다른 어댑터로 재시도할 수 있습니다")
        action = ". ".join(parts) or "잠시 후 다시 시도하세요."
        return {
            "kind": "parse_failed",
            "limit_kind": None,
            "resets_at": None,
            "message": f"{exc.public_message} — 사이트 구조가 변경되었을 수 있습니다.",
            "action": action,
            "fallback_available": False,
            "alternatives": alts,
        }
    if isinstance(exc, InvalidLlmOutputError):
        # S13(F40-④): 출력 잘림·파싱 실패를 'other' + "잠시 후 다시 시도"로 안내하면
        # 같은 실패를 반복하며 LLM 비용만 태운다 — 전용 kind로 다음 행동을 알려준다
        # (설계 §4.11). 원문(raw)은 여기에도 담지 않는다.
        return {
            "kind": "invalid_output",
            "limit_kind": None,
            "resets_at": None,
            "message": exc.message,
            "action": _invalid_output_action(truncated=exc.truncated, job_kind=job_kind),
            "fallback_available": False,
        }
    if isinstance(exc, TooLargeError):
        # S16(F42): 추출·디코드 텍스트가 200,000자 상한 초과(xlsx 구조 상한 포함) —
        # LLM 호출 전 비용 0으로 차단한다(§4.18 ⑤). 서버측 자동 분할은 하지 않는다.
        # S23(F49 ㉳, §4.25 개정 지점 표): convert 잡(파일·URL 반입) 발생분은 [분할 반입]
        # 버튼을 위해 `alternatives=['split_import']`를 싣는다 — fetch 잡(qnet) 발생분은
        # 기존 값(빈 배열)을 그대로 유지한다(건드리지 않는다).
        # stage-reviewer 재수정([경미-4], 2026-08-04) — "또는 [분할 반입]을 이용하세요."
        # 문구도 **여기서만**(convert 한정) 덧붙인다. `_too_large_error`가 무조건 붙이면
        # 버튼이 없는 fetch·answer_key·F30 재생성 화면에도 안내 문구만 뜨는 불일치가
        # 생긴다 — job_kind를 아는 이 지점이 유일하게 올바른 부착 지점이다.
        alts = ["split_import"] if job_kind == "convert" else []
        action = exc.action
        if job_kind == "convert":
            action = f"{action} 또는 [분할 반입]을 이용하세요."
        return {
            "kind": "too_large",
            "limit_kind": None,
            "resets_at": None,
            "message": exc.public_message,
            "action": action,
            "fallback_available": False,
            "alternatives": alts,
        }
    if isinstance(exc, DocParseFailedError):
        # S16(F42): 판별이 docx/xlsx로 확정된 뒤의 파서 예외(암호·손상·구조 위장) — 신규
        # kind 없이 기존 'parse_failed'를 재사용한다(§4.18 ④ 경계 규칙). action은 예외가
        # 이미 "원본은 sources/에 저장했습니다." 접두를 포함한다(v1.19 확정 — unsupported와
        # 대칭). S16 검토 5: convert 잡 발생분은 alternatives=[], fetch 잡은 기존 기본값.
        alts = [] if job_kind == "convert" else ["url_import"]
        return {
            "kind": "parse_failed",
            "limit_kind": None,
            "resets_at": None,
            "message": exc.public_message,
            "action": exc.action,
            "fallback_available": False,
            "alternatives": alts,
        }
    message = exc.message if isinstance(exc, AppError) else "변환 처리 중 알 수 없는 오류가 발생했습니다."
    # S20(F46, 검토 지적 ③ 부수 지적): improve_proposal 잡의 "제안 전량 폐기"는
    # `_do_improve_proposal_job`이 통과 0건일 때 던지는 결정론적 `ValidationAppError`다
    # (같은 사례 조합으로 재시도해도 검증 게이트 결과가 같다) — "잠시 후 다시 시도하세요"는
    # 오안내이므로 이 job_kind에서는 사례 조정을 안내한다. error_info 구조(§4.11)·kind
    # 집합은 그대로 두고 action 문구만 바꾼다.
    action = (
        "사례를 바꾸거나 제안 내용을 검토한 뒤 다시 생성해 보세요(같은 사례로 재시도해도 결과는 같습니다)."
        if job_kind == "improve_proposal"
        else "잠시 후 다시 시도하세요."
    )
    # S59 — 저장 시점 재검사(extra_exists)로 실패한 추가 해설 잡: 재시도가 아니라 [다시 생성] 안내.
    if (
        job_kind == "explain_extra"
        and isinstance(exc, ConflictError)
        and (getattr(exc, "detail", None) or {}).get("reason") == "extra_exists"
    ):
        action = "이미 추가 해설이 저장돼 있습니다 — 화면을 새로 고친 뒤 [다시 생성]으로 요청하세요."
    return {
        "kind": "other",
        "limit_kind": None,
        "resets_at": None,
        "message": message,
        "action": action,
        "fallback_available": False,
    }
