"""잡 러너 — 인메모리 잡 레지스트리·큐·워커·취소·일시정지·ETA (stage-69 / V3-05 PR-B).

변환 서비스 모듈에서 **본문 그대로** 옮겨 온 것이다(이름에서 밑줄만 조정). 이 모듈은 표준 라이브러리와
`exceptions`만 끌어온다 — 서비스 계층·LLM 계층·DB 계층 의존 0(DB 접근 0). 의존은 변환 서비스 → 잡 러너 한 방향이다.

- 락 규율 무변: 잡 레코드 상태의 읽기·쓰기는 `JOBS_LOCK` 한 락 아래(설계 §4.24 ⓑ 취소-완료 레이스 직렬화) ·
  훅 호출과 파일·프로세스 IO는 락 밖.
- kind 분기는 `register_handler(kind, fn)`로 등록된 핸들러 조회로 대체됐다(`_job_ref`의 kind→참조 표는 순수 매핑).
- 실패 분류(`classify_failure`)와 훅·수집 콜백은 `configure(...)`로 주입된다.
  **PR-B 한정 임시 수단**: 훅 4종·실패 수집 콜백(`hook_*`·`collect_failure`)은 PR-C에서 `on_event` 구독으로 대체된다.
"""
from __future__ import annotations

import datetime as dt
import logging
import os
import queue
import subprocess
import threading
from typing import Any, Callable, Dict, List, Optional, Tuple

from exceptions import ConflictError, NotFoundError

_LOGGER = logging.getLogger(__name__)

JOB_TTL = dt.timedelta(hours=1)

JOBS: Dict[str, dict] = {}
JOBS_LOCK = threading.Lock()
QUEUE: "queue.Queue[str]" = queue.Queue()
WORKER_LOCK = threading.Lock()
WORKER_STARTED = False

# S22(F48 ①②③, 설계 §4.24) — 전역 잡 목록·취소·대기열 일시정지. 저장 지점은 전부
# 인메모리(DDL 0·settings 0) — `JOBS_LOCK`을 그대로 재사용해 직렬화한다(신규 락 추가 없음
# — 잡 레코드 상태 갱신·조회가 전부 이 한 락 아래 있어야 취소-완료 레이스가 정확히
# 직렬화된다, §4.24 ⓑ).
CURRENT_JOB_ID: Optional[str] = None  # 워커가 지금 실제로 처리 중인 job_id(큐 대기와 구분)
QUEUE_PAUSED = False  # 조회용 플래그(응답 표시) — 실제 보류는 아래 이벤트가 담당
QUEUE_RESUME_EVENT = threading.Event()
QUEUE_RESUME_EVENT.set()  # 기본 = 일시정지 아님

TERMINAL_JOB_STATES = ("done", "error", "cancelled")

# kind → 핸들러(`fn(job_id, job) -> result`). `register_handler`가 채운다.
_HANDLERS: Dict[str, Callable[[str, dict], Any]] = {}


def _noop(*args: Any, **kwargs: Any) -> None:
    return None


def _default_classify_failure(exc: Exception, job: dict, job_id: str) -> dict:
    return {"error": None, "error_info": job.get("_error_info"), "raw_output": None}


# 실패 분류 주입(`configure(classify_failure=…)`) — `fn(exc, job, job_id) -> {"error", "error_info", "raw_output"}`.
_CLASSIFY_FAILURE: Callable[[Exception, dict, str], dict] = _default_classify_failure
# PR-B 한정 임시 수단 — PR-C에서 `on_event` 구독(started·done·failed·cancelled)으로 대체된다.
_HOOKS: Dict[str, Callable[..., None]] = {
    "started": _noop,
    "done": _noop,
    "failed": _noop,
    "cancelled": _noop,
    "collect": _noop,
}


# 잡 종료 시 임시 파일 정리 콜백(`fn(job)`; `job`은 None일 수 있다) — 파일 변경 호출은 이 모듈에 두지 않는다.
_CLEANUP: Callable[[Optional[dict]], None] = _noop


def configure(
    *,
    cleanup: Optional[Callable[[Optional[dict]], None]] = None,
    classify_failure: Optional[Callable[[Exception, dict, str], dict]] = None,
    hook_started: Optional[Callable[..., None]] = None,
    hook_done: Optional[Callable[..., None]] = None,
    hook_failed: Optional[Callable[..., None]] = None,
    hook_cancelled: Optional[Callable[..., None]] = None,
    collect_failure: Optional[Callable[..., None]] = None,
) -> None:
    """실패 분류 함수와(PR-B 임시) 훅·수집 콜백을 주입한다. `None`인 인자는 기존 값을 유지한다."""
    global _CLASSIFY_FAILURE, _CLEANUP
    if cleanup is not None:
        _CLEANUP = cleanup
    if classify_failure is not None:
        _CLASSIFY_FAILURE = classify_failure
    for name, fn in (
        ("started", hook_started),
        ("done", hook_done),
        ("failed", hook_failed),
        ("cancelled", hook_cancelled),
        ("collect", collect_failure),
    ):
        if fn is not None:
            _HOOKS[name] = fn


def register_handler(kind: str, fn: Callable[[str, dict], Any]) -> None:
    """kind별 핸들러 등록(같은 kind 재등록은 덮어쓴다)."""
    _HANDLERS[kind] = fn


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


def submit(job_id: str, job: dict, *, wake: Optional[Callable[[], None]] = None) -> None:
    """등록 + 워커 확인 + 큐 투입(현행 `start_*`가 하던 3줄과 같은 순서).
    `wake`로 `convert_service._ensure_worker` 어댑터를 받아 쓴다(테스트가 무력화하는 패치 지점)."""
    with JOBS_LOCK:
        JOBS[job_id] = job
    (wake or ensure_worker)()
    QUEUE.put(job_id)


def current_job_id() -> Optional[str]:
    return CURRENT_JOB_ID


def set_current_job_id(job_id: Optional[str]) -> None:
    """`convert_service._CURRENT_JOB_ID` 속성 위임용(V-R4 임시 이음매)."""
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
def purge_expired(jobs: Optional[Dict[str, dict]] = None) -> None:
    """stage-58 규약 F — 종료 3상태 잡만 삭제(내부 `running`=대기·실행 중은 TTL 무관 보존).
    기준 시각 = `_finished_at`(없으면 `created_at`).

    `jobs` 인자 = V-R4 임시 이음매(V3-07에서 제거) — `convert_service._purge_expired_jobs`가
    자기 모듈 전역 `_JOBS`를 넘긴다(테스트가 그 이름을 새 dict로 바꿔 끼운다)."""
    if jobs is None:
        jobs = JOBS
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


def has_active_jobs(jobs: Optional[Dict[str, dict]] = None) -> bool:
    """종료 3상태가 아닌 잡(대기·실행 중)이 하나라도 있으면 True(stage-58 규약 J).
    `jobs` 인자 = V-R4 임시 이음매(V3-07에서 제거)."""
    if jobs is None:
        jobs = JOBS
    with JOBS_LOCK:
        return any(job.get("status") not in TERMINAL_JOB_STATES for job in jobs.values())


def ensure_worker() -> None:
    global WORKER_STARTED
    with WORKER_LOCK:
        if not WORKER_STARTED:
            thread = threading.Thread(target=worker_loop, daemon=True, name="convert-worker")
            thread.start()
            WORKER_STARTED = True


def worker_loop() -> None:
    global CURRENT_JOB_ID
    while True:
        job_id = QUEUE.get()
        # S22(F48 ③) — 일시정지는 "다음 잡 시작"만 보류한다. 이미 시작된(현재 처리 중인)
        # 잡은 이 지점을 지나지 않으므로 영향이 없다 — 이 대기 지점 1곳이 유일한 판정 지점
        # (설계 §4.24 결정 ③ "워커의 다음 잡 픽업 지점 1곳에서 판정").
        QUEUE_RESUME_EVENT.wait()
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if job is None or job.get("status") == "cancelled":
                # TTL 만료로 이미 지워졌거나, 대기 중(큐 제거 대상) 취소가 먼저 확정된 잡 —
                # 조용히 건너뛴다(§4.24 ②: queued → cancelled = 큐 제거, LLM 0).
                continue
            job["_dequeued_at"] = dt.datetime.now()
            CURRENT_JOB_ID = job_id
            started_snapshot = run_hook_snapshot(job_id, job)
        # S56(F63, 설계 §4.34 ③) — 반입 건 `job_started` 훅(락 밖 · best-effort · 잡 무영향).
        if started_snapshot is not None:
            _HOOKS["started"](
                started_snapshot["run_id"],
                job_id=job_id,
                job_kind=started_snapshot["kind"],
                is_split_piece=started_snapshot["is_split_piece"],
            )
        try:
            process_job(job_id)
        finally:
            with JOBS_LOCK:
                CURRENT_JOB_ID = None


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


def process_job(job_id: str) -> None:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if job is None:
        return  # TTL 만료로 이미 지워졌으면 조용히 무시
    done_snapshot: Optional[dict] = None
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
                started = job.get("_started_at") or now
                record_eta_sample(
                    job["kind"], job.get("_input_size") or 0, int((now - started).total_seconds() * 1000)
                )
                done_snapshot = run_hook_snapshot(job_id, job)
        # S56(F63, 설계 §4.34 ③) — 완료 훅(convert·fetch → preview_ready · answer_key →
        # preview_ready · split_analyze → split_analyzed). 락 밖 · best-effort · 잡 무영향.
        if done_snapshot is not None:
            _HOOKS["done"](
                done_snapshot["run_id"],
                job_id=job_id,
                job_kind=done_snapshot["kind"],
                preview_id=done_snapshot["preview_id"],
                chunk_index=done_snapshot["chunk_index"],
                chunks=done_snapshot["chunks"],
            )
    except JobCancelled:
        # S22(F48 ②) — 취소 확정 후 조기 종료 신호. 잡 상태는 `cancel_job`이 이미
        # 'cancelled'로 확정해 두었다 — 여기서는 아무 것도 기록하지 않는다(오류 아님).
        pass
    except Exception as exc:  # noqa: BLE001 - 잡 실패를 기록하고 워커는 계속 돈다
        collect_job_kind: Optional[str] = None
        collect_error_info: Optional[dict] = None
        collect_engine: Optional[str] = None
        collect_source_filename: Optional[str] = None
        collect_source_bytes: Optional[bytes] = None
        collect_raw_output: Optional[str] = None
        collect_run_id: Optional[int] = None
        failed_snapshot: Optional[dict] = None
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
                classified = _CLASSIFY_FAILURE(exc, job, job_id)
                job["error"] = classified["error"]
                job["_error_info"] = classified["error_info"]
                # S20(F46, 설계 §4.22 ① — 수집 훅 지점 1) — convert·fetch 잡 실패만 수집
                # 대상(대상 kind는 improve_service가 필터). best-effort — 값만 여기서
                # 스냅샷하고 실제 IO는 락 밖에서 수행한다(cases 파일 IO를 잡 락 아래
                # 두지 않는다). S23(F49 ㉳, §4.22 수집 지점 확장) — split_analyze 잡 실패도
                # 같은 규칙(대상 kind는 invalid_output 등 3종, too_large·환경 실패 제외)으로
                # 수집한다.
                failed_snapshot = run_hook_snapshot(job_id, job)
                # PR-B 임시 — kind 필터(convert·fetch·split_analyze)는 주입된 수집 콜백 쪽에 있다.
                collect_job_kind = job.get("kind")
                collect_run_id = job.get("_run_id")  # S56(FB-31) — 사례 ↔ 반입 건 연결
                collect_error_info = job.get("_error_info")
                collect_engine = job.get("_engine")
                collect_source_filename = job.get("_source_filename")
                collect_source_bytes = job.get("_source_bytes")
                collect_raw_output = classified["raw_output"]
        if collect_job_kind is not None:
            _HOOKS["collect"](
                collect_job_kind,
                collect_error_info,
                engine=collect_engine,
                source_filename=collect_source_filename,
                source_bytes=collect_source_bytes,
                output_text=collect_raw_output,
                run_id=collect_run_id,
            )
        # S56(F63, 설계 §4.34 ③) — `job_failed {error_kind, message}` 훅(락 밖 · best-effort).
        if failed_snapshot is not None:
            _HOOKS["failed"](
                failed_snapshot["run_id"],
                job_id=job_id,
                job_kind=failed_snapshot["kind"],
                error_kind=failed_snapshot["error_kind"],
                error_message=failed_snapshot["error_message"],
                is_split_piece=failed_snapshot["is_split_piece"],
            )
    finally:
        # 임시 파일 정리는 주입된 콜백이 맡는다(`configure(cleanup=…)` — 같은 위치·같은 시점).
        _CLEANUP(job)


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
        job["_finished_at"] = dt.datetime.now()
        usage = job.get("_usage") or {}
        if usage.get("input_tokens") or usage.get("output_tokens") or usage.get("cost_usd") is not None:
            usage_snapshot = {
                "input_tokens": usage.get("input_tokens", 0),
                "output_tokens": usage.get("output_tokens", 0),
                "cost_usd": usage.get("cost_usd"),
            }
        if job_id == CURRENT_JOB_ID:
            proc_to_kill = job.get("_proc")
            stream_to_close = job.get("_api_stream")
        cancelled_snapshot = run_hook_snapshot(job_id, job)

    if proc_to_kill is not None:
        terminate_process_tree(proc_to_kill)
    if stream_to_close is not None:
        try:
            stream_to_close.close()
        except Exception:  # noqa: BLE001 - 스트림 종료 실패는 취소 확정에 영향 없음
            _LOGGER.warning("API 엔진 스트림 종료 중 오류(취소는 이미 확정됨)", exc_info=True)

    # S56(F63, 설계 §4.34 ③) — `job_cancelled` 훅(취소 확정 후 · best-effort).
    if cancelled_snapshot is not None:
        _HOOKS["cancelled"](
            cancelled_snapshot["run_id"],
            job_id=job_id,
            job_kind=cancelled_snapshot["kind"],
            is_split_piece=cancelled_snapshot["is_split_piece"],
        )

    return {"status": "cancelled", "usage": usage_snapshot}


def dismiss(job_id: str) -> dict:
    """`DELETE /api/llm/jobs/{job_id}`(B2-1, 설계 §4.24 추기) — 목록에서 완전히 제거.

    **종료(done·error·cancelled) 잡만** 지울 수 있다 — running/queued을 지우면 진행 중인
    작업의 진행률·결과 연결(`ref`)을 잃어버리게 되므로 409. 미존재·TTL 만료는 404.
    잡은 애초에 인메모리뿐이라(§4.24 ① — 서버 재시작 시 소실) 이 삭제도 영속화하지
    않는다(이 단계 "하지 않는 것" — 잡 삭제의 서버 영속화)."""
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


def job_list_status(job_id: str, job: dict, *, current_job_id: Optional[str]) -> str:
    """목록 전용 파생 상태 — 종료 상태(done·error·cancelled)는 그대로, 내부 'running'
    literal은 실제로 지금 워커가 처리 중인지(`current_job_id`)로 running/queued를 가른다.
    각 kind의 기존 상태 엔드포인트(§4.10 등)는 이 파생을 쓰지 않는다(기존 계약 불변)."""
    raw = job.get("status")
    if raw in ("done", "error", "cancelled"):
        return raw
    return "running" if job_id == current_job_id else "queued"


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


def job_list_item(job_id: str, job: dict, *, current_job_id: Optional[str]) -> dict:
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
        "error_info": job.get("_error_info") if status == "error" else None,
        "ref": job_ref(job),
        # S56(F63, 설계 §4.24 [S56]) — 반입 건 id(시작 API가 심은 값 그대로 · DB 조회 0).
        "run_id": job.get("_run_id"),
        "run_label": job.get("_run_label"),  # S57(FB-36) — 인메모리 파생 · DB 0
    }


def list_overview() -> dict:
    """`GET /api/llm/jobs`(설계 §4.24 ⓐ) — 인메모리 잡 레코드에서 파생(LLM 0·DB 0).
    정렬: running → queued(등록순) → 종료(최신순)."""
    purge_expired()
    with JOBS_LOCK:
        snapshot = list(JOBS.items())
        current_job_id = CURRENT_JOB_ID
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

    queued.sort(key=lambda it: it["created_at"])  # 등록순(오름차순)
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
