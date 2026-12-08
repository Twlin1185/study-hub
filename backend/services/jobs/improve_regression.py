"""반입 개선 회귀 재검증 잡(F46) — kind `improve_regression` (stage-71 V3-07 PR-F). `convert_service.py`에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0 · `convert_service`를 import하지 않는다.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from exceptions import NotFoundError
from services import codex_adapter, format_detect, import_service, improve_service, job_runner, llm_engine_service, llm_output, llm_runner, preview_store, source_match
from services.fetchers.base import UnsupportedFormatError
from services.format_detect import DocParseFailedError, TooLargeError
from services.llm_output import InvalidLlmOutputError
from services.llm_runner import ClaudeCliError
from services.jobs import _base as jobs_base
from services.jobs import _prompting as prompting


# ---------------------------------------------------------------------------
# 반입 개선 — 회귀 재검증 잡(S20 — F46, 설계 §4.22 ④, kind='improve_regression')
#
# 사례별 순차 재변환 — **검증 전용**(preview 미등록·import/auto/ 미보존·DB 무기록).
# 판별·추출(§4.18)·프롬프트 조립(사례집 주입 포함)·LLM 변환은 이 모듈이 이미 가진
# 함수를 그대로 재사용한다(중복 구현 금지). 항목 검증·게이트 경고는
# `import_service._validate_item`·`_item_warnings`(순수 — DB 인자 없음)를 그대로 쓴다.
# 엔진 실패 시 자동 폴백 루프는 적용하지 않는다(검증 목적상 단일 시도로 충분 — 사례별
# 결과를 그때그때 기록해야 하므로 `_handle_engine_failure`의 "잡 전체를 재시도" 모델과
# 맞지 않는다).
# ---------------------------------------------------------------------------
def _regression_kind_of(exc: Exception) -> str:
    if isinstance(exc, UnsupportedFormatError):
        return "unsupported_format"
    if isinstance(exc, DocParseFailedError):
        return "parse_failed"
    if isinstance(exc, TooLargeError):
        return "too_large"
    if isinstance(exc, InvalidLlmOutputError):
        return "invalid_output"
    return "other"


# kind 코드 → 한국어 라벨(§4.11 원문 미노출 원칙 — 사유 코드를 사람 말로 번역, F45
# `_format_discard_summary` 전례). 회귀 결과 detail은 프론트가 그대로 렌더하는 문자열이다
# (`ImproveRegressionResultItem.detail: string`) — 구조화 dict가 아니다.
_REGRESSION_KIND_LABELS: Dict[str, str] = {
    "unsupported_format": "지원하지 않는 형식",
    "parse_failed": "파싱 실패",
    "too_large": "상한 초과",
    "invalid_output": "LLM 출력이 순수 JSON 아님",
    "other": "그 외 오류",
}


def _regression_kind_label(kind: str) -> str:
    return _REGRESSION_KIND_LABELS.get(kind, kind)


def _regression_run_case(job_id: str, job: dict, record: dict) -> Tuple[str, Optional[str]]:
    # import_service는 이 모듈 top-level에서 이미 import됨(순수 함수 `_validate_item`·
    # `_item_warnings` 재사용 — DB 인자 없음, 중복 구현 금지). improve_service·source_match는
    # 지연 import(순환 회피).
    source = record.get("source") or {}
    hash12 = source.get("hash12")
    data = preview_store.read_source_bytes(hash12) if hash12 else None
    if data is None:
        return "unavailable", "원본을 sources/에서 찾을 수 없습니다(삭제되었거나 애초에 보존되지 않음)"

    case_id = record.get("case_id") or "case"
    filename = source.get("filename") or "source"
    original_kind = record.get("kind")
    engine = job["_engine"]

    try:
        detected = format_detect._detect_import_format(filename, data)
    except (UnsupportedFormatError, DocParseFailedError, TooLargeError) as exc:
        new_kind = _regression_kind_of(exc)
        outcome = "still_failing" if new_kind == original_kind else "failed_differently"
        return outcome, f"재현 결과: {_regression_kind_label(new_kind)}"

    convert_md = improve_service.load_convert_prompt_with_casebook()

    def _tmp_for_case(name_hint: str, payload: bytes) -> Path:
        p = jobs_base._write_tmp_file(job_id, f"{case_id}__{name_hint}", payload)
        with job_runner.JOBS_LOCK:
            job["_extra_tmp_paths"] = list(job.get("_extra_tmp_paths") or []) + [str(p)]
        return p

    def _build_prompt(engine: str) -> Tuple[str, Optional[List[dict]]]:
        mode = prompting._source_attach_mode(engine, detected.group)
        if mode == "cli_path":
            if detected.group == "text" and detected.encoding == "cp949":
                cli_path = _tmp_for_case(f"utf8_{filename}", detected.text.encode("utf-8"))
            else:
                cli_path = _tmp_for_case(filename, data)
            return prompting._build_convert_prompt_cli(convert_md, cli_path), None
        if mode == "codex_extract":
            tmp_path = _tmp_for_case(filename, data)
            return prompting._build_convert_prompt_codex(convert_md, tmp_path, group=detected.group), None
        if mode == "embedded":
            return prompting._build_embedded_text_prompt(convert_md, filename, detected.text), None
        if mode == "embedded_api":
            return prompting._build_embedded_text_prompt_api(convert_md, filename, detected.text)
        tmp_path = _tmp_for_case(filename, data)  # api_file
        return prompting._build_convert_prompt_api(
            convert_md, tmp_path, group=detected.group, file_type=detected.file_type
        )

    try:
        # 단발 호출(fallback=False) — 취소 체크·단계 표시·`_handle_engine_failure` 없음(현행 보존).
        text_result = llm_runner._run_llm_with_fallback(job_id, job, _build_prompt, fallback=False)
    except (ClaudeCliError, llm_engine_service.ApiEngineError, codex_adapter.CodexCliError) as exc:
        base = llm_engine_service.classify_engine_failure(engine, exc)
        new_kind = base.get("kind") or "other"
        outcome = "still_failing" if new_kind == original_kind else "failed_differently"
        return outcome, f"재현 결과: {_regression_kind_label(new_kind)}"

    try:
        payload = llm_output._parse_json_payload(text_result)
    except InvalidLlmOutputError:
        outcome = "still_failing" if original_kind == "invalid_output" else "failed_differently"
        return outcome, f"재현 결과: {_regression_kind_label('invalid_output')}"

    documents = payload.get("documents") if isinstance(payload, dict) else None
    if not isinstance(documents, list):
        outcome = "still_failing" if original_kind == "invalid_output" else "failed_differently"
        return outcome, f"재현 결과: {_regression_kind_label('invalid_output')}"

    source_text = (
        detected.text if detected.group in ("text", "docx", "xlsx") else source_match.extract_source_text(filename, data)
    )
    matcher = source_match.SourceMatcher(source_text)
    fabrication = False
    for raw in documents:
        norm, errors = import_service._validate_item(raw, strict=True)
        if errors or norm is None:
            continue
        warnings = import_service._item_warnings(norm, matcher=matcher, gate=True)
        if "fabrication_suspect" in warnings:
            fabrication = True

    if original_kind == "fabrication_suspect":
        # S20(F46, 검토 지적 ⑥) — 원본 정규화 텍스트가 짧으면(§4.17 ⑥ <200자 규칙)
        # `matcher.available=False`가 되어 전 항목이 `match_unavailable`로 떨어지고
        # `fabrication`은 항상 False로 남는다(대조를 시도조차 못 했을 뿐 "재발 없음"이
        # 아니다) — 이 상태를 `passed`로 오기록하면 R23 ③ 회귀 수치를 왜곡한다. 판정
        # 불가는 `unavailable`로 정직하게 기록한다(outcome 4종 계약은 그대로).
        if not matcher.available:
            return "unavailable", "원문 대조 불가(원본이 짧음) — 창작 의심 재발 여부를 판정할 수 없습니다"
        outcome = "passed" if not fabrication else "still_failing"
        detail_text = "창작 의심(fabrication_suspect) 재발" if fabrication else "창작 의심 재발 없음"
    else:
        outcome = "passed"
        detail_text = (
            "재변환 완료(창작 의심 신규 발견)" if fabrication else "재변환 완료(구조화 오류 없음)"
        )
    return outcome, detail_text


def _do_improve_regression_job(job_id: str, job: dict) -> dict:
    results: List[dict] = []
    case_ids: List[str] = job["_case_ids"]
    for i, case_id in enumerate(case_ids, start=1):
        # S22(F48 ②) — 사례별 순차 처리라 폴백 재시도 루프가 없다(§ 상단 설명 그대로) —
        # 취소는 다음 사례로 넘어가기 전에 확인해 조기 종료한다(이미 처리된 사례 결과는
        # 버리지 않는다 — `_process_job`이 그래도 전체를 폐기하지만, 부분 산출은 어차피
        # DB·preview에 기록되지 않는 검증 전용 잡이라 안전하다).
        job_runner.raise_if_cancelled(job)
        job_runner.set_phase(job_id, "llm_running", f"{i}/{len(case_ids)} — {case_id}")
        try:
            record = improve_service.get_case_or_404(case_id)
        except NotFoundError:
            results.append(
                {"case_id": case_id, "outcome": "unavailable", "detail": "사례 레코드를 찾을 수 없습니다"}
            )
            continue
        outcome, detail = _regression_run_case(job_id, job, record)
        # S22(검토 반영) — LLM 반환(_regression_run_case) 후에도 취소가 확정될 수 있으므로,
        # 사례 저장(append_regression) 직전에 다시 확인해 창을 좁힌다(위 applied_exam과
        # 동일한 근거 — 완료 승리 계약은 `_process_job`이 그대로 보존).
        job_runner.raise_if_cancelled(job)
        improve_service.append_regression(case_id, reg_id=job["_reg_id"], outcome=outcome)
        results.append({"case_id": case_id, "outcome": outcome, "detail": detail})
    return {"results": results}


def start_improve_regression_job(
    db: Session,
    *,
    reg_id: str,
    case_ids: List[str],
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    model: Optional[str] = None,
) -> str:
    """회귀 재검증 잡 시작(convert 잡 큐 재사용 — kind='improve_regression', 동시 1개)."""
    job_runner.purge_expired()
    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)

    job_id = f"irg_{uuid.uuid4().hex[:8]}"
    job = jobs_base._new_job_base(
        "improve_regression", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model
    )
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "_reg_id": reg_id,
            "_timeout": timeout_seconds,
            "_input_size": 0,
            "_case_ids": list(case_ids),
            # S22(F48 ①) — label 서버 합성(kind별 — 사례 수 수준, LLM 산출 미포함).
            "_label": f"반입 개선 회귀 재검증 — 사례 {len(case_ids)}건",
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    return job_id


def get_improve_regression_job(reg_id: str, job_id: str) -> dict:
    job_runner.purge_expired()
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
    if job is None or job["kind"] != "improve_regression" or job.get("_reg_id") != reg_id:
        raise NotFoundError(
            "회귀 재검증 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
        )
    return {
        "job_id": job_id,
        "status": job["status"],
        "result": job.get("result"),
        "error": job.get("error"),
        "error_info": job.get("_error_info"),
        "progress": job_runner.progress_snapshot(job),
    }
