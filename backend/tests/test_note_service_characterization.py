"""stage-71 V-0(PR-A) — `routers/notes.py` 7 엔드포인트 특성 고정(PR-I `note_service.py` 이동 전 현행 동작).

운영 코드 0줄 · 현행 코드에서 전건 통과. 모두 공개 동작(HTTP 상태·`error.detail.reason`·응답 모양)에만 단언해 PR-I의 이동이
이 파일을 **수정 없이** 통과해야 한다(라우터는 얇아지고 로직은 서비스로 가지만 외부 계약은 무변).

기존 테스트가 이미 고정하는 것(갈음 — 여기서 다시 쓰지 않는다):
  - 복제 `POST /{id}/duplicate` = `test_notes_duplicate.py`(제목 규칙·본문 복사·원본 무변·삭제/없는 id 404·누적)
  - 복원 `POST /{id}/restore` 왕복·멱등·없는 id 404 + 휴지통 목록 `GET /api/trash/notes`(`_list_notes(inactive_only)`) = `test_trash.py`

이 파일이 새로 고정하는 것: 생성·조회·수정의 **검증 오류(`reason`·상태 코드)** · 목록(페이지네이션·검색·`include_inactive`·정렬·
발췌) · 삭제(소프트 삭제·멱등·물리 삭제 0).
"""
from __future__ import annotations

import datetime as dt

import pytest

import models

NOTE_KEYS = {"id", "title", "content_blocks", "content", "blocks_version", "is_active", "created_at", "updated_at"}
LIST_ITEM_KEYS = {"id", "title", "excerpt", "blocks_version", "is_active", "created_at", "updated_at"}
FORMAT_ERROR_MESSAGE = "노트 내용을 저장할 수 없습니다(형식 오류) — 새로고침 후 다시 시도해 주세요"


def _blocks(text: str = "hello", version: int = 1) -> dict:
    return {"version": version, "blocks": [{"type": "paragraph", "text": text}]}


def _create(client, title: str = "제목", content: str = "hello", blocks=None) -> dict:
    resp = client.post(
        "/api/notes",
        json={"title": title, "content_blocks": blocks if blocks is not None else _blocks(content), "content": content},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _stamp(db_session, note_id: int, when: dt.datetime) -> None:
    """`updated_at`을 값으로 고정한다(`updated_at` 서버 기본값이 초 단위라 정렬 단언이 타이밍에 기대지 않게)."""
    db_session.query(models.Note).filter(models.Note.id == note_id).update({"updated_at": when})
    db_session.commit()


def _reason(resp) -> str:
    body = resp.json()
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message", "detail"}  # 설계 §3 에러 포맷
    assert body["error"]["code"] == "VALIDATION_ERROR"
    return body["error"]["detail"]["reason"]


# ===========================================================================
# 생성 POST /api/notes
# ===========================================================================
def test_create_returns_full_note_out_and_derives_blocks_version(client):
    note = _create(client, title="노트", content="본문", blocks=_blocks("본문", version=3))
    assert set(note) == NOTE_KEYS
    assert note["title"] == "노트" and note["content"] == "본문" and note["is_active"] is True
    assert note["blocks_version"] == 3 and note["content_blocks"] == _blocks("본문", version=3)  # 서버는 블록을 변형하지 않는다
    assert note["created_at"] and note["updated_at"]


def test_create_title_defaults_to_empty_and_accepts_exactly_200_chars(client):
    resp = client.post("/api/notes", json={"content_blocks": _blocks(), "content": "x"})
    assert resp.status_code == 200 and resp.json()["title"] == ""
    assert _create(client, title="가" * 200)["title"] == "가" * 200


def test_create_rejects_title_over_200_before_other_checks(client):
    resp = client.post("/api/notes", json={"title": "가" * 201})  # 블록·본문도 없지만 제목 검사가 먼저
    assert resp.status_code == 422 and _reason(resp) == "title_too_long"
    assert resp.json()["error"]["message"] == "제목이 너무 깁니다(200자 이하)"


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "t"},
        {"title": "t", "content": "x"},
        {"title": "t", "content_blocks": {"version": 1, "blocks": []}},
        {"title": "t", "content_blocks": None, "content": "x"},
        {"title": "t", "content_blocks": {"version": 1, "blocks": []}, "content": None},
    ],
)
def test_create_requires_blocks_and_projection_together(client, payload):
    resp = client.post("/api/notes", json=payload)
    assert resp.status_code == 422 and _reason(resp) == "projection_required"
    assert resp.json()["error"]["message"] == "노트 내용과 미리보기 텍스트는 함께 저장해야 합니다"


@pytest.mark.parametrize(
    "blocks",
    [
        "문자열",
        ["list"],
        42,
        {"blocks": []},  # version 없음
        {"version": 0, "blocks": []},
        {"version": -1, "blocks": []},
        {"version": True, "blocks": []},  # bool은 정수가 아니다
        {"version": "1", "blocks": []},
        {"version": 1.0, "blocks": []},
        {"version": 1},  # blocks 없음
        {"version": 1, "blocks": {}},
        {"version": 1, "blocks": "x"},
    ],
)
def test_create_rejects_malformed_block_shapes(client, blocks):
    resp = client.post("/api/notes", json={"title": "t", "content_blocks": blocks, "content": "x"})
    assert resp.status_code == 422 and _reason(resp) == "blocks_invalid"
    assert resp.json()["error"]["message"] == FORMAT_ERROR_MESSAGE


def test_create_shallow_validation_does_not_inspect_block_internals(client):
    note = _create(client, blocks={"version": 1, "blocks": [123, "x", None, {"anything": ["goes"]}]})
    assert note["content_blocks"]["blocks"] == [123, "x", None, {"anything": ["goes"]}]


def test_create_size_limits_content_over_200000_and_serialized_blocks_over_1000000(client):
    too_long_content = client.post(
        "/api/notes", json={"title": "t", "content_blocks": _blocks(), "content": "가" * 200_001}
    )
    assert too_long_content.status_code == 422 and _reason(too_long_content) == "too_large"
    assert too_long_content.json()["error"]["message"] == "노트가 너무 큽니다 — 내용을 나눠 주세요"

    huge_blocks = {"version": 1, "blocks": [{"type": "paragraph", "text": "x" * 1_000_100}]}
    too_big_blocks = client.post("/api/notes", json={"title": "t", "content_blocks": huge_blocks, "content": "x"})
    assert too_big_blocks.status_code == 422 and _reason(too_big_blocks) == "too_large"

    assert client.get("/api/notes").json()["total"] == 0  # 거부된 요청은 아무것도 저장하지 않는다


def test_create_accepts_content_of_exactly_200000_chars(client):
    note = _create(client, content="a" * 200_000, blocks=_blocks("a"))
    assert len(note["content"]) == 200_000


# ===========================================================================
# 조회 GET /api/notes/{id}
# ===========================================================================
def test_get_returns_note_and_404_for_missing_id(client):
    created = _create(client, title="조회")
    got = client.get(f"/api/notes/{created['id']}")
    assert got.status_code == 200 and got.json() == created

    missing = client.get("/api/notes/999999")
    assert missing.status_code == 404
    body = missing.json()["error"]
    assert body["code"] == "NOT_FOUND" and body["message"] == "노트를 찾을 수 없습니다"


def test_get_still_returns_a_soft_deleted_note_with_inactive_flag(client):
    created = _create(client)
    client.delete(f"/api/notes/{created['id']}")
    got = client.get(f"/api/notes/{created['id']}")
    assert got.status_code == 200 and got.json()["is_active"] is False


# ===========================================================================
# 수정 PATCH /api/notes/{id}
# ===========================================================================
def test_patch_title_only_keeps_body_and_returns_note_out(client):
    created = _create(client, title="전", content="본문")
    resp = client.patch(f"/api/notes/{created['id']}", json={"title": "후"})
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == NOTE_KEYS and body["title"] == "후"
    assert body["content"] == "본문" and body["content_blocks"] == created["content_blocks"]


def test_patch_blocks_and_content_together_replaces_both_and_blocks_version(client):
    created = _create(client, content="old", blocks=_blocks("old", version=1))
    resp = client.patch(
        f"/api/notes/{created['id']}", json={"content_blocks": _blocks("new", version=2), "content": "new"}
    )
    body = resp.json()
    assert resp.status_code == 200 and body["content"] == "new" and body["blocks_version"] == 2
    assert body["content_blocks"] == _blocks("new", version=2) and body["title"] == "제목"


@pytest.mark.parametrize("payload", [{"content": "only text"}, {"content_blocks": {"version": 1, "blocks": []}}])
def test_patch_requires_blocks_and_content_together(client, payload):
    created = _create(client, content="keep")
    resp = client.patch(f"/api/notes/{created['id']}", json=payload)
    assert resp.status_code == 422 and _reason(resp) == "projection_required"
    assert client.get(f"/api/notes/{created['id']}").json()["content"] == "keep"  # 거부 = 무변


def test_patch_rejects_malformed_blocks_and_oversize_without_changing_the_note(client):
    created = _create(client, title="원본", content="keep")
    nid = created["id"]
    bad_shape = client.patch(
        f"/api/notes/{nid}", json={"content_blocks": {"version": 0, "blocks": []}, "content": "x"}
    )
    assert bad_shape.status_code == 422 and _reason(bad_shape) == "blocks_invalid"
    too_big = client.patch(f"/api/notes/{nid}", json={"content_blocks": _blocks(), "content": "가" * 200_001})
    assert too_big.status_code == 422 and _reason(too_big) == "too_large"
    assert client.get(f"/api/notes/{nid}").json()["content"] == "keep"


def test_patch_title_over_200_is_rejected_and_null_title_becomes_empty(client):
    created = _create(client, title="유지")
    nid = created["id"]
    too_long = client.patch(f"/api/notes/{nid}", json={"title": "가" * 201})
    assert too_long.status_code == 422 and _reason(too_long) == "title_too_long"
    assert client.get(f"/api/notes/{nid}").json()["title"] == "유지"
    nulled = client.patch(f"/api/notes/{nid}", json={"title": None})
    assert nulled.status_code == 200 and nulled.json()["title"] == ""  # 명시적 null = 빈 제목


def test_patch_empty_body_is_a_noop_200_and_missing_id_is_404(client):
    created = _create(client)
    noop = client.patch(f"/api/notes/{created['id']}", json={})
    assert noop.status_code == 200 and noop.json()["title"] == created["title"]
    assert client.patch("/api/notes/999999", json={"title": "x"}).status_code == 404


def test_patch_refreshes_updated_at_and_moves_note_to_the_top_of_the_ordering(client, db_session):
    first = _create(client, title="first")
    second = _create(client, title="second")
    _stamp(db_session, first["id"], dt.datetime(2020, 1, 1))  # 서버 기본값은 초 단위라 순서를 값으로 고정한다
    _stamp(db_session, second["id"], dt.datetime(2021, 1, 1))
    assert [n["id"] for n in client.get("/api/notes").json()["items"]] == [second["id"], first["id"]]
    patched = client.patch(f"/api/notes/{first['id']}", json={"title": "first!"}).json()
    assert dt.datetime.fromisoformat(patched["updated_at"]) > dt.datetime(2025, 1, 1)  # onupdate(불변 규칙 6)
    items = client.get("/api/notes").json()["items"]
    assert [n["id"] for n in items] == [first["id"], second["id"]]


# ===========================================================================
# 목록 GET /api/notes
# ===========================================================================
def test_list_envelope_item_shape_and_defaults(client):
    _create(client, title="하나", content="본문   여러\n줄")
    body = client.get("/api/notes").json()
    assert set(body) == {"items", "total", "page", "size"}
    assert (body["total"], body["page"], body["size"]) == (1, 1, 50)
    item = body["items"][0]
    assert set(item) == LIST_ITEM_KEYS  # content_blocks·content 원문은 목록에 싣지 않는다
    assert item["excerpt"] == "본문 여러 줄"  # 연속 공백·개행을 하나로 접는다


def test_list_excerpt_is_truncated_to_200_chars(client):
    _create(client, content="가" * 500)
    assert client.get("/api/notes").json()["items"][0]["excerpt"] == "가" * 200


def test_list_pagination_and_bounds(client, db_session):
    ids = []
    for i in range(3):
        ids.append(_create(client, title=f"n{i}")["id"])
        _stamp(db_session, ids[-1], dt.datetime(2022, 1, 1 + i))
    page1 = client.get("/api/notes", params={"size": 2, "page": 1}).json()
    page2 = client.get("/api/notes", params={"size": 2, "page": 2}).json()
    assert page1["total"] == page2["total"] == 3 and (page1["page"], page1["size"]) == (1, 2)
    assert [n["id"] for n in page1["items"]] == [ids[2], ids[1]]  # updated_at 내림차순
    assert [n["id"] for n in page2["items"]] == [ids[0]]
    assert client.get("/api/notes", params={"page": 3, "size": 2}).json()["items"] == []
    for params in ({"page": 0}, {"size": 0}, {"size": 201}):
        assert client.get("/api/notes", params=params).status_code == 422
    assert client.get("/api/notes", params={"size": 200}).status_code == 200


def test_list_search_matches_title_or_content_and_blank_query_is_ignored(client):
    _create(client, title="알파 노트", content="내용 하나")
    _create(client, title="베타", content="특별한 단어 감마")
    assert [n["title"] for n in client.get("/api/notes", params={"q": "알파"}).json()["items"]] == ["알파 노트"]
    assert [n["title"] for n in client.get("/api/notes", params={"q": "감마"}).json()["items"]] == ["베타"]
    assert client.get("/api/notes", params={"q": "없는말"}).json()["total"] == 0
    assert client.get("/api/notes", params={"q": "   "}).json()["total"] == 2  # 공백뿐 = 검색 없음


def test_list_excludes_deleted_by_default_and_include_inactive_returns_mixed(client):
    keep = _create(client, title="유지")
    gone = _create(client, title="삭제")
    client.delete(f"/api/notes/{gone['id']}")
    default = client.get("/api/notes").json()
    assert [n["id"] for n in default["items"]] == [keep["id"]] and default["total"] == 1
    mixed = client.get("/api/notes", params={"include_inactive": "true"}).json()
    assert {n["id"]: n["is_active"] for n in mixed["items"]} == {keep["id"]: True, gone["id"]: False}
    assert mixed["total"] == 2


# ===========================================================================
# 삭제 DELETE /api/notes/{id} — 소프트 삭제(불변 규칙 3)
# ===========================================================================
def test_delete_is_soft_idempotent_and_never_physical(client, db_session):
    created = _create(client, title="지울 노트")
    nid = created["id"]
    first = client.delete(f"/api/notes/{nid}")
    assert first.status_code == 200 and first.json()["is_active"] is False and set(first.json()) == NOTE_KEYS
    again = client.delete(f"/api/notes/{nid}")  # 재삭제 멱등
    assert again.status_code == 200 and again.json()["is_active"] is False

    db_session.expire_all()
    row = db_session.get(models.Note, nid)
    assert row is not None and row.is_active == 0  # 행은 남는다(물리 삭제 0)
    assert row.title == "지울 노트"  # 내용 보존 — 휴지통 복원 대상


def test_delete_missing_id_is_404(client):
    resp = client.delete("/api/notes/999999")
    assert resp.status_code == 404 and resp.json()["error"]["message"] == "노트를 찾을 수 없습니다"


def test_s74_list_search_treats_like_wildcards_literally(client):
    _create(client, title="가격", content="합계 500 원")
    _create(client, title="변수", content="axb 와 같다")
    _create(client, title="퍼센트", content="할인 50% 적용")
    _create(client, title="밑줄", content="이름 a_b 형식")
    assert [n["title"] for n in client.get("/api/notes", params={"q": "50%"}).json()["items"]] == ["퍼센트"]
    assert [n["title"] for n in client.get("/api/notes", params={"q": "a_b"}).json()["items"]] == ["밑줄"]
