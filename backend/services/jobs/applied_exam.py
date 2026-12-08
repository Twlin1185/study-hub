"""응용 모의고사 생성 잡(F45) — kind `applied_exam` (stage-71 V3-07 PR-F). `convert_service.py`에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0 · `convert_service`를 import하지 않는다.
"""
from __future__ import annotations

import json
import uuid
from typing import Any, List, Optional

from sqlalchemy.orm import Session

from exceptions import NotFoundError
from services import applied_exam_service, job_runner, llm_output, llm_runner, prompt_store
from services.llm_output import InvalidLlmOutputError
from services.jobs import _base as jobs_base


# ---------------------------------------------------------------------------
# 응용 모의고사 생성(S19 — F45, 설계 §4.21) — 잡 kind='applied_exam'
#
# 다른 LLM 잡(반입·재생성·답지·풀이)과 달리 **별도 apply 승인 엔드포인트가 없다** —
# 사전 미리보기 승인이 원리상 불가능한 기능이라(시험 문제를 미리 보면 무의미) 검증
# 게이트 통과 후 저장까지 이 잡 안에서 끝난다(결정 ⑤). 텍스트 전용 프롬프트(첨부 파일
# 없음 — prepare가 이미 범위 문서를 수집해 잡에 스냅샷으로 실어 보낸다), 그 점에서
# `_do_explain_job`(파일 없는 텍스트 프롬프트) 구조를 따른다.
# ---------------------------------------------------------------------------
# 지시 조각은 `prompts/applied_exam.*.md`(stage-68). S24(F50 ②) — tags 지시·스키마는 accumulate 모드
# 전용으로, **같은 LLM 호출**(별도 호출 0)에서 items[].tags를 함께 받는다 — oneshot은 이 지시 자체를
# 프롬프트에 넣지 않는다(출력 토큰 절감이 1회성의 존재 이유, 설계 §4.21 S24 개정 블록 ①).
# stage-63(규약 J) — 두 모드 공통 출력 키 `topic`(제목 조립 재료 — 서버가 `[과목] 주제`로 조립).
# 조각 파일은 원 상수와 같이 개행 1개로 끝났으므로 호출부가 `+ "\n"`을 명시한다(스키마는 선두 개행도).


def _build_applied_exam_prompt(
    basis_docs: List[dict], requested_count: int, mode: str = "accumulate"
) -> str:
    nl = "\n"
    instructions = (
        prompt_store.load("applied_exam.instructions") + nl
        + prompt_store.load("applied_exam.topic") + nl
    )
    if mode == "accumulate":
        instructions += prompt_store.load("applied_exam.tags") + nl
        instructions += nl + prompt_store.load("applied_exam.schema_accumulate") + nl
    else:
        instructions += nl + prompt_store.load("applied_exam.schema_oneshot") + nl
    doc_lines: List[str] = []
    for doc in basis_docs:
        doc_lines.append(f"### {doc['doc_no']} ({doc['type']}) — {doc['title']}")
        doc_lines.append(doc.get("content") or "(본문 없음)")
        if doc.get("choices"):
            doc_lines.append(f"choices: {json.dumps(doc['choices'], ensure_ascii=False)}")
        if doc.get("answer"):
            doc_lines.append(f"answer: {doc['answer']}")
        doc_lines.append("")
    return prompt_store.render(
        "applied_exam.request",
        instructions=instructions,
        requested_count=str(requested_count),
        basis_docs="".join(nl + line for line in doc_lines),
    )


def _normalize_applied_exam_items(payload: Any) -> List[dict]:
    """산출 = 순수 `{"items":[...]}`(위반 = `invalid_output`, 설계 §4.21 생성 규약 2). 항목
    자체의 필드 검증(정답 1-base·basis 실재·복제 검출)은 `applied_exam_service.validate_items`
    (기계 검증 게이트)가 맡는다 — 여기는 봉투 형태만 확인한다(§4.17 ⑤ 규율과 동일 경계)."""
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise InvalidLlmOutputError(
            "생성 결과가 지정된 JSON 스키마({\"items\": [...]})가 아닙니다", truncated=False
        )
    items: List[dict] = []
    for raw in payload["items"]:
        if not isinstance(raw, dict):
            continue
        raw_basis = raw.get("basis")
        # basis 원소는 doc_no 문자열만 유효하다 — LLM이 {"doc_no": "..."} 같은 객체를 섞어
        # 내보내도(비-문자열 원소) 여기서 걸러 `applied_exam_service.validate_items`가
        # dict를 `in` 판정에 넣다 TypeError로 죽는 사고를 원천 차단한다(검토 지적 — 정제는
        # 두 지점에서 방어적으로 겹친다, 봉투 정제 vs 게이트 판정 경계는 유지).
        basis = [b for b in raw_basis if isinstance(b, str)] if isinstance(raw_basis, list) else []
        items.append(
            {
                "content": raw.get("content") if isinstance(raw.get("content"), str) else None,
                "choices": raw.get("choices") if isinstance(raw.get("choices"), list) else None,
                "answer": raw.get("answer") if isinstance(raw.get("answer"), str) else None,
                "explanation": raw.get("explanation") if isinstance(raw.get("explanation"), str) else None,
                "basis": basis,
                # S24(F50 ②) — accumulate 전용 출력 확장. 여기서는 봉투 그대로 넘기고
                # 실제 정규화·위반 무시는 `applied_exam_service.validate_items`(단일
                # 출처, `_normalize_tags`)가 맡는다(봉투 정제 vs 게이트 판정 경계 유지).
                "tags": raw.get("tags"),
                "topic": raw.get("topic"),  # stage-63(규약 J) — 정제는 validate_items(clean_label)
            }
        )
    return items


def _do_applied_exam_job(job_id: str, job: dict) -> dict:
    job_runner.set_phase(job_id, "preparing")
    text_result = llm_runner._run_llm_with_fallback(job_id, job, lambda engine: (job["_prompt"], None))

    job_runner.set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    items = _normalize_applied_exam_items(payload)

    # 검증 게이트 + 저장(잡 말미 한 트랜잭션) — 지연 import로 순환 의존을 피한다
    # (applied_exam_service가 모듈 최상단에서 이 모듈을 import하므로 역방향은 지연시킨다).
    # S22(검토 반영 — 취소 확정과 저장 사이의 창 봉합) — LLM 반환 후에도 취소가 확정될 수
    # 있으므로, DB 쓰기(finalize_generation) 직전에 다시 한 번 확인한다. 창을 "LLM 반환~
    # 저장"에서 "이 체크~저장"으로 좁힌다(완전한 원자성은 요구되지 않음 — 완료 승리 계약은
    # `_process_job`이 그대로 보존).
    job_runner.raise_if_cancelled(job)
    return applied_exam_service.finalize_generation(job, items)


def start_applied_exam_job(
    db: Session,
    *,
    gen_id: str,
    scope_label: str,
    requested_count: int,
    basis_docs: List[dict],
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    model: Optional[str] = None,
    mode: str = "accumulate",
) -> str:
    """생성 잡 시작(convert 잡 큐 재사용 — kind='applied_exam', 동시 1개). `basis_docs`는
    prepare가 이미 수집한 문서 스냅샷(첨부 파일 없음 — 텍스트 프롬프트에 그대로 삽입).
    `mode`(S24 — F50 ①, 기본 accumulate)는 잡 레코드에만 보관한다(label 불변 — 아래
    `_label` 조립에 관여하지 않는다) — `_do_applied_exam_job`→`finalize_generation`→
    `_save_generated`가 `job["_mode"]`로 저장 분기(태그·scan_document)를 결정한다."""
    job_runner.purge_expired()
    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)

    prompt = _build_applied_exam_prompt(basis_docs, requested_count, mode)

    job_id = f"apx_{uuid.uuid4().hex[:8]}"
    job = jobs_base._new_job_base(
        "applied_exam", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model
    )
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "gen_id": gen_id,
            "_prompt": prompt,
            "_timeout": timeout_seconds,
            "_input_size": len(prompt.encode("utf-8")),
            "_basis_docs": basis_docs,
            "_requested_count": requested_count,
            "_scope_label": scope_label,
            "_mode": mode,
            # S22(F48 ①) — label 서버 합성(kind별 — 범위 라벨·사례 수 수준, 예시 그대로).
            "_label": f"AI 응용 문항 생성 — {scope_label} ({requested_count}문항)",
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    return job_id


def get_applied_exam_job(gen_id: str, job_id: str) -> dict:
    job_runner.purge_expired()
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "applied_exam" or job.get("gen_id") != gen_id:
        raise NotFoundError(
            "응용 모의고사 생성 작업을 찾을 수 없습니다(만료되었을 수 있습니다)",
            detail={"job_id": job_id},
        )
    return {
        "job_id": job_id,
        "status": job["status"],
        "result": job.get("result"),
        "error": job.get("error"),
        "error_info": job.get("_error_info"),
        "progress": job_runner.progress_snapshot(job),
    }
