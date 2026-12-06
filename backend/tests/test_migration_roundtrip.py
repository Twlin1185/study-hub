"""FB-42 — Alembic downgrade 왕복에서 `documents` FTS 트리거 3개가 보존되는지 (stage-65 §2 F).

head → 630a4c2531e8(s35 블록 3컬럼 제거) → 70c7e667765f(s28 style 제거) → head 를 **자체 임시
파일 DB**에서 돌린다(공용 `migrated_db` 템플릿을 오염시키지 않는다 · 실 `study.db` 무접촉 —
`conftest.run_alembic`이 대상 경로를 단언한다).
"""
import sqlite3

TRIGGERS = {"documents_fts_ai", "documents_fts_ad", "documents_fts_au"}
BLOCK_COLUMNS = {"content_blocks", "explanation_blocks", "blocks_version"}

REV_BEFORE_S35 = "630a4c2531e8"  # = 9b1e0f7c4a2d의 부모
REV_BEFORE_S28 = "70c7e667765f"  # = a1c9f3d8e421의 부모


def _inspect(db_file):
    conn = sqlite3.connect(str(db_file))
    try:
        triggers = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='documents'"
            )
        }
        columns = {r[1] for r in conn.execute("PRAGMA table_info(documents)")}
        return triggers, columns
    finally:
        conn.close()


def test_downgrade_roundtrip_preserves_fts_triggers(alembic_runner):
    db_file = alembic_runner.path

    alembic_runner("upgrade", "head")
    triggers, columns = _inspect(db_file)
    assert TRIGGERS <= triggers
    assert BLOCK_COLUMNS | {"style"} <= columns

    # 1단: s35(9b1e0f7c4a2d) downgrade — 블록 3컬럼 제거 · 트리거 보존
    alembic_runner("downgrade", REV_BEFORE_S35)
    triggers, columns = _inspect(db_file)
    assert TRIGGERS <= triggers, f"downgrade(s35) 뒤 FTS 트리거 소실: {TRIGGERS - triggers}"
    assert not (BLOCK_COLUMNS & columns)
    assert "style" in columns

    # 2단: s28(a1c9f3d8e421) downgrade — style 제거 · 트리거 보존 + 기능 단언
    alembic_runner("downgrade", REV_BEFORE_S28)
    triggers, columns = _inspect(db_file)
    assert TRIGGERS <= triggers, f"downgrade(s28) 뒤 FTS 트리거 소실: {TRIGGERS - triggers}"
    assert "style" not in columns

    conn = sqlite3.connect(str(db_file))
    try:
        conn.execute(
            "INSERT INTO documents (doc_no, type, title, content, is_active, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, 1, datetime('now'), datetime('now'))",
            ("RT-0001", "concept", "왕복검증문서", "트리거가 살아있는지 확인하는 본문"),
        )
        conn.commit()
        hits = conn.execute(
            "SELECT COUNT(*) FROM documents_fts WHERE documents_fts MATCH ?", ('"왕복검증문서"',)
        ).fetchone()[0]
    finally:
        conn.close()
    assert hits == 1, "INSERT 트리거(documents_fts_ai)가 FTS 인덱스를 갱신하지 않았다"

    # 복귀: upgrade head — 트리거 3개 + 4컬럼 복귀
    alembic_runner("upgrade", "head")
    triggers, columns = _inspect(db_file)
    assert TRIGGERS <= triggers
    assert BLOCK_COLUMNS | {"style"} <= columns
