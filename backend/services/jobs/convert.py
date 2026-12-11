"""convert 잡(파일·URL → LLM → 반입 preview) — kind `convert` (stage-71 V3-07 PR-E). 분할 전 단일 서비스 모듈에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

import database
from exceptions import NotFoundError, ValidationAppError
from schemas.import_schema import PreviewResponse
from services import fetch_source, format_detect, import_service, improve_service, job_runner, llm_output, llm_runner, storage_paths
from services import category_path as category_path_mod
from services.jobs import _base as jobs_base
from services.jobs import _prompting as prompting


def _do_convert(job_id: str, job: dict) -> dict:
    if job.get("_url"):
        job_runner.set_phase(job_id, "downloading", job["_url"])
        filename, data, _content_type = fetch_source._download_source_url(
            job["_url"], on_activity=lambda: job_runner.touch_activity(job_id)
        )
        tmp_path = jobs_base._write_tmp_file(job_id, filename, data)
        with job_runner.JOBS_LOCK:
            job["_tmp_path"] = str(tmp_path)
            job["_source_filename"] = filename
            job["_input_size"] = len(data)

    job_runner.set_phase(job_id, "preparing")
    # S20(F46, 설계 §4.22 ③ "사례집 주입") — convert.md 전문 + (있으면) convert.cases.md
    # "부속 사례집" 섹션. convert·fetch 공통 경로 1곳(중복 구현 금지).
    convert_md = improve_service.load_convert_prompt_with_casebook()
    tmp_path = Path(job["_tmp_path"]) if job.get("_tmp_path") else None
    if tmp_path is None:
        raise ValidationAppError("변환할 원본 파일이 없습니다")

    source_bytes = jobs_base._read_job_source(job)
    source_filename = job.get("_source_filename") or tmp_path.name

    # S16(F42): 반입 파일 판별(§4.18 ①②③) — 미지원·판별 불가·상한 초과는 여기서 예외로
    # 종료된다(조용한 스킵 금지). 통과분만 아래에서 프롬프트로 조립된다.
    detected = format_detect._detect_import_format(source_filename, source_bytes)
    with job_runner.JOBS_LOCK:
        if detected.notes:
            job["_notes"] = list(job.get("_notes") or []) + detected.notes
        # S16 검토 8: LLM 사용량 사전 안내(ETA 표본)를 텍스트 기준으로 정확화 — A·B군은
        # 실제 LLM에 들어가는 추출·디코드 텍스트 길이, pdf·image는 기존대로 원본 바이트.
        job["_input_size"] = format_detect._detection_input_size(detected, job.get("_input_size") or 0)

    # S13(F40-③): 사용자가 지정한 분류 경로가 있으면 사이트 반입과 **같은 지시 생성기**로
    # "suggest_categories는 정확히 이 경로 하나로 고정" 지시를 붙인다(설계 §4.11).
    directives = prompting._manual_category_directives(job.get("_category_path"))
    suffix = f"\n\n{directives}" if directives else ""

    def _build_prompt(engine: str) -> Tuple[str, Optional[List[dict]]]:
        mode = prompting._source_attach_mode(engine, detected.group)
        if mode == "cli_path":
            # cp949 재인코딩 tmp는 CLI가 **실제로 선택됐을 때만** 만든다(codex·api는
            # detected.text를 직접 쓰므로 불필요 — S16 검토 9, 지연 생성 + 캐시).
            cli_path = tmp_path
            if detected.group == "text" and detected.encoding == "cp949":
                cli_path = jobs_base._ensure_cli_recoded_tmp(job_id, job, source_filename, detected.text)
            return prompting._build_convert_prompt_cli(convert_md, cli_path) + suffix, None
        if mode == "codex_extract":
            return prompting._build_convert_prompt_codex(convert_md, tmp_path, group=detected.group) + suffix, None
        if mode == "embedded":
            # B군(docx/xlsx)은 Read 도구로 못 읽으므로 3엔진 공통으로 추출 텍스트를
            # 프롬프트에 직접 삽입한다(§4.18 ④ — 결정표가 embedded로 보낸다) — A군은 기존대로 파일 경로 전달.
            return prompting._build_embedded_text_prompt(convert_md, source_filename, detected.text) + suffix, None
        if mode == "embedded_api":
            prompt_text, blocks = prompting._build_embedded_text_prompt_api(convert_md, source_filename, detected.text)
        else:  # api_file
            prompt_text, blocks = prompting._build_convert_prompt_api(
                convert_md, tmp_path, group=detected.group, file_type=detected.file_type
            )
        return prompt_text + suffix, blocks

    text_result = llm_runner._run_llm_with_fallback(job_id, job, _build_prompt)

    job_runner.set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    json_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    job_runner.set_phase(job_id, "preview_building")
    # S16: 이 잡의 판별·추출 결과가 곧 원문 대조 소재다(§4.17 ⑥ 재사용) — A군(cp949 포함)·
    # B군(docx/xlsx)은 `create_preview`가 다시 추출하지 않도록 잡당 계산한 텍스트를 그대로
    # 넘긴다(pdf·image·utf-8 텍스트는 기존대로 create_preview가 자체 추출).
    source_text_for_match = detected.text if detected.group in ("text", "docx", "xlsx") else None
    # S23(F49, 설계 §4.25 "조각 convert 투입 세칙") — `skip_source_save`(분할 조각 전용)면
    # `create_preview`에 원본 바이트·파일명을 넘기지 않는다 — 넘기면 `create_preview`가 이
    # 조각 텍스트를 **새 원본**으로 sources/에 저장해 버려 "원본 재저장 금지"를 어긴다.
    # 원문 대조(`gate=True`)는 `source_text_for_match`(이 조각 자신의 텍스트)로 계속 동작한다.
    skip_source_save = bool(job.get("_skip_source_save"))
    # 세션 팩토리는 호출 시점에 `database.SessionLocal`로 읽는다(테스트 격리 — conftest가 `database.SessionLocal`을 패치 · `job_store`와 같은 방식)
    db = database.SessionLocal()
    try:
        preview: PreviewResponse = import_service.create_preview(
            db,
            json_bytes=json_bytes,
            source_filename=None if skip_source_save else job.get("_source_filename"),
            source_bytes=None if skip_source_save else jobs_base._read_job_source(job),
            # S13(F40-①): LLM 비용을 치른 산출 JSON을 import/auto/에 보존해
            # TTL 만료·서버 재시작 뒤에도 복구할 수 있게 한다(설계 §4.3).
            preserve=True,
            # S15(F41): 변환 파이프라인 산출물 — 신뢰 게이트(원문 대조·answer_source)와
            # §8.2 v1.1 강화 검증을 적용한다(설계 §4.17 ⑤·⑥).
            gate=True,
            strict=True,
            source_text=source_text_for_match,
        )
    finally:
        db.close()
    return {"result_preview_id": preview.preview_id}


def start_convert_job(
    *,
    db: Session,
    upload_filename: str,
    upload_bytes: bytes,
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    category_path: Optional[str] = None,
    model: Optional[str] = None,
    label: Optional[str] = None,
    skip_source_save: bool = False,
    split_id: Optional[str] = None,
    split_chunk_ids: Optional[List[str]] = None,
    run_id: Optional[int] = None,
    split_chunk_index: Optional[int] = None,
) -> str:
    """S23(F49, 설계 §4.25) — `label`·`skip_source_save`·`split_id`·`split_chunk_ids`는
    분할 반입의 조각 투입(`split_service.enqueue_split`) 전용 확장(기본값은 기존 호출부
    전부와 완전히 동일하게 동작 — 값 추가만, 이 함수의 기존 계약은 불변).

    `skip_source_save=True`면 이 조각 텍스트를 **새 원본으로 sources/에 저장하지 않는다**
    (§4.25 "조각 잡은 원본을 재저장하지 않는다" — 원본은 분할 시작 시 이미 1회 저장됐다).
    `label`이 주어지면 잡 목록 라벨을 그 값으로 쓴다(기본은 기존 파일명 라벨)."""
    job_runner.purge_expired()
    category_path = category_path_mod.normalize_category_path(category_path)
    if not storage_paths.CONVERT_PROMPT_PATH.exists():
        raise ValidationAppError(
            "prompts/convert.md 프롬프트 파일을 찾을 수 없습니다",
            detail={"path": str(storage_paths.CONVERT_PROMPT_PATH)},
        )
    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)

    storage_paths.CONVERT_TMP_DIR.mkdir(exist_ok=True)
    job_id = f"cvt_{uuid.uuid4().hex[:8]}"
    tmp_path = storage_paths.CONVERT_TMP_DIR / f"{job_id}_{storage_paths._safe_name(upload_filename)}"
    tmp_path.write_bytes(upload_bytes)

    job = jobs_base._new_job_base("convert", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model)
    if pre_fallback:
        job["_fallback_used"] = True  # 사전 자동 전환 — 런타임 재전환(원 엔진 복귀) 낭비 방지
    job.update(
        {
            "_timeout": timeout_seconds,
            "_source_filename": upload_filename,
            "_tmp_path": str(tmp_path),
            "_input_size": len(upload_bytes),
            "_category_path": category_path,
            # S22(F48 ①) — label 서버 합성(kind별 — 파일명 수준, LLM 산출 미포함).
            "_label": label or f"『{upload_filename}』 변환",
            # S23(F49, §4.25 조각 convert 투입 세칙) — 원본 재저장 금지 플래그 + 참조만
            # 보유(잡 목록·복원 계약은 불변 — `_job_ref`가 이 값을 노출하지 않는다).
            "_skip_source_save": skip_source_save,
            "_split_id": split_id,
            "_split_chunk_ids": list(split_chunk_ids) if split_chunk_ids else None,
            # S56(F63) — 반입 건 연결 + 분할 조각 순번(카드 "조각 k/N" · 1부터).
            "_run_id": run_id,
            "_split_chunk_index": split_chunk_index,
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    return job_id


def start_convert_job_from_url(
    *,
    db: Session,
    url: str,
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    category_path: Optional[str] = None,
    model: Optional[str] = None,
    run_id: Optional[int] = None,
) -> str:
    """URL 반입(F35 1단계) — 다운로드도 워커에서 수행(요청 스레드 블로킹 금지),
    phase='downloading'부터 잡으로 처리한다."""
    job_runner.purge_expired()
    category_path = category_path_mod.normalize_category_path(category_path)
    if not storage_paths.CONVERT_PROMPT_PATH.exists():
        raise ValidationAppError(
            "prompts/convert.md 프롬프트 파일을 찾을 수 없습니다",
            detail={"path": str(storage_paths.CONVERT_PROMPT_PATH)},
        )
    if not url or not url.strip():
        raise ValidationAppError("url이 비어 있습니다")
    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)

    job_id = f"cvt_{uuid.uuid4().hex[:8]}"
    job = jobs_base._new_job_base("convert", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model)
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "_timeout": timeout_seconds,
            "_url": url.strip(),
            "_phase": "downloading",
            "_phase_detail": url.strip(),
            "_category_path": category_path,
            # S22(F48 ①) — label 서버 합성(kind별 — URL을 파일명 대체 수준으로 표기).
            "_label": f"『{url.strip()}』 변환",
            "_run_id": run_id,  # S56(F63)
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    return job_id


def get_convert_job(job_id: str) -> dict:
    job_runner.purge_expired()
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
        # 사이트 반입(kind='fetch')도 같은 규격으로 이 엔드포인트에서 조회한다(설계 §4.13).
        if job is None or job["kind"] not in ("convert", "fetch"):
            raise NotFoundError(
                "변환 작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
            )
        result = job.get("result") or {}
        return {
            "job_id": job_id,
            "status": job["status"],
            "result_preview_id": result.get("result_preview_id"),
            # S14: 부가 안내(사이트 반입에서 대표 외 원본도 저장한 경우). 기본은 빈 배열.
            "notes": list(job.get("_notes") or []),
            "error": job.get("error"),
            "error_info": job.get("_error_info"),
            "progress": job_runner.progress_snapshot(job),
        }
