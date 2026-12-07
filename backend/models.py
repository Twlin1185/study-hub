"""SQLAlchemy 모델.

스키마 단일 출처: docs/01-plan/study-app.plan.md §6.2 (DDL 그대로 반영).
임의로 컬럼/테이블을 추가·변경하지 않는다 — 변경이 필요하면 계획서를 먼저 갱신할 것.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    REAL,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Category(Base):
    """분류 트리 (자기참조)."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    name: Mapped[str] = mapped_column(Text, nullable=False)
    level_hint: Mapped[str | None] = mapped_column(Text)
    exam_date: Mapped[dt.date | None] = mapped_column(Date)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )


class Document(Base):
    """문서 (콘텐츠의 단일 출처)."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    doc_no: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    type: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str | None] = mapped_column(Text)
    choices: Mapped[str | None] = mapped_column(Text)
    answer: Mapped[str | None] = mapped_column(Text)
    explanation: Mapped[str | None] = mapped_column(Text)
    difficulty: Mapped[int | None] = mapped_column(Integer)
    # 문서별 스타일 JSON (M27/F53 — S28 Alembic 마이그레이션으로 추가). {font?, size?, bg?}
    # 서버 화이트리스트: font in sans|serif|mono, size in small|default|large|xl,
    # bg in F52 팔레트 7색 이름(§4.26 — 임의 JSON·hex는 422). NULL = 미지정(전역 상속·기존
    # 행 소급 0). resolve-embeds 응답에는 부재 — 임베드 무시의 계약 봉인.
    style: Mapped[str | None] = mapped_column(Text)
    # 에디터 v2 저장 전환 3컬럼 (M34/stage-35, 설계 §4.29 — R42). content_blocks TEXT NULL:
    # 앱 중립 블록 JSON 문자열 {version, blocks} — NULL = 미전환 문서. NOT NULL이면 본문의
    # 소스 오브 트루스(content는 프로젝션으로 역할 전환). 스키마 정본은
    # frontend/src/editor2/schema/blocks.ts(서버는 딥 검증하지 않는다 — notes 전례).
    content_blocks: Mapped[str | None] = mapped_column(Text)
    # explanation_blocks TEXT NULL: 해설 블록 JSON(동일 규약). 전환 문서에서 해설이
    # 없으면 NULL — 전환 판정에 쓰지 않는다.
    explanation_blocks: Mapped[str | None] = mapped_column(Text)
    # blocks_version INTEGER NULL: content_blocks.version의 컬럼 사본(서버가 채움 —
    # notes 전례). NULL = 미전환. 전환 판정·지연 마이그레이션 SQL 조회의 단일 기준.
    # 블록을 동반하지 않는 content/explanation 기록은 같은 트랜잭션에서 3컬럼을 NULL로
    # 되돌린다(전환 해제 — §4.29 ④, services.document_service.demote_blocks 경유).
    blocks_version: Mapped[int | None] = mapped_column(Integer)
    # 추가 해설(stage-59 — FB-41 · R50). 문서당 1개 Markdown · 서두 마커 1줄 · NULL = 없음 ·
    # 블록 미동반 · PATCH 미노출(쓰기 = 잡 저장 · DELETE 2경로뿐).
    explanation_extra: Mapped[str | None] = mapped_column(Text)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id"))
    source_detail: Mapped[str | None] = mapped_column(Text)
    # 시험 식별(stage-63 — FB-47 · R51). `종목|연도-회차|구분|번호` · past_question만 ·
    # NULL = 없음 · PATCH 미노출(쓰기 = 반입 커밋 새로 추가·병합(NULL만) · 기출 일괄 정리 3곳).
    # 비유일 인덱스 ix_documents_exam_ref(Alembic s63 — 이름 일치).
    exam_ref: Mapped[str | None] = mapped_column(Text, index=True)
    is_active: Mapped[int] = mapped_column(Integer, default=1)
    forked_from: Mapped[int | None] = mapped_column(ForeignKey("documents.id"))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )


class CategoryDocument(Base):
    """분류-문서 다대다 연결."""

    __tablename__ = "category_documents"

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id"), primary_key=True
    )
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), primary_key=True
    )
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    local_note: Mapped[str | None] = mapped_column(Text)
    linked_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )
    linked_by: Mapped[str] = mapped_column(Text, default="manual", server_default="manual")
    linked_rule_id: Mapped[int | None] = mapped_column(ForeignKey("tag_rules.id"))

    __table_args__ = (Index("ix_category_documents_document_id", "document_id"),)


class Attempt(Base):
    """풀이 기록."""

    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), nullable=False
    )
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    my_answer: Mapped[str | None] = mapped_column(Text)
    is_correct: Mapped[int] = mapped_column(Integer, nullable=False)
    time_spent: Mapped[int | None] = mapped_column(Integer)
    # 'quiz'|'review'|'flashcard'|'study'|'exam'|'applied_exam' (자유 텍스트 — CHECK 제약
    # 없음. 'exam'은 S11 모의고사, 배치 공통 answered_at이 응시 런 키 — 계획서 §14 F25,
    # 설계 §4.14. 'applied_exam'은 S19 응용 모의고사 — 'exam'과 분리해 이력 상호 불간섭,
    # 계획서 §14 F45, 설계 §4.21 결정 ②)
    mode: Mapped[str | None] = mapped_column(Text)
    answered_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )

    __table_args__ = (
        Index("ix_attempts_document_id", "document_id"),
        Index("ix_attempts_answered_at", "answered_at"),
    )


class ReviewNote(Base):
    """오답노트 (문서당 1개)."""

    __tablename__ = "review_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), unique=True, nullable=False
    )
    note: Mapped[str | None] = mapped_column(Text)
    wrong_reason: Mapped[str | None] = mapped_column(Text)
    is_resolved: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )


class SrsCard(Base):
    """간격반복 카드 (SM-2). 문서당 1개."""

    __tablename__ = "srs_cards"

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), primary_key=True
    )
    ease_factor: Mapped[float] = mapped_column(REAL, default=2.5)
    interval_days: Mapped[int] = mapped_column(Integer, default=0)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)
    due_date: Mapped[dt.date | None] = mapped_column(Date)
    last_reviewed: Mapped[dt.datetime | None] = mapped_column(DateTime)

    __table_args__ = (Index("ix_srs_cards_due_date", "due_date"),)


class Source(Base):
    """원본 파일 (sources/ — 불변)."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    file_type: Mapped[str | None] = mapped_column(Text)
    file_hash: Mapped[str | None] = mapped_column(Text)
    imported_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )
    note: Mapped[str | None] = mapped_column(Text)


class Tag(Base):
    """태그 (정규화)."""

    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True, nullable=False)


class DocumentTag(Base):
    __tablename__ = "document_tags"

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), primary_key=True
    )
    tag_id: Mapped[int] = mapped_column(ForeignKey("tags.id"), primary_key=True)


class TagRule(Base):
    """태그 자동 분류 규칙."""

    __tablename__ = "tag_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id"), nullable=False
    )
    tag_query: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[str] = mapped_column(Text, default="suggest")
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )


class Suggestion(Base):
    """태그 규칙 연결 제안함 (F21, M6) — 규칙이 만든 '문서→분류 연결' 제안의 저장처."""

    __tablename__ = "suggestions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    tag_rule_id: Mapped[int | None] = mapped_column(ForeignKey("tag_rules.id"))
    status: Mapped[str] = mapped_column(Text, default="pending", server_default="pending")
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )
    decided_at: Mapped[dt.datetime | None] = mapped_column(DateTime)

    __table_args__ = (
        UniqueConstraint("document_id", "category_id", name="uq_suggestions_document_category"),
    )


class StudyProgress(Base):
    """학습 진도: 분류 맥락별 문서 학습 상태."""

    __tablename__ = "study_progress"

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id"), primary_key=True
    )
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), primary_key=True
    )
    status: Mapped[str] = mapped_column(Text, default="not_started")
    completed_at: Mapped[dt.datetime | None] = mapped_column(DateTime)


class ResumePoint(Base):
    """이어하기 위치: 학습 단위(챕터)별 마지막 위치."""

    __tablename__ = "resume_points"

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id"), primary_key=True
    )
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"))
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )


class DocumentRelation(Base):
    """문서 간 관계: 문제↔개념 연결 등."""

    __tablename__ = "document_relations"

    from_document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), primary_key=True
    )
    to_document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), primary_key=True
    )
    relation: Mapped[str] = mapped_column(Text, primary_key=True, default="explains")
    created_by: Mapped[str] = mapped_column(Text, default="manual")
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )


class Setting(Base):
    """앱 설정 (키-값)."""

    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[str | None] = mapped_column(Text)


class Bookmark(Base):
    """북마크 (F29)."""

    __tablename__ = "bookmarks"

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"), primary_key=True
    )
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )


class Note(Base):
    """노트(베타) — 에디터 v2의 드래프트 격리 저장소 (M33/stage-33, F57, 설계 §4.28).

    documents와 완전히 분리된 신규 테이블. content_blocks(블록 JSON 문자열)가 소스
    오브 트루스, content(Markdown)는 클라이언트 변환기 산출물을 그대로 저장하는
    파생 프로젝션 — 서버는 만들지도 해석하지도 않는다. FTS 미색인(설계 §4.28 ⑥).
    """

    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False, default="")
    content_blocks: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # content_blocks.version의 컬럼 사본 — M34 지연 마이그레이션이 SQL로 조회해야
    # 하므로 컬럼이어야 한다(계획서 §6.2 주석).
    blocks_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_active: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    # updated_at DESC — 계획서 §6.2·Alembic(630a4c2531e8) DDL과 일치시키기 위해
    # text()로 정렬 방향을 명시(단순 컬럼명 문자열은 ASC로만 방출된다).
    __table_args__ = (
        Index("ix_notes_active_updated", "is_active", text("updated_at DESC")),
    )


class ImportRun(Base):
    """반입 건(run) — 원본 1건의 제출 1행 (S56 — F63 · M40 · R48, 설계 §4.34).

    잡(인메모리·TTL 1h)·미리보기(TTL 1h + import/auto/ 50건 R18)·분할(TTL 1h + 20건)은
    무변 — run은 그 포인터(job_id·preview_id·split_id·answer_key_id)와 요약(summary_json)만
    든다(preview 본문 테이블화 0). summary_json은 서버가 쓰고 서버가 읽는 JSON
    {previews[], commits[], document_ids[], category_ids[]} — 정답·해설·LLM 산출 원문 0.
    [목록에서 지우기] = is_active=0(상태 무변 · 소프트 — 불변 규칙 3).
    """

    __tablename__ = "import_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # 'convert_file'|'convert_url'|'fetch'|'json_upload'|'answer_key'
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    source_name: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    category_path: Mapped[str | None] = mapped_column(Text)
    # 'queued'|'converting'|'splitting'|'review_ready'|'committing'|'committed'|'failed'|
    # 'cancelled'|'expired'
    status: Mapped[str] = mapped_column(Text, nullable=False)
    job_id: Mapped[str | None] = mapped_column(Text)
    preview_id: Mapped[str | None] = mapped_column(Text)
    split_id: Mapped[str | None] = mapped_column(Text)
    answer_key_id: Mapped[str | None] = mapped_column(Text)
    error_kind: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    summary_json: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default=text("1"))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
    committed_at: Mapped[dt.datetime | None] = mapped_column(DateTime)

    # updated_at DESC — 계획서 §6.2·Alembic DDL과 일치(Note 전례 — text()로 방향 명시).
    __table_args__ = (
        Index("ix_import_runs_active_updated", "is_active", text("updated_at DESC")),
        Index("ix_import_runs_preview", "preview_id"),
    )


class ImportRunEvent(Base):
    """반입 건 타임라인 이벤트 (S56, 설계 §4.34 ③) — message는 서버 완성 1줄,
    detail_json은 id·수치만(정답·해설·LLM 산출 원문 0 — 불변 규칙 1)."""

    __tablename__ = "import_run_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("import_runs.id"), nullable=False)
    at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )
    type: Mapped[str] = mapped_column(Text, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    detail_json: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (Index("ix_import_run_events_run", "run_id", "at"),)


class Job(Base):
    """잡 메타 미러 (stage-70 — V3-06 · M44 · R52, 설계 §4.37).

    메모리 레지스트리(`job_runner.JOBS`)가 정본이고 이 표는 write-through 사본이다. 시각 4종은 DEFAULT 없이
    **앱이 넣는다**(잡 레코드와 같은 로컬 시계). `payload_json`·`result_json`에는 프롬프트·LLM 산출이 들어갈 수 있어
    어떤 API 응답도 이 컬럼을 그대로 싣지 않는다(불변 규칙 1). 인덱스 없음(소형 표 — 보존 정책이 행 수를 형성).
    """

    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    # 'queued'|'running'|'done'|'error'|'cancelled'|'interrupted'
    status: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[str | None] = mapped_column(Text)
    result_json: Mapped[str | None] = mapped_column(Text)
    error_json: Mapped[str | None] = mapped_column(Text)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("import_runs.id"))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)
    started_at: Mapped[dt.datetime | None] = mapped_column(DateTime)
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, nullable=False)  # 앱이 넣는다(job_store의 모든 INSERT·UPDATE가 명시)
