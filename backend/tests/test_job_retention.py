"""stage-70 V-7(PR-E) — 보존 정책: 종료 후 7일 지난 `jobs` 행만 삭제 · 기동 1회 + `purge_expired` 편승 24시간 1회 이하 · 지우기 = 행 삭제."""
from __future__ import annotations

import datetime as dt
import uuid

import pytest
from sqlalchemy import func, select

import models
from services import convert_service as cs
from services.jobs import _base as jobs_base
from services import import_run_service, job_recovery, job_runner, job_store


def _record(kind: str, **overrides) -> dict:
    job = jobs_base._new_job_base(kind, resolved_engine="claude-cli", requested_engine="claude-cli", model=None)
    job.update(overrides)
    return job


def _seed(store, status: str, finished_ago: dt.timedelta | None) -> str:
    jid = f"zz_ret_{uuid.uuid4().hex[:8]}"
    store.record_submitted(jid, _record("explain", document_id=1))
    if status in ("running", "done", "error", "cancelled", "interrupted"):
        store.record_started(jid, dt.datetime.now())
    if status in ("done", "error", "cancelled"):
        store.record_finished(jid, status, dt.datetime.now(), result={"ok": 1} if status == "done" else None)
    elif status == "interrupted":
        store.mark_interrupted(jid, {"kind": "interrupted"})
    if finished_ago is not None:
        with job_store.database.SessionLocal() as db:
            db.get(models.Job, jid).finished_at = dt.datetime.now() - finished_ago
            db.commit()
    return jid


@pytest.fixture
def env(persistent_jobs, simulate_process_death):
    simulate_process_death()
    yield persistent_jobs
    simulate_process_death()


def test_purge_deletes_only_terminal_rows_older_than_seven_days(env):
    old = {s: _seed(env, s, dt.timedelta(days=8)) for s in ("done", "error", "cancelled", "interrupted")}
    fresh = _seed(env, "done", dt.timedelta(days=6, hours=23))
    queued = _seed(env, "queued", None)
    running = _seed(env, "running", None)
    # 미종료 행은 (비정상적으로) 오래된 finished_at이 있어도 지우지 않는다
    stuck = _seed(env, "running", dt.timedelta(days=30))

    assert env.purge_retention() == 4
    for jid in old.values():
        assert env.get(jid) is None
    for jid in (fresh, queued, running, stuck):
        assert env.get(jid) is not None
    assert env.purge_retention() == 0  # 멱등


def test_purge_touches_nothing_outside_the_jobs_table(env):
    import database

    with database.SessionLocal() as db:
        run = import_run_service.create_run(db, kind="convert_file", label="t", status="converting")
        db.commit()
        run_id = run.id

    def counts():
        with database.SessionLocal() as db:
            return {
                t.__name__: db.scalar(select(func.count()).select_from(t))
                for t in (models.ImportRun, models.ImportRunEvent, models.Document, models.Category)
            }

    jid = f"zz_ret_{uuid.uuid4().hex[:8]}"
    env.record_submitted(jid, _record("convert", _run_id=run_id, _url="https://example.test/x"))
    env.record_started(jid, dt.datetime.now())
    env.record_finished(jid, "done", dt.datetime.now())
    with database.SessionLocal() as db:
        db.get(models.Job, jid).finished_at = dt.datetime.now() - dt.timedelta(days=9)
        db.commit()
    before = counts()
    assert env.purge_retention() == 1
    assert counts() == before  # import_runs·이벤트·문서·분류 행 수 무변


def test_startup_purges_once_and_keeps_rows_inside_the_ttl_window_in_memory(env):
    old = _seed(env, "done", dt.timedelta(days=8))
    recent = _seed(env, "done", dt.timedelta(minutes=5))  # TTL(1h) 안 — 7일 창 안이라 행 수명이 어긋나지 않는다
    summary = job_recovery.recover_on_startup()
    assert summary["purged"] == 1
    assert env.get(old) is None and env.get(recent) is not None
    assert recent in cs._JOBS and cs._JOBS[recent]["status"] == "done"


def test_purge_expired_piggyback_runs_at_most_once_per_24_hours(env, monkeypatch):
    calls: list = []
    real = env.purge_retention
    monkeypatch.setattr(env, "purge_retention", lambda now=None: calls.append(now) or real(now))
    old = _seed(env, "done", dt.timedelta(days=8))
    job_runner.purge_expired()
    assert len(calls) == 1 and env.get(old) is None  # 첫 호출은 정리한다
    job_runner.purge_expired()
    job_runner.purge_expired()
    assert len(calls) == 1  # 24시간 안 — 재호출 없음
    monkeypatch.setattr(job_runner, "_LAST_STORE_PURGE", dt.datetime.now() - dt.timedelta(hours=25))
    job_runner.purge_expired()
    assert len(calls) == 2


def test_startup_purge_defers_the_piggyback(env, monkeypatch):
    job_recovery.recover_on_startup()
    calls: list = []
    monkeypatch.setattr(env, "purge_retention", lambda now=None: calls.append(now) or 0)
    job_runner.purge_expired()
    assert calls == []


def test_piggyback_failure_is_only_a_warning_and_without_a_store_nothing_happens(env, monkeypatch, caplog):
    def boom(now=None):
        raise RuntimeError("db locked")

    monkeypatch.setattr(env, "purge_retention", boom)
    job_runner.purge_expired()  # 예외가 새지 않는다
    assert "잡 영속 쓰기 실패(purge_retention" in caplog.text
    job_runner.clear_store()
    job_runner.purge_expired()  # 저장소 미주입 = DB 접근 0


def test_dismiss_deletes_the_row_immediately(env):
    jid = f"zz_ret_{uuid.uuid4().hex[:8]}"
    rec = _record("explain", document_id=1, status="done")  # 종료 상태 — 큐에 넣지 않는다(워커가 집지 않게)
    with cs._JOBS_LOCK:
        cs._JOBS[jid] = rec
    env.record_submitted(jid, rec)
    env.record_finished(jid, "done", dt.datetime.now())
    assert env.get(jid) is not None
    cs.dismiss_job(jid)
    assert env.get(jid) is None
