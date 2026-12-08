"""문서 재생성(F30) 잡 — kind `regenerate` (stage-71 V3-07 PR-E). `convert_service.py`에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0 · `convert_service`를 import하지 않는다.
"""
from __future__ import annotations

import logging
import json
import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

import models
from exceptions import ConflictError, NotFoundError, ValidationAppError
from services import document_service, import_service, improve_service, job_runner, llm_engine_service, llm_output, llm_runner, prompt_store, tag_rule_service
from services.jobs import _base as jobs_base
from services.jobs import _prompting as prompting

_LOGGER = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 재생성(F30) — 문제 오류 신고 → 해당 문서만 재생성 초안 → 비교 → 승인 교체
# ---------------------------------------------------------------------------
def _build_regenerate_prompt(
    document: models.Document,
    tags: List[str],
    choices: Optional[List[str]],
    reason: str,
    source_note: Optional[str],
    *,
    engine: str,
) -> str:
    source_block = ""
    if source_note:
        source_block = "\n\n## 원본 출처\n" + source_note
        if engine == llm_engine_service.ENGINE_CLAUDE_CLI:
            source_block += "\n" + prompt_store.load("shared.source_read_cli")
    spec_block = ""
    if document.type in import_service.QUESTION_TYPES:  # S57(FB-35ⓐ) — 문제 타입만
        spec_block = (
            "\n\n" + prompt_store.load("regenerate.spec_condition")
            + "\n" + "\n".join(prompting._explanation_spec_lines(choices))
        )
    return prompt_store.render(
        "regenerate",
        doc_id=str(document.id),
        doc_no=str(document.doc_no),
        doc_type=str(document.type),
        title=str(document.title),
        content=document.content or "(없음)",
        choices=json.dumps(choices, ensure_ascii=False) if choices else "(없음)",
        answer=document.answer or "(없음)",
        explanation=document.explanation or "(없음)",
        difficulty=str(document.difficulty) if document.difficulty is not None else "(없음)",
        tags=", ".join(tags) if tags else "(없음)",
        reason=reason,
        source_block=source_block,
        spec_block=spec_block,
    )


def _normalize_regenerate_draft(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValidationAppError("재생성 결과가 JSON 객체가 아닙니다")

    def _opt_str(key: str) -> Optional[str]:
        value = payload.get(key)
        return value if isinstance(value, str) else None

    choices = payload.get("choices")
    if choices is not None and not (
        isinstance(choices, list) and all(isinstance(c, str) for c in choices)
    ):
        raise ValidationAppError("재생성 결과의 'choices'는 문자열 배열이어야 합니다")

    difficulty = payload.get("difficulty")
    if difficulty is not None and (
        not isinstance(difficulty, int) or isinstance(difficulty, bool) or not (1 <= difficulty <= 5)
    ):
        difficulty = None  # 애매하면 비워둔다(§2 규칙과 동일 원칙)

    tags = payload.get("tags") or []
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        tags = []
    norm_tags: List[str] = []
    seen = set()
    for t in tags:
        clean = t.strip()
        if clean and clean not in seen:
            seen.add(clean)
            norm_tags.append(clean)

    return {
        "title": _opt_str("title"),
        "content": _opt_str("content"),
        "choices": choices,
        "answer": _opt_str("answer"),
        "explanation": _opt_str("explanation"),
        "difficulty": difficulty,
        "tags": norm_tags,
    }


def _do_regenerate(job_id: str, job: dict) -> dict:
    job_runner.set_phase(job_id, "preparing")
    text_result = llm_runner._run_llm_with_fallback(job_id, job, lambda engine: (job["_prompt"], None))

    job_runner.set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    draft = _normalize_regenerate_draft(payload)
    return {"draft": draft}


def start_regenerate_job(
    db: Session,
    document_id: int,
    reason: str,
    *,
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    model: Optional[str] = None,
) -> str:
    job_runner.purge_expired()
    document = document_service.get_document_or_404(db, document_id)
    # 검토 지적 ③ — 422(엔진 비활성·비가용)로 거부될 요청이 F46 제안함 사례로 잘못 남는
    # 것을 막기 위해, 부수 효과(사례 수집)보다 먼저 검증한다(문서 조회 직후 — 404는
    # 여전히 사례 수집보다 앞이어야 하므로 이 순서 유지).
    llm_engine_service.assert_engine_selectable(db, engine, model=model)
    tags = document_service._tags_for_document(db, document_id)
    choices = json.loads(document.choices) if document.choices else None

    source_note: Optional[str] = None
    if document.source_id is not None:
        source = db.get(models.Source, document.source_id)
        if source is not None:
            note_part = f" ({source.note})" if source.note else ""
            source_note = f"원본 파일: sources/{source.filename}{note_part}"
    if document.source_detail:
        source_note = f"{source_note + chr(10) if source_note else ''}원본 위치: {document.source_detail}"

    # S20(F46, 설계 §4.22 결정 ⑥ — 수집 훅 지점 3) — 신고 시점 자동 사례 수집(LLM 0·
    # 비용 0, best-effort 부수 기록). F30 요청·응답·플로우는 무변경 — 수집 실패가 신고를
    # 막지 않는다.
    try:
        improve_service.collect_report_case(
            document_id=document.id,
            doc_no=document.doc_no,
            title=document.title,
            reason=reason,
            source_detail=document.source_detail,
        )
    except Exception:  # noqa: BLE001 - 수집 실패가 신고(F30) 자체를 막으면 안 된다
        _LOGGER.warning("F30 신고 사례 수집 중 오류(신고 자체는 계속 진행)", exc_info=True)

    # assert_engine_selectable(model 규칙 포함)는 위에서 이미 통과했다 — 재검증하지 않고
    # 엔진 해석·모델 산출만 수행한다(검증 로직 이원화 금지, §4.24 ⓒ — 이 함수만 문서 조회·
    # 사례 수집이 검증과 자원 계산 사이에 끼어 있어 `_resolve_engine_and_model`을 그대로
    # 재사용하면 assert가 중복 호출된다).
    resolved_engine = llm_engine_service.resolve_engine(db, engine)
    applied_engine = llm_engine_service.apply_remembered_limit(db, resolved_engine)
    pre_fallback = applied_engine != resolved_engine
    resolved_engine = applied_engine
    if model and not pre_fallback:
        selected_model = model
    else:
        selected_model = llm_engine_service.get_selected_model(db, resolved_engine)

    prompt = _build_regenerate_prompt(document, tags, choices, reason, source_note, engine=resolved_engine)

    job_id = f"rgn_{uuid.uuid4().hex[:8]}"
    job = jobs_base._new_job_base("regenerate", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model)
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "document_id": document_id,
            "_prompt": prompt,
            "_timeout": timeout_seconds,
            "_input_size": len(prompt.encode("utf-8")),
            # S22(F48 ①) — label 서버 합성(kind별 — 문서 doc_no/제목 수준, LLM 산출 미포함).
            "_label": f"『{document.doc_no} {document.title}』 재생성",
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    return job_id


def get_regenerate_job(document_id: int, job_id: str) -> dict:
    job_runner.purge_expired()
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "regenerate" or job["document_id"] != document_id:
        raise NotFoundError(
            "재생성 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
        )
    result = job.get("result") or {}
    return {
        "job_id": job_id,
        "status": job["status"],
        "draft": result.get("draft"),
        "error": job.get("error"),
        "error_info": job.get("_error_info"),
        "progress": job_runner.progress_snapshot(job),
    }


def apply_regenerate_job(db: Session, document_id: int, job_id: str) -> models.Document:
    """초안 승인 — 기존 문서를 PATCH 방식으로 교체. 같은 id·doc_no 유지(불변 규칙 —
    attempts·오답노트·SRS 이력 보존). 자동 덮어쓰기 없음(R7) — 이 함수 호출이 유일한 승인 경로."""
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "regenerate" or job["document_id"] != document_id:
        raise NotFoundError(
            "재생성 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
        )
    if job["status"] == "running":
        raise ConflictError("재생성 작업이 아직 진행 중입니다", detail={"status": job["status"]})
    if job["status"] == "error":
        raise ConflictError(
            "재생성 작업이 실패했습니다. 새로 신고해 다시 시도하세요",
            detail={"error": job.get("error")},
        )
    draft = (job.get("result") or {}).get("draft")
    if not draft:
        raise ConflictError("재생성 초안이 없습니다")

    document = document_service.get_document_or_404(db, document_id)
    # stage-63(규약 I) — 문제 타입의 제목은 재생성 [교체]로 바꾸지 않는다(제목은 서버 조립 규칙).
    if draft.get("title") and document.type not in ("question", "past_question"):
        document.title = draft["title"]
    document.content = draft.get("content")
    document.choices = (
        json.dumps(draft["choices"], ensure_ascii=False) if draft.get("choices") else None
    )
    document.answer = draft.get("answer")
    document.explanation = draft.get("explanation")
    document.explanation_extra = None  # stage-59(규약 H) — 원 해설이 교체되면 옛 추가 해설 무효
    document.difficulty = draft.get("difficulty")
    document_service.demote_blocks(document)  # 전환 해제(규약 C ⓑ) — 재생성 [교체]는 블록 미동반

    document_service._apply_tag_replacement(db, document, draft.get("tags") or [])
    tag_rule_service.scan_document(db, document.id)

    db.commit()
    db.refresh(document)

    with job_runner.JOBS_LOCK:
        job_runner.JOBS.pop(job_id, None)  # 적용 완료된 잡은 캐시에서 제거(재적용 방지)

    return document
