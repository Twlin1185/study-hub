"""LLM 풀이 생성 스키마 (S18 — F44 ②, 설계 §4.20). F30 재생성(`schemas/convert.py`) 전례를
따르되 draft 필드는 explanation/answer만 담는다 — 문서 전체를 바꾸지 않는다."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel

from schemas.convert import EngineChoice, ErrorInfo, JobProgress


class ExplainRequest(BaseModel):
    engine: EngineChoice = "auto"
    # S22(F48 ④·ⓒ) — 요청 단위 모델 오버라이드(선택). 검증은 서버 공통 헬퍼가 수행.
    model: Optional[str] = None


class ExplainJobStart(BaseModel):
    job_id: str


class ExplainDraft(BaseModel):
    explanation: str
    answer: Optional[str] = None
    # 설계 §4.20 ② — draft.answer가 채워진 경우(정답 부재 문서에서 함께 산출)만 True.
    answer_included: bool = False


class ExplainJobStatus(BaseModel):
    job_id: str
    # S22(F48 ②) — 'cancelled' 순수 추가(기존 값 불변, 설계 §4.24 ⓑ).
    status: Literal["running", "done", "error", "cancelled"]
    draft: Optional[ExplainDraft] = None
    explanation_source: Optional[Literal["generated"]] = None
    error: Optional[str] = None
    error_info: Optional[ErrorInfo] = None
    progress: Optional[JobProgress] = None


# ---------------------------------------------------------------------------
# 추가 해설 (S59 — FB-41 · F64, 설계 §4.35) — 잡 완료 시 잡 안에서 저장(apply 없음)
# ---------------------------------------------------------------------------
class ExplanationExtraRequest(BaseModel):
    engine: EngineChoice = "auto"
    model: Optional[str] = None
    overwrite: bool = False


class ExplanationExtraJobStatus(BaseModel):
    job_id: str
    status: Literal["running", "done", "error", "cancelled"]
    # done일 때 저장된 전체 문자열(마커 포함) — 관리 경로 응답.
    explanation_extra: Optional[str] = None
    error: Optional[str] = None
    error_info: Optional[ErrorInfo] = None
    progress: Optional[JobProgress] = None
