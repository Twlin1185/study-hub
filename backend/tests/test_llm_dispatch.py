"""stage-67(V3-03) V-0 — 엔진 디스패치 10묶음 / 9함수의 **현행 동작을 고정하는 특성 테스트**.

이 파일은 `convert_service`의 엔진 호출 루프가 공용 함수로 교체되기 **전** 코드에서 먼저 통과시키고,
교체 커밋들 동안 **수정 없이** 계속 통과해야 한다(= "동작 무변"의 증명).

관찰 지점은 모듈 전역 이름뿐이다 — 실행기 3종(`_run_claude_cli_streaming`·`_run_codex_streaming`·
`_run_api_streaming`) · `_set_phase` · `_handle_engine_failure` · `llm_engine_service.record_engine_result` ·
`_raise_if_cancelled`(패치하지 않고 `job["_cancel_requested"]`로 구동) · `_JobCancelled`.
함수 내부 구조·지역 변수에는 의존하지 않는다. 실 프로세스·네트워크 호출 0(가짜 실행기만).

파싱 이후 단계(미리보기 생성·DB 저장 등)는 `_parse_json_payload`를 센티넬 예외로 끊어 건너뛴다 —
디스패치 구간(실행기 호출 → record → `parsing` 단계 진입)의 단언은 모두 수행된다.
"""
from pathlib import Path

import pytest

from services import convert_service, improve_service, llm_engine_service, preview_store
from services.jobs import answer_key as answer_key_job
from services.jobs import applied_exam as applied_exam_job
from services.jobs import improve_proposal as improve_proposal_job
from services.jobs import improve_regression as improve_regression_job
from services.jobs import split_analyze as split_analyze_job
from services.jobs import convert as convert_job
from services.jobs import fetch as fetch_job
from services.jobs import regenerate as regenerate_job
from services.jobs import _base as jobs_base
from services import job_runner, llm_output, llm_runner, storage_paths
from services import codex_adapter
from services.fetchers import registry as fetch_registry
from services.fetchers.base import FetchedExam, FetchedFile, FetchedQuestion

CLI = llm_engine_service.ENGINE_CLAUDE_CLI
CODEX = llm_engine_service.ENGINE_CODEX_CLI
API = llm_engine_service.ENGINE_CLAUDE_API
ENGINES = [CLI, CODEX, API]

JOB_ID = "job_dispatch"
TIMEOUT = 123
RESULT = "RESULT_TEXT"
MARKER = "MARKER_본문"
SRC_TEXT = (MARKER + "\n문제 1. 다음 중 올바른 것은?\n① 가나다 ② 라마바 ③ 사아자 ④ 차카타\n정답 ①\n") * 3
CATEGORY_PATH = "테스트자격증/필기/2024년 1회"


class _StopAfterParse(Exception):
    """파싱 이후 단계를 건너뛰기 위한 센티넬."""


# ---------------------------------------------------------------------------
# 가짜 실행기 · 관찰 장치
# ---------------------------------------------------------------------------
class _Rig:
    def __init__(self) -> None:
        self.calls: list = []  # 실행기 호출 기록(dict)
        self.phases: list = []  # `_set_phase` 호출의 phase 이름 순서
        self.records: list = []  # (engine, success) — record_engine_result
        self.handle_calls: list = []  # (job_id, engine, exc, attempted_fallback)
        self.script: dict = {e: [] for e in ENGINES}  # 엔진별 응답 대본(문자열 또는 예외)
        self.handle_script: list = []  # ("switch", engine, model) | ("cancel_switch", engine, model)
        self.parsed: list = []
        self.real_parse = False  # True면 `_parse_json_payload`가 실제 구현으로 위임(#9)

    def engines_called(self) -> list:
        return [c["engine"] for c in self.calls]


def _exc_for(engine: str) -> Exception:
    if engine == CLI:
        return convert_service.ClaudeCliError("cli boom")
    if engine == CODEX:
        return codex_adapter.CodexCliError("codex boom")
    return llm_engine_service.ApiEngineError("api boom", kind="other")


@pytest.fixture
def rig(monkeypatch) -> _Rig:
    r = _Rig()

    def _next(engine: str):
        queue = r.script[engine]
        item = queue.pop(0) if queue else RESULT
        if isinstance(item, Exception):
            raise item
        return item

    def fake_cli(prompt, *, timeout_seconds, job_id, model=None):
        r.calls.append(
            {"engine": CLI, "prompt": prompt, "file_blocks": None, "timeout_seconds": timeout_seconds,
             "job_id": job_id, "model": model}
        )
        return _next(CLI)

    def fake_codex(prompt, *, timeout_seconds, job_id, model=None):
        r.calls.append(
            {"engine": CODEX, "prompt": prompt, "file_blocks": None, "timeout_seconds": timeout_seconds,
             "job_id": job_id, "model": model}
        )
        return _next(CODEX)

    def fake_api(prompt_text, *, file_blocks, timeout_seconds, job_id, model):
        r.calls.append(
            {"engine": API, "prompt": prompt_text, "file_blocks": file_blocks, "timeout_seconds": timeout_seconds,
             "job_id": job_id, "model": model}
        )
        return _next(API)

    def fake_set_phase(job_id, phase, detail=None):
        r.phases.append(phase)

    def fake_record(engine, *, success, error_kind=None):
        r.records.append((engine, success))

    def fake_handle(job_id, job, engine, exc, attempted_fallback):
        r.handle_calls.append((job_id, engine, exc, attempted_fallback))
        if not r.handle_script:
            return False
        action, new_engine, new_model = r.handle_script.pop(0)
        job["_engine"] = new_engine
        job["_model"] = new_model
        if action == "cancel_switch":
            job["_cancel_requested"] = True
        return True

    real_parse = llm_output._parse_json_payload

    def fake_parse(text):
        if r.real_parse:
            return real_parse(text)
        r.parsed.append(text)
        raise _StopAfterParse()

    monkeypatch.setattr(llm_runner, "_run_claude_cli_streaming", fake_cli)
    monkeypatch.setattr(llm_runner, "_run_codex_streaming", fake_codex)
    monkeypatch.setattr(llm_runner, "_run_api_streaming", fake_api)
    monkeypatch.setattr(job_runner, "set_phase", fake_set_phase)
    monkeypatch.setattr(llm_runner, "_handle_engine_failure", fake_handle)
    monkeypatch.setattr(llm_output, "_parse_json_payload", fake_parse)
    monkeypatch.setattr(llm_engine_service, "record_engine_result", fake_record)
    monkeypatch.setattr(improve_service, "load_convert_prompt_with_casebook", lambda: "CONVERT_MD")
    monkeypatch.setattr(codex_adapter, "build_text_for_prompt", lambda path, group=None: "EXTRACTED_TEXT")
    return r


def _base_job(engine: str, model, **extra) -> dict:
    job = jobs_base._new_job_base("x", resolved_engine=engine, requested_engine="auto", model=model)
    job["_timeout"] = TIMEOUT
    job.update(extra)
    return job


def _src_bytes(enc: str) -> bytes:
    return SRC_TEXT.encode("cp949" if enc == "cp949" else "utf-8")


# ---------------------------------------------------------------------------
# 케이스 빌더 — (job, invoke, check) 반환. check(engine, call, job, enc)는 엔진별 프롬프트 형태를 고정한다.
# ---------------------------------------------------------------------------
def _check_fixed(engine, call, job, enc):
    assert call["prompt"] == job["_prompt"]
    assert call["file_blocks"] is None


def _write_src(tmp_path: Path, name: str, enc: str) -> Path:
    p = tmp_path / name
    p.write_bytes(_src_bytes(enc))
    return p


def _check_text_source(engine, call, job, enc, *, with_category: bool):
    """#1 convert · #5 answer_key 공통 — CLI는 파일 경로, codex·API는 추출 텍스트(API는 블록)."""
    prompt = call["prompt"]
    if with_category:
        assert prompt.startswith("CONVERT_MD")
        assert "분류 경로" in prompt
    recoded = job.get("_cli_recoded_path")
    if engine == CLI:
        path = recoded if (enc == "cp949") else job["_tmp_path"]
        assert path, "cp949면 CLI 재인코딩 tmp가 있어야 한다"
        assert str(Path(path).resolve()) in prompt
        assert MARKER not in prompt
        assert call["file_blocks"] is None
        if enc == "cp949":
            assert Path(recoded).read_bytes().decode("utf-8") == SRC_TEXT  # utf-8 재인코딩 본
            assert job["_extra_tmp_paths"] == [recoded]
        else:
            assert recoded is None and job["_extra_tmp_paths"] == []
    elif engine == CODEX:
        assert MARKER in prompt
        assert call["file_blocks"] is None
    else:
        assert MARKER not in prompt
        blocks = call["file_blocks"]
        assert blocks and blocks[0]["type"] == "text" and MARKER in blocks[0]["text"]


def _build_convert(engine, model, tmp_path, monkeypatch, enc):
    src = _write_src(tmp_path, "기출.txt", enc)
    job = _base_job(
        engine, model, _tmp_path=str(src), _source_filename="기출.txt", _category_path=CATEGORY_PATH
    )
    job["_source_bytes"] = src.read_bytes()
    invoke = lambda: convert_job._do_convert(JOB_ID, job)  # noqa: E731
    return job, invoke, lambda e, c, j, en: _check_text_source(e, c, j, en, with_category=True)


def _build_answer_key(engine, model, tmp_path, monkeypatch, enc):
    src = _write_src(tmp_path, "답지.txt", enc)
    job = _base_job(engine, model, _tmp_path=str(src), _source_filename="답지.txt")
    job["_source_bytes"] = src.read_bytes()
    invoke = lambda: answer_key_job._do_answer_key_job(JOB_ID, job)  # noqa: E731
    return job, invoke, lambda e, c, j, en: _check_text_source(e, c, j, en, with_category=False)


def _build_fetch_adapter(monkeypatch, fetched):
    class _Adapter:
        id = "fake"

        def fetch_exam(self, cert_ref, exam_ref, client, on_activity=None):
            return fetched

    adapter = _Adapter()
    monkeypatch.setattr(fetch_registry, "get_adapter", lambda aid: adapter)
    monkeypatch.setattr(fetch_registry, "new_client", lambda on_activity=None: object())


def _fetch_job(engine, model):
    return _base_job(
        engine,
        model,
        _adapter_id="fake",
        _cert_ref="cert",
        _exam_ref="exam",
        _fetch_source_url=None,
        _exam_key_override=None,
    )


def _build_fetch_file(engine, model, tmp_path, monkeypatch, enc):
    fetched = FetchedFile(
        filename="representative.pdf",
        data=b"%PDF-1.4 fake pdf body",
        content_type="application/pdf",
        cert_name="테스트자격증",
        exam_key="2024-1",
        exam_label="2024년 1회",
        level_hint="필기",
    )
    _build_fetch_adapter(monkeypatch, fetched)
    job = _fetch_job(engine, model)

    def check(e, call, j, en):
        prompt = call["prompt"]
        assert prompt.startswith("CONVERT_MD")
        assert "사이트 반입 — 추가 지시(엄수)" in prompt  # "\n\n" + directives 뒤붙임
        if e == CLI:
            assert str(Path(j["_tmp_path"]).resolve()) in prompt
            assert call["file_blocks"] is None
        elif e == CODEX:
            assert "EXTRACTED_TEXT" in prompt
            assert call["file_blocks"] is None
        else:
            assert call["file_blocks"][0]["type"] == "document"

    return job, (lambda: fetch_job._do_fetch(JOB_ID, job)), check


def _build_fetch_structured(engine, model, tmp_path, monkeypatch, enc):
    fetched = FetchedExam(
        cert_name="테스트자격증",
        exam_key="2024-1",
        exam_label="2024년 1회",
        level_hint="필기",
        questions=[FetchedQuestion(no=1, stem=MARKER, choices=["a", "b", "c", "d"], answer="1")],
    )
    _build_fetch_adapter(monkeypatch, fetched)
    job = _fetch_job(engine, model)

    def check(e, call, j, en):
        prompt = call["prompt"]  # 3엔진 같은 문자열 · file_blocks=None
        assert prompt.startswith("CONVERT_MD\n\n---\n\n")
        assert prompt.endswith("\n\n최종 출력은 순수 JSON 객체 하나만.")
        assert MARKER in prompt  # 구조화 텍스트가 directives에 포함
        assert call["file_blocks"] is None

    return job, (lambda: fetch_job._do_fetch(JOB_ID, job)), check


def _fixed_builder(func_name: str, **extra):
    def build(engine, model, tmp_path, monkeypatch, enc):
        job = _base_job(engine, model, _prompt="FIXED_PROMPT 고정 프롬프트", **extra)
        fn = getattr(next(m for m in (jobs_base, regenerate_job, answer_key_job, applied_exam_job, improve_proposal_job, split_analyze_job) if hasattr(m, func_name)), func_name)
        return job, (lambda: fn(JOB_ID, job)), _check_fixed

    return build


# 이름 → (빌더, 정상 경로 phase 순서, enc 변형들)
CASES = {
    "convert": (_build_convert, ["preparing", "llm_running", "parsing"], ("utf8", "cp949")),
    "fetch_file": (_build_fetch_file, ["fetching", "preparing", "llm_running", "parsing"], ("utf8",)),
    "fetch_structured": (
        _build_fetch_structured,
        ["fetching", "fetching", "preparing", "llm_running", "parsing"],
        ("utf8",),
    ),
    "regenerate": (_fixed_builder("_do_regenerate"), ["preparing", "llm_running", "parsing"], ("utf8",)),
    "answer_key": (_build_answer_key, ["preparing", "llm_running", "parsing"], ("utf8", "cp949")),
    "text_prompt": (_fixed_builder("_run_text_prompt"), ["preparing", "llm_running"], ("utf8",)),
    "applied_exam": (_fixed_builder("_do_applied_exam_job"), ["preparing", "llm_running", "parsing"], ("utf8",)),
    "improve_proposal": (
        _fixed_builder("_do_improve_proposal_job"),
        ["preparing", "llm_running", "parsing"],
        ("utf8",),
    ),
    "split_analyze": (
        _fixed_builder("_do_split_analyze_job", _split_id="spl_x"),
        ["preparing", "llm_running", "parsing"],
        ("utf8",),
    ),
}

BASIC_PARAMS = [(name, enc) for name, (_b, _p, encs) in CASES.items() for enc in encs]
LOOP_NAMES = list(CASES)
TRANSITIONS = [(CLI, API), (API, CODEX), (CODEX, CLI)]
MODELS = [None, "model-x"]


def _expected_model(engine: str, model):
    if model:
        return model
    return llm_engine_service.DEFAULT_API_MODEL if engine == API else None


def _run(invoke):
    """파싱 센티넬을 정상 종료로 취급한다."""
    try:
        return invoke()
    except _StopAfterParse:
        return None


def _build(name, engine, model, tmp_path, monkeypatch, enc="utf8"):
    return CASES[name][0](engine, model, tmp_path, monkeypatch, enc)


# ---------------------------------------------------------------------------
# ⓐⓑⓒⓓ + ⓘ — 묶음별 기본 디스패치 (9함수 × 엔진 3종 × 모델 유무)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("model", MODELS)
@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("name,enc", BASIC_PARAMS)
def test_basic_dispatch(name, enc, engine, model, rig, tmp_path, monkeypatch):
    job, invoke, check = _build(name, engine, model, tmp_path, monkeypatch, enc)

    result = _run(invoke)

    # ⓐ 선택 엔진의 실행기만 정확히 1회
    assert rig.engines_called() == [engine]
    call = rig.calls[0]
    # ⓑ 프롬프트 · timeout · job_id · model
    check(engine, call, job, enc)
    assert call["timeout_seconds"] == TIMEOUT == job["_timeout"]
    assert call["job_id"] == JOB_ID
    assert call["model"] == _expected_model(engine, model)
    # ⓒ 단계 순서
    assert rig.phases == CASES[name][1]
    # ⓓ 성공 기록 1회 · 실패 처리기 미호출
    assert rig.records == [(engine, True)]
    assert rig.handle_calls == []
    if name == "text_prompt":
        assert result == RESULT
    else:
        assert rig.parsed == [RESULT]  # 응답 원문이 그대로 파서로 간다


# ---------------------------------------------------------------------------
# ⓔⓕⓖⓗ — 폴백 루프 공통 (8개 루프 전부 × 엔진 전환 3종)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("src,dst", TRANSITIONS)
@pytest.mark.parametrize("name", LOOP_NAMES)
def test_fallback_retries_with_new_engine_and_prompt(name, src, dst, rig, tmp_path, monkeypatch):
    """ⓔ 실패 → `_handle_engine_failure` 참 → 새 엔진의 실행기가 새 엔진용 프롬프트·모델로 다시 불린다."""
    job, invoke, check = _build(name, src, "old-model", tmp_path, monkeypatch)
    exc = _exc_for(src)
    rig.script[src] = [exc]
    rig.handle_script = [("switch", dst, "new-model")]

    _run(invoke)

    assert rig.engines_called() == [src, dst]
    assert rig.handle_calls == [(JOB_ID, src, exc, False)]
    first, second = rig.calls
    assert first["model"] == _expected_model(src, "old-model")
    assert second["model"] == "new-model"
    assert second["timeout_seconds"] == TIMEOUT and second["job_id"] == JOB_ID
    check(dst, second, job, "utf8")
    assert rig.records == [(dst, True)]  # 실패 기록은 `_handle_engine_failure` 몫(가짜라 0)
    assert rig.phases.count("llm_running") == 2
    assert rig.phases[-1] == CASES[name][1][-1]


@pytest.mark.parametrize("src,dst", TRANSITIONS)
@pytest.mark.parametrize("name", LOOP_NAMES)
def test_second_failure_propagates_without_retry(name, src, dst, rig, tmp_path, monkeypatch):
    """ⓕ 폴백 뒤 두 번째 실패는 재시도 없이 전파 — 두 번째 `_handle_engine_failure`는 attempted_fallback=True."""
    job, invoke, _check = _build(name, src, None, tmp_path, monkeypatch)
    exc1, exc2 = _exc_for(src), _exc_for(dst)
    rig.script[src] = [exc1]
    rig.script[dst] = [exc2]
    rig.handle_script = [("switch", dst, None)]  # 두 번째 호출은 대본 소진 → False

    with pytest.raises(type(exc2)) as info:
        invoke()

    assert info.value is exc2
    assert rig.engines_called() == [src, dst]
    assert rig.handle_calls == [(JOB_ID, src, exc1, False), (JOB_ID, dst, exc2, True)]
    assert rig.records == []
    assert rig.parsed == []


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("name", LOOP_NAMES)
def test_handler_false_propagates_immediately(name, engine, rig, tmp_path, monkeypatch):
    """ⓖ `_handle_engine_failure`가 거짓이면 즉시 전파(재시도 0)."""
    job, invoke, _check = _build(name, engine, None, tmp_path, monkeypatch)
    exc = _exc_for(engine)
    rig.script[engine] = [exc]

    with pytest.raises(type(exc)) as info:
        invoke()

    assert info.value is exc
    assert rig.engines_called() == [engine]
    assert rig.handle_calls == [(JOB_ID, engine, exc, False)]
    assert rig.records == []
    assert "parsing" not in rig.phases


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("name", LOOP_NAMES)
def test_cancel_requested_blocks_executor(name, engine, rig, tmp_path, monkeypatch):
    """ⓗ 취소 확정 잡은 실행기 호출 0 · `_JobCancelled` — `llm_running` 단계에도 들어가지 않는다."""
    job, invoke, _check = _build(name, engine, None, tmp_path, monkeypatch)
    job["_cancel_requested"] = True

    with pytest.raises(convert_service._JobCancelled):
        invoke()

    assert rig.calls == []
    assert rig.handle_calls == []
    assert rig.records == []
    assert "llm_running" not in rig.phases


@pytest.mark.parametrize("src,dst", TRANSITIONS)
@pytest.mark.parametrize("name", LOOP_NAMES)
def test_cancel_between_fallback_attempts(name, src, dst, rig, tmp_path, monkeypatch):
    """ⓗ' 폴백 재시도 사이에 취소가 확정되면 다음 엔진 실행기를 부르기 전에 `_JobCancelled`."""
    job, invoke, _check = _build(name, src, None, tmp_path, monkeypatch)
    rig.script[src] = [_exc_for(src)]
    rig.handle_script = [("cancel_switch", dst, None)]

    with pytest.raises(convert_service._JobCancelled):
        invoke()

    assert rig.engines_called() == [src]
    assert len(rig.handle_calls) == 1
    assert rig.records == []


# ---------------------------------------------------------------------------
# #9 `_regression_run_case` — 단발(루프·취소 체크·_set_phase 없음) · 실패 시 `_handle_engine_failure` 미경유
# ---------------------------------------------------------------------------
def _regression_setup(engine, model, monkeypatch, enc, original_kind="invalid_output"):
    data = _src_bytes(enc)
    monkeypatch.setattr(preview_store, "read_source_bytes", lambda hash12: data)
    record = {
        "case_id": "fc_disp01",
        "kind": original_kind,
        "source": {"hash12": "a" * 12, "filename": "src.txt"},
    }
    job = {"_engine": engine, "_timeout": TIMEOUT, "_model": model, "_extra_tmp_paths": []}
    return job, record


@pytest.mark.parametrize("model", MODELS)
@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("enc", ["utf8", "cp949"])
def test_regression_single_shot_dispatch(enc, engine, model, rig, monkeypatch):
    rig.real_parse = True
    job, record = _regression_setup(engine, model, monkeypatch, enc)
    rig.script[engine] = ["not json at all"]

    outcome, detail = improve_regression_job._regression_run_case(JOB_ID, job, record)

    assert rig.engines_called() == [engine]
    call = rig.calls[0]
    assert call["timeout_seconds"] == TIMEOUT and call["job_id"] == JOB_ID
    assert call["model"] == _expected_model(engine, model)
    assert call["prompt"].startswith("CONVERT_MD")
    if engine == CLI:
        # CLI는 항상 tmp 파일 경로 전달(cp949면 utf-8 재인코딩본) — 케이스 tmp는 `_extra_tmp_paths`에 등록
        assert len(job["_extra_tmp_paths"]) == 1
        assert str(Path(job["_extra_tmp_paths"][0]).resolve()) in call["prompt"]
        assert MARKER not in call["prompt"]
        assert call["file_blocks"] is None
    elif engine == CODEX:
        assert MARKER in call["prompt"] and job["_extra_tmp_paths"] == []
        assert call["file_blocks"] is None
    else:
        assert MARKER not in call["prompt"] and job["_extra_tmp_paths"] == []
        assert call["file_blocks"][0]["type"] == "text" and MARKER in call["file_blocks"][0]["text"]
    # 단계 표시 없음(호출부가 이미 설정) · 성공 기록 1회 · 실패 처리기 0
    assert rig.phases == []
    assert rig.records == [(engine, True)]
    assert rig.handle_calls == []
    assert "_error_info" not in job
    # 응답이 JSON이 아니므로 invalid_output 재현 — 원 사례가 invalid_output이면 still_failing
    assert outcome == "still_failing"
    assert isinstance(detail, str) and detail.startswith("재현 결과")


@pytest.mark.parametrize("original_matches", [True, False])
@pytest.mark.parametrize("engine", ENGINES)
def test_regression_failure_skips_handler_and_maps_kind(engine, original_matches, rig, monkeypatch):
    """ⓙ 실패 시 `_handle_engine_failure` 0회 · `record_engine_result(success=False)` 0회 ·
    `_error_info` 없음 · outcome은 `classify_engine_failure` kind와 원 사례 kind의 비교 결과."""
    exc = _exc_for(engine)
    new_kind = llm_engine_service.classify_engine_failure(engine, exc).get("kind") or "other"
    original_kind = new_kind if original_matches else "zz_other_kind"
    rig.real_parse = True
    job, record = _regression_setup(engine, None, monkeypatch, "utf8", original_kind=original_kind)
    rig.script[engine] = [exc]

    outcome, detail = improve_regression_job._regression_run_case(JOB_ID, job, record)

    assert rig.engines_called() == [engine]  # 재시도 없음
    assert rig.handle_calls == []
    assert rig.records == []
    assert "_error_info" not in job
    assert rig.phases == []
    assert outcome == ("still_failing" if original_matches else "failed_differently")
    assert detail.startswith("재현 결과")


def test_regression_ignores_cancel_flag(rig, monkeypatch):
    """#9에는 `_raise_if_cancelled`가 없다 — 취소 플래그가 있어도 실행기는 호출된다(취소 확인은 호출부 몫)."""
    job, record = _regression_setup(CODEX, None, monkeypatch, "utf8")
    job["_cancel_requested"] = True
    rig.script[CODEX] = [_exc_for(CODEX)]

    improve_regression_job._regression_run_case(JOB_ID, job, record)

    assert rig.engines_called() == [CODEX]


# ---------------------------------------------------------------------------
# stage-68 V-1 (FB-54 ⓑ) — cp949 재인코딩 tmp는 **CLI 분기에서만 지연 생성**된다.
# ---------------------------------------------------------------------------
CP949_BUILDERS = ["convert", "answer_key"]


@pytest.mark.parametrize("engine", [CODEX, API])
@pytest.mark.parametrize("name", CP949_BUILDERS)
def test_cp949_non_cli_engine_creates_no_recoded_tmp(name, engine, rig, tmp_path, monkeypatch):
    """convert·answer_key × {codex, API} × cp949 단발 — CLI가 아니면 재인코딩 tmp·정리 목록이 비어 있다."""
    job, invoke, _check = _build(name, engine, None, tmp_path, monkeypatch, "cp949")

    _run(invoke)

    assert rig.engines_called() == [engine]
    assert job.get("_cli_recoded_path") is None
    assert job["_extra_tmp_paths"] == []


@pytest.mark.parametrize("src", [CODEX, API])
@pytest.mark.parametrize("name", CP949_BUILDERS)
def test_cp949_recoded_tmp_created_only_at_fallback_to_cli(name, src, rig, tmp_path, monkeypatch):
    """convert·answer_key × 전환 {codex→CLI, API→CLI} × cp949 — 첫 실패 처리 시점에는 재인코딩 tmp가 없고,
    폴백 뒤(CLI 호출)에 지연 생성되어 utf-8 본 · 정리 목록 등록 · CLI 프롬프트가 그 경로를 싣는다."""
    job, invoke, _check = _build(name, src, None, tmp_path, monkeypatch, "cp949")
    rig.script[src] = [_exc_for(src)]
    rig.handle_script = [("switch", CLI, None)]
    seen_at_failure: list = []
    inner_handle = llm_runner._handle_engine_failure  # rig가 패치한 가짜

    def observing_handle(job_id, job_, engine, exc, attempted_fallback):
        seen_at_failure.append((job_.get("_cli_recoded_path"), list(job_["_extra_tmp_paths"])))
        return inner_handle(job_id, job_, engine, exc, attempted_fallback)

    monkeypatch.setattr(llm_runner, "_handle_engine_failure", observing_handle)

    _run(invoke)

    assert rig.engines_called() == [src, CLI]
    assert seen_at_failure == [(None, [])]  # 첫 실패 처리 시점 — tmp 없음
    recoded = job.get("_cli_recoded_path")
    assert recoded, "폴백 뒤에는 CLI용 재인코딩 tmp가 있어야 한다"
    assert Path(recoded).read_bytes().decode("utf-8") == SRC_TEXT  # utf-8 재인코딩 본
    assert job["_extra_tmp_paths"] == [recoded]
    assert str(Path(recoded).resolve()) in rig.calls[1]["prompt"]
    assert MARKER not in rig.calls[1]["prompt"]


# ---------------------------------------------------------------------------
# stage-69 PR-A (FB-55 ⓐ) — **판별군(pdf · image · docx · xlsx)별 잡 수준 스모크** (추가만 — 위 기존 함수 무수정).
#
# 위 케이스들은 `.txt`(text 군)만 만들어 `_build_prompt` 분기 중 pdf·image·docx·xlsx 가지를 잡 수준에서 거치지
# 않았다. 여기서는 `_do_convert` · `_do_answer_key_job` · `_regression_run_case` × 4군 × 엔진 3종에서
#   (1) 첨부 방식별로 빌더가 받는 것 — CLI/codex 추출 = `tmp_path` 파일(바이트 = 원본) · 임베드 = 추출 텍스트 ·
#       API = base64 블록,
#   (2) `_do_convert`가 `create_preview`에 넘기는 `source_bytes`(= 원본 바이트)·`source_text`
# 를 고정한다. 단계 4(원본 바이트의 `_source_bytes` 키 → `_tmp_path` 파일 이전) 전후로 같은 단언이 통과해야 하므로
# 잡에는 `_source_bytes`와 `_tmp_path` 실제 파일(`CONVERT_TMP_DIR` 직속)을 **같은 바이트로** 둘 다 준비한다.
# 표본은 `test_doc_format_detect`의 docx·xlsx 생성기 재사용 — 새 바이너리 표본 0.
# ---------------------------------------------------------------------------
import base64  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from services import import_service  # noqa: E402
from test_doc_format_detect import _make_docx_bytes, _make_xlsx_bytes  # noqa: E402

SMOKE_GROUPS = ["pdf", "image", "docx", "xlsx"]
SMOKE_MARK = {"docx": "DOCX_마커_본문", "xlsx": "XLSX_마커_셀"}


def _smoke_sample(group: str):
    """(파일명, 원본 바이트) — pdf·image는 매직 바이트만, docx·xlsx는 실제 생성기."""
    if group == "pdf":
        return "smoke.pdf", b"%PDF-1.4 smoke pdf body"
    if group == "image":
        return "smoke.png", b"\x89PNG\r\n\x1a\n" + b"smoke-image-body"
    if group == "docx":
        return "smoke.docx", _make_docx_bytes(paragraphs=[SMOKE_MARK["docx"], "둘째 문단"])
    return "smoke.xlsx", _make_xlsx_bytes({"시트1": [[SMOKE_MARK["xlsx"], "값"]]})


def _smoke_tmp_file(tag: str, filename: str, data: bytes) -> Path:
    """`storage_paths.CONVERT_TMP_DIR`(conftest 격리값) **직속** 파일 — 원본 바이트의 `_tmp_path` 표현."""
    directory = storage_paths.CONVERT_TMP_DIR
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"smoke_{tag}_{filename}"
    path.write_bytes(data)
    return path


@pytest.fixture
def smoke(rig, monkeypatch):
    """rig 위에 — codex 추출 호출 기록 · 파싱 통과 · `create_preview` 가로채기."""
    state = SimpleNamespace(codex_calls=[], previews=[], real_parse=False)
    rig_parse = llm_output._parse_json_payload  # rig의 센티넬 파서(`rig.real_parse`면 실제 파서로 위임)

    def parse_stub(text):
        if state.real_parse:
            return rig_parse(text)
        return {"documents": [], "items": []}

    def fake_text_for_prompt(path, group=None):
        # 호출 시점의 파일 내용을 함께 기록한다(추출기에 원본 바이트가 그대로 가는지)
        state.codex_calls.append((Path(path), group, Path(path).read_bytes()))
        return "EXTRACTED_TEXT"

    def fake_create_preview(db, **kwargs):
        state.previews.append(kwargs)
        return SimpleNamespace(preview_id="pv_smoke")

    monkeypatch.setattr(codex_adapter, "build_text_for_prompt", fake_text_for_prompt)
    monkeypatch.setattr(llm_output, "_parse_json_payload", parse_stub)
    monkeypatch.setattr(import_service, "create_preview", fake_create_preview)
    return state


def _check_smoke_attach(engine, group, call, attach_path, data, codex_calls):
    """엔진 × 판별군 → 첨부 방식의 관찰 결과를 단언한다.
    `attach_path` = 그 잡이 원본으로 쓰는 파일(convert·답지 = `_tmp_path` · 회귀 = 케이스 tmp, B군은 None 허용)."""
    prompt, blocks = call["prompt"], call["file_blocks"]
    is_b = group in ("docx", "xlsx")
    if engine == CLI:
        assert blocks is None and codex_calls == []
        if is_b:  # 추출 텍스트 임베드 — 파일 경로는 프롬프트에 없다
            assert SMOKE_MARK[group] in prompt
            if attach_path is not None:
                assert str(attach_path.resolve()) not in prompt
        else:  # 파일 경로 전달
            assert str(attach_path.resolve()) in prompt and attach_path.read_bytes() == data
    elif engine == CODEX:
        assert blocks is None
        if is_b:
            assert SMOKE_MARK[group] in prompt and codex_calls == []
        else:  # pypdf 등 추출 위임 — 추출기가 받는 파일 = 원본 바이트 · 판별군 전달
            assert len(codex_calls) == 1
            cpath, cgroup, cbytes = codex_calls[0]
            assert cgroup == group and cbytes == data
            if attach_path is not None:
                assert cpath.resolve() == attach_path.resolve()
            assert "EXTRACTED_TEXT" in prompt
    else:
        assert codex_calls == []
        if is_b:  # API도 B군은 텍스트 블록 임베드
            assert len(blocks) == 1 and blocks[0]["type"] == "text" and SMOKE_MARK[group] in blocks[0]["text"]
            assert SMOKE_MARK[group] not in prompt
        else:
            kind, media = ("document", "application/pdf") if group == "pdf" else ("image", "image/png")
            assert blocks == [
                {"type": kind, "source": {"type": "base64", "media_type": media,
                                          "data": base64.b64encode(data).decode("ascii")}}
            ]


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("group", SMOKE_GROUPS)
def test_smoke_convert_builder_inputs_and_create_preview_source_bytes(group, engine, rig, smoke):
    filename, data = _smoke_sample(group)
    src = _smoke_tmp_file(f"cvt_{engine}", filename, data)
    job = _base_job(engine, None, _tmp_path=str(src), _source_filename=filename)
    job["_source_bytes"] = data  # 단계 4 전후 공통 — 정본 바이트는 `_tmp_path` 파일과 같다

    result = convert_job._do_convert(JOB_ID, job)

    assert result == {"result_preview_id": "pv_smoke"}
    assert rig.engines_called() == [engine]
    assert rig.phases == ["preparing", "llm_running", "parsing", "preview_building"]
    _check_smoke_attach(engine, group, rig.calls[0], src, data, smoke.codex_calls)
    assert job["_extra_tmp_paths"] == []  # utf-8 텍스트가 아니면 재인코딩 tmp 없음
    (kwargs,) = smoke.previews
    assert kwargs["source_bytes"] == data  # 판별·저장에 쓰이는 원본 = tmp 파일과 같은 바이트
    assert kwargs["source_filename"] == filename
    assert kwargs["preserve"] is True and kwargs["gate"] is True and kwargs["strict"] is True
    if group in ("docx", "xlsx"):
        assert SMOKE_MARK[group] in kwargs["source_text"]  # 잡당 계산한 추출 텍스트를 그대로 넘긴다
    else:
        assert kwargs["source_text"] is None  # pdf·image는 create_preview가 자체 추출


@pytest.mark.parametrize("group", SMOKE_GROUPS)
def test_smoke_convert_skip_source_save_passes_no_source_to_create_preview(group, rig, smoke):
    """분할 조각 전용 `_skip_source_save` — 원본 바이트·파일명을 넘기지 않는다(새 원본 저장 금지)."""
    filename, data = _smoke_sample(group)
    src = _smoke_tmp_file("cvt_skip", filename, data)
    job = _base_job(CLI, None, _tmp_path=str(src), _source_filename=filename, _skip_source_save=True)
    job["_source_bytes"] = data

    convert_job._do_convert(JOB_ID, job)

    (kwargs,) = smoke.previews
    assert kwargs["source_bytes"] is None and kwargs["source_filename"] is None
    assert (kwargs["source_text"] is not None) == (group in ("docx", "xlsx"))


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("group", SMOKE_GROUPS)
def test_smoke_answer_key_builder_inputs(group, engine, rig, smoke):
    filename, data = _smoke_sample(group)
    src = _smoke_tmp_file(f"ak_{engine}", filename, data)
    job = _base_job(engine, None, _tmp_path=str(src), _source_filename=filename)
    job["_source_bytes"] = data

    result = answer_key_job._do_answer_key_job(JOB_ID, job)

    assert result == {"items": []}
    assert rig.engines_called() == [engine]
    assert rig.phases == ["preparing", "llm_running", "parsing"]
    _check_smoke_attach(engine, group, rig.calls[0], src, data, smoke.codex_calls)
    assert smoke.previews == []  # 답지 가공은 미리보기를 만들지 않는다


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("group", SMOKE_GROUPS)
def test_smoke_regression_case_builder_inputs(group, engine, rig, smoke, monkeypatch):
    filename, data = _smoke_sample(group)
    monkeypatch.setattr(preview_store, "read_source_bytes", lambda hash12: data)
    rig.real_parse = True  # `_parse_json_payload` 센티넬 대신 실제 파서 — "not json"이면 단발 종료
    smoke.real_parse = True
    rig.script[engine] = ["not json at all"]
    record = {
        "case_id": "fc_smoke01", "kind": "invalid_output",
        "source": {"hash12": "b" * 12, "filename": filename},
    }
    job = {"_engine": engine, "_timeout": TIMEOUT, "_model": None, "_extra_tmp_paths": []}

    outcome, _detail = improve_regression_job._regression_run_case(JOB_ID, job, record)

    assert outcome == "still_failing"
    assert rig.engines_called() == [engine]
    is_b = group in ("docx", "xlsx")
    attach_path = None
    if is_b:  # 임베드 — 케이스 tmp 없음
        assert job["_extra_tmp_paths"] == []
    else:  # pdf·image — 파일 경로 전달(CLI)·추출(codex)·API 블록 모두 케이스 tmp를 쓴다
        assert len(job["_extra_tmp_paths"]) == 1
        attach_path = Path(job["_extra_tmp_paths"][0])
        assert attach_path.read_bytes() == data  # 케이스 tmp = sources 원본 바이트 그대로
        assert attach_path.parent.resolve() == storage_paths.CONVERT_TMP_DIR.resolve()
    _check_smoke_attach(engine, group, rig.calls[0], attach_path, data, smoke.codex_calls)
    assert smoke.previews == []
