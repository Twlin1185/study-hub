"""stage-70(V3-06) V-0(PR-A) — 잡 영속화·2레인이 건드리는 현행 중 stage-69 특성 테스트(85건)가 덮지 못한 것을 고정한다.

**이 파일은 PR-B~E 이후에도 수정 없이 통과해야 한다**(§4 "PR-A 이후 특성 테스트 수정" 금지). 그래서 stage-70이
의도적으로 뒤집는 동작(지시서 §2 A의 8건 — 기동 시 진행 상태 run 전부 `expired` · 단일 큐에서 bulk/interactive 혼합
직렬 순서 · 대기 순번 · 목록 항목 키 집합 정확 일치 등)은 **단언하지 않는다**. 고정하는 것은 변경 뒤에도 참인 것뿐이다.

고정 항목
- ⓐ lifespan(`with TestClient(app)`) 기동 정리 — 살아 있는 잡이 없는 진행 상태 run은 `expired`(이벤트 문구·detail 종전
  그대로) · 종료·검토 상태 run 무접촉 · 2회 기동 멱등 · 자동 백업 설정 없음 = 백업 0 · 정리 실패가 기동을 막지 않음.
- ⓑ 백업 복원 가드 — 확인 문구 → 백업 존재 → 활성 잡 가드(409 `active_jobs` · 문구) → 스냅숏 뒤 2차 가드 · 종료 잡은 통과.
- ⓒ `GET /api/llm/jobs` HTTP 모양 — `queue = {paused, concurrency: 1}` · 항목은 **기존 키의 상위집합**(`lane` 가산 허용).
- ⓓ 취소·지우기·일시정지 HTTP 계약(상태 코드·문구·`error.code`).
- ⓔ **같은 레인 kind끼리**의 순서 — bulk(convert·fetch·split_analyze·improve_regression)끼리 · interactive(explain·
  regenerate·explain_extra)끼리: 등록순 직렬(동시 1) · 목록 정렬 running → queued 등록순 → 종료 최신순.

격리: DB = 임시 파일 SQLite(`create_all`) · `main.SessionLocal`·`import_run_service._session_factory`·`database.SessionLocal`·
`database.engine`을 그 DB로 바꾼다(실 `study.db` 무접촉) · 디렉터리 상수는 conftest 자동 격리. LLM 0 · 네트워크 0 · 서버 구동 0.
"""
from __future__ import annotations

import importlib

import datetime as dt
import threading
import time
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import database
import main
import models
from database import Base
from exceptions import ConflictError, NotFoundError, ValidationAppError
from services import backup_service, import_run_service, improve_service, job_runner
from services.jobs import explain as explain_job
from services.jobs import _base as jobs_base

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
BULK_KINDS = ["convert", "fetch", "split_analyze", "improve_regression"]
INTERACTIVE_KINDS = ["explain", "regenerate", "explain_extra"]

# 기존(stage-69) 목록 항목 키 — `lane` 등 가산은 허용하고 이 키들이 사라지지 않음만 고정한다.
LIST_ITEM_KEYS = {
    "job_id", "kind", "status", "label", "engine", "model", "created_at", "started_at", "finished_at",
    "progress", "error_info", "ref", "run_id", "run_label",
}
IN_PROGRESS = ("queued", "converting", "splitting", "committing")
EXPIRED_MESSAGE = "서버가 다시 시작되어 진행이 중단됐습니다 — 다시 시도하세요"
ACTIVE_JOBS_MESSAGE = "진행 중인 작업이 있어 복원할 수 없습니다 — 작업 센터에서 끝나기를 기다리거나 취소하세요"


def _wait_until(pred, timeout: float = 8.0, interval: float = 0.01) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return True
        time.sleep(interval)
    return pred()


def _status(job_id: str):
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS.get(job_id)
        return None if job is None else job.get("status")


def _fake_record(kind: str, **overrides) -> dict:
    job = jobs_base._new_job_base(kind, resolved_engine="claude-cli", requested_engine="claude-cli", model=None)
    job["_label"] = f"label-{kind}"
    job.update(overrides)
    return job


@pytest.fixture
def resumed_queue():
    """일시정지 플래그를 건드리는 테스트가 실패해도 다른 테스트로 새지 않게 한다."""
    job_runner.resume()
    yield
    job_runner.resume()


@pytest.fixture
def registry_cleanup():
    """테스트가 `_JOBS`에 심은 잡 id를 종료 시 제거한다."""
    ids: list[str] = []
    yield ids
    with job_runner.JOBS_LOCK:
        for jid in ids:
            job_runner.JOBS.pop(jid, None)


@pytest.fixture
def http():
    """lifespan 없이 쓰는 TestClient(작업 센터 엔드포인트는 DB 의존 0)."""
    return TestClient(main.app)


# ===========================================================================
# 격리 DB — lifespan 테스트용
# ===========================================================================
@pytest.fixture
def run_db(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{(tmp_path / 'lifespan.db').as_posix()}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    monkeypatch.setattr(import_run_service, "_session_factory", factory)
    monkeypatch.setattr(main, "SessionLocal", factory)
    monkeypatch.setattr(database, "SessionLocal", factory)
    monkeypatch.setattr(database, "engine", engine)
    yield factory
    engine.dispose()


def _new_run(factory, status: str) -> int:
    with factory() as db:
        run = import_run_service.create_run(db, kind="convert_file", label="『t.txt』 변환", status=status)
        db.commit()
        return run.id


def _events(factory, run_id: int) -> list:
    with factory() as db:
        return list(
            db.scalars(
                select(models.ImportRunEvent)
                .where(models.ImportRunEvent.run_id == run_id)
                .order_by(models.ImportRunEvent.id)
            ).all()
        )


def _run_status(factory, run_id: int) -> str:
    with factory() as db:
        return db.get(models.ImportRun, run_id).status


# ===========================================================================
# ⓐ lifespan 기동 정리
# ===========================================================================
def test_lifespan_expires_in_progress_runs_without_live_jobs_and_leaves_other_runs_alone(run_db):
    ids = {status: _new_run(run_db, status) for status in import_run_service.RUN_STATUSES}
    assert set(IN_PROGRESS) <= set(ids)

    with TestClient(main.app) as client:
        assert client.get("/api/llm/jobs").status_code == 200  # 기동이 끝나 요청을 받는다

    for status, run_id in ids.items():
        events = _events(run_db, run_id)
        if status in IN_PROGRESS:
            assert _run_status(run_db, run_id) == "expired"
            last = events[-1]
            assert last.type == "expired" and last.message == EXPIRED_MESSAGE
            assert '"server_restart"' in (last.detail_json or "")
        else:
            assert _run_status(run_db, run_id) == status  # 종료·검토 상태 무접촉
            assert [e.type for e in events] == ["created"]  # 이벤트도 늘지 않는다


def test_lifespan_twice_is_idempotent_for_already_expired_runs(run_db):
    run_id = _new_run(run_db, "converting")
    with TestClient(main.app):
        pass
    with TestClient(main.app):  # 두 번째 기동
        pass
    assert _run_status(run_db, run_id) == "expired"
    assert [e.type for e in _events(run_db, run_id)].count("expired") == 1


def test_lifespan_without_auto_backup_setting_creates_no_backup(run_db):
    _new_run(run_db, "queued")
    with TestClient(main.app):
        pass
    assert list(backup_service.BACKUPS_DIR.glob("*.db")) == []  # settings `backup.auto` 미설정 = 자동 백업 0


def test_lifespan_startup_is_not_blocked_by_run_cleanup_failure(run_db, monkeypatch):
    run_id = _new_run(run_db, "queued")

    def broken_factory():
        raise RuntimeError("정리용 세션 생성 실패")

    monkeypatch.setattr(import_run_service, "_session_factory", broken_factory)
    with TestClient(main.app) as client:  # 예외가 기동을 막지 않는다
        assert client.get("/api/llm/jobs").status_code == 200
    # 정리가 실패했으므로(종전 경로) run은 그대로 — 복구 경로가 바뀌어도 "기동은 성공"만이 계약이다.
    assert _run_status(run_db, run_id) in ("queued", "expired")


# ===========================================================================
# ⓑ 복원 가드 — 실 DB·백업 디렉터리 무접촉(DB_PATH·create_backup 대체)
# ===========================================================================
class _GuardPassed(Exception):
    """활성 잡 가드를 통과해 스냅숏 단계에 도달했음을 알리는 신호(복원 본체는 실행하지 않는다)."""


@pytest.fixture
def restore_env(tmp_path, monkeypatch, registry_cleanup):
    fake_db = tmp_path / "must_not_be_overwritten.db"
    fake_db.write_bytes(b"sentinel")
    monkeypatch.setattr(backup_service, "DB_PATH", fake_db)
    backup_service.BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    (backup_service.BACKUPS_DIR / "bk_guard.db").write_bytes(b"not-a-real-backup")
    calls: list = []

    def fake_create_backup(label: str = "manual"):
        calls.append(label)
        raise _GuardPassed(label)

    monkeypatch.setattr(backup_service, "create_backup", fake_create_backup)

    # 앞선 테스트 파일이 레지스트리에 남긴 미종료 레코드는 이 가드 테스트의 전제를 흐린다 — 잠시 치웠다가 되돌린다.
    with job_runner.JOBS_LOCK:
        stashed = {
            jid: job for jid, job in job_runner.JOBS.items() if job.get("status") not in ("done", "error", "cancelled")
        }
        for jid in stashed:
            job_runner.JOBS.pop(jid)

    class Env:
        db = fake_db
        snapshot_calls = calls

        @staticmethod
        def add_active_job(kind: str = "explain") -> str:
            jid = f"zz_restore_{uuid.uuid4().hex[:8]}"
            with job_runner.JOBS_LOCK:
                job_runner.JOBS[jid] = _fake_record(kind)  # 내부 literal 'running' = 대기·실행 공용
            registry_cleanup.append(jid)
            return jid

    yield Env
    with job_runner.JOBS_LOCK:
        for jid, job in stashed.items():
            job_runner.JOBS.setdefault(jid, job)
    assert fake_db.read_bytes() == b"sentinel"  # 어떤 경로로도 DB 파일을 덮어쓰지 않았다


def test_restore_is_refused_while_a_job_is_active(restore_env, http):
    restore_env.add_active_job("explain")
    with pytest.raises(ConflictError) as excinfo:
        backup_service.restore_backup("bk_guard", "RESTORE")
    assert str(excinfo.value) == ACTIVE_JOBS_MESSAGE
    assert excinfo.value.detail == {"reason": "active_jobs"}
    assert restore_env.snapshot_calls == []  # 가드가 사전 스냅숏보다 먼저다

    res = http.post("/api/backups/bk_guard/restore", json={"confirm": "RESTORE"})
    assert res.status_code == 409
    body = res.json()["error"]
    assert body["code"] == "CONFLICT" and body["message"] == ACTIVE_JOBS_MESSAGE
    assert body["detail"] == {"reason": "active_jobs"}
    assert restore_env.snapshot_calls == []


def test_restore_guard_counts_queued_and_running_but_not_terminal_jobs(restore_env):
    jid = restore_env.add_active_job("convert")
    with job_runner.JOBS_LOCK:
        job_runner.JOBS[jid]["status"] = "done"
    # 종료 잡만 남으면 가드를 통과해 사전 스냅숏 단계(대체 함수)에 도달한다.
    with pytest.raises(_GuardPassed):
        backup_service.restore_backup("bk_guard", "RESTORE")
    assert restore_env.snapshot_calls == ["pre_restore"]


def test_restore_second_guard_catches_a_job_that_arrives_during_the_snapshot(restore_env, monkeypatch):
    def snapshot_that_races_with_a_new_job(label: str = "manual"):
        restore_env.snapshot_calls.append(label)
        restore_env.add_active_job("fetch")  # 스냅숏 도중 들어온 잡
        return {"id": "pre_restore_fake"}

    monkeypatch.setattr(backup_service, "create_backup", snapshot_that_races_with_a_new_job)
    with pytest.raises(ConflictError) as excinfo:
        backup_service.restore_backup("bk_guard", "RESTORE")
    assert str(excinfo.value) == ACTIVE_JOBS_MESSAGE and excinfo.value.detail == {"reason": "active_jobs"}
    assert restore_env.snapshot_calls == ["pre_restore"]


def test_restore_checks_confirm_phrase_and_backup_existence_before_the_job_guard(restore_env):
    restore_env.add_active_job("explain")
    with pytest.raises(ValidationAppError) as bad_confirm:
        backup_service.restore_backup("bk_guard", "WRONG")
    assert bad_confirm.value.detail == {"expected": "RESTORE"}
    with pytest.raises(NotFoundError):
        backup_service.restore_backup("bk_missing", "RESTORE")
    assert restore_env.snapshot_calls == []


# ===========================================================================
# ⓒ 목록 HTTP 모양 · ⓓ 취소·지우기·일시정지 HTTP 계약
# ===========================================================================
def test_list_http_response_has_queue_shape_and_item_keys_superset(http, resumed_queue, registry_cleanup):
    jid = f"zz_list_{uuid.uuid4().hex[:8]}"
    with job_runner.JOBS_LOCK:
        job_runner.JOBS[jid] = _fake_record("fetch", _run_id=3, _run_label="건 라벨")
    registry_cleanup.append(jid)

    body = http.get("/api/llm/jobs").json()
    assert set(body) == {"queue", "items"}
    assert body["queue"]["paused"] is False and body["queue"]["concurrency"] == 1
    item = next(it for it in body["items"] if it["job_id"] == jid)
    assert LIST_ITEM_KEYS <= set(item)  # 기존 키는 유지(가산은 허용)
    assert item["kind"] == "fetch" and item["status"] == "queued"
    assert item["run_id"] == 3 and item["run_label"] == "건 라벨"
    assert item["started_at"] is None and item["finished_at"] is None and item["progress"] is None
    assert "_prompt" not in item and "payload_json" not in item and "result" not in item  # 레코드 원문 비노출


def test_pause_resume_http_toggle_queue_flag_and_keep_concurrency_one(http, resumed_queue):
    assert http.post("/api/llm/queue/pause").json() == {"paused": True}
    assert http.post("/api/llm/queue/pause").json() == {"paused": True}  # 멱등
    queue = http.get("/api/llm/jobs").json()["queue"]
    assert queue["paused"] is True and queue["concurrency"] == 1
    assert http.post("/api/llm/queue/resume").json() == {"paused": False}
    assert http.post("/api/llm/queue/resume").json() == {"paused": False}
    queue = http.get("/api/llm/jobs").json()["queue"]
    assert queue["paused"] is False and queue["concurrency"] == 1


def test_cancel_and_dismiss_http_contract(http, resumed_queue, registry_cleanup, monkeypatch):
    called: list = []
    monkeypatch.setattr(explain_job, "_do_explain_job", lambda job_id, job: called.append(job_id) or {"x": 1})
    assert http.post("/api/llm/queue/pause").status_code == 200  # 대기 잡이 시작되지 않게 보류

    jid = f"zz_cd_{uuid.uuid4().hex[:8]}"
    registry_cleanup.append(jid)
    job_runner.submit(jid, _fake_record("explain", document_id=1), wake=job_runner.ensure_worker)

    # 진행 중(대기)인 잡은 지울 수 없다 — 409 · 문구 · detail
    res = http.delete(f"/api/llm/jobs/{jid}")
    assert res.status_code == 409
    err = res.json()["error"]
    assert err["code"] == "CONFLICT" and err["message"] == "진행 중인 작업은 취소 후 지울 수 있습니다"
    assert err["detail"]["job_id"] == jid

    # 대기 중 취소 = 큐 제거(LLM 0) — 200 + 사용량 없음
    res = http.post(f"/api/llm/jobs/{jid}/cancel")
    assert res.status_code == 200 and res.json() == {"status": "cancelled", "usage": None}
    item = next(it for it in http.get("/api/llm/jobs").json()["items"] if it["job_id"] == jid)
    assert item["status"] == "cancelled" and item["finished_at"] is not None

    # 이미 종료된 잡의 취소 = 409 · 문구
    res = http.post(f"/api/llm/jobs/{jid}/cancel")
    assert res.status_code == 409
    err = res.json()["error"]
    assert err["code"] == "CONFLICT" and err["message"] == "이미 완료된 작업입니다 — 결과가 보존돼 있습니다"
    assert err["detail"] == {"job_id": jid, "status": "cancelled"}

    # 재개해도 취소된 잡은 건너뛴다(핸들러 0회) — 지우기 후 목록에서 사라진다
    assert http.post("/api/llm/queue/resume").status_code == 200
    time.sleep(0.2)
    assert jid not in called
    assert http.delete(f"/api/llm/jobs/{jid}").json() == {"status": "dismissed"}
    assert all(it["job_id"] != jid for it in http.get("/api/llm/jobs").json()["items"])

    # 없는 잡 = 404 · 문구
    for res in (http.delete(f"/api/llm/jobs/{jid}"), http.post(f"/api/llm/jobs/{jid}/cancel")):
        assert res.status_code == 404
        assert res.json()["error"]["code"] == "NOT_FOUND"
        assert res.json()["error"]["message"] == "작업을 찾을 수 없습니다(만료되었을 수 있습니다)"


# ===========================================================================
# ⓔ 같은 레인 kind끼리 — 등록순 직렬 · 목록 정렬
# ===========================================================================
class _Rig:
    """가짜 핸들러 10개 — 시작·종료 순서와 동시 실행 수를 기록한다(핸들러는 잠깐 머물러 종료 시각이 갈린다)."""

    def __init__(self, monkeypatch) -> None:
        self.order: list[str] = []
        self.active = 0
        self.max_active = 0
        self.gates: dict[str, threading.Event] = {}
        self.started: dict[str, threading.Event] = {}
        self._lock = threading.Lock()
        for kind, fname in KIND_HANDLERS.items():
            monkeypatch.setattr(importlib.import_module(f"services.jobs.{kind}"), fname, self._make(kind))
        monkeypatch.setattr(improve_service, "collect_job_failure", lambda *a, **k: None)

    def _make(self, kind: str):
        def fake(job_id: str, job: dict):
            with self._lock:
                self.order.append(job_id)
                self.active += 1
                self.max_active = max(self.max_active, self.active)
            try:
                started = self.started.get(job_id)
                if started is not None:
                    started.set()
                gate = self.gates.get(job_id)
                if gate is not None:
                    assert gate.wait(10), "gate가 열리지 않았다"
                time.sleep(0.03)
                return {"fake": kind}
            finally:
                with self._lock:
                    self.active -= 1

        return fake

    def submit(self, kind: str, registry_cleanup: list, *, age_seconds: int) -> str:
        job_id = f"zz_{kind}_{uuid.uuid4().hex[:8]}"
        job = _fake_record(kind, created_at=dt.datetime.now() - dt.timedelta(seconds=age_seconds))
        registry_cleanup.append(job_id)
        job_runner.submit(job_id, job, wake=job_runner.ensure_worker)  # `start_*`와 같은 3단계(등록 → 워커 확인 → 큐 투입)
        return job_id


@pytest.fixture
def rig(monkeypatch, resumed_queue, registry_cleanup):
    r = _Rig(monkeypatch)
    yield r
    for gate in r.gates.values():
        gate.set()
    ids = list(registry_cleanup)
    _wait_until(lambda: all(_status(j) in (None, "done", "error", "cancelled") for j in ids), timeout=10)


@pytest.mark.parametrize("kinds", [
    BULK_KINDS + ["convert"],  # bulk 4 kind 혼합(convert·fetch 포함) + 같은 kind 반복
    INTERACTIVE_KINDS + ["explain"],  # interactive 3 kind 혼합
], ids=["bulk-lane-kinds", "interactive-lane-kinds"])
def test_same_lane_kinds_run_serially_in_registration_order_after_resume(
    rig, http, registry_cleanup, kinds
):
    job_runner.pause()  # 투입이 끝날 때까지 시작을 보류했다가 재개 — 등록순이 곧 실행 순서임을 본다
    n = len(kinds)
    ids = [rig.submit(kind, registry_cleanup, age_seconds=n - i + 10) for i, kind in enumerate(kinds)]
    job_runner.resume()
    assert _wait_until(lambda: all(_status(j) == "done" for j in ids))
    assert [j for j in rig.order if j in ids] == ids  # 등록순 실행
    assert rig.max_active == 1  # 같은 레인 안에서는 동시 1

    items = [it for it in http.get("/api/llm/jobs").json()["items"] if it["job_id"] in ids]
    assert [it["job_id"] for it in items] == list(reversed(ids))  # 종료 묶음 = 최신순
    assert {it["status"] for it in items} == {"done"}


@pytest.mark.parametrize("kinds", [
    ["convert", "fetch", "split_analyze", "improve_regression"],
    ["explain", "regenerate", "explain_extra"],
], ids=["bulk-lane-kinds", "interactive-lane-kinds"])
def test_same_lane_list_is_running_then_queued_registration_then_terminal_latest_first(
    rig, http, registry_cleanup, kinds
):
    # 종료 2건(먼저 끝난 순서 = 끝 시각 순서) → 실행 중 1(붙잡힘) + 대기 N
    done_a = rig.submit(kinds[0], registry_cleanup, age_seconds=100)
    assert _wait_until(lambda: _status(done_a) == "done")
    done_b = rig.submit(kinds[-1], registry_cleanup, age_seconds=99)
    assert _wait_until(lambda: _status(done_b) == "done")

    running = f"zz_hold_{uuid.uuid4().hex[:8]}"
    rig.gates[running], rig.started[running] = threading.Event(), threading.Event()
    registry_cleanup.append(running)
    job_runner.submit(
        running, _fake_record(kinds[0], created_at=dt.datetime.now() - dt.timedelta(seconds=50)), wake=job_runner.ensure_worker
    )
    assert rig.started[running].wait(5)

    waiting = [
        rig.submit(kind, registry_cleanup, age_seconds=40 - i) for i, kind in enumerate(kinds)
    ]
    mine = {done_a, done_b, running, *waiting}
    ordered = [it["job_id"] for it in http.get("/api/llm/jobs").json()["items"] if it["job_id"] in mine]
    assert ordered == [running, *waiting, done_b, done_a]  # running → queued(등록순) → 종료(최신순)
    statuses = {
        it["job_id"]: it["status"] for it in http.get("/api/llm/jobs").json()["items"] if it["job_id"] in mine
    }
    assert statuses[running] == "running"
    assert {statuses[j] for j in waiting} == {"queued"}

    rig.gates[running].set()
    assert _wait_until(lambda: all(_status(j) == "done" for j in waiting))
    assert [j for j in rig.order if j in waiting] == waiting  # 대기 잡은 등록순으로 실행
    assert rig.max_active == 1
