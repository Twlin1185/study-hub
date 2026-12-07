"""테스트 공통 설정 — stage-58 Host 가드: TestClient의 기본 Host(`testserver`)를 허용한다.
앱(main) import 전에 설정돼야 하므로 모듈 머리에서 1회 실행한다(다른 픽스처 추가 0).

stage-65(V3-01) 공용 픽스처 — 신규 테스트용(기존 파일의 로컬 `db`/`client`는 그대로 — 로컬이 이긴다):
- `migrated_db`: Alembic head를 적용한 임시 SQLite 파일 엔진(템플릿 1회 생성 → 테스트마다 복사).
- `db_session` · `client`: 위 엔진 위의 세션 / `get_db`를 오버라이드한 TestClient.
- `alembic_runner`: 임시 파일 DB에 대고 Alembic upgrade/downgrade(실 `study.db` 무접촉 단언).
- `query_counter`: `before_cursor_execute` 계수(엔드포인트별 쿼리 수 상한 테스트용).
- 파일 시스템 격리(autouse): 모듈 전역 디렉터리 상수 8개를 `tmp_path` 아래로(FB-40 ⓓ · FB-52 —
  split_service.SPLIT_DIR · convert_service/upload_service.SOURCES_IMAGES_DIR 추가).
"""
import os

os.environ.setdefault("STUDY_HUB_ALLOWED_HOSTS", "testserver")

import shutil  # noqa: E402
from contextlib import contextmanager  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Alembic 임시 파일 DB 구동 (실 study.db 무접촉)
# ---------------------------------------------------------------------------
def run_alembic(db_file: Path, action: str, revision: str) -> None:
    """`db_file`(임시 파일 DB)에 Alembic `upgrade`/`downgrade`를 적용한다.

    env.py는 실행 때마다 `database.DATABASE_URL`을 읽어 ini 값을 덮어쓰므로, 호출 동안만
    그 모듈 속성을 임시 경로로 바꿨다가 finally에서 반드시 원복한다. ini 파일 없는
    `Config`(script_location만)라 env.py의 `fileConfig`가 pytest 로깅을 건드리지 않는다.
    """
    import database
    from alembic import command
    from alembic.config import Config

    real_db = Path(database.DB_PATH).resolve()
    target = Path(db_file).resolve()
    # 안전 단언 — 실 DB(및 그 WAL/SHM 사이드카)를 가리키면 수집 단계에서 멈춘다.
    assert target != real_db, "Alembic 대상이 실 study.db다 — 중단"
    assert target.parent != real_db.parent, "Alembic 대상이 프로젝트 루트 아래다 — 임시 디렉터리만 허용"
    # 프로젝트 트리 안(하위 디렉터리 포함) 어디도 허용하지 않는다 — 임시 디렉터리만(검토 경미 1).
    assert not target.is_relative_to(real_db.parent), "Alembic 대상이 프로젝트 트리 안이다 — 임시 디렉터리만 허용"

    cfg = Config()
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    original_url = database.DATABASE_URL
    injected_url = f"sqlite:///{target.as_posix()}"
    database.DATABASE_URL = injected_url
    try:
        if action == "upgrade":
            command.upgrade(cfg, revision)
        elif action == "downgrade":
            command.downgrade(cfg, revision)
        else:  # pragma: no cover
            raise ValueError(action)
        # env.py가 실제로 쓴 URL이 주입한 값인지 확인한다(env.py가 바뀌어 주입이 무력해지면 여기서 드러난다).
        assert cfg.get_main_option("sqlalchemy.url") == injected_url, "Alembic이 주입한 URL을 쓰지 않았다"
    finally:
        database.DATABASE_URL = original_url


def make_engine(db_file: Path):
    """`database.py`와 같은 PRAGMA 리스너(WAL + foreign_keys=ON)를 단 임시 DB 엔진."""
    engine = create_engine(
        f"sqlite:///{Path(db_file).as_posix()}", connect_args={"check_same_thread": False}
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


@pytest.fixture(scope="session")
def _migrated_template(tmp_path_factory) -> Path:
    """Alembic head를 1회 적용한 템플릿 DB 파일(세션당 1개)."""
    template = tmp_path_factory.mktemp("migrated_template") / "template.db"
    run_alembic(template, "upgrade", "head")
    return template


@pytest.fixture
def alembic_runner(tmp_path):
    """`runner(action, revision)` — 이 테스트 전용 임시 파일 DB에 Alembic 적용. `.path` = DB 경로."""
    db_file = tmp_path / "alembic_roundtrip.db"

    def runner(action: str, revision: str) -> None:
        run_alembic(db_file, action, revision)

    runner.path = db_file
    return runner


# ---------------------------------------------------------------------------
# 공용 DB 픽스처
# ---------------------------------------------------------------------------
@pytest.fixture
def migrated_db(_migrated_template, tmp_path):
    """Alembic head가 적용된 임시 파일 DB의 엔진(FTS 가상 테이블·트리거 포함)."""
    db_file = tmp_path / "migrated.db"
    shutil.copyfile(_migrated_template, db_file)
    engine = make_engine(db_file)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_session(migrated_db):
    session = sessionmaker(autocommit=False, autoflush=False, bind=migrated_db)()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session):
    from fastapi.testclient import TestClient

    import main
    from database import get_db

    def _override():
        yield db_session

    main.app.dependency_overrides[get_db] = _override
    try:
        yield TestClient(main.app)  # `with` 없이 — lifespan 미실행
    finally:
        main.app.dependency_overrides.pop(get_db, None)


# ---------------------------------------------------------------------------
# 쿼리 수 계수
# ---------------------------------------------------------------------------
@pytest.fixture
def query_counter(migrated_db):
    """`with query_counter() as c: ...` → 블록 안에서 실행된 SQL 문 수(`c.count`)."""

    class _Counter:
        count = 0

    @contextmanager
    def counting():
        counter = _Counter()

        def _on_execute(conn, cursor, statement, parameters, context, executemany):  # noqa: ANN001
            counter.count += 1

        event.listen(migrated_db, "before_cursor_execute", _on_execute)
        try:
            yield counter
        finally:
            event.remove(migrated_db, "before_cursor_execute", _on_execute)

    return counting


# ---------------------------------------------------------------------------
# 파일 시스템 격리 (FB-40 ⓓ) — 실 convert_tmp/·improve/·backups/·import/auto/ 오염 차단
# ---------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def _isolate_runtime_dirs(tmp_path_factory, monkeypatch):
    # 모듈 import는 환경변수 설정(위)보다 늦어야 하므로 픽스처 안에서 한다.
    from services import (
        backup_service,
        convert_service,
        improve_service,
        preview_store,
        split_service,
        upload_service,
    )

    # 테스트 자신의 `tmp_path`와 섞이지 않게 별도 임시 루트를 쓴다(tmp_path를 나열하는 테스트 보호).
    tmp_path = tmp_path_factory.mktemp("iso")
    # sources/images/ — 운영에서 convert_service·upload_service가 같은 디렉터리(upload_service가 이름을 복사해 쓴다)
    # 이므로 격리도 같은 경로를 가리키게 한다(FB-52).
    iso_images = tmp_path / "_iso_sources_images"
    dirs = {
        (convert_service, "CONVERT_TMP_DIR"): tmp_path / "_iso_convert_tmp",
        (improve_service, "CASES_DIR"): tmp_path / "_iso_improve" / "cases",
        (improve_service, "PROPOSALS_DIR"): tmp_path / "_iso_improve" / "proposals",
        (backup_service, "BACKUPS_DIR"): tmp_path / "_iso_backups",
        (preview_store, "AUTO_DIR"): tmp_path / "_iso_import" / "auto",
        (split_service, "SPLIT_DIR"): tmp_path / "_iso_import" / "split",
        (convert_service, "SOURCES_IMAGES_DIR"): iso_images,
        (upload_service, "SOURCES_IMAGES_DIR"): iso_images,
    }
    for (module, name), path in dirs.items():
        path.mkdir(parents=True, exist_ok=True)
        monkeypatch.setattr(module, name, path)


# ---------------------------------------------------------------------------
# stage-70(V3-06) 잡 영속 격리 — 어떤 테스트도 실 study.db의 `jobs`에 쓰지 않는다
# ---------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def _isolate_job_store(tmp_path_factory, monkeypatch):
    """모든 테스트의 기본 환경 = **저장소 미주입 + `database.engine`/`SessionLocal`이 빈 임시 DB**.

    - 저장소는 lifespan(`job_recovery.install()`)·명시 주입으로만 켜진다 — 매 테스트 앞뒤로 주입을 해제한다.
    - `install()`·`job_store`는 호출 시점에 `database.engine`/`database.SessionLocal`을 조회하므로, 이 패치가 있으면
      lifespan을 타는 테스트가 자기 DB를 따로 패치하지 않아도 실 `study.db`를 보지 않는다(빈 DB = `jobs` 표 없음 =
      주입 안 함). 영속이 필요한 테스트는 `persistent_jobs`(Alembic head DB)나 자기 임시 DB로 다시 패치한다.
    """
    import database
    from services import job_runner

    job_runner.clear_store()
    guard_file = tmp_path_factory.mktemp("jobdb") / "empty_guard.db"
    engine = create_engine(f"sqlite:///{guard_file.as_posix()}", connect_args={"check_same_thread": False})
    event.listen(engine, "connect", database._set_sqlite_pragma)  # 운영 엔진과 같은 리스너(엔진 PRAGMA 테스트 호환)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(
        database, "SessionLocal", sessionmaker(autocommit=False, autoflush=False, bind=engine)
    )
    try:
        yield
    finally:
        job_runner.clear_store()
        engine.dispose()


@pytest.fixture
def persistent_jobs(migrated_db, monkeypatch):
    """Alembic head 임시 DB(`jobs` 표 포함)에 잡 저장소를 주입한다. 값 = `JobStore`. teardown에서 주입 해제."""
    import database
    from services import job_runner, job_store

    monkeypatch.setattr(database, "engine", migrated_db)
    monkeypatch.setattr(
        database, "SessionLocal", sessionmaker(autocommit=False, autoflush=False, bind=migrated_db)
    )
    store = job_store.JobStore(requeueable=job_runner.kind_requeueable)
    job_runner.configure(store=store)
    try:
        yield store
    finally:
        job_runner.clear_store()


@pytest.fixture
def simulate_process_death():
    """프로세스 사망 모사(테스트 전용 1곳) — 종료 기록 없이 `job_runner`의 메모리 상태(레지스트리·큐·실행 중 표지)만 비운다.
    워커 스레드는 프로세스 전역이라 그대로 둔다(유휴 대기). 반환 = 호출 가능 객체."""

    def _die() -> None:
        import queue as _queue

        from services import job_runner

        with job_runner.JOBS_LOCK:
            job_runner.JOBS.clear()
            job_runner.CURRENT_JOB_ID = None
            job_runner._CURRENT_RECORD = None
            job_runner.ICURRENT_JOB_ID = None  # stage-70 PR-D — interactive 레인 표지
            job_runner._ICURRENT_RECORD = None
        for lane_queue in (job_runner.QUEUE, job_runner.IQUEUE):  # 레인 큐 전부
            while True:
                try:
                    lane_queue.get_nowait()
                except _queue.Empty:
                    break

    return _die
