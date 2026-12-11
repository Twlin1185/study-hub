"""추가 해설(S59 — FB-41 · F64 · R50, 설계 §4.35) 테스트 — LLM 실호출 0.

엔진 호출(`_run_text_prompt`)은 monkeypatch, 잡 큐는 일시정지 + `_ensure_worker` 무력화로
워커가 잡을 집어 가지 못하게 한다. 워커의 별도 DB 세션(`SessionLocal`)은 테스트 세션으로 교체한다.
"""
from __future__ import annotations

import datetime as dt
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import database
import main
import models
from database import Base, get_db
from exceptions import ConflictError, NotFoundError, ValidationAppError
from schemas.embed import EmbedResolveItem
from schemas.quiz import QuizQuestionOut
from services.jobs import explain_extra as explain_extra_job
from services.jobs import regenerate as regenerate_job
from services.jobs import _base as jobs_base
from services import job_runner, llm_output
from services import document_service, llm_engine_service, srs_service, trash_service

MARKER_ORIGIN = "> [AI 생성 해설] 2026-01-01 · Claude CLI — 원본 자료에 없는 LLM 생성 풀이입니다. 오류가 보이면 오류 신고로 재생성하세요."


@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, autocommit=False)
    engine.dispose()


@pytest.fixture()
def db(session_factory):
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db):
    def _override_get_db():
        yield db

    main.app.dependency_overrides[get_db] = _override_get_db
    try:
        yield TestClient(main.app)
    finally:
        main.app.dependency_overrides.pop(get_db, None)


@pytest.fixture()
def quiet_queue(monkeypatch):
    """워커가 잡을 집어 가지 못하게 — 큐 일시정지 + 워커 기동 무력화 + 엔진 가용 가정."""
    monkeypatch.setattr(llm_engine_service, "is_engine_available", lambda eid: True)
    monkeypatch.setattr(job_runner, "ensure_worker", lambda: None)
    job_runner.pause()
    created: list = []
    yield created
    with job_runner.JOBS_LOCK:
        for jid in list(job_runner.JOBS):
            if jid.startswith("exx_"):
                job_runner.JOBS.pop(jid, None)
    job_runner.resume()


def _doc(db, *, doc_no="DOC-X1", type_="question", explanation="원 해설 본문", extra=None, answer="2", **kw):
    doc = models.Document(
        doc_no=doc_no,
        type=type_,
        title="제목",
        content="문제 본문",
        choices=json.dumps(["a", "b"], ensure_ascii=False),
        answer=answer,
        explanation=explanation,
        explanation_extra=extra,
        is_active=1,
        **kw,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


# ---------------------------------------------------------------------------
# ⓐⓑ 프롬프트
# ---------------------------------------------------------------------------
def test_prompt_contains_spec_lines(db):
    doc = _doc(db)
    prompt = explain_extra_job._build_explain_extra_prompt(doc, ["a", "b"])
    for needle in (
        # 규약 E 개정(2026-12-04 사용자 피드백) — 라벨 4토막이 아니라 이어지는 서술형.
        "자연스럽게 이어지는 글로 쓴다",
        "소제목·굵은 라벨·번호 목록·글머리표",
        "이어 주는 말로 문장과 문단을 연결한다",
        "왜 그렇게 해도 되는가",
        "왜 성립하는지",
        "언제 꺼내 쓰는지",
        "떠올릴 한마디로 맺는다",
        "600~1,200자",
        "창작 금지",
        "기존 해설 확인 필요",
        '{"explanation_extra": "..."}',
        "원 해설 본문",
    ):
        assert needle in prompt, needle
    assert "원본 파일" not in prompt  # 원본 대조 지시 없음


def test_prompt_strips_origin_marker_line(db):
    doc = _doc(db, explanation=f"{MARKER_ORIGIN}\n\n진짜 해설")
    prompt = explain_extra_job._build_explain_extra_prompt(doc, None)
    assert "## 기존 해설" in prompt
    assert "진짜 해설" in prompt
    # 프롬프트 지시문 자체의 "> [AI 생성 해설" 언급(형식 제한 줄)을 제외한 마커 인용구 줄이 없다.
    assert MARKER_ORIGIN not in prompt
    assert "원본 자료에 없는 LLM 생성 풀이" not in prompt
    assert explain_extra_job._strip_explain_marker(f"{MARKER_ORIGIN}\n\n\n본문") == "본문"
    assert explain_extra_job._strip_explain_marker("마커 없음") == "마커 없음"


# ---------------------------------------------------------------------------
# ⓒ 정규화
# ---------------------------------------------------------------------------
def test_normalize_explain_extra():
    assert explain_extra_job._normalize_explain_extra({"explanation_extra": "  본문  "}) == "본문"
    with pytest.raises(ValidationAppError):
        explain_extra_job._normalize_explain_extra(["x"])
    for bad in ({}, {"explanation_extra": ""}, {"explanation_extra": "   "}, {"explanation_extra": 3}):
        with pytest.raises(llm_output.InvalidLlmOutputError):
            explain_extra_job._normalize_explain_extra(bad)


# ---------------------------------------------------------------------------
# ⓓ start — 대상·충돌
# ---------------------------------------------------------------------------
def test_start_requires_explanation(db, quiet_queue):
    doc = _doc(db, explanation=None)
    with pytest.raises(ValidationAppError) as ei:
        explain_extra_job.start_explain_extra_job(db, doc.id, engine="claude-cli")
    assert ei.value.detail["reason"] == "explanation_required"
    doc2 = _doc(db, doc_no="DOC-X2", explanation="   ")
    with pytest.raises(ValidationAppError):
        explain_extra_job.start_explain_extra_job(db, doc2.id, engine="claude-cli")


def test_start_extra_exists_without_overwrite(db, quiet_queue):
    doc = _doc(db, extra="> [AI 추가 해설] x\n\n기존")
    with pytest.raises(ConflictError) as ei:
        explain_extra_job.start_explain_extra_job(db, doc.id, engine="claude-cli")
    assert ei.value.detail["reason"] == "extra_exists"
    job_id = explain_extra_job.start_explain_extra_job(db, doc.id, engine="claude-cli", overwrite=True)
    assert job_id.startswith("exx_")


def test_start_job_active_and_concept_ok_and_meta(db, quiet_queue):
    concept = _doc(db, type_="concept", explanation="개념 해설")  # 타입 무관
    job_id = explain_extra_job.start_explain_extra_job(db, concept.id, engine="claude-cli")
    with job_runner.JOBS_LOCK:
        job = job_runner.JOBS[job_id]
    assert job["kind"] == "explain_extra"
    assert job["_label"] == f"『{concept.doc_no} 제목』 추가 해설"
    assert job_runner.job_ref(job) == {"document_id": concept.id}
    with pytest.raises(ConflictError) as ei:
        explain_extra_job.start_explain_extra_job(db, concept.id, engine="claude-cli")
    assert ei.value.detail == {"reason": "job_active", "job_id": job_id}
    # 다른 문서는 동시 요청 가능
    other = _doc(db, doc_no="DOC-X3")
    assert explain_extra_job.start_explain_extra_job(db, other.id, engine="claude-cli") != job_id
    with pytest.raises(NotFoundError):
        explain_extra_job.start_explain_extra_job(db, 99999, engine="claude-cli")


# ---------------------------------------------------------------------------
# ⓔⓕⓖ 잡 본체 — 저장·덮어쓰기·취소
# ---------------------------------------------------------------------------
def _run_job(monkeypatch, session_factory, job, llm_text):
    monkeypatch.setattr(jobs_base, "_run_text_prompt", lambda job_id, j: llm_text)
    monkeypatch.setattr(database, "SessionLocal", session_factory)
    return explain_extra_job._do_explain_extra_job("exx_test", job)


def _job_for(doc_id, *, overwrite=False, engine="claude-cli"):
    job = jobs_base._new_job_base("explain_extra", resolved_engine=engine, requested_engine=engine, model=None)
    job.update({"document_id": doc_id, "_overwrite": overwrite})
    return job


def test_job_saves_with_marker_and_leaves_other_columns(db, session_factory, monkeypatch):
    doc = _doc(
        db,
        content_blocks='{"version":1,"blocks":[]}',
        explanation_blocks='{"version":1,"blocks":[]}',
        blocks_version=1,
    )
    monkeypatch.setattr(job_runner, "set_phase", lambda *a, **k: None)
    result = _run_job(
        monkeypatch, session_factory, _job_for(doc.id), '{"explanation_extra": "**단계별로 왜 그런가** 본문"}'
    )
    db.expire_all()
    fresh = db.get(models.Document, doc.id)
    assert fresh.explanation_extra.startswith("> [AI 추가 해설] ")
    assert fresh.explanation_extra.endswith("\n\n**단계별로 왜 그런가** 본문")
    assert "Claude CLI" in fresh.explanation_extra.split("\n")[0]
    assert result == {"explanation_extra": fresh.explanation_extra}
    assert fresh.explanation == "원 해설 본문" and fresh.answer == "2"
    assert fresh.content_blocks == '{"version":1,"blocks":[]}'
    assert fresh.explanation_blocks == '{"version":1,"blocks":[]}'
    assert fresh.blocks_version == 1


def test_job_overwrite_and_save_time_recheck(db, session_factory, monkeypatch):
    monkeypatch.setattr(job_runner, "set_phase", lambda *a, **k: None)
    doc = _doc(db, extra="> [AI 추가 해설] old\n\n옛 본문")
    _run_job(monkeypatch, session_factory, _job_for(doc.id, overwrite=True), '{"explanation_extra": "새 본문"}')
    db.expire_all()
    assert db.get(models.Document, doc.id).explanation_extra.endswith("새 본문")
    # overwrite=False인데 저장 시점에 값이 있다 → 저장하지 않고 예외
    with pytest.raises(ConflictError):
        _run_job(monkeypatch, session_factory, _job_for(doc.id), '{"explanation_extra": "또 새 본문"}')
    db.expire_all()
    assert db.get(models.Document, doc.id).explanation_extra.endswith("새 본문")
    assert "또 새 본문" not in db.get(models.Document, doc.id).explanation_extra


def test_job_cancelled_saves_nothing(db, session_factory, monkeypatch):
    monkeypatch.setattr(job_runner, "set_phase", lambda *a, **k: None)
    doc = _doc(db)
    job = _job_for(doc.id)
    job["_cancel_requested"] = True
    with pytest.raises(job_runner.JobCancelled):
        _run_job(monkeypatch, session_factory, job, '{"explanation_extra": "본문"}')
    db.expire_all()
    assert db.get(models.Document, doc.id).explanation_extra is None


def test_job_invalid_output_saves_nothing(db, session_factory, monkeypatch):
    monkeypatch.setattr(job_runner, "set_phase", lambda *a, **k: None)
    doc = _doc(db)
    with pytest.raises(llm_output.InvalidLlmOutputError):
        _run_job(monkeypatch, session_factory, _job_for(doc.id), '{"explanation_extra": ""}')
    db.expire_all()
    assert db.get(models.Document, doc.id).explanation_extra is None


def test_get_status_done_error_and_404(db):
    doc = _doc(db)
    job = _job_for(doc.id)
    job["status"] = "done"
    job["result"] = {"explanation_extra": "> [AI 추가 해설] x\n\n본문"}
    with job_runner.JOBS_LOCK:
        job_runner.JOBS["exx_status1"] = job
    try:
        res = explain_extra_job.get_explain_extra_job(doc.id, "exx_status1")
        assert res["status"] == "done" and res["explanation_extra"].endswith("본문")
        with pytest.raises(NotFoundError):
            explain_extra_job.get_explain_extra_job(doc.id + 1, "exx_status1")  # 문서 불일치
        with pytest.raises(NotFoundError):
            explain_extra_job.get_explain_extra_job(doc.id, "exx_missing")
        job["status"] = "running"
        job["result"] = None
        assert explain_extra_job.get_explain_extra_job(doc.id, "exx_status1")["explanation_extra"] is None
    finally:
        with job_runner.JOBS_LOCK:
            job_runner.JOBS.pop("exx_status1", None)


# ---------------------------------------------------------------------------
# ⓗ DELETE 멱등
# ---------------------------------------------------------------------------
def test_delete_is_idempotent(db, client):
    doc = _doc(db, extra="> [AI 추가 해설] x\n\n본문")
    assert client.delete(f"/api/documents/{doc.id}/explanation-extra").status_code == 204
    db.expire_all()
    assert db.get(models.Document, doc.id).explanation_extra is None
    assert client.delete(f"/api/documents/{doc.id}/explanation-extra").status_code == 204
    assert client.delete("/api/documents/99999/explanation-extra").status_code == 404
    assert db.get(models.Document, doc.id).explanation == "원 해설 본문"


# ---------------------------------------------------------------------------
# HTTP — 에러 본문 형태
# ---------------------------------------------------------------------------
def test_http_error_shapes(db, client, quiet_queue):
    no_expl = _doc(db, explanation=None)
    r = client.post(f"/api/documents/{no_expl.id}/explanation-extra", json={"engine": "claude-cli"})
    assert r.status_code == 422
    assert r.json()["error"]["detail"]["reason"] == "explanation_required"
    doc = _doc(db, doc_no="DOC-H2")
    r = client.post(f"/api/documents/{doc.id}/explanation-extra", json={"engine": "claude-cli"})
    assert r.status_code == 202
    job_id = r.json()["job_id"]
    r2 = client.post(f"/api/documents/{doc.id}/explanation-extra", json={"engine": "claude-cli"})
    assert r2.status_code == 409
    assert r2.json()["error"]["detail"] == {"reason": "job_active", "job_id": job_id}
    st = client.get(f"/api/documents/{doc.id}/explanation-extra/{job_id}").json()
    assert st["status"] == "running" and st["explanation_extra"] is None
    assert client.get(f"/api/documents/{doc.id}/explanation-extra/nope").status_code == 404


# ---------------------------------------------------------------------------
# ⓘ 응답 가산
# ---------------------------------------------------------------------------
def test_document_detail_and_attempt_carry_extra(db, client):
    doc = _doc(db, extra="> [AI 추가 해설] x\n\n본문")
    detail = document_service.get_document_detail(db, doc.id)
    assert detail.explanation_extra.endswith("본문")
    body = client.get(f"/api/documents/{doc.id}").json()
    assert body["explanation_extra"].endswith("본문")
    r = client.post("/api/attempts", json={"document_id": doc.id, "my_answer": "2", "mode": "quiz"})
    assert r.status_code in (200, 201), r.text
    assert r.json()["explanation_extra"].endswith("본문")
    none_doc = _doc(db, doc_no="DOC-N1")
    assert client.get(f"/api/documents/{none_doc.id}").json()["explanation_extra"] is None


def test_srs_today_extra_flashcard_only(db):
    flash = _doc(db, doc_no="DOC-F1", type_="flashcard", extra="> [AI 추가 해설] x\n\n카드")
    quest = _doc(db, doc_no="DOC-Q1", extra="> [AI 추가 해설] x\n\n문제")
    today = srs_service.local_today()
    for d in (flash, quest):
        db.add(models.SrsCard(document_id=d.id, due_date=today))
    db.commit()
    items = {i.document_id: i for i in srs_service.get_today_queue(db)}
    assert items[flash.id].explanation_extra.endswith("카드")
    assert items[quest.id].explanation_extra is None and items[quest.id].explanation is None


def test_exam_and_applied_result_schemas_have_field():
    from schemas.applied_exam import AppliedExamResultItem
    from schemas.exam import ExamResultItem

    for model in (ExamResultItem, AppliedExamResultItem):
        assert "explanation_extra" in model.model_fields
        assert model.model_fields["explanation_extra"].default is None


# ---------------------------------------------------------------------------
# ⓙ 유출 단언 — 해설이 없는 응답에는 스키마 자체가 없다 · 요청 스키마에도 없다
# ---------------------------------------------------------------------------
def test_leak_boundary_schemas_do_not_have_field():
    from schemas.document import DocumentCreate, DocumentListItem, DocumentUpdate
    from schemas.llm import JobListItem

    assert "explanation_extra" not in QuizQuestionOut.model_fields
    assert "explanation_extra" not in EmbedResolveItem.model_fields
    assert "explanation_extra" not in DocumentListItem.model_fields
    assert "explanation_extra" not in DocumentCreate.model_fields
    assert "explanation_extra" not in DocumentUpdate.model_fields
    assert "explanation_extra" not in JobListItem.model_fields
    assert "explanation" not in QuizQuestionOut.model_fields


def test_job_list_item_has_no_output(db):
    doc = _doc(db)
    job = _job_for(doc.id)
    job["status"] = "done"
    job["result"] = {"explanation_extra": "> [AI 추가 해설] x\n\n비밀본문XYZ"}
    job["_label"] = "라벨"
    with job_runner.JOBS_LOCK:
        job_runner.JOBS["exx_list1"] = job
    try:
        overview = job_runner.list_overview()
        items = [i for i in overview["items"] if i["job_id"] == "exx_list1"]
        dumped = json.dumps(items, default=str, ensure_ascii=False)
        assert "비밀본문XYZ" not in dumped
        assert "explanation_extra" not in dumped
        assert items and items[0]["kind"] == "explain_extra"
        assert items[0]["ref"] == {"document_id": doc.id}
    finally:
        with job_runner.JOBS_LOCK:
            job_runner.JOBS.pop("exx_list1", None)


# ---------------------------------------------------------------------------
# ⓚ 재생성 [교체] — 추가 해설 무효화 / ⓛ 고아 이미지 참조원
# ---------------------------------------------------------------------------
def test_regenerate_apply_clears_extra(db):
    doc = _doc(db, extra="> [AI 추가 해설] x\n\n옛 설명")
    with job_runner.JOBS_LOCK:
        job_runner.JOBS["rgn_exx_test"] = {
            "kind": "regenerate",
            "status": "done",
            "document_id": doc.id,
            "result": {"draft": {"title": "새 제목", "content": "새", "choices": None, "answer": "1",
                                 "explanation": "새 해설", "difficulty": None, "tags": []}},
            "error": None,
            "_error_info": None,
            "_engine": "claude-cli",
            "created_at": dt.datetime.now(),
        }
    regenerate_job.apply_regenerate_job(db, doc.id, "rgn_exx_test")
    db.expire_all()
    fresh = db.get(models.Document, doc.id)
    assert fresh.explanation == "새 해설"
    assert fresh.explanation_extra is None


def test_collect_referenced_filenames_includes_extra(db):
    name = "a1b2c3d4e5f60718.png"
    _doc(db, extra=f"> [AI 추가 해설] x\n\n![](/images/{name})")
    assert name in trash_service.collect_referenced_filenames(db)


# ---------------------------------------------------------------------------
# 검토 반영 — 동시 시작 경합 · extra_exists 오류 안내 · 응용 모의고사 결과 항목 값
# ---------------------------------------------------------------------------
def test_concurrent_start_registers_exactly_one(tmp_path, quiet_queue, monkeypatch):
    import threading
    import time

    # 스레드별 커넥션이 필요 — StaticPool 인메모리는 단일 커넥션 공유라 파일 DB를 쓴다.
    file_engine = create_engine(f"sqlite:///{(tmp_path / 'c.db').as_posix()}")
    Base.metadata.create_all(file_engine)
    session_factory = sessionmaker(bind=file_engine, autoflush=False, autocommit=False)
    setup = session_factory()
    doc = _doc(setup)
    setup.close()
    orig = explain_extra_job._build_explain_extra_prompt

    def slow_prompt(document, choices):  # 검사와 등록 사이 지연 주입 — 경합 창 확대
        time.sleep(0.2)
        return orig(document, choices)

    monkeypatch.setattr(explain_extra_job, "_build_explain_extra_prompt", slow_prompt)
    outcomes: list = []

    def worker():
        s = None
        try:
            s = session_factory()  # 스레드별 세션
            outcomes.append(("ok", explain_extra_job.start_explain_extra_job(s, doc.id, engine="claude-cli")))
        except ConflictError as exc:
            outcomes.append(("conflict", exc.detail["reason"]))
        except BaseException as exc:  # noqa: BLE001
            outcomes.append(("other", repr(exc)))
        finally:
            if s is not None:
                try:
                    s.close()
                except Exception:  # noqa: BLE001
                    pass

    threads = [threading.Thread(target=worker) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(o[0] for o in outcomes) == ["conflict", "ok"], outcomes
    assert [o[1] for o in outcomes if o[0] == "conflict"] == ["job_active"]
    with job_runner.JOBS_LOCK:
        active = [j for j in job_runner.JOBS.values() if j["kind"] == "explain_extra" and j["document_id"] == doc.id]
    assert len(active) == 1
    file_engine.dispose()


def test_extra_exists_error_info_action():
    exc = ConflictError("이미", detail={"reason": "extra_exists", "document_id": 1})
    info = llm_output._fallback_error_info(exc, job_kind="explain_extra")
    assert "[다시 생성]" in info["action"]
    other = llm_output._fallback_error_info(exc, job_kind="explain")
    assert other["action"] == "잠시 후 다시 시도하세요."


def test_applied_exam_result_item_carries_extra(db):
    from schemas.exam import ExamAnswerItem, ExamSubmitRequest
    from services import applied_exam_service, settings_service

    root = models.Category(name="응용 루트")
    db.add(root)
    db.commit()
    sub = models.Category(name="응용 과목", parent_id=root.id)
    db.add(sub)
    db.commit()
    doc = _doc(db, extra="> [AI 추가 해설] x\n\n응용본문")
    db.add(models.CategoryDocument(category_id=sub.id, document_id=doc.id))
    db.commit()
    settings_service.update_settings(db, {applied_exam_service.ROOT_CATEGORY_SETTING_KEY: root.id})
    report = applied_exam_service.submit_applied_exam(
        db,
        ExamSubmitRequest(
            answers=[ExamAnswerItem(document_id=doc.id, subject_category_id=sub.id, my_answer="2")]
        ),
    )
    assert report.results[0].explanation_extra.endswith("응용본문")


def test_regenerate_apply_keeps_question_title_but_changes_concept_title(db):
    """stage-63 규약 I(ⓦ) — 문제 타입 제목은 재생성 [교체]로 바뀌지 않는다(그 밖 타입은 현행)."""
    q = _doc(db, doc_no="DOC-Q1", type_="question")
    pq = _doc(db, doc_no="DOC-Q2", type_="past_question")
    concept = _doc(db, doc_no="DOC-Q3", type_="concept")
    for i, doc in enumerate((q, pq, concept)):
        jid = f"rgn_t63_{i}"
        with job_runner.JOBS_LOCK:
            job_runner.JOBS[jid] = {
                "kind": "regenerate", "status": "done", "document_id": doc.id,
                "result": {"draft": {"title": "LLM이 바꾼 제목", "content": "새", "choices": None, "answer": "1",
                                     "explanation": "새 해설", "difficulty": None, "tags": []}},
                "error": None, "_error_info": None, "_engine": "claude-cli", "created_at": dt.datetime.now(),
            }
        regenerate_job.apply_regenerate_job(db, doc.id, jid)
    db.expire_all()
    assert db.get(models.Document, q.id).title == "제목"
    assert db.get(models.Document, pq.id).title == "제목"
    assert db.get(models.Document, concept.id).title == "LLM이 바꾼 제목"
    assert db.get(models.Document, q.id).content == "새"  # 본문 교체는 현행 그대로
