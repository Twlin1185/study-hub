"""SQLAlchemy 엔진/세션 설정.

DB 파일은 프로젝트 루트의 study.db (backend/ 기준 한 단계 위).
SQLite는 기본적으로 WAL 모드가 아니므로 연결 시 PRAGMA로 켠다.
"""
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "study.db"
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record) -> None:  # noqa: ANN001
    """모든 커넥션에서 WAL 모드 + FK 제약을 활성화한다."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA busy_timeout=5000")  # 값 무변의 명시화(sqlite3 기본 timeout 5.0초)
    cursor.execute("PRAGMA synchronous=NORMAL")  # WAL — 커밋마다 fsync 생략(앱 크래시엔 유실 0, OS 크래시·전원 차단 때만 마지막 몇 커밋)
    cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
