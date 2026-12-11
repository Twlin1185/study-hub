"""사이트 반입 잡 — kind `fetch` (stage-71 V3-07 PR-E). 분할 전 단일 서비스 모듈에서 옮겨 왔다 — 본문 무변(바뀐 것은 접두·import뿐).

kind 모듈 간 import 0.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

import database
from exceptions import ValidationAppError
from schemas.import_schema import PreviewResponse
from services import format_detect, import_service, improve_service, job_runner, llm_engine_service, llm_output, llm_runner, storage_paths
from services.fetchers import registry as fetch_registry
from services.fetchers.base import FetchedExam, FetchedFile, ParseFailedError
from services.jobs import _base as jobs_base
from services.jobs import _prompting as prompting


# ---------------------------------------------------------------------------
# 사이트 반입(F35-2, 설계 §4.13) — 어댑터 수집 → (파일 또는 구조화 문항) → convert 재사용
# ---------------------------------------------------------------------------
def _save_fetch_images(job_id: str, questions, client) -> None:
    """FetchedExam 그림 문제 이미지: 어댑터 스로틀로 다운로드 → sources/images/ 저장 →
    각 문항.images를 로컬 Markdown 경로로 치환(원본 불변 규칙 — 새 파일만 생성)."""
    storage_paths.SOURCES_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    for q in questions:
        local_links: List[str] = []
        for url in list(q.images or []):
            try:
                data, ctype, _name = client.get_bytes(url)
            except Exception:  # noqa: BLE001 - 이미지 하나 실패가 회차 전체를 막지 않는다
                continue
            ext = {
                "image/png": "png",
                "image/jpeg": "jpg",
                "image/gif": "gif",
                "image/webp": "webp",
            }.get((ctype or "").lower(), "png")
            digest = hashlib.sha256(data).hexdigest()[:16]
            fname = f"{digest}.{ext}"
            path = storage_paths.SOURCES_IMAGES_DIR / fname
            if not path.exists():
                path.write_bytes(data)
            local_links.append(f"/images/{fname}")  # 절대 경로 — main.py GET /images/{filename}가 서빙
            job_runner.touch_activity(job_id)
        q.images = local_links


def _fetched_exam_to_text(fetched: FetchedExam) -> str:
    """구조화 문항 배열을 LLM 프롬프트용 구조화 텍스트로 직렬화."""
    parts = [f"# {fetched.cert_name} {fetched.exam_label} ({fetched.exam_key})", ""]
    for q in fetched.questions:
        parts.append(f"## {q.no}번")
        if q.subject:  # S12 — 과목 구분(태그 제안 소재)
            parts.append(f"과목: {q.subject}")
        parts.append(q.stem)
        for i, choice in enumerate(q.choices, start=1):
            parts.append(f"{i}) {choice}")
        for link in q.images or []:
            parts.append(f"![그림]({link})")
        if q.answer:
            parts.append(f"정답: {q.answer}")
        if q.explanation:
            parts.append(f"해설: {q.explanation}")
        parts.append("")
    return "\n".join(parts)


def _do_fetch(job_id: str, job: dict) -> dict:
    job_runner.set_phase(job_id, "fetching", job.get("_fetch_source_url"))
    adapter = fetch_registry.get_adapter(job["_adapter_id"])
    if adapter is None:
        raise ParseFailedError("등록되지 않은 어댑터입니다", detail={"adapter": job["_adapter_id"]})
    client = fetch_registry.new_client(on_activity=lambda: job_runner.touch_activity(job_id))
    # FB-49 — job["_exam_ref"] = 사이트 게시물 키(어댑터가 쓰는 회차 식별자) — `documents.exam_ref`(시험 식별)와 무관
    fetched = adapter.fetch_exam(
        job["_cert_ref"], job["_exam_ref"], client, on_activity=lambda: job_runner.touch_activity(job_id)
    )
    exam_key_override = job.get("_exam_key_override")
    if exam_key_override:
        # fetch/exams가 반환한 키로 덮어써 목록 표기·분류 경로·imported 판정을 일치시킨다
        # (설계 §4.13 — S13 단일 어댑터에서는 목록 키와 수집 키가 같아 사실상 항등 전달이지만,
        # 계약·프론트 호출 형태를 유지하기 위해 파라미터를 남긴다).
        fetched.exam_key = exam_key_override

    # S20(F46, 설계 §4.22 ③ "사례집 주입") — convert.md 전문 + (있으면) convert.cases.md
    # "부속 사례집" 섹션. convert·fetch 공통 경로 1곳(중복 구현 금지).
    convert_md = improve_service.load_convert_prompt_with_casebook()

    if isinstance(fetched, FetchedFile):
        job_runner.set_phase(job_id, "preparing")
        tmp_path = jobs_base._write_tmp_file(job_id, fetched.filename, fetched.data)
        with job_runner.JOBS_LOCK:  # FB-56 ⓐ — 판별이 예외를 내도 이 파일이 잡 종료 때 정리되도록 정리 목록에 먼저 올린다(`_tmp_path` 기록 시점은 그대로 · 판별 성공 시 같은 잠금 안에서 `_tmp_path`로 옮긴다(`[S75]` FB-58 ⓓ — 중복 0))
            job["_extra_tmp_paths"] = list(job.get("_extra_tmp_paths") or []) + [str(tmp_path)]
        # S16(F42 §4.18 ②-4 v1.19): file_mode 대표 파일도 convert와 같은 단일 판별 게이트를
        # 통과한다 — qnet은 현재 항상 PDF만 넘기므로(어댑터 자체 `_magic_ok` 선행 검사)
        # 실동작 변화는 없지만, 판별 계층이 전 경로 공통이 되도록 구조를 완성한다. 여기서
        # 발생하는 예외는 job_kind='fetch'로 분류돼 §4.11 alternatives 기존 기본값을 그대로
        # 쓴다(§4.18 ⑥ v1.19의 `alternatives=[]` 특례는 convert 잡 한정 — 건드리지 않는다).
        detected = format_detect._detect_import_format(fetched.filename, fetched.data)
        with job_runner.JOBS_LOCK:
            # S14: 대표 파일 외 원본 확보 소표기(예: 도면 묶음 ZIP) — 성공 응답의 notes.
            job["_notes"] = list(getattr(fetched, "extra_notes", []) or []) + list(detected.notes)
            job["_tmp_path"] = str(tmp_path)
            job["_extra_tmp_paths"] = [p for p in (job.get("_extra_tmp_paths") or []) if p != str(tmp_path)]
            job["_source_filename"] = fetched.filename
            # S16 검토 8: 추출 텍스트가 있으면(text/docx/xlsx) 그 길이를, 없으면(pdf/image —
            # qnet 실사용 경로) 원본 바이트 길이를 ETA 표본 기준으로 쓴다.
            job["_input_size"] = format_detect._detection_input_size(detected, len(fetched.data))
        directives = prompting._fetch_directives(fetched, cli=job["_engine"] == llm_engine_service.ENGINE_CLAUDE_CLI)
        file_mode = True
        # 판별 계층이 이미 텍스트를 갖고 있으면(text/docx/xlsx) 재추출 없이 그대로 원문
        # 대조 소재로 쓴다(§4.17 ⑥) — pdf/image는 기존대로 create_preview가 자체 추출.
        source_text_for_match = detected.text if detected.group in ("text", "docx", "xlsx") else None
    elif isinstance(fetched, FetchedExam):
        job_runner.set_phase(job_id, "fetching", "이미지 다운로드")
        _save_fetch_images(job_id, fetched.questions, client)
        job_runner.set_phase(job_id, "preparing")
        structured = _fetched_exam_to_text(fetched)
        directives = prompting._fetch_directives(fetched, cli=False) + "\n\n## 원본(구조화 텍스트)\n\n" + structured
        with job_runner.JOBS_LOCK:
            job["_input_size"] = len(structured.encode("utf-8"))
        file_mode = False
        # S15: 이 경로는 원본 파일이 없다 — 어댑터가 만든 구조화 텍스트가 곧 원본이므로
        # 그대로 원문 대조 소재로 넘긴다(설계 §4.17 ⑥).
        source_text_for_match = structured
    else:  # pragma: no cover - 인터페이스 위반
        raise ParseFailedError("어댑터가 알 수 없는 결과를 반환했습니다")

    def _build_prompt(engine: str) -> Tuple[str, Optional[List[dict]]]:
        if file_mode:
            tmp_path = Path(job["_tmp_path"])
            # S16(F42 §4.18 ②-4): 판별 계층(`detected`) 결과로 pdf/image를 가른다 —
            # 확장자 재분기 없음(단일 게이트). qnet은 현재 항상 pdf만 이 경로에 온다.
            if engine == llm_engine_service.ENGINE_CLAUDE_CLI:
                prompt = prompting._build_convert_prompt_cli(convert_md, tmp_path) + "\n\n" + directives
                return prompt, None
            elif engine == llm_engine_service.ENGINE_CODEX_CLI:
                prompt = (
                    prompting._build_convert_prompt_codex(convert_md, tmp_path, group=detected.group)
                    + "\n\n"
                    + directives
                )
                return prompt, None
            else:
                prompt_text, blocks = prompting._build_convert_prompt_api(
                    convert_md, tmp_path, group=detected.group, file_type=detected.file_type
                )
                return prompt_text + "\n\n" + directives, blocks
        else:
            prompt = f"{convert_md}\n\n---\n\n{directives}\n\n최종 출력은 순수 JSON 객체 하나만."
            return prompt, None

    text_result = llm_runner._run_llm_with_fallback(job_id, job, _build_prompt)

    job_runner.set_phase(job_id, "parsing")
    payload = llm_output._parse_json_payload(text_result)
    json_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    job_runner.set_phase(job_id, "preview_building")
    # 세션 팩토리는 호출 시점에 `database.SessionLocal`로 읽는다(테스트 격리 — conftest가 `database.SessionLocal`을 패치 · `job_store`와 같은 방식)
    db = database.SessionLocal()
    try:
        preview: PreviewResponse = import_service.create_preview(
            db,
            json_bytes=json_bytes,
            source_filename=job.get("_source_filename"),
            source_bytes=jobs_base._read_job_source(job),
            # S13(F40-①): LLM 비용을 치른 산출 JSON을 import/auto/에 보존해
            # TTL 만료·서버 재시작 뒤에도 복구할 수 있게 한다(설계 §4.3).
            preserve=True,
            # S15(F41): 사이트 반입도 같은 변환 파이프라인 — 신뢰 게이트 공통 적용
            # (설계 §4.17 ⑤·⑥ "전 엔진·전 경로 공통").
            gate=True,
            strict=True,
            source_text=source_text_for_match,
        )
    finally:
        db.close()
    return {"result_preview_id": preview.preview_id}


def start_fetch_job(
    *,
    db: Session,
    adapter_id: str,
    cert_ref: str,
    exam_ref: str,
    source_url: Optional[str] = None,
    engine: str = "auto",
    timeout_seconds: int = jobs_base.DEFAULT_TIMEOUT_SECONDS,
    exam_key: Optional[str] = None,
    model: Optional[str] = None,
    run_id: Optional[int] = None,
) -> str:
    """사이트 반입 잡(kind='fetch') 시작 — convert 잡 큐 재사용(동시 1개). 진행·결과 조회는
    기존 `GET /api/convert/{job_id}`. phase는 'fetching'부터 시작한다(설계 §4.13)."""
    job_runner.purge_expired()
    if not storage_paths.CONVERT_PROMPT_PATH.exists():
        raise ValidationAppError(
            "prompts/convert.md 프롬프트 파일을 찾을 수 없습니다", detail={"path": str(storage_paths.CONVERT_PROMPT_PATH)}
        )
    if fetch_registry.get_adapter(adapter_id) is None:
        raise ValidationAppError("등록되지 않은 어댑터입니다", detail={"adapter": adapter_id})
    if not cert_ref or not exam_ref:
        raise ValidationAppError("cert_ref·exam_ref가 필요합니다")

    resolved_engine, selected_model, pre_fallback = jobs_base._resolve_engine_and_model(db, engine, model)

    job_id = f"ftc_{uuid.uuid4().hex[:8]}"
    job = jobs_base._new_job_base("fetch", resolved_engine=resolved_engine, requested_engine=engine, model=selected_model)
    if pre_fallback:
        job["_fallback_used"] = True
    job.update(
        {
            "_timeout": timeout_seconds,
            "_adapter_id": adapter_id,
            "_cert_ref": cert_ref,
            "_exam_ref": exam_ref,
            "_fetch_source_url": source_url,
            "_exam_key_override": exam_key,
            "_phase": "fetching",
            "_phase_detail": source_url,
            # S22(F48 ①) — label 서버 합성(kind별 — 회차 라벨 수준. 완료 후 상세 회차명은
            # 미리보기에서 확인 — 목록은 조회 시점에 확정 가능한 값만 쓴다, LLM 0·DB 0 유지).
            "_label": f"『{cert_ref} {exam_ref}』 사이트 반입",
            "_run_id": run_id,  # S56(F63)
        }
    )
    job_runner.submit(job_id, job, wake=job_runner.ensure_worker)
    return job_id
