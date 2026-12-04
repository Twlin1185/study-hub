"""S62 — 검색 스니펫 정리(`search_service.clean_snippet`) 계약 테스트.

순수 함수 단위(규칙 ①~⑨) + 통합 1건(임시 DB에 이미지 문법이 든 문서를 넣고 `search()`).
"""
from __future__ import annotations

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import models
from database import Base
from services.search_service import clean_snippet, search


def test_image_with_alt_keeps_alt() -> None:
    assert clean_snippet("앞 ![그림 1](images/a.png) 뒤") == "앞 그림 1 뒤"


def test_image_without_alt_becomes_placeholder() -> None:
    assert clean_snippet("앞 ![](images/a.png) 뒤") == "앞 [이미지] 뒤"
    assert clean_snippet('![](a.png "제목")') == "[이미지]"


def test_link_keeps_text_only() -> None:
    assert clean_snippet("[정규형](https://x.y/z) 설명") == "정규형 설명"


def test_cut_tail_image_and_link_removed() -> None:
    assert clean_snippet("본문 …![대체") == "본문 …"
    assert clean_snippet("본문 ![대체](images/a.p") == "본문"
    assert clean_snippet("본문 [글자](https://x.y/z") == "본문 글자"


def test_cut_head_keeps_text() -> None:
    assert clean_snippet("…글자](https://x.y/z) 뒤") == "…글자 뒤"


def test_mid_url_head_cut_fts_style() -> None:
    out = clean_snippet("…ng) <mark>교락법</mark> 은 실험…")
    assert out == "… <mark>교락법</mark> 은 실험…"


def test_mid_url_head_cut_like_style() -> None:
    out = clean_snippet("…s://example.com/uploads/2026/very/long/path/image-0001.png) 교락 설명")
    assert out == "… 교락 설명"


def test_paren_and_hangul_fragments_not_removed() -> None:
    assert clean_snippet("…(최대값) 설명") == "…(최대값) 설명"
    assert clean_snippet("…다) 설명") == "…다) 설명"


def test_tail_cut_url_removed() -> None:
    assert clean_snippet("앞 ![](https://exam…") == "앞"
    assert clean_snippet("앞 [글자](https://exam…") == "앞 글자"


def test_mark_inside_url_vanishes_with_url() -> None:
    out = clean_snippet("[글자](https://x.y/<mark>정규</mark>형) 뒤")
    assert out == "글자 뒤"
    out = clean_snippet("![](images/<mark>abc</mark>.png) 뒤")
    assert out == "[이미지] 뒤"


def test_mark_in_alt_and_text_preserved() -> None:
    assert clean_snippet("[<mark>정규</mark>형](u)") == "<mark>정규</mark>형"
    assert clean_snippet("![<mark>대체</mark>](u)") == "<mark>대체</mark>"


def test_heading_quote_fence_markers_removed() -> None:
    assert clean_snippet("## 제목 글자") == "제목 글자"
    assert clean_snippet("> 인용 글자") == "인용 글자"
    assert clean_snippet(":::note 주의\n본문") == "주의 본문"
    assert clean_snippet("앞\n### 소제목\n뒤") == "앞 소제목 뒤"


def test_emphasis_removed_but_single_star_underscore_dollar_kept() -> None:
    assert clean_snippet("**굵게** __밑줄__ ~~취소~~ `코드`") == "굵게 밑줄 취소 코드"
    assert clean_snippet("a * b _c_ $x$") == "a * b _c_ $x$"


def test_backslash_escape_removed() -> None:
    assert clean_snippet(r"\[대괄호\] \*별\* \!느낌표") == "[대괄호] *별* !느낌표"


def test_whitespace_collapsed() -> None:
    assert clean_snippet("  가\n\n  나\t다  ") == "가 나 다"


def test_unbalanced_marks_all_dropped() -> None:
    assert clean_snippet("가 <mark>나 다") == "가 나 다"
    assert clean_snippet("가 나</mark> 다") == "가 나 다"
    assert clean_snippet("<mark>가<mark>나</mark></mark>") == "가나"
    assert clean_snippet("</mark>가<mark>") == "가"


def test_balanced_marks_restored() -> None:
    assert clean_snippet("**<mark>가</mark>** 나 <mark>다</mark>") == (
        "<mark>가</mark> 나 <mark>다</mark>"
    )


def test_plain_sentence_unchanged_and_empty() -> None:
    assert clean_snippet("일반 문장입니다.") == "일반 문장입니다."
    assert clean_snippet("") == ""
    assert clean_snippet("![](a.png)").strip() != ""
    assert clean_snippet("   ") == ""


def test_search_snippet_has_no_image_syntax() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    try:
        session.execute(
            text(
                "CREATE VIRTUAL TABLE documents_fts USING fts5("
                "title, content, explanation, content='documents', "
                "content_rowid='id', tokenize='trigram')"
            )
        )
        doc = models.Document(
            doc_no="C-S62-1",
            type="concept",
            title="정규화",
            content="앞 문장 정규화 개념 ![](images/abc.png) 그림 설명 ![도표](images/d.png) 끝",
            is_active=True,
        )
        session.add(doc)
        session.commit()
        session.execute(
            text(
                "INSERT INTO documents_fts(rowid, title, content, explanation) "
                "VALUES (:id, :t, :c, '')"
            ),
            {"id": doc.id, "t": doc.title, "c": doc.content},
        )
        session.commit()

        items, total = search(session, q="정규화")
        assert total == 1
        snippet = items[0]["snippet"]
        assert "](" not in snippet and "![" not in snippet
        assert "정규화" in snippet
    finally:
        session.close()
        engine.dispose()
