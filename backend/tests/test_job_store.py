"""stage-70 V-1(PR-B) — `jobs` DDL · 저장소(`job_store`) · write-through 4시점 · 직렬화 · 미주입 = DB 접근 0.

DB = 임시 파일 SQLite(Alembic head 템플릿 복사 — conftest `persistent_jobs`) · LLM 0 · 서버 구동 0.
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
import time
import uuid

import pytest
from fastapi.testclient import TestClient

import database
import main
from services.jobs import explain as explain_job
from services.jobs import _base as jobs_base
from services import import_run_service, job_recovery, job_runner, job_store
from services.job_store import DISPLAY_KEYS, RESULT_MAX_BYTES, RUNTIME_KEYS, JobStore

HEAD_BEFORE_JOBS = "f3a7c9e2b815"


def _wait_until(pred, timeout: float = 8.0, interval: float = 0.01) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return True
        time.sleep(interval)
    return pred()


def _record(kind: str, **overrides) -> dict:
    job = jobs_base._new_job_base(kind, resolved_engine="claude-cli", requested_engine="claude-cli", model="m1")
    job["_label"] = f"label-{kind}"
    job.update(overrides)
    return job


def _jid(prefix: str = "zz_js") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


# ===========================================================================
# B-1 DDL · Alembic 왕복
# ===========================================================================
def test_jobs_table_matches_master_6_2(alembic_runner):
    alembic_runner("upgrade", "head")
    conn = sqlite3.connect(alembic_runner.path)
    try:
        cols = {r[1]: r for r in conn.execute("PRAGMA table_info(jobs)")}  # name -> (cid,name,type,notnull,dflt,pk)
        expected = {  # name: (type, notnull)
            "id": ("TEXT", 1), "kind": ("TEXT", 1), "status": ("TEXT", 1), "payload_json": ("TEXT", 0),
            "result_json": ("TEXT", 0), "error_json": ("TEXT", 0), "run_id": ("INTEGER", 0),
            "created_at": ("DATETIME", 1), "started_at": ("DATETIME", 0), "finished_at": ("DATETIME", 0),
            "updated_at": ("DATETIME", 1),
        }
        assert list(cols) == list(expected)  # 컬럼 11개 · 순서까지 §6.2와 같다
        for name, (typ, notnull) in expected.items():
            assert cols[name][2] == typ and cols[name][3] == notnull, name
            assert cols[name][4] is None, f"{name}에 DEFAULT가 있다"  # 시각 4종 포함 DEFAULT 없음
        assert cols["id"][5] == 1 and sum(r[5] for r in cols.values()) == 1  # PK = id 단독
        fks = list(conn.execute("PRAGMA foreign_key_list(jobs)"))
        assert [(r[2], r[3], r[4]) for r in fks] == [("import_runs", "run_id", "id")]
        explicit_indexes = [
            r[1] for r in conn.execute("PRAGMA index_list(jobs)") if not r[1].startswith("sqlite_autoindex")
        ]
        assert explicit_indexes == []  # 인덱스 없음(의도)
    finally:
        conn.close()


def test_alembic_roundtrip_drops_and_recreates_jobs_and_keeps_fts_triggers(alembic_runner):
    def snapshot():
        conn = sqlite3.connect(alembic_runner.path)
        try:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            triggers = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'documents_fts_%'"
                )
            }
            return tables, triggers
        finally:
            conn.close()

    alembic_runner("upgrade", "head")
    tables, triggers = snapshot()
    assert "jobs" in tables and len(triggers) == 3
    alembic_runner("downgrade", HEAD_BEFORE_JOBS)
    tables, triggers = snapshot()
    assert "jobs" not in tables and "import_runs" in tables and len(triggers) == 3
    alembic_runner("upgrade", "head")
    tables, triggers = snapshot()
    assert "jobs" in tables and triggers == {"documents_fts_ai", "documents_fts_ad", "documents_fts_au"}


# ===========================================================================
# B-2 저장소 — 4시점 쓰기 · 조건부 UPDATE
# ===========================================================================
def test_four_write_points_on_the_store(persistent_jobs):
    store = persistent_jobs
    jid = _jid()
    job = _record("explain", document_id=7)
    store.record_submitted(jid, job)
    row = store.get(jid)
    assert row["status"] == "queued" and row["kind"] == "explain"
    assert row["created_at"] == job["created_at"]  # 잡 레코드와 같은 시계
    assert row["started_at"] is None and row["finished_at"] is None and row["result_json"] is None

    started = dt.datetime.now()
    assert store.record_started(jid, started) == 1
    row = store.get(jid)
    assert row["status"] == "running" and row["started_at"] == started

    finished = dt.datetime.now()
    assert store.record_finished(jid, "done", finished, result={"draft": {"explanation": "해설"}}) == 1
    row = store.get(jid)
    assert row["status"] == "done" and row["finished_at"] == finished
    assert json.loads(row["result_json"]) == {"draft": {"explanation": "해설"}}
    assert row["error_json"] is None and row["updated_at"] >= row["created_at"]

    assert store.record_dismissed(jid) == 1
    assert store.get(jid) is None
    assert store.record_dismissed(jid) == 0  # 이미 없다 = 0행(오류 아님)


def test_conditional_updates_never_reopen_a_closed_row(persistent_jobs):
    store = persistent_jobs
    jid = _jid()
    store.record_submitted(jid, _record("convert"))
    assert store.record_finished(jid, "cancelled", dt.datetime.now()) == 1  # 대기 중 취소
    # 취소 뒤 늦게 도착한 시작 기록 — `cancelled`를 `running`으로 되돌리지 않는다(0행)
    assert store.record_started(jid, dt.datetime.now()) == 0
    assert store.get(jid)["status"] == "cancelled"
    # 이미 닫힌 행은 종료 기록으로도 덮이지 않는다
    assert store.record_finished(jid, "done", dt.datetime.now(), result={"x": 1}) == 0
    row = store.get(jid)
    assert row["status"] == "cancelled" and row["result_json"] is None

    # 영속되지 않은 잡(행 없음)에 대한 시작·종료 기록 = 0행 · 예외 없음
    assert store.record_started("zz_never_inserted", dt.datetime.now()) == 0
    assert store.record_finished("zz_never_inserted", "error", dt.datetime.now(), error="x") == 0


def test_error_json_shape_and_list_rows_order(persistent_jobs):
    store = persistent_jobs
    now = dt.datetime.now()
    a, b = _jid("zz_a"), _jid("zz_b")
    store.record_submitted(b, _record("fetch", created_at=now - dt.timedelta(seconds=1)))
    store.record_submitted(a, _record("fetch", created_at=now - dt.timedelta(seconds=5)))
    info = {"kind": "other", "message": "m"}
    store.record_finished(a, "error", now, error=None, error_info=info)
    assert json.loads(store.get(a)["error_json"]) == {"error": None, "error_info": info}
    assert [r["id"] for r in store.list_rows()] == [a, b]  # 등록순
    assert [r["id"] for r in store.list_rows(["queued"])] == [b]


# ===========================================================================
# 직렬화
# ===========================================================================
def test_requeueable_payload_drops_runtime_keys_and_keeps_the_rest(persistent_jobs):
    store = persistent_jobs
    jid = _jid()
    job = _record(
        "convert", _tmp_path="C:/tmp/x.pdf", _source_filename="x.pdf", _category_path="A/B", _run_id=None,
        _prompt="프롬프트 문자열", _split_chunk_ids=["c1", "c2"], _extra_tmp_paths=["C:/tmp/y"],
    )
    job["_proc"], job["_api_stream"] = object(), object()  # 런타임 핸들 — 어떤 경우에도 payload에 들어가지 않는다
    store.record_submitted(jid, job)
    payload = json.loads(store.get(jid)["payload_json"])
    assert not (set(payload) & RUNTIME_KEYS)  # 런타임 키 부재
    assert payload["_tmp_path"] == "C:/tmp/x.pdf" and payload["_source_filename"] == "x.pdf"
    assert payload["_prompt"] == "프롬프트 문자열" and payload["_split_chunk_ids"] == ["c1", "c2"]
    assert payload["_label"] == "label-convert" and payload["_model"] == "m1"
    assert all(not isinstance(v, bytes) for v in payload.values())


def test_run_id_goes_to_the_column_not_the_payload(persistent_jobs, migrated_db):
    import models
    from services import import_run_service as irs

    with database.SessionLocal() as db:
        run = irs.create_run(db, kind="convert_file", label="t", status="queued")
        db.commit()
        run_id = run.id
    jid = _jid()
    persistent_jobs.record_submitted(jid, _record("convert", _run_id=run_id))
    row = persistent_jobs.get(jid)
    assert row["run_id"] == run_id
    assert "_run_id" not in json.loads(row["payload_json"])
    assert models.Job.__table__.c.run_id.foreign_keys  # FK 선언 유지


@pytest.mark.parametrize("kind", ["answer_key", "applied_exam", "improve_proposal", "improve_regression"])
def test_non_requeueable_kinds_keep_display_keys_only(persistent_jobs, kind):
    jid = _jid()
    job = _record(
        kind, _prompt="큰 문맥" * 100, _basis_docs=[{"content": "본문", "answer": "1"}], _case_ids=["c1"],
        _tmp_path="C:/tmp/a.txt", gen_id="gen_1", _key_id="ak_1", _reg_id="reg_1", _run_label="건",
    )
    persistent_jobs.record_submitted(jid, job)
    payload = json.loads(persistent_jobs.get(jid)["payload_json"])
    assert set(payload) <= DISPLAY_KEYS
    assert payload["gen_id"] == "gen_1" and payload["_label"] == f"label-{kind}"
    assert "_prompt" not in payload and "_basis_docs" not in payload and "_tmp_path" not in payload


def test_unserializable_value_makes_payload_null(persistent_jobs, caplog):
    jid = _jid()
    persistent_jobs.record_submitted(jid, _record("explain", _prompt=object()))  # 직렬화 불가 값(`default=` 훅 없음)
    assert persistent_jobs.get(jid)["payload_json"] is None
    assert persistent_jobs.get(jid)["status"] == "queued"  # 행 자체는 만든다(재투입 대상만 아니다)


def test_result_over_cap_or_unserializable_is_null(persistent_jobs):
    store = persistent_jobs
    big, odd, ok = _jid("zz_big"), _jid("zz_odd"), _jid("zz_ok")
    for jid in (big, odd, ok):
        store.record_submitted(jid, _record("explain"))
    store.record_finished(big, "done", dt.datetime.now(), result={"text": "가" * (RESULT_MAX_BYTES // 3 + 10)})
    store.record_finished(odd, "done", dt.datetime.now(), result={"x": object()})
    store.record_finished(ok, "done", dt.datetime.now(), result={"text": "나" * 1000})
    assert store.get(big)["status"] == "done" and store.get(big)["result_json"] is None
    assert store.get(odd)["status"] == "done" and store.get(odd)["result_json"] is None
    assert json.loads(store.get(ok)["result_json"]) == {"text": "나" * 1000}


# ===========================================================================
# B-3 write-through — 실제 워커 경유
# ===========================================================================
@pytest.fixture
def jobs_cleanup():
    ids: list[str] = []
    yield ids
    with job_runner.JOBS_LOCK:
        for jid in ids:
            job_runner.JOBS.pop(jid, None)
    job_runner.resume()


def _submit(kind: str, ids: list, **overrides) -> str:
    jid = _jid(f"zz_{kind}")
    ids.append(jid)
    job_runner.submit(jid, _record(kind, **overrides), wake=job_runner.ensure_worker)
    return jid


def test_worker_path_writes_queued_running_done_rows(persistent_jobs, jobs_cleanup, monkeypatch):
    import threading

    gate, started = threading.Event(), threading.Event()
    seen_in_handler = {}

    def handler(job_id, job):
        row = persistent_jobs.get(job_id)
        seen_in_handler["status"] = row["status"]  # 핸들러 호출 전에 `running` 기록이 끝나 있다
        seen_in_handler["started_at"] = row["started_at"]
        started.set()
        assert gate.wait(10)
        return {"draft": {"explanation": "x", "answer": None}}

    monkeypatch.setattr(explain_job, "_do_explain_job", handler)
    job_runner.pause()
    jid = _submit("explain", jobs_cleanup, document_id=5)
    assert persistent_jobs.get(jid)["status"] == "queued"  # 등록 즉시 INSERT(큐 투입 전)
    job_runner.resume()
    assert started.wait(5)
    assert seen_in_handler["status"] == "running" and seen_in_handler["started_at"] is not None
    gate.set()
    assert _wait_until(lambda: persistent_jobs.get(jid)["status"] == "done")
    row = persistent_jobs.get(jid)
    assert json.loads(row["result_json"]) == {"draft": {"explanation": "x", "answer": None}}
    assert row["finished_at"] is not None and row["started_at"] is not None

    job_runner.dismiss(jid)  # 지우기 = 행 삭제
    assert persistent_jobs.get(jid) is None


def test_worker_failure_writes_error_row_with_error_info(persistent_jobs, jobs_cleanup, monkeypatch):
    def boom(job_id, job):
        raise RuntimeError("내부 원문 — 응답에 싣지 않는다")

    monkeypatch.setattr(explain_job, "_do_explain_job", boom)
    jid = _submit("explain", jobs_cleanup, document_id=5)
    assert _wait_until(lambda: persistent_jobs.get(jid)["status"] == "error")
    err = json.loads(persistent_jobs.get(jid)["error_json"])
    assert err["error_info"]["kind"] == "other" and err["error_info"]["message"]


def test_cancel_waiting_job_writes_cancelled_row_and_it_is_never_started(persistent_jobs, jobs_cleanup, monkeypatch):
    called = []
    monkeypatch.setattr(explain_job, "_do_explain_job", lambda job_id, job: called.append(job_id) or {})
    job_runner.pause()
    jid = _submit("explain", jobs_cleanup, document_id=5)
    job_runner.cancel(jid)
    row = persistent_jobs.get(jid)
    assert row["status"] == "cancelled" and row["finished_at"] is not None
    job_runner.resume()
    time.sleep(0.2)
    assert called == [] and persistent_jobs.get(jid)["status"] == "cancelled"  # 워커가 건너뛴다 · 되돌리지 않는다


def test_store_write_failure_is_only_a_warning_and_the_job_still_runs(persistent_jobs, jobs_cleanup, monkeypatch, caplog):
    def broken(*args, **kwargs):
        raise RuntimeError("db locked")

    monkeypatch.setattr(persistent_jobs, "record_submitted", broken)
    # stage-70 PR-C(B-4): 시작 기록 실패는 더 이상 경고가 아니라 잡 `error` 확정이다(test_job_recovery V-2) — 여기선 제외.
    monkeypatch.setattr(persistent_jobs, "record_finished", broken)
    monkeypatch.setattr(explain_job, "_do_explain_job", lambda job_id, job: {"ok": 1})
    jid = _submit("explain", jobs_cleanup, document_id=5)
    assert _wait_until(lambda: job_runner.JOBS.get(jid, {}).get("status") == "done")  # 메모리로 진행
    assert "잡 영속 쓰기 실패" in caplog.text


def test_without_a_store_no_database_access_happens(jobs_cleanup, monkeypatch):
    assert not job_runner.has_store()

    def forbidden(*args, **kwargs):
        raise AssertionError("저장소 미주입인데 DB를 열었다")

    monkeypatch.setattr(database, "SessionLocal", forbidden)
    monkeypatch.setattr(explain_job, "_do_explain_job", lambda job_id, job: {"ok": 1})
    jid = _submit("explain", jobs_cleanup, document_id=5)
    assert _wait_until(lambda: job_runner.JOBS.get(jid, {}).get("status") == "done")
    job_runner.dismiss(jid)


# ===========================================================================
# install() · lifespan 주입 · 격리
# ===========================================================================
def test_install_injects_only_when_jobs_table_exists(persistent_jobs):
    job_runner.clear_store()
    assert job_recovery.install() is True and job_runner.has_store()
    assert job_recovery.install() is True  # 멱등
    job_runner.clear_store()


def test_install_skips_when_jobs_table_is_missing_with_one_warning(caplog):
    # 자동 격리 가드 = 빈 임시 DB(`jobs` 표 없음) → 주입 안 함 = 영속 0(stage-69 동작)
    assert job_recovery.install() is False
    assert not job_runner.has_store()
    assert "jobs 표가 없어" in caplog.text


def test_lifespan_installs_the_store_on_the_isolated_db_only(persistent_jobs, tmp_path, monkeypatch):
    job_runner.clear_store()
    factory = database.SessionLocal  # persistent_jobs가 패치해 둔 격리 DB 세션 팩토리
    monkeypatch.setattr(main, "SessionLocal", factory)
    monkeypatch.setattr(import_run_service, "_session_factory", factory)
    with TestClient(main.app) as client:
        assert client.get("/api/llm/jobs").status_code == 200
        assert job_runner.has_store()
    # 이 DB의 `jobs`만 쓴다 — 실 study.db 무접촉은 conftest 자동 가드(database.engine/SessionLocal 치환)가 보장한다.
    from sqlalchemy import inspect

    assert "jobs" in inspect(database.engine).get_table_names()


def test_store_injection_is_released_between_tests():
    """바로 위 lifespan 테스트가 주입한 저장소가 다음 테스트로 새지 않는다(conftest 자동 해제)."""
    assert not job_runner.has_store()


# ===========================================================================
# 검토 경미 3 — DoD 5: 백업 산출물(VACUUM INTO)에 `jobs` 표가 포함된다(코드 0 — 직접 단언)
# ===========================================================================
def test_create_backup_output_contains_the_jobs_table_and_rows(persistent_jobs, monkeypatch, tmp_path):
    from pathlib import Path

    from services import backup_service

    jid = _jid("zz_bk")
    persistent_jobs.record_submitted(jid, _record("explain", document_id=3))
    monkeypatch.setattr(backup_service, "DB_PATH", Path(database.engine.url.database))  # 격리 DB(Alembic head)
    monkeypatch.setattr(backup_service, "SOURCES_DIR", tmp_path / "no_sources")  # 실 sources/ 무접촉
    # BACKUPS_DIR는 conftest 자동 격리(임시 디렉터리)
    result = backup_service.create_backup(label="jobs_check")
    db_file = backup_service._db_backup_path(result["id"])
    assert db_file.exists() and db_file.resolve().is_relative_to(backup_service.BACKUPS_DIR.resolve())
    conn = sqlite3.connect(str(db_file))
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "jobs" in tables
        assert conn.execute("SELECT status FROM jobs WHERE id=?", (jid,)).fetchone() == ("queued",)
    finally:
        conn.close()
