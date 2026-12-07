"""잡 저장소 — `jobs` 테이블 접근 전담 (stage-70 / V3-06 · 설계 §4.37).

메모리 레지스트리(`job_runner.JOBS`)가 정본이고 이 모듈은 write-through 사본만 만든다.

- import = `database`(모듈 — 세션은 **호출 시점**에 `database.SessionLocal`을 조회한다) · `models` + 표준 라이브러리.
  `job_runner`·`convert_service` import 0 — 재투입 가능 kind 판정은 생성자 인자로 주입받는다.
- 호출마다 **자체 세션 · 단문 1트랜잭션 · 즉시 커밋**(요청 세션·핸들러 트랜잭션과 섞지 않는다). 예외는 올린다 —
  경고 로그·재시도 정책은 호출자(`job_runner._store_call`)의 몫이다.
- **조건부 UPDATE가 순서를 정한다**: 시작 = `WHERE status='queued'` · 종료 = `WHERE status IN ('queued','running')`.
  0행은 오류가 아니다(영속되지 않은 잡 · 이미 닫힌 잡 — 취소 뒤 늦게 도착한 시작 기록이 `cancelled`를 되돌리지 않는다).
- 불변 규칙 1: `payload_json`·`result_json`에는 프롬프트·LLM 산출이 들어갈 수 있다 — 이 모듈의 조회 함수는 **내부용**이며
  어떤 API 응답도 이 값을 그대로 싣지 않는다.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
from typing import Any, Callable, Dict, List, Optional, Sequence

from sqlalchemy import delete, select, update

import database
import models

_LOGGER = logging.getLogger(__name__)

STATUS_QUEUED = "queued"
STATUS_RUNNING = "running"
STATUS_INTERRUPTED = "interrupted"
UNFINISHED = (STATUS_QUEUED, STATUS_RUNNING)
TERMINAL_DB = ("done", "error", "cancelled", STATUS_INTERRUPTED)
RETENTION = dt.timedelta(days=7)  # DB 행 보존 = 종료 후 7일(상수 1곳 — 목록 노출 창 `JOB_TTL` 1h와 별개)

# 잡 레코드에서 payload로 **옮기지 않는** 런타임 키(지시서 §2 E — 키 집합은 이 상수 1곳). `_run_id`는 컬럼으로 간다.
RUNTIME_KEYS = frozenset({
    "status", "kind", "created_at", "result", "error", "_error_info", "_run_id",
    "_started_at", "_last_activity_at", "_dequeued_at", "_finished_at",
    "_phase", "_phase_detail", "_usage", "_cancel_requested",
    "_proc", "_api_stream", "_extra_tmp_paths", "_cli_recoded_path",
})
# 재투입 불가 kind가 payload에 남기는 표시용 키(`_prompt` 등 큰 문맥은 쓸모없이 저장하지 않는다).
DISPLAY_KEYS = frozenset({
    "_label", "_engine", "_model", "_run_label", "document_id", "gen_id", "_key_id", "_reg_id", "_split_id",
})
RESULT_MAX_BYTES = 1_000_000


def _dumps(value: Any) -> str:
    """`default=` 훅 없음 — 직렬화 불가 값은 `TypeError`로 올린다(호출자가 NULL 처리)."""
    return json.dumps(value, ensure_ascii=False)


def serialize_payload(job: dict, *, requeueable: bool) -> Optional[str]:
    """payload JSON(문자열) — 직렬화 실패 = None(+ 경고 · 그 행은 재투입하지 않는다)."""
    try:
        if requeueable:
            payload = {k: v for k, v in job.items() if k not in RUNTIME_KEYS}
        else:
            payload = {k: v for k, v in job.items() if k in DISPLAY_KEYS}
        return _dumps(payload)
    except (TypeError, ValueError, RuntimeError):
        _LOGGER.warning("잡 payload 직렬화 실패 — payload_json = NULL(재투입 대상 아님)", exc_info=True)
        return None


def serialize_result(result: Any) -> Optional[str]:
    """result JSON — 직렬화 실패·상한(UTF-8 1,000,000바이트) 초과 = None."""
    if result is None:
        return None
    try:
        text = _dumps(result)
    except (TypeError, ValueError, RuntimeError):
        _LOGGER.warning("잡 result 직렬화 실패 — result_json = NULL", exc_info=True)
        return None
    if len(text.encode("utf-8")) > RESULT_MAX_BYTES:
        _LOGGER.warning("잡 result가 상한(%d바이트)을 넘어 result_json = NULL", RESULT_MAX_BYTES)
        return None
    return text


def serialize_error(error: Any, error_info: Any) -> Optional[str]:
    if error is None and error_info is None:
        return None
    try:
        return _dumps({"error": error, "error_info": error_info})
    except (TypeError, ValueError, RuntimeError):
        _LOGGER.warning("잡 error 직렬화 실패 — error_json = NULL", exc_info=True)
        return None


def _row_to_dict(row: models.Job) -> Dict[str, Any]:
    return {c.name: getattr(row, c.name) for c in models.Job.__table__.columns}


class JobStore:
    """`jobs` 표 write-through 저장소. `requeueable(kind)` = 재투입 가능 kind 판정(주입 — 미지정 = 전부 불가)."""

    def __init__(self, requeueable: Optional[Callable[[str], bool]] = None) -> None:
        self._requeueable = requeueable or (lambda kind: False)

    # -- 쓰기 4시점 ------------------------------------------------------------------
    def record_submitted(self, job_id: str, job: dict) -> None:
        """등록 — INSERT `queued` + payload. 시각은 잡 레코드의 `created_at`(같은 로컬 시계)."""
        kind = job.get("kind") or ""
        now = dt.datetime.now()
        row = models.Job(
            id=job_id,
            kind=kind,
            status=STATUS_QUEUED,
            payload_json=serialize_payload(job, requeueable=bool(self._requeueable(kind))),
            run_id=job.get("_run_id"),
            created_at=job.get("created_at") or now,
            updated_at=now,
        )
        with database.SessionLocal() as db:
            db.add(row)
            db.commit()

    def record_started(self, job_id: str, started_at: dt.datetime) -> int:
        """시작 — `UPDATE … SET status='running' WHERE id=? AND status='queued'`. 반환 = 갱신 행 수(0 허용)."""
        with database.SessionLocal() as db:
            res = db.execute(
                update(models.Job)
                .where(models.Job.id == job_id, models.Job.status == STATUS_QUEUED)
                .values(status=STATUS_RUNNING, started_at=started_at, updated_at=dt.datetime.now())
            )
            db.commit()
            return res.rowcount

    def record_finished(
        self,
        job_id: str,
        status: str,
        finished_at: Optional[dt.datetime],
        *,
        result: Any = None,
        error: Any = None,
        error_info: Any = None,
    ) -> int:
        """종료 — `UPDATE … WHERE id=? AND status IN ('queued','running')`. 이미 닫힌 행은 건드리지 않는다(0행)."""
        now = dt.datetime.now()
        with database.SessionLocal() as db:
            res = db.execute(
                update(models.Job)
                .where(models.Job.id == job_id, models.Job.status.in_(UNFINISHED))
                .values(
                    status=status,
                    finished_at=finished_at or now,
                    result_json=serialize_result(result),
                    error_json=serialize_error(error, error_info),
                    updated_at=now,
                )
            )
            db.commit()
            return res.rowcount

    def record_dismissed(self, job_id: str) -> int:
        """지우기 — 그 행 즉시 삭제(`jobs` 행뿐 · 문서·run·파일 무접촉)."""
        with database.SessionLocal() as db:
            res = db.execute(delete(models.Job).where(models.Job.id == job_id))
            db.commit()
            return res.rowcount

    def mark_interrupted(self, job_id: str, error_info: Any, finished_at: Optional[dt.datetime] = None) -> int:
        """기동 복구 — `UPDATE … SET status='interrupted', finished_at, error_json WHERE id=? AND status IN ('queued','running')`.
        이미 닫힌 행은 건드리지 않는다(0행)."""
        now = dt.datetime.now()
        with database.SessionLocal() as db:
            res = db.execute(
                update(models.Job)
                .where(models.Job.id == job_id, models.Job.status.in_(UNFINISHED))
                .values(
                    status=STATUS_INTERRUPTED,
                    finished_at=finished_at or now,
                    error_json=serialize_error(None, error_info),
                    updated_at=now,
                )
            )
            db.commit()
            return res.rowcount

    def mark_unfinished_interrupted(self, error_info: Any, finished_at: Optional[dt.datetime] = None) -> int:
        """백업 복원 직후 — 미종료(`queued`·`running`) 행 **전부** `interrupted`(재투입 0). 반환 = 갱신 행 수."""
        now = dt.datetime.now()
        with database.SessionLocal() as db:
            res = db.execute(
                update(models.Job)
                .where(models.Job.status.in_(UNFINISHED))
                .values(
                    status=STATUS_INTERRUPTED,
                    finished_at=finished_at or now,
                    error_json=serialize_error(None, error_info),
                    updated_at=now,
                )
            )
            db.commit()
            return res.rowcount

    def purge_retention(self, now: Optional[dt.datetime] = None) -> int:
        """보존 정리(§2 J) — 종료 4종 행 중 `finished_at`이 `RETENTION`(7일) 이전인 것만 삭제한다. 미종료(`queued`·`running`)
        행은 연령과 무관하게 지우지 않는다. 지우는 것은 `jobs` 행뿐이다(문서·반입 건·파일 무접촉). 반환 = 삭제 행 수."""
        cutoff = (now or dt.datetime.now()) - RETENTION
        with database.SessionLocal() as db:
            res = db.execute(
                delete(models.Job).where(
                    models.Job.status.in_(TERMINAL_DB),
                    models.Job.finished_at.is_not(None),
                    models.Job.finished_at < cutoff,
                )
            )
            db.commit()
            return res.rowcount

    # -- 조회(내부용 — API 응답에 싣지 않는다) -------------------------------------------
    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        with database.SessionLocal() as db:
            row = db.get(models.Job, job_id)
            return _row_to_dict(row) if row is not None else None

    def list_rows(self, statuses: Optional[Sequence[str]] = None) -> List[Dict[str, Any]]:
        """등록순(created_at 오름차순) 전수 — `statuses`로 좁힐 수 있다."""
        stmt = select(models.Job).order_by(models.Job.created_at, models.Job.id)
        if statuses is not None:
            stmt = stmt.where(models.Job.status.in_(list(statuses)))
        with database.SessionLocal() as db:
            return [_row_to_dict(r) for r in db.scalars(stmt).all()]
