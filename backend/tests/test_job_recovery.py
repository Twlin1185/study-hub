"""stage-70 V-2~V-5·V-9(PR-C) — 시작 기록 엄격화 · 기동 복구(G1) · 재투입 표 · 복원 · `convert_tmp/` 청소 · FB-56ⓑ · 유출 0.

DB = 임시 파일 SQLite(Alembic head 템플릿 복사 — conftest `persistent_jobs`) · 핸들러 10종 전부 가짜(LLM 0 · 네트워크 0) ·
프로세스 사망 모사 = conftest `simulate_process_death`(리스너 0 · 서버 구동 0). 실 `study.db`·실 `convert_tmp/` 무접촉
(conftest 자동 격리 + 이 파일의 DB 패치).
"""
from __future__ import annotations

import importlib

import datetime as dt
import json
import shutil
import sqlite3
import threading
import time
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import database
import main
import models
from services import backup_service, import_run_service, improve_service, job_recovery, job_runner
from services.jobs import explain as explain_job
from services.jobs import regenerate as regenerate_job
from services.jobs import _base as jobs_base
from services import storage_paths

KIND_HANDLERS = {
    "convert": "_do_convert",
    "fetch": "_do_fetch",
    "regenerate": "_do_regenerate",
    "answer_key": "_do_answer_key_job",
    "applied_exam": "_do_applied_exam_job",
    "improve_proposal": "_do_improve_proposal_job",
    "improve_regression": "_do_improve_regression_job",
    "split_analyze": "_do_split_analyze_job",
    "explain_extra": "_do_explain_extra_job",
    "explain": "_do_explain_job",
}
REQUEUEABLE = {"convert", "fetch", "split_analyze", "regenerate", "explain", "explain_extra"}
NOT_REQUEUEABLE = set(KIND_HANDLERS) - REQUEUEABLE
SESSION_REF_KINDS = {"answer_key": "_key_id", "applied_exam": "gen_id", "improve_proposal": "gen_id", "improve_regression": "_reg_id"}
INTERRUPTED_MESSAGE = "서버가 다시 시작되어 작업이 중단됐습니다."
INTERRUPTED_ACTION = "같은 화면에서 다시 시작하세요."
EXPIRED_MESSAGE = "서버가 다시 시작되어 진행이 중단됐습니다 — 다시 시도하세요"


def _wait_until(pred, timeout: float = 8.0, interval: float = 0.01) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return True
        time.sleep(interval)
    return pred()


def _jid(prefix: str = "zz_jr") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _record(kind: str, **overrides) -> dict:
    job = jobs_base._new_job_base(kind, resolved_engine="claude-cli", requested_engine="claude-cli", model="m1")
    job["_label"] = f"label-{kind}"
    job.update(overrides)
    return job


def _mem_status(job_id: str):
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
        return None if job is None else job.get("status")


# ===========================================================================
# 환경 — 격리 DB + 가짜 핸들러 + 사망 모사
# ===========================================================================
class _Fake:
    """10 kind 핸들러 대체 — 호출한 job_id를 `calls`에 쌓는다(`behavior[job_id]`가 있으면 그 함수가 결과를 정한다)."""

    def __init__(self) -> None:
        self.calls: list = []
        self.behavior: dict = {}
        self.gate = threading.Event()
        self.entered = threading.Event()

    def make(self):
        def handler(job_id, job):
            self.calls.append(job_id)
            fn = self.behavior.get(job_id)
            if fn is not None:
                return fn(job_id, job)
            if job["kind"] in ("convert", "fetch"):
                return {"result_preview_id": f"pv_{job_id}"}
            return {"ok": 1}

        return handler

    def hold_then_die(self):
        """핸들러 안에서 gate가 열릴 때까지 대기한 뒤 `JobCancelled`로 조용히 끝난다(= 프로세스와 함께 사라진 스레드 모사 —
        사망 뒤 재구성된 레코드를 덮어쓰지 않는다)."""

        def behavior(job_id, job):
            self.entered.set()
            assert self.gate.wait(10)
            raise job_runner.JobCancelled()

        return behavior


class _Env:
    def __init__(self, store, factory, fake, die) -> None:
        self.store = store
        self.factory = factory
        self.fake = fake
        self.die = die
        self.runs: list = []

    # -- 반입 건 --
    def new_run(self, status: str, *, split_id=None, chunks_total=None) -> int:
        summary = None
        if chunks_total is not None:
            summary = {"previews": [], "commits": [], "document_ids": [], "category_ids": [], "chunks_total": chunks_total}
        with self.factory() as db:
            run = import_run_service.create_run(
                db, kind="convert_file", label="『t.txt』 변환", status=status, split_id=split_id, summary=summary
            )
            db.commit()
            return run.id

    def run_status(self, run_id: int) -> str:
        with self.factory() as db:
            return db.get(models.ImportRun, run_id).status

    def run_events(self, run_id: int) -> list:
        with self.factory() as db:
            return list(
                db.scalars(
                    select(models.ImportRunEvent)
                    .where(models.ImportRunEvent.run_id == run_id)
                    .order_by(models.ImportRunEvent.id)
                ).all()
            )

    def run_summary(self, run_id: int) -> dict:
        with self.factory() as db:
            return import_run_service.load_summary(db.get(models.ImportRun, run_id))

    def in_progress_runs_without_live_job(self) -> list:
        with self.factory() as db:
            runs = db.scalars(
                select(models.ImportRun).where(models.ImportRun.status.in_(import_run_service.IN_PROGRESS_STATUSES))
            ).all()
            ids = [r.id for r in runs]
        with job_runner.JOBS_LOCK:
            live = {j["_run_id"] for j in job_runner.JOBS.values() if j.get("status") not in ("done", "error", "cancelled")}
        return [rid for rid in ids if rid not in live]

    # -- 행 직접 심기(워커 무관) --
    def seed(self, kind: str, status: str = "queued", *, job_id: str | None = None, **overrides) -> str:
        jid = job_id or _jid(f"zz_{kind}")
        rec = _record(kind, **overrides)
        self.store.record_submitted(jid, rec)
        if status in ("running", "done", "error", "cancelled"):
            self.store.record_started(jid, dt.datetime.now())
        if status == "done":
            self.store.record_finished(jid, "done", dt.datetime.now(), result={"draft": {"explanation": "x"}})
        elif status in ("error", "cancelled"):
            self.store.record_finished(jid, status, dt.datetime.now())
        return jid

    def row(self, job_id: str) -> dict:
        return self.store.get(job_id)


@pytest.fixture
def jr(persistent_jobs, simulate_process_death, monkeypatch):
    factory = database.SessionLocal  # persistent_jobs가 패치해 둔 격리 DB(Alembic head) 세션 팩토리
    monkeypatch.setattr(import_run_service, "_session_factory", factory)
    fake = _Fake()
    for kind, name in KIND_HANDLERS.items():
        monkeypatch.setattr(importlib.import_module(f"services.jobs.{kind}"), name, fake.make())
    job_runner.resume()
    simulate_process_death()  # 앞선 테스트가 남긴 레지스트리·큐를 비운다
    env = _Env(persistent_jobs, factory, fake, simulate_process_death)
    yield env
    fake.gate.set()
    if fake.entered.is_set():  # 핸들러 안에서 대기시킨 테스트 — 놓여난 워커가 유휴가 될 때까지 잠깐 기다린다
        _wait_until(
            lambda: job_runner.CURRENT_JOB_ID is None and job_runner.ICURRENT_JOB_ID is None
            and job_runner.QUEUE.empty() and job_runner.IQUEUE.empty(),
            timeout=5,
        )
    simulate_process_death()
    job_runner.resume()


@pytest.fixture
def paused(jr):
    """재투입된 잡이 실제로 실행되지 않게 큐를 일시정지한다(워커는 다음 잡을 집은 채 보류 — `jr` 정리가 비운다)."""
    job_runner.pause()
    yield jr


# ===========================================================================
# V-2 불변식 — 시작 기록이 2회 실패하면 핸들러 호출 0 + 잡 error
# ===========================================================================
def test_start_record_failing_twice_errors_the_job_and_never_calls_the_handler(jr, monkeypatch):
    attempts: list = []
    real = jr.store.record_started

    def fail_for_target(job_id, started_at):
        if job_id == target:
            attempts.append(job_id)
            raise RuntimeError("db locked")
        return real(job_id, started_at)

    monkeypatch.setattr(jr.store, "record_started", fail_for_target)
    target = _jid("zz_explain")
    job_runner.submit(target, _record("explain", document_id=5), wake=job_runner.ensure_worker)
    assert _wait_until(lambda: _mem_status(target) == "error")
    assert attempts == [target, target]  # 1회 재시도 뒤 확정
    assert jr.fake.calls == []  # 핸들러 호출 0 — LLM 호출 0
    info = job_runner.JOBS[target]["_error_info"]
    assert info["kind"] == "other"  # 기존 미분류 경로
    assert _wait_until(lambda: jr.row(target)["status"] == "error")  # 종료 기록 시도 — DB에 `queued`로 남지 않는다
    assert json.loads(jr.row(target)["error_json"])["error_info"]["kind"] == "other"
    # 워커는 계속 돈다 — 다음 잡은 정상 실행
    nxt = _jid("zz_explain")
    job_runner.submit(nxt, _record("explain", document_id=5), wake=job_runner.ensure_worker)
    assert _wait_until(lambda: _mem_status(nxt) == "done")
    assert jr.fake.calls == [nxt]
    assert job_runner.CURRENT_JOB_ID is None


def test_start_record_succeeding_on_the_second_try_runs_the_handler_once(jr, monkeypatch):
    real = jr.store.record_started
    attempts: list = []

    def flaky(job_id, started_at):
        attempts.append(job_id)
        if len(attempts) == 1:
            raise RuntimeError("busy")
        return real(job_id, started_at)

    monkeypatch.setattr(jr.store, "record_started", flaky)
    jid = _jid("zz_explain")
    job_runner.submit(jid, _record("explain", document_id=5), wake=job_runner.ensure_worker)
    assert _wait_until(lambda: _mem_status(jid) == "done")
    assert len(attempts) == 2 and jr.fake.calls == [jid]
    assert jr.row(jid)["status"] in ("running", "done")


def test_start_record_zero_rows_is_not_an_error(jr, monkeypatch):
    """영속되지 않은 잡(등록 INSERT가 실패했던 잡)은 시작 기록이 0행이어도 핸들러가 호출된다."""
    monkeypatch.setattr(jr.store, "record_submitted", lambda *a, **k: None)
    jid = _jid("zz_explain")
    job_runner.submit(jid, _record("explain", document_id=5), wake=job_runner.ensure_worker)
    assert _wait_until(lambda: _mem_status(jid) == "done")
    assert jr.fake.calls == [jid] and jr.row(jid) is None


# ===========================================================================
# V-3 G1 — 실행 중 1 + 대기 2 → 사망 → 복구
# ===========================================================================
def _g1_setup(jr: _Env):
    """실행 중 1(핸들러 안에서 대기 · run A) + 대기 2(run B·C). 반환 = (ids, run_ids)."""
    run_a, run_b, run_c = jr.new_run("queued"), jr.new_run("queued"), jr.new_run("queued")
    j1, j2, j3 = _jid("zz_g1_run"), _jid("zz_g1_q1"), _jid("zz_g1_q2")
    jr.fake.behavior[j1] = jr.fake.hold_then_die()
    job_runner.submit(j1, _record("convert", _url="https://example.test/a", _run_id=run_a), wake=job_runner.ensure_worker)
    assert jr.fake.entered.wait(5)
    job_runner.submit(j2, _record("convert", _url="https://example.test/b", _run_id=run_b), wake=job_runner.ensure_worker)
    job_runner.submit(j3, _record("fetch", _url="https://example.test/c", _run_id=run_c), wake=job_runner.ensure_worker)
    assert jr.row(j1)["status"] == "running"
    assert jr.row(j2)["status"] == "queued" and jr.row(j3)["status"] == "queued"
    assert jr.run_status(run_a) == "converting"  # `started` 훅
    return (j1, j2, j3), (run_a, run_b, run_c)


def test_g1_recover_requeues_waiting_jobs_in_order_and_interrupts_the_running_one(jr):
    (j1, j2, j3), (run_a, run_b, run_c) = _g1_setup(jr)
    jr.die()  # 프로세스 사망 — 종료 기록 0 · 메모리 초기화
    assert jr.row(j1)["status"] == "running"  # 사망 직후 DB는 사망 전 그대로

    summary = job_recovery.recover_on_startup()

    assert summary["requeued"] == [j2, j3]  # 등록순
    assert summary["interrupted"] == [j1]
    assert jr.row(j1)["status"] == "interrupted" and jr.row(j1)["finished_at"] is not None
    info = json.loads(jr.row(j1)["error_json"])["error_info"]
    assert info["kind"] == "interrupted" and info["message"] == INTERRUPTED_MESSAGE and info["action"] == INTERRUPTED_ACTION
    # 목록: 중단 잡은 `interrupted`(+error_info) · 대기 잡 2는 `queued`
    items = {it["job_id"]: it for it in job_runner.list_overview()["items"]}
    assert items[j1]["status"] == "interrupted" and items[j1]["error_info"]["kind"] == "interrupted"
    assert items[j2]["status"] == "queued" and items[j3]["status"] == "queued"
    # ⓙ 반입 건: 중단 잡만 가진 run = expired · 재투입 잡의 run = 진행 상태 유지 · 고착 0
    assert jr.run_status(run_a) == "expired"
    assert jr.run_status(run_b) == "queued" and jr.run_status(run_c) == "queued"
    assert jr.in_progress_runs_without_live_job() == []
    expired = [e for e in jr.run_events(run_a) if e.type == "expired"]
    assert len(expired) == 1 and expired[0].message == EXPIRED_MESSAGE and '"server_restart"' in expired[0].detail_json
    assert jr.fake.calls == [j1]  # 복구가 중단 잡의 핸들러를 다시 부르지 않았다

    jr.fake.gate.set()  # 사라진 스레드(= 옛 핸들러)가 놓여난다
    assert _wait_until(lambda: _mem_status(j2) == "done" and _mem_status(j3) == "done")
    assert jr.fake.calls == [j1, j2, j3]  # 등록순 실행 · 중단 잡 추가 호출 0
    assert _wait_until(lambda: jr.run_status(run_b) == "review_ready" and jr.run_status(run_c) == "review_ready")
    assert jr.run_status(run_a) == "expired"
    assert jr.row(j1)["status"] == "interrupted"  # 옛 핸들러의 늦은 종료가 되돌리지 않는다
    assert _wait_until(lambda: jr.row(j2)["status"] == "done" and jr.row(j3)["status"] == "done")
    assert jr.in_progress_runs_without_live_job() == []


def test_g1_over_two_lifespans_with_http_list(jr):
    with TestClient(main.app):  # 기동 1(빈 DB 복구)
        pass
    (j1, j2, j3), (run_a, run_b, run_c) = _g1_setup(jr)
    jr.die()
    with TestClient(main.app) as client:  # 기동 2 — lifespan이 복구한다
        body = client.get("/api/llm/jobs").json()
        by_id = {it["job_id"]: it for it in body["items"]}
        assert by_id[j1]["status"] == "interrupted" and by_id[j1]["error_info"]["kind"] == "interrupted"
        assert by_id[j2]["status"] == "queued" and by_id[j3]["status"] == "queued"
        assert body["queue"] == {"paused": False, "concurrency": 1}
        assert jr.run_status(run_a) == "expired" and jr.run_status(run_b) == "queued"
        assert jr.in_progress_runs_without_live_job() == []
        assert jr.fake.calls == [j1]
        jr.fake.gate.set()
        assert _wait_until(lambda: _mem_status(j2) == "done" and _mem_status(j3) == "done")
        assert jr.fake.calls == [j1, j2, j3]
        assert _wait_until(lambda: jr.run_status(run_b) == "review_ready" and jr.run_status(run_c) == "review_ready")
        by_id = {it["job_id"]: it for it in client.get("/api/llm/jobs").json()["items"]}
        assert by_id[j1]["status"] == "interrupted" and by_id[j2]["status"] == "done" and by_id[j3]["status"] == "done"


def test_recovery_without_jobs_table_falls_back_to_expiring_every_in_progress_run(migrated_db, monkeypatch):
    with migrated_db.begin() as conn:
        conn.exec_driver_sql("DROP TABLE jobs")
    factory = sessionmaker(autocommit=False, autoflush=False, bind=migrated_db)
    monkeypatch.setattr(database, "engine", migrated_db)
    monkeypatch.setattr(database, "SessionLocal", factory)
    monkeypatch.setattr(import_run_service, "_session_factory", factory)
    with factory() as db:
        run = import_run_service.create_run(db, kind="convert_file", label="t", status="converting")
        db.commit()
        run_id = run.id
    summary = job_recovery.recover_on_startup()
    assert summary["installed"] is False and not job_runner.has_store()  # 영속 0 = stage-69 동작
    with factory() as db:
        assert db.get(models.ImportRun, run_id).status == "expired"  # 종전 정리(전부 expired)


# ===========================================================================
# V-4 재투입 표
# ===========================================================================
def _seed_for_table(jr: _Env, kind: str, status: str) -> str:
    extra = {"document_id": 7, "_prompt": "PROMPT-BODY"}
    if kind in ("convert", "fetch", "split_analyze"):
        extra = {"_url": "https://example.test/x", "_split_id": "sp_x"} if kind == "split_analyze" else {"_url": "https://example.test/x"}
    for key in SESSION_REF_KINDS.values():
        extra[key] = f"ref_{kind}"
    return jr.seed(kind, status, **extra)


@pytest.mark.parametrize("kind", sorted(KIND_HANDLERS))
def test_requeue_table_queued_rows(paused, monkeypatch, kind):
    jid = _seed_for_table(paused, kind, "queued")
    created = paused.row(jid)["created_at"]

    def no_insert(*args, **kwargs):
        raise AssertionError("재투입이 INSERT를 탔다")

    monkeypatch.setattr(paused.store, "record_submitted", no_insert)  # 재투입 = 같은 job_id의 기존 행(INSERT 없음)
    summary = job_recovery.recover_on_startup()
    row = paused.row(jid)
    if kind in REQUEUEABLE:
        assert jid in summary["requeued"] and row["status"] == "queued"  # 같은 job_id · 행 그대로(`queued`)
        with job_runner.JOBS_LOCK:
            rec = job_runner.JOBS[jid]
        assert rec["status"] == "running" and rec["kind"] == kind  # 내부 literal(대기·실행 공용)
        assert rec["created_at"] == created and rec["_label"] == f"label-{kind}"
        assert not rec.get("_interrupted")
    else:
        assert jid in summary["interrupted"] and row["status"] == "interrupted"
        assert summary["requeued"] == []
        with job_runner.JOBS_LOCK:
            rec = job_runner.JOBS[jid]
        assert rec["status"] == "error" and rec["_interrupted"] is True
        assert rec["_error_info"]["kind"] == "interrupted"
        # 세션 의존 kind — ref의 id 값은 null([화면으로 이동] 미노출)
        assert job_runner.job_ref(rec) == {k: None for k in job_runner.job_ref(rec)}
    assert paused.fake.calls == []


@pytest.mark.parametrize("kind", sorted(KIND_HANDLERS))
def test_requeue_table_running_rows_are_always_interrupted(paused, kind):
    jid = _seed_for_table(paused, kind, "running")
    summary = job_recovery.recover_on_startup()
    assert summary["requeued"] == [] and jid in summary["interrupted"]
    assert paused.row(jid)["status"] == "interrupted" and paused.row(jid)["finished_at"] is not None
    assert json.loads(paused.row(jid)["error_json"])["error_info"]["kind"] == "interrupted"
    with job_runner.JOBS_LOCK:
        rec = job_runner.JOBS[jid]
    assert rec["status"] == "error" and rec["_interrupted"] is True
    assert paused.fake.calls == []  # 어떤 kind도 재실행하지 않는다
    item = next(it for it in job_runner.list_overview()["items"] if it["job_id"] == jid)
    assert item["status"] == "interrupted"


def test_requeue_order_follows_created_at(paused):
    now = dt.datetime.now()
    late = paused.seed("explain", created_at=now - dt.timedelta(minutes=1), document_id=1)
    early = paused.seed("regenerate", created_at=now - dt.timedelta(minutes=30), document_id=2)
    mid = paused.seed("convert", created_at=now - dt.timedelta(minutes=10), _url="https://example.test/m")
    summary = job_recovery.recover_on_startup()
    assert summary["requeued"] == [early, mid, late]


def test_file_convert_requeues_only_when_its_tmp_file_exists(paused):
    present = storage_paths.CONVERT_TMP_DIR / "cvt_present_a.txt"
    present.write_text("원본", encoding="utf-8")
    ok = paused.seed("convert", _tmp_path=str(present), _source_filename="a.txt")
    gone = paused.seed("convert", _tmp_path=str(storage_paths.CONVERT_TMP_DIR / "cvt_gone_b.txt"), _source_filename="b.txt")
    summary = job_recovery.recover_on_startup()
    assert summary["requeued"] == [ok] and summary["interrupted"] == [gone]
    assert paused.row(gone)["status"] == "interrupted" and present.exists()


def test_queued_row_older_than_seven_days_is_interrupted(paused):
    old = paused.seed("explain", created_at=dt.datetime.now() - dt.timedelta(days=8), document_id=1)
    fresh = paused.seed("explain", created_at=dt.datetime.now() - dt.timedelta(days=6), document_id=1)
    summary = job_recovery.recover_on_startup()
    assert summary["interrupted"] == [old] and summary["requeued"] == [fresh]


def test_queued_row_with_null_payload_is_interrupted(paused):
    jid = paused.seed("explain", document_id=1, _unserializable=object())  # 직렬화 실패 → payload NULL
    assert paused.row(jid)["payload_json"] is None
    summary = job_recovery.recover_on_startup()
    assert summary["interrupted"] == [jid] and summary["requeued"] == []
    assert paused.row(jid)["status"] == "interrupted"


def test_interrupted_does_not_call_the_failure_collector(paused, monkeypatch):
    calls: list = []
    monkeypatch.setattr(improve_service, "collect_job_failure", lambda *a, **k: calls.append((a, k)))
    run_id = paused.new_run("converting")
    paused.seed("convert", "running", _url="https://example.test/x", _run_id=run_id)
    paused.seed("convert", "queued", _url="https://example.test/y", created_at=dt.datetime.now() - dt.timedelta(days=9))
    job_recovery.recover_on_startup()
    assert calls == []


def test_split_run_with_one_interrupted_piece_and_one_requeued_piece(jr):
    run_id = jr.new_run("splitting", split_id="sp_t", chunks_total=2)
    p1 = jr.seed("convert", "running", _url="https://example.test/p1", _run_id=run_id, _split_id="sp_t", _split_chunk_index=1)
    p2 = jr.seed("convert", "queued", _url="https://example.test/p2", _run_id=run_id, _split_id="sp_t", _split_chunk_index=2)
    job_runner.pause()
    job_recovery.recover_on_startup()
    summary = jr.run_summary(run_id)
    assert summary["chunks_failed"] == 1  # 조각 1 중단 = 실패 누적
    assert jr.run_status(run_id) == "splitting"  # 재투입된 조각 2가 남아 닫히지 않는다
    failed = [e for e in jr.run_events(run_id) if e.type == "job_failed"]
    assert len(failed) == 1
    detail = json.loads(failed[0].detail_json)
    assert detail["job_id"] == p1 and detail["error_kind"] == "interrupted" and detail["message"] == INTERRUPTED_MESSAGE
    # 조각 2가 이어 돈다 → 산출 preview 부착 · 상태 review_ready · 실패 수 그대로
    job_runner.resume()
    assert _wait_until(lambda: _mem_status(p2) == "done")
    assert _wait_until(lambda: jr.run_status(run_id) == "review_ready")
    assert jr.run_summary(run_id)["chunks_failed"] == 1
    assert jr.fake.calls == [p2]


def test_split_run_with_every_piece_interrupted_closes_the_run(jr):
    run_id = jr.new_run("splitting", split_id="sp_u", chunks_total=2)
    jr.seed("convert", "running", _url="https://example.test/p1", _run_id=run_id, _split_id="sp_u", _split_chunk_index=1)
    jr.seed("convert", "running", _url="https://example.test/p2", _run_id=run_id, _split_id="sp_u", _split_chunk_index=2)
    job_recovery.recover_on_startup()
    assert jr.run_summary(run_id)["chunks_failed"] == 2
    assert jr.run_status(run_id) in ("failed", "expired")  # 산출 0 + 전 조각 종료 → 닫힌다
    assert jr.in_progress_runs_without_live_job() == []


def test_terminal_rows_within_ttl_return_to_the_list_and_session_done_rows_do_not(paused):
    done = paused.seed("regenerate", "done", document_id=3)
    sess_done = paused.seed("applied_exam", "done", gen_id="g1")
    sess_err = paused.seed("answer_key", "error", _key_id="k1")
    old = paused.seed("explain", "done", document_id=3)
    with paused.factory() as db:  # 1시간 밖
        row = db.get(models.Job, old)
        row.finished_at = dt.datetime.now() - dt.timedelta(hours=2)
        db.commit()
    job_recovery.recover_on_startup()
    items = {it["job_id"]: it for it in job_runner.list_overview()["items"]}
    assert items[done]["status"] == "done" and items[done]["ref"] == {"document_id": 3}
    assert sess_done not in items and old not in items
    assert items[sess_err]["status"] == "error" and items[sess_err]["ref"] == {"key_id": None}


# ===========================================================================
# V-5 복원 · 기동 청소 · FB-56ⓑ
# ===========================================================================
def test_after_restore_interrupts_every_unfinished_row_without_requeue_and_expires_runs(paused):
    run_id = paused.new_run("converting")
    q = paused.seed("explain", "queued", document_id=1)
    r = paused.seed("convert", "running", _url="https://example.test/r", _run_id=run_id)
    done = paused.seed("regenerate", "done", document_id=2)
    stale = _jid("zz_stale")
    with job_runner.JOBS_LOCK:
        job_runner.JOBS[stale] = _record("explain", status="done")  # 복원 전 메모리의 잔재 — 비워진다

    summary = job_recovery.after_restore()

    assert summary["interrupted"] == 2
    assert paused.row(q)["status"] == "interrupted" and paused.row(r)["status"] == "interrupted"
    assert paused.row(done)["status"] == "done"
    with job_runner.JOBS_LOCK:
        assert stale not in job_runner.JOBS
        assert job_runner.JOBS[q]["_interrupted"] is True and job_runner.JOBS[r]["_interrupted"] is True
        assert all(j["status"] != "running" for j in job_runner.JOBS.values())  # 재투입 0
    assert job_runner.QUEUE.empty()
    assert paused.fake.calls == []
    assert paused.run_status(run_id) == "expired"
    assert paused.in_progress_runs_without_live_job() == []


def test_restore_backup_calls_after_restore_end_to_end(jr, monkeypatch, tmp_path, _migrated_template):
    # 백업 원본 = 미종료 잡 행 + 진행 상태 run을 가진 DB(VACUUM INTO — create_backup과 같은 방식)
    run_id = jr.new_run("converting")
    q = jr.seed("explain", "queued", document_id=1)
    r = jr.seed("convert", "running", _url="https://example.test/r", _run_id=run_id)
    backups = tmp_path / "bk"
    backups.mkdir()
    src_path = Path(database.engine.url.database)
    conn = sqlite3.connect(str(src_path))
    try:
        conn.execute(f"VACUUM INTO '{(backups / 'bk_job.db').as_posix()}'")
    finally:
        conn.close()
    # 복원 대상 = 빈 라이브 DB(별도 파일) — 실 study.db 무접촉
    live = tmp_path / "live.db"
    shutil.copyfile(_migrated_template, live)
    live_engine = create_engine(f"sqlite:///{live.as_posix()}", connect_args={"check_same_thread": False})
    live_factory = sessionmaker(autocommit=False, autoflush=False, bind=live_engine)
    monkeypatch.setattr(backup_service, "BACKUPS_DIR", backups)
    monkeypatch.setattr(backup_service, "SOURCES_DIR", tmp_path / "no_sources")
    monkeypatch.setattr(backup_service, "DB_PATH", live)
    monkeypatch.setattr(database, "engine", live_engine)
    monkeypatch.setattr(database, "SessionLocal", live_factory)
    monkeypatch.setattr(import_run_service, "_session_factory", live_factory)
    monkeypatch.setattr(backup_service, "create_backup", lambda label="manual": {"id": "pre_fake"})
    stale = _jid("zz_stale")
    with job_runner.JOBS_LOCK:
        job_runner.JOBS[stale] = _record("explain", status="done")
    try:
        result = backup_service.restore_backup("bk_job", "RESTORE")
        assert result == {"restored_from": "bk_job", "pre_restore_backup": "pre_fake"}
        with live_factory() as db:
            assert db.get(models.Job, q).status == "interrupted" and db.get(models.Job, r).status == "interrupted"
            assert db.get(models.ImportRun, run_id).status == "expired"
        with job_runner.JOBS_LOCK:
            assert stale not in job_runner.JOBS and job_runner.JOBS[r]["_interrupted"] is True
        assert jr.fake.calls == []
    finally:
        live_engine.dispose()


def test_restore_response_is_still_success_when_after_restore_fails(jr, monkeypatch, tmp_path, _migrated_template):
    backups = tmp_path / "bk"
    backups.mkdir()
    shutil.copyfile(_migrated_template, backups / "bk_x.db")
    live = tmp_path / "live.db"
    shutil.copyfile(_migrated_template, live)
    live_engine = create_engine(f"sqlite:///{live.as_posix()}", connect_args={"check_same_thread": False})
    monkeypatch.setattr(backup_service, "BACKUPS_DIR", backups)
    monkeypatch.setattr(backup_service, "SOURCES_DIR", tmp_path / "no_sources")
    monkeypatch.setattr(backup_service, "DB_PATH", live)
    monkeypatch.setattr(database, "engine", live_engine)
    monkeypatch.setattr(backup_service, "create_backup", lambda label="manual": {"id": "pre_fake"})

    def boom():
        raise RuntimeError("복원 후 정리 실패")

    monkeypatch.setattr(job_recovery, "after_restore", boom)
    try:
        assert backup_service.restore_backup("bk_x", "RESTORE")["restored_from"] == "bk_x"
    finally:
        live_engine.dispose()


def test_startup_sweep_deletes_unreferenced_files_only_directly_under_convert_tmp(paused, tmp_path):
    base = storage_paths.CONVERT_TMP_DIR
    kept = base / "cvt_kept_a.txt"
    kept.write_text("재투입 잡 파일", encoding="utf-8")
    orphan = base / "cvt_orphan_z.txt"
    orphan.write_text("미참조", encoding="utf-8")
    interrupted_file = base / "cvt_int_b.txt"
    interrupted_file.write_text("중단 잡 파일", encoding="utf-8")
    sub = base / "subdir"
    sub.mkdir()
    inner = sub / "inner.txt"
    inner.write_text("하위 디렉터리", encoding="utf-8")
    outside = tmp_path / "outside_convert_tmp.txt"
    outside.write_text("밖", encoding="utf-8")
    sibling_dir = base.parent / "_iso_sources_images"  # sources/images 격리본 — convert_tmp의 형제
    sibling = sibling_dir / "img.png"
    sibling.write_bytes(b"png")

    ok = paused.seed("convert", "queued", _tmp_path=str(kept), _source_filename="a.txt")
    paused.seed("convert", "running", _tmp_path=str(interrupted_file), _source_filename="b.txt")
    summary = job_recovery.recover_on_startup()

    assert summary["requeued"] == [ok]
    assert kept.exists()  # 재투입 잡의 파일 보존
    assert not orphan.exists()  # 미참조 삭제
    assert not interrupted_file.exists()  # interrupted 잡의 파일 = 종료 잡 파일 정리의 연장
    assert inner.exists() and sub.is_dir()  # 하위 디렉터리 무접촉
    assert outside.exists() and sibling.exists()  # CONVERT_TMP_DIR 밖 무접촉


def test_startup_sweep_goes_through_cleanup_job_tmp(paused, monkeypatch):
    seen: list = []
    real = jobs_base._cleanup_job_tmp

    def spy(paths):
        seen.append(sorted(Path(p).name for p in paths))
        return real(paths)

    job_runner.configure(cleanup=spy)
    try:
        (storage_paths.CONVERT_TMP_DIR / "cvt_o1.txt").write_text("x", encoding="utf-8")
        (storage_paths.CONVERT_TMP_DIR / "cvt_o2.txt").write_text("x", encoding="utf-8")
        job_recovery.recover_on_startup()
    finally:
        job_runner.configure(cleanup=jobs_base._cleanup_job_tmp)
    assert seen == [["cvt_o1.txt", "cvt_o2.txt"]]  # 삭제 호출 1곳(경로 목록을 넘긴다)


def test_worker_death_recovery_terminates_the_dead_jobs_subprocess_and_stream_once(jr, monkeypatch):
    order: list = []

    class _Proc:
        pid = 4242

    class _Stream:
        def close(self):
            order.append("close")

    proc, stream = _Proc(), _Stream()
    terminated: list = []
    monkeypatch.setattr(job_runner, "terminate_process_tree", lambda p: (terminated.append(p), order.append("terminate")))
    jid = _jid("zz_dead")
    rec = _record("convert", _url="https://example.test/d")
    rec["_proc"], rec["_api_stream"] = proc, stream
    with job_runner.JOBS_LOCK:
        job_runner.JOBS[jid] = rec
        job_runner.CURRENT_JOB_ID = jid
        job_runner._CURRENT_RECORD = (jid, rec)

    def subscriber(event, snap):
        if snap["job_id"] == jid:
            order.append(event)

    job_runner.on_event(subscriber)
    dead = threading.Thread(target=lambda: None)
    dead.start()
    dead.join()
    monkeypatch.setattr(job_runner, "_WORKER_THREAD", dead)  # 사망한 워커
    monkeypatch.setattr(job_runner, "worker_loop", lambda: None)  # 재기동 스레드는 즉시 끝난다(전역 워커를 늘리지 않는다)
    try:
        job_runner._check_worker(start_if_never=False)
    finally:
        job_runner._SUBSCRIBERS.remove(subscriber)
    assert terminated == [proc]  # 1회
    assert order == ["terminate", "close", "failed"]  # 종료 → `failed` 이벤트
    assert rec["status"] == "error" and job_runner.CURRENT_JOB_ID is None


def test_worker_death_without_handles_calls_no_terminate(jr, monkeypatch):
    called: list = []
    monkeypatch.setattr(job_runner, "terminate_process_tree", lambda p: called.append(p))
    jid = _jid("zz_dead")
    rec = _record("explain", document_id=1)
    with job_runner.JOBS_LOCK:
        job_runner.JOBS[jid] = rec
        job_runner.CURRENT_JOB_ID = jid
        job_runner._CURRENT_RECORD = (jid, rec)
    dead = threading.Thread(target=lambda: None)
    dead.start()
    dead.join()
    monkeypatch.setattr(job_runner, "_WORKER_THREAD", dead)
    monkeypatch.setattr(job_runner, "worker_loop", lambda: None)
    job_runner._check_worker(start_if_never=False)
    assert called == [] and rec["status"] == "error"


# ===========================================================================
# V-9 유출 0 — 불변 규칙 1
# ===========================================================================
def test_responses_never_carry_payload_columns_or_prompt_text(paused):
    secret = "SECRET-PROMPT-BODY-변환지시문"
    requeued = paused.seed("regenerate", "queued", document_id=3, _prompt=secret)
    interrupted = paused.seed("explain", "running", document_id=3, _prompt=secret)
    job_recovery.recover_on_startup()
    http = TestClient(main.app)  # lifespan 없이

    res = http.get("/api/llm/jobs")
    assert res.status_code == 200
    text = res.text
    assert "payload_json" not in text and "_prompt" not in text and secret not in text
    items = {it["job_id"]: it for it in res.json()["items"]}
    assert items[requeued]["status"] == "queued" and items[interrupted]["status"] == "interrupted"

    for body in (regenerate_job.get_regenerate_job(3, requeued), explain_job.get_explain_job(3, interrupted)):
        dumped = json.dumps(body, ensure_ascii=False, default=str)
        assert "payload_json" not in dumped and "_prompt" not in dumped and secret not in dumped
    state = explain_job.get_explain_job(3, interrupted)
    assert state["status"] == "error" and state["error_info"]["kind"] == "interrupted"  # kind별 상태 응답 = error 그대로
    assert state["error_info"]["message"] == INTERRUPTED_MESSAGE


def test_interrupted_job_cannot_be_cancelled_but_can_be_dismissed(paused):
    jid = paused.seed("convert", "running", _url="https://example.test/x")
    job_recovery.recover_on_startup()
    http = TestClient(main.app)
    cancel = http.post(f"/api/llm/jobs/{jid}/cancel")
    assert cancel.status_code == 409  # 종료 상태 — 기존 문구
    dismiss = http.delete(f"/api/llm/jobs/{jid}")
    assert dismiss.status_code == 200
    assert paused.row(jid) is None  # 지우기 = 행 삭제


# ===========================================================================
# 검토 중요 1 — 복원 뒤 큐 잔재로 `interrupted` 잡이 실행되지 않는다
# ===========================================================================
def test_restore_never_runs_interrupted_jobs_left_in_the_lane_queues(jr):
    job_runner.pause()  # 대기 잡 X·Y (워커는 하나를 집은 채 보류 · 나머지는 큐에 남는다)
    x = _jid("zz_explain")
    y = _jid("zz_explain")
    for jid in (x, y):
        job_runner.submit(jid, _record("explain", document_id=1), wake=job_runner.ensure_worker)
    job_runner.cancel(x)
    job_runner.cancel(y)  # 메모리·DB `cancelled` · id는 큐에 남는다
    with jr.factory() as db:  # 복원본 = 백업 시점의 DB: 두 잡이 `queued`
        for jid in (x, y):
            row = db.get(models.Job, jid)
            row.status, row.finished_at, row.error_json = "queued", None, None
        db.commit()

    summary = job_recovery.after_restore()

    assert summary["interrupted"] == 2
    assert job_runner.QUEUE.empty() and job_runner.IQUEUE.empty()  # (ⓑ) 두 레인 큐의 잔재 제거
    job_runner.IQUEUE.put(x)  # (ⓐ) 그래도 남은 잔재가 있었다면 — 종료 상태 레코드는 워커가 건너뛴다
    job_runner.resume()
    time.sleep(0.3)
    assert jr.fake.calls == []  # 재개 뒤에도 핸들러 호출 0
    for jid in (x, y):
        with job_runner.JOBS_LOCK:
            rec = job_runner.JOBS[jid]
        assert rec["status"] == "error" and rec["_interrupted"] is True  # 메모리 `interrupted` 유지
        assert jr.row(jid)["status"] == "interrupted"  # DB도 유지


# ===========================================================================
# 검토 경미 1 — 등록 INSERT 전에 도착한 취소가 DB `queued` 행으로 남지 않는다
# ===========================================================================
def test_cancel_arriving_before_the_insert_still_ends_as_cancelled_in_the_db(jr, monkeypatch):
    real = jr.store.record_submitted
    in_insert, proceed = threading.Event(), threading.Event()

    def slow_insert(job_id, job):
        in_insert.set()
        assert proceed.wait(10)
        return real(job_id, job)

    monkeypatch.setattr(jr.store, "record_submitted", slow_insert)
    jid = _jid("zz_explain")
    t = threading.Thread(
        target=lambda: job_runner.submit(jid, _record("explain", document_id=1), wake=lambda: None), daemon=True
    )
    t.start()
    assert in_insert.wait(5)
    job_runner.cancel(jid)  # 레지스트리엔 있고 행은 아직 없다 → 종료 기록 0행
    proceed.set()
    t.join(5)
    assert not t.is_alive()
    row = jr.row(jid)
    assert row["status"] == "cancelled" and row["finished_at"] is not None  # INSERT 뒤 종료 기록 재시도
    # 사망 모사 + 기동 복구 — 재투입·실행 0
    jr.die()
    summary = job_recovery.recover_on_startup()
    assert jid not in summary["requeued"] and jr.fake.calls == []
    assert jr.row(jid)["status"] == "cancelled"


def test_s76_active_tmp_paths_collects_under_lock(monkeypatch):
    live = {"id": "live", "status": "running", "_tmp_path": "a.tmp", "_extra_tmp_paths": ["a.extra"]}
    done = {"id": "done", "status": "done", "_tmp_path": "b.tmp", "_extra_tmp_paths": ["b.extra"]}
    monkeypatch.setattr(job_runner, "JOBS", {"live": live, "done": done})
    locked_seen = []
    original = job_runner._job_tmp_paths

    def _spy(job):
        locked_seen.append(job_runner.JOBS_LOCK.locked())
        return original(job)

    monkeypatch.setattr(job_runner, "_job_tmp_paths", _spy)
    assert job_runner.active_tmp_paths() == ["a.tmp", "a.extra"]
    assert locked_seen and all(locked_seen)
