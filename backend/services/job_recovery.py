"""잡 영속·복구 오케스트레이션 (stage-70 / V3-06 · 설계 §4.37).

이번 단계(PR-B)는 `install()`뿐이다 — `recover_on_startup()`·`after_restore()`는 PR-C.
저장소 주입 지점 = `main.py` lifespan 1곳(모듈 import 시점 주입 금지 — 무관한 테스트가 DB 쓰기 경로를 타지 않게).
"""
from __future__ import annotations

import logging

from sqlalchemy import inspect

import database
from services import job_runner, job_store

_LOGGER = logging.getLogger(__name__)


def _jobs_table_exists() -> bool:
    """호출 시점의 `database.engine`으로 `jobs` 표 존재를 확인한다(마이그레이션 전 DB 방어)."""
    try:
        return bool(inspect(database.engine).has_table("jobs"))
    except Exception:  # noqa: BLE001 - 확인 실패 = 없는 것으로 본다(영속 0)
        _LOGGER.warning("jobs 표 존재 확인 실패 — 잡 영속을 켜지 않습니다", exc_info=True)
        return False


def install() -> bool:
    """`jobs` 표가 있으면 저장소를 `job_runner`에 주입하고 True. 없으면 주입하지 않고 경고 1회 후 False(영속 0 =
    stage-69 동작). 멱등 — 여러 번 불러도 같은 상태."""
    if not _jobs_table_exists():
        _LOGGER.warning("jobs 표가 없어 잡 영속을 건너뜁니다 — `alembic upgrade head`를 실행하세요")
        return False
    job_runner.configure(store=job_store.JobStore(requeueable=job_runner.kind_requeueable))
    return True
