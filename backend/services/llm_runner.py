"""LLM 실행기 3종 본체 (stage-67 B-5 · V3-03) — claude CLI · anthropic API · codex CLI.

분할 전 단일 서비스 모듈에 있던 실행기 본문을 **옮기기만** 한 모듈이다. 실행기는 잡을 모른다 — 잡 레지스트리
결합(활동 갱신·프로세스/스트림 핸들 등록·취소 확인)은 `RunHooks` 콜백으로 주입받는다
(`codex_adapter.run_exec`의 `on_activity`·`on_process_start` 선례).

의존 방향(단방향): `services.jobs → llm_runner → {job_runner · settings_service · llm_engine_service ·
codex_adapter · claude_cli_adapter · database}` — 이 모듈은 `services.jobs`를 import하지 않는다.
(stage-71 PR-C — 잡 결합 어댑터·엔진 호출 디스패치·폴백 루프가 이 모듈로 이동했다.)
"""
from __future__ import annotations

import json
import subprocess
import threading
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple, Type

import database
from database import BASE_DIR
from services import claude_cli_adapter, codex_adapter, job_runner, llm_engine_service, settings_service

# API 엔진 출력 상한 — 이미 스트리밍(messages.stream)이라 장시간 응답 자체는 문제 없다.
# 수십 문항짜리 실제 기출 PDF의 반입 JSON은 8192 토큰을 쉽게 넘어 잘림·파싱 실패를
# 일으키므로, sonnet 계열 모델의 최대 출력 한도 내에서 넉넉히 32000으로 잡는다(초과
# 모델이면 API가 400을 반환하므로 이 값이 안전 상한이다). CLI 경로는 별도 출력 상한이
# 없어 이 상수로 엔진 간 비대칭도 없앤다.
API_MAX_OUTPUT_TOKENS = 32000


class ClaudeCliError(Exception):
    """claude CLI 실행 실패/부재 — llm_engine_service.classify_cli_failure로 사람이 읽는
    error_info로 변환된 뒤에만 사용자에게 노출된다(원문 그대로 노출 금지)."""


@dataclass(frozen=True)
class RunHooks:
    on_activity: Callable[..., None]  # on_activity() / on_activity(usage={...})
    on_process: Callable[[Optional[subprocess.Popen]], None]  # CLI 프로세스 핸들 등록 / None = 해제
    on_api_stream: Callable[[Optional[Any]], None]  # API 스트림 핸들 등록 / None = 해제
    is_cancelled: Callable[[], bool]
    cancel_exc: Type[BaseException]  # 취소 확정 시 던질 예외형


# ---------------------------------------------------------------------------
# claude CLI 실행 — stream-json (S8, 잡 진행 가시화)
# ---------------------------------------------------------------------------
def find_claude_executable() -> str:
    exe = claude_cli_adapter.find_executable()
    if exe:
        return exe
    raise ClaudeCliError(
        "claude CLI를 찾을 수 없습니다. 설정 > LLM 엔진의 [설치] 버튼으로 설치하거나 PATH에 "
        "등록하세요. 설치 전까지는 API 엔진으로 전환하거나, 반입 화면에서 JSON을 직접 만들어 "
        "수동으로 반입해 주세요(A방식)."
    )


def run_claude_cli(prompt: str, *, timeout_seconds: int, model: Optional[str], hooks: RunHooks) -> str:
    """`--output-format stream-json`으로 실행해 스트림 이벤트마다 잡의 last_activity_at·
    usage를 갱신한다. 반환값은 최종 result 텍스트(기존 `_extract_text_result`와 동일 의미).

    `model`(설계 §4.23 ⓑ) — `None`이면 `--model` 플래그를 전달하지 않는다(사용자 CLI
    구성 기본값 — 무설정 시 동작 불변)."""
    exe = find_claude_executable()
    args = claude_cli_adapter.stream_args(exe, model)
    try:
        proc = subprocess.Popen(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(BASE_DIR),
        )
    except OSError as exc:
        raise ClaudeCliError(f"claude CLI 실행 파일을 찾지 못했습니다: {exc}") from exc

    # S22(F48 ②·ⓑ) — 취소 엔드포인트가 다른 스레드에서 이 핸들로 프로세스(트리)를 종료할 수
    # 있도록 잡 레코드에 등록한다(잡 종료 시 반드시 해제 — try/finally).
    hooks.on_process(proc)

    try:
        return _run_claude_cli_body(proc, prompt, timeout_seconds=timeout_seconds, hooks=hooks)
    finally:
        hooks.on_process(None)


def _run_claude_cli_body(
    proc: subprocess.Popen, prompt: str, *, timeout_seconds: int, hooks: RunHooks
) -> str:
    try:
        if proc.stdin is not None:
            proc.stdin.write(prompt)
            proc.stdin.close()
    except (BrokenPipeError, OSError):
        pass

    state: Dict[str, Any] = {
        "result_text": None,
        "is_error": False,
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }

    def _reader() -> None:
        if proc.stdout is None:
            return
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            etype = event.get("type")
            if etype == "assistant":
                message = event.get("message") or {}
                usage = message.get("usage") or {}
                if usage.get("input_tokens") is not None:
                    state["usage"]["input_tokens"] = usage["input_tokens"]
                if usage.get("output_tokens") is not None:
                    state["usage"]["output_tokens"] = usage["output_tokens"]
                hooks.on_activity(usage=dict(state["usage"]))
            elif etype in ("user", "system"):
                hooks.on_activity()
            elif etype == "result":
                state["is_error"] = bool(event.get("is_error"))
                result = event.get("result")
                state["result_text"] = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
                cost = event.get("total_cost_usd")
                if cost is not None:
                    hooks.on_activity(usage={"cost_usd": cost})
                hooks.on_activity()

    stderr_chunks: List[str] = []

    def _stderr_reader() -> None:
        if proc.stderr is None:
            return
        for line in proc.stderr:
            stderr_chunks.append(line)

    reader_thread = threading.Thread(target=_reader, daemon=True)
    stderr_thread = threading.Thread(target=_stderr_reader, daemon=True)
    reader_thread.start()
    stderr_thread.start()

    try:
        proc.wait(timeout=timeout_seconds)
    except subprocess.TimeoutExpired as exc:
        proc.kill()
        proc.wait()
        raise ClaudeCliError(
            f"claude CLI 실행이 {timeout_seconds}초 내에 끝나지 않았습니다(타임아웃). "
            "파일이 너무 크거나 응답이 지연되고 있을 수 있습니다."
        ) from exc
    # stdout·stderr 파이프를 각각 별도 스레드로 동시에 배수한다 — 한쪽만 읽으면 다른 쪽
    # 버퍼가 가득 차 자식 프로세스가 블로킹되는 교착 상태를 원천 차단한다.
    reader_thread.join(timeout=5)
    stderr_thread.join(timeout=5)
    stderr_text = "".join(stderr_chunks)

    # S22(F48 ②) — 취소 확정 잡은 프로세스가 어떻게 끝났든(킬로 인한 비정상 종료 포함)
    # 조기 종료 신호로 마무리한다 — 사용자에게는 이미 'cancelled'로 노출되므로 아래의
    # 일반 실패 분류(엔진 오류·폴백 시도)를 타지 않는다(§4.24 ⓑ, 결과 폐기).
    cancelled = hooks.is_cancelled()
    if cancelled:
        raise hooks.cancel_exc()

    if state["result_text"] is None:
        if proc.returncode != 0:
            raise ClaudeCliError(
                f"claude CLI 실행 실패(exit={proc.returncode}): {stderr_text.strip()[:4000]}"
            )
        raise ClaudeCliError("claude CLI 스트림에서 결과를 찾지 못했습니다.")

    if state["is_error"]:
        raise ClaudeCliError(f"claude 실행 결과가 오류를 반환했습니다: {str(state['result_text'])[:2000]}")

    return state["result_text"]


# ---------------------------------------------------------------------------
# API 엔진 실행 — anthropic SDK 스트리밍 (F34)
# ---------------------------------------------------------------------------
def run_api(
    prompt_text: str,
    *,
    file_blocks: Optional[List[dict]],
    timeout_seconds: int,
    model: str,
    max_tokens: int,
    hooks: RunHooks,
) -> str:
    try:
        import anthropic
    except ImportError as exc:
        raise llm_engine_service.ApiEngineError(
            "서버에 anthropic SDK가 설치되어 있지 않습니다.",
            kind="not_installed",
            action="서버에서 `pip install anthropic`을 실행하거나 CLI 엔진을 사용하세요.",
        ) from exc

    api_key = llm_engine_service.get_api_key()
    if not api_key:
        raise llm_engine_service.ApiEngineError(
            "API 키가 등록되어 있지 않습니다.",
            kind="not_installed",
            action="설정에서 API 키를 등록하거나 CLI 엔진을 사용하세요.",
        )

    client = anthropic.Anthropic(api_key=api_key, timeout=timeout_seconds)
    content_blocks: List[dict] = list(file_blocks or [])
    content_blocks.append({"type": "text", "text": prompt_text})

    text_parts: List[str] = []
    cancelled = False
    try:
        with client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": content_blocks}],
        ) as stream:
            # S22(F48 ②·ⓑ) — 취소 엔드포인트가 다른 스레드에서 이 핸들로 스트림(연결)을
            # 종료할 수 있도록 잡 레코드에 등록한다.
            hooks.on_api_stream(stream)
            for event in stream:
                etype = getattr(event, "type", None)
                if etype == "content_block_delta":
                    delta = getattr(event, "delta", None)
                    text = getattr(delta, "text", None) if delta is not None else None
                    if text:
                        text_parts.append(text)
                    hooks.on_activity()
                elif etype in ("message_start", "content_block_start", "message_delta", "ping"):
                    hooks.on_activity()
                if hooks.is_cancelled():
                    cancelled = True
                if cancelled:
                    break
            if cancelled:
                raise hooks.cancel_exc()
            final_message = stream.get_final_message()
        usage = getattr(final_message, "usage", None)
        if usage is not None:
            hooks.on_activity(
                usage={
                    "input_tokens": getattr(usage, "input_tokens", None),
                    "output_tokens": getattr(usage, "output_tokens", None),
                },
            )
    except anthropic.APIError as exc:
        raise llm_engine_service.ApiEngineError(str(exc), original=exc) from exc
    finally:
        hooks.on_api_stream(None)

    result_text = "".join(text_parts).strip()
    if not result_text:
        raise llm_engine_service.ApiEngineError(
            "API 엔진 응답이 비어 있습니다.", kind="other", action="잠시 후 다시 시도하세요."
        )
    return result_text


# ---------------------------------------------------------------------------
# codex CLI 실행
# ---------------------------------------------------------------------------
def run_codex(prompt: str, *, timeout_seconds: int, model: Optional[str], hooks: RunHooks) -> str:
    """`model`(설계 §4.23 ⓑ) — `None`이면 `-m` 플래그를 전달하지 않는다(현행 동작 불변)."""
    try:
        result = codex_adapter.run_exec(
            prompt,
            cwd=BASE_DIR,
            timeout_seconds=timeout_seconds,
            on_activity=lambda: hooks.on_activity(),
            model=model,
            on_process_start=lambda proc: hooks.on_process(proc),
        )
    finally:
        hooks.on_process(None)
    # S22(F48 ②) — 취소 확정 잡은(킬로 인한 비정상 종료로 CodexCliError가 나든, 정상
    # 종료로 결과가 나왔든) 조기 종료 신호로 마무리한다(§4.24 ⓑ, 결과 폐기).
    cancelled = hooks.is_cancelled()
    if cancelled:
        raise hooks.cancel_exc()
    return result


# ---------------------------------------------------------------------------
# 잡 결합 실행 어댑터 · 엔진 호출 공용 함수 · 폴백 루프 (stage-71 PR-C — 분할 전 단일 서비스 모듈에서 이동 · 본문 무변)
# ---------------------------------------------------------------------------
def _job_run_hooks(job_id: str) -> RunHooks:
    """실행기(`llm_runner`)가 잡 레지스트리에 닿는 지점을 콜백으로 묶는다 — 락 범위는 이동 전과
    같다. 잡이 레지스트리에 없으면 핸들 등록·해제는 무동작, 취소 확인은 False(`if job is not None`)."""

    def _on_api_stream(stream: Optional[Any]) -> None:
        with job_runner.JOBS_LOCK:
            job = job_runner.JOBS.get(job_id)
            if job is not None:
                job["_api_stream"] = stream

    def _is_cancelled() -> bool:
        with job_runner.JOBS_LOCK:
            job = job_runner.JOBS.get(job_id)
            return bool(job is not None and job.get("_cancel_requested"))

    return RunHooks(
        on_activity=lambda **kwargs: job_runner.touch_activity(job_id, **kwargs),
        on_process=lambda proc: job_runner.register_job_proc(job_id, proc),
        on_api_stream=_on_api_stream,
        is_cancelled=_is_cancelled,
        cancel_exc=job_runner.JobCancelled,
    )


def _run_claude_cli_streaming(
    prompt: str, *, timeout_seconds: int, job_id: str, model: Optional[str] = None
) -> str:
    """`--output-format stream-json`으로 실행해 스트림 이벤트마다 잡의 last_activity_at·
    usage를 갱신한다. 반환값은 최종 result 텍스트(기존 `_extract_text_result`와 동일 의미).

    `model`(설계 §4.23 ⓑ) — `None`이면 `--model` 플래그를 전달하지 않는다(사용자 CLI
    구성 기본값 — 무설정 시 동작 불변). 본체는 `llm_runner.run_claude_cli` — 이 어댑터는
    잡 결합(`_job_run_hooks`)만 주입한다(테스트 패치 지점)."""
    return run_claude_cli(
        prompt, timeout_seconds=timeout_seconds, model=model, hooks=_job_run_hooks(job_id)
    )


def _run_api_streaming(
    prompt_text: str,
    *,
    file_blocks: Optional[List[dict]],
    timeout_seconds: int,
    job_id: str,
    model: str,
) -> str:
    # 본체는 `llm_runner.run_api` — 이 어댑터는 잡 결합(`_job_run_hooks`)만 주입한다(테스트 패치 지점).
    return run_api(
        prompt_text,
        file_blocks=file_blocks,
        timeout_seconds=timeout_seconds,
        model=model,
        max_tokens=API_MAX_OUTPUT_TOKENS,
        hooks=_job_run_hooks(job_id),
    )


def _run_codex_streaming(
    prompt: str, *, timeout_seconds: int, job_id: str, model: Optional[str] = None
) -> str:
    """`model`(설계 §4.23 ⓑ) — `None`이면 `-m` 플래그를 전달하지 않는다(현행 동작 불변).
    본체는 `llm_runner.run_codex` — 이 어댑터는 잡 결합(`_job_run_hooks`)만 주입한다(테스트 패치 지점)."""
    return run_codex(
        prompt, timeout_seconds=timeout_seconds, model=model, hooks=_job_run_hooks(job_id)
    )


# ---------------------------------------------------------------------------
# 오류 처리 — 구조화 + 한도 기억 + (fallback='auto'면) 1회 자동 엔진 전환
# ---------------------------------------------------------------------------
def _handle_engine_failure(
    job_id: str, job: dict, engine: str, exc: Exception, attempted_fallback: bool
) -> bool:
    """엔진 실패를 error_info로 구조화하고 한도를 기억한다. fallback='auto'이고 priority상
    다음 available 엔진이 있으며 아직 폴백을 시도하지 않았다면 job['_engine']을 바꾸고
    True(재시도)를 반환한다. 그렇지 않으면 job['_error_info']를 채우고 False를 반환한다
    (호출부가 그대로 raise). 다음 후보는 항상 `llm.priority` 배열에서 찾는다(설계 §4.17 ③)
    — `other = "api" if engine == "cli" else "cli"` 류의 이항 분기는 두지 않는다.

    S22(F48 ②) — 취소가 확정된 잡은 폴백을 시도하지 않는다(취소 도중 발생한 예외를 "엔진
    실패"로 오분류해 다른 엔진으로 재시도하면 취소가 무력화된다) — 분류·한도 기억·재시도
    판단 전부 건너뛰고 즉시 False를 반환해 호출부가 그대로 raise하게 둔다(`_process_job`이
    이미 'cancelled'로 확정된 잡은 이 예외를 오류로 기록하지 않는다)."""
    if job.get("_cancel_requested"):
        return False
    base = llm_engine_service.classify_engine_failure(engine, exc)

    # 세션 팩토리는 호출 시점에 `database.SessionLocal`로 읽는다(테스트 격리 — conftest가 `database.SessionLocal`을 패치 · `job_store`와 같은 방식)
    db = database.SessionLocal()
    try:
        error_info = llm_engine_service.build_error_info(db, engine, base)
        llm_engine_service.remember_limit(db, engine, error_info)
        fallback_policy = settings_service.get_setting(db, "llm.fallback", "ask")
        next_engine = error_info.get("fallback_engine")
        # 검토 지적 ① — 폴백 시 선택 모델도 다음 엔진 기준으로 함께 갱신한다(같은 db
        # 세션 안에서 조회). 갱신하지 않으면 이전 엔진의 모델 id가 새 엔진에 그대로
        # 넘어가 존재하지 않는 모델로 호출되는 사고가 난다(설계 §4.23 ⓑ).
        next_model = llm_engine_service.get_selected_model(db, next_engine) if next_engine else None
    finally:
        db.close()

    llm_engine_service.record_engine_result(engine, success=False, error_kind=error_info["kind"])

    if not attempted_fallback and fallback_policy == "auto" and next_engine:
        with job_runner.JOBS_LOCK:
            job["_engine"] = next_engine
            job["_model"] = next_model
            job["_fallback_used"] = True
        return True

    with job_runner.JOBS_LOCK:
        job["_error_info"] = error_info
    return False


# ---------------------------------------------------------------------------
# 엔진 호출 공용 함수 (stage-67 V3-03) — 실행기 3종을 부르는 유일한 곳 + 폴백 루프
# ---------------------------------------------------------------------------
PromptBuilder = Callable[[str], Tuple[str, Optional[List[dict]]]]  # engine -> (prompt, api_file_blocks)


def _dispatch_engine_call(job_id: str, job: dict, engine: str, build_prompt: PromptBuilder) -> str:
    """현재 엔진용 프롬프트를 조립(`build_prompt(engine)`)해 해당 실행기를 1회 호출하고 성공을
    기록한다. 실행기는 호출 시점에 모듈 전역 이름으로 찾는다(테스트 패치 지점)."""
    prompt, blocks = build_prompt(engine)
    if engine == llm_engine_service.ENGINE_CLAUDE_CLI:
        text_result = _run_claude_cli_streaming(
            prompt, timeout_seconds=job["_timeout"], job_id=job_id, model=job.get("_model")
        )
    elif engine == llm_engine_service.ENGINE_CODEX_CLI:
        text_result = _run_codex_streaming(
            prompt, timeout_seconds=job["_timeout"], job_id=job_id, model=job.get("_model")
        )
    else:
        text_result = _run_api_streaming(
            prompt,
            file_blocks=blocks,
            timeout_seconds=job["_timeout"],
            job_id=job_id,
            model=job.get("_model") or llm_engine_service.DEFAULT_API_MODEL,
        )
    llm_engine_service.record_engine_result(engine, success=True)
    return text_result


def _run_llm_with_fallback(
    job_id: str, job: dict, build_prompt: PromptBuilder, *, fallback: bool = True
) -> str:
    """엔진 호출 + (fallback=True) 취소 체크·`llm_running` 단계·실패 처리·1회 자동 엔진 전환 루프.
    `fallback=False`는 단발 호출(취소 체크·단계 표시·실패 처리 0 — 회귀 재검증 전용).
    `preparing`·`parsing` 단계는 호출부 몫이다."""
    if not fallback:
        return _dispatch_engine_call(job_id, job, job["_engine"], build_prompt)
    attempted_fallback = False
    while True:
        job_runner.raise_if_cancelled(job)  # S22(F48 ②) — 취소 확정 시 다음 엔진 호출 전에 조기 종료
        engine = job["_engine"]
        job_runner.set_phase(job_id, "llm_running")
        try:
            return _dispatch_engine_call(job_id, job, engine, build_prompt)
        except (ClaudeCliError, llm_engine_service.ApiEngineError, codex_adapter.CodexCliError) as exc:
            if _handle_engine_failure(job_id, job, engine, exc, attempted_fallback):
                attempted_fallback = True
                continue
            raise
