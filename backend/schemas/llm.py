"""LLM 엔진 관리 스키마 (F34→F41, 설계 §4.17 — 엔진 배열 계약).

`GET /api/llm/status`는 고정 `cli`/`api` 필드가 아니라 **엔진 배열**을 반환한다(설계 §4.17 ②
— 기존 톱레벨 `cli`/`api` 필드는 호환 유지 없이 제거 확정). 엔진마다 CLI형(`installed`·
`logged_in`)/API형(`key_registered`·`key_suffix`) 중 해당 없는 필드는 `null`이다."""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, model_validator

from schemas.convert import ErrorInfo, JobProgress, JobUsage
from services import job_runner  # stage-70: 목록 항목 `lane`을 kind에서 파생(`kind_lane`) — job_runner는 표준 라이브러리·exceptions만 import

# 요청 파라미터(`POST /api/convert` 등)는 'auto' + 등록 엔진 id + legacy 별칭('cli'|'api')을
# 계속 수용한다(422 아님 — 별칭 매핑은 읽기 시에만, 설계 §4.17 ③). 타입은 str로 느슨하게
# 받고, 실제 검증·정규화는 llm_engine_service.resolve_engine이 담당한다.
EngineChoice = str
Billing = Literal["subscription", "metered"]
FallbackPolicy = Literal["auto", "ask", "off"]


class EngineModel(BaseModel):
    """엔진별 선택 가능 모델 소목록 항목(설계 §4.23 ⓑ — 하드코딩, 자유 텍스트 입력 없음)."""

    id: str
    label: str


class EngineStatus(BaseModel):
    """엔진 배열의 항목 하나 — CLI형은 installed/logged_in만, API형은 key_registered/
    key_suffix만 의미가 있고 해당 없는 쪽은 null(프론트는 null 필드를 렌더하지 않는다).
    `enabled`·`models`·`default_model`·`selected_model`은 S21(F47, 설계 §4.23 ⑤) 순수
    추가 — 기존 필드·톱레벨은 불변."""

    id: str
    label: str
    billing: Billing
    installable: bool
    available: bool
    enabled: bool
    installed: Optional[bool] = None
    logged_in: Optional[bool] = None
    key_registered: Optional[bool] = None
    key_suffix: Optional[str] = None
    # 로그인 프로세스 생존 여부(후속 B6) — CLI형만 bool, API형은 null(순수 추가).
    login_pending: Optional[bool] = None
    last_success_at: Optional[str] = None
    last_error_kind: Optional[str] = None
    models: List[EngineModel] = Field(default_factory=list)
    default_model: Optional[str] = None
    selected_model: Optional[str] = None


class LimitStatus(BaseModel):
    kind: Optional[str] = None
    resets_at: Optional[str] = None


class LlmStatus(BaseModel):
    engines: List[EngineStatus]
    limit: Optional[LimitStatus] = None
    priority: List[str]
    fallback_policy: FallbackPolicy


class ApiKeyRequest(BaseModel):
    key: str = Field(min_length=8, max_length=500)


class ApiKeySaved(BaseModel):
    key_suffix: str


class InstallEngineResponse(BaseModel):
    """`POST /api/llm/engines/{id}/install` 응답(설계 §4.17 ④) — 동기 처리."""

    installed: bool
    version: Optional[str] = None


class LoginEngineResponse(BaseModel):
    """`POST /api/llm/engines/{id}/login` 응답(설계 §4.17 ④-3, 후속 B6)."""

    status: Literal["started", "in_progress", "already_logged_in"]


# ---------------------------------------------------------------------------
# S22(F48, 설계 §4.24) — LLM 작업 센터: 전역 잡 목록·취소·대기열 일시정지
# ---------------------------------------------------------------------------
# stage-70: `interrupted` = 서버 재시작·백업 복원으로 중단된 잡(목록 전용 값 — kind별 상태 응답은 `error` 그대로).
JobListStatus = Literal["running", "queued", "done", "error", "cancelled", "interrupted"]


class JobQueueInfo(BaseModel):
    paused: bool
    concurrency: int = 1


class JobListItem(BaseModel):
    """`GET /api/llm/jobs`의 items[] 항목(설계 §4.24 ⓐ) — 정답·해설·LLM 산출 원문은 어떤
    필드에도 싣지 않는다(label은 파일명·제목·범위 수준, 불변 규칙 1)."""

    job_id: str
    kind: str
    status: JobListStatus
    label: str
    engine: Optional[str] = None
    # 유효 적용값(§4.23 ⑤ selected_model 산출 + 이번 요청 오버라이드 반영) — null=모델 인자 미전달.
    model: Optional[str] = None
    created_at: str
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    progress: Optional[JobProgress] = None  # running만
    error_info: Optional[ErrorInfo] = None  # error만
    ref: Dict[str, Any] = Field(default_factory=dict)  # kind별 참조 id(§4.24 ⓓ)
    # S56(F63, 설계 §4.24 [S56]) — 반입 건 id(잡 레코드 `_run_id` 그대로 · DB 조회 0).
    run_id: Optional[int] = None
    # S57(FB-36) — 반입 건 라벨 스냅숏(잡 레코드 `_run_label` 그대로 · DB 0). 잡 `label`과 별개.
    run_label: Optional[str] = None
    # stage-70(§4.37 ⑤) — 2레인 표지. 서비스 목록 dict가 아니라 kind에서 파생한다(항상 존재).
    lane: Literal["bulk", "interactive"] = "bulk"

    @model_validator(mode="before")
    @classmethod
    def _derive_lane(cls, data: Any) -> Any:
        if isinstance(data, dict) and "lane" not in data:
            data = {**data, "lane": job_runner.kind_lane(data.get("kind") or "")}
        return data


class JobListResponse(BaseModel):
    queue: JobQueueInfo
    items: List[JobListItem]


class JobCancelResult(BaseModel):
    status: Literal["cancelled"]
    usage: Optional[JobUsage] = None  # 취소 시점 마지막 진행 usage(부분 과금 정직 표기)


class JobDismissResult(BaseModel):
    """`DELETE /api/llm/jobs/{job_id}`(B2-1, 설계 §4.24 추기) — 종료 잡 목록 제거."""

    status: Literal["dismissed"]


class QueuePauseResult(BaseModel):
    paused: bool
