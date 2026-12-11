"""코어 API 스모크 + 엔드포인트별 쿼리 수 상한 (stage-65 · V3-01 ③④).

공용 `client`(Alembic head를 적용한 임시 파일 DB — FTS 트리거 포함) 위에서 8개 라우터를 라우터당
최소 1건 호출한다. 시드는 모델로 직접 삽입(반입 경로·LLM 호출 0). 단언은 "현재 동작 고정"이다.
백업은 GET 목록만(POST·restore는 실 `DB_PATH`를 VACUUM 대상으로 삼으므로 이 스모크 밖).

`QUERY_BUDGET`: 시드가 고정이라 결정적인 **실측값 그대로**(여유분 0). V3-15에서 낮춘다 — 올리려면
사유를 PR에 적는다.
"""
import json

import models

# "<METHOD> <path>" → 이 시드에서 실측한 SQL 문 수(2026-12-07). 키는 아래 `_call` 호출과 1:1.
QUERY_BUDGET = {
    "GET /api/documents": 10,
    "GET /api/search?q=개념": 2,
    "GET /api/search?q=SQL기초": 2,
    "GET /api/dashboard": 9,
    "GET /api/stats/streak": 6,
    "GET /api/stats/weakness": 1,
    "GET /api/stats/accuracy-trend": 1,
    "GET /api/srs/today": 4,
    "POST /api/quiz/session": 6,
    "POST /api/attempts": 10,
    "POST /api/exam/session": 5,
    "GET /api/exam/history": 1,
    "GET /api/settings": 1,
    "PUT /api/settings": 3,
    "GET /api/backups": 0,
}

FORBIDDEN_KEYS = {"answer", "explanation", "explanation_extra"}
FORBIDDEN_PREFIXES = ("answer", "explanation")  # 앞으로 생길 answer_*·explanation_* 필드까지(검토 경미 2)
SEEDED_SECRETS = ("두 번째가 정답이다",)  # 시드한 해설 원문 — 키 이름과 무관하게 값으로도 확인


def _assert_no_answer_leak(payload, where):
    keys = set(_walk_keys(payload))
    leaked = {k for k in keys if k in FORBIDDEN_KEYS or k.startswith(FORBIDDEN_PREFIXES)}
    assert not leaked, f"{where} 응답에 정답·해설 키가 있다: {leaked}"
    text = json.dumps(payload, ensure_ascii=False)
    for secret in SEEDED_SECRETS:
        assert secret not in text, f"{where} 응답에 해설 원문이 실려 있다"


def _walk_keys(node):
    """JSON 응답 전체의 모든 객체 키를 재귀로 모은다(정답·해설 키 부재 단언용)."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from _walk_keys(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk_keys(value)


def _seed(db):
    cat = models.Category(name="과목A", sort_order=0)
    db.add(cat)
    db.flush()

    concept = models.Document(
        doc_no="C-0001", type="concept", title="SQL기초 개념", content="관계형 데이터베이스의 기본 개념 정리"
    )
    q1 = models.Document(
        doc_no="Q-0001",
        type="question",
        title="질문 하나",
        content="다음 중 올바른 것은?",
        choices=json.dumps(["보기1", "보기2", "보기3", "보기4"], ensure_ascii=False),
        answer="2",
        explanation="두 번째가 정답이다",
        difficulty=2,
    )
    q2 = models.Document(
        doc_no="Q-0002",
        type="question",
        title="질문 둘",
        content="다음 중 틀린 것은?",
        choices=json.dumps(["보기1", "보기2", "보기3", "보기4"], ensure_ascii=False),
        answer="1",
        explanation="첫 번째가 정답이다",
        difficulty=1,
    )
    db.add_all([concept, q1, q2])
    db.flush()
    for order, doc in enumerate([concept, q1, q2]):
        db.add(models.CategoryDocument(category_id=cat.id, document_id=doc.id, sort_order=order))
    db.commit()
    return {"category_id": cat.id, "concept_id": concept.id, "q1_id": q1.id, "q2_id": q2.id}


def _call(client, query_counter, method, path, *, key=None, **kwargs):
    """요청 1회 + 쿼리 수 상한 단언. `key`가 없으면 `"<METHOD> <path>"`."""
    key = key or f"{method} {path}"
    with query_counter() as counter:
        response = client.request(method, path, **kwargs)
    budget = QUERY_BUDGET[key]
    assert counter.count <= budget, f"{key}: 쿼리 {counter.count}건 > 상한 {budget}"
    return response


def test_core_api_smoke(client, db_session, query_counter):
    ids = _seed(db_session)
    cat_id = ids["category_id"]

    # --- documents: 목록(설계 §3 페이지네이션 골격) ---
    r = _call(client, query_counter, "GET", "/api/documents")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"items", "total", "page", "size"}
    assert body["total"] == 3 and len(body["items"]) == 3

    # --- search: 2자 질의(LIKE 폴백) · 한글+영숫자 혼합 3자 이상 토큰(FTS trigram MATCH) ---
    r = _call(client, query_counter, "GET", "/api/search?q=개념", key="GET /api/search?q=개념")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"items", "total", "page", "size"}
    assert body["total"] == 1  # 시드에서 "개념"이 든 문서 = 개념 문서 1건

    r = _call(client, query_counter, "GET", "/api/search?q=SQL기초", key="GET /api/search?q=SQL기초")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1

    # --- stats ---
    r = _call(client, query_counter, "GET", "/api/dashboard")
    assert r.status_code == 200 and isinstance(r.json(), dict)
    r = _call(client, query_counter, "GET", "/api/stats/streak")
    assert r.status_code == 200 and isinstance(r.json(), dict)
    r = _call(client, query_counter, "GET", "/api/stats/weakness")
    assert r.status_code == 200 and isinstance(r.json(), list)
    r = _call(client, query_counter, "GET", "/api/stats/accuracy-trend")
    assert r.status_code == 200 and isinstance(r.json(), list)

    # --- srs/today (시드 시점에는 카드 없음) ---
    r = _call(client, query_counter, "GET", "/api/srs/today")
    assert r.status_code == 200 and r.json() == []

    # --- quiz: 세션(정답·해설 키 부재 — 불변 1) + 답안 제출 1회 ---
    r = _call(
        client,
        query_counter,
        "POST",
        "/api/quiz/session",
        json={"category_id": cat_id, "mode": "sequential"},
    )
    assert r.status_code == 200
    session = r.json()
    assert len(session["items"]) == 2
    _assert_no_answer_leak(session, "quiz/session")

    r = _call(
        client,
        query_counter,
        "POST",
        "/api/attempts",
        json={"document_id": ids["q1_id"], "category_id": cat_id, "my_answer": "2", "mode": "quiz"},
    )
    assert r.status_code == 200
    result = r.json()
    assert result["is_correct"] is True
    assert result["answer"] == "2" and result["explanation"] == "두 번째가 정답이다"  # 제출 이후엔 공개

    # --- exam: 세션(정답·해설 키 부재) + history ---
    r = _call(
        client,
        query_counter,
        "POST",
        "/api/exam/session",
        json={"subjects": [{"category_id": cat_id}], "order": "sequential"},
    )
    assert r.status_code == 200
    exam = r.json()
    assert exam["total_count"] == 2
    _assert_no_answer_leak(exam, "exam/session")

    r = _call(client, query_counter, "GET", "/api/exam/history")
    assert r.status_code == 200 and r.json() == []

    # --- settings: GET → PUT → GET 왕복 ---
    r = _call(client, query_counter, "GET", "/api/settings")
    assert r.status_code == 200
    assert r.json()["quiz.default_count"] == 20
    r = _call(client, query_counter, "PUT", "/api/settings", json={"quiz.default_count": 25})
    assert r.status_code == 200 and r.json()["quiz.default_count"] == 25
    assert client.get("/api/settings").json()["quiz.default_count"] == 25

    # --- backups: GET 목록만(격리된 빈 디렉터리) ---
    r = _call(client, query_counter, "GET", "/api/backups")
    assert r.status_code == 200 and r.json() == []


def test_error_format_follows_design_section_3(client):
    """에러 포맷 통일(설계 §3) — 존재하지 않는 문서는 `{"error": {code, message, detail}}`."""
    r = client.get("/api/documents/999999")
    assert r.status_code == 404
    error = r.json()["error"]
    assert set(error) == {"code", "message", "detail"}
    assert error["code"] == "NOT_FOUND"


def test_migrated_db_fixture_has_head_schema_and_pragmas(migrated_db):
    """공용 픽스처 자가 점검 — Alembic head · FTS 트리거 3개 · WAL · FK(DoD 3 · 검토 경미 3)."""
    from sqlalchemy import text

    with migrated_db.connect() as conn:
        assert conn.execute(text("PRAGMA journal_mode")).scalar().lower() == "wal"
        assert conn.execute(text("PRAGMA foreign_keys")).scalar() == 1
        triggers = {
            row[0]
            for row in conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'documents_fts_%'")
            )
        }
        assert triggers == {"documents_fts_ai", "documents_fts_ad", "documents_fts_au"}
        assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar()


def test_s74_attempt_on_inactive_document_is_404_without_writes(client, db_session):
    ids = _seed(db_session)
    doc = db_session.get(models.Document, ids["q1_id"])
    doc.is_active = False
    db_session.commit()

    def _counts():
        return tuple(
            db_session.query(m).count()
            for m in (models.Attempt, models.ReviewNote, models.SrsCard)
        )

    before = _counts()
    r = client.post(
        "/api/attempts",
        json={"document_id": ids["q1_id"], "category_id": ids["category_id"], "my_answer": "1", "mode": "quiz"},
    )
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"
    assert _counts() == before

    r = client.post(
        "/api/attempts",
        json={"document_id": ids["q2_id"], "category_id": ids["category_id"], "my_answer": "1", "mode": "quiz"},
    )
    assert r.status_code == 200


def test_s76_study_event_on_inactive_document_is_404_without_writes(client, db_session):
    ids = _seed(db_session)
    cat_id = ids["category_id"]
    doc = db_session.get(models.Document, ids["concept_id"])
    doc.is_active = False
    db_session.commit()

    def _state():
        db_session.expire_all()
        progress = [
            (p.category_id, p.document_id, p.status, p.completed_at)
            for p in db_session.query(models.StudyProgress).all()
        ]
        resume = [
            (r.category_id, r.document_id, r.updated_at) for r in db_session.query(models.ResumePoint).all()
        ]
        return progress, resume

    before = _state()
    for action in ("complete", "position"):
        r = client.post(
            "/api/study/events",
            json={"category_id": cat_id, "document_id": ids["concept_id"], "action": action},
        )
        assert r.status_code == 404, (action, r.text)
        assert r.json()["error"]["code"] == "NOT_FOUND"
        assert _state() == before

    # 활성 문서는 종전대로 204
    r = client.post(
        "/api/study/events",
        json={"category_id": cat_id, "document_id": ids["q1_id"], "action": "complete"},
    )
    assert r.status_code == 204
