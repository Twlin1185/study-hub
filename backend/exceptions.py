"""공통 애플리케이션 예외.

설계 §3 에러 포맷을 지키기 위해, 라우터/서비스는 HTTPException 대신 이 예외들을
발생시킨다. main.py의 예외 핸들러가 최종적으로
`{"error": {"code", "message", "detail"}}` 형태로 변환한다.
"""
from __future__ import annotations

from typing import Any


# [S74] 본문 해석 실패(깨진 multipart·urlencoded 등) 공용 문구 — reason `bad_body`(422).
BAD_BODY_MESSAGE = "요청 본문을 해석할 수 없습니다(전송 형식 오류) — 다시 시도해 주세요"


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int,
        detail: Any | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, message: str = "찾을 수 없습니다", detail: Any | None = None) -> None:
        super().__init__("NOT_FOUND", message, 404, detail)


class ConflictError(AppError):
    def __init__(self, message: str = "요청을 처리할 수 없습니다", detail: Any | None = None) -> None:
        super().__init__("CONFLICT", message, 409, detail)


class ValidationAppError(AppError):
    def __init__(self, message: str = "입력값이 올바르지 않습니다", detail: Any | None = None) -> None:
        super().__init__("VALIDATION_ERROR", message, 422, detail)


class UpstreamError(AppError):
    """외부 공식 API(큐넷 오픈API 등)가 요청을 처리하지 못함 — S14.

    `message`는 항상 **사람이 읽는 한국어**이며 원문 XML/JSON·서비스키는 담지 않는다.
    설계 §3의 에러 **코드 집합을 늘리지 않기 위해** code는 `INTERNAL`을 쓰고, 상태 코드만
    502(상류 실패)로 구분한다."""

    def __init__(self, message: str = "외부 서비스 호출에 실패했습니다", detail: Any | None = None) -> None:
        super().__init__("INTERNAL", message, 502, detail)
