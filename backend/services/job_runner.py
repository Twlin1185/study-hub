"""잡 러너 — 인메모리 잡 레지스트리·큐·워커·취소·일시정지·ETA (stage-69 / V3-05 PR-B).

변환 서비스 모듈에서 **본문 그대로** 옮겨 온 것이다(이름에서 밑줄만 조정). 이 모듈은 표준 라이브러리와
`exceptions`만 끌어온다 — 서비스 계층·LLM 계층·DB 계층 의존 0. 의존은 변환 서비스 → 잡 러너 한 방향이다.
영속(stage-70)은 `configure(store=…)`로 주입받은 객체의 메서드 호출로만 한다(미주입 = DB 접근 0).

- 락 규율 무변: 잡 레코드 상태의 읽기·쓰기는 `JOBS_LOCK` 한 락 아래(설계 §4.24 ⓑ 취소-완료 레이스 직렬화) ·
  훅 호출과 파일·프로세스 IO는 락 밖.
- kind 분기는 `register_handler(kind, fn)`로 등록된 핸들러 조회로 대체됐다(`_job_ref`의 kind→참조 표는 순수 매핑).
- 실패 분류(`classify_failure`)와 임시 파일 정리(`cleanup`)는 `configure(...)`로 주입된다.
- 잡 이벤트(`started`·`done`·`failed`·`cancelled`·`interrupted`)는 `on_event(fn)` 구독자가 `fn(event, snap)`로 받는다(PR-C).
"""
from __future__ import annotations

import datetime as dt
import logging
import os
import queue
import subprocess
import threading
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from exceptions import ConflictError, NotFoundError

_LOGGER = logging.getLogger(__name__)

JOB_TTL = dt.timedelta(hours=1)

JOBS: Dict[str, dict] = {}
JOBS_LOCK = threading.Lock()

# stage-70 PR-D(§2 I) — 2레인: 레인마다 큐 1 · 워커 스레드 1 · 레인당 동시 1(전체 최대 2). 분배는 `submit`·`requeue_existing`에서
# `kind_lane(kind)`로만 한다 — 워커는 자기 큐에 든 잡을 kind와 무관하게 처리한다(`cs._QUEUE` = bulk 큐 재수출 호환).
# 레인별 표지: bulk = `QUEUE`·`CURRENT_JOB_ID`·`_CURRENT_RECORD`·`_WORKER_THREAD`(종전 이름 그대로) ·
# interactive = `IQUEUE`·`ICURRENT_JOB_ID`·`_ICURRENT_RECORD`·`_IWORKER_THREAD`.
QUEUE: "queue.Queue[str]" = queue.Queue()  # bulk 레인 큐(= `convert_service._QUEUE`)
IQUEUE: "queue.Queue[str]" = queue.Queue()  # interactive 레인 큐
WORKER_LOCK = threading.Lock()
_CURRENT_RECORD: Optional[Tuple[str, dict]] = None  # bulk 워커가 처리 중인 (job_id, 레코드) — 사망 복구가 지워진 잡의 tmp도 찾는다
_ICURRENT_RECORD: Optional[Tuple[str, dict]] = None
_WORKER_THREAD: Optional[threading.Thread] = None  # bulk · None = 한 번도 시작된 적 없음 · 시작됐다면 `is_alive()`로 사망 판정
_IWORKER_THREAD: Optional[threading.Thread] = None  # interactive

# S22(F48 ①②③, 설계 §4.24) — 전역 잡 목록·취소·대기열 일시정지. 저장 지점은 전부
# 인메모리(DDL 0·settings 0) — `JOBS_LOCK`을 그대로 재사용해 직렬화한다(신규 락 추가 없음
# — 잡 레코드 상태 갱신·조회가 전부 이 한 락 아래 있어야 취소-완료 레이스가 정확히
# 직렬화된다, §4.24 ⓑ).
CURRENT_JOB_ID: Optional[str] = None  # bulk 워커가 지금 실제로 처리 중인 job_id(큐 대기와 구분)
ICURRENT_JOB_ID: Optional[str] = None  # interactive 워커가 처리 중인 job_id
QUEUE_PAUSED = False  # 조회용 플래그(응답 표시) — 실제 보류는 아래 이벤트가 담당
QUEUE_RESUME_EVENT = threading.Event()
QUEUE_RESUME_EVENT.set()  # 기본 = 일시정지 아님

TERMINAL_JOB_STATES = ("done", "error", "cancelled")

# kind → 핸들러(`fn(job_id, job) -> result`). `register_handler`가 채운다.
_HANDLERS: Dict[str, Callable[[str, dict], Any]] = {}


def _noop(*args: Any, **kwargs: Any) -> None:
    return None


def _default_classify_failure(exc: Exception, job: dict, job_id: str) -> dict:
    """분류 함수 미주입·분류 중 예외 때의 폴백 — 기존 미분류 경로(`kind="other"`)와 같은 값(새 kind·문구 0)."""
    error_info = job.get("_error_info")
    if error_info is None:
        error_info = {
            "kind": "other",
            "limit_kind": None,
            "resets_at": None,
            "message": "변환 처리 중 알 수 없는 오류가 발생했습니다.",
            "action": "잠시 후 다시 시도하세요.",
            "fallback_available": False,
        }
    return {"error": None, "error_info": error_info, "raw_output": None}


def _classify_safely(exc: Exception, job: dict, job_id: str) -> dict:
    """주입된 실패 분류 호출 — 분류 함수가 예외를 내면 기본 분류로 대체한다(`error`·`error_info`가 항상 채워진다)."""
    try:
        return _CLASSIFY_FAILURE(exc, job, job_id)
    except Exception:  # noqa: BLE001 - 분류 실패가 실패 확정·`failed` 이벤트를 막지 않는다
        _LOGGER.warning("잡 %s 실패 분류 중 예외 — 기본 분류 사용", job_id, exc_info=True)
        return _default_classify_failure(exc, job, job_id)


# 실패 분류 주입(`configure(classify_failure=…)`) — `fn(exc, job, job_id) -> {"error", "error_info", "raw_output"}`.
_CLASSIFY_FAILURE: Callable[[Exception, dict, str], dict] = _default_classify_failure
# 잡 종료 시 임시 파일 정리 콜백(`fn(job)`; `job`은 None일 수 있다) — 파일 변경 호출은 이 모듈에 두지 않는다.
_CLEANUP: Callable[[List[str]], Optional[List[str]]] = _noop
# 삭제에 실패한 임시 파일 경로(재시도 목록) — `purge_expired` 때 같은 콜백으로 다시 시도한다(`JOBS_LOCK` 아래 접근).
_PENDING_TMP: List[str] = []


def _job_tmp_paths(job: Optional[dict]) -> List[str]:
    if not job:
        return []
    paths = [job["_tmp_path"]] if job.get("_tmp_path") else []
    # S16(F42 §4.18 ③): cp949 CLI 재인코딩 tmp 등 부가 파생물도 함께.
    return paths + [p for p in (job.get("_extra_tmp_paths") or [])]


def release_tmp(job: Optional[dict]) -> None:
    """잡이 종료 3상태로 확정된 뒤 그 잡의 임시 파일(`_tmp_path` + `_extra_tmp_paths`)을 정리한다 — 삭제는 주입된
    콜백이 맡고(이 모듈은 파일을 바꾸지 않는다), 실패한 경로는 재시도 목록에 넣는다. 락 밖에서 호출한다."""
    paths = _job_tmp_paths(job)
    if not paths:
        return
    try:
        failed = _CLEANUP(paths) or []
    except Exception:  # noqa: BLE001 - 정리 예외가 워커를 죽이지 않는다 — 재시도 목록으로
        _LOGGER.warning("임시 파일 정리 콜백 예외 — 다음 정리 때 재시도합니다", exc_info=True)
        failed = list(paths)
    if failed:
        with JOBS_LOCK:
            _PENDING_TMP.extend(p for p in failed if p not in _PENDING_TMP)


def release_paths(paths: List[str]) -> int:
    """경로 목록을 `release_tmp`와 같은 경로(주입된 삭제 콜백 → 실패분 재시도 목록)로 정리한다 — 기동 청소(§2 L)용.
    반환 = 정리를 시도한 경로 수. 이 모듈은 파일을 바꾸지 않는다(삭제는 콜백이 맡는다)."""
    paths = list(paths)
    if not paths:
        return 0
    try:
        failed = _CLEANUP(paths) or []
    except Exception:  # noqa: BLE001
        _LOGGER.warning("임시 파일 청소 콜백 예외 — 다음 정리 때 재시도합니다", exc_info=True)
        failed = list(paths)
    if failed:
        with JOBS_LOCK:
            _PENDING_TMP.extend(p for p in failed if p not in _PENDING_TMP)
    return len(paths)


def _retry_pending_tmp() -> None:
    with JOBS_LOCK:
        paths = list(_PENDING_TMP)
        _PENDING_TMP.clear()
    if paths:
        try:
            failed = _CLEANUP(paths) or []
        except Exception:  # noqa: BLE001
            _LOGGER.warning("임시 파일 재시도 콜백 예외 — 목록에 남깁니다", exc_info=True)
            failed = paths
        if failed:
            with JOBS_LOCK:
                _PENDING_TMP.extend(p for p in failed if p not in _PENDING_TMP)

# 이벤트 구독자(`fn(event, snap)`) — 등록 순서 = 호출 순서. 같은 함수 중복 등록은 무시한다.
_SUBSCRIBERS: List[Callable[[str, dict], None]] = []


def on_event(fn: Callable[[str, dict], None]) -> None:
    """잡 이벤트 구독 — `event` ∈ {started, done, failed, cancelled, interrupted}. `snap`은 `event_snapshot`의 키 전부."""
    if fn not in _SUBSCRIBERS:
        _SUBSCRIBERS.append(fn)


def _emit(event: str, snap: dict) -> None:
    for fn in list(_SUBSCRIBERS):
        try:
            fn(event, snap)
        except Exception:  # noqa: BLE001 - 한 구독자의 예외가 다음 구독자·워커를 막지 않는다
            _LOGGER.warning(
                "잡 이벤트 구독자 예외(%s, 잡 %s) — 무시하고 계속합니다", event, snap.get("job_id"), exc_info=True
            )


# 잡 메타 영속 저장소(stage-70 — 주입 전 = None = 영속 0 · stage-69 동작 그대로). 이 모듈은 `database`·`models`를 끌어오지
# 않는다 — 저장소 객체의 메서드(`record_submitted`·`record_started`·`record_finished`·`record_dismissed`)만 호출한다.
_STORE: Any = None


def _store_call(method: str, *args: Any, **kwargs: Any) -> None:
    """영속 쓰기 1건 — **`JOBS_LOCK` 밖에서만** 호출한다. 저장소 미주입이면 아무 것도 하지 않고, 실패는 경고 로그뿐이다
    (잡은 메모리로 진행 — 영속만 빠진다)."""
    store = _STORE
    if store is None:
        return
    try:
        getattr(store, method)(*args, **kwargs)
    except Exception:  # noqa: BLE001 - 영속 실패가 잡 실행·확정을 막지 않는다
        _LOGGER.warning("잡 영속 쓰기 실패(%s, 잡 %s) — 메모리로 계속합니다", method, args[0] if args else None, exc_info=True)


def configure(
    *,
    cleanup: Optional[Callable[[List[str]], Optional[List[str]]]] = None,
    classify_failure: Optional[Callable[[Exception, dict, str], dict]] = None,
    store: Any = None,
) -> None:
    """실패 분류 함수와 임시 파일 삭제 콜백(`fn(paths) -> 삭제에 실패한 경로 목록`)·영속 저장소를 주입한다.
    `None`인 인자는 기존 값을 유지한다(저장소 해제 = `clear_store()`)."""
    global _CLASSIFY_FAILURE, _CLEANUP, _STORE
    if cleanup is not None:
        _CLEANUP = cleanup
    if classify_failure is not None:
        _CLASSIFY_FAILURE = classify_failure
    if store is not None:
        _STORE = store


def clear_store() -> None:
    """저장소 주입 해제 — 이후 영속 0(테스트 격리·종료 정리용)."""
    global _STORE, _LAST_STORE_PURGE
    _STORE = None
    _LAST_STORE_PURGE = None


def has_store() -> bool:
    return _STORE is not None


def get_store() -> Any:
    """주입된 저장소(없으면 None) — 기동 복구(`job_recovery`)가 조회·`interrupted` 기록에 쓴다."""
    return _STORE


def _record_started(job_id: str, dequeued_at: dt.datetime) -> bool:
    """시작 기록(지시서 §2 D "시작" 행) — **예외**를 실패로 본다: 1회 재시도 뒤에도 예외면 False(그 잡은 핸들러를 부르지 않는다).
    0행 갱신(영속 안 된 잡·이미 닫힌 행)은 오류가 아니다. 저장소 미주입 = 항상 True(stage-69 동작)."""
    store = _STORE
    if store is None:
        return True
    for attempt in (1, 2):
        try:
            store.record_started(job_id, dequeued_at)
            return True
        except Exception:  # noqa: BLE001
            _LOGGER.warning("잡 %s 시작 기록 실패(%d/2)", job_id, attempt, exc_info=True)
    return False


# kind 메타(레인·재투입 가능 여부) — `register_handler(..., lane=, requeue=)`가 채운다. 레인별 큐·워커 분배는 `submit`·
# `requeue_existing`이 이 메타(`kind_lane`)로 한다. 미지정 = bulk · 재투입 안 함(안전 쪽).
LANES = ("bulk", "interactive")
_KIND_META: Dict[str, Dict[str, Any]] = {}


def register_handler(kind: str, fn: Callable[[str, dict], Any], *, lane: str = "bulk", requeue: bool = False) -> None:
    """kind별 핸들러 등록(같은 kind 재등록은 덮어쓴다) + 메타(레인 · 재투입 가능 여부)."""
    if lane not in LANES:
        raise ValueError(f"알 수 없는 레인: {lane}")
    _HANDLERS[kind] = fn
    _KIND_META[kind] = {"lane": lane, "requeue": bool(requeue)}


def kind_lane(kind: str) -> str:
    return _KIND_META.get(kind, {}).get("lane", "bulk")


def kind_requeueable(kind: str) -> bool:
    return bool(_KIND_META.get(kind, {}).get("requeue", False))


def _lane_queue(lane: str) -> "queue.Queue[str]":
    return IQUEUE if lane == "interactive" else QUEUE  # 호출 시점 조회(테스트가 `QUEUE`를 바꿔 끼울 수 있다)


def running_ids() -> frozenset:
    """지금 어느 레인에서든 처리 중인 job_id(`JOBS_LOCK` 아래에서 읽는다)."""
    return frozenset(i for i in (CURRENT_JOB_ID, ICURRENT_JOB_ID) if i)


def get(job_id: str) -> Optional[dict]:
    with JOBS_LOCK:
        return JOBS.get(job_id)


def is_active(job_id: Optional[str]) -> bool:
    """레코드가 있고 종료 3상태가 아니면 True(대기·실행 중)."""
    if not job_id:
        return False
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        return job is not None and job.get("status") not in TERMINAL_JOB_STATES


def finished_at(job_id: Optional[str]) -> Optional[dt.datetime]:
    """레지스트리에 남아 있는 잡의 종료 시각(`_finished_at`) — 없거나 아직 종료 전이면 None(락 아래 읽기)."""
    if not job_id:
        return None
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        return job.get("_finished_at") if job is not None else None


def submit(job_id: str, job: dict, *, wake: Optional[Callable[[], None]] = None) -> None:
    """등록 + 워커 확인 + 큐 투입(현행 `start_*`가 하던 3줄과 같은 순서).
    `wake`로 `convert_service._ensure_worker` 어댑터를 받아 쓴다(테스트가 무력화하는 패치 지점)."""
    with JOBS_LOCK:
        JOBS[job_id] = job
        snapshot = dict(job) if _STORE is not None else None
    if snapshot is not None:
        _store_call("record_submitted", job_id, snapshot)  # 등록 뒤 · 큐 투입 전(동기 · 락 밖)
        # 등록~INSERT 사이에 취소가 도착했다면 그 종료 기록은 행이 없어 0행이었다 — INSERT 뒤 메모리 상태를 다시 읽어
        # 이미 종료 상태면 종료 기록을 한 번 더 남긴다(값은 락 아래에서 스냅숏 · DB 호출은 락 밖).
        with JOBS_LOCK:
            cur = JOBS.get(job_id)
            closed = None
            if cur is not None and cur.get("status") in TERMINAL_JOB_STATES:
                closed = (cur["status"], cur.get("_finished_at"), cur.get("result"), cur.get("error"), cur.get("_error_info"))
        if closed is not None:
            _store_call(
                "record_finished", job_id, closed[0], closed[1], result=closed[2], error=closed[3], error_info=closed[4]
            )
    (wake or ensure_worker)()
    _lane_queue(kind_lane(job.get("kind"))).put(job_id)  # 레인 분배는 여기서만


# -- 기동 복구용 이음매(stage-70 · `job_recovery`가 부른다) — INSERT·영속 쓰기 없음 ------------------------------
def restore_record(job_id: str, job: dict) -> bool:
    """DB 행에서 재구성한 레코드를 레지스트리에 올린다(이미 있는 id는 건드리지 않는다 → False)."""
    with JOBS_LOCK:
        if job_id in JOBS:
            return False
        JOBS[job_id] = job
        return True


def requeue_existing(job_ids: List[str], *, wake: Optional[Callable[[], None]] = None) -> None:
    """이미 레지스트리에 올린 잡을 **같은 `job_id`로** 큐에 넣는다(재투입 — `submit`을 다시 타면 INSERT 충돌).
    레인별 큐로 분배한다 — 같은 레인 안의 순서 = 인자 순서."""
    if not job_ids:
        return
    with JOBS_LOCK:
        kinds = {jid: (JOBS.get(jid) or {}).get("kind") for jid in job_ids}
    (wake or ensure_worker)()
    for job_id in job_ids:
        _lane_queue(kind_lane(kinds.get(job_id) or "")).put(job_id)


def emit_interrupted(job_id: str) -> None:
    """`interrupted` 이벤트(5번째) — 재시작·복원으로 중단된 잡. `failed`를 쓰지 않는 이유: 실패 수집 구독자가 재시작 중단을
    변환 실패 사례로 쌓지 않게(설계 §4.37)."""
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        snap = event_snapshot(job_id, job) if job is not None else None
    if snap is not None:
        _emit("interrupted", snap)


def reset_registry() -> None:
    """레지스트리와 두 레인 큐의 잔재를 비운다(백업 복원 직후 — 같은 dict·큐 객체를 유지한다)."""
    with JOBS_LOCK:
        JOBS.clear()
    for lane in LANES:
        q = _lane_queue(lane)
        while True:
            try:
                q.get_nowait()
            except queue.Empty:
                break


def active_tmp_paths() -> List[str]:
    """종료 전(대기·실행 중) 잡이 쥔 임시 파일 경로 — 기동 청소가 건드리지 않을 목록."""
    with JOBS_LOCK:
        jobs = [j for j in JOBS.values() if j.get("status") not in TERMINAL_JOB_STATES]
    paths: List[str] = []
    for job in jobs:
        paths.extend(_job_tmp_paths(job))
    return paths


def current_job_id() -> Optional[str]:
    return CURRENT_JOB_ID


def set_current_job_id(job_id: Optional[str]) -> None:
    """`convert_service._CURRENT_JOB_ID` 속성 위임용(V-R4 임시 이음매) — 지정한 잡 = "실행 중"(레인 표지와 합집합 판정:
    `running_ids()`)이라는 현행 의미를 유지한다."""
    global CURRENT_JOB_ID
    CURRENT_JOB_ID = job_id


class JobCancelled(Exception):
    """S22(F48 ②) — 취소 확정 후 조기 종료 신호(내부 전용, 사용자에게 노출되지 않는다).
    잡 레코드 상태는 이 예외가 발생하기 **전에** 이미 `cancel_job`이 'cancelled'로 확정해
    둔다 — `_process_job`은 이 예외(또는 이미 'cancelled'인 상태)를 보면 실패로 기록하지
    않고 결과를 폐기한다(설계 §4.24 ⓑ, 취소-완료 레이스에서 취소가 이긴 경로)."""


def raise_if_cancelled(job: dict) -> None:
    """엔진 호출 재시도 루프(`while True:`) 진입 시점 체크포인트 — 취소가 큐 대기·이전
    폴백 재시도 사이에 확정됐다면 다음 엔진 호출을 시작하기 전에 조기 종료한다."""
    if job.get("_cancel_requested"):
        raise JobCancelled()


# ---------------------------------------------------------------------------
# 잡 진행 가시화 (S8, 설계 §4.11 progress) — phase/활동/usage/ETA
# ---------------------------------------------------------------------------
def set_phase(job_id: str, phase: str, detail: Optional[str] = None) -> None:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            return
        job["_phase"] = phase
        job["_phase_detail"] = detail
        job["_last_activity_at"] = dt.datetime.now()


def touch_activity(job_id: str, *, usage: Optional[Dict[str, Any]] = None) -> None:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            return
        job["_last_activity_at"] = dt.datetime.now()
        if usage:
            current = job.setdefault("_usage", {"input_tokens": 0, "output_tokens": 0, "cost_usd": None})
            for key in ("input_tokens", "output_tokens", "cost_usd"):
                if usage.get(key) is not None:
                    current[key] = usage[key]


ETA_LOCK = threading.Lock()
ETA_SAMPLES: Dict[str, List[Tuple[int, int]]] = {"convert": [], "regenerate": []}
ETA_MAX_SAMPLES = 20


def record_eta_sample(kind: str, size: int, duration_ms: int) -> None:
    """과거 완료 잡의 (입력 크기→소요 시간) 표본을 최근 N개만 유지하며 이동 평균 낸다."""
    if size <= 0 or duration_ms <= 0:
        return
    with ETA_LOCK:
        samples = ETA_SAMPLES.setdefault(kind, [])
        samples.append((size, duration_ms))
        if len(samples) > ETA_MAX_SAMPLES:
            samples.pop(0)


def estimate_eta_ms(kind: str, size: int) -> Optional[int]:
    if size <= 0:
        return None
    with ETA_LOCK:
        samples = list(ETA_SAMPLES.get(kind) or [])
    if not samples:
        return None  # 표본 없으면 생략(대략치조차 낼 근거가 없음)
    rates = [duration / max(sz, 1) for sz, duration in samples]  # ms per byte
    avg_rate = sum(rates) / len(rates)
    return int(avg_rate * size)


def progress_snapshot(job: dict) -> dict:
    now = dt.datetime.now()
    started = job.get("_started_at") or job.get("created_at") or now
    last_activity = job.get("_last_activity_at") or started
    elapsed_ms = max(int((now - started).total_seconds() * 1000), 0)

    usage = job.get("_usage") or {}
    usage_out = None
    if usage:
        usage_out = {
            "input_tokens": usage.get("input_tokens", 0),
            "output_tokens": usage.get("output_tokens", 0),
            "cost_usd": usage.get("cost_usd"),
        }

    eta_ms = None
    if job.get("status") == "running":
        estimate_total = estimate_eta_ms(job.get("kind", "convert"), job.get("_input_size") or 0)
        if estimate_total is not None:
            eta_ms = max(estimate_total - elapsed_ms, 0)

    return {
        "phase": job.get("_phase") or "preparing",
        "detail": job.get("_phase_detail"),
        "elapsed_ms": elapsed_ms,
        "last_activity_at": last_activity.isoformat(),
        "usage": usage_out,
        "eta_ms": eta_ms,
    }


# ---------------------------------------------------------------------------
# 잡 큐 (convert·regenerate 공용, 동시 1개)
# ---------------------------------------------------------------------------
STORE_PURGE_INTERVAL = dt.timedelta(hours=24)
_LAST_STORE_PURGE: Optional[dt.datetime] = None


def mark_store_purged(now: Optional[dt.datetime] = None) -> None:
    """저장소 보존 정리를 방금 했음을 기록한다(기동 복구가 부른다 — 이후 24시간 편승 정리를 미룬다)."""
    global _LAST_STORE_PURGE
    _LAST_STORE_PURGE = now or dt.datetime.now()


def _maybe_purge_store(now: dt.datetime) -> None:
    """`purge_expired`에 편승한 DB 보존 정리 — 저장소 미주입이면 아무 것도 하지 않고, 24시간에 1회 이하.
    `JOBS_LOCK` 밖 · 단문 트랜잭션 · 실패 = 경고 로그(`_store_call`)."""
    global _LAST_STORE_PURGE
    if _STORE is None:
        return
    last = _LAST_STORE_PURGE
    if last is not None and now - last < STORE_PURGE_INTERVAL:
        return
    _LAST_STORE_PURGE = now
    _store_call("purge_retention", now)


def purge_expired(jobs: Optional[Dict[str, dict]] = None) -> None:
    """stage-58 규약 F — 종료 3상태 잡만 삭제(내부 `running`=대기·실행 중은 TTL 무관 보존).
    기준 시각 = `_finished_at`(없으면 `created_at`).

    `jobs` 인자 = V-R4 임시 이음매(V3-07에서 제거) — `convert_service._purge_expired_jobs`가
    자기 모듈 전역 `_JOBS`를 넘긴다(테스트가 그 이름을 새 dict로 바꿔 끼운다)."""
    if jobs is None:
        jobs = JOBS
    _retry_pending_tmp()  # 이전에 삭제에 실패한 임시 파일 재시도
    now = dt.datetime.now()
    with JOBS_LOCK:
        stale = [
            jid
            for jid, job in jobs.items()
            if job.get("status") in TERMINAL_JOB_STATES
            and now - (job.get("_finished_at") or job["created_at"]) > JOB_TTL
        ]
        for jid in stale:
            jobs.pop(jid, None)
    _maybe_purge_store(now)  # 락 밖


def has_active_jobs(jobs: Optional[Dict[str, dict]] = None) -> bool:
    """종료 3상태가 아닌 잡(대기·실행 중)이 하나라도 있으면 True(stage-58 규약 J).
    `jobs` 인자 = V-R4 임시 이음매(V3-07에서 제거)."""
    if jobs is None:
        jobs = JOBS
    _check_worker(start_if_never=False)  # 죽은 워커 발견 시에만 재기동(한 번도 시작 안 했으면 띄우지 않는다)
    with JOBS_LOCK:
        return any(job.get("status") not in TERMINAL_JOB_STATES for job in jobs.values())


def _fail_orphan(job_id: Optional[str], exc: Exception) -> Tuple[Optional[dict], Optional[dict]]:
    """워커가 처리하던 잡이 끝맺음 없이 남았을 때(워커 사망·루프 1회전 예외) `error`로 확정한다 — 이미 종료 3상태면
    덮어쓰지 않는다. 분류는 현행 `process_job` 실패 가지와 같이 락 아래에서 주입된 분류 함수로 한다(새 kind·문구 0).
    반환 = (잡 레코드, `failed` 이벤트 스냅샷 — 이번에 확정했을 때만). 이벤트·삭제는 호출자가 락 밖에서 한다."""
    if not job_id:
        return None, None
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            for rec in (_CURRENT_RECORD, _ICURRENT_RECORD):
                if rec is not None and rec[0] == job_id:
                    # 처리 중에 레지스트리에서 지워진(취소 뒤 [지우기]) 잡 — 정리 대상 레코드는 보존돼 있다
                    return rec[1], None  # 지워질 수 있는 건 종료 잡뿐이라 확정할 것은 없고 임시 파일만 정리한다
        if job is None or job.get("status") in TERMINAL_JOB_STATES:
            return job, None
        job["status"] = "error"
        job["_finished_at"] = dt.datetime.now()
        classified = _classify_safely(exc, job, job_id)
        job["error"] = classified["error"]
        job["_error_info"] = classified["error_info"]
        return job, event_snapshot(job_id, job, raw_output=classified["raw_output"])


def _terminate_job_handles(job: dict) -> None:
    """FB-56ⓑ(§2 M) — 죽은 워커가 처리하던 잡의 CLI 하위 프로세스(트리)·API 스트림을 끝낸다(취소 경로와 같은 두 호출 ·
    예외는 경고 로그). 락 밖에서 호출한다."""
    proc = job.get("_proc")
    if proc is not None:
        try:
            terminate_process_tree(proc)
        except Exception:  # noqa: BLE001
            _LOGGER.warning("워커 사망 복구 — 프로세스 트리 종료 중 예외", exc_info=True)
    stream = job.get("_api_stream")
    if stream is not None:
        try:
            stream.close()
        except Exception:  # noqa: BLE001
            _LOGGER.warning("워커 사망 복구 — API 엔진 스트림 종료 중 오류", exc_info=True)


def _finish_orphan(job: Optional[dict], snap: Optional[dict], *, kill_handles: bool = False) -> None:
    """락 밖 마무리 — (사망 복구면) 하위 프로세스·스트림 종료 → `failed` 이벤트(있으면) → 임시 파일 정리
    (종료 → 이벤트 → 삭제 순서)."""
    if snap is not None:
        if kill_handles and job is not None:
            _terminate_job_handles(job)
        if job is not None:
            _store_call(  # stage-70 종료 기록(락 밖)
                "record_finished", snap["job_id"], "error", job.get("_finished_at"),
                error=job.get("error"), error_info=job.get("_error_info"),
            )
        _emit("failed", snap)
    release_tmp(job)


def _set_current(lane: str, job_id: Optional[str], record: Optional[Tuple[str, dict]]) -> None:
    """레인별 "처리 중" 표지 지정 — `JOBS_LOCK`을 쥔 채 호출한다."""
    global CURRENT_JOB_ID, _CURRENT_RECORD, ICURRENT_JOB_ID, _ICURRENT_RECORD
    if lane == "interactive":
        ICURRENT_JOB_ID, _ICURRENT_RECORD = job_id, record
    else:
        CURRENT_JOB_ID, _CURRENT_RECORD = job_id, record


def _check_worker(*, start_if_never: bool) -> None:
    """두 레인의 워커 스레드 생존을 각각 확인한다(한 레인의 사망 복구가 다른 레인을 막지 않는다)."""
    for lane in LANES:
        _check_lane_worker(lane, start_if_never=start_if_never)


def _check_lane_worker(lane: str, *, start_if_never: bool) -> None:
    """레인 워커 스레드 생존 확인. 한 번도 시작된 적 없으면(`None`) `start_if_never`일 때만 시작하고,
    시작됐던 스레드가 죽어 있으면(`is_alive()` 거짓) 그 레인에서 처리 중이던 잡을 `error`로 확정한 뒤 새 스레드를 띄운다.
    처리 중이던 잡은 다시 실행하지 않는다 · 대기열·일시정지 플래그는 그대로다."""
    global _WORKER_THREAD, _IWORKER_THREAD
    interactive = lane == "interactive"
    orphan: Tuple[Optional[dict], Optional[dict]] = (None, None)
    with WORKER_LOCK:
        thread = _IWORKER_THREAD if interactive else _WORKER_THREAD
        if thread is not None and thread.is_alive():
            return
        if thread is None and not start_if_never:
            return
        if thread is not None:  # 시작됐던 워커가 죽어 있다 — 처리 중이던 잡 확정
            with JOBS_LOCK:
                current = ICURRENT_JOB_ID if interactive else CURRENT_JOB_ID
            try:  # 분류 함수의 `logger.exception`이 빈 traceback을 찍지 않도록 실제 예외 컨텍스트 안에서 분류한다
                raise RuntimeError("워커 스레드가 처리 도중 종료되었습니다")
            except RuntimeError as exc:
                orphan = _fail_orphan(current, exc)
            with JOBS_LOCK:
                _set_current(lane, None, None)
            _LOGGER.error("잡 워커 스레드(%s 레인)가 죽어 있어 재기동합니다(처리 중이던 잡: %s)", lane, current)
        if interactive:
            new_thread = threading.Thread(
                target=worker_loop, args=("interactive",), daemon=True, name="convert-worker-interactive"
            )
        else:
            new_thread = threading.Thread(target=worker_loop, daemon=True, name="convert-worker")
        new_thread.start()
        if interactive:
            _IWORKER_THREAD = new_thread
        else:
            _WORKER_THREAD = new_thread
    if orphan[0] is not None:
        _finish_orphan(*orphan, kill_handles=True)


def ensure_worker() -> None:
    _check_worker(start_if_never=True)


def _abort_unstarted(job_id: str, lane: str = "bulk") -> None:
    """시작 기록 실패 — 기존 미분류 실패 경로(`_fail_orphan` → 종료 기록 시도 → `failed` 이벤트 → 임시 파일 정리)로
    `error` 확정하고 실행 중 표지를 푼다. 핸들러는 부르지 않는다."""
    try:
        try:
            raise RuntimeError("잡 시작 기록에 실패해 핸들러를 호출하지 않았습니다")
        except RuntimeError as exc:
            orphan = _fail_orphan(job_id, exc)
        _finish_orphan(*orphan)
    except Exception:  # noqa: BLE001
        _LOGGER.warning("잡 %s 시작 실패 확정 중 예외", job_id, exc_info=True)
    with JOBS_LOCK:
        _set_current(lane, None, None)


def worker_loop(lane: str = "bulk") -> None:
    while True:
        job_id = _lane_queue(lane).get()
        # S22(F48 ③) — 일시정지는 "다음 잡 시작"만 보류한다. 이미 시작된(현재 처리 중인)
        # 잡은 이 지점을 지나지 않으므로 영향이 없다 — 이 대기 지점 1곳이 유일한 판정 지점
        # (설계 §4.24 결정 ③ "워커의 다음 잡 픽업 지점 1곳에서 판정").
        QUEUE_RESUME_EVENT.wait()
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if job is None or job.get("status") in TERMINAL_JOB_STATES:
                # (종료 상태 전체 — 복원 뒤 큐 잔재가 `interrupted`·종료 잡을 실행하지 않게. 대기 잡의 내부 literal은 'running'.)
                # TTL 만료로 이미 지워졌거나, 대기 중(큐 제거 대상) 취소가 먼저 확정된 잡 —
                # 조용히 건너뛴다(§4.24 ②: queued → cancelled = 큐 제거, LLM 0).
                continue
            dequeued_at = dt.datetime.now()
            job["_dequeued_at"] = dequeued_at
            _set_current(lane, job_id, (job_id, job))
            started_snapshot = event_snapshot(job_id, job)
        # stage-70 — 시작 기록(락 밖 · 핸들러 호출 전 · 동기). 예외가 1회 재시도 뒤에도 나면 이 잡을 `error`로 확정하고
        # 핸들러를 부르지 않는다(V-R2: DB `queued` 행은 LLM 호출이 시작된 적이 없다 — 재투입 안전의 근거).
        if not _record_started(job_id, dequeued_at):
            _abort_unstarted(job_id, lane)
            continue
        # 1회전(시작 이벤트 → 처리 → 정리)에서 `Exception`이 새면 로그를 남기고 다음 잡으로 간다. `BaseException`은
        # 삼키지 않는다 — 스레드가 죽고 `_check_worker`가 사망을 감지해 `CURRENT_JOB_ID`의 잡을 확정한다
        # (그래서 `CURRENT_JOB_ID`는 `finally`가 아니라 정상·`Exception` 경로에서만 해제한다).
        try:
            # S56(F63, 설계 §4.34 ③) — `started` 이벤트(락 밖 · 구독자가 `_run_id` 없는 잡을 건너뛴다).
            _emit("started", started_snapshot)
            process_job(job_id)
        except Exception as exc:  # noqa: BLE001
            _LOGGER.exception("잡 %s 워커 1회전 중 예외 — 다음 잡으로 계속합니다", job_id)
            try:
                _finish_orphan(*_fail_orphan(job_id, exc))  # 끝맺지 못한 잡이 `running`으로 남지 않게
            except Exception:  # noqa: BLE001
                _LOGGER.warning("잡 %s 사후 확정 중 예외", job_id, exc_info=True)
        with JOBS_LOCK:
            _set_current(lane, None, None)


def run_hook_snapshot(job_id: str, job: dict) -> Optional[dict]:
    """S56(F63) — 반입 건 훅에 넘길 값 스냅샷(`JOBS_LOCK` 아래에서 호출 — DB IO는 락 밖).
    `_run_id`가 없는 잡(레거시·반입 무관 kind) = None → 훅 생략(DB 접근 0)."""
    run_id = job.get("_run_id")
    if run_id is None:
        return None
    kind = job.get("kind")
    result = job.get("result")
    result = result if isinstance(result, dict) else {}
    error_info = job.get("_error_info")
    error_info = error_info if isinstance(error_info, dict) else {}
    return {
        "run_id": run_id,
        "job_id": job_id,
        "kind": kind,
        "is_split_piece": kind == "convert" and job.get("_split_id") is not None,
        "preview_id": result.get("result_preview_id"),
        "chunk_index": job.get("_split_chunk_index"),
        "chunks": result.get("chunk_count"),
        "error_kind": error_info.get("kind"),
        "error_message": error_info.get("message"),
    }


def event_snapshot(job_id: str, job: dict, *, raw_output: Optional[str] = None) -> dict:
    """이벤트 구독자에 넘기는 스냅샷(`JOBS_LOCK` 아래에서 호출) — `run_hook_snapshot`의 키 전부 + 실패 수집이 쓰던
    값. `_run_id`가 없는 잡도 만든다(`run_id` = None — 구독자가 스스로 건너뛴다).
    원본 바이트는 싣지 않는다 — 구독자가 `tmp_path`에서 읽는다(`failed`는 임시 파일 삭제보다 먼저 발화)."""
    base = run_hook_snapshot(job_id, job)
    if base is None:
        base = run_hook_snapshot(job_id, {**job, "_run_id": -1})
        base["run_id"] = None
    return {
        **base,
        "engine": job.get("_engine"),
        "source_filename": job.get("_source_filename"),
        "tmp_path": job.get("_tmp_path"),
        "error_info": job.get("_error_info"),
        "raw_output": raw_output,
    }


def process_job(job_id: str) -> None:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if job is None:
        return  # TTL 만료로 이미 지워졌으면 조용히 무시
    original_job = job  # 아래에서 `job`이 레지스트리 재조회로 바뀌어도(실행 중 취소 뒤 지우기) 정리 대상은 이 레코드
    done_snapshot: Optional[dict] = None
    done_finished_at: Optional[dt.datetime] = None
    crashed = False
    try:
        handler = _HANDLERS.get(job["kind"])
        if handler is None:
            raise RuntimeError(f"등록되지 않은 잡 kind: {job['kind']}")
        result = handler(job_id, job)
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if job is not None and job.get("status") == "cancelled":
                # S22(F48 ②ⓑ) — 취소-완료 레이스에서 취소가 먼저 확정됐다: 완료 산출물은
                # 폐기한다(결과를 쓰지 않는다 — "취소가 완료 결과를 지우는 경로 0"과 대칭으로,
                # 여기서는 "완료가 취소 확정을 지우는 경로"도 0이어야 한다).
                pass
            elif job is not None:
                job["status"] = "done"
                job["result"] = result
                now = dt.datetime.now()
                job["_finished_at"] = now
                done_finished_at = now
                started = job.get("_started_at") or now
                record_eta_sample(
                    job["kind"], job.get("_input_size") or 0, int((now - started).total_seconds() * 1000)
                )
                done_snapshot = event_snapshot(job_id, job)
        # S56(F63, 설계 §4.34 ③) — `done` 이벤트(convert·fetch → preview_ready · answer_key →
        # preview_ready · split_analyze → split_analyzed). 락 밖. 취소가 이긴 경우는 발화하지 않는다.
        if done_snapshot is not None:
            _store_call("record_finished", job_id, "done", done_finished_at, result=result)  # stage-70 종료 기록(락 밖)
            _emit("done", done_snapshot)
    except JobCancelled:
        # S22(F48 ②) — 취소 확정 후 조기 종료 신호. 잡 상태는 `cancel_job`이 이미
        # 'cancelled'로 확정해 두었다 — 여기서는 아무 것도 기록하지 않는다(오류 아님).
        pass
    except Exception as exc:  # noqa: BLE001 - 잡 실패를 기록하고 워커는 계속 돈다
        failed_snapshot: Optional[dict] = None
        failed_values: Tuple[Any, Any, Any] = (None, None, None)
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if job is not None and job.get("status") == "cancelled":
                # S22(F48 ②ⓑ) — 취소가 먼저 확정된 뒤 도착한 예외(킬로 인한 비정상 종료 등
                # 취소의 부산물) — 오류로 기록하지 않는다(폴백 시도·사례 수집도 하지 않는다).
                pass
            elif job is not None:
                job["status"] = "error"
                job["_finished_at"] = dt.datetime.now()
                # 예외 종류별 분류(`job["error"]`·`_error_info`·미분류 traceback 로그)는 주입된
                # 분류 함수가 맡는다 — 락 아래 호출(현행과 같다).
                classified = _classify_safely(exc, job, job_id)
                job["error"] = classified["error"]
                job["_error_info"] = classified["error_info"]
                # S20(F46, 설계 §4.22 ①) 실패 사례 수집·S56(F63) `job_failed` 훅은 모두 `failed` 이벤트
                # 구독자의 몫이다(수집 대상 kind 필터도 구독자 쪽). best-effort — 값만 여기서 스냅샷하고
                # 실제 IO는 락 밖에서 수행한다(cases 파일 IO를 잡 락 아래 두지 않는다).
                failed_snapshot = event_snapshot(job_id, job, raw_output=classified["raw_output"])
                failed_values = (job["_finished_at"], job["error"], job["_error_info"])
        # `failed` 이벤트(락 밖) — 임시 파일 삭제(`finally`)보다 먼저. 구독자 호출 순서 = 수집 → 반입 건 훅.
        if failed_snapshot is not None:
            _store_call(  # stage-70 종료 기록(락 밖)
                "record_finished", job_id, "error", failed_values[0], error=failed_values[1], error_info=failed_values[2]
            )
            _emit("failed", failed_snapshot)
    except BaseException:
        # `Exception`이 아닌 예외 = 워커 스레드 사망 경로 — 삼키지 않고 다시 올린다. 이 잡의 `failed` 이벤트와 임시 파일
        # 정리는 사망 감지(`_check_worker`)가 이벤트 → 삭제 순서로 맡는다(여기서 먼저 지우지 않는다).
        crashed = True
        raise
    finally:
        # 임시 파일 정리(이벤트 발화 뒤 — 같은 위치·같은 시점). 삭제는 주입된 콜백이 맡는다.
        if not crashed:
            release_tmp(original_job)


# ---------------------------------------------------------------------------
# S22(F48 — 설계 §4.24) — 전역 잡 목록·취소·대기열 일시정지
#
# 저장 지점은 전부 인메모리(`JOBS`·위 모듈 전역 플래그) — DDL·settings 신설 없음. 이 절의
# 함수들은 LLM 호출·DB 쓰기를 하지 않는다(조회·인메모리 플래그 전환뿐).
# ---------------------------------------------------------------------------
def terminate_process_tree(proc: subprocess.Popen) -> None:
    """CLI 서브프로세스(트리) 종료 — Windows는 `taskkill /F /T /PID`로 자식까지 정리한다.

    실측 근거(설계 §4.24 ⓑ "Windows 프로세스 트리 기준 실측"): `Popen.terminate()`/`.kill()`은
    Windows에서 대상 PID 하나에만 `TerminateProcess`를 거는 것과 동치라, claude/codex
    CLI가 내부적으로 띄우는 자식 프로세스는 부모가 죽어도 남아 토큰을 계속 소모할 수 있다(R24).
    `taskkill /T`(트리 종료) `/F`(강제)가 표준적인 회피책이다. 종료 실패가 감지돼도 예외를
    올리지 않는다 — 잡은 이미(호출부에서) cancelled로 확정돼 있고, 여기서는 서버 로그
    경고만 남긴다(사용자 응답에 내부 상태를 노출하지 않는다)."""
    pid = proc.pid
    try:
        if os.name == "nt":
            result = subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                _LOGGER.warning(
                    "프로세스 트리 종료 실패(taskkill 반환코드=%s, pid=%s): %s — 자식 프로세스가 "
                    "남아 있으면 토큰이 계속 소모될 수 있습니다",
                    result.returncode,
                    pid,
                    (result.stderr or "").strip()[:2000],
                )
        else:  # pragma: no cover - 이 프로젝트는 Windows 전용 배포(R12)
            proc.terminate()
    except Exception:  # noqa: BLE001 - 종료 시도 실패는 잡의 cancelled 확정에 영향 없음
        _LOGGER.warning("프로세스 트리 종료 중 예외(pid=%s) — 잡은 cancelled로 확정됨", pid, exc_info=True)
    finally:
        try:
            proc.wait(timeout=5)
        except Exception:  # noqa: BLE001 - 이미 죽었거나 대기 실패해도 무시(로그만으로 충분)
            pass


def cancel(job_id: str) -> dict:
    """취소(설계 §4.24 ②·ⓑ) — 상태 전이: `queued → cancelled`(큐 제거, LLM 0) ·
    `running → cancelled`(실행 중단, 부분 과금 가능 — 마지막 usage를 응답에 실어 정직 표기).
    그 외(done·error·cancelled)에서는 409(전이 없음). 미존재·TTL 만료는 404.

    레이스 직렬화: `JOBS_LOCK` 구간 안에서 현재 상태를 확인하고 그 자리에서 'cancelled'로
    확정한다 — `process_job`의 완료 처리도 반드시 같은 락 아래에서 상태를 쓰므로, 두 갱신 중
    먼저 락을 얻는 쪽이 이긴다(완료가 먼저면 이 함수가 409를 던지고, 취소가 먼저면
    `process_job`이 이미 확정된 'cancelled'를 보고 결과를 폐기한다)."""
    purge_expired()
    proc_to_kill: Optional[subprocess.Popen] = None
    stream_to_close: Any = None
    usage_snapshot: Optional[dict] = None
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            raise NotFoundError(
                "작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
            )
        current_status = job.get("status")
        if current_status in ("done", "error", "cancelled"):
            raise ConflictError(
                "이미 완료된 작업입니다 — 결과가 보존돼 있습니다",
                detail={"job_id": job_id, "status": current_status},
            )
        # 여기 도달 = queued 또는 running(내부 상태 literal — §4.24 ①에서 설명한 대로 잡
        # 레코드는 큐 대기 중에도 'running'으로 남아 있고, 실제 진행 중 여부는
        # `CURRENT_JOB_ID`로만 구분된다) — 어느 쪽이든 이 자리에서 즉시 확정한다.
        job["status"] = "cancelled"
        job["_cancel_requested"] = True
        cancelled_at = dt.datetime.now()
        job["_finished_at"] = cancelled_at
        usage = job.get("_usage") or {}
        if usage.get("input_tokens") or usage.get("output_tokens") or usage.get("cost_usd") is not None:
            usage_snapshot = {
                "input_tokens": usage.get("input_tokens", 0),
                "output_tokens": usage.get("output_tokens", 0),
                "cost_usd": usage.get("cost_usd"),
            }
        was_running = job_id in running_ids()  # 어느 레인에서든 처리 중
        if was_running:
            proc_to_kill = job.get("_proc")
            stream_to_close = job.get("_api_stream")
        cancelled_snapshot = event_snapshot(job_id, job)

    if proc_to_kill is not None:
        terminate_process_tree(proc_to_kill)
    if stream_to_close is not None:
        try:
            stream_to_close.close()
        except Exception:  # noqa: BLE001 - 스트림 종료 실패는 취소 확정에 영향 없음
            _LOGGER.warning("API 엔진 스트림 종료 중 오류(취소는 이미 확정됨)", exc_info=True)

    _store_call("record_finished", job_id, "cancelled", cancelled_at)  # stage-70 종료 기록(락 밖)
    # S56(F63, 설계 §4.34 ③) — `cancelled` 이벤트(취소 확정 후).
    _emit("cancelled", cancelled_snapshot)
    # 대기 중 취소 = 워커가 이 잡을 건너뛰어 `process_job`의 정리가 돌지 않는다 → 여기서 즉시 정리(이벤트 뒤).
    # 실행 중 취소는 핸들러가 돌아온 뒤 `process_job`의 정리가 맡는다.
    if not was_running:
        release_tmp(job)

    return {"status": "cancelled", "usage": usage_snapshot}


def dismiss(job_id: str) -> dict:
    """`DELETE /api/llm/jobs/{job_id}`(B2-1, 설계 §4.24 추기) — 목록에서 완전히 제거.

    **종료(done·error·cancelled) 잡만** 지울 수 있다 — running/queued을 지우면 진행 중인
    작업의 진행률·결과 연결(`ref`)을 잃어버리게 되므로 409. 미존재·TTL 만료는 404.
    메모리 레지스트리에서 지운 뒤 `jobs` 행도 즉시 삭제한다(stage-70 — `_store_call("record_dismissed")`, 락 밖 ·
    실패 = 경고 로그)."""
    purge_expired()
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            raise NotFoundError(
                "작업을 찾을 수 없습니다(만료되었을 수 있습니다)", detail={"job_id": job_id}
            )
        current_status = job.get("status")
        if current_status not in ("done", "error", "cancelled"):
            raise ConflictError(
                "진행 중인 작업은 취소 후 지울 수 있습니다",
                detail={"job_id": job_id, "status": current_status},
            )
        JOBS.pop(job_id, None)
    _store_call("record_dismissed", job_id)  # stage-70 — 지우기 뒤 행 삭제(락 밖 · 실패 = 경고)
    return {"status": "dismissed"}


def pause() -> bool:
    """`POST /api/llm/queue/pause`(멱등) — 다음 잡 시작만 보류(running 잡은 무영향).
    인메모리 플래그(서버 재시작 시 해제 — settings 저장 없음, 결정 ③)."""
    global QUEUE_PAUSED
    with JOBS_LOCK:
        QUEUE_PAUSED = True
        QUEUE_RESUME_EVENT.clear()
    return True


def resume() -> bool:
    """`POST /api/llm/queue/resume`(멱등) — 보류 해제, 대기 순서대로 실행 재개."""
    global QUEUE_PAUSED
    with JOBS_LOCK:
        QUEUE_PAUSED = False
        QUEUE_RESUME_EVENT.set()
    return False


def is_paused() -> bool:
    with JOBS_LOCK:
        return QUEUE_PAUSED


def job_list_status(job_id: str, job: dict, *, current_job_id: Any) -> str:
    """목록 전용 파생 상태 — 종료 상태(done·error·cancelled)는 그대로, 내부 'running'
    literal은 실제로 지금 워커가 처리 중인지(`current_job_id`)로 running/queued를 가른다.
    각 kind의 기존 상태 엔드포인트(§4.10 등)는 이 파생을 쓰지 않는다(기존 계약 불변)."""
    raw = job.get("status")
    if raw == "error" and job.get("_interrupted"):
        return "interrupted"  # stage-70 — 재시작·복원으로 중단된 잡(목록 전용 값 · 내부 status는 'error' 그대로)
    if raw in ("done", "error", "cancelled"):
        return raw
    # `current_job_id` = 처리 중인 잡 1개(str·None — 종전 호출) 또는 레인별 처리 중 잡 집합(stage-70 2레인).
    if isinstance(current_job_id, (set, frozenset, tuple, list)):
        running = job_id in current_job_id
    else:
        running = job_id == current_job_id
    return "running" if running else "queued"


def job_ref(job: dict) -> dict:
    """kind→참조 id 매핑(설계 §4.24 ⓓ 표 그대로) — 화면 이동·복원의 키. 정답·해설·LLM 산출
    원문은 절대 포함하지 않는다(id·라벨 수준만)."""
    kind = job.get("kind")
    result = job.get("result") or {}
    if kind in ("convert", "fetch"):
        # B2-1(§4.24 추기) — convert 잡은 분할 조각 투입(§4.25)이면 `split_id`를 함께
        # 싣는다(순수 추가 — fetch·비분할 convert는 항상 null).
        return {"preview_id": result.get("result_preview_id"), "split_id": job.get("_split_id")}
    if kind in ("regenerate", "explain", "explain_extra"):
        return {"document_id": job.get("document_id")}
    if kind == "answer_key":
        return {"key_id": job.get("_key_id")}
    if kind == "applied_exam":
        return {"gen_id": job.get("gen_id")}
    if kind == "improve_proposal":
        return {"gen_id": job.get("gen_id")}
    if kind == "improve_regression":
        return {"reg_id": job.get("_reg_id")}
    if kind == "split_analyze":
        # S23(F49, 설계 §4.25 개정 지점 표) — 복원 화면 = 분할 위저드(프론트 담당).
        return {"split_id": job.get("_split_id")}
    return {}


def job_list_item(job_id: str, job: dict, *, current_job_id: Any) -> dict:
    status = job_list_status(job_id, job, current_job_id=current_job_id)
    return {
        "job_id": job_id,
        "kind": job.get("kind"),
        "status": status,
        # label은 각 start_*_job이 생성 시점에 서버 완성 문장으로 합성해 job['_label']에
        # 저장해 둔다(§4.24 ① "프론트 포맷 분기 금지") — 이 함수는 값을 그대로 옮길 뿐,
        # 여기서 파일명·제목을 조립하지 않는다(LLM 0·DB 0 유지 — 조립에 DB 조회가 필요 없게
        # 이미 생성 시점에 확정해 둔 값만 쓴다).
        "label": job.get("_label") or job.get("kind"),
        "engine": job.get("_engine"),
        "model": job.get("_model"),
        "created_at": job["created_at"].isoformat(),
        "started_at": job["_dequeued_at"].isoformat() if job.get("_dequeued_at") else None,
        "finished_at": job["_finished_at"].isoformat() if job.get("_finished_at") else None,
        "progress": progress_snapshot(job) if status == "running" else None,
        "error_info": job.get("_error_info") if status in ("error", "interrupted") else None,
        "ref": job_ref(job),
        # S56(F63, 설계 §4.24 [S56]) — 반입 건 id(시작 API가 심은 값 그대로 · DB 조회 0).
        "run_id": job.get("_run_id"),
        "run_label": job.get("_run_label"),  # S57(FB-36) — 인메모리 파생 · DB 0
    }


def list_overview() -> dict:
    """`GET /api/llm/jobs`(설계 §4.24 ⓐ) — 인메모리 잡 레코드에서 파생(LLM 0·DB 0).
    정렬: running → queued(등록순) → 종료(최신순)."""
    _check_worker(start_if_never=False)  # 죽은 워커 발견 시에만 재기동(조회만으로도 복구)
    purge_expired()
    with JOBS_LOCK:
        snapshot = list(JOBS.items())
        current_job_id = running_ids()  # 실행 중 최대 2(레인당 1)
        paused = QUEUE_PAUSED

    running: List[dict] = []
    queued: List[dict] = []
    terminal: List[dict] = []
    for job_id, job in snapshot:
        item = job_list_item(job_id, job, current_job_id=current_job_id)
        if item["status"] == "running":
            running.append(item)
        elif item["status"] == "queued":
            queued.append(item)
        else:
            terminal.append(item)

    running.sort(key=lambda it: it["started_at"] or it["created_at"])  # 시작 시각순(최대 2)
    queued.sort(key=lambda it: it["created_at"])  # 전 레인 통산 등록순(오름차순)
    terminal.sort(key=lambda it: it["finished_at"] or it["created_at"], reverse=True)  # 최신순

    return {
        "queue": {"paused": paused, "concurrency": 1},
        "items": running + queued + terminal,
    }


def register_job_proc(job_id: str, proc: Optional[subprocess.Popen]) -> None:
    """S22(F48 ②) — CLI 서브프로세스 핸들을 잡 레코드에 등록(취소 엔드포인트가 다른
    스레드에서 이 핸들로 프로세스 트리를 종료한다). `None`이면 핸들 해제(종료 후 정리)."""
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is not None:
            job["_proc"] = proc


def job_label(job_id: str) -> Optional[str]:
    """S56(F63) — 잡의 서버 완성 라벨(`_label`) 조회(반입 건 label을 같은 문구로 맞춘다)."""
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        return job.get("_label") if job is not None else None


def set_job_run_label(job_ids: Sequence[str], label: Optional[str]) -> None:
    """S57(FB-36) — 존재하는 잡 레코드에 반입 건 라벨(`_run_label`)을 심는다. 인메모리만 ·
    label이 비면 no-op."""
    if not label:
        return
    with JOBS_LOCK:
        for job_id in job_ids:
            job = JOBS.get(job_id)
            if job is not None:
                job["_run_label"] = label
