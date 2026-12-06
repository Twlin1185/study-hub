"""반입(Import) 라우터 — 얇게 유지. 로직은 services/import_service.py."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import get_db
from schemas.answer_key import (
    AnswerKeyApplyRequest,
    AnswerKeyApplyResult,
    AnswerKeyProcessRequest,
    AnswerKeyProcessStart,
    AnswerKeyStatus,
    AnswerKeyUploadResult,
)
from schemas.import_schema import (
    CommitRequest,
    CommitResult,
    ExamContextRequest,
    PreviewMergeRequest,
    PreviewResponse,
)
from services import (
    answer_key_service,
    convert_service,
    import_run_service,
    import_service,
    tree_utils,
    upload_service,
)

router = APIRouter(prefix="/api/import", tags=["import"])


@router.post("/preview", response_model=PreviewResponse)
async def preview(
    file: UploadFile = File(..., description="반입 JSON 파일 (§8.2 규격)"),
    source_file: Optional[UploadFile] = File(
        None, description="원본 파일(선택) — sources/에 보관 + SHA-256 중복 감지"
    ),
    db: Session = Depends(get_db),
) -> PreviewResponse:
    json_bytes = await upload_service.read_upload_limited(file, convert_service.MAX_DOWNLOAD_BYTES)
    source_bytes: Optional[bytes] = None
    source_filename: Optional[str] = None
    if source_file is not None and source_file.filename:
        source_bytes = await upload_service.read_upload_limited(
            source_file, convert_service.MAX_DOWNLOAD_BYTES
        )
        source_filename = source_file.filename
    response = import_service.create_preview(
        db,
        json_bytes=json_bytes,
        source_filename=source_filename,
        source_bytes=source_bytes,
    )
    # S56(F63, 설계 §4.34 ②) — 사용자 변환 JSON 업로드 = `json_upload` run · 즉시 `review_ready`.
    json_name = file.filename or "반입 JSON"
    run_id = import_run_service.open_run(
        db,
        kind="json_upload",
        label=f"『{json_name}』 변환 JSON 반입",
        status="review_ready",
        source_name=json_name,
        event_message="변환 JSON을 올렸습니다 — 미리보기에서 검토하세요",
        event_detail={"preview_id": response.preview_id},
        summary=import_run_service.preview_summary(response.preview_id),
        preview_id=response.preview_id,
    )
    # 캐시된 응답 객체를 오염시키지 않도록 사본에만 run_id를 싣는다.
    return response.model_copy(update={"run_id": run_id})


@router.post("/commit", response_model=CommitResult)
def commit(req: CommitRequest, db: Session = Depends(get_db)) -> CommitResult:
    return import_service.commit_import(db, req)


@router.post("/preview/merge", response_model=PreviewResponse)
def merge_preview(req: PreviewMergeRequest, db: Session = Depends(get_db)) -> PreviewResponse:
    """분할 반입 조각 preview 병합(B2-2, 설계 §4.3·§4.25 추기) — 정적 경로이므로
    `GET /preview/{preview_id}`보다 먼저 선언해 경로 충돌을 피한다(메서드가 달라 실제
    충돌은 없지만 관례로 고정)."""
    return import_service.merge_previews(db, req.preview_ids)


@router.get("/preview/{preview_id}", response_model=PreviewResponse)
def get_preview(preview_id: str, db: Session = Depends(get_db)) -> PreviewResponse:
    """캐시된 미리보기 재조회 (설계 §4.3, S6) — convert 잡의 result_preview_id로 접근.
    S13(F40-①): 캐시 미스(TTL 만료·서버 재시작)면 `import/auto/` 보존본으로 복구한다."""
    return import_service.get_preview(db, preview_id)


@router.post("/preview/{preview_id}/exam-context", response_model=PreviewResponse)
def apply_exam_context(
    preview_id: str, req: ExamContextRequest, db: Session = Depends(get_db)
) -> PreviewResponse:
    """미리보기 시험 정보 입력(S63 — 설계 §4.36 ④) — 칸이 빈 기출 항목에만 적용 후 식별·제목·
    중복 판정을 다시 계산한 미리보기를 반환. 404 없음 · 409 커밋 완료분 · 422 형식."""
    return import_service.apply_exam_context(db, preview_id, req)


@router.get("/preview/{preview_id}/json")
def download_preview_json(preview_id: str) -> FileResponse:
    """보존된 반입 JSON 내려받기 (S13 F40-①, 설계 §4.3) — 최악의 경우에도 사용자가 파일을
    손에 쥐고 "반입 JSON 파일 선택" 경로로 이어갈 수 있게 하는 탈출구. 없으면 404."""
    path = import_service.preserved_json_path(preview_id)
    return FileResponse(
        path,
        media_type="application/json",
        filename=path.name,  # Content-Disposition: attachment
    )


# ---------------------------------------------------------------------------
# 답지·해설지 반입 (S18 — F44 ①, 설계 §4.20) — 로직은 services/answer_key_service.py
# ---------------------------------------------------------------------------
@router.post("/answer-key", response_model=AnswerKeyUploadResult)
async def upload_answer_key(
    file: UploadFile = File(..., description="답지·해설지 원본"),
    category_id: int = Form(...),
    db: Session = Depends(get_db),
) -> AnswerKeyUploadResult:
    """판별·추출만 수행(LLM 호출 0·비용 0). C군·판별 불가는 §3 에러(422)로 즉시 반환."""
    data = await upload_service.read_upload_limited(file, convert_service.MAX_DOWNLOAD_BYTES)
    filename = file.filename or "answer_key"
    result = answer_key_service.upload_answer_key(
        db, filename=filename, data=data, category_id=category_id
    )
    # S56(F63, 설계 §4.34 ②) — 답지 run(`answer_key` · `queued` · 범위 분류 경로 · 원 run 링크 0).
    run_id = import_run_service.open_run(
        db,
        kind="answer_key",
        label=f"『{filename}』 답지 가공",
        status="queued",
        source_name=filename,
        category_path=tree_utils.category_path(db, category_id) or None,
        event_message="답지를 올렸습니다 — 가공을 시작하세요",
        event_detail={"key_id": result.key_id, "category_id": category_id},
        answer_key_id=result.key_id,
    )
    return result.model_copy(update={"run_id": run_id})


@router.post(
    "/answer-key/{key_id}/process",
    response_model=AnswerKeyProcessStart,
    status_code=status.HTTP_202_ACCEPTED,
)
def process_answer_key(
    key_id: str, payload: AnswerKeyProcessRequest, db: Session = Depends(get_db)
) -> AnswerKeyProcessStart:
    """LLM 가공 잡 시작(convert 잡 큐 재사용 — kind='answer_key', 동시 1개)."""
    job_id = answer_key_service.start_processing(db, key_id, engine=payload.engine, model=payload.model)
    return AnswerKeyProcessStart(job_id=job_id)


@router.get("/answer-key/{key_id}", response_model=AnswerKeyStatus)
def get_answer_key(key_id: str, db: Session = Depends(get_db)) -> AnswerKeyStatus:
    """상태·미리보기 조회 — 서버 결정론 매칭 + 기계 검증(원문 대조·choices 번호 검증)."""
    return answer_key_service.get_status(db, key_id)


@router.post("/answer-key/{key_id}/apply", response_model=AnswerKeyApplyResult)
def apply_answer_key(
    key_id: str, payload: AnswerKeyApplyRequest, db: Session = Depends(get_db)
) -> AnswerKeyApplyResult:
    """선택 문항만 병합(유일한 병합 쓰기 경로) — 빈 필드만 채움, 멱등."""
    return answer_key_service.apply_answer_key(db, key_id, payload.document_ids)
