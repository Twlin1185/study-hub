"""stage-63(FB-47 · 지시서 §2 C·E·F·G · B-12 ⓘ~ⓢ · ⓨ · ⓩ) — 반입 식별·제목·제목 제외 3단계 중복 판정.

LLM 0 · in-memory SQLite · 보존·원본 디렉터리는 tmp로 격리.
"""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main
import models
from database import Base, get_db
from exceptions import ConflictError, NotFoundError, ValidationAppError
from schemas.import_schema import CommitRequest, ExamContextRequest, ImportDecision, ItemOverride
from services import import_service, preview_store, settings_service

CERT = "품질경영기사"
BASE = "관리도에서 관리한계선을 벗어난 점이 연속으로 나타날 때 공정 상태에 대한 판단으로 가장 옳은 것은?"
NEAR = "관리도에서 관리한계선 밖의 점이 연속으로 나타날 때 공정 상태에 대한 판단으로 가장 옳은 것은?"  # 자카드 ≈0.68
OTHER = "샘플링 검사에서 로트 크기가 커질 때 검사 특성 곡선의 변화로 옳은 것은?"
CHOICES = ["공정이 안정 상태이다", "이상 원인이 존재한다", "우연 원인만 존재한다", "판단할 수 없다"]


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


@pytest.fixture(autouse=True)
def isolated_dirs(tmp_path, monkeypatch):
    auto_dir = tmp_path / "import" / "auto"
    sources_dir = tmp_path / "sources"
    auto_dir.mkdir(parents=True)
    sources_dir.mkdir(parents=True)
    monkeypatch.setattr(preview_store, "AUTO_DIR", auto_dir)
    monkeypatch.setattr(preview_store, "SOURCES_DIR", sources_dir)
    monkeypatch.setattr(import_service, "SOURCES_DIR", sources_dir)
    import_service._PREVIEW_CACHE.clear()
    import_service._COMMITTED.clear()
    yield
    import_service._PREVIEW_CACHE.clear()
    import_service._COMMITTED.clear()


_SEQ = {"n": 0}


def _existing(db, *, content=BASE, choices=CHOICES, title="기존 문항", type_="past_question",
              exam_ref=None, is_active=1, answer="2"):
    _SEQ["n"] += 1
    doc = models.Document(
        doc_no=f"DOC-T{_SEQ['n']:04d}",
        type=type_,
        title=title,
        content=content,
        choices=json.dumps(choices, ensure_ascii=False) if choices is not None else None,
        answer=answer,
        exam_ref=exam_ref,
        is_active=is_active,
    )
    db.add(doc)
    db.commit()
    return doc


def _item(title="아무 제목", *, content=BASE, choices=CHOICES, type_="past_question", **extra):
    doc = {
        "type": type_,
        "title": title,
        "content": content,
        "choices": choices,
        "answer": "2",
        "suggest_categories": [f"{CERT}/필기"],
    }
    doc.update(extra)
    return doc


def _exam(number=88, year=2022, round_=2, kind="필기", cert=CERT):
    return {"cert": cert, "year": year, "round": round_, "kind": kind, "number": number}


def _preview(db, docs):
    payload = json.dumps(
        {"format_version": 1, "source": {"filename": "기출.json"}, "documents": docs},
        ensure_ascii=False,
    ).encode("utf-8")
    return import_service.create_preview(db, json_bytes=payload, source_filename=None, source_bytes=None)


def _commit(db, preview_id, *decisions):
    return import_service.commit_import(db, CommitRequest(preview_id=preview_id, decisions=list(decisions)))


REF_88 = f"{CERT}|2022-2|필기|88"


# ---------------------------------------------------------------------------
# 식별·제목 결정(규약 C)
# ---------------------------------------------------------------------------
def test_exam_object_assembles_past_title(db):
    p = _preview(db, [_item("2022-2회 88번: 관리도", exam=_exam())])
    item = p.items[0]
    assert item.exam_ref == REF_88
    assert item.title == "2022-2회 필기 88번"  # 주제·종목 없음
    assert item.title_original == "2022-2회 88번: 관리도"
    assert item.exam_inferred is False  # 전 칸이 exam에서 왔다(추정으로 채운 칸 없음)
    assert "exam_unidentified" not in item.warnings


def test_exam_inferred_flag_only_when_infer_fills(db):
    p = _preview(db, [_item("관리도 문제", exam=_exam())])
    assert p.items[0].exam_ref == REF_88
    assert p.items[0].exam_inferred is False
    p2 = _preview(db, [_item("2022-2회 필기 88번", exam={"cert": CERT})])
    assert p2.items[0].exam_ref == REF_88
    assert p2.items[0].exam_inferred is True


def test_subject_from_profiles_table(db):
    settings_service.update_settings(
        db, {"exam.profiles": {CERT: {"subjects": {"필기": [{"from": 81, "to": 100, "name": "품질경영"}]}}}}
    )
    p = _preview(db, [_item(exam=_exam())])
    assert p.items[0].title == "2022-2회 필기 88번 [품질경영]"


def test_unidentified_keeps_title_and_warns(db):
    p = _preview(db, [_item("기출문제 38번")])
    item = p.items[0]
    assert item.exam_ref is None
    assert item.title == "기출문제 38번"
    assert item.title_original is None
    assert "exam_unidentified" in item.warnings
    assert p.summary.exam_unidentified == 1
    assert p.exam_context is not None
    assert set(p.exam_context.needs) == {"cert", "year", "round", "kind"}
    assert p.exam_context.cert == CERT  # 분류 제안 첫 마디 = 제안(저장 0)


def test_check_title_from_topic_ask(db):
    p = _preview(db, [
        _item("임시 제목", type_="question", topic="정규화", ask="제3정규형의 조건."),
        _item("임시 제목 2", type_="question", content=OTHER),
    ])
    assert p.items[0].title == "정규화: 제3정규형의 조건"
    assert p.items[0].title_original == "임시 제목"
    assert "title_rule_miss" not in p.items[0].warnings
    assert p.items[1].title == "임시 제목 2"
    assert "title_rule_miss" in p.items[1].warnings
    assert p.exam_context is None  # 기출 항목 없음


def test_title_is_content_warning(db):
    p = _preview(db, [_item(BASE[:20], type_="question", content=OTHER.replace("샘플링", BASE[:20]))])
    assert "title_is_content" in p.items[0].warnings


# ---------------------------------------------------------------------------
# ⓘ~ⓞ 3단계 판정
# ---------------------------------------------------------------------------
def test_i_same_exam_ref_is_stage1_even_if_title_and_body_differ(db):
    old = _existing(db, content=NEAR, title="2022-04-24 필기 88번 [품질경영]", exam_ref=REF_88)
    p = _preview(db, [_item("전혀 다른 제목", exam=_exam())])
    item = p.items[0]
    assert item.status == "duplicate_suspect"
    assert item.dup_stage == 1
    assert item.duplicate_of.id == old.id
    assert item.dup_candidates[0].id == old.id and item.dup_candidates[0].kind == "duplicate"
    assert "exam_ref_mismatch" not in item.warnings


def test_j_stage1_with_unrelated_body_warns_mismatch(db):
    _existing(db, content=OTHER, choices=["가", "나"], exam_ref=REF_88)
    p = _preview(db, [_item(exam=_exam())])
    item = p.items[0]
    assert item.dup_stage == 1
    assert item.status == "duplicate_suspect"
    assert "exam_ref_mismatch" in item.warnings


def test_k_no_identity_fingerprint_match_is_stage2(db):
    old = _existing(db, title="옛 제목")
    p = _preview(db, [_item("새 제목")])
    item = p.items[0]
    assert item.status == "duplicate_suspect"
    assert item.dup_stage == 2
    assert item.duplicate_of.id == old.id
    assert item.dup_candidates[0].exact is True and item.dup_candidates[0].score == 1.0


def test_k_stage2_when_only_existing_has_identity(db):
    old = _existing(db, exam_ref=f"{CERT}|2019-4|필기|9")
    p = _preview(db, [_item("식별 없는 항목")])
    assert p.items[0].dup_stage == 2
    assert p.items[0].duplicate_of.id == old.id


def test_l_different_identities_same_body_is_reissue(db):
    old = _existing(db, exam_ref=f"{CERT}|2019-4|필기|9")
    p = _preview(db, [_item(exam=_exam())])
    item = p.items[0]
    assert item.status == "ok"
    assert item.dup_stage is None
    assert item.duplicate_of is None
    assert [(c.id, c.kind, c.exact) for c in item.dup_candidates] == [(old.id, "reissue", True)]
    assert p.summary.reissue == 1
    assert p.summary.duplicate_suspect == 0


def test_l_reissue_by_similarity(db):
    old = _existing(db, content=NEAR, exam_ref=f"{CERT}|2019-4|필기|9")
    p = _preview(db, [_item(exam=_exam())])
    cand = p.items[0].dup_candidates[0]
    assert (cand.id, cand.kind, cand.exact) == (old.id, "reissue", False)
    assert 0.6 <= cand.score < 1.0


def test_m_similar_is_stage3_display_only(db):
    old = _existing(db, content=NEAR)
    p = _preview(db, [_item("유사 항목")])
    item = p.items[0]
    assert item.status == "ok"
    assert item.dup_stage == 3
    assert item.dup_candidates[0].id == old.id and item.dup_candidates[0].kind == "similar"
    assert p.summary.similar == 1
    assert p.summary.ok == 1


def test_m_similar_only_between_question_types(db):
    _existing(db, content=NEAR, type_="concept", choices=None, answer=None)
    p = _preview(db, [_item("유사 항목")])
    assert p.items[0].dup_stage is None
    assert p.items[0].dup_candidates == []


def test_n_title_is_not_used_for_dedupe(db):
    old = _existing(db, title="같은 제목", content=BASE)
    # 제목만 같고 본문이 다르면 중복 아님
    p1 = _preview(db, [_item("같은 제목", content=OTHER, choices=["가나다라마", "바사아자차"])])
    assert p1.items[0].status == "ok"
    assert p1.items[0].dup_stage is None
    # 제목이 달라도 본문이 같으면 2단계
    p2 = _preview(db, [_item("완전히 다른 제목", content=BASE)])
    assert p2.items[0].dup_stage == 2
    assert p2.items[0].duplicate_of.id == old.id


def test_inactive_documents_are_ignored(db):
    _existing(db, exam_ref=REF_88, is_active=0)
    p = _preview(db, [_item(exam=_exam())])
    assert p.items[0].status == "ok"
    assert p.items[0].dup_stage is None


def test_o_flashcard_without_body_uses_legacy_hash(db):
    _existing(db, type_="flashcard", title="카드 앞면", content=None, choices=None, answer="뒷면")
    same = {"type": "flashcard", "title": "카드 앞면", "answer": "뒷면"}
    other = {"type": "flashcard", "title": "다른 앞면", "answer": "뒷면"}
    p = _preview(db, [same, other])
    assert p.items[0].status == "duplicate_suspect" and p.items[0].dup_stage == 2
    assert p.items[1].status == "ok" and p.items[1].dup_stage is None


def test_p_malformed_exam_is_warning_not_error(db):
    p = _preview(db, [_item("2022-2회 88번", exam={"cert": "품질|경영", "year": "2022", "kind": "면접", "number": -1})])
    item = p.items[0]
    assert item.status == "ok"
    assert item.errors == []
    assert "exam_malformed" in item.warnings
    # 버린 칸 대신 추정으로 찬 칸은 살아 있다(연도·회차·번호) — 종목·구분이 비어 식별 미확정
    assert item.exam_ref is None
    assert "exam_unidentified" in item.warnings
    p2 = _preview(db, [_item(exam="엉터리")])
    assert "exam_malformed" in p2.items[0].warnings


def test_candidates_capped_at_three(db):
    for _ in range(5):
        _existing(db, content=NEAR)
    p = _preview(db, [_item("유사")])
    assert len(p.items[0].dup_candidates) == 3


# ---------------------------------------------------------------------------
# ⓠ 시험 정보 입력(규약 F)
# ---------------------------------------------------------------------------
def test_q_exam_context_resolves_identity_title_and_stage1(db):
    old = _existing(db, content=NEAR, exam_ref=REF_88)
    p = _preview(db, [_item("2022-04-24 필기 88번 [품질경영]")])
    assert p.items[0].exam_ref is None
    assert p.exam_context.needs == ["cert", "round"]
    assert p.exam_context.dates == ["2022-04-24"]

    r = import_service.apply_exam_context(db, p.preview_id, ExamContextRequest(cert=CERT, round=2))
    item = r.items[0]
    assert r.preview_id == p.preview_id and item.index == 0
    assert item.exam_ref == REF_88
    assert item.title == "2022-2회 필기 88번"
    assert item.title_original == "2022-04-24 필기 88번 [품질경영]"
    assert item.dup_stage == 1 and item.duplicate_of.id == old.id
    assert r.exam_context.needs == []
    assert r.exam_context.cert == CERT and r.exam_context.round == 2
    assert r.exam_context.remembered is True
    assert settings_service.get_exam_profiles(db)[CERT]["rounds"] == {"2022-04-24": "2022-2"}
    # 캐시 상태도 교체 — 재조회가 새 응답
    assert import_service.get_preview(db, p.preview_id).items[0].exam_ref == REF_88

    # 다음 반입부터 회차 표 자동 적용(종목만 있으면)
    p2 = _preview(db, [_item("2022-04-24 필기 88번", exam={"cert": CERT})])
    assert p2.items[0].exam_ref == REF_88


def test_q_exam_context_multiple_dates_not_remembered(db):
    p = _preview(db, [
        _item("2022-04-24 필기 1번", content=BASE),
        _item("2022-07-02 필기 2번", content=OTHER),
    ])
    assert p.exam_context.dates == ["2022-04-24", "2022-07-02"]
    r = import_service.apply_exam_context(db, p.preview_id, ExamContextRequest(cert=CERT, round=2))
    assert r.exam_context.remembered is False
    assert settings_service.get_exam_profiles(db) == {}
    assert {i.exam_ref for i in r.items} == {f"{CERT}|2022-2|필기|1", f"{CERT}|2022-2|필기|2"}


def test_q_exam_context_does_not_override_item_fields(db):
    p = _preview(db, [_item("x", exam=_exam(round_=3, kind="실기"))])
    assert p.exam_context.needs == []
    r = import_service.apply_exam_context(
        db, p.preview_id, ExamContextRequest(cert="다른종목", round=1, kind="필기", remember_round=False)
    )
    assert r.items[0].exam_ref == f"{CERT}|2022-3|실기|88"


def test_q_exam_context_keeps_gate_warnings(db):
    p = _preview(db, [_item("2022-04-24 필기 88번", suggest_categories=[])])
    assert "no_category" in p.items[0].warnings
    r = import_service.apply_exam_context(db, p.preview_id, ExamContextRequest(cert=CERT, round=2))
    assert "no_category" in r.items[0].warnings
    assert "exam_unidentified" not in r.items[0].warnings


def test_q_exam_context_errors(db, client):
    assert client.post("/api/import/preview/imp_none/exam-context", json={}).status_code == 404
    p = _preview(db, [_item("2022-04-24 필기 88번")])
    r = client.post(f"/api/import/preview/{p.preview_id}/exam-context", json={"kind": "면접"})
    assert r.status_code == 422
    r = client.post(f"/api/import/preview/{p.preview_id}/exam-context", json={"cert": "가|나"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    r = client.post(f"/api/import/preview/{p.preview_id}/exam-context", json={"cert": CERT, "round": 2})
    assert r.status_code == 200 and r.json()["items"][0]["exam_ref"] == REF_88
    _commit(db, p.preview_id, ImportDecision(index=0, action="new"))
    r = client.post(f"/api/import/preview/{p.preview_id}/exam-context", json={"round": 1})
    assert r.status_code == 409
    with pytest.raises(NotFoundError):
        import_service.apply_exam_context(db, "imp_missing", ExamContextRequest())
    with pytest.raises(ConflictError):
        import_service.apply_exam_context(db, p.preview_id, ExamContextRequest())


# ---------------------------------------------------------------------------
# ⓡ 커밋(규약 G)
# ---------------------------------------------------------------------------
def test_r_commit_saves_exam_ref_and_assembled_title(db):
    p = _preview(db, [_item("2022-2회 88번: 관리도", exam=_exam()), _item("개념", type_="concept", content=OTHER, choices=None)])
    result = _commit(db, p.preview_id, ImportDecision(index=0, action="new"), ImportDecision(index=1, action="new"))
    assert result.created == 2 and result.reissue_linked == 0
    docs = {d.type: d for d in db.scalars(select(models.Document)).all()}
    assert docs["past_question"].exam_ref == REF_88
    assert docs["past_question"].title == "2022-2회 필기 88번"
    assert docs["concept"].exam_ref is None


def test_r_override_title_wins_but_exam_ref_kept(db):
    p = _preview(db, [_item(exam=_exam())])
    _commit(db, p.preview_id, ImportDecision(index=0, action="new", override=ItemOverride(title="내가 고친 제목")))
    doc = db.scalars(select(models.Document)).one()
    assert doc.title == "내가 고친 제목"
    assert doc.exam_ref == REF_88


def test_r_merge_fills_null_exam_ref_only(db):
    empty = _existing(db, title="옛 제목")
    p = _preview(db, [_item(exam=_exam())])
    assert p.items[0].dup_stage == 2
    _commit(db, p.preview_id, ImportDecision(index=0, action="merge"))
    db.refresh(empty)
    assert empty.exam_ref == REF_88
    assert empty.title == "옛 제목"  # 대상 제목 불변

    keep = _existing(db, content=OTHER, choices=["가나다라마", "바사아자차"], exam_ref=f"{CERT}|2019-4|필기|9")
    p2 = _preview(db, [_item(exam=_exam(number=10), content=OTHER, choices=["가나다라마", "바사아자차"])])
    _commit(db, p2.preview_id, ImportDecision(index=0, action="merge", merge_into=keep.id))
    db.refresh(keep)
    assert keep.exam_ref == f"{CERT}|2019-4|필기|9"


def test_r_approve_reissue_creates_one_relation(db):
    old = _existing(db, exam_ref=f"{CERT}|2019-4|필기|9")
    p = _preview(db, [_item(exam=_exam())])
    result = _commit(db, p.preview_id, ImportDecision(index=0, action="new", approve_reissue=[old.id, old.id, 99999]))
    assert result.reissue_linked == 1
    new_doc = db.scalars(select(models.Document).where(models.Document.id != old.id)).one()
    rels = db.scalars(select(models.DocumentRelation)).all()
    assert [(r.from_document_id, r.to_document_id, r.relation, r.created_by) for r in rels] == [
        (new_doc.id, old.id, "reissue_of", "import")
    ]


def test_r_skip_and_merge_create_no_reissue(db):
    old = _existing(db, exam_ref=f"{CERT}|2019-4|필기|9")
    p = _preview(db, [_item(exam=_exam())])
    result = _commit(db, p.preview_id, ImportDecision(index=0, action="skip", approve_reissue=[old.id]))
    assert result.reissue_linked == 0
    p2 = _preview(db, [_item(exam=_exam())])
    result = _commit(db, p2.preview_id, ImportDecision(index=0, action="merge", merge_into=old.id, approve_reissue=[old.id]))
    assert result.reissue_linked == 0
    assert db.scalars(select(models.DocumentRelation)).all() == []


def test_reissue_relation_visible_both_ways(db, client):
    old = _existing(db, exam_ref=f"{CERT}|2019-4|필기|9")
    p = _preview(db, [_item(exam=_exam())])
    _commit(db, p.preview_id, ImportDecision(index=0, action="new", approve_reissue=[old.id]))
    body = client.get(f"/api/documents/{old.id}").json()
    assert [r["relation"] for r in body["relations"]] == ["reissue_of"]
    assert body["exam_ref"] == f"{CERT}|2019-4|필기|9"


# ---------------------------------------------------------------------------
# ⓢ 무회귀 — 가산 필드 기본값 · 사이드카
# ---------------------------------------------------------------------------
def test_s_default_values_for_plain_items(db):
    p = _preview(db, [{"type": "concept", "title": "개념 문서", "content": "정규화는 …"}])
    item = p.items[0]
    assert item.exam_ref is None and item.exam_inferred is False and item.title_original is None
    assert item.dup_stage is None and item.dup_candidates == []
    assert item.warnings == ["no_category"]
    assert (p.summary.similar, p.summary.reissue, p.summary.exam_unidentified) == (0, 0, 0)
    assert p.exam_context is None


def test_s_sidecar_excludes_recomputed_warnings(db):
    payload = json.dumps(
        {"format_version": 1, "source": {}, "documents": [_item("기출문제 38번")]}, ensure_ascii=False
    ).encode("utf-8")
    p = import_service.create_preview(db, json_bytes=payload, source_filename=None, source_bytes=None, preserve=True)
    assert "exam_unidentified" in p.items[0].warnings
    saved = preview_store.load_warnings(preview_store.find(p.preview_id).read_bytes())
    assert "exam_unidentified" not in saved[0]


# ---------------------------------------------------------------------------
# ⓨ exam.profiles 검증기 422
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "value",
    [
        [],
        "x",
        {"품질 경영기사": {}},
        {"가|나": {}},
        {CERT: []},
        {CERT: {"unknown": 1}},
        {CERT: {"rounds": {"2022/04/24": "2022-2"}}},
        {CERT: {"rounds": {"2022-02-30": "2022-2"}}},
        {CERT: {"rounds": {"2022-04-24": "2022"}}},
        {CERT: {"rounds": {"2022-04-24": "2022-0"}}},
        {CERT: {"subjects": {"면접": []}}},
        {CERT: {"subjects": {"필기": [{"from": 0, "to": 20, "name": "a"}]}}},
        {CERT: {"subjects": {"필기": [{"from": 21, "to": 20, "name": "a"}]}}},
        {CERT: {"subjects": {"필기": [{"from": 1, "to": 20, "name": ""}]}}},
        {CERT: {"subjects": {"필기": [{"from": 1, "to": 20, "name": "가" * 21}]}}},
        {CERT: {"subjects": {"필기": [{"from": 1, "to": 20}]}}},
        {CERT: {"subjects": {"필기": [{"from": 1, "to": 20, "name": "a"}, {"from": 20, "to": 40, "name": "b"}]}}},
    ],
)
def test_y_exam_profiles_validator_rejects(client, value):
    r = client.put("/api/settings", json={"exam.profiles": value})
    assert r.status_code == 422
    body = r.json()["error"]
    assert body["code"] == "VALIDATION_ERROR"
    assert body["detail"]["key"] == "exam.profiles"


def test_y_exam_profiles_valid_and_merge(db, client):
    valid = {
        CERT: {
            "rounds": {"2022-04-24": "2022-2"},
            "subjects": {
                "필기": [{"from": 1, "to": 20, "name": "실험계획법"}, {"from": 21, "to": 40, "name": "통계"}],
                "실기": [],
            },
        }
    }
    r = client.put("/api/settings", json={"exam.profiles": valid})
    assert r.status_code == 200 and r.json()["exam.profiles"] == valid
    assert client.get("/api/settings").json()["exam.profiles"] == valid

    merged = settings_service.merge_exam_profiles(db, {CERT: {"rounds": {"2022-07-02": "2022-3"}}})
    assert merged[CERT]["rounds"] == {"2022-04-24": "2022-2", "2022-07-02": "2022-3"}
    assert merged[CERT]["subjects"]["필기"][0]["name"] == "실험계획법"  # 무변
    db.rollback()  # 커밋하지 않는 변형 — 호출자가 롤백하면 사라진다
    assert "2022-07-02" not in settings_service.get_exam_profiles(db)[CERT]["rounds"]
    with pytest.raises(ValidationAppError):
        settings_service.merge_exam_profiles(db, {CERT: {"subjects": {"필기": [{"from": 5, "to": 1, "name": "x"}]}}})


def test_y_default_is_empty_object(client):
    assert client.get("/api/settings").json()["exam.profiles"] == {}


# ---------------------------------------------------------------------------
# ⓩ 유출 단언 — exam_ref는 DocumentDetail에만
# ---------------------------------------------------------------------------
def test_z_schemas_do_not_carry_exam_ref():
    from schemas.document import DocumentCreate, DocumentDetail, DocumentListItem, DocumentUpdate
    from schemas.embed import EmbedResolveItem
    from schemas.quiz import QuizQuestionOut
    from schemas.search import SearchResultItem

    assert "exam_ref" in DocumentDetail.model_fields
    for model in (QuizQuestionOut, EmbedResolveItem, SearchResultItem, DocumentListItem, DocumentCreate, DocumentUpdate):
        assert "exam_ref" not in model.model_fields, model.__name__


def test_z_responses_do_not_carry_exam_ref(db, client):
    doc = _existing(db, exam_ref=REF_88)
    listing = client.get("/api/documents").json()
    assert listing["items"] and "exam_ref" not in listing["items"][0]
    session = client.post("/api/quiz/session", json={"document_ids": [doc.id]}).json()
    assert session["items"] and all("exam_ref" not in q for q in session["items"])
    embeds = client.post("/api/documents/resolve-embeds", json={"doc_nos": [doc.doc_no]})
    assert embeds.status_code == 200 and "exam_ref" not in embeds.text
    # PATCH 요청에 exam_ref를 실어도 무시된다(요청 스키마 부재)
    client.patch(f"/api/documents/{doc.id}", json={"exam_ref": "엉터리|2022-1|필기|1"})
    db.refresh(doc)
    assert doc.exam_ref == REF_88
