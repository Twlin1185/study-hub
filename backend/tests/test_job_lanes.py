"""stage-70 V-6(PR-D) — 2레인(bulk · interactive): 레인당 동시 1 · 대화형이 대량에 막히지 않음 · 일시정지·취소·사망 감지의 레인화.

저장소 미주입(영속 0) · 핸들러 10종 전부 가짜(LLM 0 · 네트워크 0 · 서버 구동 0). 스레드 타이밍에 기대는 단언은 이벤트(`threading.Event`)
동기화로만 만든다(sleep 기반 대기 단언 최소화).
"""
from __future__ import annotations

import importlib

import queue
import threading
import time
import uuid

import pytest
from fastapi.testclient import TestClient

import main
from services import convert_service as cs
from services.jobs import convert as convert_job
from services.jobs import regenerate as regenerate_job
from services.jobs import _base as jobs_base
from services import job_runner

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
BULK = {"convert", "fetch", "split_analyze", "improve_regression"}
INTERACTIVE = {"regenerate", "explain", "explain_extra", "answer_key", "applied_exam", "improve_proposal"}


def _wait_until(pred, timeout: float = 8.0, interval: float = 0.005) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return True
        time.sleep(interval)
    return pred()


def _record(kind: str, **overrides) -> dict:
    job = jobs_base._new_job_base(kind, resolved_engine="claude-cli", requested_engine="claude-cli", model=None)
    job["_label"] = f"label-{kind}"
    job.update(overrides)
    return job


def _status(job_id: str):
    with cs._JOBS_LOCK:
        job = cs._JOBS.get(job_id)
        return None if job is None else job.get("status")


class _Lab:
    """가짜 핸들러 + 이벤트 기록 + 잡 투입 도우미."""

    def __init__(self) -> None:
        self.calls: list = []
        self.events: list = []  # (event, job_id) 발생 순서
        self.gates: dict = {}  # job_id -> (entered, release)
        self.lock = threading.Lock()
        self.active = {"bulk": 0, "interactive": 0}
        self.max_active = {"bulk": 0, "interactive": 0}
        self.max_total = 0
        self.ids: list = []

    def block(self, job_id: str):
        entered, release = threading.Event(), threading.Event()
        self.gates[job_id] = (entered, release)
        return entered, release

    def handler(self, job_id, job):
        lane = job_runner.kind_lane(job["kind"])
        with self.lock:
            self.calls.append(job_id)
            self.active[lane] += 1
            self.max_active[lane] = max(self.max_active[lane], self.active[lane])
            self.max_total = max(self.max_total, sum(self.active.values()))
        try:
            gate = self.gates.get(job_id)
            if gate is not None:
                gate[0].set()
                assert gate[1].wait(10)
            return {"ok": 1}
        finally:
            with self.lock:
                self.active[lane] -= 1

    def on_event(self, event, snap):
        self.events.append((event, snap["job_id"]))

    def submit(self, kind: str, *, wake=None, block: bool = False, **overrides) -> str:
        jid = f"zz_{kind}_{uuid.uuid4().hex[:8]}"
        self.ids.append(jid)
        if block:  # 투입 전에 게이트를 등록해야 워커가 먼저 집어도 핸들러 안에서 대기한다
            self.block(jid)
        job_runner.submit(jid, _record(kind, **overrides), wake=wake or cs._ensure_worker)
        time.sleep(0.003)  # created_at 단조 증가 보장(등록순 단언용)
        return jid


@pytest.fixture
def lab(monkeypatch, simulate_process_death):
    lab = _Lab()
    for kind, name in KIND_HANDLERS.items():
        monkeypatch.setattr(importlib.import_module(f"services.jobs.{kind}") if kind in ("convert", "fetch", "regenerate", "explain", "explain_extra") else cs, name, lab.handler)
    cs.resume_queue()
    simulate_process_death()
    job_runner.on_event(lab.on_event)
    yield lab
    for _entered, release in lab.gates.values():
        release.set()
    _wait_until(
        lambda: job_runner.CURRENT_JOB_ID is None
        and job_runner.ICURRENT_JOB_ID is None
        and job_runner.QUEUE.empty()
        and job_runner.IQUEUE.empty(),
        timeout=5,
    )
    job_runner._SUBSCRIBERS.remove(lab.on_event)
    simulate_process_death()
    cs.resume_queue()


# ===========================================================================
# 레인 표 · 분배
# ===========================================================================
def test_lane_table_matches_design_and_queue_reexport_is_the_bulk_queue():
    for kind in BULK:
        assert job_runner.kind_lane(kind) == "bulk"
    for kind in INTERACTIVE:
        assert job_runner.kind_lane(kind) == "interactive"
    assert cs._QUEUE is job_runner.QUEUE and job_runner.QUEUE is not job_runner.IQUEUE  # `_QUEUE` = bulk 큐


def test_submit_and_requeue_route_jobs_to_their_lane_queue(lab, monkeypatch):
    bq, iq = queue.Queue(), queue.Queue()
    monkeypatch.setattr(job_runner, "QUEUE", bq)
    monkeypatch.setattr(job_runner, "IQUEUE", iq)
    noop = lambda: None  # noqa: E731
    b1 = lab.submit("convert", wake=noop)
    i1 = lab.submit("regenerate", wake=noop)
    b2 = lab.submit("fetch", wake=noop)
    i2 = lab.submit("explain_extra", wake=noop)
    assert list(bq.queue) == [b1, b2] and list(iq.queue) == [i1, i2]
    # 재투입(PR-C) — 레인별 분배 · 같은 레인 안의 순서는 인자 순서
    r = [f"zz_rq_{n}" for n in range(4)]
    kinds = ["explain", "convert", "applied_exam", "split_analyze"]
    with cs._JOBS_LOCK:
        for jid, kind in zip(r, kinds):
            cs._JOBS[jid] = _record(kind)
    bq.queue.clear()
    iq.queue.clear()
    job_runner.requeue_existing(r, wake=noop)
    assert list(iq.queue) == [r[0], r[2]] and list(bq.queue) == [r[1], r[3]]


# ===========================================================================
# V-6 핵심 — 대량이 쌓여도 대화형은 바로 실행된다
# ===========================================================================
def test_interactive_job_starts_while_twenty_bulk_jobs_wait(lab):
    first = lab.submit("convert", block=True, _url="https://example.test/0")
    entered, release = lab.gates[first]
    assert entered.wait(5)  # 첫 bulk 잡이 핸들러 안에서 대기
    bulk_ids = [first] + [lab.submit("convert", _url=f"https://example.test/{n}") for n in range(1, 20)]
    regen = lab.submit("regenerate", document_id=1)

    assert _wait_until(lambda: _status(regen) == "done")  # 대화형은 bulk가 하나도 끝나기 전에 시작·완료
    assert ("started", regen) in lab.events
    assert not any(ev in ("done", "failed", "cancelled") and jid in bulk_ids for ev, jid in lab.events)
    assert lab.calls == [first, regen]  # 나머지 19개는 핸들러 호출 0
    items = {it["job_id"]: it for it in cs.list_jobs_overview()["items"]}
    assert items[first]["status"] == "running" and items[regen]["status"] == "done"
    assert [items[j]["status"] for j in bulk_ids[1:]] == ["queued"] * 19

    release.set()
    assert _wait_until(lambda: all(_status(j) == "done" for j in bulk_ids))
    assert lab.calls[2:] == bulk_ids[1:]  # bulk 레인 안은 등록순


def test_one_running_job_per_lane_at_most_two_overall(lab):
    ids = {}
    for name, kind in (("b1", "convert"), ("b2", "fetch"), ("i1", "explain"), ("i2", "regenerate")):
        ids[name] = lab.submit(kind, block=True, _url="https://example.test/x", document_id=1)
    assert lab.gates[ids["b1"]][0].wait(5) and lab.gates[ids["i1"]][0].wait(5)
    time.sleep(0.05)  # 둘째 잡들이 (잘못) 시작할 틈
    assert not lab.gates[ids["b2"]][0].is_set() and not lab.gates[ids["i2"]][0].is_set()
    items = {it["job_id"]: it for it in cs.list_jobs_overview()["items"]}
    assert [items[ids[n]]["status"] for n in ("b1", "b2", "i1", "i2")] == ["running", "queued", "running", "queued"]
    for name in ("b1", "i1"):
        lab.gates[ids[name]][1].set()
    assert lab.gates[ids["b2"]][0].wait(5) and lab.gates[ids["i2"]][0].wait(5)
    for name in ("b2", "i2"):
        lab.gates[ids[name]][1].set()
    assert _wait_until(lambda: all(_status(j) == "done" for j in ids.values()))
    assert lab.max_active == {"bulk": 1, "interactive": 1}  # 레인당 동시 1
    assert lab.max_total == 2  # 전체 최대 2(두 레인이 실제로 겹쳤다)


def test_pause_holds_the_next_job_of_both_lanes_and_resume_releases_them(lab):
    cs.pause_queue()
    b = lab.submit("convert", _url="https://example.test/x")
    i = lab.submit("regenerate", document_id=1)
    time.sleep(0.15)
    assert lab.calls == []  # 두 레인 모두 다음 잡 시작 보류
    items = {it["job_id"]: it for it in cs.list_jobs_overview()["items"]}
    assert items[b]["status"] == "queued" and items[i]["status"] == "queued"
    assert cs.list_jobs_overview()["queue"] == {"paused": True, "concurrency": 1}
    cs.resume_queue()
    assert _wait_until(lambda: _status(b) == "done" and _status(i) == "done")
    assert sorted(lab.calls) == sorted([b, i])


def test_pause_does_not_stop_already_running_jobs_in_either_lane(lab):
    b = lab.submit("convert", block=True, _url="https://example.test/x")
    i = lab.submit("regenerate", block=True, document_id=1)
    eb, rb = lab.gates[b]
    ei, ri = lab.gates[i]
    assert eb.wait(5) and ei.wait(5)
    cs.pause_queue()
    rb.set()
    ri.set()
    assert _wait_until(lambda: _status(b) == "done" and _status(i) == "done")  # 실행 중인 작업은 끝까지


def test_cancel_each_of_two_running_jobs_independently(lab):
    b = lab.submit("convert", block=True, _url="https://example.test/x")
    i = lab.submit("explain", block=True, document_id=1)
    eb, rb = lab.gates[b]
    ei, ri = lab.gates[i]
    assert eb.wait(5) and ei.wait(5)
    assert cs.cancel_job(b)["status"] == "cancelled"  # 어느 레인에서든 "실행 중"으로 판정 → 프로세스 경로
    assert _status(b) == "cancelled" and _status(i) == "running"  # 다른 레인의 실행 중 잡은 영향 없음
    assert cs.cancel_job(i)["status"] == "cancelled"
    rb.set()
    ri.set()
    assert _wait_until(lambda: job_runner.CURRENT_JOB_ID is None and job_runner.ICURRENT_JOB_ID is None)
    assert _status(b) == "cancelled" and _status(i) == "cancelled"  # 늦게 끝난 결과가 되돌리지 않는다
    # 두 레인 모두 다시 쓸 수 있다
    b2, i2 = lab.submit("convert", _url="https://example.test/y"), lab.submit("regenerate", document_id=1)
    assert _wait_until(lambda: _status(b2) == "done" and _status(i2) == "done")


def test_cancelling_a_waiting_job_in_either_lane_removes_it_without_calling_its_handler(lab):
    b0 = lab.submit("convert", block=True, _url="https://example.test/0")
    i0 = lab.submit("explain", block=True, document_id=1)
    eb, rb = lab.gates[b0]
    ei, ri = lab.gates[i0]
    assert eb.wait(5) and ei.wait(5)
    b1 = lab.submit("fetch", _url="https://example.test/1")
    i1 = lab.submit("regenerate", document_id=2)
    cs.cancel_job(b1)
    cs.cancel_job(i1)
    rb.set()
    ri.set()
    assert _wait_until(lambda: job_runner.CURRENT_JOB_ID is None and job_runner.ICURRENT_JOB_ID is None)
    time.sleep(0.05)
    assert b1 not in lab.calls and i1 not in lab.calls


# ===========================================================================
# 목록 — 순서 · `lane`
# ===========================================================================
def test_list_order_running_by_start_then_queued_by_registration_then_terminal_latest_first(lab):
    done_old = lab.submit("explain", document_id=1)
    assert _wait_until(lambda: _status(done_old) == "done")
    time.sleep(0.01)
    done_new = lab.submit("convert", _url="https://example.test/n")
    assert _wait_until(lambda: _status(done_new) == "done")
    a = lab.submit("convert", block=True, _url="https://example.test/a")  # bulk 실행 중
    assert lab.gates[a][0].wait(5)
    b = lab.submit("regenerate", block=True, document_id=1)  # interactive 실행 중
    assert lab.gates[b][0].wait(5)
    c = lab.submit("convert", _url="https://example.test/c")
    d = lab.submit("explain", document_id=2)
    e = lab.submit("fetch", _url="https://example.test/e")

    overview = cs.list_jobs_overview()
    ids = [it["job_id"] for it in overview["items"]]
    assert ids == [a, b, c, d, e, done_new, done_old]  # 실행 중(시작순) → 대기(전 레인 통산 등록순) → 종료(최신순)
    assert all("lane" not in it for it in overview["items"])  # 서비스 dict의 키 집합은 그대로(`lane`은 응답 스키마에서 파생)
    assert overview["queue"]["concurrency"] == 1  # 의미 = 레인당

    body = TestClient(main.app).get("/api/llm/jobs").json()
    by_id = {it["job_id"]: it for it in body["items"]}
    assert [it["job_id"] for it in body["items"]] == ids
    for jid, lane in ((a, "bulk"), (b, "interactive"), (c, "bulk"), (d, "interactive"), (e, "bulk"),
                      (done_new, "bulk"), (done_old, "interactive")):
        assert by_id[jid]["lane"] == lane
    assert body["queue"] == {"paused": False, "concurrency": 1}


def test_set_current_job_id_still_marks_a_job_as_running_for_the_list(lab):
    jid = "zz_manual_cur"
    with cs._JOBS_LOCK:
        cs._JOBS[jid] = _record("explain", document_id=1)
    cs._CURRENT_JOB_ID = jid  # V-R4 패치 지점(대입 11곳 호환)
    try:
        item = next(it for it in cs.list_jobs_overview()["items"] if it["job_id"] == jid)
        assert item["status"] == "running"
    finally:
        cs._CURRENT_JOB_ID = None


# ===========================================================================
# 사망 감지 — 레인별
# ===========================================================================
class _WorkerKill(BaseException):
    """`Exception`이 아닌 예외 — 워커 스레드를 죽인다."""


def test_interactive_worker_death_does_not_block_the_bulk_lane_and_is_recovered_per_lane(lab, monkeypatch):
    caught: list = []
    monkeypatch.setattr(threading, "excepthook", lambda args: caught.append(args.exc_type))
    warm_b, warm_i = lab.submit("convert", _url="https://example.test/w"), lab.submit("explain", document_id=1)
    assert _wait_until(lambda: _status(warm_b) == "done" and _status(warm_i) == "done")
    bulk_thread = job_runner._WORKER_THREAD

    def die(job_id, job):
        raise _WorkerKill()

    monkeypatch.setattr(regenerate_job, "_do_regenerate", die)
    dying = lab.submit("regenerate", document_id=1)
    assert _wait_until(lambda: job_runner._IWORKER_THREAD is not None and not job_runner._IWORKER_THREAD.is_alive())
    assert caught == [_WorkerKill]
    # bulk 레인은 영향 없음 — 깨우기(재기동) 없이도 계속 처리한다
    other = lab.submit("convert", wake=lambda: None, _url="https://example.test/o")
    assert _wait_until(lambda: _status(other) == "done")
    assert job_runner._WORKER_THREAD is bulk_thread and bulk_thread.is_alive()
    assert job_runner.CURRENT_JOB_ID is None
    # 사망 감지는 레인별 — 조회만으로 interactive 워커가 재기동되고 죽은 잡은 error로 확정(재실행 0)
    cs.list_jobs_overview()
    assert job_runner._IWORKER_THREAD.is_alive() and job_runner._WORKER_THREAD is bulk_thread
    assert _status(dying) == "error" and cs._JOBS[dying]["_error_info"]["kind"] == "other"
    assert job_runner.ICURRENT_JOB_ID is None
    monkeypatch.setattr(regenerate_job, "_do_regenerate", lab.handler)
    nxt = lab.submit("regenerate", document_id=1)
    assert _wait_until(lambda: _status(nxt) == "done")


def test_bulk_worker_death_does_not_block_the_interactive_lane(lab, monkeypatch):
    monkeypatch.setattr(threading, "excepthook", lambda args: None)
    warm = lab.submit("convert", _url="https://example.test/w")
    assert _wait_until(lambda: _status(warm) == "done")
    inter_thread = job_runner._IWORKER_THREAD

    def die(job_id, job):
        raise _WorkerKill()

    monkeypatch.setattr(convert_job, "_do_convert", die)
    dying = lab.submit("convert", _url="https://example.test/d")
    assert _wait_until(lambda: job_runner._WORKER_THREAD is not None and not job_runner._WORKER_THREAD.is_alive())
    other = lab.submit("regenerate", wake=lambda: None, document_id=1)
    assert _wait_until(lambda: _status(other) == "done")
    assert job_runner._IWORKER_THREAD is inter_thread and inter_thread.is_alive()
    cs.list_jobs_overview()  # bulk 재기동 + 죽은 잡 확정
    assert job_runner._WORKER_THREAD.is_alive() and _status(dying) == "error"
