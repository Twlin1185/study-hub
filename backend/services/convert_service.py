"""멀티 벤더 LLM 엔진 변환·재생성 (F23·F30·F34→F41, 계획서 §13-B, 설계 §4.10·§4.11·§4.17).

엔진: `claude-cli`(`claude -p --output-format stream-json`) · `claude-api`(anthropic SDK
스트리밍) · `codex-cli`(`codex exec --json -o` — 설계 §4.17 ④, 원본은 pypdf 추출 텍스트를
프롬프트에 삽입하는 경로만 지원). `engine` 파라미터(`auto` 또는 엔진 id, 기본 auto=
`settings:llm.priority` 우선순위 배열의 첫 available 엔진)로 선택한다. 잡은 인메모리 +
TTL(1시간)로 관리하며(서버 재시작 시 소실 허용 — 로컬 개인용), **동시 1개**만 실행되도록
전용 워커 스레드 1개가 큐를 순차 소비한다(convert·regenerate 공용).

오류는 항상 `services.llm_engine_service.classify_engine_failure`를 거쳐 구조화된
`error_info`로 변환된다 — 엔진 원문(JSON·스택트레이스)은 절대 사용자 응답에 노출하지
않는다(로그에만 남긴다).
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import io
import json
import logging
import os
import queue
import re
import subprocess
import sys
import threading
import types
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from sqlalchemy.orm import Session

import models
from database import BASE_DIR, SessionLocal
from exceptions import AppError, ConflictError, NotFoundError, ValidationAppError
from schemas.import_schema import PreviewResponse
from services import (
    applied_exam_service,
    category_path as category_path_mod,  # 매개변수명 category_path와 충돌 방지
    claude_cli_adapter,
    codex_adapter,
    doc_extract,
    document_service,
    fetch_service,
    fetch_source,
    format_detect,
    improve_service,  # import_run_service보다 먼저 — 이벤트 구독 등록 순서(수집 → 반입 건 훅) 고정
    import_run_service,
    import_service,
    job_runner,
    llm_engine_service,
    llm_output,
    llm_runner,
    net_safety,
    preview_store,
    prompt_store,
    settings_service,
    source_match,
    storage_paths,
    tag_rule_service,
)
from services.format_detect import DocParseFailedError, TooLargeError
from services.jobs import _base as jobs_base
from services.jobs import _prompting as prompting
from services.llm_output import InvalidLlmOutputError
from services.llm_runner import ClaudeCliError  # 재수출 — 같은 클래스 객체(`except` 절 동일성 유지)
from services.fetchers.base import (
    AdapterServiceError,
    FetchedExam,
    FetchedFile,
    ParseFailedError,
    UnsupportedFormatError,
)


JOB_TTL = job_runner.JOB_TTL  # V-R4 재수출(같은 값)

_LOGGER = logging.getLogger(__name__)

# stage-69(V3-05) — 잡 레지스트리·큐·워커·취소·일시정지·ETA는 `job_runner`로 이동했다.
# 아래는 테스트 패치 지점 보존(V-R4)용 **재수출·어댑터**다 — 상태 객체·클래스·상수는 같은 객체 재수출,
# 함수는 호출 시점에 `job_runner`로 넘기는 얇은 어댑터. V3-07에서 일괄 제거한다.
_JOBS: Dict[str, dict] = job_runner.JOBS
_JOBS_LOCK = job_runner.JOBS_LOCK
_QUEUE: "queue.Queue[str]" = job_runner.QUEUE
_QUEUE_RESUME_EVENT = job_runner.QUEUE_RESUME_EVENT
_JobCancelled = job_runner.JobCancelled  # V-R4: 같은 클래스 객체(`except`·`pytest.raises` 동일성)


class _ConvertServiceModule(types.ModuleType):
    """V-R4 임시 이음매(V3-07에서 제거) — `cs._CURRENT_JOB_ID = …` 직접 대입(test_job_center 11곳)을
    `job_runner`의 정본에 위임한다. 모듈 전역 복사본이 아니라 속성 위임이라 읽기·쓰기가 어긋나지 않는다."""

    @property
    def _CURRENT_JOB_ID(self) -> Optional[str]:
        return job_runner.current_job_id()

    @_CURRENT_JOB_ID.setter
    def _CURRENT_JOB_ID(self, value: Optional[str]) -> None:
        job_runner.set_current_job_id(value)


sys.modules[__name__].__class__ = _ConvertServiceModule


def _raise_if_cancelled(job: dict) -> None:
    job_runner.raise_if_cancelled(job)


# ---------------------------------------------------------------------------
# claude CLI 실행 — stream-json (S8, 잡 진행 가시화)
# ---------------------------------------------------------------------------
# claude CLI 인자 조립 정본 = `claude_cli_adapter.stream_args`(stage-67 G) — 같은 객체 재수출.
_claude_cli_args = claude_cli_adapter.stream_args


# ---------------------------------------------------------------------------
# 잡 진행 가시화 (S8, 설계 §4.11 progress) — phase/활동/usage/ETA
# ---------------------------------------------------------------------------
def _set_phase(job_id: str, phase: str, detail: Optional[str] = None) -> None:
    job_runner.set_phase(job_id, phase, detail)  # V-R4 어댑터


def _touch_activity(job_id: str, *, usage: Optional[Dict[str, Any]] = None) -> None:
    job_runner.touch_activity(job_id, usage=usage)  # V-R4 어댑터


_ETA_LOCK = job_runner.ETA_LOCK  # V-R4 재수출
_ETA_SAMPLES: Dict[str, List[Tuple[int, int]]] = job_runner.ETA_SAMPLES  # V-R4 재수출(같은 객체)
_ETA_MAX_SAMPLES = job_runner.ETA_MAX_SAMPLES


def _record_eta_sample(kind: str, size: int, duration_ms: int) -> None:
    job_runner.record_eta_sample(kind, size, duration_ms)  # V-R4 어댑터


def _estimate_eta_ms(kind: str, size: int) -> Optional[int]:
    return job_runner.estimate_eta_ms(kind, size)  # V-R4 어댑터


def _progress_snapshot(job: dict) -> dict:
    return job_runner.progress_snapshot(job)  # V-R4 어댑터


# ---------------------------------------------------------------------------
# 잡 큐 (convert·regenerate 공용, 동시 1개)
# ---------------------------------------------------------------------------
_TERMINAL_JOB_STATES = job_runner.TERMINAL_JOB_STATES  # V-R4 재수출


def _purge_expired_jobs() -> None:
    # V-R4 어댑터 — 자기 모듈 전역 `_JOBS`를 넘긴다(테스트가 이 이름을 새 dict로 바꿔 끼운다).
    job_runner.purge_expired(_JOBS)


def has_active_jobs() -> bool:
    # V-R4 어댑터 — `backup_service`가 부르는 공개 이름 유지 + 자기 모듈 전역 `_JOBS`를 넘긴다.
    return job_runner.has_active_jobs(_JOBS)


def _ensure_worker() -> None:
    job_runner.ensure_worker()  # V-R4 어댑터(`start_*`가 이 이름으로 부른다 — 테스트가 무력화하는 지점)


def _worker_loop() -> None:
    job_runner.worker_loop()  # V-R4 어댑터


def _run_hook_snapshot(job_id: str, job: dict) -> Optional[dict]:
    return job_runner.run_hook_snapshot(job_id, job)  # V-R4 어댑터


def _process_job(job_id: str) -> None:
    job_runner.process_job(job_id)  # V-R4 어댑터


# ---------------------------------------------------------------------------
# S22(F48 — 설계 §4.24) — 전역 잡 목록·취소·대기열 일시정지 (본체 = `job_runner`, 아래는 V-R4 어댑터)
# ---------------------------------------------------------------------------
def _terminate_process_tree(proc: subprocess.Popen) -> None:
    job_runner.terminate_process_tree(proc)  # V-R4 어댑터


def cancel_job(job_id: str) -> dict:
    return job_runner.cancel(job_id)  # 공개 이름 유지(라우터·테스트)


def dismiss_job(job_id: str) -> dict:
    return job_runner.dismiss(job_id)


def pause_queue() -> bool:
    return job_runner.pause()


def resume_queue() -> bool:
    return job_runner.resume()


def is_queue_paused() -> bool:
    return job_runner.is_paused()


def _job_list_status(job_id: str, job: dict, *, current_job_id: Optional[str]) -> str:
    return job_runner.job_list_status(job_id, job, current_job_id=current_job_id)  # V-R4 어댑터


def _job_ref(job: dict) -> dict:
    return job_runner.job_ref(job)  # V-R4 어댑터


def _job_list_item(job_id: str, job: dict, *, current_job_id: Optional[str]) -> dict:
    return job_runner.job_list_item(job_id, job, current_job_id=current_job_id)  # V-R4 어댑터


def list_jobs_overview() -> dict:
    return job_runner.list_overview()


def _register_job_proc(job_id: str, proc: Optional[subprocess.Popen]) -> None:
    job_runner.register_job_proc(job_id, proc)  # V-R4 어댑터(본체 = `job_runner`)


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
    _set_phase(job_id, "preparing")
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

    _set_phase(job_id, "parsing")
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
    _purge_expired_jobs()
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
    job_runner.submit(job_id, job, wake=_ensure_worker)
    return job_id


def get_answer_key_job(job_id: str) -> dict:
    _purge_expired_jobs()
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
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
        "progress": _progress_snapshot(job),
    }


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
    _set_phase(job_id, "preparing")
    text_result = llm_runner._run_llm_with_fallback(job_id, job, lambda engine: (job["_prompt"], None))

    _set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    items = _normalize_applied_exam_items(payload)

    # 검증 게이트 + 저장(잡 말미 한 트랜잭션) — 지연 import로 순환 의존을 피한다
    # (applied_exam_service가 모듈 최상단에서 이 모듈을 import하므로 역방향은 지연시킨다).
    # S22(검토 반영 — 취소 확정과 저장 사이의 창 봉합) — LLM 반환 후에도 취소가 확정될 수
    # 있으므로, DB 쓰기(finalize_generation) 직전에 다시 한 번 확인한다. 창을 "LLM 반환~
    # 저장"에서 "이 체크~저장"으로 좁힌다(완전한 원자성은 요구되지 않음 — 완료 승리 계약은
    # `_process_job`이 그대로 보존).
    _raise_if_cancelled(job)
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
    _purge_expired_jobs()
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
    job_runner.submit(job_id, job, wake=_ensure_worker)
    return job_id


def get_applied_exam_job(gen_id: str, job_id: str) -> dict:
    _purge_expired_jobs()
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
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
        "progress": _progress_snapshot(job),
    }


# ---------------------------------------------------------------------------
# 반입 개선 — 제안 생성 잡(S20 — F46, 설계 §4.22 ②, kind='improve_proposal')
#
# gen prepare(LLM 0 — improve_service.prepare_gen)가 프롬프트를 조립·저장해 두면, 이
# 잡은 그 프롬프트를 그대로 LLM에 보내고, 응답을 순수 JSON `{"proposals":[...]}`로
# 파싱한 뒤 improve_service의 검증 게이트(순수 함수)로 폐기·통과를 가른다. 통과 0건은
# 잡 실패(파일 무변경) — applied_exam_service.finalize_generation의 "전량 폐기" 전례.
# ---------------------------------------------------------------------------
def _do_improve_proposal_job(job_id: str, job: dict) -> dict:
    _set_phase(job_id, "preparing")
    text_result = llm_runner._run_llm_with_fallback(job_id, job, lambda engine: (job["_prompt"], None))

    _set_phase(job_id, "parsing")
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
    _purge_expired_jobs()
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
    job_runner.submit(job_id, job, wake=_ensure_worker)
    return job_id


def get_improve_proposal_job(gen_id: str, job_id: str) -> dict:
    _purge_expired_jobs()
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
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
        "progress": _progress_snapshot(job),
    }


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
        with _JOBS_LOCK:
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
        _raise_if_cancelled(job)
        _set_phase(job_id, "llm_running", f"{i}/{len(case_ids)} — {case_id}")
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
        _raise_if_cancelled(job)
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
    _purge_expired_jobs()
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
    job_runner.submit(job_id, job, wake=_ensure_worker)
    return job_id


def get_improve_regression_job(reg_id: str, job_id: str) -> dict:
    _purge_expired_jobs()
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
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
        "progress": _progress_snapshot(job),
    }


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
    from services import split_service

    _set_phase(job_id, "preparing")
    prompt = job["_prompt"]
    text_result = llm_runner._run_llm_with_fallback(job_id, job, lambda engine: (prompt, None))

    _set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    # 서버 결정론 검증(§4.25 "산출 검증 — LLM 불신") — 후보 집합 밖 오프셋은 여기서
    # `InvalidLlmOutputError`로 좁혀진다(신규 kind 아님 — 기존 invalid_output 재사용).
    chunks = split_service.apply_analyze_result(job["_split_id"], payload)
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
    from services import split_service

    _purge_expired_jobs()
    state = split_service.get_state_or_404(split_id)
    split_service.assert_analyze_not_running(split_id)  # 중복 시작 방지(409)
    prompt = split_service.build_analyze_prompt(state)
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
    job_runner.submit(job_id, job, wake=_ensure_worker)
    split_service.set_analyze_job(split_id, job_id)  # GET 상태 조회의 잡 참조(§4.11 재사용)
    return job_id


def get_split_analyze_job(job_id: str) -> dict:
    _purge_expired_jobs()
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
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
        "progress": _progress_snapshot(job),
    }
