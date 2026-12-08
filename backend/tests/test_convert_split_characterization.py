"""stage-71 V-0(PR-A) — `convert_service` 분할(V3-07) 특성 고정 테스트.

운영 코드 0줄 · **현행 코드(`convert_service.py`가 그대로 있는 상태)에서 전건 통과**해야 한다. 이후 PR-B~G가 심볼을
옮겨 갈 때 이 파일은 **T1~T3(모듈 접두·이름 치환)만** 받는다 — 그래서 `convert_service` 참조는 아래 **별칭 블록 한 곳**에만
둔다(이동할 때 이 블록의 별칭만 새 정의 모듈로 바꾼다). 단언은 곧 사라질 V-R4 이음매(`cs._JOBS` 등)가 아니라 공개 동작
(잡 레코드 키·응답 dict·예외 메시지)과 `job_runner` 정본 이름에 건다.

고정하는 것(지시서 §3 V-0):
  ⓘ 핸들러 등록표 10 kind × 레인 × 재투입 가능 여부 (+ 주입 2종이 살아 있음)
  ⓙ 이벤트 구독자 등록 순서 — **새 인터프리터**에서 진입 모듈만 import해 `improve_service`(수집) → `import_run_service`(반입 건 훅)
  ⓚ 직접 테스트가 0이던 `start_*`/`get_*`/`delete_*` — 입력 → 잡 레코드 키·응답 dict 모양, `rebuild_job_record`
  ⓛ `job_label`·`set_job_run_label`
  ⓜ URL 다운로드 가드(SSRF·크기·리다이렉트·content-type) — **기존 테스트 0이라 이 파일이 신규 고정**(네트워크 0 — 가짜 opener)
     + `normalize_category_path_lenient`(직접 테스트 0)

갈음(기존 테스트가 이미 고정 — §7.2 표): 레인표 = `test_job_lanes.py::test_lane_table_matches_design_…` · 재투입 표 =
`test_job_recovery.py::test_requeue_table_queued_rows` · 판별 = `test_doc_format_detect.py` · 출력 파싱 = `test_convert_directives.py`·
`test_llm_dispatch.py` · `apply_*` = `test_explanation_extra.py`·`test_answer_key_explain.py` · 기동 청소 = `test_job_recovery.py`.

실 LLM·네트워크·서버 구동 0(스레드를 돌리지 않는다 — `job_runner.ensure_worker`를 무력화하고 레인 큐를 새 객체로 갈아 끼운 채 레코드만 본다).
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
from email.message import Message
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import models
from database import Base
from exceptions import NotFoundError, ValidationAppError
from services import job_runner, net_safety, split_service
from services import llm_engine_service as engine_svc

# ---------------------------------------------------------------------------
# 별칭 블록 — 이 파일의 **유일한** `convert_service` 참조(PR-B~G는 여기만 바꾼다 · T1~T3)
# ---------------------------------------------------------------------------
from services import convert_service as _cs  # noqa: E402

from services import category_path, fetch_source, format_detect, llm_output, storage_paths  # noqa: E402,F401  PR-B 잎 모듈
from services.jobs import _base as jobs_base  # noqa: E402  PR-D `services/jobs/_base`(`_new_job_base`·`rebuild_job_record`)
labels = job_runner  # PR-D `job_label`·`set_job_run_label` → `job_runner`
from services.jobs import convert as convert_job  # noqa: E402  PR-E
from services.jobs import explain as explain_job  # noqa: E402
from services.jobs import explain_extra as explain_extra_job  # noqa: E402
from services.jobs import fetch as fetch_job  # noqa: E402
from services.jobs import regenerate as regenerate_job  # noqa: E402
from services.jobs import answer_key as answer_key_job  # noqa: E402  PR-F
from services.jobs import applied_exam as applied_exam_job  # noqa: E402
from services.jobs import improve_proposal as improve_proposal_job  # noqa: E402
from services.jobs import improve_regression as improve_regression_job  # noqa: E402
from services.jobs import split_analyze as split_analyze_job  # noqa: E402
_ENTRY_MODULE = "services.jobs"  # 10 kind 배선을 일으키는 진입 모듈(PR-F 뒤 convert_service 의존 0)

BACKEND_DIR = Path(__file__).resolve().parent.parent

KINDS = (
    "convert",
    "fetch",
    "regenerate",
    "answer_key",
    "applied_exam",
    "improve_proposal",
    "improve_regression",
    "split_analyze",
    "explain_extra",
    "explain",
)


# ===========================================================================
# ⓘ 핸들러 등록표 — 10 kind × 레인 × 재투입 가능 여부 (`register_handler` 10줄이 유일한 정본)
# ===========================================================================
REGISTRATION = {
    # kind: (lane, requeue)
    "convert": ("bulk", True),
    "fetch": ("bulk", True),
    "regenerate": ("interactive", True),
    "answer_key": ("interactive", False),
    "applied_exam": ("interactive", False),
    "improve_proposal": ("interactive", False),
    "improve_regression": ("bulk", False),
    "split_analyze": ("bulk", True),
    "explain_extra": ("interactive", True),
    "explain": ("interactive", True),
}


def test_registration_table_covers_exactly_the_ten_kinds():
    assert set(REGISTRATION) == set(KINDS)
    assert set(KINDS) <= set(job_runner._HANDLERS)


@pytest.mark.parametrize("kind", KINDS)
def test_registration_lane_and_requeue_per_kind(kind):
    lane, requeue = REGISTRATION[kind]
    assert job_runner.kind_lane(kind) == lane
    assert job_runner.kind_requeueable(kind) is requeue


def test_failure_classifier_and_cleanup_are_injected_into_job_runner():
    """`configure(cleanup=…, classify_failure=…)` 주입 2종은 정식 경계로 남는다 — 기본값(no-op·기본 분류)이 아니어야 한다."""
    assert job_runner._CLEANUP is not job_runner._noop
    assert job_runner._CLASSIFY_FAILURE is not job_runner._default_classify_failure


# ===========================================================================
# ⓙ 이벤트 구독자 등록 순서 — 새 인터프리터에서 진입 모듈만 import한다(다른 테스트가 먼저 import한 순서에 오염되지 않게)
# ===========================================================================
def test_event_subscribers_register_improve_collect_before_import_run_hook():
    code = (
        "import sys; sys.path.insert(0, {backend!r}); import {entry}; "
        "from services import job_runner; "
        "print('|'.join(f.__module__ + '.' + f.__name__ for f in job_runner._SUBSCRIBERS))"
    ).format(backend=str(BACKEND_DIR), entry=_ENTRY_MODULE)
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(BACKEND_DIR),
        capture_output=True,
        text=True,
        timeout=120,
        env={**os.environ, "STUDY_HUB_ALLOWED_HOSTS": "testserver"},
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    order = proc.stdout.strip().splitlines()[-1].split("|")
    collect = "services.improve_service._on_job_event"
    hook = "services.import_run_service._on_job_event"
    assert collect in order and hook in order
    assert order.index(collect) < order.index(hook)  # `failed` 이벤트: 수집이 반입 건 훅보다 먼저


# ===========================================================================
# 공용 도우미
# ===========================================================================
BASE_KEYS = frozenset(
    {
        "kind", "status", "created_at", "document_id", "result", "error", "_timeout", "_tmp_path", "_url",
        "_source_filename", "_engine", "_engine_requested", "_fallback_used", "_model", "_input_size", "_started_at",
        "_last_activity_at", "_phase", "_phase_detail", "_usage", "_error_info", "_category_path", "_notes",
        "_extra_tmp_paths", "_cli_recoded_path", "_label", "_cancel_requested", "_proc", "_api_stream", "_dequeued_at",
        "_finished_at", "_run_id", "_run_label",
    }
)
PROGRESS_KEYS = {"phase", "detail", "elapsed_ms", "last_activity_at", "usage", "eta_ms"}


def _record(kind: str, **overrides) -> dict:
    job = jobs_base._new_job_base(kind, resolved_engine="claude-cli", requested_engine="claude-cli", model=None)
    job.update(overrides)
    return job


def _register(job_id: str, job: dict) -> None:
    with job_runner.JOBS_LOCK:
        job_runner.JOBS[job_id] = job


@pytest.fixture()
def clean_registry():
    job_runner.reset_registry()
    yield
    job_runner.reset_registry()


@pytest.fixture()
def mem_db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_new_job_base_key_set_is_pinned():
    """잡 레코드 기본 키 33개 — 키 추가·개명·삭제는 이 stage의 일이 아니다(§4 "잡 레코드 모양 변경" 금지)."""
    job = jobs_base._new_job_base("x", resolved_engine="claude-cli", requested_engine="auto", model="m")
    assert set(job) == BASE_KEYS
    assert job["status"] == "running" and job["_timeout"] == 600 and job["_phase"] == "preparing"
    assert job["_engine"] == "claude-cli" and job["_engine_requested"] == "auto" and job["_model"] == "m"
    assert job["_notes"] == [] and job["_extra_tmp_paths"] == [] and job["_cancel_requested"] is False


# ===========================================================================
# ⓚ start_* — 입력 → 잡 레코드 키·값 · 레인 큐 투입 (대기열 일시정지 + 워커 무력화 — 스레드 0)
# ===========================================================================
@pytest.fixture()
def isolated_queues(monkeypatch):
    """레인 큐를 새 객체로 갈아 끼우고(이미 떠 있는 워커는 옛 큐에서 대기 — `test_job_lanes.py` 관례) 워커 기동을 무력화한다.
    값 = `(bulk 큐, interactive 큐)` — 투입된 id는 여기서만 본다."""
    import queue

    bulk_q, inter_q = queue.Queue(), queue.Queue()
    monkeypatch.setattr(engine_svc, "is_engine_available", lambda eid: True)
    monkeypatch.setattr(job_runner, "ensure_worker", lambda: None)  # `submit`이 호출 시점 전역을 읽는다
    monkeypatch.setattr(job_runner, "QUEUE", bulk_q)
    monkeypatch.setattr(job_runner, "IQUEUE", inter_q)
    job_runner.reset_registry()
    yield bulk_q, inter_q
    job_runner.reset_registry()


def _doc(db, doc_no: str, **extra):
    doc = models.Document(doc_no=doc_no, type="question", title="제목", content="내용")
    for key, value in extra.items():
        setattr(doc, key, value)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def _register_split_state(split_id: str) -> None:
    with split_service._STATE_LOCK:
        split_service._STATE[split_id] = {
            "split_id": split_id,
            "created_at": dt.datetime.now().isoformat(),
            "source_filename": "huge.txt",
            "source_hash12": "0" * 12,
            "source_chars": 300_000,
            "confidence": "uncertain",
            "chunks": [],
            "heuristic_chunks": [],
            "status": "ready",
            "analyze_job_id": None,
            "analyze_estimate": {"approx_input_tokens": 100, "assumed": False},
            "duplicate_of": None,
            "head_sample": "",
            "tail_sample": "",
            "tail_start": 0,
            "allowed_ranges": [],
            "boundary_excerpts": [],
            "_mem_since": dt.datetime.now(),
        }


E = {"engine": "claude-cli", "model": "opus"}

# name: (kind, id 접두, 기본 키 밖의 추가 키, 라벨, starter(db, ctx))
STARTERS = {
    "convert": (
        "convert", "cvt_", {"_skip_source_save", "_split_chunk_ids", "_split_chunk_index", "_split_id"},
        "『a.txt』 변환",
        lambda db, c: convert_job.start_convert_job(db=db, upload_filename="a.txt", upload_bytes=b"hello", **E),
    ),
    "convert_from_url": (
        "convert", "cvt_", set(), "『https://example.com/a.pdf』 변환",
        lambda db, c: convert_job.start_convert_job_from_url(db=db, url="https://example.com/a.pdf", **E),
    ),
    "fetch": (
        "fetch", "ftc_", {"_adapter_id", "_cert_ref", "_exam_key_override", "_exam_ref", "_fetch_source_url"},
        "『x y』 사이트 반입",
        lambda db, c: fetch_job.start_fetch_job(db=db, adapter_id="qnet", cert_ref="x", exam_ref="y", **E),
    ),
    "regenerate": (
        "regenerate", "rgn_", {"_prompt"}, "『q1 제목』 재생성",
        lambda db, c: regenerate_job.start_regenerate_job(db, c["d1"].id, "사유", **E),
    ),
    "answer_key": (
        "answer_key", "ak_", {"_key_id"}, "『a.txt』 답지 가공",
        lambda db, c: answer_key_job.start_answer_key_job(db, source_filename="a.txt", source_bytes=b"hello", **E),
    ),
    "explain": (
        "explain", "exp_", {"_prompt"}, "『q2 제목』 풀이 생성",
        lambda db, c: explain_job.start_explain_job(db, c["d2"].id, **E),
    ),
    "explain_extra": (
        "explain_extra", "exx_", {"_overwrite", "_prompt"}, "『q3 제목』 추가 해설",
        lambda db, c: explain_extra_job.start_explain_extra_job(db, c["d3"].id, **E),
    ),
    "applied_exam": (
        "applied_exam", "apx_", {"_basis_docs", "_mode", "_prompt", "_requested_count", "_scope_label", "gen_id"},
        "AI 응용 문항 생성 — s (1문항)",
        lambda db, c: applied_exam_job.start_applied_exam_job(
            db=db, gen_id="g1", scope_label="s", requested_count=1, basis_docs=[], **E
        ),
    ),
    "improve_proposal": (
        "improve_proposal", "ipp_", {"_case_ids", "_prompt", "gen_id"}, "반입 개선 제안 생성 — 사례 0건",
        lambda db, c: improve_proposal_job.start_improve_proposal_job(db=db, gen_id="g1", prompt="p", case_ids=[], **E),
    ),
    "improve_regression": (
        "improve_regression", "irg_", {"_case_ids", "_reg_id"}, "반입 개선 회귀 재검증 — 사례 0건",
        lambda db, c: improve_regression_job.start_improve_regression_job(db=db, reg_id="r1", case_ids=[], **E),
    ),
    "split_analyze": (
        "split_analyze", "spa_", {"_prompt", "_split_id"}, "『huge.txt』 분할 정밀 분석",
        lambda db, c: split_analyze_job.start_split_analyze_job(db, split_id="spl_char_test", **E),
    ),
}


@pytest.fixture()
def starter_ctx(mem_db, isolated_queues):
    ctx = {
        "d1": _doc(mem_db, "q1"),
        "d2": _doc(mem_db, "q2"),
        "d3": _doc(mem_db, "q3", explanation="해설"),
    }
    _register_split_state("spl_char_test")
    try:
        yield ctx
    finally:
        split_service._STATE.pop("spl_char_test", None)


@pytest.mark.parametrize("name", list(STARTERS))
def test_start_function_builds_record_with_pinned_keys_and_enters_its_lane_queue(
    name, mem_db, starter_ctx, isolated_queues
):
    kind, prefix, extra_keys, label, starter = STARTERS[name]
    job_id = starter(mem_db, starter_ctx)

    assert isinstance(job_id, str) and job_id.startswith(prefix)
    rec = job_runner.JOBS[job_id]
    assert rec["kind"] == kind
    assert BASE_KEYS <= set(rec)
    assert set(rec) - BASE_KEYS == extra_keys  # 키 추가·개명·삭제 없음
    assert rec["status"] == "running"  # 내부 literal(대기·실행 공용)
    assert rec["_label"] == label
    assert rec["_timeout"] == 600 and rec["_engine"] == "claude-cli" and rec["_engine_requested"] == "claude-cli"
    assert rec["_model"] == "opus" and rec["_fallback_used"] is False

    # 레인 분배는 `submit`이 한다 — 해당 레인 큐에만 들어간다
    lane = REGISTRATION[kind][0]
    bulk_q, inter_q = isolated_queues
    assert (job_id in list(bulk_q.queue)) is (lane == "bulk")
    assert (job_id in list(inter_q.queue)) is (lane == "interactive")


def test_start_convert_writes_tmp_file_under_convert_tmp_and_records_source(mem_db, starter_ctx):
    job_id = STARTERS["convert"][4](mem_db, starter_ctx)
    rec = job_runner.JOBS[job_id]
    tmp = Path(rec["_tmp_path"])
    assert tmp.parent == storage_paths.CONVERT_TMP_DIR and tmp.name == f"{job_id}_a.txt"
    assert tmp.read_bytes() == b"hello"
    assert rec["_source_filename"] == "a.txt" and rec["_input_size"] == 5
    assert rec["_skip_source_save"] is False and rec["_split_id"] is None


def test_start_convert_from_url_starts_in_downloading_phase(mem_db, starter_ctx):
    job_id = STARTERS["convert_from_url"][4](mem_db, starter_ctx)
    rec = job_runner.JOBS[job_id]
    assert rec["_url"] == "https://example.com/a.pdf" and rec["_tmp_path"] is None
    assert rec["_phase"] == "downloading" and rec["_phase_detail"] == "https://example.com/a.pdf"


def test_start_answer_key_writes_tmp_file_and_start_fetch_keeps_exam_ref_as_post_key(mem_db, starter_ctx):
    ak = job_runner.JOBS[STARTERS["answer_key"][4](mem_db, starter_ctx)]
    assert Path(ak["_tmp_path"]).read_bytes() == b"hello" and ak["_key_id"] is None and ak["_input_size"] == 5
    ftc = job_runner.JOBS[STARTERS["fetch"][4](mem_db, starter_ctx)]
    assert (ftc["_adapter_id"], ftc["_cert_ref"], ftc["_exam_ref"]) == ("qnet", "x", "y")
    assert ftc["_phase"] == "fetching" and ftc["_tmp_path"] is None


def test_start_split_analyze_links_job_to_split_state(mem_db, starter_ctx):
    job_id = STARTERS["split_analyze"][4](mem_db, starter_ctx)
    rec = job_runner.JOBS[job_id]
    assert rec["_split_id"] == "spl_char_test" and isinstance(rec["_prompt"], str) and rec["_prompt"]
    assert rec["_input_size"] == len(rec["_prompt"].encode("utf-8"))
    assert split_service._STATE["spl_char_test"]["analyze_job_id"] == job_id  # GET 상태 조회의 잡 참조


def test_start_functions_reject_unselectable_engine_before_creating_any_record(mem_db, isolated_queues, monkeypatch):
    monkeypatch.setattr(engine_svc, "is_engine_available", lambda eid: False)
    with pytest.raises(Exception) as excinfo:
        convert_job.start_convert_job(db=mem_db, upload_filename="a.txt", upload_bytes=b"x", engine="claude-cli")
    assert getattr(excinfo.value, "status_code", None) in (409, 422)
    assert job_runner.JOBS == {}  # 엔진 검증이 레코드 생성 앞에 있다


# ===========================================================================
# ⓚ get_* — 응답 dict 모양 (직접 테스트 0이던 6종 + 이미 일부 덮인 4종을 한 표로)
# ===========================================================================
# id: (kind, 레코드 덮어쓰기, 결과, 호출(jid), 기대(상태 done) — job_id·progress 제외, 범위 어긋남 호출(jid) 또는 None)
GETTERS = {
    "convert": (
        "convert", {"_notes": ["n1"]}, {"result_preview_id": "pv_1"},
        lambda jid: convert_job.get_convert_job(jid),
        {"result_preview_id": "pv_1", "notes": ["n1"]},
        None,
    ),
    "regenerate": (
        "regenerate", {"document_id": 5}, {"draft": {"title": "t"}},
        lambda jid: regenerate_job.get_regenerate_job(5, jid),
        {"draft": {"title": "t"}},
        lambda jid: regenerate_job.get_regenerate_job(6, jid),
    ),
    "answer_key": (
        "answer_key", {}, {"items": [{"no": 1}]},
        lambda jid: answer_key_job.get_answer_key_job(jid),
        {"items": [{"no": 1}]},
        None,
    ),
    "explain": (
        "explain", {"document_id": 5}, {"draft": {"explanation": "x"}},
        lambda jid: explain_job.get_explain_job(5, jid),
        {"draft": {"explanation": "x"}, "explanation_source": "generated"},
        lambda jid: explain_job.get_explain_job(6, jid),
    ),
    "explain_extra": (
        "explain_extra", {"document_id": 5}, {"explanation_extra": "추가"},
        lambda jid: explain_extra_job.get_explain_extra_job(5, jid),
        {"explanation_extra": "추가"},
        lambda jid: explain_extra_job.get_explain_extra_job(6, jid),
    ),
    "applied_exam": (
        "applied_exam", {"gen_id": "g1"}, {"saved": 1},
        lambda jid: applied_exam_job.get_applied_exam_job("g1", jid),
        {"result": {"saved": 1}},
        lambda jid: applied_exam_job.get_applied_exam_job("g2", jid),
    ),
    "improve_proposal": (
        "improve_proposal", {"gen_id": "g1"}, {"proposal_ids": ["p1"]},
        lambda jid: improve_proposal_job.get_improve_proposal_job("g1", jid),
        {"result": {"proposal_ids": ["p1"]}},
        lambda jid: improve_proposal_job.get_improve_proposal_job("g2", jid),
    ),
    "improve_regression": (
        "improve_regression", {"_reg_id": "r1"}, {"outcomes": []},
        lambda jid: improve_regression_job.get_improve_regression_job("r1", jid),
        {"result": {"outcomes": []}},
        lambda jid: improve_regression_job.get_improve_regression_job("r2", jid),
    ),
    "split_analyze": (
        "split_analyze", {}, {"chunks": 2},
        lambda jid: split_analyze_job.get_split_analyze_job(jid),
        {"result": {"chunks": 2}},
        None,
    ),
}


@pytest.mark.parametrize("name", list(GETTERS))
def test_get_function_response_shape_for_done_job(name, clean_registry):
    kind, overrides, result, call, expected, _bad_scope = GETTERS[name]
    job_id = f"zz_get_{name}"
    _register(job_id, _record(kind, status="done", result=result, **overrides))
    resp = call(job_id)
    progress = resp.pop("progress")
    assert set(progress) == PROGRESS_KEYS and progress["phase"] == "preparing" and progress["eta_ms"] is None
    # result 키 하나로 감싸는 kind와 풀어 쓰는 kind(convert·regenerate·answer_key·explain·explain_extra)를 한 표로 고정
    assert resp == {"job_id": job_id, "status": "done", "error": None, "error_info": None, **expected}


@pytest.mark.parametrize("name", list(GETTERS))
def test_get_function_carries_error_and_error_info_for_failed_job(name, clean_registry):
    kind, overrides, _result, call, _expected, _bad = GETTERS[name]
    job_id = f"zz_geterr_{name}"
    _register(job_id, _record(kind, status="error", error="E", _error_info={"kind": "other"}, **overrides))
    resp = call(job_id)
    assert resp["status"] == "error" and resp["error"] == "E" and resp["error_info"] == {"kind": "other"}
    assert set(resp["progress"]) == PROGRESS_KEYS


@pytest.mark.parametrize("name", list(GETTERS))
def test_get_function_missing_job_is_404_with_job_id_detail(name, clean_registry):
    _kind, _o, _r, call, _e, _b = GETTERS[name]
    with pytest.raises(NotFoundError) as excinfo:
        call("zz_no_such_job")
    assert excinfo.value.status_code == 404 and excinfo.value.detail == {"job_id": "zz_no_such_job"}


@pytest.mark.parametrize("name", [n for n, spec in GETTERS.items() if spec[5] is not None])
def test_get_function_scope_mismatch_is_404(name, clean_registry):
    kind, overrides, result, _call, _expected, bad_scope = GETTERS[name]
    job_id = f"zz_scope_{name}"
    _register(job_id, _record(kind, status="done", result=result, **overrides))
    with pytest.raises(NotFoundError):
        bad_scope(job_id)  # 문서/gen/reg 범위가 다르면 없는 잡과 같다


def test_get_convert_job_accepts_fetch_kind_and_rejects_other_kinds(clean_registry):
    _register("zz_fetch", _record("fetch", status="done", result={"result_preview_id": "pv_f"}))
    assert convert_job.get_convert_job("zz_fetch")["result_preview_id"] == "pv_f"  # 사이트 반입도 같은 규격
    _register("zz_expl", _record("explain", document_id=1))
    with pytest.raises(NotFoundError):
        convert_job.get_convert_job("zz_expl")


def test_get_explain_job_without_draft_has_no_explanation_source_and_extra_hidden_until_done(clean_registry):
    _register("zz_e1", _record("explain", document_id=5))
    assert explain_job.get_explain_job(5, "zz_e1")["explanation_source"] is None
    _register("zz_x1", _record("explain_extra", document_id=5, result={"explanation_extra": "추가"}))
    assert explain_extra_job.get_explain_extra_job(5, "zz_x1")["explanation_extra"] is None  # running = 숨김


def test_delete_explanation_extra_is_idempotent_and_clears_only_the_extra_column(mem_db):
    doc = _doc(mem_db, "qx", explanation="해설", explanation_extra="추가 해설")
    assert explain_extra_job.delete_explanation_extra(mem_db, doc.id) is None
    mem_db.refresh(doc)
    assert doc.explanation_extra is None and doc.explanation == "해설" and doc.is_active == 1
    assert explain_extra_job.delete_explanation_extra(mem_db, doc.id) is None  # 두 번째 = 무동작
    with pytest.raises(NotFoundError):
        explain_extra_job.delete_explanation_extra(mem_db, 999999)


# ===========================================================================
# ⓚ rebuild_job_record — `jobs` 행 → 잡 레코드(레코드 키 추가 = `_interrupted` 1개뿐)
# ===========================================================================
def _row(status: str, **kw) -> dict:
    now = dt.datetime(2026, 12, 9, 10, 0, 0)
    row = {
        "kind": "explain",
        "status": status,
        "created_at": now,
        "started_at": None,
        "finished_at": None,
        "run_id": 7,
        "payload_json": json.dumps({"_engine": "claude-api", "_model": "opus", "document_id": 5, "_label": "L"}),
        "result_json": None,
        "error_json": None,
    }
    row.update(kw)
    return row


def test_rebuild_job_record_queued_row_is_a_waiting_record_with_base_keys():
    rec = jobs_base.rebuild_job_record(_row("queued"))
    assert set(rec) == BASE_KEYS  # 키 추가·개명 0
    assert rec["status"] == "running"  # 내부 literal(대기·실행 공용)
    assert rec["kind"] == "explain" and rec["_run_id"] == 7 and rec["document_id"] == 5 and rec["_label"] == "L"
    assert rec["_engine"] == "claude-api" and rec["_engine_requested"] == "claude-api" and rec["_model"] == "opus"
    assert rec["created_at"] == dt.datetime(2026, 12, 9, 10, 0, 0)


def test_rebuild_job_record_terminal_rows_and_interrupted_marker():
    start, end = dt.datetime(2026, 12, 9, 10, 1, 0), dt.datetime(2026, 12, 9, 10, 2, 0)
    done = jobs_base.rebuild_job_record(
        _row("done", started_at=start, finished_at=end, result_json=json.dumps({"draft": {"explanation": "x"}}))
    )
    assert done["status"] == "done" and done["result"] == {"draft": {"explanation": "x"}}
    assert done["_started_at"] == start and done["_finished_at"] == end and "_interrupted" not in done

    cancelled = jobs_base.rebuild_job_record(_row("cancelled", started_at=start, finished_at=end))
    assert cancelled["status"] == "cancelled"

    err_json = json.dumps({"error": "msg", "error_info": {"kind": "other"}})
    err = jobs_base.rebuild_job_record(_row("error", started_at=start, finished_at=end, error_json=err_json))
    assert err["status"] == "error" and err["error"] == "msg" and err["_error_info"] == {"kind": "other"}

    interrupted = jobs_base.rebuild_job_record(_row("interrupted", started_at=start, finished_at=end, error_json=err_json))
    assert interrupted["status"] == "error" and interrupted["_interrupted"] is True
    assert set(interrupted) - BASE_KEYS == {"_interrupted"}


def test_rebuild_job_record_tolerates_broken_json_columns():
    rec = jobs_base.rebuild_job_record(_row("done", payload_json="{not json", result_json="[]"))
    assert rec["status"] == "done" and rec["result"] == []
    assert rec["_engine"] is None and set(rec) == BASE_KEYS


# ===========================================================================
# ⓛ job_label · set_job_run_label — 레지스트리만 만진다
# ===========================================================================
def test_job_label_reads_server_label_or_none(clean_registry):
    _register("zz_lab1", _record("convert", _label="『a』 변환"))
    assert labels.job_label("zz_lab1") == "『a』 변환"
    assert labels.job_label("zz_missing") is None
    _register("zz_lab2", _record("convert"))
    assert labels.job_label("zz_lab2") is None  # 라벨 미설정


def test_set_job_run_label_plants_only_on_existing_jobs_and_ignores_empty_label(clean_registry):
    _register("zz_r1", _record("convert"))
    _register("zz_r2", _record("fetch"))
    labels.set_job_run_label(["zz_r1", "zz_missing"], "건 라벨")  # 없는 id는 건너뛴다(예외 0)
    assert job_runner.JOBS["zz_r1"]["_run_label"] == "건 라벨"
    assert job_runner.JOBS["zz_r2"]["_run_label"] is None
    labels.set_job_run_label(["zz_r2"], "")
    labels.set_job_run_label(["zz_r2"], None)
    assert job_runner.JOBS["zz_r2"]["_run_label"] is None  # 빈 라벨 = no-op
    assert "zz_missing" not in job_runner.JOBS  # 레지스트리 밖을 만들지 않는다


# ===========================================================================
# normalize_category_path_lenient — 직접 테스트 0이던 관대 정규화(엄격판은 test_convert_directives.py)
# ===========================================================================
@pytest.mark.parametrize(
    "raw, expected",
    [
        (None, None),
        ("", None),
        ("A/B/C", "A/B/C"),
        ("A > B > C", "A/B/C"),
        ("A＞B»C≫D", "A/B/C/D"),
        ("A::B\\C", "A/B/C"),
        ("  A / /B  ", "A/B"),  # 빈 단계는 버린다(엄격판은 422)
        ("/ / /", None),
        ("a/b/c/d/e", "a/b/c/d/e"),
        ("a/b/c/d/e/f", None),  # 6단 = None(예외 아님)
        ("가" * 60, "가" * 60),
        ("가" * 61, None),  # 단계당 60자 초과 = None
    ],
)
def test_normalize_category_path_lenient(raw, expected):
    assert category_path.normalize_category_path_lenient(raw) == expected


def test_normalize_category_path_lenient_applies_nfc():
    composed = "한글"
    nfd = unicodedata.normalize("NFD", composed)
    assert nfd != composed
    assert category_path.normalize_category_path_lenient(nfd + "/x") == composed + "/x"


# ===========================================================================
# ⓜ URL 다운로드 가드 — 기존 테스트 0이라 여기서 고정(가짜 opener · 네트워크 0 · 공개 IP 리터럴은 DNS 없이 판정)
# ===========================================================================
PUBLIC = "93.184.216.34"


class _FakeResp:
    def __init__(self, body: bytes = b"%PDF-1.4 fake", content_type: str = "application/pdf", content_length=None):
        self.headers = {"Content-Type": content_type}
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)
        self._buf = io.BytesIO(body)

    def read(self, n: int = -1) -> bytes:
        return self._buf.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _FakeOpener:
    def __init__(self, script):
        self.script = list(script)
        self.urls: list = []

    def open(self, req, timeout=None):
        self.urls.append(req.full_url)
        item = self.script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def _redirect(code: int, location=None) -> urllib.error.HTTPError:
    hdrs = Message()
    if location is not None:
        hdrs["Location"] = location
    return urllib.error.HTTPError("http://redirect.invalid/", code, "redirect", hdrs, None)


@pytest.fixture()
def opener(monkeypatch):
    holder = {"opener": _FakeOpener([])}
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **k: holder["opener"])

    def install(script):
        holder["opener"] = _FakeOpener(script)
        return holder["opener"]

    return install


def _download(url: str, **kw):
    return fetch_source._download_source_url(url, **kw)


@pytest.mark.parametrize("url", ["ftp://93.184.216.34/a.pdf", "file:///etc/passwd", "javascript:alert(1)"])
def test_download_rejects_non_http_schemes(opener, url):
    fake = opener([])
    with pytest.raises(ValidationAppError) as excinfo:
        _download(url)
    assert "http/https URL만 허용됩니다" in excinfo.value.message and fake.urls == []


def test_download_rejects_url_without_host(opener):
    fake = opener([])
    with pytest.raises(ValidationAppError) as excinfo:
        _download("http:///a.pdf")
    assert "URL에 호스트가 없습니다" in excinfo.value.message and fake.urls == []


@pytest.mark.parametrize(
    "url, blocked_ip",
    [
        ("http://127.0.0.1/a.pdf", "127.0.0.1"),
        ("http://10.0.0.5/a.pdf", "10.0.0.5"),
        ("http://192.168.0.1:8080/a.pdf", "192.168.0.1"),
        ("http://169.254.169.254/latest/meta-data", "169.254.169.254"),
        ("http://0.0.0.0/a.pdf", "0.0.0.0"),
    ],
)
def test_download_blocks_private_loopback_linklocal_hosts_before_any_request(opener, url, blocked_ip):
    fake = opener([])
    with pytest.raises(ValidationAppError) as excinfo:
        _download(url)
    err = excinfo.value
    assert err.status_code == 422 and "SSRF 방지" in err.message
    assert err.detail["ip"] == blocked_ip and fake.urls == []  # 요청 자체를 만들지 않는다


def test_download_unresolvable_host_is_a_validation_error(opener, monkeypatch):
    fake = opener([])

    def _unresolvable(host):
        raise net_safety.HostResolveError("nope", host=host)

    monkeypatch.setattr(net_safety, "assert_public_host", _unresolvable)
    with pytest.raises(ValidationAppError) as excinfo:
        _download("http://no-such-host.invalid/a.pdf")
    assert "URL 호스트를 확인할 수 없습니다" in excinfo.value.message and fake.urls == []


def test_download_revalidates_host_on_every_redirect_hop(opener):
    fake = opener([_redirect(302, "http://10.0.0.5/secret.pdf")])
    with pytest.raises(ValidationAppError) as excinfo:
        _download(f"http://{PUBLIC}/start.pdf")
    assert "SSRF 방지" in excinfo.value.message and excinfo.value.detail["ip"] == "10.0.0.5"
    assert fake.urls == [f"http://{PUBLIC}/start.pdf"]  # 2번째 hop은 요청하지 않는다


def test_download_follows_relative_redirect_and_reports_activity(opener):
    fake = opener([_redirect(301, "/files/b.pdf"), _FakeResp(b"%PDF-1.7 body")])
    ticks: list = []
    filename, data, content_type = _download(f"http://{PUBLIC}/a", on_activity=lambda: ticks.append(1))
    assert fake.urls == [f"http://{PUBLIC}/a", f"http://{PUBLIC}/files/b.pdf"]
    assert (filename, data, content_type) == ("b.pdf", b"%PDF-1.7 body", "application/pdf")
    assert len(ticks) >= 2  # 리다이렉트 1회 + 청크 1회


def test_download_redirect_without_location_is_rejected(opener):
    opener([_redirect(302, None)])
    with pytest.raises(ValidationAppError) as excinfo:
        _download(f"http://{PUBLIC}/a.pdf")
    assert "리다이렉트 대상 URL이 없습니다" in excinfo.value.message


def test_download_too_many_redirects(opener):
    fake = opener([_redirect(302, f"http://{PUBLIC}/hop{i}") for i in range(10)])
    with pytest.raises(ValidationAppError) as excinfo:
        _download(f"http://{PUBLIC}/start")
    assert "리다이렉트가 너무 많습니다(5회 초과)" in excinfo.value.message
    assert len(fake.urls) == fetch_source.MAX_REDIRECTS + 1  # 최초 + 5회


def test_download_http_error_and_transport_error_are_wrapped(opener):
    opener([urllib.error.HTTPError("http://x/", 404, "Not Found", Message(), None)])
    with pytest.raises(ValidationAppError) as e404:
        _download(f"http://{PUBLIC}/missing.pdf")
    assert "다운로드에 실패했습니다(HTTP 404)" in e404.value.message
    opener([urllib.error.URLError("boom")])
    with pytest.raises(ValidationAppError) as eurl:
        _download(f"http://{PUBLIC}/a.pdf")
    assert "다운로드 중 오류가 발생했습니다" in eurl.value.message
    opener([TimeoutError("slow")])
    with pytest.raises(ValidationAppError) as etimeout:
        _download(f"http://{PUBLIC}/a.pdf")
    assert "다운로드 중 오류가 발생했습니다" in etimeout.value.message


@pytest.mark.parametrize("content_type", ["application/octet-stream", "application/zip", "video/mp4", ""])
def test_download_rejects_content_types_outside_whitelist(opener, content_type):
    opener([_FakeResp(b"data", content_type=content_type)])
    with pytest.raises(ValidationAppError) as excinfo:
        _download(f"http://{PUBLIC}/a.bin")
    assert "허용되지 않는 파일 형식입니다" in excinfo.value.message
    assert excinfo.value.detail == {"content_type": content_type or None}


def test_download_size_limit_by_header_and_by_stream_and_bad_header_is_ignored(opener, monkeypatch):
    monkeypatch.setattr(fetch_source, "MAX_DOWNLOAD_BYTES", 100)
    opener([_FakeResp(b"x" * 10, content_length=101)])
    with pytest.raises(ValidationAppError) as by_header:
        _download(f"http://{PUBLIC}/a.pdf")
    assert "파일 크기가 상한(50MB)을 초과합니다" in by_header.value.message
    assert by_header.value.detail == {"content_length": "101"}

    opener([_FakeResp(b"x" * 101)])  # 헤더 없음 → 스트림 누적으로 차단
    with pytest.raises(ValidationAppError) as by_stream:
        _download(f"http://{PUBLIC}/a.pdf")
    assert by_stream.value.detail == {"limit_bytes": 100}

    opener([_FakeResp(b"x" * 100, content_length="not-a-number")])  # 파싱 불가 헤더 = 무시 · 100B는 상한 이내
    assert _download(f"http://{PUBLIC}/a.pdf")[1] == b"x" * 100


def test_download_empty_body_is_rejected(opener):
    opener([_FakeResp(b"")])
    with pytest.raises(ValidationAppError) as excinfo:
        _download(f"http://{PUBLIC}/empty.pdf")
    assert "다운로드한 파일 내용이 비어 있습니다" in excinfo.value.message


def test_download_success_returns_filename_data_and_normalized_content_type(opener):
    opener([_FakeResp(b"hello", content_type="Text/Plain; charset=UTF-8")])
    assert _download(f"http://{PUBLIC}/dir/Exam%20A.txt") == ("Exam A.txt", b"hello", "text/plain")


@pytest.mark.parametrize(
    "url, content_type, expected",
    [
        ("http://h/files/exam.pdf", "application/pdf", "exam.pdf"),
        ("http://h/files/", "application/pdf", "download.pdf"),
        ("http://h/noext", "text/html", "download.html"),
        ("http://h/noext", "image/jpeg", "download.png"),
        ("http://h/noext", "text/plain", "download.md"),
        ("http://h/noext", "text/csv", "download.csv"),
        ("http://h/noext", "application/xml", "download.xml"),
        ("http://h/noext", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "download.docx"),
        ("http://h/noext", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "download.xlsx"),
        ("http://h/noext", "application/x-unknown", "download.bin"),
        ("http://h/a/..%2F..%2Fevil.pdf", "application/pdf", "evil.pdf"),  # 경로 성분 제거
    ],
)
def test_filename_from_url(url, content_type, expected):
    assert fetch_source._filename_from_url(url, content_type) == expected
