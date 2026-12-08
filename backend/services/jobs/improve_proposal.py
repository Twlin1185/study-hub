"""반입 개선 제안 생성 잡(F46) — kind `improve_proposal` (stage-71 V3-07 PR-F). `convert_service.py`에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0 · `convert_service`를 import하지 않는다.
"""
from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

from exceptions import NotFoundError, ValidationAppError
from services import improve_service, job_runner, llm_output, llm_runner
from services.llm_output import InvalidLlmOutputError
from services.jobs import _base as jobs_base


# ---------------------------------------------------------------------------
# 반입 개선 — 제안 생성 잡(S20 — F46, 설계 §4.22 ②, kind='improve_proposal')
#
# gen prepare(LLM 0 — improve_service.prepare_gen)가 프롬프트를 조립·저장해 두면, 이
# 잡은 그 프롬프트를 그대로 LLM에 보내고, 응답을 순수 JSON `{"proposals":[...]}`로
# 파싱한 뒤 improve_service의 검증 게이트(순수 함수)로 폐기·통과를 가른다. 통과 0건은
# 잡 실패(파일 무변경) — applied_exam_service.finalize_generation의 "전량 폐기" 전례.
# ---------------------------------------------------------------------------
def _do_improve_proposal_job(job_id: str, job: dict) -> dict:
    job_runner.set_phase(job_id, "preparing")
    text_result = llm_runner._run_llm_with_fallback(job_id, job, lambda engine: (job["_prompt"], None))

    job_runner.set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    if not isinstance(payload, dict) or not isinstance(payload.get("proposals"), list):
        raise InvalidLlmOutputError(
            "생성 결과가 지정된 JSON 스키마({\"proposals\": [...]})가 아닙니다", truncated=False
        )

    passed, discard_counts = improve_service.validate_proposals(
        payload["proposals"], job["_case_ids"]
    )
    if not passed:
        summary = "·".join(
            f"{improve_service.discard_label(reason)} {count}건"
            for reason, count in discard_counts.items()
        )
        suffix = f" — {summary}." if summary else "."
        raise ValidationAppError(
            f"생성된 제안 전체가 검증에서 폐기되었습니다{suffix} 사례를 바꾸거나 줄여 다시 시도해 보세요.",
            detail={"discarded": discard_counts},
        )

    proposal_ids = improve_service.save_proposals(passed)
    return {
        "proposal_ids": proposal_ids,
        "discarded": [{"reason": r, "count": c} for r, c in discard_counts.items()],
    }


def start_improve_proposal_job(
    db: Session,
    *,
    gen_id: str,
    prompt: str,
    case_ids: List[str],
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    model: Optional[str] = None,
) -> str:
    """제안 생성 잡 시작(convert 잡 큐 재사용 — kind='improve_proposal', 동시 1개).
    `prompt`는 prepare가 이미 조립·검증(200,000자 상한)을 마친 텍스트 그대로 쓴다
    (재조립하지 않는다 — prepare와 generate 사이 드리프트 방지)."""
    job_runner.purge_expired()
    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)

    job_id = f"ipp_{uuid.uuid4().hex[:8]}"
    job = jobs_base._new_job_base(
        "improve_proposal", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model
    )
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "gen_id": gen_id,
            "_prompt": prompt,
            "_timeout": timeout_seconds,
            "_input_size": len(prompt.encode("utf-8")),
            "_case_ids": list(case_ids),
            # S22(F48 ①) — label 서버 합성(kind별 — 사례 수 수준, LLM 산출 미포함).
            "_label": f"반입 개선 제안 생성 — 사례 {len(case_ids)}건",
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    return job_id


def get_improve_proposal_job(gen_id: str, job_id: str) -> dict:
    job_runner.purge_expired()
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "improve_proposal" or job.get("gen_id") != gen_id:
        raise NotFoundError(
            "제안 생성 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
        )
    return {
        "job_id": job_id,
        "status": job["status"],
        "result": job.get("result"),
        "error": job.get("error"),
        "error_info": job.get("_error_info"),
        "progress": job_runner.progress_snapshot(job),
    }
