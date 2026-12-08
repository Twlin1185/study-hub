"""stage-69(V3-05) V-0 — 잡 러너(레지스트리·워커·취소·일시정지·ETA·훅) **현행 동작을 고정하는 특성 테스트**.

이 파일은 잡 러너가 `job_runner.py`로 추출되기 **전** 코드에서 먼저 통과시키고, PR-B~F 동안 **수정 없이**
계속 통과해야 한다(= "동작 무변"의 증명). 그래서 지시서 §2 B가 "유지된다"고 보장하는 패치 지점만 쓴다:

- 상태 객체(같은 객체 재수출): `job_runner.JOBS` · `job_runner.JOBS_LOCK` · `job_runner.QUEUE` · `job_runner.ETA_SAMPLES`
- 함수: kind 모듈의 `_do_*`(10개) · `job_runner.set_phase` · `job_runner.ensure_worker` · `job_runner.cancel` · `job_runner.dismiss` ·
  `job_runner.pause`/`resume`/`is_paused` · `job_runner.list_overview` · `job_runner.has_active_jobs` ·
  `job_runner.purge_expired` · `jobs_base._new_job_base`
- 훅은 구독자 모듈의 **속성**(`import_run_service.hook_job_*` · `improve_service.collect_job_failure`)을 패치해 기록한다.

`job_runner.current_job_id()`·`QUEUE_PAUSED`·워커 시작 표지는 읽지도 쓰지도 않는다 —
실제 워커 스레드를 돌려 "지금 처리 중"을 만든다(핸들러가 이벤트로 붙잡는다). LLM 호출 0 · 네트워크 0.

**넣지 않은 것**(의도된 변경이 뒤집는 현행 — 해당 PR이 새 동작 테스트로 고정한다): 대기 중 취소 잡의 tmp 잔류 ·
세션 저장소의 "연결 잡 진행 중에도 만료" · 훅 예외가 워커를 죽이는 것 · 잡 레코드의 원본 바이트 키 존재.

기존 테스트가 이미 덮는 항목(중복하지 않음 — 이 파일은 워커 스레드를 실제로 거치는 보완 관점)은 stage 문서 §7에 기록한다.
"""
from __future__ import annotations

import importlib

import datetime as dt
import logging
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

import pytest

from exceptions import ConflictError, NotFoundError, ValidationAppError
from services import llm_runner
from services import job_runner
from services import (
    answer_key_service,
    applied_exam_service,
    codex_adapter,
    import_run_service,
    improve_service,
    llm_engine_service,
    split_service,
)
from services.jobs import _base as jobs_base
from services import format_detect, llm_output, storage_paths

# kind → kind 모듈(`services/jobs/<kind>.py`)의 핸들러 함수 이름(10 kind 전수 — `_process_job` 분기 9 + else 1)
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
ALL_KINDS = list(KIND_HANDLERS)


def _wait_until(pred, timeout: float = 5.0, interval: float = 0.01) -> bool:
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


def _field(job_id: str, key: str):
    with job_runner.JOBS_LOCK:
        return job_runner.JOBS[job_id].get(key)


def _tmp_file(name: str, data: bytes = b"tmp-bytes") -> Path:
    """`storage_paths.CONVERT_TMP_DIR`(conftest 격리값) **직속** 파일 — PR-E의 "직속만 삭제" 확인과 양립한다."""
    storage_paths.CONVERT_TMP_DIR.mkdir(parents=True, exist_ok=True)
    path = storage_paths.CONVERT_TMP_DIR / name
    path.write_bytes(data)
    return path


class _Harness:
    """가짜 핸들러 10개 + 훅 기록기를 걸고 실제 워커 스레드로 잡을 돌리는 도구."""

    def __init__(self, monkeypatch) -> None:
        self.mp = monkeypatch
        self.events: list = []  # 순서 있는 기록(핸들러 호출 · 훅 호출 · 수집 호출)
        self.behaviors: dict = {}  # job_id -> callable(job_id, job) -> result
        self.job_ids: list = []
        self.gates: list = []
        self._sentinels: dict = {}
        self.procs: list = []
        self._eta_snapshot = {k: list(v) for k, v in job_runner.ETA_SAMPLES.items()}
        for kind, fname in KIND_HANDLERS.items():
            monkeypatch.setattr(importlib.import_module(f"services.jobs.{kind}"), fname, self._make_handler(kind, fname))
        self._install_hooks()
        job_runner.resume()

    # -- 가짜 핸들러 ------------------------------------------------------------------
    def _make_handler(self, kind: str, fname: str):
        def fake(job_id: str, job: dict):
            sentinel = self._sentinels.get(job_id)
            if sentinel is not None:
                sentinel.set()
                return {"sentinel": True}
            self.events.append(("handler", fname, job_id))
            behavior = self.behaviors.get(job_id)
            if behavior is not None:
                return behavior(job_id, job)
            return {"fake": kind}

        return fake

    # -- 훅 기록기(구독자 모듈의 속성 패치 — 호출 시점 조회) -------------------------------
    def _install_hooks(self) -> None:
        def observe(job_id):
            job = job_runner.JOBS.get(job_id)
            if job is None:
                return None, None
            tmp = job.get("_tmp_path")
            return job.get("status"), (Path(tmp).exists() if tmp else None)

        def hook(name):
            def recorder(run_id, **kwargs):
                status, tmp_exists = observe(kwargs.get("job_id"))
                self.events.append((name, run_id, kwargs, status, tmp_exists))

            return recorder

        def collect(job_kind, error_info, **kwargs):
            self.events.append(("collect", job_kind, error_info, kwargs))

        self.mp.setattr(import_run_service, "hook_job_started", hook("hook_started"))
        self.mp.setattr(import_run_service, "hook_job_done", hook("hook_done"))
        self.mp.setattr(import_run_service, "hook_job_failed", hook("hook_failed"))
        self.mp.setattr(import_run_service, "hook_job_cancelled", hook("hook_cancelled"))
        self.mp.setattr(improve_service, "collect_job_failure", collect)

    # -- 투입(= `start_*`가 하는 일: 등록 + 워커 확인 + 큐 투입) ---------------------------
    def submit(self, kind: str, job_id: str | None = None, *, behavior=None, **overrides):
        job_id = job_id or f"zz_{kind}_{uuid.uuid4().hex[:8]}"
        job = jobs_base._new_job_base(kind, resolved_engine="claude-cli", requested_engine="claude-cli", model=None)
        job["_label"] = f"label-{job_id}"
        job.update(overrides)
        if behavior is not None:
            self.behaviors[job_id] = behavior
        with job_runner.JOBS_LOCK:
            job_runner.JOBS[job_id] = job
        self.job_ids.append(job_id)
        job_runner.ensure_worker()
        job_runner.QUEUE.put(job_id)
        return job_id, job

    def gate(self) -> threading.Event:
        ev = threading.Event()
        self.gates.append(ev)
        return ev

    def hold(self, started: threading.Event, gate: threading.Event, then=None):
        """핸들러가 `started`를 알리고 `gate`가 열릴 때까지 붙잡힌다(= 워커가 그 잡을 "처리 중"으로 유지)."""

        def behavior(job_id, job):
            started.set()
            assert gate.wait(10), "gate가 열리지 않았다"
            return then(job_id, job) if then is not None else {"held": True}

        return behavior

    def drain(self, timeout: float = 10.0) -> None:
        """워커가 앞선 잡을 전부 끝낸(훅·tmp 정리 포함) 상태가 될 때까지 기다린다 — 직렬 워커라 센티넬이 처리되면 끝난 것."""
        jid = f"zz_drain_{uuid.uuid4().hex[:8]}"
        ev = threading.Event()
        self._sentinels[jid] = ev
        job = jobs_base._new_job_base("explain", resolved_engine="claude-cli", requested_engine="claude-cli", model=None)
        with job_runner.JOBS_LOCK:
            job_runner.JOBS[jid] = job
        self.job_ids.append(jid)
        job_runner.ensure_worker()
        job_runner.QUEUE.put(jid)
        assert ev.wait(timeout), "워커가 센티넬 잡을 처리하지 않았다(대기열이 막혔다)"

    def named(self, name: str) -> list:
        return [e for e in self.events if e[0] == name]

    def close(self) -> None:
        for ev in self.gates:
            ev.set()
        job_runner.resume()
        if self.job_ids:
            try:
                self.drain(timeout=15.0)
            except AssertionError:
                pass
        with job_runner.JOBS_LOCK:
            for jid in self.job_ids:
                job_runner.JOBS.pop(jid, None)
        for proc in self.procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        job_runner.ETA_SAMPLES.clear()
        job_runner.ETA_SAMPLES.update(self._eta_snapshot)


@pytest.fixture
def h(monkeypatch):
    harness = _Harness(monkeypatch)
    harness.drain()  # 이전 테스트가 남긴 대기열 항목을 먼저 비운다(가짜 핸들러가 이미 걸려 있다)
    harness.events.clear()
    try:
        yield harness
    finally:
        harness.close()


# ===========================================================================
# ⓘ 10 kind 각각 완료 전이 + result 기록 · 핸들러 라우팅
# ===========================================================================
@pytest.mark.parametrize("kind", ALL_KINDS)
def test_each_kind_routes_to_its_handler_and_completes_with_result(h, kind):
    job_id, job = h.submit(kind)
    assert _wait_until(lambda: _status(job_id) == "done")
    h.drain()

    assert h.named("handler") == [("handler", KIND_HANDLERS[kind], job_id)]  # 그 kind의 핸들러만 1회
    with job_runner.JOBS_LOCK:
        final = job_runner.JOBS[job_id]
    assert final is job  # 레지스트리의 같은 레코드가 갱신된다
    assert final["status"] == "done"
    assert final["result"] == {"fake": kind}
    assert final["_finished_at"] is not None
    assert final["_dequeued_at"] is not None
    assert final["error"] is None and final["_error_info"] is None

    item = next(it for it in job_runner.list_overview()["items"] if it["job_id"] == job_id)
    assert item["status"] == "done"
    assert item["started_at"] is not None and item["finished_at"] is not None
    assert item["progress"] is None and item["error_info"] is None


def test_handler_receives_registry_record_itself(h):
    seen = {}

    def behavior(job_id, job):
        with job_runner.JOBS_LOCK:
            seen["same"] = job_runner.JOBS[job_id] is job
        return {"ok": 1}

    job_id, _ = h.submit("convert", behavior=behavior)
    assert _wait_until(lambda: _status(job_id) == "done")
    assert seen == {"same": True}


def test_worker_processes_jobs_serially_in_registration_order(h):
    order: list = []
    ids = []
    for i in range(4):
        jid, _ = h.submit(
            "explain", behavior=lambda job_id, job, i=i: order.append(i) or {"i": i},
            created_at=dt.datetime.now() + dt.timedelta(milliseconds=i),
        )
        ids.append(jid)
    h.drain()
    assert order == [0, 1, 2, 3]
    assert all(_status(j) == "done" for j in ids)


def test_running_job_visible_as_running_with_progress_then_next_becomes_running(h):
    started_a, gate_a = threading.Event(), h.gate()
    started_b, gate_b = threading.Event(), h.gate()
    now = dt.datetime.now()
    a, _ = h.submit("convert", behavior=h.hold(started_a, gate_a), created_at=now - dt.timedelta(seconds=3))
    b, _ = h.submit("regenerate", behavior=h.hold(started_b, gate_b), created_at=now - dt.timedelta(seconds=2))
    assert started_a.wait(5)

    items = {it["job_id"]: it for it in job_runner.list_overview()["items"]}
    assert items[a]["status"] == "running" and items[a]["started_at"] is not None
    assert set(items[a]["progress"]) == {"phase", "detail", "elapsed_ms", "last_activity_at", "usage", "eta_ms"}
    assert items[b]["status"] == "queued" and items[b]["started_at"] is None and items[b]["progress"] is None

    gate_a.set()
    assert started_b.wait(5)  # 앞 잡이 끝나면 현재 처리 중 표시가 다음 잡으로 넘어간다
    items = {it["job_id"]: it for it in job_runner.list_overview()["items"]}
    assert items[a]["status"] == "done"
    assert items[b]["status"] == "running"
    gate_b.set()
    h.drain()
    assert _status(b) == "done"


def test_set_phase_is_reflected_in_running_progress(h):
    started, gate = threading.Event(), h.gate()

    def behavior(job_id, job):
        job_runner.set_phase(job_id, "llm_running", "세부")
        started.set()
        assert gate.wait(10)
        return {"ok": 1}

    job_id, _ = h.submit("convert", behavior=behavior)
    assert started.wait(5)
    item = next(it for it in job_runner.list_overview()["items"] if it["job_id"] == job_id)
    assert item["progress"]["phase"] == "llm_running"
    assert item["progress"]["detail"] == "세부"
    gate.set()


def test_set_phase_on_missing_job_is_noop():
    job_runner.set_phase("zz_no_such_job", "parsing")  # 예외 없음
    with job_runner.JOBS_LOCK:
        assert "zz_no_such_job" not in job_runner.JOBS


def test_job_removed_before_pickup_is_skipped_and_worker_continues(h):
    job_id, _ = h.submit("convert")
    # 워커가 집기 전에 만료·삭제된 잡은 조용히 건너뛴다 — 큐에 id만 남긴 채 레코드 제거
    ghost = f"zz_ghost_{uuid.uuid4().hex[:6]}"
    job_runner.QUEUE.put(ghost)
    h.drain()
    assert _status(ghost) is None
    assert _status(job_id) == "done"


# ===========================================================================
# ⓙ 실패 전이 — 예외 종류별 error / error_info
# ===========================================================================
def _run_failing(h, exc, kind="convert", **overrides):
    def behavior(job_id, job):
        raise exc

    job_id, job = h.submit(kind, behavior=behavior, **overrides)
    assert _wait_until(lambda: _status(job_id) == "error")
    h.drain()
    return job_id, job


@pytest.mark.parametrize(
    "exc",
    [
        llm_runner.ClaudeCliError("cli boom"),
        llm_engine_service.ApiEngineError("api boom", kind="other"),
        codex_adapter.CodexCliError("codex boom"),
    ],
    ids=["claude_cli", "api_engine", "codex_cli"],
)
def test_engine_errors_hide_raw_message_and_use_generic_error_info(h, exc, caplog):
    with caplog.at_level(logging.ERROR, logger="services.jobs._base"):
        job_id, job = _run_failing(h, exc)
    assert job["status"] == "error"
    assert job["error"] is None  # 엔진 원문은 error_info로만 노출
    assert job["_finished_at"] is not None
    info = job["_error_info"]
    assert isinstance(info, dict) and info["kind"] == "other"
    assert info["message"] == "변환 처리 중 알 수 없는 오류가 발생했습니다."
    assert info["fallback_available"] is False
    assert not [r for r in caplog.records if "미분류 예외" in r.getMessage()]  # 분류된 예외는 traceback 로그 없음
    item = next(it for it in job_runner.list_overview()["items"] if it["job_id"] == job_id)
    assert item["status"] == "error" and item["error_info"] == info


def test_app_error_keeps_its_safe_message(h):
    job_id, job = _run_failing(h, ValidationAppError("검증에 실패했습니다"))
    assert job["error"] == "검증에 실패했습니다"
    assert job["_error_info"]["kind"] == "other"
    assert job["_error_info"]["message"] == "검증에 실패했습니다"


def test_structured_failures_clear_error_and_classify_kind(h):
    job_id, job = _run_failing(h, format_detect.TooLargeError("너무 깁니다", action="나눠 올리세요."))
    assert job["error"] is None
    info = job["_error_info"]
    assert info["kind"] == "too_large"
    assert info["alternatives"] == ["split_import"]  # convert 잡 한정
    assert info["action"].endswith("또는 [분할 반입]을 이용하세요.")


def test_invalid_llm_output_is_app_error_message_with_invalid_output_kind(h):
    job_id, job = _run_failing(h, llm_output.InvalidLlmOutputError("JSON이 아닙니다", truncated=False))
    assert job["error"] == "JSON이 아닙니다"
    assert job["_error_info"]["kind"] == "invalid_output"


def test_unclassified_exception_logs_traceback_and_uses_generic_info(h, caplog):
    with caplog.at_level(logging.ERROR, logger="services.jobs._base"):
        job_id, job = _run_failing(h, RuntimeError("zzz-internal"), kind="regenerate")
    assert job["error"] is None
    assert job["_error_info"]["kind"] == "other"
    assert job["_error_info"]["message"] == "변환 처리 중 알 수 없는 오류가 발생했습니다."
    logged = [r for r in caplog.records if "미분류 예외" in r.getMessage()]
    assert len(logged) == 1
    assert job_id in logged[0].getMessage() and "regenerate" in logged[0].getMessage()
    assert logged[0].exc_info is not None


def test_preset_error_info_is_not_overwritten_by_fallback_classification(h):
    preset = {
        "kind": "rate_limit", "limit_kind": "5h", "resets_at": None, "message": "한도 초과",
        "action": "나중에", "fallback_available": False,
    }

    def behavior(job_id, job):
        job["_error_info"] = dict(preset)  # `_handle_engine_failure`가 심는 것과 같은 자리
        raise llm_runner.ClaudeCliError("limit")

    job_id, job = h.submit("convert", behavior=behavior)
    assert _wait_until(lambda: _status(job_id) == "error")
    h.drain()
    assert job["_error_info"] == preset
    assert job["error"] is None


def test_worker_keeps_running_after_a_failed_job(h):
    _run_failing(h, RuntimeError("first fails"))
    ok_id, _ = h.submit("explain")
    assert _wait_until(lambda: _status(ok_id) == "done")


# ===========================================================================
# ⓚ 훅 4종의 호출 시점·인자 + 실패 시 수집 → 훅 순서
# ===========================================================================
def test_hooks_started_then_done_for_run_linked_convert(h):
    job_id, _ = h.submit(
        "convert", _run_id=7, behavior=lambda jid, job: {"result_preview_id": "pv1"}
    )
    assert _wait_until(lambda: _status(job_id) == "done")
    h.drain()

    kinds = [e[0] for e in h.events if e[0] != "collect"]
    assert kinds == ["hook_started", "handler", "hook_done"]  # 시작 훅 → 핸들러 → 완료 훅
    started, _, done = [e for e in h.events if e[0] != "collect"]
    assert started[1] == 7
    assert started[2] == {"job_id": job_id, "job_kind": "convert", "is_split_piece": False}
    assert started[3] == "running"  # 워커가 집은 직후(완료 전)
    assert done[1] == 7
    assert done[2] == {
        "job_id": job_id, "job_kind": "convert", "preview_id": "pv1", "chunk_index": None, "chunks": None,
    }
    assert done[3] == "done"  # 완료 확정 뒤에 호출된다
    assert h.named("collect") == []


def test_hooks_carry_split_piece_and_chunk_values(h):
    job_id, _ = h.submit(
        "convert", _run_id=3, _split_id="spl_x", _split_chunk_index=2,
        behavior=lambda jid, job: {"result_preview_id": "pv9", "chunk_count": 5},
    )
    assert _wait_until(lambda: _status(job_id) == "done")
    h.drain()
    started, done = h.named("hook_started")[0], h.named("hook_done")[0]
    assert started[2]["is_split_piece"] is True
    assert done[2]["chunk_index"] == 2 and done[2]["chunks"] == 5 and done[2]["preview_id"] == "pv9"


def test_hooks_are_skipped_for_jobs_without_run_id(h):
    ok_id, _ = h.submit("convert")
    bad_id, _ = h.submit("fetch", behavior=lambda jid, job: (_ for _ in ()).throw(RuntimeError("x")))
    assert _wait_until(lambda: _status(ok_id) == "done" and _status(bad_id) == "error")
    h.drain()
    assert h.named("hook_started") == [] and h.named("hook_done") == []
    assert h.named("hook_failed") == [] and h.named("hook_cancelled") == []


def test_failure_collects_before_failed_hook_and_passes_snapshot_values(h):
    src = _tmp_file("zz_collect_src.pdf", b"%PDF-source-bytes")

    def behavior(job_id, job):
        raise llm_output.InvalidLlmOutputError("깨진 출력", truncated=True, raw_output="RAW-OUTPUT")

    job_id, job = h.submit(
        "convert", _run_id=11, behavior=behavior, _tmp_path=str(src), _source_filename="원본.pdf",
    )
    assert _wait_until(lambda: _status(job_id) == "error")
    h.drain()

    sequence = [e[0] for e in h.events]
    assert sequence == ["hook_started", "handler", "collect", "hook_failed"]  # 수집 → 반입 건 훅
    _, job_kind, error_info, kwargs = h.named("collect")[0]
    assert job_kind == "convert"
    assert error_info == job["_error_info"] and error_info["kind"] == "invalid_output"
    assert kwargs == {
        "engine": "claude-cli", "source_filename": "원본.pdf", "source_bytes": b"%PDF-source-bytes",
        "output_text": "RAW-OUTPUT", "run_id": 11,
    }
    failed = h.named("hook_failed")[0]
    assert failed[1] == 11
    assert failed[2] == {
        "job_id": job_id, "job_kind": "convert", "error_kind": "invalid_output",
        "error_message": error_info["message"], "is_split_piece": False,
    }
    assert failed[3] == "error"  # 오류 확정 뒤
    assert failed[4] is True  # 임시 파일 삭제보다 먼저(훅 시점에 원본 tmp가 아직 있다)


@pytest.mark.parametrize(
    "kind,collected",
    [
        ("convert", True), ("fetch", True), ("split_analyze", True),
        ("regenerate", False), ("answer_key", False), ("explain", False), ("applied_exam", False),
        ("improve_proposal", False), ("improve_regression", False), ("explain_extra", False),
    ],
)
def test_failure_collection_targets_only_convert_fetch_split_analyze(h, kind, collected):
    job_id, _ = _run_failing(h, RuntimeError("fail"), kind=kind, _run_id=5)
    assert bool(h.named("collect")) is collected
    if collected:
        assert h.named("collect")[0][1] == kind
    assert len(h.named("hook_failed")) == 1  # 반입 건 훅은 kind와 무관하게 `_run_id`가 있으면 호출


def test_failure_collection_does_not_require_run_id(h):
    job_id, job = _run_failing(h, RuntimeError("fail"), kind="convert")
    assert len(h.named("collect")) == 1
    assert h.named("collect")[0][3]["run_id"] is None
    assert h.named("hook_failed") == []  # 반입 건 훅은 `_run_id`가 있어야 호출


def test_collect_output_text_only_for_invalid_llm_output(h):
    _run_failing(h, RuntimeError("fail"), kind="convert", _run_id=1)
    assert h.named("collect")[0][3]["output_text"] is None


def test_cancel_hook_fires_after_cancel_for_waiting_job_and_no_other_hooks(h):
    job_runner.pause()
    job_id, _ = h.submit("convert", _run_id=21, _split_id="spl_c")
    assert job_runner.cancel(job_id) == {"status": "cancelled", "usage": None}
    cancelled = h.named("hook_cancelled")
    assert len(cancelled) == 1
    assert cancelled[0][1] == 21
    assert cancelled[0][2] == {"job_id": job_id, "job_kind": "convert", "is_split_piece": True}
    assert cancelled[0][3] == "cancelled"  # 취소 확정 뒤 호출
    job_runner.resume()
    h.drain()
    assert h.named("hook_started") == [] and h.named("handler") == []  # 취소된 대기 잡은 시작도 하지 않는다
    assert h.named("hook_done") == [] and h.named("hook_failed") == []


# ===========================================================================
# ⓛ 취소 3경로 — 대기 중 · 실행 중 · 완료와의 경합
# ===========================================================================
def test_cancel_waiting_job_is_skipped_by_worker(h):
    job_runner.pause()
    job_id, job = h.submit("explain")
    result = job_runner.cancel(job_id)
    assert result == {"status": "cancelled", "usage": None}
    assert _status(job_id) == "cancelled" and job["_cancel_requested"] is True
    assert job["_finished_at"] is not None
    job_runner.resume()
    h.drain()
    assert h.named("handler") == []  # LLM 0
    assert _status(job_id) == "cancelled" and job["result"] is None


def test_cancel_running_job_kills_process_closes_stream_and_discards_result(h):
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    h.procs.append(proc)

    class _Stream:
        closed = False

        def close(self):
            _Stream.closed = True

    started, gate = threading.Event(), h.gate()
    usage = {"input_tokens": 120, "output_tokens": 40, "cost_usd": 0.01}
    job_id, job = h.submit(
        "convert", _run_id=31, _proc=proc, _api_stream=_Stream(), _usage=dict(usage),
        behavior=h.hold(started, gate, then=lambda jid, j: {"result_preview_id": "must-be-discarded"}),
    )
    assert started.wait(5)

    result = job_runner.cancel(job_id)
    assert result == {"status": "cancelled", "usage": usage}
    assert _status(job_id) == "cancelled"
    assert _wait_until(lambda: proc.poll() is not None, timeout=5)  # 실제로 종료됨
    assert _Stream.closed is True

    gate.set()  # 처리 중이던 핸들러가 뒤늦게 결과를 돌려준다
    h.drain()
    assert job["status"] == "cancelled" and job["result"] is None  # 완료 산출물 폐기
    assert h.named("hook_done") == [] and h.named("hook_failed") == [] and h.named("collect") == []
    assert len(h.named("hook_cancelled")) == 1


def test_exception_arriving_after_cancel_is_not_recorded_as_error(h):
    started, gate = threading.Event(), h.gate()

    def after_gate(jid, j):
        raise llm_runner.ClaudeCliError("킬로 인한 비정상 종료(부산물)")

    job_id, job = h.submit("convert", _run_id=41, behavior=h.hold(started, gate, then=after_gate))
    assert started.wait(5)
    job_runner.cancel(job_id)
    gate.set()
    h.drain()
    assert job["status"] == "cancelled"
    assert job["error"] is None and job["_error_info"] is None
    assert h.named("collect") == [] and h.named("hook_failed") == []  # 폴백·사례 수집도 하지 않는다
    # 이어서 워커가 계속 돈다
    nxt, _ = h.submit("explain")
    assert _wait_until(lambda: _status(nxt) == "done")


def test_handler_raising_job_cancelled_after_cancel_leaves_cancelled(h):
    started, gate = threading.Event(), h.gate()

    def raise_cancelled(jid, j):
        raise job_runner.JobCancelled()

    job_id, job = h.submit("regenerate", behavior=h.hold(started, gate, then=raise_cancelled))
    assert started.wait(5)
    job_runner.cancel(job_id)
    gate.set()
    h.drain()
    assert job["status"] == "cancelled" and job["error"] is None and job["_error_info"] is None
    assert h.named("hook_failed") == []


def test_cancel_after_completion_is_409_and_result_is_preserved(h):
    job_id, job = h.submit("convert", behavior=lambda jid, j: {"result_preview_id": "keep-me"})
    assert _wait_until(lambda: _status(job_id) == "done")
    with pytest.raises(ConflictError) as excinfo:
        job_runner.cancel(job_id)
    assert "이미 완료된 작업" in str(excinfo.value)
    assert job["status"] == "done" and job["result"] == {"result_preview_id": "keep-me"}


def test_cancel_wins_over_completion_when_it_reaches_the_lock_first(h):
    started, gate = threading.Event(), h.gate()
    job_id, job = h.submit(
        "convert", _run_id=51,
        behavior=h.hold(started, gate, then=lambda jid, j: {"result_preview_id": "late"}),
    )
    assert started.wait(5)
    job_runner.cancel(job_id)
    gate.set()
    h.drain()
    assert job["status"] == "cancelled" and job["result"] is None
    assert h.named("hook_done") == []


def test_cancel_missing_job_is_404(h):
    with pytest.raises(NotFoundError):
        job_runner.cancel("zz_no_such_job")


# ===========================================================================
# ⓜ 일시정지 — 투입은 허용 · 다음 잡 시작만 보류 · 재개 뒤 등록순 · 실행 중 잡은 무영향
# ===========================================================================
def test_pause_holds_submitted_jobs_then_resume_runs_them_in_registration_order(h):
    assert job_runner.pause() is True and job_runner.is_paused() is True
    now = dt.datetime.now()
    ids = []
    for i, kind in enumerate(["convert", "explain", "regenerate"]):
        jid, _ = h.submit(kind, created_at=now - dt.timedelta(seconds=10 - i))
        ids.append(jid)
    time.sleep(0.25)
    assert h.named("handler") == []  # 보류됨
    overview = job_runner.list_overview()
    assert overview["queue"] == {"paused": True, "concurrency": 1}
    mine = [it for it in overview["items"] if it["job_id"] in ids]
    assert [it["job_id"] for it in mine] == ids and {it["status"] for it in mine} == {"queued"}

    assert job_runner.resume() is False and job_runner.is_paused() is False
    h.drain()
    assert [e[2] for e in h.named("handler") if e[2] in ids] == ids  # 등록순 실행
    assert all(_status(j) == "done" for j in ids)
    assert job_runner.list_overview()["queue"]["paused"] is False


def test_pause_does_not_interrupt_running_job_but_holds_the_next(h):
    started, gate = threading.Event(), h.gate()
    now = dt.datetime.now()
    a, _ = h.submit("convert", behavior=h.hold(started, gate), created_at=now - dt.timedelta(seconds=2))
    assert started.wait(5)
    b, _ = h.submit("explain", created_at=now - dt.timedelta(seconds=1))
    job_runner.pause()
    items = {it["job_id"]: it for it in job_runner.list_overview()["items"]}
    assert items[a]["status"] == "running"  # 일시정지는 실행 중 잡에 무영향

    gate.set()
    assert _wait_until(lambda: _status(a) == "done")  # 실행 중이던 잡은 일시정지 중에도 끝난다
    time.sleep(0.25)
    assert _status(b) == "running" and not [e for e in h.named("handler") if e[2] == b]  # 다음 잡은 보류
    job_runner.resume()
    assert _wait_until(lambda: _status(b) == "done")


def test_pause_and_resume_are_idempotent(h):
    assert job_runner.pause() is True and job_runner.pause() is True
    assert job_runner.is_paused() is True
    assert job_runner.resume() is False and job_runner.resume() is False
    assert job_runner.is_paused() is False


# ===========================================================================
# ⓝ 목록 — 정렬 · 파생 상태 · ref 10 kind · 항목 모양
# ===========================================================================
def test_list_order_running_then_queued_registration_then_terminal_latest_first(h):
    now = dt.datetime.now()
    # 먼저 종료 2건(worker 경유 — `_finished_at` 순서가 곧 완료 순서)
    t_old, _ = h.submit("explain", created_at=now - dt.timedelta(seconds=30))
    assert _wait_until(lambda: _status(t_old) == "done")
    h.drain()
    t_new, _ = h.submit("explain", created_at=now - dt.timedelta(seconds=29))
    assert _wait_until(lambda: _status(t_new) == "done")
    h.drain()

    started, gate = threading.Event(), h.gate()
    run, _ = h.submit("convert", created_at=now - dt.timedelta(seconds=20), behavior=h.hold(started, gate))
    assert started.wait(5)
    q1, _ = h.submit("fetch", created_at=now - dt.timedelta(seconds=10))
    q2, _ = h.submit("regenerate", created_at=now - dt.timedelta(seconds=5))

    mine = {run, q1, q2, t_old, t_new}
    ordered = [it["job_id"] for it in job_runner.list_overview()["items"] if it["job_id"] in mine]
    assert ordered == [run, q1, q2, t_new, t_old]  # running → queued(등록순) → 종료(최신순)
    gate.set()


EXPECTED_ITEM_KEYS = {
    "job_id", "kind", "status", "label", "engine", "model", "created_at", "started_at", "finished_at",
    "progress", "error_info", "ref", "run_id", "run_label",
}

# kind → (잡 레코드에 심는 값, 기대 ref)
REF_CASES = {
    "convert": ({"_split_id": "spl_1"}, {"preview_id": None, "split_id": "spl_1"}),
    "fetch": ({}, {"preview_id": None, "split_id": None}),
    "regenerate": ({"document_id": 7}, {"document_id": 7}),
    "explain": ({"document_id": 8}, {"document_id": 8}),
    "explain_extra": ({"document_id": 9}, {"document_id": 9}),
    "answer_key": ({"_key_id": "ak_1"}, {"key_id": "ak_1"}),
    "applied_exam": ({"gen_id": "gen_a"}, {"gen_id": "gen_a"}),
    "improve_proposal": ({"gen_id": "gen_i"}, {"gen_id": "gen_i"}),
    "improve_regression": ({"_reg_id": "reg_1"}, {"reg_id": "reg_1"}),
    "split_analyze": ({"_split_id": "spl_2"}, {"split_id": "spl_2"}),
}


@pytest.mark.parametrize("kind", ALL_KINDS)
def test_list_item_shape_and_ref_per_kind(kind):
    values, expected_ref = REF_CASES[kind]
    job_id = f"zz_ref_{kind}_{uuid.uuid4().hex[:6]}"
    job = jobs_base._new_job_base(kind, resolved_engine="claude-cli", requested_engine="claude-cli", model="opus")
    job.update(values)
    job.update({"_label": None, "_run_id": 4, "_run_label": "건 라벨"})
    with job_runner.JOBS_LOCK:
        job_runner.JOBS[job_id] = job
    try:
        item = next(it for it in job_runner.list_overview()["items"] if it["job_id"] == job_id)
    finally:
        with job_runner.JOBS_LOCK:
            job_runner.JOBS.pop(job_id, None)
    assert set(item) == EXPECTED_ITEM_KEYS
    assert item["kind"] == kind and item["status"] == "queued"
    assert item["label"] == kind  # `_label`이 비면 kind로 폴백
    assert item["engine"] == "claude-cli" and item["model"] == "opus"
    assert item["ref"] == expected_ref
    assert item["run_id"] == 4 and item["run_label"] == "건 라벨"
    assert item["created_at"] == job["created_at"].isoformat()
    assert item["started_at"] is None and item["finished_at"] is None and item["progress"] is None


def test_list_convert_done_ref_carries_result_preview_id(h):
    job_id, _ = h.submit("convert", behavior=lambda jid, j: {"result_preview_id": "pv_list"})
    assert _wait_until(lambda: _status(job_id) == "done")
    item = next(it for it in job_runner.list_overview()["items"] if it["job_id"] == job_id)
    assert item["ref"] == {"preview_id": "pv_list", "split_id": None}


def test_list_error_info_only_for_error_status(h):
    ok_id, _ = h.submit("explain")
    bad_id, _ = h.submit("explain", behavior=lambda jid, j: (_ for _ in ()).throw(RuntimeError("x")))
    assert _wait_until(lambda: _status(ok_id) == "done" and _status(bad_id) == "error")
    items = {it["job_id"]: it for it in job_runner.list_overview()["items"]}
    assert items[ok_id]["error_info"] is None
    assert items[bad_id]["error_info"]["kind"] == "other"


# ===========================================================================
# ⓞ 지우기 — 404 · 409 · 종료 잡 제거
# ===========================================================================
def test_dismiss_running_and_queued_are_409_then_done_is_removed(h):
    started, gate = threading.Event(), h.gate()
    now = dt.datetime.now()
    run, _ = h.submit("convert", created_at=now - dt.timedelta(seconds=2), behavior=h.hold(started, gate))
    assert started.wait(5)
    queued, _ = h.submit("explain", created_at=now - dt.timedelta(seconds=1))

    for jid in (run, queued):
        with pytest.raises(ConflictError) as excinfo:
            job_runner.dismiss(jid)
        assert "취소 후 지울 수 있습니다" in str(excinfo.value)
        assert _status(jid) == "running"  # 내부 literal — 지워지지 않는다

    gate.set()
    assert _wait_until(lambda: _status(queued) == "done")
    h.drain()
    assert job_runner.dismiss(run) == {"status": "dismissed"}
    assert _status(run) is None


def test_dismiss_cancelled_and_error_jobs(h):
    job_runner.pause()
    waiting, _ = h.submit("explain")
    job_runner.cancel(waiting)
    assert job_runner.dismiss(waiting) == {"status": "dismissed"}
    job_runner.resume()
    bad_id, _ = _run_failing(h, RuntimeError("x"), kind="explain")
    assert job_runner.dismiss(bad_id) == {"status": "dismissed"}
    with pytest.raises(NotFoundError):
        job_runner.dismiss(bad_id)  # 이미 지워졌다


def test_dismiss_missing_job_is_404():
    with pytest.raises(NotFoundError):
        job_runner.dismiss("zz_no_such_job")


# ===========================================================================
# 만료(purge) · 활성 잡 판정 — 종료 3상태만 TTL 대상(기준 = `_finished_at`, 없으면 `created_at`)
# ===========================================================================
def test_purge_expired_jobs_drops_only_stale_terminal_jobs(monkeypatch):
    jobs: dict = {}
    monkeypatch.setattr(job_runner, "JOBS", jobs)  # 이름 재대입 패치 지점(test_integrity_guards 관용구 — 어댑터가 자기 전역을 넘긴다)
    now = dt.datetime.now()

    def make(status, **kw):
        job = jobs_base._new_job_base("convert", resolved_engine="claude-cli", requested_engine="claude-cli", model=None)
        job.update({"status": status, **kw})
        return job

    two_h, thirty_m = dt.timedelta(hours=2), dt.timedelta(minutes=30)
    jobs["done_old"] = make("done", _finished_at=now - two_h)
    jobs["error_old"] = make("error", _finished_at=now - two_h)
    jobs["cancelled_old"] = make("cancelled", _finished_at=now - two_h)
    jobs["done_fresh"] = make("done", _finished_at=now - thirty_m)
    jobs["done_no_finished_old_created"] = make("done", created_at=now - two_h, _finished_at=None)
    jobs["done_no_finished_fresh_created"] = make("done", created_at=now - thirty_m, _finished_at=None)
    jobs["running_ancient"] = make("running", created_at=now - dt.timedelta(hours=9))

    job_runner.purge_expired()
    assert set(jobs) == {"done_fresh", "done_no_finished_fresh_created", "running_ancient"}


def test_has_active_jobs_true_only_when_a_non_terminal_job_exists(monkeypatch):
    jobs: dict = {}
    monkeypatch.setattr(job_runner, "JOBS", jobs)
    assert job_runner.has_active_jobs() is False
    for status in ("done", "error", "cancelled"):
        jobs[f"t_{status}"] = {"status": status, "created_at": dt.datetime.now()}
    assert job_runner.has_active_jobs() is False
    jobs["run"] = {"status": "running", "created_at": dt.datetime.now()}
    assert job_runner.has_active_jobs() is True


# ===========================================================================
# ⓟ ETA — 표본 기록 · 추정(실행 중 잡의 progress.eta_ms)
# ===========================================================================
def test_completed_job_records_eta_sample_with_input_size(h):
    job_runner.ETA_SAMPLES["convert"][:] = []
    job_id, _ = h.submit("convert", _input_size=321, behavior=lambda jid, j: time.sleep(0.02) or {"ok": 1})
    assert _wait_until(lambda: _status(job_id) == "done")
    h.drain()
    samples = list(job_runner.ETA_SAMPLES["convert"])
    assert len(samples) == 1 and samples[0][0] == 321 and samples[0][1] >= 20  # (입력 크기, 소요 ms)


def test_eta_sample_not_recorded_for_zero_size_failed_or_cancel_won_jobs(h):
    job_runner.ETA_SAMPLES["convert"][:] = []
    job_runner.ETA_SAMPLES["regenerate"][:] = []
    zero, _ = h.submit("convert", _input_size=0, behavior=lambda jid, j: time.sleep(0.01) or {"ok": 1})
    failed, _ = h.submit(
        "convert", _input_size=100, behavior=lambda jid, j: (_ for _ in ()).throw(RuntimeError("x"))
    )
    started, gate = threading.Event(), h.gate()
    cancelled, _ = h.submit("regenerate", _input_size=100, behavior=h.hold(started, gate))
    assert started.wait(5)
    job_runner.cancel(cancelled)
    gate.set()
    h.drain()
    assert job_runner.ETA_SAMPLES["convert"] == [] and job_runner.ETA_SAMPLES["regenerate"] == []


def test_eta_samples_keep_only_latest_twenty(h):
    job_runner.ETA_SAMPLES["convert"][:] = [(1, 1)] + [(n, 10) for n in range(2, 21)]  # 20개(첫 표본 = (1, 1))
    job_id, _ = h.submit("convert", _input_size=999, behavior=lambda jid, j: time.sleep(0.01) or {"ok": 1})
    assert _wait_until(lambda: _status(job_id) == "done")
    h.drain()
    samples = job_runner.ETA_SAMPLES["convert"]
    assert len(samples) == 20
    assert samples[0] == (2, 10) and samples[-1][0] == 999  # 가장 오래된 표본이 밀려난다


def test_running_job_eta_is_estimate_minus_elapsed_and_none_without_basis(h):
    # 10ms/byte 표본 1개 → 입력 500 byte = 5000ms 추정, 이미 약 2초 경과 → 남은 시간 ≈ 3000ms
    job_runner.ETA_SAMPLES["convert"][:] = [(1000, 10000)]
    job_runner.ETA_SAMPLES["regenerate"][:] = []
    now = dt.datetime.now()
    started_a, gate_a = threading.Event(), h.gate()
    a, _ = h.submit(
        "convert", _input_size=500, _started_at=now - dt.timedelta(seconds=2), created_at=now - dt.timedelta(seconds=3),
        behavior=h.hold(started_a, gate_a),
    )
    assert started_a.wait(5)
    item = next(it for it in job_runner.list_overview()["items"] if it["job_id"] == a)
    assert 2000 <= item["progress"]["eta_ms"] <= 3000
    assert item["progress"]["elapsed_ms"] >= 2000

    gate_a.set()
    h.drain()

    # 표본 없는 kind · 입력 크기 0 → eta 생략
    for kind, size in (("regenerate", 500), ("convert", 0)):
        started, gate = threading.Event(), h.gate()
        jid, _ = h.submit(kind, _input_size=size, behavior=h.hold(started, gate))
        assert started.wait(5)
        item = next(it for it in job_runner.list_overview()["items"] if it["job_id"] == jid)
        assert item["progress"]["eta_ms"] is None
        gate.set()
        h.drain()


def test_running_job_progress_reports_usage_snapshot(h):
    started, gate = threading.Event(), h.gate()
    job_id, _ = h.submit(
        "convert", _usage={"input_tokens": 5, "output_tokens": 7, "cost_usd": 0.5},
        behavior=h.hold(started, gate),
    )
    assert started.wait(5)
    item = next(it for it in job_runner.list_overview()["items"] if it["job_id"] == job_id)
    assert item["progress"]["usage"] == {"input_tokens": 5, "output_tokens": 7, "cost_usd": 0.5}
    assert item["progress"]["phase"] == "preparing"  # 기본 단계
    gate.set()


# ===========================================================================
# ⓠ 처리한 잡의 `_tmp_path` · `_extra_tmp_paths` 삭제(워커가 처리한 잡만 — tmp는 CONVERT_TMP_DIR 직속)
# ===========================================================================
def _tmp_set(prefix: str):
    main = _tmp_file(f"{prefix}_main.pdf", b"main")
    extra1 = _tmp_file(f"{prefix}_extra1.txt", b"e1")
    extra2 = _tmp_file(f"{prefix}_extra2.txt", b"e2")
    keep = _tmp_file(f"{prefix}_unrelated.txt", b"keep")
    return main, [extra1, extra2], keep


def test_done_job_tmp_and_extra_tmp_files_are_deleted(h):
    main, extras, keep = _tmp_set("zz_done")
    missing_extra = storage_paths.CONVERT_TMP_DIR / "zz_done_already_gone.txt"  # 이미 없는 경로도 무해
    job_id, _ = h.submit(
        "convert", _tmp_path=str(main), _extra_tmp_paths=[str(p) for p in extras] + [str(missing_extra)]
    )
    assert _wait_until(lambda: _status(job_id) == "done")
    h.drain()
    assert not main.exists() and not any(p.exists() for p in extras)
    assert keep.exists()  # 잡 레코드에 없는 파일은 건드리지 않는다


def test_failed_job_tmp_files_are_deleted(h):
    main, extras, keep = _tmp_set("zz_err")
    _run_failing(h, RuntimeError("x"), _tmp_path=str(main), _extra_tmp_paths=[str(p) for p in extras])
    assert not main.exists() and not any(p.exists() for p in extras)
    assert keep.exists()


def test_running_cancelled_job_tmp_files_are_deleted_after_handler_returns(h):
    main, extras, keep = _tmp_set("zz_cancel")
    started, gate = threading.Event(), h.gate()
    job_id, _ = h.submit(
        "convert", _tmp_path=str(main), _extra_tmp_paths=[str(p) for p in extras], behavior=h.hold(started, gate)
    )
    assert started.wait(5)
    job_runner.cancel(job_id)
    assert main.exists()  # 실행 중 취소 직후 — 핸들러가 아직 파일을 쓰는 중일 수 있어 지우지 않는다
    gate.set()
    h.drain()
    assert not main.exists() and not any(p.exists() for p in extras)
    assert keep.exists()


def test_job_without_tmp_paths_completes_normally(h):
    job_id, _ = h.submit("explain", _tmp_path=None, _extra_tmp_paths=[])
    assert _wait_until(lambda: _status(job_id) == "done")


# ===========================================================================
# ⓡ 세션 저장소 5곳 — 연결 잡이 없는 항목은 생성 1시간 뒤 만료(생성 기준)
# ===========================================================================
def _aged(minutes: int) -> dt.datetime:
    return dt.datetime.now() - dt.timedelta(minutes=minutes)


def test_session_store_ttl_constants_are_one_hour():
    one_hour = dt.timedelta(hours=1)
    assert answer_key_service.KEY_TTL == one_hour
    assert applied_exam_service.GEN_TTL == one_hour
    assert improve_service.GEN_TTL == one_hour and improve_service.REG_TTL == one_hour
    assert split_service.STATE_TTL == one_hour


@pytest.mark.parametrize(
    "store,lock_name,purge,stamp_key",
    [
        (answer_key_service, "_KEYS", answer_key_service._purge_expired, "created_at"),
        (applied_exam_service, "_GENS", applied_exam_service._purge_expired, "created_at"),
        (improve_service, "_GENS", improve_service._purge_gen, "created_at"),
        (improve_service, "_REGS", improve_service._purge_reg, "created_at"),
        (split_service, "_STATE", split_service._purge_expired, "_mem_since"),
    ],
    ids=["answer_key", "applied_exam", "improve_gen", "improve_reg", "split_state"],
)
def test_session_store_expires_by_age_without_linked_job(monkeypatch, store, lock_name, purge, stamp_key):
    registry = getattr(store, lock_name)
    monkeypatch.setitem(registry, "zz_stale", {stamp_key: _aged(61)})
    monkeypatch.setitem(registry, "zz_fresh", {stamp_key: _aged(30)})
    purge()
    assert "zz_stale" not in registry  # 생성 1시간 초과 → 만료
    assert "zz_fresh" in registry  # 1시간 이내 → 유지
