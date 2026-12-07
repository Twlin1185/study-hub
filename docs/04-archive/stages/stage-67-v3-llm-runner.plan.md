# Stage 67 — V3-03 LLM 호출 단일화: 엔진 디스패치·폴백 루프 10묶음 → 1곳 · 실행기 `llm_runner.py` 이동 · 진단 ping 인자 통일 (v2.0.x · 사소)

> 상태: **완료 · 발행 v2.07.5(2026-12-07 · 단독 발행 · 사용자 지시)** · 구현·검토 2026-12-07 · DoD 1~7 충족 · Opus 검토 **통과**(치명 0 · 중요 0 · 경미 1 — 이 stage에서 고치지 않고 FB-54ⓑ 등재) · 머지 PR #136~#139 + 문서 PR · 경위 = §7 · 편성 2026-12-07 · 번호 67 · 선행 = V3-P1(stage-65·66 — **충족** · v2.07.4 발행) · 진행 중 stage 0 · **사용자 확정 대기 0**(세부 규약 §2는 위임 판정 = 권고안 확정 · 이견 시 해당 규약만 변경) · **사용자 확인 항목 0**(실 CLI 호출 1회는 메인 세션 몫 — 이 PC에 CLI가 없거나 미로그인이면 그때만 사용자 항목으로 전환 · §5).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기·문서·운영 정비"): 동작 무변 리팩토링. 새 기능 표면 0 · DDL 0 · API 0 · 응답 스키마 0 · settings 키 0 · 기능 퇴역 0 · 프론트 0 · 사용자 대면 변경 0. **의도된 동작 변경은 1건뿐** — 진단 ping의 CLI 인자에 도구 제한 3종이 붙는다(FB-40ⓑ · R49 ① 강화 · §2 H). → 산출 버전 = 규약 ② PP+1 = **v2.07.5(발행 대기)**("선점 없음" — 완료 순서로 확정 2026-12-07). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0(관련 = 마스터 §15 **R49** · `v3.plan.md` §8 **V-R4**).
> 생성 경위: `backlog.md` §1 **V3-P2**(정본 `v3.plan.md` §4 P2 **V3-03** 79~88행 — 게이트 **G2**의 첫 조각 · 마감 아님) + 흡수 **FB-40ⓑ**(별지 §13 — 진단 ping 도구 집합) + 동승 **FB-52**(테스트 격리 autouse 누락) · **FB-53**(`httpx` 미고정). V3-P2 행의 나머지(V3-04~07)와 FB-40ⓐⓒⓔⓕ는 이 stage 밖(미편성 그대로).
> 정본 포인터: 범위·순서 = `v3.plan.md` V3-03 · 원칙 = 같은 문서 §1("성숙한 로직은 옮기되 다시 쓰지 않는다 — 재작성은 잡 러너·LLM 실행기에 한정" · "리팩토링 stage는 동작 무변을 테스트로 증명") · CLI 인자 규약 = 마스터 §15 R49 ①("CLI 호출부를 추가·변경할 때마다 인자 조립 함수 1곳과 그 테스트를 거친다") · 패치 지점 = `v3.plan.md` §8 V-R4(재수출 단계 유지 → V3-07 일괄 이전) · **설계 3분할 무변 · DDL 0 · API 0**(설계 `.api.md`에 CLI 인자·진단 ping 인자 기술 없음 — Grep `--tools|max-turns` 0건) · 불변 규칙 9·10 · D10/R40(신규 의존 0 — `httpx`는 이미 설치된 전이 의존의 명시).

## 1. 범위 (코드 실측 2026-12-07 — `convert_service.py` 4,353줄 · `llm_engine_service.py` 1,017줄)

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep·Read 근거 `파일:라인`) |
|---|---|---|---|
| **V3-03 ①② 디스패치 단일화**(backlog §1 V3-P2 · `v3.plan.md` 83~84행) | 리팩토링(동작 무변) | 엔진 3종 디스패치 + 폴백 루프 + 성공 기록을 공용 함수 1곳으로 | `backend/services/convert_service.py` — 3종 실행기 호출 묶음 **10곳 / 9함수**(아래 "디스패치 묶음 전수 표"). `v3.plan.md`의 "10곳"과 일치(줄 번호만 낡음). 실패 처리 공용부 = `_handle_engine_failure` `:1040`(이미 1곳) · 취소 체크 `_raise_if_cancelled` `:109` · 단계 표시 `_set_phase` `:955` |
| **V3-03 ③ 실행기 이동**(`v3.plan.md` 85행) | 리팩토링(이동) | 실행기 3종 + `ClaudeCliError` → 신규 `services/llm_runner.py` | 정의: `ClaudeCliError` `:97` · `_find_claude_executable` `:561` · `_claude_cli_args` `:572` · `_run_claude_cli_streaming` `:593`(+ `_body` `:627`) · `_run_api_streaming` `:758` · `_register_job_proc` `:1809` · `_run_codex_streaming` `:1818`. **실행기가 잡 레지스트리에 직접 닿는다**: `_register_job_proc`(`:619·624·1829·1832`) · `_touch_activity`(`:662·664·671·672·808·810·822·1827`) · `_JOBS`/`_JOBS_LOCK`(`:705~707·797~800·811~813·832~835·1835~1837`) · `_JobCancelled`(`:709·818·1839`) · `API_MAX_OUTPUT_TOKENS`(`:792` — `_looks_truncated` `:880`도 사용). `services/llm_runner.py` **없음**(Grep 0건). 선례 = `codex_adapter.run_exec`가 이미 콜백(`on_activity`·`on_process_start`)으로 잡 레지스트리와 분리돼 있다(`:1823~1830`) |
| **V3-03 ④ + FB-40ⓑ 진단 ping**(별지 §13 FB-40 · `v3.plan.md` 86행 · R49) | 정비(보안 강화 · **유일한 의도된 동작 변경**) | ping이 실행기와 같은 도구 제한 인자를 쓰게 | `backend/services/llm_engine_service.py:247~255` — `[exe, "-p", "ping", "--output-format", "json", "--max-turns", "1"]` · **`--tools`·`--allowedTools`·`--strict-mcp-config` 없음** → 사용자 전역 설정의 도구·MCP 상속. 인자 조립 정본 = `convert_service._claude_cli_args` `:572~590`(`--tools Read --allowedTools Read --strict-mcp-config`) · 그 테스트 = `backend/tests/test_security_guards.py:290~303`(2건). `llm_engine_service`는 `convert_service`를 import하지 않는다(Grep — 주석 2건뿐) · `claude_cli_adapter`는 잎 모듈(import = `database`·`exceptions`·`exe_locate`·`net_safety` `:29~31`) · `llm_engine_service`는 이미 그것을 함수 안에서 import(`:235`) |
| **FB-52 테스트 격리 누락**(backlog §2 · 별지 §13) | 정비(테스트) | autouse 격리 목록에 디렉터리 상수 추가 | `backend/tests/conftest.py:172~188` `_isolate_runtime_dirs` — 상수 5개(`:180~184`). 누락: `split_service.SPLIT_DIR`(`split_service.py:55`) · `convert_service.SOURCES_IMAGES_DIR`(`convert_service.py:2026`). **실측 추가 발견**: `upload_service.py:16`이 `from services.convert_service import SOURCES_IMAGES_DIR`로 **이름을 복사**해 쓴다(`:160~163`) → `convert_service` 쪽만 바꾸면 업로드 경로는 실 `sources/images/`를 그대로 가리킨다(FB-52 원문의 "2줄"로는 부족 — §2 J에서 3상수로 확정) |
| **FB-53 `httpx` 고정**(backlog §2 · 별지 §13) | 정비(의존) | `backend/requirements.txt`에 직접 고정 1줄 | `backend/requirements.txt` — `httpx` 행 없음(Grep) · `anthropic==0.119.0`(`:4`)의 전이 의존으로만 설치 · 같은 사유의 직접 고정 전례 = `certifi`(`:6~9` 주석 포함) |

### 디스패치 묶음 전수 표 (교체 대상 — 10묶음 / 9함수 / 루프 9개)

"고정" = 엔진과 무관한 문자열 1개(`file_blocks=None`) · "엔진별" = 엔진마다 프롬프트(API는 `(text, blocks)`)를 따로 조립. 전 묶음 공통: `timeout_seconds=job["_timeout"]` · `model=job.get("_model")`(API만 `or llm_engine_service.DEFAULT_API_MODEL`) · 성공 시 `record_engine_result(engine, success=True)`.

| # | 함수(정의 줄) | claude 호출 줄 | 프롬프트 | 폴백 루프 | 묶음 고유 차이(공용 함수가 보존해야 하는 것) | 판정 |
|---|---|---|---|---|---|---|
| 1 | `_do_convert`(`:1891`) | 1953 | 엔진별 | 있음 | 조립이 **루프 안·`try` 안**에서 현재 엔진으로 일어난다 — CLI일 때만 cp949 재인코딩 tmp를 지연 생성(`_ensure_cli_recoded_tmp` `:1951`) · 모든 프롬프트 뒤 `suffix`(`:1932`) · API는 `prompt_text + suffix` + `blocks` | 교체 |
| 2 | `_do_fetch`(`:2225`) — 파일 모드 | 2300 | 엔진별 | 있음(#3과 **같은 루프**) | `file_mode` 분기의 참 쪽 · 프롬프트 뒤 `"\n\n" + directives` · API는 `blocks` | 교체(#3과 한 호출) |
| 3 | `_do_fetch` — 구조화 텍스트 모드 | 2326 | 고정(`:2324`) | 〃 | `file_mode` 거짓 쪽 · 3엔진 같은 문자열 · `file_blocks=None` | 교체(#2와 한 호출) |
| 4 | `_do_regenerate`(`:2746`) | 2756 | 고정 `job["_prompt"]` | 있음 | 루프 앞 `_set_phase("preparing")`은 호출부에 남는다 | 교체(**1번 타자**) |
| 5 | `_do_answer_key_job`(`:3040`) | 3066 | 엔진별 | 있음 | #1과 같은 구조(CLI cp949 지연 tmp `:3064`) · `suffix` 없음 | 교체 |
| 6 | `_run_text_prompt`(`:3242` — explain `:3281` · explain_extra `:3571` 공용) | 3255 | 고정 `job["_prompt"]` | 있음 | 함수 자체가 **테스트 패치 지점**(`test_explanation_extra.py:187`) — 이름·시그니처·`_set_phase("preparing")` 유지, 본문만 공용 함수 호출로 | 교체(껍데기 유지) |
| 7 | `_do_applied_exam_job`(`:3754`) | 3764 | 고정 `job["_prompt"]` | 있음 | `test_job_center.py:726`이 이 함수 경유로 `cs._run_claude_cli_streaming`을 패치 | 교체 |
| 8 | `_do_improve_proposal_job`(`:3879`) | 3889 | 고정 `job["_prompt"]` | 있음 | — | 교체 |
| 9 | `_regression_run_case`(`:4039`) | 4081 | 엔진별 | **없음(단발)** | 루프·`_raise_if_cancelled`·`_set_phase` **없음**(단계 표시는 호출부 `_do_improve_regression_job:4168`이 `"i/n — case_id"` 상세와 함께 이미 설정 — 여기서 다시 찍으면 상세가 지워진다) · 실패 시 `_handle_engine_failure`를 **타지 않는다**(한도 기억·실패 기록·`_error_info` 0) — `classify_engine_failure`로 kind만 뽑아 outcome으로 환산(`:4109~4113`) · tmp는 `_tmp_for_case`(`:4065`) · `test_improve.py:595~599`가 이 함수 경유로 패치 | 교체(`fallback=False` — §2 C) |
| 10 | `_do_split_analyze_job`(`:4250`) | 4263 | 고정(지역 변수 `prompt` `:4254`) | 있음 | — | 교체 |

**교체 보류 0건** — §2 B·C의 시그니처로 10묶음 전부 동작 무변 흡수 가능하다고 판정. 단 B-0·V-0에서 이 표와 다른 차이가 드러나면 **그 묶음만 교체를 멈추고 보고**(동작을 맞추려고 임의 수정 금지 — §4).

### 보존해야 할 테스트 패치·참조 지점 (Grep `backend/tests/` 2026-12-07 — "기존 테스트 무수정 통과"의 핵심)

| 심볼(`convert_service.` 경로) | 쓰는 곳 | 방식 | 이 stage 뒤에도 성립해야 하는 것 |
|---|---|---|---|
| `_run_claude_cli_streaming` | `test_job_center.py:726`(→ `_do_applied_exam_job`) · `test_improve.py:595~599`(→ `_regression_run_case`) | `monkeypatch.setattr(convert_service, …)` | 공용 디스패치가 **`convert_service` 모듈 전역 이름으로** 실행기를 부른다(패치가 먹는다) · 호출 형태 `(prompt, *, timeout_seconds, job_id, model=None)` 그대로 |
| `_run_api_streaming` | `test_doc_format_detect.py:714~721`(→ `_do_fetch` 파일 모드) | 〃 | 〃 · 호출 형태 `(prompt_text, *, file_blocks, timeout_seconds, job_id, model)` 그대로(가짜가 키워드 5개를 정확히 받는다) |
| `_run_text_prompt` | `test_explanation_extra.py:187` | 〃 | 이름·`(job_id, job) -> str` 유지 |
| `_set_phase` | `test_explanation_extra.py:205·222·236·247` | 〃 | 공용 루프가 `convert_service` 전역 `_set_phase`를 부른다 |
| `ClaudeCliError` | `test_job_center.py:298`(`raise cs.ClaudeCliError`) | 속성 참조 | 재수출(같은 클래스 객체 — `except` 절과 동일성 유지) |
| `_JobCancelled` | `test_job_center.py:734` 등 | `pytest.raises` | **이동 없음**(잡 레지스트리 소속 — V3-05) |
| `_claude_cli_args` | `test_security_guards.py:291·302` | 직접 호출 | 재수출 · 반환 리스트가 **원소·순서까지 동일**(`:303`이 `args[-2:]` 단언) |
| `_handle_engine_failure` | `test_engine_controls.py:347·376` · `test_job_center.py:317` | 직접 호출 | **무접촉** |
| `claude_cli_adapter.find_executable` | `test_cli_login.py` 8곳 · `test_exe_locate.py` | 패치 | 이동한 실행기도 `claude_cli_adapter.find_executable()`을 **모듈 속성 경유**로 부른다(이름 복사 import 금지) |

`backend/tests/`에서 실행기·`ClaudeCliError`를 직접 건드리는 파일은 **3개**(`test_doc_format_detect`·`test_improve`·`test_job_center`)다 — 편성 지시의 "6개"는 `_claude_cli_args`·`_run_text_prompt` 참조 파일까지 넓게 센 수로 보이며, 위 표가 전수다(B-0에서 재확인).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · **사용자 확정 대기 0**)

**A. 공용 디스패치는 `convert_service.py`에 둔다(이 stage) — `llm_runner.py`로는 실행기 본체만 옮긴다.**
- 근거: 테스트 3파일이 `convert_service._run_*_streaming` **모듈 속성**을 바꿔 끼운다. 그 패치는 "`convert_service` 전역 이름을 호출 시점에 찾아 부르는 코드"에만 먹는다. 디스패치 루프를 `llm_runner`로 옮기면 `llm_runner` 자신의 전역을 부르게 되어 패치가 빗나가고 실 CLI가 뜬다 → 무수정 통과 불가. 빗나가지 않게 하려면 `llm_runner`가 `convert_service`를 거꾸로 import해야 하는데 이는 순환이다(금지 — E).
- 귀결: `v3.plan.md` V3-03 DoD의 "`_run_claude_cli_streaming(` 호출부가 `llm_runner` 내부 1곳"을 **"호출부 1곳(`convert_service._dispatch_engine_call`)"**으로 읽는다. 루프·디스패치의 `llm_runner` 이전은 잡 레지스트리가 빠지는 V3-05 · 패치 지점을 옮기는 V3-07(`v3.plan.md` 124행 "재수출 제거")의 몫 — V-R4의 기존 입장("재수출을 단계적으로 유지 → V3-07 일괄 이전")과 같은 방향이며 번복 아님. G2("`llm_runner` 1곳 경유")는 V3-07에서 닫는다. 이 해석은 완료 시 `v3.plan.md` V3-03·G2에 추기한다(D-2).

**B. 공용 함수 시그니처**(둘 다 `convert_service.py` · 이름 고정)

```python
PromptBuilder = Callable[[str], Tuple[str, Optional[List[dict]]]]   # engine -> (prompt, api_file_blocks)

def _dispatch_engine_call(job_id: str, job: dict, engine: str, build_prompt: PromptBuilder) -> str
def _run_llm_with_fallback(job_id: str, job: dict, build_prompt: PromptBuilder, *, fallback: bool = True) -> str
```

- `_dispatch_engine_call` = **실행기 3종을 부르는 유일한 곳**. 순서: `prompt, blocks = build_prompt(engine)` → 엔진 분기(`ENGINE_CLAUDE_CLI` → `_run_claude_cli_streaming(prompt, timeout_seconds=job["_timeout"], job_id=job_id, model=job.get("_model"))` · `ENGINE_CODEX_CLI` → `_run_codex_streaming(` 같은 인자 `)` · 그 외 → `_run_api_streaming(prompt, file_blocks=blocks, timeout_seconds=job["_timeout"], job_id=job_id, model=job.get("_model") or llm_engine_service.DEFAULT_API_MODEL)`) → `llm_engine_service.record_engine_result(engine, success=True)` → 반환. CLI·codex는 `blocks`를 버린다(현행도 넘기지 않는다). 세 번째 분기가 `else`인 것(엔진 id를 API와 비교하지 않음)까지 현행 그대로.
- `_run_llm_with_fallback(fallback=True)` = 현행 루프 그대로: `attempted_fallback = False` → 반복{ `_raise_if_cancelled(job)` → `engine = job["_engine"]` → `_set_phase(job_id, "llm_running")` → `try: return _dispatch_engine_call(…)` → `except (ClaudeCliError, llm_engine_service.ApiEngineError, codex_adapter.CodexCliError) as exc:` `_handle_engine_failure(job_id, job, engine, exc, attempted_fallback)`가 참이면 `attempted_fallback = True` 후 계속, 거짓이면 `raise` }.
- **`build_prompt`는 매 시도마다 `try` 안에서 현재 엔진으로 호출된다** — 지금 코드가 프롬프트를 조립하는 바로 그 위치다. 이것으로 ⓐ 폴백으로 엔진이 바뀌면 새 엔진용으로 다시 조립 ⓑ CLI가 실제로 선택됐을 때만 tmp 지연 생성(#1·#5·#9) ⓒ 조립 중 예외의 전파 경로가 전부 보존된다. 루프 **앞**에서 미리 조립하도록 바꾸지 않는다.
- 호출부에 남는 것: 루프 앞의 `_set_phase(job_id, "preparing")` · 루프 뒤의 `_set_phase(job_id, "parsing")`·파싱·정규화. 공용 함수는 `preparing`·`parsing`을 찍지 않는다.
- 고정 프롬프트 묶음(#4·#6·#7·#8)은 `lambda engine: (job["_prompt"], None)`(호출 시점에 `job["_prompt"]`를 읽는다 — 현행과 같은 시점) · #10은 지역 변수 캡처 · #2+#3은 `file_mode`로 갈리는 지역 함수 1개 · #1·#5·#9는 엔진별 지역 함수(현행 분기 본문을 **그대로 옮겨** `(prompt, None)` 또는 `(prompt_text[+suffix], blocks)`를 반환). 프롬프트 조립 헬퍼(`_build_*`)의 내용·호출 인자는 한 글자도 바꾸지 않는다(§4).

**C. `fallback=False`의 정의(= #9 `_regression_run_case` 현행 그대로)** — `return _dispatch_engine_call(job_id, job, job["_engine"], build_prompt)` **한 줄**. 즉 취소 체크 0 · `_set_phase` 0 · `_handle_engine_failure` 0(한도 기억·실패 기록·`_error_info` 0) · 엔진 예외는 그대로 전파. "루프를 돌되 재시도만 안 한다"로 구현하면 단계 상세가 지워지고 실패 기록·한도 기억이 새로 생겨 **동작이 바뀐다 — 금지**. `_regression_run_case`의 `try/except … classify_engine_failure`(`:4109~4113`)와 그 위 `engine = job["_engine"]`(`:4054`)는 호출부에 그대로 남는다. (회귀 잡이 실패를 엔진 상태에 기록하지 않는 것이 옳은지는 이 stage가 판단하지 않는다 — 현행 보존.)

**D. 실행기 이동 방식 = "본체는 `llm_runner`, 잡 결합은 콜백, `convert_service`에는 같은 이름의 얇은 어댑터"**
- `v3.plan.md` 85행은 "재수출을 남겨"라고 적었으나, 실행기 3종은 **순수 재수출로 옮길 수 없다** — 본체가 `_JOBS`·`_JOBS_LOCK`·`_touch_activity`·`_register_job_proc`·`_JobCancelled`에 직접 닿아 있어(§1) 그대로 옮기면 `llm_runner → convert_service` 역참조가 생긴다. 잡 레지스트리 이동은 V3-05 범위다(§4).
- 확정: `llm_runner.py`의 실행기는 잡을 모른다. 잡 결합은 콜백 묶음으로 주입받는다(선례 = `codex_adapter.run_exec`의 `on_activity`·`on_process_start`).

```python
# services/llm_runner.py
class ClaudeCliError(Exception): ...                      # docstring 포함 그대로 이동

@dataclass(frozen=True)
class RunHooks:
    on_activity: Callable[..., None]                      # on_activity() / on_activity(usage={...})
    on_process: Callable[[Optional[subprocess.Popen]], None]   # CLI 프로세스 핸들 등록 / None = 해제
    on_api_stream: Callable[[Optional[Any]], None]        # API 스트림 핸들 등록 / None = 해제
    is_cancelled: Callable[[], bool]
    cancel_exc: Type[BaseException]                       # 취소 확정 시 던질 예외형

def find_claude_executable() -> str                       # 현 _find_claude_executable 본문(문구 무변)
def run_claude_cli(prompt: str, *, timeout_seconds: int, model: Optional[str], hooks: RunHooks) -> str
def run_api(prompt_text: str, *, file_blocks: Optional[List[dict]], timeout_seconds: int,
            model: str, max_tokens: int, hooks: RunHooks) -> str
def run_codex(prompt: str, *, timeout_seconds: int, model: Optional[str], hooks: RunHooks) -> str
```

- 치환 규칙(본문은 **옮기되 다시 쓰지 않는다** — 아래 5종 치환 외 변경 0 · 오류 문구·타임아웃·스레드 구조·`finally` 순서·`cwd=str(BASE_DIR)` 무변): `_touch_activity(job_id, …)` → `hooks.on_activity(…)` · `_register_job_proc(job_id, x)` → `hooks.on_process(x)` · `job["_api_stream"] = stream/None`(락 포함) → `hooks.on_api_stream(stream/None)` · "`_JOBS_LOCK` 아래 `_cancel_requested` 읽기" → `hooks.is_cancelled()` · `raise _JobCancelled()` → `raise hooks.cancel_exc()`. `API_MAX_OUTPUT_TOKENS`는 `convert_service`에 남기고(`_looks_truncated`가 쓴다) `max_tokens` 인자로 넘긴다.
- `convert_service.py`에 남는 것:
  - `_job_run_hooks(job_id) -> llm_runner.RunHooks` 1개 — 현행과 **같은 락 범위**로 묶는다(`on_activity` = `_touch_activity` 위임 · `on_process` = `_register_job_proc` 위임 · `on_api_stream`·`is_cancelled` = `_JOBS_LOCK` 아래 `_JOBS.get(job_id)` · `cancel_exc = _JobCancelled`). 잡이 레지스트리에 없으면 전부 무동작(현행 `if job is not None` 그대로).
  - 얇은 어댑터 3개 — **이름·시그니처 무변**: `_run_claude_cli_streaming(prompt, *, timeout_seconds, job_id, model=None)` · `_run_api_streaming(prompt_text, *, file_blocks, timeout_seconds, job_id, model)` · `_run_codex_streaming(prompt, *, timeout_seconds, job_id, model=None)` — 본문은 `llm_runner.run_*(…, hooks=_job_run_hooks(job_id))` 한 호출. 이 셋이 계속 테스트 패치 지점이다.
  - 재수출(같은 객체): `from services.llm_runner import ClaudeCliError` · `_find_claude_executable = llm_runner.find_claude_executable`(다른 모듈·테스트가 이 이름을 쓰는지는 B-0에서 Grep — 0건이면 별칭도 남기지 않는다) · `_claude_cli_args`(G 참조).
  - `_register_job_proc` · `_touch_activity` · `_JobCancelled` · `_raise_if_cancelled` · `_JOBS*` = **이동 없음**.
- `_run_claude_cli_streaming_body`는 `llm_runner` 내부 함수로 함께 옮긴다(`convert_service`에 별칭 불요 — 테스트·타 모듈 참조 0건을 B-0에서 확인).

**E. 의존 방향(단방향 · 순환 0 · 신규 지연 import 0)** — `convert_service → llm_runner → { llm_engine_service · codex_adapter · claude_cli_adapter · database }`. `llm_runner.py`에는 `convert_service` import가 **최상위에도 함수 안에도 없다**. `llm_engine_service`는 `llm_runner`를 import하지 않는다(→ G가 인자 조립을 잎 모듈에 두는 이유). `llm_runner`의 import는 전부 모듈 최상위(`anthropic`만 현행대로 함수 안 — SDK 부재 시 `ApiEngineError`로 바꾸는 기존 동작 `:766~773`).

**F. 구현 순서와 커밋·PR 분할** — 아래 순서 고정 · **각 커밋 뒤 전체 테스트가 기준선(919 + 그때까지 추가분) 무수정 통과해야 다음으로**(실패하면 그 커밋에서 멈추고 보고 — 기존 테스트를 고쳐서 통과시키지 않는다).

| 순 | 커밋 | 내용 | 운영 코드 |
|---|---|---|---|
| 0 | `V-0` | **특성 테스트 선행**(I) + FB-52(J) + FB-53(K) | 0(`requirements.txt` 1줄 제외) |
| 1 | `B-1` | `_dispatch_engine_call`·`_run_llm_with_fallback` 추가 + **`_do_regenerate`(#4) 1곳만** 교체 | `convert_service.py` |
| 2a | `B-2` | 고정 프롬프트 3곳 — `_run_text_prompt`(#6) · `_do_applied_exam_job`(#7) · `_do_improve_proposal_job`(#8) | 〃 |
| 2b | `B-3` | `_do_split_analyze_job`(#10) · `_do_answer_key_job`(#5) · `_regression_run_case`(#9 · `fallback=False`) | 〃 |
| 2c | `B-4` | `_do_convert`(#1) · `_do_fetch`(#2+#3) | 〃 |
| 3 | `B-5` | 실행기 본체 → `llm_runner.py`(D) + 인자 조립 → `claude_cli_adapter`(G) | 3파일 |
| 4 | `B-6` | 진단 ping 인자 통일(H) + 그 테스트 | `llm_engine_service.py` |

PR 분할 기본값 = **4개**: PR-A(`V-0`) · PR-B(`B-1`~`B-4` — 커밋은 위대로 분리 유지 · 중간에 막히면 통과한 커밋까지만 올린다) · PR-C(`B-5`) · PR-D(`B-6` — 유일한 동작 변경이라 단독). 각 PR은 CI 2잡 통과 후 머지. 메인 세션이 PR-B를 더 잘게 쪼개는 것은 자유, **`B-5`·`B-6`을 다른 것과 합치는 것은 금지**.

**G. CLI 인자 조립 정본 = `claude_cli_adapter.py`(잎 모듈) — R49 ① 절차 대상**
- 이 stage는 CLI 호출부를 옮기고(B-5) 하나를 바꾼다(B-6) → R49 ①("인자 조립 함수 1곳과 그 테스트를 거친다")이 그대로 적용된다.
- 확정: `claude_cli_adapter`에 ⓐ 도구 제한 인자 상수 1개(`("--tools", "Read", "--allowedTools", "Read", "--strict-mcp-config")`) ⓑ `stream_args(exe, model=None) -> List[str]`(현 `_claude_cli_args` 본문 이동 — **반환값 원소·순서 동일**) ⓒ `ping_args(exe) -> List[str]`(H)를 둔다. 두 함수 모두 ⓐ를 펼쳐 쓴다 → 도구 제한 리터럴은 저장소에 **1곳**.
- `convert_service._claude_cli_args`는 `claude_cli_adapter.stream_args`의 재수출(`test_security_guards.py:290~303` 무수정 통과). `llm_runner.run_claude_cli`는 `claude_cli_adapter.stream_args(exe, model)`을 부른다.
- `llm_runner`가 아니라 `claude_cli_adapter`인 이유: ping은 `llm_engine_service`에 있고 `llm_runner`는 `llm_engine_service`를 import한다(`ApiEngineError`·`get_api_key`) → 인자 조립을 `llm_runner`에 두면 `llm_engine_service ↔ llm_runner` 순환이 생긴다. `claude_cli_adapter`는 둘 다 이미 의존하는 잎이다(`codex_adapter`가 codex 인자를 스스로 조립하는 것과 대칭).

**H. FB-40ⓑ — 진단 ping = 동작 무변 원칙의 명시적 예외(유일)**
- 변경: `llm_engine_service._check_claude_cli_login`의 인자 리스트(`:248`)를 `claude_cli_adapter.ping_args(exe)`로 교체. `ping_args` 반환 = `[exe, "-p", "ping", "--output-format", "json", "--max-turns", "1", "--tools", "Read", "--allowedTools", "Read", "--strict-mcp-config"]`(앞 7개 = 현행 그대로 · 뒤 5개 = 도구 제한 상수 · **위치 인자 `"ping"`은 가변 인자 옵션 `--tools`보다 앞**에 둔다 — 뒤에 두면 옵션이 삼킬 수 있다). `--permission-mode`·`bypassPermissions`·`--mcp-config`는 넣지 않는다.
- import는 기존 `_find_claude_executable`(`:235`)과 같은 방식(함수 안 `from services import claude_cli_adapter` — 잎 모듈이라 순환 아님).
- 바뀌는 것 = ping이 뜨는 CLI의 가용 도구가 사용자 전역 설정 상속 → `Read` 1개 · MCP 서버 로드 0. **바뀌지 않는 것** = `subprocess.run`의 나머지 인자(`timeout=30`·`cwd`·인코딩) · 반환 해석(`:260~275`) · 진단 응답 스키마 · 캐시·`record_engine_result` 흐름(`:278~289`).
- 테스트 요구(신규 — 별도 계수): ⓐ `ping_args`가 `--tools Read`·`--allowedTools Read`·`--strict-mcp-config`를 담고 `bypassPermissions`·`--permission-mode`·`--mcp-config`가 없다 ⓑ `"ping"`의 인덱스 < `"--tools"`의 인덱스 ⓒ `_check_claude_cli_login`이 `subprocess.run`에 넘기는 첫 인자가 `ping_args(exe)`와 같다(`subprocess.run` 가짜로 캡처 · `claude_cli_adapter.find_executable` 패치 · 실 프로세스 0) ⓓ `stream_args`와 `ping_args`가 같은 상수를 공유한다(한쪽만 바뀌는 회귀 방지). 위치 = `test_security_guards.py` "ⓕ claude CLI 인자" 절 뒤에 **추가만**(기존 2건 수정 0).
- 실호출 확인은 §5 DoD 6. 새 인자에서 ping이 실패하면(로그인됨에도 `logged_in=False` 또는 `error_kind` 변화) **`B-6`을 되돌리고 보고** — 인자를 임의로 바꿔 맞추지 않는다(R49 ①의 인자 집합은 이 문서가 정본).

**I. 특성 테스트(V-0)가 "동작 무변"의 증명이다** — 현재 테스트는 루프 수준 동작을 `_do_applied_exam_job`·`_regression_run_case`·`_do_fetch`(API 1경로)에서만 스친다. 교체 **전 코드에서 먼저 통과**시키고, `B-1`~`B-5` 동안 **수정 없이** 계속 통과해야 한다.
- 파일 = `backend/tests/test_llm_dispatch.py`(신설). 실행기는 **기존 패치 지점**(`convert_service._run_claude_cli_streaming`·`_run_codex_streaming`·`_run_api_streaming`)에 가짜를 끼워 인자를 캡처한다 — 실 프로세스·네트워크 0. 잡 dict는 `convert_service._new_job_base`(선례 `test_doc_format_detect.py:726~740`) 또는 기존 테스트의 `_fake_job` 방식.
- 묶음별 최소 단언(9함수): ⓐ 선택 엔진의 실행기만 1회 호출 ⓑ 넘어간 `prompt`(API는 `file_blocks`까지) · `timeout_seconds` · `job_id` · `model`(API에서 `_model` 없음 → `DEFAULT_API_MODEL`) ⓒ `_set_phase` 호출 순서(`preparing` → `llm_running` → `parsing` · #9는 `_regression_run_case` 안에서 0회) ⓓ 성공 시 `record_engine_result(engine, success=True)` 1회.
- 루프 공통 단언(대표 = `_do_regenerate` + 엔진별 묶음 1개 이상): ⓔ 실행기가 `ClaudeCliError`를 던지고 `_handle_engine_failure`가 참(가짜 — `job["_engine"]`·`job["_model"]`을 바꿔 줌)이면 **새 엔진의 실행기가 새 엔진용 프롬프트로** 다시 불린다 ⓕ 두 번째 실패는 재시도 없이 전파(`attempted_fallback=True`로 넘어감) ⓖ `_handle_engine_failure`가 거짓이면 즉시 전파 ⓗ `job["_cancel_requested"]`면 실행기 호출 0 · `_JobCancelled` ⓘ #1·#5: CLI 엔진일 때만 cp949 재인코딩 tmp 생성(codex·API에서는 `_extra_tmp_paths` 무변).
- #9 전용: ⓙ 실패 시 `_handle_engine_failure` 0회 · `record_engine_result(success=False)` 0회 · `job`에 `_error_info` 없음 · 반환 outcome이 kind 비교 결과.
- 엔진 3종 × 9함수 전 조합이 원칙. 준비물이 과한 조합(#1 `_do_convert`·#2 `_do_fetch`의 pdf·image 경로 등)은 **텍스트 입력으로 3엔진**을 우선하고, 못 덮은 조합은 §7에 목록으로 남긴다(조용히 생략 금지).
- 이 파일이 교체 전 코드에서 통과하지 않는 단언이 나오면 = 위 전수 표가 틀린 것 → 표를 고치고 보고(코드를 고치지 않는다).

**J. FB-52 — autouse 격리에 상수 3개**(`backend/tests/conftest.py:179~185` `dirs`에 추가): `(split_service, "SPLIT_DIR")` · `(convert_service, "SOURCES_IMAGES_DIR")` · `(upload_service, "SOURCES_IMAGES_DIR")`. 뒤의 둘은 **같은 격리 경로**를 가리키게 한다(운영에서 같은 디렉터리다 — `upload_service.py:16`이 이름을 복사). FB-52 원문은 "2줄"이지만 §1 실측대로 2줄이면 업로드 경로가 실 `sources/images/`에 남는다 — 3줄로 확정. 테스트가 스스로 같은 상수를 다시 패치하는 기존 코드(`test_trash.py:88` · `test_uploads.py:31` · `test_split_import.py:48` 등)는 뒤에 건 패치가 이기므로 **수정 0**. 확인 = 전체 테스트 전후로 실 `import/split/`·`sources/images/` 파일 수 무변 + 회귀 0. `upload_service`의 이름 복사 자체(운영 코드)는 고치지 않는다(§4).

**K. FB-53 — `httpx` 직접 고정** — 버전은 **구현 시 실측**: `python-embed\python.exe -m pip show httpx`의 `Version`(= 현재 해석 버전) → `backend/requirements.txt`에 알파벳 순 자리(`h11`·`httpcore` 근처)로 `httpx==<실측>` 1줄 + 바로 위 주석 2줄(전례 `certifi` `:6~8` 형식 — "FastAPI `TestClient`(테스트 전부)와 CI `backend` 잡이 쓴다 · `anthropic` 전이 의존으로도 들어오지만 직접 고정"). 조건: ⓐ 추가 뒤 `pip install -r backend/requirements.txt --dry-run`(또는 `pip check`)에서 **해석 버전 변화 0 · 충돌 0** ⓑ `httpx`의 전이 의존(`httpcore`·`h11`·`idna`·`sniffio` 등)이 이미 목록에 고정돼 있는지 확인 — 빠진 것이 있으면 **추가하지 말고 보고**(FB-53 범위는 `httpx` 1줄) ⓒ 라이선스 BSD-3-Clause 확인(R40 — `pip show`의 `License`) ⓓ CI `backend` 잡 통과. 신규 설치 0(이미 설치된 패키지의 명시).

**L. 실 CLI 호출 = 서버 없이 서비스 함수 직접 호출**(CLAUDE.md "서버 구동 금지"와 무충돌 — uvicorn·vite를 띄우지 않으므로 리스너가 생기지 않는다). 메인 세션이 `python-embed\python.exe`로 `backend/`에서 1회성 스니펫 실행: ⓐ `convert_service._run_claude_cli_streaming("OK 한 단어만 출력하라.", timeout_seconds=120, job_id="s67-smoke", model=None)` → 비어 있지 않은 문자열 반환(잡 미등록 id라 훅은 전부 무동작) ⓑ `llm_engine_service._check_claude_cli_login()` → `(True, None)`. 스니펫 파일은 스크래치에 두고 커밋하지 않는다. 실행 뒤 남은 `claude` 자식 프로세스가 없는지 **그 스니펫이 띄운 PID 기준으로만** 확인한다(`taskkill /IM` 류 이름 일괄 종료 금지 — 사용자 세션의 CLI를 죽인다). 부득이 HTTP 경로로 확인해야 하면 임시 포트(8000 금지 · 관례 8765) 짧게 → 종료 → 리스너 부재 확인.

**M. 문서 영향** — 설계 3분할 **무변**(계약 변경 0) · 마스터 계획은 완료 시 §15 **R49 행에 추기 1구**(인자 조립 정본 위치 이동 + ping 편입 — 행 종결 아님 · 감시 유지)만 · 매뉴얼 **갱신 불요**(사용자 대면 변경 0) · CLAUDE.md 무접촉.

## 3. 체크리스트

실행 순서 = §2 F 표(0 → 1 → 2a → 2b → 2c → 3 → 4). 소유 파일 밖을 고쳐야 할 것 같으면 **고치지 말고 보고**한다. 프론트 묶음 없음.

### 묶음 B — 백엔드(backend-dev · LLM 실행 경로라 메인 세션이 각 커밋 뒤 게이트 확인)

소유 파일: `backend/services/convert_service.py` · `backend/services/llm_runner.py`(신설) · `backend/services/claude_cli_adapter.py`(인자 조립 3개 추가만 — 기존 함수 수정 0) · `backend/services/llm_engine_service.py`(`_check_claude_cli_login`의 인자 1곳만) · `backend/requirements.txt`(1줄 + 주석). 그 밖 `backend/services/**` · `routers/**` · `models` · `schemas` · `alembic/**` 변경 0.

- [x] B-0 착수 실측(코드 0 · 결과를 §7에): ① 전체 테스트 기준선(`scripts/run-tests.ps1 -Full` — 919 passed 예상 · 다르면 그 수가 기준선) ② `convert_service.py`에서 `_run_claude_cli_streaming\(`·`_run_api_streaming\(`·`_run_codex_streaming\(` Grep — 정의 3 + 호출 **10·10·10**인지(§1 전수 표와 대조 · 다르면 멈추고 보고) ③ `backend/` 전체(테스트 제외)에서 `_find_claude_executable`·`_run_claude_cli_streaming_body`·`ClaudeCliError`·`_claude_cli_args`·`_register_job_proc`를 `convert_service` **밖**에서 쓰는 곳(라우터·타 서비스) Grep — 있으면 재수출 목록(§2 D)에 추가 ④ §1 "보존해야 할 패치 지점" 표를 `backend/tests/` Grep으로 재확인(`setattr\(\s*(cs|convert_service)` 여러 줄 형태 포함) ⑤ `record_engine_result(engine, success=True)` 줄 수(9 예상) ⑥ `python-embed\python.exe -m pip show httpx`의 Version·License·Requires.
- [x] B-1 `_dispatch_engine_call` · `_run_llm_with_fallback` 추가(§2 B·C — `_handle_engine_failure` 정의 바로 아래) → `_do_regenerate`(#4)의 루프(`:2748~2777`)를 `text_result = _run_llm_with_fallback(job_id, job, lambda engine: (job["_prompt"], None))`로 교체. `_set_phase("preparing")`·`"parsing"` 무변. → 전체 테스트 게이트.
- [x] B-2 #6 `_run_text_prompt`(이름·시그니처·`preparing` 유지 · docstring의 "V3-03 전 과도 형태" 문구만 현행에 맞게) · #7 `_do_applied_exam_job` · #8 `_do_improve_proposal_job` 교체 → 게이트.
- [x] B-3 #10 `_do_split_analyze_job` · #5 `_do_answer_key_job`(엔진별 지역 함수 — 분기 본문 이동) · #9 `_regression_run_case`(`fallback=False` · 바깥 `try/except`·`engine` 지역 변수·`_tmp_for_case` 무변) 교체 → 게이트.
- [x] B-4 #1 `_do_convert`(`suffix` 결합 위치 무변) · #2+#3 `_do_fetch`(`file_mode` 분기를 지역 함수 1개로) 교체 → 게이트. 이 시점 Grep: `convert_service.py`의 실행기 호출 = 각 1곳(`_dispatch_engine_call` 안) · `record_engine_result(engine, success=True)` = 1줄.
- [x] B-5 실행기 이동(§2 D·E·G): ① `claude_cli_adapter`에 도구 제한 상수 + `stream_args` 추가(`ping_args`는 B-6) ② `llm_runner.py` 신설 — `ClaudeCliError` · `RunHooks` · `find_claude_executable` · `run_claude_cli`(+ 내부 body) · `run_api` · `run_codex`(본문은 §2 D의 5종 치환만) ③ `convert_service.py` — 원 정의 삭제 → `_job_run_hooks` + 얇은 어댑터 3개 + 재수출(`ClaudeCliError` · `_claude_cli_args` · B-0 ③에서 필요로 판명된 것) ④ `llm_runner.py`에 `convert_service` 문자열이 import 문으로 0건인지 확인 → 게이트(`test_security_guards.py` 기존 2건 · `test_job_center.py`의 취소·프로세스 종료 계열이 무수정 통과하는지 따로 확인).
- [x] B-6 `claude_cli_adapter.ping_args` 추가 → `llm_engine_service._check_claude_cli_login`의 인자 리스트 교체(§2 H — 그 함수의 다른 줄 변경 0) → 게이트.
- [x] B-7 FB-53: `backend/requirements.txt`에 `httpx==<B-0 ⑥ 실측>` + 주석(§2 K) → 조건 ⓐ~ⓒ 확인. (`V-0` 커밋에 포함.)

### 묶음 V — 검증(메인 세션 · 테스트 작성은 backend-dev)

소유 파일: `backend/tests/test_llm_dispatch.py`(신설) · `backend/tests/conftest.py`(`dirs` 3줄) · `backend/tests/test_security_guards.py`(끝에 **추가만**). **기존 테스트 함수의 수정·삭제·skip 표시 0**.

- [x] V-0 특성 테스트 `test_llm_dispatch.py`(§2 I) — **B-1 이전에** 작성해 현행 코드에서 전건 통과 확인 → 통과 수 기록(= 추가분 계수 N1). 덮지 못한 조합 목록을 §7에.
- [x] V-1 FB-52: `conftest.py` `dirs`에 3상수(§2 J · import 줄에 `split_service`·`upload_service` 추가) → 전체 테스트 실행 전후 실 `import/split/`·`sources/images/` 파일 수 무변 확인.
- [x] V-2 커밋별 게이트 기록: `V-0`·`B-1`~`B-6` 각각 뒤 `scripts/run-tests.ps1 -Full` 결과(= 919 + 추가분 · 실패 0)와 `test_llm_dispatch.py` diff 0(작성 뒤 무수정)을 §7 표로.
- [x] V-3 ping 테스트 4건(§2 H ⓐ~ⓓ)을 `B-6`과 같은 커밋에 추가(= 추가분 N2).
- [x] V-4 `scripts/invariant-scan.ps1` PASS(신규 위반 0 — 기준선 갱신 금지).
- [x] V-5 Grep 판정(§5 DoD 1·2의 5개 패턴)을 실행해 수치를 §7에.
- [x] V-6 CI: PR-A~D 각각 `backend`·`frontend` 2잡 통과(프론트는 무변이라 통과만 확인 · dist 재빌드 불요 — `frontend/**` 변경 0).
- [x] V-7 실 CLI 호출(§2 L ⓐⓑ) — `B-5` 머지 전 ⓐ 1회 · `B-6` 머지 전 ⓑ 1회. 결과(반환 길이 · `(logged_in, error_kind)` · 소요 시간) · 잔존 프로세스 0 확인을 §7에. 선택: 새 ping 인자를 `--output-format stream-json --verbose`로 1회 수동 실행해 `init.tools == ["Read"]` · MCP 0을 확인하면 R49 추기에 실측으로 적는다.

### 묶음 D — 문서

- [x] D-1 이 문서 체크박스 `[x]` · §7 완료 기록(커밋·PR · B-0 실측 · 게이트 표 · 추가 테스트 수 N1·N2 · Grep 수치 · `convert_service.py`·`llm_runner.py` 줄 수 · `httpx` 버전·라이선스 · 실 CLI 호출 결과 · 미덮음 조합 · 검토 결과).
- [x] D-2 `v3.plan.md` — V3-03 절 `← 완료(날짜): stage-67` 1줄(§2 A의 DoD 해석 = "호출부 1곳은 `convert_service._dispatch_engine_call` · `llm_runner` 이전은 V3-05·07" 포함) · §2 G2 행에 "V3-03 조각 완료 — 디스패치 1곳 · 실행기 본체 `llm_runner`" 추기 · §8 V-R4 행에 "실행기 3종 = 얇은 어댑터로 패치 지점 유지" 추기.
- [x] D-3 마스터 §15 R49 행 추기 1구(§2 M) — 행 종결 아님.
- [x] D-4 설계 3분할 · 매뉴얼 · `frontend/**` **무접촉** 확인(diff 0).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **프롬프트 내용 변경** — `_build_*` 헬퍼의 문구·인자·호출 순서 · `suffix`/`directives` 결합 방식 · `job["_prompt"]`를 만드는 `start_*_job` 쪽 전부 무접촉. 분기 본문은 **옮기기만** 한다.
- **엔진 선택·폴백·한도 로직 변경** — `_handle_engine_failure` · `classify_engine_failure` · `remember_limit` · `record_engine_result` · `llm.priority`·`llm.fallback` 해석 · 모델 선택 전부 무접촉. `fallback=False`에 실패 기록·한도 기억을 "맞춰 주는" 것 금지(§2 C).
- **묶음 간 차이를 없애는 정리** — 표와 다른 차이를 발견해도 동작을 통일하지 않는다(그 묶음 교체 보류 + 보고).
- **잡 레지스트리 이동**(`_JOBS`·`_JOBS_LOCK`·`_touch_activity`·`_register_job_proc`·`_JobCancelled`·`_raise_if_cancelled`·`_set_phase`·`_process_job`·워커) — V3-05. 디스패치 루프의 `llm_runner` 이전도 V3-05·07(§2 A).
- **프롬프트 파일화** — V3-04. **`convert_service` 분할 · 재수출·어댑터 제거 · 테스트 패치 경로 이전** — V3-07. **잡 영속화** — V3-06.
- **기존 테스트 수정**(패치 경로를 `llm_runner`로 바꾸기 포함) · skip·xfail 표시 · `invariant-baseline.json` 갱신.
- **FB-40 ⓐⓒⓔⓕ**(형제 레지스트리 TTL · `fullmatch` · 워커 사망 잔류 · `useAppUpdate` ref) — 미편성 그대로.
- **`upload_service`의 `SOURCES_IMAGES_DIR` 이름 복사 고치기** · 그 밖 운영 코드의 격리 친화 수정 — FB-52는 `conftest.py`만.
- **`httpx` 외 의존 추가·버전 변경** · `anthropic` 올리기 · `httpx` 전이 의존 추가 고정(빠진 것이 있으면 보고만).
- **codex 인자 조립 변경** · codex·API 진단 경로 · CLI 설치·로그인 흐름(`_LOGIN_PROCS` 등) · API 키 검증 ping(`llm_engine_service.py:200` — SDK 호출이라 CLI 인자와 무관).
- **DDL · Alembic · API·응답 스키마 · settings 키 · 프론트 · 설계 3분할 · 매뉴얼 · CLAUDE.md** · stage-54 캡처 지시서.

## 5. DoD

**실행 검증**

1. **디스패치 1곳**(Grep · `backend/services/` · 테스트 제외): `_run_claude_cli_streaming\(` · `_run_api_streaming\(` · `_run_codex_streaming\(` 각각 **`convert_service.py` 2건**(얇은 어댑터 정의 1 + `_dispatch_engine_call` 안 호출 1) · 그 밖 파일 0건. `record_engine_result\(engine, success=True\)` = `convert_service.py` **1건**. `except \(ClaudeCliError, llm_engine_service.ApiEngineError, codex_adapter.CodexCliError\)` = **2건**(`_run_llm_with_fallback` · `_regression_run_case`). (`v3.plan.md` DoD 1항의 이 stage 해석 — §2 A.)
2. **실행기 본체 1곳 · 단방향 의존**: `llm_runner\.run_(claude_cli|api|codex)\(` = `convert_service.py` 각 1건(어댑터) · `llm_runner.py`에서 `^\s*(from|import)\s.*convert_service` **0건** · `backend/services/`에서 리터럴 `"--tools"` **1건**(`claude_cli_adapter.py`) · `convert_service.py`에 `subprocess.Popen(`으로 claude를 띄우는 코드 0.
3. **기존 테스트 무수정 통과**: B-0 기준선(919 예상) 전건 통과 · 기존 테스트 파일 diff = `conftest.py`의 `dirs` 3줄(+ import) · `test_security_guards.py` **끝 추가분**뿐(기존 함수 수정·삭제·skip 0 — `git diff`로 확인).
4. **추가 테스트(별도 계수)**: `test_llm_dispatch.py` N1건이 `V-0`(교체 전)에서 통과했고 `B-1`~`B-6` 내내 무수정 통과 · ping 테스트 N2 = 4건 통과. 최종 = 기준선 + N1 + N2 · 실패 0.
5. **FB-52·FB-53**: 전체 테스트 전후 실 `import/split/`·`sources/images/` 파일 수 무변 · `requirements.txt`에 `httpx==<실측>` 1줄 · 해석 버전 변화 0 · 충돌 0 · 라이선스 BSD.
6. **실 CLI 호출 1회씩**(메인 세션 · 서버 미구동 · §2 L): ⓐ 이동한 실행기로 실 응답 수신 ⓑ 새 인자의 진단 ping `(True, None)`(변경 전과 같은 판정). 호출 뒤 스니펫이 띄운 프로세스 잔존 0 · 리스너 신설 0.
7. `scripts/invariant-scan.ps1` PASS(기준선 갱신 0) · CI `backend`·`frontend` 2잡이 PR-A~D 전부에서 통과 · `frontend/**`·설계 3분할·매뉴얼 diff 0 · DDL 0 · 라우터 diff 0.

**사용자 확인** — 없음. 단 DoD 6에서 이 PC에 `claude` CLI가 없거나 로그인이 풀려 있으면: 코드·테스트·CI까지 끝낸 뒤 **DoD 6만 "사용자 환경 대기"로 남기고 보고**(로그인은 사용자 몫 — 에이전트가 로그인 흐름을 대신 밟지 않는다). `B-6`은 실호출 확인 전 머지하지 않는다.

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.07.5(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정). 항목에 "의도된 동작 변경 1 = 진단 ping 도구 제한" 명기.
2. `VERSION` · tag · `CLAUDE.md` 머리 버전 줄은 발행 시(release PR)에만.
3. `docs/01-plan/stage-index.md` 67행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **FB-52 · FB-53 행을 §2 → §4(종결)로 이동**(`종결(stage-67 · 날짜)`) · **V3-P2 행은 §1 잔류**(상태 `미편성` 유지 · 비고의 "V3-03 = stage-67 편성"을 "V3-03 완료(stage-67 · 날짜)"로 · 잔여 = 04·05·06·07) · **FB-40 행은 잔류**(비고 "ⓑ 완료(stage-67 · 날짜)" · 잔여 ⓐⓒⓔⓕ · 요지의 "진단 ping 도구 집합" 구는 그대로 둔다 — 출처 1줄 압축) · 기준일 줄 추기 · `scripts/backlog-scan.ps1` PASS 확인. 범위 밖 발견(교체 보류 묶음 · 표와 다른 차이 · 빠진 전이 의존 고정 등)은 `/backlog`로 새 FB 또는 V3-P2 행 비고(이 문서에 구현 추가 금지).
5. 출처 추기 — 별지 §13 **FB-52 · FB-53** 행 `← 완료(날짜): stage-67` · **FB-40** 행 `← ⓑ 완료(날짜): stage-67 — ⓐⓒⓔⓕ 잔여(미편성)`(끝 구에 "잔여(미편성)"을 반드시 남긴다 — 스캔이 행을 닫힌 것으로 읽지 않게) · `v3.plan.md` V3-03·G2·V-R4(D-2) · 마스터 §15 R49 추기(D-3).
6. 설계 3분할 = **무접촉**(계약 변경 0) · 마스터 계획 = R49 추기 1구뿐(헤더 버전 줄은 그 추기에 맞춰 갱신).
7. 매뉴얼 = **갱신 불요**(사용자 대면 변경 0).
8. 다음 = backlog V3-P2의 V3-04(프롬프트 파일화) 또는 V3-05(잡 러너 추출) 편성(`/stage-plan` — 둘 다 선행 = V3-03).

## 7. 완료 기록

**완료 2026-12-07** — 구현(backend-dev) · 게이트·실 CLI 호출(메인 세션) · 검토(stage-reviewer · Opus) · 머지까지 같은 날. 사용자 확인 항목 없음. 산출 버전 = **v2.07.5(발행 대기)** — 사용자 대면 변경 0 → release PR(`VERSION` 2.07.5)은 별도(이 문서의 `docs/04-archive/stages/` 이동도 그때).

### 7.1 커밋·PR

전부 CI `backend`·`frontend` 2잡 통과 후 머지 커밋으로 머지(2026-12-07).

| PR | 브랜치 | 커밋 | 내용 | main 머지 |
|---|---|---|---|---|
| PR-A #136 | `stage-67-v3-llm-runner` | `13e814c`(편성) · `17c454a`(V-0) | 특성 테스트 220 + FB-52 + FB-53 | `97883c8` |
| PR-B #137 | `stage-67b-dispatch` | `6613474`(B-1) · `f0a2445`(B-2) · `c74583c`(B-3) · `5e923d4`(B-4) | 디스패치 10묶음 교체 | `4831c5e` |
| PR-C #138 | `stage-67c-runner` | `5a19f8e`(B-5) | 실행기 본체 이동 | `8c4b310` |
| PR-D #139 | `stage-67d-ping` | `64b12cf`(B-6 + ping 테스트 4) | 진단 ping 인자 | `d87bef6` |
| PR-E(문서 PR) | `stage-67e-docs` | 이 문서 커밋 | 완료 절차 | — |

### 7.2 B-0 착수 실측

1. 전체 테스트 기준선 = **919 passed**.
2. 실행기 호출 = 정의 3 + 호출 10·10·10 — §1 전수 표와 일치.
3. `convert_service` 밖(라우터·타 서비스)에서 `_find_claude_executable`·`_run_claude_cli_streaming_body`·`ClaudeCliError`·`_claude_cli_args`·`_register_job_proc` 참조 **0건**(`llm_engine_service._find_claude_executable`은 별개의 자체 함수) → 추가 재수출 0 · `_find_claude_executable` 별칭 미존치.
4. §1 "보존해야 할 패치 지점" 표 일치(테스트 참조 = `test_job_center.py:298` `ClaudeCliError` · `test_security_guards.py:291·302` `_claude_cli_args` 등).
5. `record_engine_result(engine, success=True)` = 9줄.
6. `httpx` 0.28.1 · BSD-3-Clause · Requires anyio·certifi·httpcore·idna. **`httpcore`(1.0.9 · BSD-3-Clause · Requires certifi·h11)가 `requirements.txt`에 고정돼 있지 않음을 발견** → §2 K ⓑ대로 추가하지 않고 등재(FB-54ⓐ — §7.11).

### 7.3 게이트 표 (V-2)

전체 테스트 — 메인 세션이 각 커밋을 체크아웃해 재실행. `test_llm_dispatch.py`는 V-0 이후 diff 0(작성 뒤 무수정).

| 커밋 | 결과 |
|---|---|
| 기준선 | 919 passed |
| V-0 `17c454a` | 1139 passed(919 + N1 220) |
| B-1 `6613474` | 1139 |
| B-2 `f0a2445` | 1139 |
| B-3 `c74583c` | 1139 |
| B-4 `5e923d4` | 1139 |
| B-5 `5a19f8e` | 1139 |
| B-6 `64b12cf` | 1143 passed(+ N2 4) |

- **N1 = 220 · N2 = 4 · 최종 1143 passed · 실패 0.**
- `invariant-scan` PASS(기준선 갱신 0) — V-0·B-4·B-5·B-6 시점 확인(V-4).
- CI(V-6): PR #136·#137·#138·#139 각각 `backend`·`frontend` 2잡 pass.

### 7.4 특성 테스트 구성 (V-0 · N1 = 220)

- 220건 = 기본 디스패치 66 + 루프 5종 × 27 = 135 + #9 계열 19. 엔진 3종 × 9함수 × 모델 유무.
- 폴백 전환 3종(claude-cli→claude-api · claude-api→codex-cli · codex-cli→claude-cli) · 8개 루프 전부.
- §2 I ⓗ에 더해 고정한 것: "폴백 재시도 사이 취소 확정 → 다음 실행기 호출 0" · "#9는 취소 플래그가 있어도 실행기 호출(취소 체크 없음)".
- §1 전수 표와 다른 현행 동작 = **없음**.
- 함수별 `_set_phase` 고정값:

| 묶음 | 순서 |
|---|---|
| #1 | preparing → llm_running → parsing(`_url` 없는 입력) |
| #2 | fetching → preparing → llm_running → parsing |
| #3 | fetching → fetching(이미지 다운로드) → preparing → llm_running → parsing |
| #4 · #5 · #7 · #8 · #10 | preparing → llm_running → parsing |
| #6 | preparing → llm_running |
| #9 | 0회 |

**미덮음 조합**(§2 I — 조용히 생략 금지):

- #1 `_do_convert` · #5 `_do_answer_key_job` · #9 `_regression_run_case`의 pdf·image·docx·xlsx 입력(텍스트 utf8·cp949만 덮음).
- #2 `_do_fetch` 파일 모드의 PDF 외 입력(text·docx·xlsx·image).
- #1의 `_url` 다운로드 경로(`downloading` 단계).
- 파싱 이후 단계(미리보기 생성 · DB 저장 · `_normalize_*`) — `_parse_json_payload` 센티넬 예외로 절단.
- #9의 정상 JSON 응답 이후 판정.
- #2 codex 프롬프트는 `codex_adapter.build_text_for_prompt`를 가짜로 대체(추출 텍스트 포함 여부만 단언).
- **§2 I ⓘ의 codex·API 쪽 tmp 미생성 단언 · cp949 입력 폴백 시 지연 생성** — 검토 경미 1 → FB-54ⓑ(§7.9·§7.11).

### 7.5 Grep 수치 (V-5 · DoD 1·2 — 최종)

| 패턴 | 결과 |
|---|---|
| `_run_claude_cli_streaming\(` · `_run_api_streaming\(` · `_run_codex_streaming\(` | `convert_service.py` 각 2건(어댑터 정의 1 + `_dispatch_engine_call` 안 1) · 타 파일 0 |
| `record_engine_result\(engine, success=True\)` | 1건 |
| 엔진 예외 `except (…)` | 2건(`_run_llm_with_fallback` · `_regression_run_case`) |
| `llm_runner\.run_(claude_cli\|api\|codex)\(` | `convert_service.py` 각 1건 |
| `llm_runner.py`의 `convert_service` import | 0건 |
| 리터럴 `"--tools"` | `claude_cli_adapter.py` 1건(`TOOL_RESTRICTION_ARGS`) |
| `convert_service.py`의 `subprocess.Popen(` | 0건 |

### 7.6 줄 수

`convert_service.py` 4,353 → 4,174(B-4) → **3,967**(B-5) · `llm_runner.py` 신설 **280줄**.

### 7.7 FB-52 · FB-53

- **FB-52**: `conftest.py` `dirs`에 3상수(`split_service.SPLIT_DIR` · `convert_service`/`upload_service.SOURCES_IMAGES_DIR` — 뒤 둘은 같은 격리 경로). 전체 테스트 전후 실 `import/split/`·`sources/images/` = 워크트리에 디렉터리 자체가 생기지 않음(0 → 0).
- **FB-53**: `httpx==0.28.1` + 주석 2줄(`httptools`와 `idna` 사이) · `pip install -r --dry-run` 전부 already satisfied(해석 버전 변화 0) · `pip check` No broken requirements · 라이선스 BSD-3-Clause.

### 7.8 실 CLI 호출 (V-7 · DoD 6)

메인 세션 · 서버 미구동 · 서비스 함수 직접 호출 · 스크래치 스니펫 미커밋 · 리스너 신설 0.

| 시점 | 호출 | 결과 | 소요 | 잔존 프로세스 |
|---|---|---|---|---|
| ⓐ B-5 머지 전 | `convert_service._run_claude_cli_streaming("OK 한 단어만 출력하라.", timeout_seconds=120, job_id="s67-smoke", model=None)` | `'OK'`(길이 2) | 2.1초 | 스니펫이 띄운 PID 1개 잔존 0 |
| ⓑ B-6 머지 전 | `llm_engine_service._check_claude_cli_login()` | `(True, None)` | 2.4초 | PID 1개 잔존 0 |

V-7의 선택 항목(`stream-json --verbose`로 `init.tools == ["Read"]` 확인)은 **미수행** — R49 추기에 그 실측은 적지 않았다.

### 7.9 검토 결과 (stage-reviewer · Opus)

**통과 — DoD 7/7 · 치명 0 · 중요 0 · 경미 1.**

검토자가 한 것:
- 9함수 분기 본문을 원본과 줄 단위 대조(프롬프트 · blocks · `suffix` · `directives` 동일).
- `llm_runner.py`를 원본과 대조(§2 D의 5종 치환 외 차이 0).
- V-0 시점 코드를 따로 풀어 특성 테스트가 교체 전 코드에서 통과함을 직접 확인.
- 변이 실험: 프롬프트 조립을 루프 앞으로 올리면 특성 테스트 9건 실패(= 회귀 포착).
- `services.llm_runner` 단독 import 시 `convert_service` 미로드(전이 순환 0).
- 재수출 동일성: `cs.ClaudeCliError is llm_runner.ClaudeCliError` · `cs._claude_cli_args is claude_cli_adapter.stream_args`.

**경미 1**: 특성 테스트가 "cp949 입력 + codex·API 엔진에서는 재인코딩 tmp를 만들지 않는다"와 "cp949 입력에서 CLI로 폴백할 때 tmp가 그 시점에 지연 생성된다"를 단언하지 않는다 — 변이 실험: `_do_convert`의 조립 맨 앞에서 엔진과 무관하게 `_ensure_cli_recoded_tmp`를 불러도 220건 통과. 현행 운영 코드는 올바르다. V-0 파일 무수정 원칙상 **이 stage에서 고치지 않고 등재**(FB-54ⓑ · 처분 = 사용자).

### 7.10 지시서 대비 편차 (전부 동작 무관)

1. `convert_service.py` typing import에 `Callable` 추가(B-1 — `PromptBuilder`용).
2. `claude_cli_adapter.py` typing import에 `List` 추가(B-5).
3. `_check_claude_cli_login`에 함수 안 `from services import claude_cli_adapter` 1줄(B-6 — §2 H가 지정한 방식).
4. `requirements.txt` 주석 = 2줄.
5. `conftest.py` 머리 docstring의 "5개" → "8개" 갱신.
6. PR 5개(구현 4 + 문서 1).
7. `scripts/run-tests.ps1`의 `-Full`은 "전체 실행"이 아니라 상세 출력 옵션 — 게이트는 인자 없는 기본 실행(전체)으로 수행(§3 B-0 ①·V-2의 `-Full` 표기는 이 뜻으로 읽는다).
8. 교체 보류 묶음 0.

### 7.11 범위 밖 발견·등재

**FB-54**(별지 §13 · backlog §2 · 미편성 · 사소 · 다음 백엔드 stage(V3-04/05) 동승 후보 · DDL 0):
- ⓐ `backend/requirements.txt`에 `httpcore`(1.0.9 · BSD-3-Clause · `httpx` 0.28.1의 직접 의존)가 고정돼 있지 않다(`httpx`의 나머지 의존 anyio·certifi·idna와 `httpcore`의 의존 h11은 고정됨 — FB-53과 같은 종류의 위험).
- ⓑ §7.9 경미 1(특성 테스트의 cp949 tmp 미생성·지연 생성 단언 누락).

### 7.12 완료 절차 이행 · 다음

- CHANGELOG v2.07.5(발행 대기) 1항목 · stage-index 67행 · backlog(FB-52·FB-53 §2 → §4 종결 · V3-P2 비고 · FB-40 ⓑ 완료 · FB-54 등재 · 기준일 줄) · 별지 §13(FB-52·FB-53 `← 완료` · FB-40 `← ⓑ 완료` · FB-54 신규 행) · `v3.plan.md` V3-03·G2·V-R4 추기 · 마스터 §15 R49 추기 1구(+ 헤더 Draft v0.72).
- 설계 3분할 · 매뉴얼 · `CLAUDE.md` · `VERSION` · `frontend/**` 무접촉.
- **다음**: backlog V3-P2의 V3-04(프롬프트 파일화) 또는 V3-05(잡 러너 추출) 편성(`/stage-plan`).
