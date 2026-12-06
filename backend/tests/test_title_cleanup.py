"""stage-63(FB-47 · 규약 K · B-12 ⓣⓤⓥ) — 기존 기출 일괄 정리(식별 백필 + 제목 재조립).

LLM 0 · in-memory SQLite(FTS 트리거는 테스트가 직접 만든다).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main
import models
from database import Base, get_db
from services import settings_service

CERT = "품질경영기사"


@pytest.fixture()
def session_factory():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(text("CREATE VIRTUAL TABLE documents_fts USING fts5(title, content, explanation, content='documents', content_rowid='id', tokenize='trigram')"))
        conn.execute(text("CREATE TRIGGER documents_fts_ai AFTER INSERT ON documents BEGIN INSERT INTO documents_fts(rowid, title, content, explanation) VALUES (new.id, new.title, new.content, new.explanation); END"))
        conn.execute(text("CREATE TRIGGER documents_fts_au AFTER UPDATE ON documents BEGIN INSERT INTO documents_fts(documents_fts, rowid, title, content, explanation) VALUES ('delete', old.id, old.title, old.content, old.explanation); INSERT INTO documents_fts(rowid, title, content, explanation) VALUES (new.id, new.title, new.content, new.explanation); END"))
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
    def _override():
        yield db

    main.app.dependency_overrides[get_db] = _override
    try:
        yield TestClient(main.app)
    finally:
        main.app.dependency_overrides.pop(get_db, None)


_n = [0]


def _doc(db, title, *, type="past_question", detail=None, active=1, **kw) -> models.Document:
    _n[0] += 1
    d = models.Document(
        doc_no=f"DOC-{_n[0]:04d}", type=type, title=title, content=kw.pop("content", "본문 " + title),
        choices='["a","b","c","d"]', answer="2", explanation="해설", source_detail=detail, is_active=active, **kw,
    )
    db.add(d)
    db.commit()
    return d


def _seed(db):
    cat = models.Category(name=CERT)
    db.add(cat)
    db.flush()
    docs = {
        "r5": _doc(db, "2020-4회 필기 5번 [품질경영]"),
        "r25": _doc(db, "2020-4회 필기 25번 [통계]"),
        "dt": _doc(db, "2022-04-24 필기 88번 [품질경영]"),
        "nonum": _doc(db, "기출문제"),
        "other": _doc(db, "개념 정리", type="concept"),
        "off": _doc(db, "2020-4회 필기 7번", active=0),
    }
    for k in ("r5", "r25", "dt"):
        db.add(models.CategoryDocument(category_id=cat.id, document_id=docs[k].id, linked_by="manual"))
    tag = models.Tag(name="검증태그")
    db.add(tag)
    db.flush()
    for k in ("r5", "dt", "nonum"):
        db.add(models.DocumentTag(document_id=docs[k].id, tag_id=tag.id))
    db.commit()
    return docs


def _snapshot(db):
    db.expire_all()
    tags: dict = {}
    for dt_ in db.query(models.DocumentTag).all():
        tags.setdefault(dt_.document_id, []).append(dt_.tag_id)
    links: dict = {}
    for cd in db.query(models.CategoryDocument).all():
        links.setdefault(cd.document_id, []).append((cd.category_id, cd.sort_order))
    return {
        d.id: (
            d.title, d.content, d.choices, d.answer, d.explanation, d.content_blocks, d.explanation_blocks,
            d.blocks_version, d.exam_ref, sorted(tags.get(d.id, [])), sorted(links.get(d.id, [])),
        )
        for d in db.query(models.Document).all()
    }


GROUPS = [
    {"key": "2020-4", "cert": CERT, "kind": "필기"},
    {"key": "2022-04-24", "cert": CERT, "year": 2022, "round": 2, "kind": "필기"},
]


def test_preview_zero_writes_groups_needs_proposal(client, db):
    docs = _seed(db)
    before = _snapshot(db)
    r = client.post("/api/documents/title-cleanup/preview", json={})
    assert r.status_code == 200
    body = r.json()
    assert _snapshot(db) == before
    assert settings_service.get_exam_profiles(db) == {}
    g = {x["key"]: x for x in body["groups"]}
    assert set(g) == {"2020-4", "2022-04-24", "unknown"}
    assert g["2020-4"]["count"] == 2 and g["2020-4"]["year"] == 2020 and g["2020-4"]["round"] == 4
    assert g["2020-4"]["cert_suggestion"] == CERT and g["2020-4"]["needs"] == ["cert"]
    assert g["2022-04-24"]["date"] == "2022-04-24" and g["2022-04-24"]["needs"] == ["cert", "round"]
    # 대상 = 활성 past_question 4건(concept·비활성 제외)
    assert body["summary"]["target"] == 4
    ids = {i["id"] for i in body["items"]}
    assert docs["other"].id not in ids and docs["off"].id not in ids
    reasons = {i["id"]: i["reason"] for i in body["items"]}
    assert reasons[docs["r5"].id] == "needs_input" and reasons[docs["nonum"].id] == "no_number"
    assert body["summary"]["ready"] == 0 and body["summary"]["unresolved"] == 4
    # 제안 = 기존 제목 [과목]에서 — 종목 요청이 없으니 cert_suggestion 키
    prop = body["subject_proposal"][CERT]["필기"]
    assert {(p["from"], p["to"], p["name"]) for p in prop} == {(5, 5, "품질경영"), (25, 25, "통계"), (88, 88, "품질경영")}


def test_preview_with_groups_assembles_and_conflicts(client, db):
    docs = _seed(db)
    body = client.post("/api/documents/title-cleanup/preview", json={"groups": GROUPS}).json()
    by_id = {i["id"]: i for i in body["items"]}
    assert by_id[docs["r5"].id]["reason"] == "unchanged"  # 제목이 이미 같음 — exam_ref만 채운다
    assert by_id[docs["dt"].id]["reason"] == "ok"
    assert by_id[docs["r5"].id]["exam_ref"] == f"{CERT}|2020-4|필기|5"
    assert by_id[docs["r5"].id]["new_title"] == "2020-4회 필기 5번 [품질경영]"  # 제안값으로 미리 조립
    assert by_id[docs["dt"].id]["exam_ref"] == f"{CERT}|2022-2|필기|88"
    assert by_id[docs["nonum"].id]["reason"] == "no_number"
    assert body["summary"]["ready"] == 3
    assert body["conflicts"] == []
    # 이미 DB에 같은 exam_ref 가 있으면 충돌 표시
    _doc(db, "x", exam_ref=f"{CERT}|2020-4|필기|5")
    body = client.post("/api/documents/title-cleanup/preview", json={"groups": GROUPS}).json()
    assert body["summary"]["conflict"] == 1
    assert body["conflicts"][0]["exam_ref"] == f"{CERT}|2020-4|필기|5" and len(body["conflicts"][0]["document_ids"]) == 2


def test_preview_exclude_and_subjects_request(client, db):
    docs = _seed(db)
    subjects = {CERT: {"필기": [{"from": 1, "to": 20, "name": "신뢰성"}]}}
    body = client.post(
        "/api/documents/title-cleanup/preview",
        json={"groups": GROUPS, "subjects": subjects, "exclude_ids": [docs["r25"].id]},
    ).json()
    by_id = {i["id"]: i for i in body["items"]}
    assert by_id[docs["r25"].id]["reason"] == "excluded" and by_id[docs["r25"].id]["new_title"] is None
    assert by_id[docs["r5"].id]["new_title"] == "2020-4회 필기 5번 [신뢰성]"
    assert by_id[docs["dt"].id]["new_title"] == "2022-2회 필기 88번"  # 구간 밖 = 과목 생략
    assert body["summary"]["ready"] == 2


def test_apply_changes_only_title_and_exam_ref(client, db):
    docs = _seed(db)
    before = _snapshot(db)
    subjects = {CERT: {"필기": [{"from": 1, "to": 20, "name": "신뢰성"}]}}
    payload = {"groups": GROUPS, "subjects": subjects}
    ready = client.post("/api/documents/title-cleanup/preview", json=payload).json()["summary"]["ready"]
    r = client.post("/api/documents/title-cleanup/apply", json={**payload, "expected_ready": ready})
    assert r.status_code == 200
    out = r.json()
    assert out["updated"] + out["unchanged"] == 3 and out["skipped"] == 1
    assert {c["id"] for c in out["changes"]} == {docs[k].id for k in ("r5", "r25", "dt")}
    after = _snapshot(db)
    for key in ("r5", "r25", "dt"):
        b, a = before[docs[key].id], after[docs[key].id]
        assert a[1:8] == b[1:8]  # 본문·보기·정답·해설·블록 3컬럼 무변
        assert a[9:] == b[9:] and (key == "r25" or b[9]) and b[10]  # 태그·분류 연결 무변(시드에 실재)
        assert a[8] is not None and a[0] != b[0] or key == "r25"
    assert after[docs["r5"].id][0] == "2020-4회 필기 5번 [신뢰성]"
    assert after[docs["r25"].id][8] == f"{CERT}|2020-4|필기|25"
    for key in ("nonum", "other", "off"):
        assert after[docs[key].id] == before[docs[key].id]
    # 설정 병합: 날짜 → 회차 · 과목 표
    prof = settings_service.get_exam_profiles(db)[CERT]
    assert prof["rounds"] == {"2022-04-24": "2022-2"}
    assert prof["subjects"]["필기"] == [{"from": 1, "to": 20, "name": "신뢰성"}]
    # 재미리보기 — 대상 감소
    again = client.post("/api/documents/title-cleanup/preview", json={}).json()
    assert again["summary"]["target"] == 1


def test_apply_stale_preview_409_and_no_write(client, db):
    _seed(db)
    before = _snapshot(db)
    r = client.post("/api/documents/title-cleanup/apply", json={"groups": GROUPS, "expected_ready": 99})
    assert r.status_code == 409
    err = r.json()["error"]
    assert err["detail"]["reason"] == "stale_preview"
    assert _snapshot(db) == before
    assert settings_service.get_exam_profiles(db) == {}


def test_apply_invalid_profile_rolls_back(client, db):
    _seed(db)
    before = _snapshot(db)
    bad = {CERT: {"필기": [{"from": 1, "to": 10, "name": "a"}, {"from": 5, "to": 12, "name": "b"}]}}
    r = client.post(
        "/api/documents/title-cleanup/apply", json={"groups": GROUPS, "subjects": bad, "expected_ready": 3}
    )
    assert r.status_code == 422
    assert _snapshot(db) == before


def test_search_response_body_has_no_exam_ref(client, db):
    """ⓩ 보강 — 식별이 저장된 문서가 검색에 걸려도 실제 응답 본문에 exam_ref 키가 없다."""
    _seed(db)
    client.post("/api/documents/title-cleanup/apply", json={"groups": GROUPS, "expected_ready": 3})
    r = client.get("/api/search", params={"q": "2022-2회"})
    assert r.status_code == 200
    assert r.json()["items"], "검색 결과가 비어 있으면 단언이 무의미"
    assert "exam_ref" not in r.text


def test_apply_updates_fts_title(client, db):
    _seed(db)
    client.post("/api/documents/title-cleanup/apply", json={"groups": GROUPS, "expected_ready": 3})
    hits = db.execute(text("SELECT rowid FROM documents_fts WHERE documents_fts MATCH 'title : \"2022-2회\"'")).all()
    assert len(hits) == 1
    old = db.execute(text("SELECT rowid FROM documents_fts WHERE documents_fts MATCH 'title : \"2022-04-24\"'")).all()
    assert old == []
