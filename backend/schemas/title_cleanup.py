"""기존 기출 일괄 정리 요청·응답 스키마 (stage-63 규약 K · 설계 §4.36).

과목 구간의 `from`은 파이썬 예약어라 필드명 `from_`에 alias `from`을 둔다(요청은 둘 다 수용,
응답은 `from`으로 직렬화 — FastAPI 기본 `response_model_by_alias`).
"""
from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class SubjectRangeIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: int = Field(alias="from")
    to: int
    name: str


class SubjectRangeOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: int = Field(alias="from")
    to: int
    name: str
    support: int = 0


class GroupInput(BaseModel):
    key: str
    cert: Optional[str] = None
    year: Optional[int] = None
    round: Optional[int] = None
    kind: Optional[Literal["필기", "실기"]] = None


class TitleCleanupRequest(BaseModel):
    groups: List[GroupInput] = Field(default_factory=list)
    # {종목: {"필기": [{from,to,name}], "실기": [...]}}
    subjects: Dict[str, Dict[str, List[SubjectRangeIn]]] = Field(default_factory=dict)
    exclude_ids: List[int] = Field(default_factory=list)


class TitleCleanupApplyRequest(TitleCleanupRequest):
    expected_ready: int


class GroupOut(BaseModel):
    key: str
    count: int
    year: Optional[int] = None
    round: Optional[int] = None
    date: Optional[str] = None
    kind: Optional[str] = None
    cert: Optional[str] = None
    cert_suggestion: Optional[str] = None
    needs: List[str] = Field(default_factory=list)


class CleanupItem(BaseModel):
    id: int
    doc_no: str
    old_title: str
    new_title: Optional[str] = None
    exam_ref: Optional[str] = None
    group: str
    reason: Literal["ok", "no_number", "needs_input", "unchanged", "excluded"]


class CleanupConflict(BaseModel):
    exam_ref: str
    document_ids: List[int]


class CleanupSummary(BaseModel):
    target: int = 0
    ready: int = 0
    unresolved: int = 0
    conflict: int = 0


class TitleCleanupPreview(BaseModel):
    groups: List[GroupOut] = Field(default_factory=list)
    # {종목(또는 제안 종목·빈 문자열): {"필기": [{from,to,name,support}]}}
    subject_proposal: Dict[str, Dict[str, List[SubjectRangeOut]]] = Field(default_factory=dict)
    items: List[CleanupItem] = Field(default_factory=list)
    conflicts: List[CleanupConflict] = Field(default_factory=list)
    summary: CleanupSummary = Field(default_factory=CleanupSummary)


class CleanupChange(BaseModel):
    id: int
    doc_no: str
    old_title: str
    new_title: str
    exam_ref: str


class TitleCleanupApplyResult(BaseModel):
    updated: int = 0
    unchanged: int = 0
    skipped: int = 0
    changes: List[CleanupChange] = Field(default_factory=list)
