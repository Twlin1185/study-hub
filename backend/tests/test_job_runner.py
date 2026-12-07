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
