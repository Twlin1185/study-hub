"""잡 영속·복구 오케스트레이션 (stage-70 / V3-06 · 설계 §4.37).

3함수: `install()`(저장소 주입 — PR-B) · `recover_on_startup()`(지시서 §2 G — lifespan 1회) · `after_restore()`(§2 K).
저장소 주입 지점 = `main.py` lifespan 1곳(모듈 import 시점 주입 금지 — 무관한 테스트가 DB 쓰기 경로를 타지 않게).

이 모듈만 `job_runner`·`job_store`·`import_run_service`·`convert_service` 4모듈을 엮는다(각 모듈끼리는 서로 모른다).
"""
from __future__ import annotations

import datetime as dt
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from sqlalchemy import inspect

import database
from services import convert_service, import_run_service, job_runner, job_store
from services.jobs import _base as jobs_base

_LOGGER = logging.getLogger(__name__)

# U1 권고안(확정값) — 서버 완성 문장.
INTERRUPTED_MESSAGE = "서버가 다시 시작되어 작업이 중단됐습니다."
INTERRUPTED_ACTION = "같은 화면에서 다시 시작하세요."
# 등록 후 이 기간이 지난 `queued` 행은 재투입하지 않는다(옛 DB 파일을 손으로 되돌린 경우의 방어 — §2 F).
REQUEUE_MAX_AGE = dt.timedelta(days=7)
# 재시작 뒤 결과·이동 대상(인메모리 세션)이 사라지는 kind — `done` 행은 올리지 않고, 나머지 항목은 `ref` id를 비운다.
SESSION_KINDS = frozenset({"answer_key", "applied_exam", "improve_proposal", "improve_regression"})
_SESSION_REF_KEYS = ("_key_id", "gen_id", "_reg_id")
_TERMINAL_DB = ("done", "error", "cancelled", "interrupted")


def interrupted_error_info() -> Dict[str, Any]:
    """`error_info`(설계 §4.11 어휘 10번째 — `kind='interrupted'`)."""
    return {
        "kind": "interrupted",
        "limit_kind": None,
        "resets_at": None,
        "message": INTERRUPTED_MESSAGE,
        "action": INTERRUPTED_ACTION,
        "fallback_available": False,
    }


def _jobs_table_exists() -> bool:
    """호출 시점의 `database.engine`으로 `jobs` 표 존재를 확인한다(마이그레이션 전 DB 방어)."""
    try:
        return bool(inspect(database.engine).has_table("jobs"))
    except Exception:  # noqa: BLE001 - 확인 실패 = 없는 것으로 본다(영속 0)
        _LOGGER.warning("jobs 표 존재 확인 실패 — 잡 영속을 켜지 않습니다", exc_info=True)
        return False


def install() -> bool:
    """`jobs` 표가 있으면 저장소를 `job_runner`에 주입하고 True. 없으면 주입하지 않고 경고 1회 후 False(영속 0 =
    stage-69 동작). 멱등 — 여러 번 불러도 같은 상태."""
    if not _jobs_table_exists():
        _LOGGER.warning("jobs 표가 없어 잡 영속을 건너뜁니다 — `alembic upgrade head`를 실행하세요")
        return False
    job_runner.configure(store=job_store.JobStore(requeueable=job_runner.kind_requeueable))
    return True


# ---------------------------------------------------------------------------
# 판정 보조
# ---------------------------------------------------------------------------
def _payload_dict(row: Dict[str, Any]) -> Optional[dict]:
    text = row.get("payload_json")
    if not text:
        return None
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _can_requeue(row: Dict[str, Any], now: dt.datetime) -> bool:
    """`queued` 행의 재투입 가능 여부(§2 F) — kind 표(`register_handler(requeue=)`) · payload 유효 · 등록 7일 이내 ·
    임시 원본 파일(`_tmp_path`)이 있는 kind는 그 파일이 있을 것(없으면 `interrupted`)."""
    if not job_runner.kind_requeueable(row["kind"]):
        return False
    payload = _payload_dict(row)
    if payload is None:
        return False
    created = row.get("created_at")
    if created is None or now - created > REQUEUE_MAX_AGE:
        return False
    tmp_path = payload.get("_tmp_path")
    if tmp_path:
        try:
            if not Path(tmp_path).is_file():
                return False
        except OSError:
            return False
    return True


def _within_ttl(row: Dict[str, Any], now: dt.datetime) -> bool:
    finished = row.get("finished_at")
    return finished is not None and now - finished <= job_runner.JOB_TTL


def _terminal_record(row: Dict[str, Any]) -> Optional[dict]:
    """종료(+방금 `interrupted`가 된) 행 → 메모리 레코드. 올리지 않을 행 = None(세션 의존 kind의 `done` ·
    결과를 못 읽는 `done`)."""
    kind = row["kind"]
    status = row["status"]
    if status == "done" and (kind in SESSION_KINDS or not row.get("result_json")):
        return None  # 결과를 볼 화면(세션)이 없다 / 결과 원문이 영속되지 않았다(재시작 뒤 조회 404 = 종전)
    job = jobs_base.rebuild_job_record(row)
    if status == "interrupted" and not isinstance(job.get("_error_info"), dict):
        job["_error_info"] = interrupted_error_info()
    if kind in SESSION_KINDS:
        for key in _SESSION_REF_KEYS:
            if key in job:
                job[key] = None  # [화면으로 이동] 미노출(가리킬 세션이 없다)
    return job


def _interrupted_row(row: Dict[str, Any], finished_at: dt.datetime) -> Dict[str, Any]:
    return {
        **row,
        "status": "interrupted",
        "finished_at": finished_at,
        "error_json": job_store.serialize_error(None, interrupted_error_info()),
    }


def _active_run_ids() -> Set[int]:
    """이미 이 프로세스 레지스트리에 살아 있는(종료 전) 잡이 가리키는 run id."""
    with job_runner.JOBS_LOCK:
        return {
            j["_run_id"]
            for j in job_runner.JOBS.values()
            if j.get("_run_id") is not None and j.get("status") not in job_runner.TERMINAL_JOB_STATES
        }


# ---------------------------------------------------------------------------
# G — 기동 복구
# ---------------------------------------------------------------------------
def recover_on_startup() -> Dict[str, Any]:
    """lifespan 1회 · best-effort(호출자가 예외를 삼킨다). 절차 = 지시서 §2 G 1~8.

    반환 = 집계 dict(로그·테스트용): `installed`·`requeued`·`interrupted`·`restored`·`runs_expired`."""
    summary: Dict[str, Any] = {"installed": False, "requeued": [], "interrupted": [], "restored": 0, "runs_expired": 0}

    # 1. 저장소 주입 — `jobs` 표가 없으면(마이그레이션 전 DB) 종전 동작으로 폴백.
    if not install():
        _safe_expire_all()
        return summary
    summary["installed"] = True
    store = job_runner.get_store()
    now = dt.datetime.now()

    # 2~3. 읽기 + 판정 + `interrupted` 확정 — 여기서 실패하면 아무 것도 올리지 않았으므로 종전 정리로 폴백한다.
    try:
        rows = store.list_rows()
        requeue_rows: List[Dict[str, Any]] = []
        interrupt_rows: List[Dict[str, Any]] = []
        terminal_rows: List[Dict[str, Any]] = []
        for row in rows:
            if row["id"] in job_runner.JOBS:  # 이 프로세스에 이미 살아 있는 잡(재진입) — 건드리지 않는다
                continue
            status = row["status"]
            if status == "running":
                interrupt_rows.append(row)
            elif status == "queued":
                (requeue_rows if _can_requeue(row, now) else interrupt_rows).append(row)
            elif status in _TERMINAL_DB and _within_ttl(row, now):
                terminal_rows.append(row)
        interrupted: List[Dict[str, Any]] = []
        for row in interrupt_rows:
            try:
                store.mark_interrupted(row["id"], interrupted_error_info(), now)
            except Exception:  # noqa: BLE001 - 행이 남아도 다음 기동이 다시 판정한다(running → interrupted)
                _LOGGER.warning("잡 %s interrupted 기록 실패", row["id"], exc_info=True)
            interrupted.append(_interrupted_row(row, now))
    except Exception:  # noqa: BLE001
        _LOGGER.warning("기동 복구 — 잡 행 판정 실패, 종전 반입 건 정리로 폴백합니다", exc_info=True)
        _safe_expire_all()
        return summary

    # 재구성(순수 변환 — 레지스트리·파일 무접촉). 실패한 재투입 후보는 `interrupted`로 돌린다.
    requeue_records: List[tuple] = []
    for row in requeue_rows:
        try:
            requeue_records.append((row["id"], jobs_base.rebuild_job_record(row), row))
        except Exception:  # noqa: BLE001
            _LOGGER.warning("잡 %s 재구성 실패 — interrupted로 닫습니다", row["id"], exc_info=True)
            try:
                store.mark_interrupted(row["id"], interrupted_error_info(), now)
            except Exception:  # noqa: BLE001
                _LOGGER.warning("잡 %s interrupted 기록 실패", row["id"], exc_info=True)
            interrupted.append(_interrupted_row(row, now))
    restore_records: List[tuple] = []  # (job_id, record, 방금 interrupted 여부)
    for row in interrupted:
        try:
            job = _terminal_record(row)
            if job is not None:
                restore_records.append((row["id"], job, True))
        except Exception:  # noqa: BLE001
            _LOGGER.warning("잡 %s 재구성 실패 — 목록에 올리지 않습니다", row["id"], exc_info=True)
    for row in terminal_rows:
        try:
            job = _terminal_record(row)
            if job is not None:
                restore_records.append((row["id"], job, False))
        except Exception:  # noqa: BLE001
            _LOGGER.warning("잡 %s 재구성 실패 — 목록에 올리지 않습니다", row["id"], exc_info=True)

    # 4. convert_tmp/ 청소 — 재투입 잡을 큐에 넣기 전에(재투입·진행 중 잡의 파일만 남긴다).
    try:
        keep = list(job_runner.active_tmp_paths())
        for _jid, job, _row in requeue_records:
            if job.get("_tmp_path"):
                keep.append(job["_tmp_path"])
        jobs_base.sweep_convert_tmp(keep)
    except Exception:  # noqa: BLE001
        _LOGGER.warning("convert_tmp 기동 청소 실패(기동은 계속)", exc_info=True)

    # 5. 메모리 재구성 — 재투입(대기) · 방금 interrupted · TTL 안 종료 잡.
    requeue_ids: List[str] = []
    for job_id, job, _row in requeue_records:
        if job_runner.restore_record(job_id, job):
            requeue_ids.append(job_id)
    new_interrupted_ids: List[str] = []
    restored = 0
    for job_id, job, fresh in restore_records:
        if job_runner.restore_record(job_id, job):
            restored += 1
            if fresh:
                new_interrupted_ids.append(job_id)
    # 세션 의존 kind의 interrupted가 `done`처럼 올라가지 않은 경우에도 이벤트는 발화해야 하므로 위 루프로 충분하다
    # (`interrupted`는 `_terminal_record`가 항상 올린다).

    # 6. `interrupted` 이벤트(구독 = import_run_service뿐 — 실패 수집 구독자는 부르지 않는다).
    for job_id in new_interrupted_ids:
        try:
            job_runner.emit_interrupted(job_id)
        except Exception:  # noqa: BLE001
            _LOGGER.warning("잡 %s interrupted 이벤트 발화 실패", job_id, exc_info=True)

    # 7. 반입 건 정리 — 살아 있는(재투입) 잡이 없는 진행 상태 run만 `expired`.
    live_run_ids = {job["_run_id"] for _jid, job, _r in requeue_records if job.get("_run_id") is not None}
    live_run_ids |= _active_run_ids()
    try:
        summary["runs_expired"] = import_run_service.expire_runs_without_live_jobs(live_run_ids)
    except Exception:  # noqa: BLE001 - 정리 실패가 기동을 막지 않는다
        _LOGGER.warning("기동 복구 — 반입 건 정리 실패", exc_info=True)

    # 8. 재투입 — 등록순(created_at 오름차순 · `list_rows` 순서) 큐 투입 + 워커 깨움.
    try:
        job_runner.requeue_existing(requeue_ids, wake=convert_service._ensure_worker)
    except Exception:  # noqa: BLE001
        _LOGGER.warning("기동 복구 — 재투입 실패", exc_info=True)

    # 보존 정리(§2 J) — 기동 복구 끝에 1회(종료 후 7일 지난 `jobs` 행만 · best-effort). 이후 편승 정리는 24시간 뒤부터.
    try:
        summary["purged"] = store.purge_retention()
        job_runner.mark_store_purged()
    except Exception:  # noqa: BLE001
        _LOGGER.warning("기동 복구 — jobs 보존 정리 실패(기동은 계속)", exc_info=True)

    summary["requeued"] = requeue_ids
    summary["interrupted"] = [row["id"] for row in interrupted]
    summary["restored"] = restored
    if requeue_ids or interrupted:
        _LOGGER.info(
            "잡 기동 복구 — 재투입 %d · 중단 %d · 목록 복원 %d", len(requeue_ids), len(interrupted), restored
        )
    return summary


def _safe_expire_all() -> None:
    """종전 동작(진행 상태 run 전부 `expired`) — 영속을 쓸 수 없을 때의 폴백."""
    try:
        import_run_service.expire_stale_runs()
    except Exception:  # noqa: BLE001 - 정리 실패가 기동을 막지 않는다
        _LOGGER.warning("반입 건 기동 정리 실패", exc_info=True)


# ---------------------------------------------------------------------------
# K — 백업 복원 직후
# ---------------------------------------------------------------------------
def after_restore() -> Dict[str, Any]:
    """`backup_service.restore_backup`이 파일 교체·`engine.dispose()` 뒤에 1회 부른다(호출자가 예외를 삼킨다).

    ⓘ 복원본의 `queued`·`running` 행 전부 `interrupted`(재투입 0) ⓙ 메모리 레지스트리를 비우고 복원본에서 TTL 안
    종료 잡만 다시 올린다 ⓚ 반입 건 정리(살아 있는 잡이 없으므로 진행 상태 run은 전부 `expired`)."""
    summary: Dict[str, Any] = {"interrupted": 0, "restored": 0, "runs_expired": 0}
    job_runner.reset_registry()  # ⓙ(복원 가드가 활성 잡 0을 보장했다)
    if _jobs_table_exists():
        install()
        store = job_runner.get_store()
        now = dt.datetime.now()
        try:
            summary["interrupted"] = store.mark_unfinished_interrupted(interrupted_error_info(), now)  # ⓘ
            for row in store.list_rows():
                if row["status"] in _TERMINAL_DB and _within_ttl(row, now):
                    job = _terminal_record(row)
                    if job is not None and job_runner.restore_record(row["id"], job):
                        summary["restored"] += 1
        except Exception:  # noqa: BLE001
            _LOGGER.warning("백업 복원 후 잡 정리 실패", exc_info=True)
    else:
        job_runner.clear_store()  # 복원본이 `jobs` 이전 스키마 — 영속을 끈다(다음 기동의 install이 다시 판단)
    try:
        summary["runs_expired"] = import_run_service.expire_runs_without_live_jobs(())  # ⓚ
    except Exception:  # noqa: BLE001
        _LOGGER.warning("백업 복원 후 반입 건 정리 실패", exc_info=True)
    return summary
