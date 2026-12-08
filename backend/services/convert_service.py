"""멀티 벤더 LLM 엔진 변환·재생성 (F23·F30·F34→F41, 계획서 §13-B, 설계 §4.10·§4.11·§4.17).

엔진: `claude-cli`(`claude -p --output-format stream-json`) · `claude-api`(anthropic SDK
스트리밍) · `codex-cli`(`codex exec --json -o` — 설계 §4.17 ④, 원본은 pypdf 추출 텍스트를
프롬프트에 삽입하는 경로만 지원). `engine` 파라미터(`auto` 또는 엔진 id, 기본 auto=
`settings:llm.priority` 우선순위 배열의 첫 available 엔진)로 선택한다. 잡은 인메모리 +
TTL(1시간)로 관리하며(서버 재시작 시 소실 허용 — 로컬 개인용), **동시 1개**만 실행되도록
전용 워커 스레드 1개가 큐를 순차 소비한다(convert·regenerate 공용).

오류는 항상 `services.llm_engine_service.classify_engine_failure`를 거쳐 구조화된
`error_info`로 변환된다 — 엔진 원문(JSON·스택트레이스)은 절대 사용자 응답에 노출하지
않는다(로그에만 남긴다).
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import io
import json
import logging
import os
import queue
import re
import subprocess
import sys
import threading
import types
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from sqlalchemy.orm import Session

import models
from database import BASE_DIR, SessionLocal
from exceptions import AppError, ConflictError, NotFoundError, ValidationAppError
from schemas.import_schema import PreviewResponse
from services import (
    applied_exam_service,
    category_path as category_path_mod,  # 매개변수명 category_path와 충돌 방지
    claude_cli_adapter,
    codex_adapter,
    doc_extract,
    document_service,
    fetch_service,
    fetch_source,
    format_detect,
    improve_service,  # import_run_service보다 먼저 — 이벤트 구독 등록 순서(수집 → 반입 건 훅) 고정
    import_run_service,
    import_service,
    job_runner,
    llm_engine_service,
    llm_output,
    llm_runner,
    net_safety,
    preview_store,
    prompt_store,
    settings_service,
    source_match,
    storage_paths,
    tag_rule_service,
)
from services.format_detect import DocParseFailedError, TooLargeError
from services.jobs import _base as jobs_base
from services.jobs import _prompting as prompting
from services.llm_output import InvalidLlmOutputError
from services.llm_runner import ClaudeCliError  # 재수출 — 같은 클래스 객체(`except` 절 동일성 유지)
from services.fetchers.base import (
    AdapterServiceError,
    FetchedExam,
    FetchedFile,
    ParseFailedError,
    UnsupportedFormatError,
)


JOB_TTL = job_runner.JOB_TTL  # V-R4 재수출(같은 값)

_LOGGER = logging.getLogger(__name__)

# stage-69(V3-05) — 잡 레지스트리·큐·워커·취소·일시정지·ETA는 `job_runner`로 이동했다.
# 아래는 테스트 패치 지점 보존(V-R4)용 **재수출·어댑터**다 — 상태 객체·클래스·상수는 같은 객체 재수출,
# 함수는 호출 시점에 `job_runner`로 넘기는 얇은 어댑터. V3-07에서 일괄 제거한다.
_JOBS: Dict[str, dict] = job_runner.JOBS
_JOBS_LOCK = job_runner.JOBS_LOCK
_QUEUE: "queue.Queue[str]" = job_runner.QUEUE
_QUEUE_RESUME_EVENT = job_runner.QUEUE_RESUME_EVENT
_JobCancelled = job_runner.JobCancelled  # V-R4: 같은 클래스 객체(`except`·`pytest.raises` 동일성)


class _ConvertServiceModule(types.ModuleType):
    """V-R4 임시 이음매(V3-07에서 제거) — `cs._CURRENT_JOB_ID = …` 직접 대입(test_job_center 11곳)을
    `job_runner`의 정본에 위임한다. 모듈 전역 복사본이 아니라 속성 위임이라 읽기·쓰기가 어긋나지 않는다."""

    @property
    def _CURRENT_JOB_ID(self) -> Optional[str]:
        return job_runner.current_job_id()

    @_CURRENT_JOB_ID.setter
    def _CURRENT_JOB_ID(self, value: Optional[str]) -> None:
        job_runner.set_current_job_id(value)


sys.modules[__name__].__class__ = _ConvertServiceModule


def _raise_if_cancelled(job: dict) -> None:
    job_runner.raise_if_cancelled(job)


# ---------------------------------------------------------------------------
# claude CLI 실행 — stream-json (S8, 잡 진행 가시화)
# ---------------------------------------------------------------------------
# claude CLI 인자 조립 정본 = `claude_cli_adapter.stream_args`(stage-67 G) — 같은 객체 재수출.
_claude_cli_args = claude_cli_adapter.stream_args


# ---------------------------------------------------------------------------
# 잡 진행 가시화 (S8, 설계 §4.11 progress) — phase/활동/usage/ETA
# ---------------------------------------------------------------------------
def _set_phase(job_id: str, phase: str, detail: Optional[str] = None) -> None:
    job_runner.set_phase(job_id, phase, detail)  # V-R4 어댑터


def _touch_activity(job_id: str, *, usage: Optional[Dict[str, Any]] = None) -> None:
    job_runner.touch_activity(job_id, usage=usage)  # V-R4 어댑터


_ETA_LOCK = job_runner.ETA_LOCK  # V-R4 재수출
_ETA_SAMPLES: Dict[str, List[Tuple[int, int]]] = job_runner.ETA_SAMPLES  # V-R4 재수출(같은 객체)
_ETA_MAX_SAMPLES = job_runner.ETA_MAX_SAMPLES


def _record_eta_sample(kind: str, size: int, duration_ms: int) -> None:
    job_runner.record_eta_sample(kind, size, duration_ms)  # V-R4 어댑터


def _estimate_eta_ms(kind: str, size: int) -> Optional[int]:
    return job_runner.estimate_eta_ms(kind, size)  # V-R4 어댑터


def _progress_snapshot(job: dict) -> dict:
    return job_runner.progress_snapshot(job)  # V-R4 어댑터


# ---------------------------------------------------------------------------
# 잡 큐 (convert·regenerate 공용, 동시 1개)
# ---------------------------------------------------------------------------
_TERMINAL_JOB_STATES = job_runner.TERMINAL_JOB_STATES  # V-R4 재수출


def _purge_expired_jobs() -> None:
    # V-R4 어댑터 — 자기 모듈 전역 `_JOBS`를 넘긴다(테스트가 이 이름을 새 dict로 바꿔 끼운다).
    job_runner.purge_expired(_JOBS)


def has_active_jobs() -> bool:
    # V-R4 어댑터 — `backup_service`가 부르는 공개 이름 유지 + 자기 모듈 전역 `_JOBS`를 넘긴다.
    return job_runner.has_active_jobs(_JOBS)


def _ensure_worker() -> None:
    job_runner.ensure_worker()  # V-R4 어댑터(`start_*`가 이 이름으로 부른다 — 테스트가 무력화하는 지점)


def _worker_loop() -> None:
    job_runner.worker_loop()  # V-R4 어댑터


def _run_hook_snapshot(job_id: str, job: dict) -> Optional[dict]:
    return job_runner.run_hook_snapshot(job_id, job)  # V-R4 어댑터


def _process_job(job_id: str) -> None:
    job_runner.process_job(job_id)  # V-R4 어댑터


# ---------------------------------------------------------------------------
# S22(F48 — 설계 §4.24) — 전역 잡 목록·취소·대기열 일시정지 (본체 = `job_runner`, 아래는 V-R4 어댑터)
# ---------------------------------------------------------------------------
def _terminate_process_tree(proc: subprocess.Popen) -> None:
    job_runner.terminate_process_tree(proc)  # V-R4 어댑터


def cancel_job(job_id: str) -> dict:
    return job_runner.cancel(job_id)  # 공개 이름 유지(라우터·테스트)


def dismiss_job(job_id: str) -> dict:
    return job_runner.dismiss(job_id)


def pause_queue() -> bool:
    return job_runner.pause()


def resume_queue() -> bool:
    return job_runner.resume()


def is_queue_paused() -> bool:
    return job_runner.is_paused()


def _job_list_status(job_id: str, job: dict, *, current_job_id: Optional[str]) -> str:
    return job_runner.job_list_status(job_id, job, current_job_id=current_job_id)  # V-R4 어댑터


def _job_ref(job: dict) -> dict:
    return job_runner.job_ref(job)  # V-R4 어댑터


def _job_list_item(job_id: str, job: dict, *, current_job_id: Optional[str]) -> dict:
    return job_runner.job_list_item(job_id, job, current_job_id=current_job_id)  # V-R4 어댑터


def list_jobs_overview() -> dict:
    return job_runner.list_overview()


def _register_job_proc(job_id: str, proc: Optional[subprocess.Popen]) -> None:
    job_runner.register_job_proc(job_id, proc)  # V-R4 어댑터(본체 = `job_runner`)


