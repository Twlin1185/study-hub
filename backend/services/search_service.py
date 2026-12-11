"""전문 검색 (F12) — FTS5 가상 테이블(documents_fts) 조회 + 스니펫.

불변 규칙: 정답(answer)은 절대 노출하지 않는다 — title/content/explanation만 인덱싱
(explanation 스니펫은 검색 결과 맥락이므로 허용 — 설계 §4.9).

S9(M6 이월 ①, 설계 §4.12): documents_fts는 `tokenize='trigram'`으로 재구축됐다(Alembic
70c7e667765f) — "제3정규형" 본문이 "정규형" 질의에 매칭되는 부분어 recall을 위해서다.
trigram은 3자 미만 토큰을 인덱싱하지 못하므로, 질의 토큰 중 **3자 이상만 MATCH에
사용**한다. API 계약(GET /api/search 요청·응답)은 그대로다.

[S74] 의미 = 모든 토큰이 title·content·explanation(FTS 색인 열과 같은 3열) 중 어딘가에
들어 있다(토큰 간 AND). 3자 이상 토큰 ≥ 1개면 그 토큰들은 MATCH, 2자 이하 토큰은 같은 SQL의
WHERE에 LIKE 후필터로 건다. 전 토큰이 2자 이하면(예: "DB 키") 토큰마다 3열 LIKE를 AND로
연결한 LIKE 폴백. answer·explanation_extra는 어느 경로에서도 보지 않는다. 토큰 0개 = 빈 결과.
[S76] 토큰은 중복 제거 뒤 앞 64개만(초과분 무시).
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.orm import Session

SNIPPET_TOKENS = 10  # FTS snippet() 주변 토큰 수
MIN_TRIGRAM_TOKEN_LEN = 3  # trigram이 인덱싱 가능한 최소 토큰 길이
LIKE_SNIPPET_WINDOW = 60  # LIKE 폴백 스니펫 좌우 글자 수(대략)
# [S76] 질의 토큰 상한 — 토큰마다 AND 절이 붙어 SQLite 식 깊이 1000을 넘지 않게(실측 경계 700~1000)
MAX_QUERY_TOKENS = 64


def _quote_token(token: str) -> str:
    """FTS5 특수문자(콜론·하이픈 등) 오작동 방지를 위해 토큰마다 큰따옴표로 감싼다."""
    escaped = token.replace('"', '""')
    return f'"{escaped}"'


def _tokens(q: str) -> List[str]:
    tokens = [t for t in re.split(r"\s+", q.strip()) if t]
    return list(dict.fromkeys(tokens))[:MAX_QUERY_TOKENS]


def _build_match_query(q: str) -> str:
    """3자 이상 토큰만 MATCH 절에 사용 — trigram은 그보다 짧은 토큰을 인덱싱하지 않는다."""
    long_tokens = [t for t in _tokens(q) if len(t) >= MIN_TRIGRAM_TOKEN_LEN]
    if not long_tokens:
        return ""
    return " ".join(_quote_token(t) for t in long_tokens)


def _like_clauses(tokens: List[str], params: dict) -> str:
    """토큰마다 3열(title·content·explanation) LIKE OR 절 — 전부 AND. 앞에 ` AND `가 붙는다."""
    parts = []
    for i, token in enumerate(tokens):
        params[f"s{i}"] = f"%{escape_like(token)}%"
        parts.append(
            f" AND (d.title LIKE :s{i} ESCAPE '\\' OR d.content LIKE :s{i} ESCAPE '\\'"
            f" OR d.explanation LIKE :s{i} ESCAPE '\\')"
        )
    return "".join(parts)


_MARK_OPEN = "\x01"
_MARK_CLOSE = "\x02"
_ESCAPE_RE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|<>~$:])")
_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_TAIL_IMAGE_RE = re.compile(r"!\[[^\]]*(?:\]\([^)]*)?$")  # 끝에서 끊긴 `![…` · `![…](주소`
_TAIL_LINK_RE = re.compile(r"\[([^\[\]]*)\]\([^)]*$")  # 끝에서 끊긴 `[글자](주소`
_HEAD_CUT_RE = re.compile(r"\]\([^)]*\)")  # 앞에서 끊긴 `…글자](주소)`
# URL 한가운데에서 잘려 시작한 조각 `…ng) ` — 머리(선행 `…` 허용)부터 첫 `)`까지가 공백·`(` 없이 이어진다.
_HEAD_URL_TAIL_RE = re.compile(r"^(…?)([^\s()]+)\)")
_URL_EXT_TAIL_RE = re.compile(r"(?:png|jpe?g|gif|webp|svg|pdf)$", re.IGNORECASE)
_SHORT_ASCII_RE = re.compile(r"^[A-Za-z]{2,4}$")


def _drop_url_tail(m: "re.Match[str]") -> str:
    fragment = m.group(2).replace(_MARK_OPEN, "").replace(_MARK_CLOSE, "")
    looks_like_url = (
        "/" in fragment
        or "." in fragment
        or _URL_EXT_TAIL_RE.search(fragment) is not None
        or _SHORT_ASCII_RE.match(fragment) is not None
    )
    return m.group(1) if looks_like_url else m.group(0)


_HEADING_RE =re.compile(r"^[ \t]{0,3}#{1,6}[ \t]+", re.MULTILINE)
_QUOTE_RE = re.compile(r"^[ \t]{0,3}>+[ \t]?", re.MULTILINE)
_FENCE_RE = re.compile(r"^[ \t]*:{3,}[ \t]*[\w-]*", re.MULTILINE)


def clean_snippet(snippet: str) -> str:
    """스니펫의 마크다운 기호를 걷어낸 평문 + `<mark>` 하이라이트로 정리한다(S62 · 설계 §4.9).

    `<mark>` 표식은 내부 문자 2개로 바꿔 두었다가 끝에서 복원한다 — 여닫음 수·순서가
    어긋나면 표식을 전부 버린다(깨진 태그를 내보내지 않는다).
    """
    if not snippet:
        return ""
    s = snippet.replace(_MARK_OPEN, "").replace(_MARK_CLOSE, "")
    s = s.replace("<mark>", _MARK_OPEN).replace("</mark>", _MARK_CLOSE)  # ①
    s = _ESCAPE_RE.sub(r"\1", s)  # ②

    def _image(m: "re.Match[str]") -> str:  # ③
        alt = m.group(1)
        visible = alt.replace(_MARK_OPEN, "").replace(_MARK_CLOSE, "").strip()
        return alt if visible else "[이미지]"

    s = _IMAGE_RE.sub(_image, s)
    s = _LINK_RE.sub(r"\1", s)  # ④
    s = _TAIL_IMAGE_RE.sub("", s)  # ⑤
    s = _TAIL_LINK_RE.sub(r"\1", s)
    s = _HEAD_CUT_RE.sub("", s)
    s = _HEAD_URL_TAIL_RE.sub(_drop_url_tail, s)
    s = _HEADING_RE.sub("", s)  # ⑥
    s = _QUOTE_RE.sub("", s)
    s = _FENCE_RE.sub("", s)
    for token in ("**", "__", "~~", "`"):  # ⑦
        s = s.replace(token, "")
    s = re.sub(r"\s+", " ", s).strip()  # ⑧

    depth = 0  # ⑨
    valid = True
    for ch in s:
        if ch == _MARK_OPEN:
            depth += 1
            if depth > 1:
                valid = False
                break
        elif ch == _MARK_CLOSE:
            depth -= 1
            if depth < 0:
                valid = False
                break
    if not valid or depth != 0:
        return s.replace(_MARK_OPEN, "").replace(_MARK_CLOSE, "")
    return s.replace(_MARK_OPEN, "<mark>").replace(_MARK_CLOSE, "</mark>")


def escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _plain_snippet(
    title: str, content: Optional[str], explanation: Optional[str], tokens: List[str]
) -> str:
    """LIKE 폴백용 "단순 발췌" — 하이라이트 없이 매칭 지점 주변만 잘라 보여준다.

    원천 필드 = 본문 → 해설 → 제목 순으로 토큰이 처음 나오는 필드, 그 필드에서 가장 앞에 나오는
    토큰 위치 기준 좌우 `LIKE_SNIPPET_WINDOW` 발췌. 어디에도 없으면 본문(없으면 제목) 앞 120자.
    """
    needles = [t.lower() for t in tokens if t]
    for source in (content or "", explanation or "", title or ""):
        lowered = source.lower()
        hits = [(lowered.find(n), n) for n in needles]
        hits = [h for h in hits if h[0] != -1]
        if not hits:
            continue
        idx, needle = min(hits, key=lambda h: h[0])
        start = max(0, idx - LIKE_SNIPPET_WINDOW)
        end = min(len(source), idx + len(needle) + LIKE_SNIPPET_WINDOW)
        prefix = "…" if start > 0 else ""
        suffix = "…" if end < len(source) else ""
        return f"{prefix}{source[start:end]}{suffix}"

    source = content or title or ""
    excerpt = source[: LIKE_SNIPPET_WINDOW * 2]
    return excerpt + ("…" if len(source) > len(excerpt) else "")


def _search_like_fallback(
    db: Session, *, tokens: List[str], doc_type: Optional[str], page: int, size: int
) -> Tuple[List[dict], int]:
    """전 토큰이 2자 이하일 때 3열 LIKE 폴백(토큰 AND · 최신순 정렬, 설계 §4.12)."""
    type_filter = "AND d.type = :doc_type" if doc_type else ""
    params: dict = {"size": size, "offset": (page - 1) * size}
    if doc_type:
        params["doc_type"] = doc_type
    like_where = _like_clauses(tokens, params)

    count_row = db.execute(
        text(
            f"""
            SELECT COUNT(*)
            FROM documents d
            WHERE d.is_active = 1 {type_filter}{like_where}
            """
        ),
        params,
    ).first()
    total = count_row[0] if count_row else 0
    if total == 0:
        return [], 0

    rows = db.execute(
        text(
            f"""
            SELECT d.id AS document_id, d.doc_no AS doc_no, d.type AS type,
                   d.title AS title, d.content AS content, d.explanation AS explanation
            FROM documents d
            WHERE d.is_active = 1 {type_filter}{like_where}
            ORDER BY d.id DESC
            LIMIT :size OFFSET :offset
            """
        ),
        params,
    ).all()

    items = [
        {
            "document_id": row.document_id,
            "doc_no": row.doc_no,
            "type": row.type,
            "title": row.title,
            "snippet": clean_snippet(
                _plain_snippet(row.title, row.content, row.explanation, tokens)
            ),
        }
        for row in rows
    ]
    return items, total


def search(
    db: Session, *, q: str, doc_type: Optional[str] = None, page: int = 1, size: int = 20
) -> Tuple[List[dict], int]:
    tokens = _tokens(q)
    if not tokens:
        return [], 0
    match_query = _build_match_query(q)
    if not match_query:
        return _search_like_fallback(db, tokens=tokens, doc_type=doc_type, page=page, size=size)

    short_tokens = [t for t in tokens if len(t) < MIN_TRIGRAM_TOKEN_LEN]
    type_filter = "AND d.type = :doc_type" if doc_type else ""
    params: dict = {"match_query": match_query, "size": size, "offset": (page - 1) * size}
    if doc_type:
        params["doc_type"] = doc_type
    like_where = _like_clauses(short_tokens, params)

    count_row = db.execute(
        text(
            f"""
            SELECT COUNT(*)
            FROM documents_fts
            JOIN documents d ON d.id = documents_fts.rowid
            WHERE documents_fts MATCH :match_query AND d.is_active = 1 {type_filter}{like_where}
            """
        ),
        params,
    ).first()
    total = count_row[0] if count_row else 0
    if total == 0:
        return [], 0

    rows = db.execute(
        text(
            f"""
            SELECT
                d.id AS document_id,
                d.doc_no AS doc_no,
                d.type AS type,
                d.title AS title,
                snippet(documents_fts, 0, '<mark>', '</mark>', '…', {SNIPPET_TOKENS}) AS title_snippet,
                snippet(documents_fts, 1, '<mark>', '</mark>', '…', {SNIPPET_TOKENS}) AS content_snippet,
                snippet(documents_fts, 2, '<mark>', '</mark>', '…', {SNIPPET_TOKENS}) AS explanation_snippet,
                bm25(documents_fts) AS rank
            FROM documents_fts
            JOIN documents d ON d.id = documents_fts.rowid
            WHERE documents_fts MATCH :match_query AND d.is_active = 1 {type_filter}{like_where}
            ORDER BY rank
            LIMIT :size OFFSET :offset
            """
        ),
        params,
    ).all()

    items = []
    for row in rows:
        # 실제로 하이라이트(<mark>)된 필드를 우선 노출 — 본문 > 해설 > 제목 순
        snippet = row.content_snippet
        for candidate in (row.content_snippet, row.explanation_snippet, row.title_snippet):
            if candidate and "<mark>" in candidate:
                snippet = candidate
                break
        items.append(
            {
                "document_id": row.document_id,
                "doc_no": row.doc_no,
                "type": row.type,
                "title": row.title,
                "snippet": clean_snippet(snippet or ""),
            }
        )
    return items, total
