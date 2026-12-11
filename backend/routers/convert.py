"""멀티 벤더 LLM 엔진 변환 라우터 (F23·F34·F35-1→F41, 설계 §4.10·§4.11·§4.17).

`POST /api/convert`는 multipart `file` **또는** `url`(폼 필드 혹은 JSON 바디)을 받는다.
`engine`(`auto` 또는 등록 엔진 id, legacy `cli|api` 별칭도 허용, 기본 auto)도 폼 필드/JSON
바디로 함께 받을 수 있다.
S13(F40-③): 선택 파라미터 `category_path`(예 "품질경영기사/필기/2022년 2회") — 지정 시
LLM에 "모든 문항의 suggest_categories를 이 경로 하나로 고정" 지시를 넣는다(설계 §4.11).
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from starlette import status

from database import get_db
from exceptions import ValidationAppError
from schemas.convert import ConvertJobStart, ConvertJobStatus
from services import category_path as category_path_mod  # 함수 지역변수 `category_path`와 충돌 방지
from services import fetch_source, import_run_service, llm_engine_service, upload_service
from services.jobs import convert as convert_job

router = APIRouter(prefix="/api/convert", tags=["convert"])

# 'auto' + 등록 엔진 id + legacy 별칭('cli'|'api') — 별칭은 읽기 시에만 매핑되므로 여기서는
# 값 검증만 하고 정규화는 resolve_engine에 맡긴다(설계 §4.17 ③, 422 아님).
_ENGINE_CHOICES = ("auto", *llm_engine_service.ENGINE_REGISTRY.keys(), "cli", "api")


@router.post("", response_model=ConvertJobStart, status_code=status.HTTP_202_ACCEPTED)
async def start_convert(request: Request, db: Session = Depends(get_db)) -> ConvertJobStart:
    """multipart(`file` 업로드) 또는 JSON/폼(`url`) 중 하나로 변환 잡을 시작한다.
    url이면 다운로드도 워커에서 처리한다(phase='downloading'부터 잡으로 관리 — 요청
    스레드를 블로킹하지 않는다)."""
    content_type = request.headers.get("content-type", "")
    url: Optional[str] = None
    engine = "auto"
    model: Optional[str] = None  # S22(F48 ④·ⓒ) — 요청 단위 모델 오버라이드(선택)
    upload_filename: Optional[str] = None
    upload_bytes: Optional[bytes] = None
    category_path: Optional[str] = None  # S13(F40-③) — 선택, 파일·URL 공통

    if content_type.startswith("multipart/form-data") or content_type.startswith(
        "application/x-www-form-urlencoded"
    ):
        form = await upload_service.parse_form_limited(request, fetch_source.MAX_DOWNLOAD_BYTES)
        engine = str(form.get("engine") or "auto")
        raw_model = form.get("model")
        model = raw_model if isinstance(raw_model, str) and raw_model.strip() else None
        raw_url = form.get("url")
        url = raw_url if isinstance(raw_url, str) and raw_url.strip() else None
        raw_path = form.get("category_path")
        category_path = raw_path if isinstance(raw_path, str) else None
        file_field = form.get("file")
        if file_field is not None and hasattr(file_field, "read"):
            upload_filename = file_field.filename
            upload_bytes = await file_field.read()
    elif content_type.startswith("application/json"):
        payload = await upload_service.read_json_body(request)
        if not isinstance(payload, dict):
            raise ValidationAppError("요청 본문은 JSON 객체여야 합니다")
        raw_url = payload.get("url")
        url = raw_url if isinstance(raw_url, str) and raw_url.strip() else None
        engine = str(payload.get("engine") or "auto")
        raw_model = payload.get("model")
        if raw_model is not None and not isinstance(raw_model, str):
            raise ValidationAppError("model은 문자열이어야 합니다", detail={"model": raw_model})
        model = raw_model
        raw_path = payload.get("category_path")
        if raw_path is not None and not isinstance(raw_path, str):
            raise ValidationAppError(
                "category_path는 문자열이어야 합니다", detail={"category_path": raw_path}
            )
        category_path = raw_path
    else:
        raise ValidationAppError(
            "지원하지 않는 요청 형식입니다(multipart/form-data 또는 application/json만 허용)",
            detail={"content_type": content_type or None},
        )

    if engine not in _ENGINE_CHOICES:
        raise ValidationAppError(
            f"engine은 {'|'.join(_ENGINE_CHOICES)} 중 하나여야 합니다", detail={"engine": engine}
        )

    # 분류 경로는 잡 생성 전에 검증한다 — 위반이면 파일 저장·큐 투입 없이 즉시 422(설계 §4.11).
    category_path = category_path_mod.normalize_category_path(category_path)

    # S56(F63, 설계 §4.34 ②) — 반입 건(run)을 먼저 열고 잡에 `_run_id`를 심는다(응답 run_id 가산).
    if url:
        clean_url = url.strip()
        job_id, run_id = import_run_service.start_with_run(
            db,
            lambda rid: convert_job.start_convert_job_from_url(
                db=db, url=url, engine=engine, category_path=category_path, model=model, run_id=rid
            ),
            kind="convert_url",
            label=f"『{clean_url}』 변환",
            status="queued",
            source_url=clean_url,
            category_path=category_path,
        )
    elif upload_bytes:
        if not upload_filename:
            raise ValidationAppError("업로드 파일명이 비어 있습니다")
        job_id, run_id = import_run_service.start_with_run(
            db,
            lambda rid: convert_job.start_convert_job(
                db=db,
                upload_filename=upload_filename,
                upload_bytes=upload_bytes,
                engine=engine,
                category_path=category_path,
                model=model,
                run_id=rid,
            ),
            kind="convert_file",
            label=f"『{upload_filename}』 변환",
            status="queued",
            source_name=upload_filename,
            category_path=category_path,
        )
    else:
        raise ValidationAppError("file 업로드 또는 url 중 하나가 필요합니다")

    return ConvertJobStart(job_id=job_id, run_id=run_id)


@router.get("/{job_id}", response_model=ConvertJobStatus)
def get_convert_status(job_id: str) -> ConvertJobStatus:
    return ConvertJobStatus(**convert_job.get_convert_job(job_id))
