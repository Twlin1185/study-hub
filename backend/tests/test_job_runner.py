"""stage-69(V3-05) 새 동작 테스트 — 잡 러너 추출에 딸린 **의도된 변경**을 고정한다(PR-E·F 테스트도 여기에 추가된다).

PR-D(V-2): 세션 저장소(`TtlStore`) — 연결 잡이 진행 중이면 TTL이 지나도 만료하지 않고, 만료 기준 시각 =
max(항목의 stamp, 연결 잡의 `_finished_at`). 연결 잡이 없는 항목은 현행대로 생성 1시간 뒤 만료.
`TtlStore` 단위 + 5곳(`answer_key_service._KEYS` · `applied_exam_service._GENS` · `improve_service._GENS`·`_REGS` ·
`split_service._STATE`) 각각의 적용 확인. LLM·네트워크 0.
"""
from __future__ import annotations

import datetime as dt
import uuid

import pytest

from services import answer_key_service, applied_exam_service, improve_service, job_runner, split_service, ttl_store

ONE_HOUR = dt.timedelta(hours=1)


def _ago(minutes: int) -> dt.datetime:
    return dt.datetime.now() - dt.timedelta(minutes=minutes)


@pytest.fixture
def jobs():
    """잡 레지스트리(`job_runner.JOBS`)에 가짜 잡 레코드를 넣고 테스트 뒤 지운다."""
    added: list = []

    def add(status: str, finished_minutes_ago: int | None = None) -> str:
        job_id = f"zz_ttl_{uuid.uuid4().hex[:8]}"
        record = {"kind": "convert", "status": status, "created_at": _ago(600)}
        if finished_minutes_ago is not None:
            record["_finished_at"] = _ago(finished_minutes_ago)
        with job_runner.JOBS_LOCK:
            job_runner.JOBS[job_id] = record
        added.append(job_id)
        return job_id

    yield add
    with job_runner.JOBS_LOCK:
        for job_id in added:
            job_runner.JOBS.pop(job_id, None)


# ---------------------------------------------------------------------------
# TtlStore 단위
# ---------------------------------------------------------------------------
def test_store_exposes_same_dict_and_lock_objects():
    store = ttl_store.TtlStore(ONE_HOUR)
    assert isinstance(store.items, dict) and store.items == {}
    assert store.lock is store.lock
    with store.lock:  # 직접 조작 가능
        store.items["a"] = {"created_at": _ago(1)}
    store.purge()
    assert "a" in store.items


def test_entry_without_linked_job_expires_by_creation_time():
    store = ttl_store.TtlStore(ONE_HOUR)
    store.items["stale"] = {"created_at": _ago(61), "job_id": None}
    store.items["fresh"] = {"created_at": _ago(30), "job_id": None}
    store.items["nokey"] = {"created_at": _ago(61)}  # 연결 잡 키 자체가 없는 항목
    store.purge()
    assert set(store.items) == {"fresh"}


@pytest.mark.parametrize("status", ["running"])
def test_entry_with_active_job_is_never_expired(jobs, status):
    store = ttl_store.TtlStore(ONE_HOUR)
    job_id = jobs(status)
    store.items["k"] = {"created_at": _ago(24 * 60), "job_id": job_id}  # 생성 하루 전 — 잡은 아직 진행 중
    store.purge()
    assert "k" in store.items


def test_entry_expiry_reference_is_max_of_stamp_and_job_finish(jobs):
    store = ttl_store.TtlStore(ONE_HOUR)
    recent_finish = jobs("done", finished_minutes_ago=30)
    old_finish = jobs("done", finished_minutes_ago=90)
    store.items["recent"] = {"created_at": _ago(300), "job_id": recent_finish}  # 종료 30분 전 → 남는다
    store.items["old"] = {"created_at": _ago(300), "job_id": old_finish}  # 종료 90분 전 → 만료
    store.items["stamp_wins"] = {"created_at": _ago(10), "job_id": old_finish}  # stamp가 더 최근 → 남는다
    store.purge()
    assert set(store.items) == {"recent", "stamp_wins"}


@pytest.mark.parametrize("status", ["error", "cancelled"])
def test_failed_or_cancelled_job_finish_time_also_counts(jobs, status):
    store = ttl_store.TtlStore(ONE_HOUR)
    job_id = jobs(status, finished_minutes_ago=5)
    store.items["k"] = {"created_at": _ago(500), "job_id": job_id}
    store.purge()
    assert "k" in store.items


def test_entry_whose_job_was_dropped_from_registry_falls_back_to_stamp():
    store = ttl_store.TtlStore(ONE_HOUR)
    store.items["gone"] = {"created_at": _ago(61), "job_id": "zz_missing_job"}
    store.items["gone_fresh"] = {"created_at": _ago(10), "job_id": "zz_missing_job"}
    store.purge()
    assert set(store.items) == {"gone_fresh"}


def test_custom_stamp_and_job_keys(jobs):
    store = ttl_store.TtlStore(ONE_HOUR, stamp_key="_mem_since", job_key="analyze_job_id")
    active = jobs("running")
    store.items["a"] = {"_mem_since": _ago(500), "analyze_job_id": active}
    store.items["b"] = {"_mem_since": _ago(500), "analyze_job_id": None}
    store.items["c"] = {"_mem_since": _ago(5), "analyze_job_id": None}
    store.purge()
    assert set(store.items) == {"a", "c"}


def test_entry_becomes_expirable_after_job_finishes_and_ttl_passes(jobs):
    store = ttl_store.TtlStore(ONE_HOUR)
    job_id = jobs("running")
    store.items["k"] = {"created_at": _ago(500), "job_id": job_id}
    store.purge()
    assert "k" in store.items  # 진행 중
    with job_runner.JOBS_LOCK:  # 잡 종료(방금)
        job_runner.JOBS[job_id].update({"status": "done", "_finished_at": dt.datetime.now()})
    store.purge()
    assert "k" in store.items  # 종료 직후 — TTL 안
    with job_runner.JOBS_LOCK:  # 종료 뒤 TTL 경과
        job_runner.JOBS[job_id]["_finished_at"] = _ago(61)
    store.purge()
    assert "k" not in store.items


def test_job_runner_finished_at_accessor(jobs):
    done = jobs("done", finished_minutes_ago=3)
    running = jobs("running")
    assert job_runner.finished_at(done) is not None
    assert job_runner.finished_at(running) is None
    assert job_runner.finished_at("zz_missing_job") is None
    assert job_runner.finished_at(None) is None


# ---------------------------------------------------------------------------
# 5곳 각각 적용 확인 — 같은 시나리오를 실제 모듈의 전역 저장소·purge 함수로
# ---------------------------------------------------------------------------
STORES = [
    pytest.param(answer_key_service, "_KEYS", "_KEYS_LOCK", answer_key_service._purge_expired, "created_at", "job_id",
                 id="answer_key"),
    pytest.param(applied_exam_service, "_GENS", "_GENS_LOCK", applied_exam_service._purge_expired, "created_at",
                 "job_id", id="applied_exam"),
    pytest.param(improve_service, "_GENS", "_GENS_LOCK", improve_service._purge_gen, "created_at", "job_id",
                 id="improve_gen"),
    pytest.param(improve_service, "_REGS", "_REGS_LOCK", improve_service._purge_reg, "created_at", "job_id",
                 id="improve_reg"),
    pytest.param(split_service, "_STATE", "_STATE_LOCK", split_service._purge_expired, "_mem_since",
                 "analyze_job_id", id="split_state"),
]


@pytest.mark.parametrize("module,items_name,lock_name,purge,stamp_key,job_key", STORES)
def test_session_store_keeps_entry_while_linked_job_is_running(
    monkeypatch, jobs, module, items_name, lock_name, purge, stamp_key, job_key
):
    items = getattr(module, items_name)
    job_id = jobs("running")
    monkeypatch.setitem(items, "zz_running", {stamp_key: _ago(300), job_key: job_id})
    purge()
    assert "zz_running" in items  # 생성 5시간 전이어도 연결 잡이 진행 중이면 만료하지 않는다


@pytest.mark.parametrize("module,items_name,lock_name,purge,stamp_key,job_key", STORES)
def test_session_store_expiry_uses_job_finish_time_after_job_ends(
    monkeypatch, jobs, module, items_name, lock_name, purge, stamp_key, job_key
):
    items = getattr(module, items_name)
    finished_recently = jobs("done", finished_minutes_ago=20)
    finished_long_ago = jobs("done", finished_minutes_ago=120)
    monkeypatch.setitem(items, "zz_recent", {stamp_key: _ago(300), job_key: finished_recently})
    monkeypatch.setitem(items, "zz_old", {stamp_key: _ago(300), job_key: finished_long_ago})
    purge()
    assert "zz_recent" in items  # 종료 20분 전 — 기준 = max → TTL 안
    assert "zz_old" not in items  # 종료 2시간 전 → 만료


@pytest.mark.parametrize("module,items_name,lock_name,purge,stamp_key,job_key", STORES)
def test_session_store_entry_without_job_expires_by_stamp(
    monkeypatch, module, items_name, lock_name, purge, stamp_key, job_key
):
    items = getattr(module, items_name)
    monkeypatch.setitem(items, "zz_stale", {stamp_key: _ago(61), job_key: None})
    monkeypatch.setitem(items, "zz_fresh", {stamp_key: _ago(30), job_key: None})
    purge()
    assert "zz_stale" not in items and "zz_fresh" in items


@pytest.mark.parametrize("module,items_name,lock_name,purge,stamp_key,job_key", STORES)
def test_session_store_globals_are_the_store_objects(module, items_name, lock_name, purge, stamp_key, job_key):
    """기존 모듈 전역(`_KEYS`/`_KEYS_LOCK` 등)이 `TtlStore`의 같은 dict·락 객체다(테스트·호출부가 직접 조작)."""
    stores = [v for v in vars(module).values() if isinstance(v, ttl_store.TtlStore)]
    assert any(s.items is getattr(module, items_name) and s.lock is getattr(module, lock_name) for s in stores)
    match = next(s for s in stores if s.items is getattr(module, items_name))
    assert match.stamp_key == stamp_key and match.job_key == job_key and match.ttl == ONE_HOUR


# ===========================================================================
# PR-E(V-3) — 원본 바이트 키 제거 · `convert_tmp/` 정리 규칙 · PRAGMA
# ===========================================================================
import logging  # noqa: E402
import pathlib  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import database  # noqa: E402
from database import Base  # noqa: E402
from services.jobs import answer_key as answer_key_job
from services.jobs import convert as convert_kind
from services.jobs import _base as jobs_base
from services import storage_paths
from services import import_run_service, llm_engine_service  # noqa: E402
from test_job_runner_characterization import _Harness, _wait_until, _status  # noqa: E402


@pytest.fixture
def h(monkeypatch):
    harness = _Harness(monkeypatch)
    harness.drain()
    harness.events.clear()
    try:
        yield harness
    finally:
        harness.close()


def _tmp_files():
    return sorted(p.name for p in storage_paths.CONVERT_TMP_DIR.iterdir())


def _mk(name: str, data: bytes = b"x"):
    storage_paths.CONVERT_TMP_DIR.mkdir(parents=True, exist_ok=True)
    path = storage_paths.CONVERT_TMP_DIR / name
    path.write_bytes(data)
    return path


def _submit_with_tmp(h, kind="convert", *, behavior=None, **overrides):
    main = _mk(f"zz_{uuid.uuid4().hex[:6]}_main.txt")
    extra = _mk(f"zz_{uuid.uuid4().hex[:6]}_extra.txt")
    job_id, job = h.submit(
        kind, behavior=behavior, _tmp_path=str(main), _extra_tmp_paths=[str(extra)], **overrides
    )
    return job_id, job, main, extra


@pytest.mark.parametrize("path_kind", ["done", "error", "running_cancel", "waiting_cancel"])
def test_tmp_files_are_gone_after_every_terminal_path(h, path_kind):
    assert _tmp_files() == []
    if path_kind == "done":
        job_id, job, main, extra = _submit_with_tmp(h)
        assert _wait_until(lambda: _status(job_id) == "done")
    elif path_kind == "error":
        def boom(jid, j):
            raise RuntimeError("x")

        job_id, job, main, extra = _submit_with_tmp(h, behavior=boom)
        assert _wait_until(lambda: _status(job_id) == "error")
    elif path_kind == "running_cancel":
        started, gate = threading.Event(), h.gate()
        job_id, job, main, extra = _submit_with_tmp(h, behavior=h.hold(started, gate))
        assert started.wait(5)
        job_runner.cancel(job_id)
        assert main.exists()  # 핸들러가 돌아오기 전에는 지우지 않는다
        gate.set()
    else:  # waiting_cancel — 워커가 건너뛰어 `process_job` 정리가 돌지 않는 경로 → 취소 안에서 즉시 정리
        job_runner.pause()
        job_id, job, main, extra = _submit_with_tmp(h)
        job_runner.cancel(job_id)
        assert not main.exists() and not extra.exists()  # 재개 전에 이미 지워졌다
        job_runner.resume()
    h.drain()
    assert _tmp_files() == []


def test_waiting_cancel_deletes_tmp_after_cancelled_event(h):
    job_runner.pause()
    job_id, job, main, extra = _submit_with_tmp(h, _run_id=77)
    seen = {}
    original = import_run_service.hook_job_cancelled

    def observing(run_id, **kwargs):
        seen["tmp_exists_at_event"] = main.exists()
        return original(run_id, **kwargs)

    # 구독자는 모듈 전역 `hook_job_cancelled`를 호출 시점에 찾는다 — 하니스 기록기를 감싼다
    h.mp.setattr(import_run_service, "hook_job_cancelled", observing)
    job_runner.cancel(job_id)
    assert seen == {"tmp_exists_at_event": True}  # 이벤트 → 삭제 순서
    assert not main.exists()


def test_files_outside_convert_tmp_dir_are_not_deleted(h, tmp_path):
    outside = tmp_path / "zz_outside.txt"
    outside.write_bytes(b"keep")
    nested_dir = storage_paths.CONVERT_TMP_DIR / "sub"
    nested_dir.mkdir()
    nested = nested_dir / "zz_nested.txt"  # 직속이 아닌 하위 경로도 지우지 않는다
    nested.write_bytes(b"keep")
    job_id, job = h.submit("convert", _tmp_path=str(outside), _extra_tmp_paths=[str(nested)])
    assert _wait_until(lambda: _status(job_id) == "done")
    h.drain()
    assert outside.read_bytes() == b"keep" and nested.read_bytes() == b"keep"


def test_delete_failure_warns_and_is_retried_on_next_purge(h, monkeypatch, caplog):
    main = _mk("zz_locked_main.txt")
    real_unlink = pathlib.Path.unlink
    state = {"fail": True, "attempts": 0}

    def flaky_unlink(self, *args, **kwargs):
        if self.name == main.name and state["fail"]:
            state["attempts"] += 1
            raise PermissionError("locked")
        return real_unlink(self, *args, **kwargs)

    monkeypatch.setattr(pathlib.Path, "unlink", flaky_unlink)
    with caplog.at_level(logging.WARNING, logger="services.jobs._base"):
        job_id, job = h.submit("convert", _tmp_path=str(main), _extra_tmp_paths=[])
        assert _wait_until(lambda: _status(job_id) == "done")
        h.drain()
    assert state["attempts"] == 1 and main.exists()  # 잠겨 있어 못 지웠다 — 잡은 정상 완료
    assert [r for r in caplog.records if "임시 파일 삭제 실패" in r.getMessage()]

    job_runner.purge_expired()  # 재시도 — 아직 잠김
    assert state["attempts"] == 2 and main.exists()
    state["fail"] = False
    job_runner.purge_expired()  # 잠금 해제 뒤 재시도 성공
    assert not main.exists()
    attempts = state["attempts"]
    job_runner.purge_expired()
    assert state["attempts"] == attempts  # 성공한 경로는 목록에서 빠진다


def test_failure_collection_reads_original_bytes_from_tmp_file(h):
    src = _mk("zz_collect_orig.pdf", b"%PDF-original-bytes")

    def boom(jid, j):
        raise RuntimeError("x")

    job_id, job = h.submit(
        "convert", _run_id=5, behavior=boom, _tmp_path=str(src), _source_filename="원본.pdf"
    )
    assert _wait_until(lambda: _status(job_id) == "error")
    h.drain()
    (collect,) = h.named("collect")
    assert collect[3]["source_bytes"] == b"%PDF-original-bytes"  # 삭제 전에 tmp에서 읽은 바이트 = 원본
    assert not src.exists()  # 그 뒤 삭제


def test_failure_collection_without_tmp_file_passes_none(h):
    def boom(jid, j):
        raise RuntimeError("x")

    job_id, job = h.submit("fetch", _run_id=5, behavior=boom, _tmp_path=None)
    assert _wait_until(lambda: _status(job_id) == "error")
    h.drain()
    assert h.named("collect")[0][3]["source_bytes"] is None


@pytest.fixture
def mem_db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_jobs_started_by_start_functions_have_no_source_bytes_key(h, mem_db, monkeypatch):
    monkeypatch.setattr(llm_engine_service, "is_engine_available", lambda eid: True)
    job_runner.pause()
    convert_id = convert_kind.start_convert_job(
        db=mem_db, upload_filename="a.txt", upload_bytes=b"hello-bytes", engine="claude-cli"
    )
    key_id = answer_key_job.start_answer_key_job(
        mem_db, source_filename="k.txt", source_bytes=b"key-bytes", engine="claude-cli", key_id="ak_x"
    )
    h.job_ids.extend([convert_id, key_id])
    with job_runner.JOBS_LOCK:
        convert_job, key_job = job_runner.JOBS[convert_id], job_runner.JOBS[key_id]
    assert "_source_bytes" not in convert_job and "_source_bytes" not in key_job
    assert "_source_bytes" not in jobs_base._new_job_base("convert", resolved_engine="x", requested_engine="x", model=None)
    from pathlib import Path

    assert Path(convert_job["_tmp_path"]).read_bytes() == b"hello-bytes"  # 정본 = tmp 파일
    assert Path(key_job["_tmp_path"]).read_bytes() == b"key-bytes"
    assert jobs_base._read_job_source(convert_job) == b"hello-bytes"
    assert jobs_base._read_job_source({"_tmp_path": None}) is None
    # 대기 중 취소 → 즉시 정리까지 start_* 경유로 확인
    job_runner.cancel(convert_id)
    job_runner.cancel(key_id)
    assert _tmp_files() == []


def test_engine_connection_pragmas(tmp_path):
    """`database.py`의 connect 리스너 — 임시 파일 DB에 붙여 조회(실제 study.db 무접촉)."""
    assert event.contains(database.engine, "connect", database._set_sqlite_pragma)
    engine = create_engine(
        f"sqlite:///{(tmp_path / 'probe.db').as_posix()}", connect_args={"check_same_thread": False}
    )
    event.listen(engine, "connect", database._set_sqlite_pragma)
    try:
        with engine.connect() as conn:
            assert conn.exec_driver_sql("PRAGMA busy_timeout").scalar() == 5000
            assert conn.exec_driver_sql("PRAGMA synchronous").scalar() == 1  # NORMAL
            assert conn.exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"
            assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    finally:
        engine.dispose()


# ===========================================================================
# PR-F(V-4) — 워커 사망 감지·재기동 · 루프 1회전·구독자·정리 예외 감싸기
# ===========================================================================
class _WorkerKill(BaseException):
    """`Exception`이 아닌 예외 — 워커 스레드를 죽인다(`KeyboardInterrupt`/`SystemExit`은 pytest와 얽혀 피한다)."""


@pytest.fixture
def quiet_thread_excepthook(monkeypatch):
    """워커 스레드가 죽을 때 pytest의 `PytestUnhandledThreadExceptionWarning`로 새지 않게 조용히 받는다."""
    caught: list = []
    monkeypatch.setattr(threading, "excepthook", lambda args: caught.append(args.exc_type))
    return caught


def _worker_dead() -> bool:
    thread = job_runner._WORKER_THREAD
    return thread is not None and not thread.is_alive()


def _kill_worker(h, **overrides):
    """핸들러가 `_WorkerKill`을 던지는 잡을 투입해 워커를 죽이고, 죽은 것을 확인해 (job_id, job)을 돌려준다."""

    def die(job_id, job):
        raise _WorkerKill()

    job_id, job = h.submit("convert", behavior=die, **overrides)
    assert _wait_until(_worker_dead), "워커 스레드가 죽지 않았다"
    return job_id, job


def test_dead_worker_is_restarted_by_next_submit_and_orphan_job_fails_once(h, quiet_thread_excepthook):
    main = _mk("zz_orphan_main.txt", b"orphan-bytes")
    extra = _mk("zz_orphan_extra.txt")
    orphan_id, orphan = _kill_worker(
        h, _run_id=61, _tmp_path=str(main), _extra_tmp_paths=[str(extra)], _source_filename="o.txt"
    )
    assert quiet_thread_excepthook == [_WorkerKill]
    assert orphan["status"] == "running" and job_runner.CURRENT_JOB_ID == orphan_id  # 사망 직후 — 아직 미확정
    assert main.exists() and extra.exists()  # 사망 경로에서는 지우지 않는다(이벤트 → 삭제 순서)

    next_id, _ = h.submit("explain")  # 다음 투입 = 사망 감지 → 재기동
    assert _wait_until(lambda: _status(next_id) == "done")
    h.drain()

    assert job_runner._WORKER_THREAD.is_alive()
    assert orphan["status"] == "error" and orphan["_finished_at"] is not None
    assert orphan["error"] is None
    assert orphan["_error_info"]["kind"] == "other"  # 기존 미분류 경로의 값
    assert orphan["_error_info"]["message"] == "변환 처리 중 알 수 없는 오류가 발생했습니다."
    failed = [e for e in h.named("hook_failed") if e[2]["job_id"] == orphan_id]
    assert len(failed) == 1  # `failed` 이벤트 정확히 1회
    assert failed[0][3] == "error" and failed[0][4] is True  # 확정 뒤 · 임시 파일 삭제보다 먼저
    assert not main.exists() and not extra.exists()  # 이벤트 뒤 삭제
    assert [e for e in h.named("handler") if e[2] == orphan_id] == [("handler", "_do_convert", orphan_id)]  # 재실행 0
    assert job_runner.CURRENT_JOB_ID is None


def test_listing_alone_restarts_a_dead_worker(h, quiet_thread_excepthook):
    orphan_id, orphan = _kill_worker(h)
    assert _worker_dead()
    overview = job_runner.list_overview()  # 조회만으로 복구
    assert job_runner._WORKER_THREAD.is_alive()
    item = next(it for it in overview["items"] if it["job_id"] == orphan_id)
    assert item["status"] == "error"
    h.drain()


def test_has_active_jobs_alone_restarts_a_dead_worker(h, quiet_thread_excepthook):
    orphan_id, orphan = _kill_worker(h)
    active = job_runner.has_active_jobs()  # 호출 자체가 사망 감지 → 죽은 잡을 error로 확정하고 워커를 재기동한다
    with job_runner.JOBS_LOCK:  # (다른 테스트가 남긴 진행 중 잡이 있을 수 있어 레지스트리에서 기대값을 직접 계산)
        expected = any(j.get("status") not in ("done", "error", "cancelled") for j in job_runner.JOBS.values())
    assert active == expected and orphan["status"] == "error"
    assert job_runner._WORKER_THREAD.is_alive()
    assert orphan["status"] == "error"
    h.drain()


def test_queued_jobs_run_in_registration_order_after_recovery_and_pause_flag_is_kept(h, quiet_thread_excepthook):
    orphan_id, orphan = _kill_worker(h)
    now = dt.datetime.now()
    ids = []
    for i in range(3):  # 워커를 깨우지 않고 큐에만 적재(= 죽어 있는 동안 쌓인 대기열)
        job_id = f"zz_q_{i}_{uuid.uuid4().hex[:6]}"
        job = jobs_base._new_job_base("explain", resolved_engine="claude-cli", requested_engine="claude-cli", model=None)
        job["created_at"] = now - dt.timedelta(seconds=10 - i)
        with job_runner.JOBS_LOCK:
            job_runner.JOBS[job_id] = job
        h.job_ids.append(job_id)
        job_runner.QUEUE.put(job_id)
        ids.append(job_id)
    job_runner.pause()
    job_runner.list_overview()  # 복구 — 일시정지 플래그는 그대로
    assert job_runner.is_paused() is True
    time.sleep(0.2)
    assert not [e for e in h.named("handler") if e[2] in ids]
    job_runner.resume()
    h.drain()
    assert [e[2] for e in h.named("handler") if e[2] in ids] == ids
    assert [e for e in h.named("handler") if e[2] == orphan_id] == [("handler", "_do_convert", orphan_id)]


def test_never_started_worker_is_not_started_by_listing(monkeypatch):
    monkeypatch.setattr(job_runner, "_WORKER_THREAD", None)  # "한 번도 시작된 적 없음"을 흉내(원복은 monkeypatch)
    job_runner.list_overview()
    job_runner.has_active_jobs()
    assert job_runner._WORKER_THREAD is None


@pytest.mark.parametrize("event_name", ["started", "done", "failed", "cancelled"])
def test_subscriber_exception_does_not_block_next_subscriber_or_worker(h, event_name):
    calls: list = []

    def bad(event, snap):
        if event == event_name and snap.get("kind") == "convert":  # 센티넬·후속 explain 잡은 제외
            calls.append(event)
            raise RuntimeError("subscriber boom")

    job_runner._SUBSCRIBERS.insert(0, bad)  # 반입 건 구독자보다 먼저 불린다
    try:
        if event_name == "cancelled":
            job_runner.pause()
            job_id, _ = h.submit("convert", _run_id=71)
            job_runner.cancel(job_id)
            job_runner.resume()
        elif event_name == "failed":
            job_id, _ = h.submit("convert", _run_id=71, behavior=lambda jid, j: (_ for _ in ()).throw(RuntimeError("x")))
            assert _wait_until(lambda: _status(job_id) == "error")
        else:
            job_id, _ = h.submit("convert", _run_id=71)
            assert _wait_until(lambda: _status(job_id) in ("done",))
        h.drain()
        assert calls == [event_name]  # 예외를 던진 구독자가 실제로 불렸고
        assert len(h.named(f"hook_{event_name}")) == 1  # 다음 구독자(반입 건 훅)도 불렸다
        nxt, _ = h.submit("explain")  # 워커도 계속 돈다
        assert _wait_until(lambda: _status(nxt) == "done")
        assert job_runner._WORKER_THREAD.is_alive()
    finally:
        job_runner._SUBSCRIBERS.remove(bad)


def test_cleanup_callback_exception_does_not_kill_worker_and_is_retried(h, monkeypatch):
    main = _mk("zz_cleanup_boom.txt")
    real_cleanup = job_runner._CLEANUP

    def boom(paths):
        raise RuntimeError("cleanup boom")

    monkeypatch.setattr(job_runner, "_CLEANUP", boom)
    job_id, _ = h.submit("convert", _tmp_path=str(main), _extra_tmp_paths=[])
    assert _wait_until(lambda: _status(job_id) == "done")
    nxt, _ = h.submit("explain")
    assert _wait_until(lambda: _status(nxt) == "done")
    h.drain()
    assert job_runner._WORKER_THREAD.is_alive() and main.exists()
    monkeypatch.setattr(job_runner, "_CLEANUP", real_cleanup)
    job_runner.purge_expired()  # 재시도 목록 → 성공
    assert not main.exists()


def test_loop_turn_exception_marks_stuck_job_error_and_worker_continues(h, monkeypatch):
    def classify_boom(exc, job, job_id):
        raise ValueError("classifier boom")  # 실패 가지 안에서 새는 `Exception`

    monkeypatch.setattr(job_runner, "_CLASSIFY_FAILURE", classify_boom)
    main = _mk("zz_classify_boom.txt")
    job_id, job = h.submit(
        "convert", _run_id=81, _tmp_path=str(main), _extra_tmp_paths=[],
        behavior=lambda jid, j: (_ for _ in ()).throw(RuntimeError("x")),
    )
    assert _wait_until(lambda: _status(job_id) == "error")  # `running`으로 남지 않는다
    nxt, _ = h.submit("explain")
    assert _wait_until(lambda: _status(nxt) == "done")  # `CURRENT_JOB_ID` 해제 · 다음 잡 처리
    h.drain()
    assert job_runner._WORKER_THREAD.is_alive() and job_runner.CURRENT_JOB_ID is None
    assert job["_finished_at"] is not None
    assert job["error"] is None and job["_error_info"]["kind"] == "other"  # 기본 분류 폴백으로 채워진다
    failed = [e for e in h.named("hook_failed") if e[2]["job_id"] == job_id]
    assert len(failed) == 1 and failed[0][4] is True  # `failed` 정확히 1회 · 삭제보다 먼저
    assert not main.exists()


def test_cancel_then_dismiss_while_running_still_deletes_tmp(h):
    main = _mk("zz_dismissed_main.txt")
    extra = _mk("zz_dismissed_extra.txt")
    started, gate = threading.Event(), h.gate()
    job_id, _ = h.submit(
        "convert", _tmp_path=str(main), _extra_tmp_paths=[str(extra)], behavior=h.hold(started, gate)
    )
    assert started.wait(5)
    job_runner.cancel(job_id)
    job_runner.dismiss(job_id)  # 레지스트리에서 레코드가 사라진 뒤
    assert _status(job_id) is None
    gate.set()  # 핸들러 복귀
    h.drain()
    assert _tmp_files() == []


def test_worker_death_after_dismiss_still_cleans_tmp(h, quiet_thread_excepthook):
    main = _mk("zz_dead_dismissed.txt")
    started, gate = threading.Event(), h.gate()

    def die_after_dismiss(job_id, job):
        started.set()
        assert gate.wait(10)
        raise _WorkerKill()

    job_id, _ = h.submit("convert", _tmp_path=str(main), _extra_tmp_paths=[], behavior=die_after_dismiss)
    assert started.wait(5)
    job_runner.cancel(job_id)
    job_runner.dismiss(job_id)
    gate.set()
    assert _wait_until(_worker_dead)
    h.submit("explain")  # 재기동 → 지워진 잡의 tmp도 정리
    h.drain()
    assert _tmp_files() == []


def test_recovery_log_has_real_traceback_context(h, quiet_thread_excepthook, caplog):
    with caplog.at_level(logging.ERROR, logger="services.jobs._base"):
        orphan_id, _ = _kill_worker(h)
        job_runner.list_overview()
        h.drain()
    logged = [r for r in caplog.records if "미분류 예외" in r.getMessage() and orphan_id in r.getMessage()]
    assert len(logged) == 1 and logged[0].exc_info and logged[0].exc_info[0] is RuntimeError


def test_ttl_store_purge_skips_entry_whose_stamp_changed_after_judgement(monkeypatch):
    store = ttl_store.TtlStore(ONE_HOUR, stamp_key="_mem_since", job_key="analyze_job_id")
    store.items["k"] = {"_mem_since": _ago(120), "analyze_job_id": None}
    original_lock = store.lock  # 후보 스냅숏(첫 락 구간)이 끝난 직후 항목을 갱신하는 락 래퍼 — 판정과 제거 사이를 재현

    class _Hook:
        def __enter__(self):
            return original_lock.__enter__()

        def __exit__(self, *a):
            result = original_lock.__exit__(*a)
            if not getattr(self, "_done", False):
                self._done = True
                store.items["k"]["_mem_since"] = dt.datetime.now()  # 판정 뒤 제거 전에 갱신(예: `_remember_state`)
            return result

    store.lock = _Hook()
    store.purge()
    assert "k" in store.items  # 갱신된 항목은 이번 회차에서 지우지 않는다
