"""잡 레코드·임시 파일·실패 분류 — `services/jobs` 공용(stage-71 V3-07 PR-D). 분할 전 단일 서비스 모듈에서 옮겨 왔다(본문 무변).

kind 모듈을 import하지 않는다. **이 패키지의 유일한 삭제 지점**(`_cleanup_job_tmp`) = 불변 검사 `fs-mutate` 기준선 항목.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sqlalchemy.orm import Session

from exceptions import AppError
from services import codex_adapter, job_runner, llm_engine_service, llm_output, llm_runner, storage_paths
from services.fetchers.base import AdapterServiceError, ParseFailedError
from services.format_detect import DocParseFailedError, TooLargeError
from services.llm_output import InvalidLlmOutputError
from services.llm_runner import ClaudeCliError

_LOGGER = logging.getLogger(__name__)


DEFAULT_TIMEOUT_SECONDS = 600  # 기본 10분 (지시서)


def _write_tmp_file(job_id: str, filename: str, data: bytes) -> Path:
    storage_paths.CONVERT_TMP_DIR.mkdir(exist_ok=True)
    tmp_path = storage_paths.CONVERT_TMP_DIR / f"{job_id}_{storage_paths._safe_name(filename)}"
    tmp_path.write_bytes(data)
    return tmp_path


def _classify_job_failure(exc: Exception, job: dict, job_id: str) -> dict:
    """`job_runner.configure(classify_failure=…)`로 주입되는 실패 분류 — 이동 전 `_process_job` 실패 가지의
    예외 종류별 분기(순서·메시지·로그 문구·로거 이름 무변). `_JOBS_LOCK` 아래에서 호출된다.
    반환 = `{"error", "error_info", "raw_output"}`. (`job_id`는 미분류 예외 로그 문구용 — 지시서 시그니처
    `fn(exc, job)`에 로그 문구 무변을 위해 1개 추가.)"""
    if isinstance(exc, (ClaudeCliError, llm_engine_service.ApiEngineError, codex_adapter.CodexCliError)):
        # 엔진 원문(CLI stderr·anthropic 예외 문자열)은 error_info로만 노출한다.
        error = None
    elif isinstance(exc, (AdapterServiceError, ParseFailedError, TooLargeError, DocParseFailedError)):
        # S14: 원인이 분명한 수집 실패(포맷 비지원·쿼터·키·구조 변경).
        # S16: 판별·추출 계층 구조화 실패(too_large·docx/xlsx 파서 예외) —
        # error_info가 사람 말로 안내하므로 traceback을 남기지 않는다.
        error = None
    elif isinstance(exc, AppError):
        # SSRF 차단·JSON 파싱 실패 등 이미 안전한 한국어 메시지는 그대로 보존.
        error = exc.message
    else:
        # 미분류 예외 — UI에는 일반 메시지만 가지만, 원인 추적을 위해
        # 서버 콘솔에는 traceback을 남긴다(미로깅 시 원인 파악 불가).
        error = None
        _LOGGER.exception("잡 %s(%s) 처리 중 미분류 예외", job_id, job.get("kind"))
    error_info = job.get("_error_info")
    if error_info is None:
        error_info = llm_output._fallback_error_info(exc, job_kind=job.get("kind") or "convert")
    raw_output = getattr(exc, "raw_output", None) if isinstance(exc, InvalidLlmOutputError) else None
    return {"error": error, "error_info": error_info, "raw_output": raw_output}


# ---------------------------------------------------------------------------
# 임시 파일·잡 레코드 공용 — 정리 콜백(`job_runner.configure(cleanup=…)` 주입 대상)·원본 읽기·`jobs` 행 재구성·기동 청소·
# cp949 재인코딩 tmp · 엔진·모델 해석 · 레코드 기본 모양 · 텍스트 프롬프트 1회 호출 (주입 2종·핸들러 등록 배선 = `services/jobs/__init__.py`)
# ---------------------------------------------------------------------------
def _cleanup_job_tmp(paths: List[str]) -> List[str]:
    """`job_runner.configure(cleanup=…)`로 주입되는 임시 파일 삭제 — **이 모듈의 유일한 삭제 지점**.
    `CONVERT_TMP_DIR` 직속 파일만 지운다(그 밖 경로는 건드리지 않는다 — 불변 규칙 4). `CONVERT_TMP_DIR`은 호출
    시점에 읽는다(테스트 격리). 삭제 실패(`OSError` — Windows에서 종료 직후 잠긴 파일 등)는 경고 로그를 남기고
    실패한 경로를 돌려준다(`job_runner`가 재시도 목록에 넣어 `purge_expired` 때 다시 시도한다)."""
    failed: List[str] = []
    base = storage_paths.CONVERT_TMP_DIR.resolve()
    for p in paths:
        try:
            target = Path(p)
            if target.resolve().parent != base:
                continue
            target.unlink(missing_ok=True)
        except OSError:
            _LOGGER.warning("임시 파일 삭제 실패(다음 정리 때 재시도): %s", p, exc_info=True)
            failed.append(p)
    return failed


def _read_job_source(job: dict) -> Optional[bytes]:
    """잡 원본 바이트의 정본 = `_tmp_path` 파일. `_tmp_path`가 없으면(구조화 fetch 등) None."""
    tmp_path = job.get("_tmp_path")
    if not tmp_path:
        return None
    return Path(tmp_path).read_bytes()


def _loads_json(text: Optional[str]) -> Any:
    if not text:
        return None
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


def rebuild_job_record(row: Dict[str, Any]) -> dict:
    """stage-70(§2 B) — `jobs` 행(dict) → 잡 레코드. `_new_job_base`가 만든 기본 모양에 payload·컬럼 값을 덮어쓴다(레코드 키
    추가·개명 0 — 추가 = `_interrupted` 1개). `queued` 행 = 재투입용 대기 레코드(내부 literal `status='running'`) ·
    종료 행 = `done|error|cancelled`(`interrupted` 행은 내부 `status='error'` + `_interrupted=True`). 호출자(`job_recovery`)가
    행 선별·`interrupted`의 `_error_info` 값·세션 의존 kind의 ref 비우기를 맡는다."""
    payload = _loads_json(row.get("payload_json"))
    payload = payload if isinstance(payload, dict) else {}
    engine = payload.get("_engine")
    job = _new_job_base(
        row["kind"],
        resolved_engine=engine,
        requested_engine=payload.get("_engine_requested") or engine,
        model=payload.get("_model"),
    )
    job.update(payload)
    job["kind"] = row["kind"]
    job["created_at"] = row["created_at"]
    job["_run_id"] = row.get("run_id")
    job["_dequeued_at"] = row.get("started_at")
    status = row.get("status")
    if status == "queued":
        return job  # 대기 레코드 — 내부 literal 'running'(대기·실행 공용)
    job["_started_at"] = row.get("started_at") or row["created_at"]
    job["_finished_at"] = row.get("finished_at")
    err = _loads_json(row.get("error_json"))
    err = err if isinstance(err, dict) else {}
    if status == "done":
        job["status"] = "done"
        job["result"] = _loads_json(row.get("result_json"))
    elif status == "cancelled":
        job["status"] = "cancelled"
    else:  # error · interrupted
        job["status"] = "error"
        job["error"] = err.get("error")
        job["_error_info"] = err.get("error_info")
        if status == "interrupted":
            job["_interrupted"] = True
    return job


def sweep_convert_tmp(keep_paths: Sequence[str]) -> int:
    """stage-70(§2 L) — 기동 청소: `CONVERT_TMP_DIR` **직속 정규 파일** 중 `keep_paths`(재투입·진행 중 잡의 파일)가 아닌 것을
    정리한다. 하위 디렉터리·디렉터리 밖 = 무접촉. 삭제는 `_cleanup_job_tmp`(주입 콜백 — 이 모듈의 유일한 삭제 지점)에
    경로 목록을 넘겨서만 한다(실패분은 재시도 목록으로). 반환 = 정리를 시도한 파일 수."""
    base = storage_paths.CONVERT_TMP_DIR
    if not base.is_dir():
        return 0
    keep = set()
    for p in keep_paths:
        try:
            keep.add(Path(p).resolve())
        except OSError:
            continue
    orphans: List[str] = []
    for entry in base.iterdir():
        try:
            if entry.is_symlink() or not entry.is_file():
                continue
            if entry.resolve() in keep:
                continue
        except OSError:
            continue
        orphans.append(str(entry))
    return job_runner.release_paths(orphans)


def _ensure_cli_recoded_tmp(job_id: str, job: dict, source_filename: str, text: str) -> Path:
    """cp949 판별 파일을 CLI 엔진에 넘길 utf-8 재인코딩 tmp — **CLI가 실제로 선택된
    시점에만** 지연 생성한다(S16 검토 9: codex·api는 `detected.text`를 직접 쓰므로
    불필요한 파일을 만들지 않는다). 폴백으로 CLI를 여러 번 재시도해도 잡당 1회만 만들고
    캐시된 경로를 재사용한다. sources/ 원본은 원 바이트 그대로 불변(재인코딩은 파생물뿐,
    §4.18 ③)."""
    with job_runner.JOBS_LOCK:
        cached = job.get("_cli_recoded_path")
    if cached:
        return Path(cached)
    recoded_path = _write_tmp_file(job_id, f"utf8_{source_filename}", text.encode("utf-8"))
    with job_runner.JOBS_LOCK:
        job["_extra_tmp_paths"] = list(job.get("_extra_tmp_paths") or []) + [str(recoded_path)]
        job["_cli_recoded_path"] = str(recoded_path)
    return recoded_path


def _resolve_engine_and_model(
    db: Session, engine: str, model: Optional[str]
) -> Tuple[str, Optional[str], bool]:
    """10개 진입점 공통 헬퍼(설계 §4.24 ⓒ·§4.25 개정 표 — 검증 로직 이원화 금지, S23에서
    `split_analyze`가 10번째로 합류) — `assert_engine_selectable`
    (엔진 상태 + model 규칙 (a)(b))을 거친 뒤 (resolved_engine, selected_model, pre_fallback)을
    반환한다.

    `model`이 지정됐고 사전 폴백(원격 한도 기억에 의한 즉시 엔진 전환)이 일어나지 않았으면
    그 값을 잡의 초기 모델로 그대로 쓴다(1회성 — settings 무변경). 사전 폴백이 일어났으면
    요청 model은 버리고 새 엔진의 설정값으로 재산출한다(설계 §4.24 결정 ④ⓓ "폴백 시 소멸" —
    런타임 폴백(`_handle_engine_failure`)과 대칭)."""
    llm_engine_service.assert_engine_selectable(db, engine, model=model)
    resolved_engine = llm_engine_service.resolve_engine(db, engine)
    applied_engine = llm_engine_service.apply_remembered_limit(db, resolved_engine)
    pre_fallback = applied_engine != resolved_engine
    resolved_engine = applied_engine
    if model and not pre_fallback:
        selected_model = model
    else:
        selected_model = llm_engine_service.get_selected_model(db, resolved_engine)
    return resolved_engine, selected_model, pre_fallback


def _new_job_base(kind: str, *, resolved_engine: str, requested_engine: str, model: Optional[str]) -> dict:
    now = dt.datetime.now()
    return {
        "kind": kind,
        "status": "running",
        "created_at": now,
        "document_id": None,
        "result": None,
        "error": None,
        "_timeout": DEFAULT_TIMEOUT_SECONDS,
        "_tmp_path": None,
        "_url": None,
        "_source_filename": None,
        "_engine": resolved_engine,
        "_engine_requested": requested_engine,
        "_fallback_used": False,
        "_model": model,  # 설계 §4.23 ⓑ — 엔진별 선택 모델(공통 필드, invoke 시 엔진별 전달 방식 적용)
        "_input_size": 0,
        "_started_at": now,
        "_last_activity_at": now,
        "_phase": "preparing",
        "_phase_detail": None,
        "_usage": {"input_tokens": 0, "output_tokens": 0, "cost_usd": None},
        "_error_info": None,
        "_category_path": None,  # S13(F40-③) — 파일·URL 반입의 분류 경로 고정 지시
        "_notes": [],  # S14 — 성공 결과 소표기(사이트 반입에서 함께 저장한 원본 등)
        "_extra_tmp_paths": [],  # S16(F42) — cp949 CLI 재인코딩 tmp 등 부가 파생물(정리 대상)
        "_cli_recoded_path": None,  # S16(F42) — cp949 CLI 재인코딩 tmp 캐시(잡당 1회 생성)
        # S22(F48, 설계 §4.24) — 전역 잡 목록·취소·대기열 일시정지용 값 확장(기존 필드·상태
        # 계약은 불변, 값 추가만 — §4.24 결정 ① "잡 레코드에 부족한 필드가 없으면 값 추가만").
        "_label": None,  # kind별 서버 완성 라벨(각 start_*_job이 생성 시점에 합성해 채운다)
        "_cancel_requested": False,  # 취소 확정 여부(폴백 재시도·엔진 호출 조기 종료 신호)
        "_proc": None,  # 현재 실행 중인 CLI 서브프로세스 핸들(취소 시 프로세스 트리 종료용)
        "_api_stream": None,  # 현재 실행 중인 API 엔진 스트림 핸들(취소 시 연결 종료용)
        "_dequeued_at": None,  # 워커가 실제로 이 잡을 집어든 시각(목록의 started_at — §4.24 ①)
        "_finished_at": None,  # 종료(done·error·cancelled) 확정 시각(목록의 finished_at·정렬 키)
        # S56(F63, 설계 §4.34 ②) — 반입 건(run) id(시작 API·분할 투입이 심는다 · 없으면 훅 생략).
        "_run_id": None,
        "_run_label": None,  # S57(FB-36) — 반입 건 라벨 스냅숏(plant_run_label이 심는다)
    }


def _run_text_prompt(job_id: str, job: dict) -> str:
    """S59 — 텍스트 프롬프트 1회 엔진 호출(`preparing`/`llm_running` 단계 · 폴백 ·
    `record_engine_result`). `_do_explain_job`의 호출 루프를 그대로 추출 — explain·explain_extra
    공용(공용 함수 `_run_llm_with_fallback`을 부르는 얇은 껍데기 — 테스트 패치 지점이라 유지)."""
    job_runner.set_phase(job_id, "preparing")
    return llm_runner._run_llm_with_fallback(job_id, job, lambda engine: (job["_prompt"], None))
