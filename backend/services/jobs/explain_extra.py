"""추가 해설(FB-41) 잡 — kind `explain_extra` (stage-71 V3-07 PR-E). 분할 전 단일 서비스 모듈에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0.
"""
from __future__ import annotations

import datetime as dt
import json
import uuid
from typing import Any, List, Optional

from sqlalchemy.orm import Session

import models
import database
from exceptions import ConflictError, NotFoundError, ValidationAppError
from services import document_service, job_runner, llm_engine_service, llm_output, prompt_store
from services.llm_output import InvalidLlmOutputError
from services.jobs import _base as jobs_base


# ---------------------------------------------------------------------------
# 추가 해설(S59 — FB-41 · F64, 설계 §4.35) — 잡 kind='explain_extra'
#
# apply 승인 단계가 없다 — 잡 완료 시 워커가 `documents.explanation_extra`에 그 자리에서
# 저장한다(R50 · 승인 없는 잡 내 저장 전례 = applied_exam). 원 해설·정답·블록 컬럼 무접촉.
# ---------------------------------------------------------------------------
_EXPLAIN_EXTRA_MARKER_PREFIX = "[AI 추가 해설]"


_EXPLAIN_ORIGIN_MARKER_START = "> [AI 생성 해설"


def _strip_explain_marker(text: Optional[str]) -> str:
    """원 해설 서두의 `> [AI 생성 해설` 마커 줄과 뒤따르는 빈 줄을 제거한다."""
    if not text:
        return ""
    lines = text.split("\n")
    if lines and lines[0].lstrip().startswith(_EXPLAIN_ORIGIN_MARKER_START):
        lines = lines[1:]
        while lines and not lines[0].strip():
            lines = lines[1:]
    return "\n".join(lines)


def _build_explain_extra_prompt(document: models.Document, choices: Optional[List[str]]) -> str:
    """S59 규약 E — 프롬프트 정본 = `prompts/explain_extra.md`(문구 임의 수정 금지)."""
    return prompt_store.render(
        "explain_extra",
        doc_id=str(document.id),
        doc_no=str(document.doc_no),
        doc_type=str(document.type),
        title=str(document.title),
        content=document.content or "(없음)",
        choices=json.dumps(choices, ensure_ascii=False) if choices else "(없음)",
        answer=document.answer or "(없음)",
        existing_explanation=_strip_explain_marker(document.explanation),
    )


def _normalize_explain_extra(payload: Any) -> str:
    if not isinstance(payload, dict):
        raise ValidationAppError("추가 해설 생성 결과가 JSON 객체가 아닙니다")
    value = payload.get("explanation_extra")
    if not isinstance(value, str) or not value.strip():
        raise InvalidLlmOutputError("추가 해설 생성 결과에 explanation_extra가 없습니다", truncated=False)
    return value.strip()


def _build_explain_extra_marker(*, engine: str) -> str:
    """마커 라인(규약 B) — 날짜·실제 실행 엔진 label은 서버가 채운다."""
    label = llm_engine_service.ENGINE_REGISTRY.get(engine, {}).get("label", engine)
    today = dt.date.today().isoformat()
    return (
        f"> {_EXPLAIN_EXTRA_MARKER_PREFIX} {today} · {label} — 원 해설을 풀어 쓴 LLM 생성 설명입니다"
        "(검토 없이 저장됨). 틀린 내용이 보이면 [다시 생성]하거나 [삭제]하세요."
    )


def _raise_if_extra_job_active(document_id: int) -> None:
    """호출자가 `_JOBS_LOCK`을 쥔 상태에서 호출한다."""
    for existing_id, existing in job_runner.JOBS.items():
        if (
            existing.get("kind") == "explain_extra"
            and existing.get("document_id") == document_id
            and existing.get("status") == "running"
        ):
            raise ConflictError(
                "이 문서의 추가 해설이 이미 생성 중입니다",
                detail={"reason": "job_active", "job_id": existing_id},
            )


def start_explain_extra_job(
    db: Session,
    document_id: int,
    *,
    engine: str = "auto",
    model: Optional[str] = None,
    overwrite: bool = False,
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
) -> str:
    job_runner.purge_expired()
    document = document_service.get_document_or_404(db, document_id)
    if not (document.explanation and document.explanation.strip()):
        raise ValidationAppError(
            "해설이 없는 문서입니다 — 문서 상세에서 [AI 풀이 생성]을 먼저 이용하세요",
            detail={"reason": "explanation_required", "document_id": document_id},
        )
    if document.explanation_extra and document.explanation_extra.strip() and not overwrite:
        raise ConflictError(
            "이미 추가 해설이 있습니다 — [다시 생성]으로 요청하세요",
            detail={"reason": "extra_exists", "document_id": document_id},
        )
    with job_runner.JOBS_LOCK:
        _raise_if_extra_job_active(document_id)
    choices = json.loads(document.choices) if document.choices else None

    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)
    prompt = _build_explain_extra_prompt(document, choices)

    job_id = f"exx_{uuid.uuid4().hex[:8]}"
    job = jobs_base._new_job_base(
        "explain_extra", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model
    )
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "document_id": document_id,
            "_prompt": prompt,
            "_timeout": timeout_seconds,
            "_input_size": len(prompt.encode("utf-8")),
            "_overwrite": bool(overwrite),
            "_label": f"『{document.doc_no} {document.title}』 추가 해설",
        }
    )
    with job_runner.JOBS_LOCK:
        # 검사 + 등록을 한 락 구간에서(동시 요청 2건이 둘 다 등록되는 경합 차단)
        _raise_if_extra_job_active(document_id)
        job_runner.JOBS[job_id] = job
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)  # 등록은 위 락 구간에서 이미 끝났다(같은 값 재대입)
    return job_id


def _do_explain_extra_job(job_id: str, job: dict) -> dict:
    text_result = jobs_base._run_text_prompt(job_id, job)
    job_runner.set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    text = _normalize_explain_extra(payload)
    job_runner.raise_if_cancelled(job)  # 취소 확정 = 저장 0
    document_id = job["document_id"]
    # 세션 팩토리는 호출 시점에 `database.SessionLocal`로 읽는다(테스트 격리 — conftest가 `database.SessionLocal`을 패치 · `job_store`와 같은 방식)
    db = database.SessionLocal()
    try:
        document = db.get(models.Document, document_id)
        if document is None:
            raise NotFoundError("문서를 찾을 수 없습니다", detail={"document_id": document_id})
        if document.explanation_extra and document.explanation_extra.strip() and not job.get("_overwrite"):
            raise ConflictError(
                "이미 추가 해설이 저장돼 있습니다 — [다시 생성]으로 요청하세요",
                detail={"reason": "extra_exists", "document_id": document_id},
            )
        marker = _build_explain_extra_marker(engine=job["_engine"])
        stored = f"{marker}\n\n{text}"
        document.explanation_extra = stored  # content/explanation/블록 무접촉(demote_blocks 금지)
        db.commit()
    finally:
        db.close()
    return {"explanation_extra": stored}


def get_explain_extra_job(document_id: int, job_id: str) -> dict:
    job_runner.purge_expired()
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "explain_extra" or job["document_id"] != document_id:
        raise NotFoundError(
            "추가 해설 생성 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
        )
    result = job.get("result") or {}
    return {
        "job_id": job_id,
        "status": job["status"],
        "explanation_extra": result.get("explanation_extra") if job["status"] == "done" else None,
        "error": job.get("error"),
        "error_info": job.get("_error_info"),
        "progress": job_runner.progress_snapshot(job),
    }


def delete_explanation_extra(db: Session, document_id: int) -> None:
    """멱등 — 없어도 무동작. 진행 중 잡은 건드리지 않는다."""
    document = document_service.get_document_or_404(db, document_id)
    if document.explanation_extra is not None:
        document.explanation_extra = None
        db.commit()
