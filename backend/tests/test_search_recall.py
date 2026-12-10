"""[S74] 검색 recall — 토큰 전부 AND · 3자 이상 = FTS MATCH · 2자 이하 = LIKE 후필터."""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import models
from database import Base
from services.search_service import search


@pytest.fixture()
def session():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    s = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    s.execute(
        text(
            "CREATE VIRTUAL TABLE documents_fts USING fts5("
            "title, content, explanation, content='documents', "
            "content_rowid='id', tokenize='trigram')"
        )
    )
    yield s
    s.close()
    engine.dispose()


def _add(s, no, title="제목", content="", explanation="", answer=None, active=True):
    doc = models.Document(
        doc_no=no, type="concept", title=title, content=content,
        explanation=explanation, answer=answer, is_active=active,
    )
    s.add(doc)
    s.commit()
    s.execute(
        text(
            "INSERT INTO documents_fts(rowid, title, content, explanation) "
            "VALUES (:id, :t, :c, :e)"
        ),
        {"id": doc.id, "t": title, "c": content, "e": explanation},
    )
    s.commit()
    return doc.id


def test_long_and_short_token_both_required(session):
    only_long = _add(session, "C1", content="정규화 개념")
    both = _add(session, "C2", content="DB 정규화 개념")
    items, total = search(session, q="DB 정규화")
    assert [i["document_id"] for i in items] == [both]
    assert total == len(items) == 1
    assert only_long not in [i["document_id"] for i in items]


def test_short_token_matches_explanation_only(session):
    doc = _add(session, "C1", content="정규화 개념", explanation="DB 설명")
    items, total = search(session, q="DB 정규화")
    assert [i["document_id"] for i in items] == [doc] and total == 1


def test_all_short_tokens_and_semantics(session):
    far = _add(session, "C1", content="DB 는 아주 긴 문장 뒤에 키 가 있다")
    one = _add(session, "C2", content="DB 만 있다")
    items, total = search(session, q="DB 키")
    assert [i["document_id"] for i in items] == [far] and total == 1
    assert one not in [i["document_id"] for i in items]


def test_like_fallback_matches_explanation_with_explanation_snippet(session):
    _add(session, "C1", title="제목", content="본문에는 없음", explanation="앞부분 " + "가" * 100 + " XY 위치 " + "나" * 100)
    items, total = search(session, q="XY")
    assert total == 1
    assert "XY" in items[0]["snippet"]
    assert "본문에는" not in items[0]["snippet"]


def test_wildcards_are_literal(session):
    _add(session, "C1", content="가격 500 원")
    _add(session, "C2", content="axb 형태")
    pct = _add(session, "C3", content="할인 5% 적용")
    under = _add(session, "C4", content="변수 a_b 사용")
    assert [i["document_id"] for i in search(session, q="5%")[0]] == [pct]
    assert [i["document_id"] for i in search(session, q="a_b")[0]] == [under]
    assert search(session, q="%")[1] == 1  # '%'는 글자 그대로 — '5%' 문서만


def test_answer_only_short_token_does_not_match(session):
    _add(session, "C1", content="본문", explanation="해설", answer="ZQ")
    assert search(session, q="ZQ") == ([], 0)


def test_inactive_excluded(session):
    _add(session, "C1", content="DB 정규화", active=False)
    assert search(session, q="DB 정규화") == ([], 0)
    assert search(session, q="DB") == ([], 0)


@pytest.mark.parametrize("q", ["", "   ", "\t\n"])
def test_blank_query_is_empty(session, q):
    _add(session, "C1", content="DB 정규화")
    assert search(session, q=q) == ([], 0)
