"""분할 반입 LLM 정밀 분석 잡(F49) — kind `split_analyze` (stage-71 V3-07 PR-F). `convert_service.py`에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0 · `convert_service`를 import하지 않는다.
"""
from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy.orm import Session

from exceptions import NotFoundError
from services import job_runner, llm_output, llm_runner
from services.jobs import _base as jobs_base


def _split_service():
    """`split_service`의 지연 import 접근 지점(모듈 안 1곳) — `split_service`가 이 kind 모듈(`get_split_analyze_job`)을 최상위로 import하므로
    반대 방향은 여기서만 호출 시점에 푼다(순환 회피 · stage-71 PR-F §2 J ⓚ)."""
    from services import split_service

    return split_service


# ---------------------------------------------------------------------------
# 분할 반입 — LLM 정밀 분석 잡(S23 — F49, 설계 §4.25) — kind='split_analyze'
#
# 공유 잡 큐(§4.10·§4.11 계약 그대로) 재사용 — F48(작업 센터) 9번째 kind. 실제 원문·오프셋
# 검증·상태 보존은 `split_service`가 담당한다(순환 임포트 회피 — 다른 서비스가 이미
# convert_service를 지연 import하는 전례(applied_exam_service·improve_service)와 대칭으로,
# 여기서는 이 잡의 엔진 호출부만 split_service를 지연 import한다). 원문 전문은 절대
# 프롬프트에 들어가지 않는다 — `split_service.build_analyze_prompt`가 오프셋·발췌·표본만
# 조립한다(§4.25 "정밀 분석 입력 규약").
# ---------------------------------------------------------------------------
def _do_split_analyze_job(job_id: str, job: dict) -> dict:
    job_runner.set_phase(job_id, "preparing")
    prompt = job["_prompt"]
    text_result = llm_runner._run_llm_with_fallback(job_id, job, lambda engine: (prompt, None))

    job_runner.set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    # 서버 결정론 검증(§4.25 "산출 검증 — LLM 불신") — 후보 집합 밖 오프셋은 여기서
    # `InvalidLlmOutputError`로 좁혀진다(신규 kind 아님 — 기존 invalid_output 재사용).
    chunks = _split_service().apply_analyze_result(job["_split_id"], payload)
    return {"split_id": job["_split_id"], "chunk_count": len(chunks)}


def start_split_analyze_job(
    db: Session,
    *,
    split_id: str,
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    model: Optional[str] = None,
    run_id: Optional[int] = None,
) -> str:
    """분할 정밀 분석 잡 시작(공유 잡 큐 재사용 — kind='split_analyze', 동시 1개). 9번째
    `assert_engine_selectable` 적용 지점(§4.23 ⓒ·§4.24 ⓒ 표 갱신, §4.25 개정 표)."""
    job_runner.purge_expired()
    state = _split_service().get_state_or_404(split_id)
    _split_service().assert_analyze_not_running(split_id)  # 중복 시작 방지(409)
    prompt = _split_service().build_analyze_prompt(state)
    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)

    job_id = f"spa_{uuid.uuid4().hex[:8]}"
    job = jobs_base._new_job_base(
        "split_analyze", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model
    )
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "_timeout": timeout_seconds,
            "_input_size": len(prompt.encode("utf-8")),
            "_split_id": split_id,
            "_prompt": prompt,
            # S22(F48 ①) — label 서버 합성(§4.25 ㉱ 확정 예시 그대로).
            "_label": f"『{state['source_filename']}』 분할 정밀 분석",
            "_run_id": run_id,  # S56(F63)
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    _split_service().set_analyze_job(split_id, job_id)  # GET 상태 조회의 잡 참조(§4.11 재사용)
    return job_id


def get_split_analyze_job(job_id: str) -> dict:
    job_runner.purge_expired()
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "split_analyze":
        raise NotFoundError(
            "분할 정밀 분석 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
        )
    return {
        "job_id": job_id,
        "status": job["status"],
        "result": job.get("result"),
        "error": job.get("error"),
        "error_info": job.get("_error_info"),
        "progress": job_runner.progress_snapshot(job),
    }
