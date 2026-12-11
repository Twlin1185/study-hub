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


# ---------------------------------------------------------------------------
# [S76] 토큰 상한 — 중복 제거 뒤 앞 64개
# ---------------------------------------------------------------------------
_ALNUM = "abcdefghijklmnopqrstuvwxyz0123456789"


def _distinct_short(n: int) -> list:
    """서로 다른 2자 토큰 n개(영숫자 36 × 36 = 1296 조합 중 앞 n개)."""
    return [_ALNUM[i // 36] + _ALNUM[i % 36] for i in range(n)]


def test_s76_tokens_dedupe_and_cap():
    from services.search_service import MAX_QUERY_TOKENS, _tokens

    assert _tokens("a a b a") == ["a", "b"]
    many = [f"t{i:03d}" for i in range(100)]
    got = _tokens(" ".join(many))
    assert len(got) == MAX_QUERY_TOKENS == 64
    assert got == many[:64]


@pytest.mark.parametrize(
    "q",
    [
        " ".join(_distinct_short(1000)),  # 서로 다른 2자 토큰 1000개 = LIKE 폴백 경로
        " ".join(f"abc{i:04d}" for i in range(1000)) + " zz",  # 3자 이상 1000개 + 2자 1개 = MATCH + 후필터 경로
        "abcd " + " ".join(_distinct_short(1000)),  # 3자 이상 1개 + 2자 1000개 = MATCH 후필터 LIKE 절 1000개(상한 없으면 식 깊이 초과)
    ],
    ids=[
        "short_1000_like_fallback",
        "long_1000_plus_short_match_postfilter",
        "long_1_plus_short_1000_match_postfilter",
    ],
)
def test_s76_many_distinct_tokens_no_error(session, q):
    _add(session, "C1", content="아무 내용")
    items, total = search(session, q=q)  # 예외 없이 반환(결과 수는 무관)
    assert total == len(items)


def test_s76_tokens_beyond_cap_are_ignored(session):
    first64 = _distinct_short(64)
    doc = _add(session, "C1", content=" ".join(first64))
    items, total = search(session, q=" ".join(first64 + ["!!"]))  # 65번째 토큰은 문서에 없음 — 무시
    assert [i["document_id"] for i in items] == [doc] and total == 1
