"""노트(베타) 라우터 — 설계 §4.28 [S33].

stage-71 V3-07 PR-I — 비즈니스 로직은 `services/note_service.py`로 옮겼다(요청 파싱·`Depends`·서비스 호출·응답 모델만 남는다).
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database import get_db
from schemas.common import Page
from schemas.note import NoteCreate, NoteListItem, NoteOut, NoteUpdate
from services import note_service

router = APIRouter(prefix="/api/notes", tags=["notes"])


@router.get("", response_model=Page[NoteListItem])
def list_notes(
    q: Optional[str] = None,
    include_inactive: bool = False,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> Page[NoteListItem]:
    items, total = note_service.list_notes(
        db, q=q, include_inactive=include_inactive, page=page, size=size
    )
    return Page[NoteListItem](items=items, total=total, page=page, size=size)


@router.post("", response_model=NoteOut)
def create_note(payload: NoteCreate, db: Session = Depends(get_db)) -> NoteOut:
    return note_service.create_note(db, payload)


@router.get("/{note_id}", response_model=NoteOut)
def get_note(note_id: int, db: Session = Depends(get_db)) -> NoteOut:
    return note_service.get_note(db, note_id)


@router.patch("/{note_id}", response_model=NoteOut)
def update_note(note_id: int, payload: NoteUpdate, db: Session = Depends(get_db)) -> NoteOut:
    return note_service.update_note(db, note_id, payload)


@router.delete("/{note_id}", response_model=NoteOut)
def delete_note(note_id: int, db: Session = Depends(get_db)) -> NoteOut:
    """소프트 삭제(불변 규칙 3) — is_active=0 UPDATE만, 물리 삭제 없음. 재삭제 멱등."""
    return note_service.delete_note(db, note_id)


@router.post("/{note_id}/restore", response_model=NoteOut)
def restore_note(note_id: int, db: Session = Depends(get_db)) -> NoteOut:
    """휴지통 복원 (S52, 설계 §4.32) — `is_active=1` UPDATE만, 멱등(이미 활성 = 200)."""
    return note_service.restore_note(db, note_id)


@router.post("/{note_id}/duplicate", response_model=NoteOut)
def duplicate_note(note_id: int, db: Session = Depends(get_db)) -> NoteOut:
    """노트 복제(설계 §4.28 ⑦ [S48]) — 삭제된 원본(is_active=0)은 없는 id와 동일하게 404."""
    return note_service.duplicate_note(db, note_id)
