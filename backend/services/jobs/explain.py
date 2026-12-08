"""LLM 풀이 생성(F44 ②) 잡 — kind `explain` (stage-71 V3-07 PR-E). `convert_service.py`에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0 · `convert_service`를 import하지 않는다.
"""
from __future__ import annotations

import datetime as dt
import json
import uuid
from typing import Any, List, Optional

from sqlalchemy.orm import Session

import models
from exceptions import ConflictError, NotFoundError, ValidationAppError
from services import document_service, import_service, job_runner, llm_engine_service, llm_output, prompt_store
from services.llm_output import InvalidLlmOutputError
from services.jobs import _base as jobs_base
from services.jobs import _prompting as prompting


def _build_explain_prompt(
    document: models.Document,
    choices: Optional[List[str]],
    source_note: Optional[str],
    *,
    engine: str,
) -> str:
    source_block = ""
    if source_note:
        source_block = "\n\n## 원본 출처\n" + source_note
        if engine == llm_engine_service.ENGINE_CLAUDE_CLI:
            source_block += "\n" + prompt_store.load("shared.source_read_cli")
    return prompt_store.render(
        "explain",
        doc_id=str(document.id),
        doc_no=str(document.doc_no),
        doc_type=str(document.type),
        title=str(document.title),
        content=document.content or "(없음)",
        choices=json.dumps(choices, ensure_ascii=False) if choices else "(없음)",
        answer=document.answer or "(없음 — 정답도 함께 추론해 산출하라)",
        source_block=source_block,
        spec="\n".join(prompting._explanation_spec_lines(choices)),  # S57(FB-35ⓐ) — 해설 구성·분량 규격
    )


def _normalize_explain_draft(payload: Any) -> dict:
    if not isinstance(payload, dict):
        raise ValidationAppError("풀이 생성 결과가 JSON 객체가 아닙니다")
    explanation = payload.get("explanation")
    if not isinstance(explanation, str) or not explanation.strip():
        raise InvalidLlmOutputError("풀이 생성 결과에 explanation이 없습니다", truncated=False)
    answer = payload.get("answer")
    answer = answer.strip() if isinstance(answer, str) and answer.strip() else None
    return {"explanation": explanation.strip(), "answer": answer}


def _do_explain_job(job_id: str, job: dict) -> dict:
    text_result = jobs_base._run_text_prompt(job_id, job)
    job_runner.set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    draft = _normalize_explain_draft(payload)
    return {"draft": draft}


def start_explain_job(
    db: Session,
    document_id: int,
    *,
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    model: Optional[str] = None,
) -> str:
    """대상 제한(설계 §4.20 ②) — 문제 타입 + explanation 비어 있음. 있으면 409(교정·재작성은
    F30 재생성 경로)."""
    job_runner.purge_expired()
    document = document_service.get_document_or_404(db, document_id)
    if document.type not in import_service.QUESTION_TYPES:
        raise ValidationAppError(
            "문제 타입 문서만 풀이를 생성할 수 있습니다", detail={"type": document.type}
        )
    if document.explanation and document.explanation.strip():
        raise ConflictError(
            "이미 해설이 있는 문서입니다 — 교정·재작성은 오류 신고(재생성)를 이용하세요",
            detail={"document_id": document_id},
        )
    choices = json.loads(document.choices) if document.choices else None

    source_note: Optional[str] = None
    if document.source_id is not None:
        source = db.get(models.Source, document.source_id)
        if source is not None:
            note_part = f" ({source.note})" if source.note else ""
            source_note = f"원본 파일: sources/{source.filename}{note_part}"
    if document.source_detail:
        source_note = f"{source_note + chr(10) if source_note else ''}원본 위치: {document.source_detail}"

    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)

    prompt = _build_explain_prompt(document, choices, source_note, engine=resolved_engine)

    job_id = f"exp_{uuid.uuid4().hex[:8]}"
    job = jobs_base._new_job_base("explain", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model)
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "document_id": document_id,
            "_prompt": prompt,
            "_timeout": timeout_seconds,
            "_input_size": len(prompt.encode("utf-8")),
            # S22(F48 ①) — label 서버 합성(kind별 — 문서 doc_no/제목 수준, LLM 산출 미포함).
            "_label": f"『{document.doc_no} {document.title}』 풀이 생성",
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    return job_id


def get_explain_job(document_id: int, job_id: str) -> dict:
    job_runner.purge_expired()
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "explain" or job["document_id"] != document_id:
        raise NotFoundError(
            "풀이 생성 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
        )
    result = job.get("result") or {}
    draft = result.get("draft")
    return {
        "job_id": job_id,
        "status": job["status"],
        "draft": draft,
        "explanation_source": "generated" if draft else None,
        "error": job.get("error"),
        "error_info": job.get("_error_info"),
        "progress": job_runner.progress_snapshot(job),
    }


_EXPLAIN_MARKER_PREFIX_BOTH = "[AI 생성 해설·정답]"


_EXPLAIN_MARKER_PREFIX_ONLY = "[AI 생성 해설]"


def _build_explain_marker(*, engine: str, included_answer: bool) -> str:
    """마커 라인(결정 ③ 확정 형식, 설계 §4.20 ②) — 날짜·엔진 label은 서버가 채운다."""
    label = llm_engine_service.ENGINE_REGISTRY.get(engine, {}).get("label", engine)
    prefix = _EXPLAIN_MARKER_PREFIX_BOTH if included_answer else _EXPLAIN_MARKER_PREFIX_ONLY
    today = dt.date.today().isoformat()
    return (
        f"> {prefix} {today} · {label} — 원본 자료에 없는 LLM 생성 풀이입니다. "
        "오류가 보이면 오류 신고로 재생성하세요."
    )


def apply_explain_job(db: Session, document_id: int, job_id: str) -> models.Document:
    """승인 병합(유일한 쓰기) — 서버가 마커 라인을 부착해 explanation 저장, answer는
    **비어 있을 때만** 병합(기존 정답 불변, 설계 §4.20 ②)."""
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "explain" or job["document_id"] != document_id:
        raise NotFoundError(
            "풀이 생성 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
        )
    if job["status"] == "running":
        raise ConflictError("풀이 생성 작업이 아직 진행 중입니다", detail={"status": job["status"]})
    if job["status"] == "error":
        raise ConflictError(
            "풀이 생성 작업이 실패했습니다. 새로 시도하세요", detail={"error": job.get("error")}
        )
    draft = (job.get("result") or {}).get("draft")
    if not draft:
        raise ConflictError("풀이 생성 초안이 없습니다")

    document = document_service.get_document_or_404(db, document_id)
    if document.explanation and document.explanation.strip():
        # 승인 창(최대 1시간) 동안 다른 경로(답지 반입 등)로 해설이 채워졌을 수 있다 —
        # start의 대상 제한(explanation 비어 있음)과 대칭으로 apply 시점에도 재검사한다
        # (stage-reviewer 지적 — 정본 해설이 AI 초안으로 덮어써지는 사고 차단).
        raise ConflictError(
            "이미 해설이 채워진 문서입니다 — 승인 창이 열린 사이 다른 경로로 채워졌을 수 있습니다",
            detail={"document_id": document_id},
        )
    included_answer = bool(draft.get("answer")) and not bool(document.answer and document.answer.strip())
    marker = _build_explain_marker(engine=job["_engine"], included_answer=included_answer)
    document.explanation = f"{marker}\n\n{draft['explanation']}"
    if included_answer:
        document.answer = draft["answer"]
    document_service.demote_blocks(document)  # 전환 해제(규약 C ⓑ) — 해설 생성 승인은 블록 미동반

    db.commit()
    db.refresh(document)

    with job_runner.JOBS_LOCK:
        job_runner.JOBS.pop(job_id, None)  # 적용 완료된 잡은 캐시에서 제거(재적용 방지)

    return document
