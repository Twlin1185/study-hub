"""답지 반입 LLM 가공 잡(F44 ①) — kind `answer_key` (stage-71 V3-07 PR-F). `convert_service.py`에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0 · `convert_service`를 import하지 않는다.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, List, Optional, Tuple

from sqlalchemy.orm import Session

from exceptions import NotFoundError, ValidationAppError
from services import codex_adapter, format_detect, job_runner, llm_output, llm_runner, prompt_store, storage_paths
from services.llm_output import InvalidLlmOutputError
from services.jobs import _base as jobs_base
from services.jobs import _prompting as prompting


# ---------------------------------------------------------------------------
# 답지·해설지 반입(S18 — F44 ①, 설계 §4.20) — LLM 가공 잡(kind='answer_key')
#
# 판별·추출(§4.18 재사용)은 `services.answer_key_service`가 업로드 시점에 이미 LLM 0으로
# 마쳤다(C군·판별 불가는 그 단계에서 동기 422로 끝난다) — 이 잡은 detection을 다시 한 번
# 수행해(`_detect_import_format` 결정론 — 같은 바이트는 같은 결과) `_do_convert`와 같은
# group별 프롬프트 조립 경로를 타되, convert.md 대신 답지 전용 지시문을 쓴다.
# ---------------------------------------------------------------------------
def _answer_key_instructions() -> str:
    """답지 지시문(`prompts/answer_key.md`) — 원 상수가 `\\n`으로 끝났으므로 `\\n`을 명시로 붙인다."""
    return prompt_store.load("answer_key") + "\n"


def _build_answer_key_prompt_cli(tmp_path: Path, filename: str) -> str:
    return prompting._assemble_source_prompt(
        _answer_key_instructions(),
        prompt_store.render("attach.answer_key.cli_path", file_path=str(tmp_path.resolve()), file_name=filename),
    )


def _build_answer_key_prompt_codex(tmp_path: Path, filename: str, *, group: Optional[str] = None) -> str:
    extracted = codex_adapter.build_text_for_prompt(tmp_path, group=group)
    return prompting._assemble_source_prompt(
        _answer_key_instructions(),
        prompt_store.render("attach.answer_key.codex_extract", file_name=filename, extracted=extracted),
    )


def _build_answer_key_prompt_api(
    tmp_path: Path, filename: str, *, group: str, file_type: str
) -> Tuple[str, List[dict]]:
    blocks = prompting._api_content_blocks_for_file(tmp_path, group=group, file_type=file_type)
    prompt_text = prompting._assemble_source_prompt(
        _answer_key_instructions(), prompt_store.render("attach.answer_key.api_file", file_name=filename)
    )
    return prompt_text, blocks


def _build_answer_key_embedded_prompt(filename: str, text: str) -> str:
    return prompting._assemble_source_prompt(
        _answer_key_instructions(),
        prompt_store.render("attach.answer_key.embedded", file_name=filename, text=text),
    )


def _build_answer_key_embedded_prompt_api(filename: str, text: str) -> Tuple[str, List[dict]]:
    prompt_text = prompting._assemble_source_prompt(
        _answer_key_instructions(), prompt_store.render("attach.answer_key.embedded_api", file_name=filename)
    )
    blocks = prompting._api_text_block(filename, text)
    return prompt_text, blocks


def _normalize_answer_key_items(payload: Any) -> List[dict]:
    """산출 = 순수 `{"items":[...]}`(위반 = `invalid_output`, 설계 §4.20 ②). 항목 자체의
    사소한 잡음(문자열 번호 등)은 관대히 흡수하되, 봉투 형태 위반만 구조화 오류로 다룬다."""
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise InvalidLlmOutputError(
            "답지 가공 결과가 지정된 JSON 스키마({\"items\": [...]})가 아닙니다", truncated=False
        )
    items: List[dict] = []
    for raw in payload["items"]:
        if not isinstance(raw, dict):
            continue
        no = raw.get("no")
        if isinstance(no, bool) or not isinstance(no, int):
            try:
                no = int(str(no).strip())
            except (TypeError, ValueError):
                continue
        answer = raw.get("answer")
        answer = answer.strip() if isinstance(answer, str) and answer.strip() else None
        explanation = raw.get("explanation")
        explanation = explanation.strip() if isinstance(explanation, str) and explanation.strip() else None
        items.append({"no": no, "answer": answer, "explanation": explanation})
    return items


def _do_answer_key_job(job_id: str, job: dict) -> dict:
    job_runner.set_phase(job_id, "preparing")
    tmp_path = Path(job["_tmp_path"]) if job.get("_tmp_path") else None
    if tmp_path is None:
        raise ValidationAppError("가공할 답지 원본이 없습니다")
    source_bytes = jobs_base._read_job_source(job)
    source_filename = job.get("_source_filename") or tmp_path.name

    # 업로드 단계(답지 반입 §1)의 판별과 같은 함수·같은 바이트 — 결정론적으로 같은 결과다.
    detected = format_detect._detect_import_format(source_filename, source_bytes)

    def _build_prompt(engine: str) -> Tuple[str, Optional[List[dict]]]:
        mode = prompting._source_attach_mode(engine, detected.group)
        if mode == "cli_path":
            cli_path = tmp_path
            if detected.group == "text" and detected.encoding == "cp949":
                cli_path = jobs_base._ensure_cli_recoded_tmp(job_id, job, source_filename, detected.text)
            return _build_answer_key_prompt_cli(cli_path, source_filename), None
        if mode == "codex_extract":
            return _build_answer_key_prompt_codex(tmp_path, source_filename, group=detected.group), None
        if mode == "embedded":
            return _build_answer_key_embedded_prompt(source_filename, detected.text), None
        if mode == "embedded_api":
            return _build_answer_key_embedded_prompt_api(source_filename, detected.text)
        return _build_answer_key_prompt_api(
            tmp_path, source_filename, group=detected.group, file_type=detected.file_type
        )

    text_result = llm_runner._run_llm_with_fallback(job_id, job, _build_prompt)

    job_runner.set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    items = _normalize_answer_key_items(payload)
    return {"items": items}


def start_answer_key_job(
    db: Session,
    *,
    source_filename: str,
    source_bytes: bytes,
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    key_id: Optional[str] = None,
    model: Optional[str] = None,
    run_id: Optional[int] = None,
) -> str:
    """답지 가공 잡 시작(convert 잡 큐 재사용 — kind='answer_key', 동시 1개).

    `key_id`(S22 F48 ⓓ) — 잡 목록의 ref 파생용(화면 복원 키). 선택값으로 둔 이유는 기존
    호출부·테스트가 이 값 없이도 호출하던 계약을 깨지 않기 위함(생략 시 ref.key_id=None)."""
    job_runner.purge_expired()
    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)

    storage_paths.CONVERT_TMP_DIR.mkdir(exist_ok=True)
    job_id = f"ak_{uuid.uuid4().hex[:8]}"
    tmp_path = storage_paths.CONVERT_TMP_DIR / f"{job_id}_{storage_paths._safe_name(source_filename)}"
    tmp_path.write_bytes(source_bytes)

    job = jobs_base._new_job_base("answer_key", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model)
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "_timeout": timeout_seconds,
            "_source_filename": source_filename,
            "_tmp_path": str(tmp_path),
            "_input_size": len(source_bytes),
            "_key_id": key_id,
            # S22(F48 ①) — label 서버 합성(kind별 — 파일명 수준, LLM 산출 미포함).
            "_label": f"『{source_filename}』 답지 가공",
            "_run_id": run_id,  # S56(F63)
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    return job_id


def get_answer_key_job(job_id: str) -> dict:
    job_runner.purge_expired()
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "answer_key":
        raise NotFoundError(
            "답지 가공 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
        )
    result = job.get("result") or {}
    return {
        "job_id": job_id,
        "status": job["status"],
        "items": result.get("items"),
        "error": job.get("error"),
        "error_info": job.get("_error_info"),
        "progress": job_runner.progress_snapshot(job),
    }
