# Stage 71 — V3-07 `convert_service` 분할·공용화: 잎 모듈 4 + `services/jobs/<kind>` 10 + 디스패치의 `llm_runner` 이전 · V-R4 이음매 전부 제거 · `convert_service.py` 소멸 · `routers/notes.py` 로직 → `note_service.py` + 사소 정비 동승(FB-40ⓒ · FB-49 주석 · FB-55ⓔ · FB-56ⓐ) (v2.0.x · 사소)

> 상태: **착수 전** — 편성 2026-12-08 · 번호 71 · 선행 = V3-03(stage-67)·V3-05(stage-69) **충족** · V3-06(stage-70 · v2.08.1 발행) 뒤 · 진행 중 stage 0(stage-54 캡처는 착수 전 보류 그대로 — 무접촉) · **사용자 확정 대기 0**(§2는 위임 판정 = 권고안 확정 · 이견 시 해당 규약만 교체 — 특히 §2 B의 `convert_service.py` 소멸과 §2 H의 불변 검사 기준선 자리 이동) · **사용자 확인 항목 0**(§5).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기·문서·운영 정비"): 내부 구조 이동 + 운영 정비. 새 기능 표면 0 · DDL 0 · API 0 · 응답 스키마 0 · settings 키 0 · 기능 퇴역 0 · 프론트 0 · 사용자 대면 화면 변경 0. `v3.plan.md`가 V3-07을 "(사소 · 동작 무변)"으로 명기. **의도된 동작 변경 3건은 §2 A에 전수 열거**(그 밖은 동작 무변 — 테스트로 증명). → 산출 버전 = 규약 ② PP+1 = **v2.08.2 예정**(완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0.
> 생성 경위: `backlog.md` §1 **V3-P2**(정본 `v3.plan.md` §4 P2 **V3-07** — 게이트 **G2 마감** · V3-P2의 마지막 조각) + 동승 **FB-56 ⓐ**(별지 §13 — "`_do_fetch` 이동 때") · **FB-55 ⓔ**("V3-07에서 재론") · **FB-49 선택지 ⓑ 주석만**(개명 ⓐ는 V3-13 재론) · **FB-40 ⓒ**(`preview_store` id `fullmatch`). 잔여로 남기는 것: FB-40 ⓕ(프론트) · FB-49 개명 · FB-34(핵심 stage 동승 조건) · 이 편성에서 "하지 않음"으로 판정한 인계분 = **FB-57**(별지 §13 — 같은 날 등재).
> 정본 포인터: 범위·순서 = `v3.plan.md` V3-07 · 게이트 = 같은 문서 §2 **G2** · 원칙 = §1("옮기되 다시 쓰지 않는다" · "동작 무변을 테스트로 증명") · 패치 지점 = §8 **V-R1·V-R4**(이음매 정본 목록 = `docs/04-archive/stages/stage-69-v3-job-runner.plan.md` §7 "PR-B"·"V3-07 인계" + `stage-70-v3-job-persistence.plan.md` §7 "V3-07 인계") · 잡 계약 = 설계 `.api.md` §4.24·§4.34·§4.37 — **설계 3분할 계약 무변 · DDL 0 · API 0**(설계가 `convert_service`를 내부 위치 포인터로 적은 곳은 구현 뒤 실측으로 고친다 — §3 D-3) · 불변 규칙 4·9·10 · D10/R40(신규 의존 0).

## 1. 범위 (코드 실측 2026-12-08 — `convert_service.py` 3,430줄 · 최상위 def/class 142 · stage-70 완료 후)

`v3.plan.md` V3-07의 줄 번호(119-270 · 271-560 · 829-1237 · "4,085줄")는 작성 시점 값 — **아래가 현행**이다(`backend/services/convert_service.py` 기준).

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep·Read 근거 `파일:라인`) |
|---|---|---|---|
| **V3-07 ① URL 다운로드·SSRF**(backlog §1 V3-P2 · `v3.plan.md` V3-07 단계 ①) | 리팩토링(동작 무변) | → 신규 잎 `services/fetch_source.py` | `:123~258` — `MAX_DOWNLOAD_BYTES` `:123` · `_ALLOWED_CONTENT_TYPES` `:126` · `_assert_public_host` `:147` · `_filename_from_url` `:160` · `_download_source_url` `:179`. 외부 사용: `routers/convert.py:45` · `routers/imports.py:46·51·128` · `routers/split.py:49`(`MAX_DOWNLOAD_BYTES`) · `split_service.py:405`(`_download_source_url`) |
| **V3-07 ② 포맷 판별**(단계 ②) | 리팩토링(동작 무변) | → 신규 잎 `services/format_detect.py` | `:275~560` — 매직 `:275~277` · `TooLargeError` `:305` · `DocParseFailedError` `:324` · `ImportDetection` `:340` · `_detect_image_magic` `:361` · `_is_hwpx` `:373` · `_detect_import_format` `:478` · `_detection_input_size` `:552`. 외부 사용: `answer_key_service.py:124~128` · `split_service.py:172·414~420` · `upload_service.py:16`(`_detect_image_magic`) |
| **V3-07 ③ 출력 파싱·오류 문구**(단계 ③) | 리팩토링(동작 무변) | → 신규 잎 `services/llm_output.py` | `:663~760`(`InvalidLlmOutputError` `:663` · `_looks_truncated` · `_looks_impure` · `_parse_json_payload` `:720` · `_raise_invalid_output` `:733`) + `:894~1075`(`_invalid_output_action` `:894` · `_fallback_error_info` `:944`). 외부 사용: `split_service.py:640~680`(`InvalidLlmOutputError` 7곳) |
| **V3-07 ④ kind별 이동**(단계 ④) | 리팩토링(동작 무변) | `_do_*`/`start_*`/`get_*`/`apply_*` → 신규 패키지 `services/jobs/<kind>.py` 10개 + 공용 2개 + 배선 | 핸들러 10: `_do_convert` `:1414` · `_do_fetch` `:1715` · `_do_regenerate` `:2175` · `_do_answer_key_job` `:2402` · `_do_explain_job` `:2555` · `_do_explain_extra_job` `:2819` · `_do_applied_exam_job` `:2953` · `_do_improve_proposal_job` `:3044` · `_do_improve_regression_job` `:3271` · `_do_split_analyze_job` `:3359`. 등록 10줄 = `:1289~1305`(레인·`requeue`의 유일한 정본) · 주입 `job_runner.configure(cleanup=…, classify_failure=…)` `:1282`. 공용: `_new_job_base` `:1903` · `_resolve_engine_and_model` `:1879` · `_write_tmp_file` `:259` · `_cleanup_job_tmp` `:1179` · `_read_job_source` `:1198` · `rebuild_job_record` `:1215` · `sweep_convert_tmp` `:1255` · `_classify_job_failure` `:1105` · 프롬프트 조립 `:1311~1413`. `services/jobs/` 디렉터리·`jobs*.py` 모듈 **부재**(Glob — `alembic/versions/b7d2e4f6a931_s70_jobs.py`뿐 · 이름 충돌 0) |
| **V3-07 ④′ 디스패치의 `llm_runner` 이전**(G2 "`llm_runner` 1곳 경유" · stage-67 §2·stage-69 §2 C 인계) | 리팩토링(동작 무변) | 디스패치·폴백·엔진 실패 처리·실행기 어댑터 3종 → `llm_runner.py` | `_job_run_hooks` `:569` · 어댑터 `_run_claude_cli_streaming` `:593` · `_run_api_streaming` `:641` · `_run_codex_streaming` `:1368` · `_handle_engine_failure` `:798` · `_dispatch_engine_call` `:848` · `_run_llm_with_fallback` `:872` · `_register_job_proc` `:1364`. `llm_runner.py`의 실행기 본체 = `run_claude_cli` `:50` · `run_api` `:180` · `run_codex` `:262`(현재 import = `database.BASE_DIR` + `claude_cli_adapter`·`codex_adapter`·`llm_engine_service`) |
| **V3-07 ⑤ 중복 헬퍼 통합**(단계 ⑤) | 정비(동작 무변) | 같은 본문의 헬퍼를 1곳으로 | `_safe_name` **3곳** = `convert_service.py:762` · `import_service.py:120` · `improve_service.py:202` · `_estimate_usage` **3 + 1** = `answer_key_service.py:98` · `applied_exam_service.py:155` · `improve_service.py:812`(+ `fetch_service.estimate_usage` — 시그니처가 서로 다르다) · `_find_claude_executable` = **정의 1곳**(`llm_engine_service.py:234` — `v3.plan`의 "2곳"은 stage-67에서 `claude_cli_adapter`로 수렴돼 이미 해소 · B-0 ⑧에서 확인만) · 블록 검증 **2곳** = `routers/notes.py:44` · `document_service.py:74`(`_validate_blocks_shape`) |
| **V3-07 ⑥ 노트 라우터 로직**(단계 ⑥) | 리팩토링(동작 무변) | `routers/notes.py`의 비즈니스 로직 → 신규 `services/note_service.py` | `routers/notes.py` 약 275줄 — 헬퍼 11(`:35~126`: `_err`·`_check_title`·`_validate_blocks_shape`·`_check_size`·`_projection_required`·`_make_excerpt`·`_to_note_out`·`_to_list_item`·`_duplicate_title`·`_get_note_or_404`·`_list_notes`) + 엔드포인트 7(`:162~261`). 외부 직접 import 2곳 = `routers/trash.py:25`(`_list_notes`) · `tests/test_notes_duplicate.py:20`(`_duplicate_title`·`TITLE_MAX_LEN`) |
| **V-R4 이음매 제거**(`v3.plan.md` §8 V-R4 · V3-07 DoD "재수출 제거") | 정비(동작 무변) | 재수출·어댑터·속성 위임·주입 인자 제거 + 테스트 패치 지점 이전 | 같은 객체 재수출 `:79·93~97·778~780·1076` · 모듈 클래스 교체 `_ConvertServiceModule` `:100~113`(`_CURRENT_JOB_ID` 위임) · 함수 어댑터 `:116·770~797·1079~1102·1136~1173` · `ClaudeCliError` 재수출 `:65` |
| **지연 import**(G2 "5곳 이하") | 정비(동작 무변) | convert 계열의 함수 내부 지연 import를 5곳 이하로 | **기준선 14줄**(Grep `^\s{4,}(from\|import) ` — 프로젝트 내부 대상만): 파일 안 4 = `:1716·1841`(`fetchers.registry`) · `:3360·3385`(`split_service`) + 역방향 10 = `applied_exam_service.py:237·268` · `import_run_service.py:519·1211` · `import_service.py:326·1578` · `improve_service.py:867·890·965·988` |
| **FB-56 ⓐ**(backlog §2 · 별지 §13) | 결함 정비(의도된 변경 ①) | fetch 파일 모드에서 형식 판별이 예외를 내도 임시 파일이 남지 않게 | `_do_fetch` `:1739` `_write_tmp_file` → `:1745` `_detect_import_format`(예외 가능) → `:1749` `job["_tmp_path"]` 기록. 정리 대상 = `job_runner.py:96~101` `_tmp_path` + `_extra_tmp_paths` · 실패 수집 입력 = `job_runner.py:739` `tmp_path`(= `_tmp_path`만) · `_extra_tmp_paths`는 `_new_job_base` 기본 `[]`(`:1929`)이고 DB payload에서 제외(`job_store.py:40`) |
| **FB-55 ⓔ**(backlog §2 · 별지 §13) | 정비(동작 무변) | `"\n\n## 원본 출처\n"` 리터럴 2곳 → 상수 1곳 | `:2106`(`_build_regenerate_prompt`) · `:2519`(`_build_explain_prompt`) |
| **FB-49 선택지 ⓑ**(backlog §2 · 별지 §13) | 정비(주석) | fetch 계열 `exam_ref` = 게시물 키라는 주석 | `fetchers/base.py:30` · `fetch_service.py:228` · `import_run_service.py:818`(등재 시점 줄 — B-0 ⑩에서 현행 확인) + `_do_fetch`의 `job["_exam_ref"]` `:1724` |
| **FB-40 ⓒ**(backlog §2 · 별지 §13) | 정비(의도된 변경 ②) | preview id 검증 `match` → `fullmatch` | `preview_store.py:62` `_PREVIEW_ID_RE.match(...)`(정규식 `:38` = `^[A-Za-z0-9_-]{1,64}$` — `$`가 끝 개행 앞에서도 맞아 `"id\n"`이 통과한다) |

**참조 규모 실측**(이전 대상): `convert_service` 문자열 = `backend/**/*.py` **51파일 391건**(자기 자신 1 포함) — 테스트 **25파일 263건** + 별칭 `cs.` **13파일 561건** / 운영 26파일 128건(실코드 참조 = 라우터 6: `convert`·`documents`·`fetch`·`imports`·`llm`·`split` + 서비스 10: `answer_key_service`·`applied_exam_service`·`backup_service`·`import_run_service`·`import_service`·`improve_service`·`job_recovery`·`split_service`·`trash_service`·`upload_service` · 나머지는 주석). **테스트의 패치·직접 대입 지점 = 15파일 62곳**(Grep `setattr\((cs|convert_service), "…"` + `cs._CURRENT_JOB_ID = ` — `_do_*` 바꿔 끼우기 16 · `_CURRENT_JOB_ID` 직접 대입 13(`test_job_center.py` 11 + `test_job_lanes.py` 2) · `_JOBS` 이름 재대입 6 · `_set_phase` 5 · 실행기 어댑터 5 · `SessionLocal` 3 · `_handle_engine_failure`·`_parse_json_payload` 각 2 · 경로·한도 상수 4 · 그 밖 6).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · **사용자 확정 대기 0**)

### A. "동작 무변"의 경계 — 의도된 동작 변경 전수(3건 · 이 밖은 전부 무변)

| # | 변경 | PR | 관측 지점 | 근거 |
|---|---|---|---|---|
| ① | fetch 파일 모드: 형식 판별이 예외를 내도 그 잡의 임시 파일이 잡 종료 때 지워진다 | H | 판별 실패 뒤 `convert_tmp/` 파일 0(종전 = 1개 잔류 → 다음 기동 청소) · **실패 수집 입력은 종전 그대로**(원본 바이트 없음 — §2 G) | FB-56 ⓐ |
| ② | preview id 검증이 문자열 전체 일치(`fullmatch`) — 끝에 개행이 붙은 id는 무효 | H | 그런 id의 요청이 "없는 id"와 같은 경로로 처리(B-0 ⑪에서 현행 응답 확인) · 정상 id 영향 0 | FB-40 ⓒ |
| ③ | 로거 이름이 `services.convert_service` → 옮겨 간 모듈 이름(문구·레벨·시점 무변) | B~G | 서버 콘솔 로그의 로거 이름 | 파일 이동의 귀결(stage-69 §7 ⓛ 전례) |

API 응답(각 kind 상태 엔드포인트 · `GET /api/llm/jobs` · 취소·지우기·일시정지 · `error_info` 어휘·문구) · 잡 레코드의 키·기본값 · 잡 상태 전이·레인·재투입 가능 여부 · 폴백·엔진 선택 · 프롬프트 문자열(stage-68 골든) · 반입 건 이벤트 종류·순서 · `jobs` 테이블에 쓰는 값(`payload_json` 키 포함 — v2.08.1이 쓴 행을 그대로 복구할 수 있어야 한다) = **무변**. 예외 클래스의 `__module__`·traceback 경로가 바뀌는 것은 변경으로 세지 않는다(응답·저장에 실리지 않는다 — B-0 ⑥에서 확인). 표 밖의 차이를 만들어야 통과하는 변경은 이 stage의 것이 아니다 — 멈추고 보고.

### B. 목표 구조 — `convert_service.py`는 **소멸**한다(파사드 없음)

- **판정**: 얇은 파사드(공개 진입점 재수출)를 남기지 않는다. 근거: ⓘ `v3.plan.md` V3-07 DoD가 "재수출 제거"를 명기 ⓙ 재수출 파사드는 패치 지점이 둘(파사드 이름 · 정본 이름)이 돼 V-R4를 그대로 남긴다 ⓚ `convert` kind도 다른 9 kind와 같은 자리(`services/jobs/convert.py`)에 있어야 "kind별 파일" 규칙에 예외가 없다. 라우터·서비스의 import 경로는 **옮긴다**(§2 E).
- **G2 "1,000줄 이하"의 이 stage 해석**: `convert_service.py` 부재 + 분할 산출 모듈 **어느 것도 1,000줄을 넘지 않는다**(`llm_runner.py` 포함). 목표치 = kind 파일 400줄 이하(`v3.plan.md`의 "100~250줄"은 목표이지 게이트가 아니다 — 초과 파일은 §7에 줄 수와 사유).
- **신규 모듈**(이름 확정 · 내용은 아래 이동표):
  - 잎 5: `services/fetch_source.py` · `services/format_detect.py` · `services/llm_output.py` · `services/category_path.py` · `services/storage_paths.py`
  - 패키지 `services/jobs/`: `__init__.py`(배선) · `_base.py`(잡 레코드·임시 파일·실패 분류) · `_prompting.py`(원본 첨부 조립·convert 빌더·지시 줄 생성기) · kind 10 = `convert.py` · `fetch.py` · `regenerate.py` · `explain.py` · `explain_extra.py` · `answer_key.py` · `applied_exam.py` · `improve_proposal.py` · `improve_regression.py` · `split_analyze.py`
  - `services/note_service.py`(§2 I)
- **의존 방향**(DoD Grep 대상 · 위반이 필요하면 멈추고 보고):
  - `job_runner` = 표준 라이브러리 + `exceptions`만(stage-69 규칙 그대로).
  - 잎 5 = `services.jobs`·`job_runner`·`llm_runner`·형제 서비스(`import_service`·`improve_service`·`split_service`·`answer_key_service`·`applied_exam_service`·`import_run_service`) import 0. (`llm_output`은 예외 클래스 판정을 위해 `format_detect`·`fetchers.base`·`llm_engine_service`·어댑터·`llm_runner.ClaudeCliError`를 볼 수 있다 — `ClaudeCliError` 때문에 순환이 생기면 B-0 ④에서 보고.)
  - `llm_runner` → `job_runner`·잎 가능 · `services.jobs` import 0.
  - `jobs/_base`·`jobs/_prompting` → 잎·`llm_runner`·`job_runner` · kind 모듈 import 0.
  - kind 모듈 → `_base`·`_prompting`·잎·`llm_runner`·`job_runner`·형제 서비스 · **kind ↔ kind import 0**(둘 이상의 kind가 쓰는 함수는 `_base`·`_prompting`으로).
- **이동표**(잠정 — B-0 ③의 호출 그래프로 확정 · 위 의존 방향이 우선 · 본문은 **그대로** 옮긴다):

| 현행 구간(`convert_service.py`) | 심볼 | 목적지 |
|---|---|---|
| `:74~76` · `:1515~1516` | `PROMPTS_DIR`·`CONVERT_PROMPT_PATH`·`CONVERT_TMP_DIR`·`SOURCES_DIR`·`SOURCES_IMAGES_DIR` | `storage_paths.py`(이 파일이 가진 상수의 자리만 정한다 — 다른 모듈의 같은 값 상수와 합치지 않는다 · B-0 ⑤) |
| `:78` · `:86` | `DEFAULT_TIMEOUT_SECONDS` · `API_MAX_OUTPUT_TOKENS` | `jobs/_base.py` · `llm_runner.py` |
| `:123~258` | URL 다운로드·SSRF 일체 | `fetch_source.py` |
| `:275~560` | 판별 일체(예외 2 · `ImportDetection` 포함) | `format_detect.py` |
| `:663~760` · `:894~1075` | 출력 파싱 · 오류 문구(`_invalid_output_action`·`_fallback_error_info`) | `llm_output.py` |
| `:1590~1654` | `normalize_category_path`·`normalize_category_path_lenient` + 상수 3 | `category_path.py` |
| `:569~660` · `:798~893` · `:1364~1382` | `_job_run_hooks` · 실행기 어댑터 3 · `_handle_engine_failure` · `_dispatch_engine_call` · `_run_llm_with_fallback` · `_register_job_proc` | `llm_runner.py`(어댑터 3개는 소멸 — 디스패치가 실행기 본체를 직접 부른다) |
| `:610~640` · `:1311~1363` · `:1383~1396` · `:1519~1589` · `:1655~1667` · `_explanation_spec_lines` `:2502` | `_IMAGE_MEDIA_TYPES`·`_api_content_blocks_for_file` · `_assemble_source_prompt`·`_api_text_block`·`_source_attach_mode` · convert 빌더 5 · 지시 줄 생성기 3(`_fetch_category_path` 포함) · 해설 규격 블록 | `jobs/_prompting.py` |
| `:259` · `:1105~1130` · `:1179~1278` · `:1397~1413` · `:1879~1944` · `_run_text_prompt` `:2547` | `_write_tmp_file` · `_classify_job_failure` · `_cleanup_job_tmp`·`_read_job_source`·`_loads_json`·`rebuild_job_record`·`sweep_convert_tmp` · `_ensure_cli_recoded_tmp` · `_resolve_engine_and_model`·`_new_job_base` · 텍스트 프롬프트 실행 | `jobs/_base.py` |
| `:1282~1305` | `job_runner.configure(…)` + 등록 10줄 | `jobs/__init__.py`(§2 D) |
| `:2051~2068` | `job_label` · `set_job_run_label` | `job_runner.py`(레지스트리만 만진다 — 표준 라이브러리 규칙 유지) |
| `:1414~1514` · `:1945~2050` · `:2070~2094` | `_do_convert` · `start_convert_job`·`start_convert_job_from_url` · `get_convert_job` | `jobs/convert.py` |
| `:1668~1878` | `_save_fetch_images`·`_fetched_exam_to_text`·`_do_fetch`·`start_fetch_job` | `jobs/fetch.py` |
| `:2095~2331` | regenerate 일체(`_normalize_regenerate_draft` 포함 — `applied_exam_service.py:301`이 쓴다) | `jobs/regenerate.py` |
| `:2332~2501` | answer_key 일체(답지 빌더 5 포함) | `jobs/answer_key.py` |
| `:2510~2702` | explain 일체(`apply_explain_job`·표식 포함) | `jobs/explain.py` |
| `:2703~2887` | explain_extra 일체(`delete_explanation_extra` 포함) | `jobs/explain_extra.py` |
| `:2888~3033` | applied_exam 일체 | `jobs/applied_exam.py` |
| `:3036~3128` | improve_proposal 일체 | `jobs/improve_proposal.py` |
| `:3131~3356` | improve_regression 일체(`_regression_run_case` 포함) | `jobs/improve_regression.py` |
| `:3357~3430` | split_analyze 일체 | `jobs/split_analyze.py` |
| `:79·93~113·116·770~797·1076~1102·1136~1173` | V-R4 재수출·어댑터·속성 위임 | **삭제**(§2 F) |

- **이동 규칙**: 함수·상수의 이름·시그니처·본문·주석·docstring을 바꾸지 않는다(private 밑줄 포함 — 개명은 이 stage의 일이 아니다). 바뀌는 것은 ⓘ 다른 모듈로 간 심볼을 부르는 줄의 접두(`_parse_json_payload(` → `llm_output._parse_json_payload(`) ⓙ 어댑터가 사라진 호출(`_set_phase(` → `job_runner.set_phase(`) ⓚ import 문뿐이다. **한 커밋에 이동과 그 밖의 수정을 섞지 않는다**(검토는 `git diff --color-moved`로 "옮긴 줄"과 "접두만 바뀐 줄"을 가른다).
- **빌더 10개(convert 5 · 답지 5)의 통합은 하지 않는다**(stage-68 인계 "빌더 통합·모듈 분리" 중 **모듈 분리만**). 근거: 골든 30건과 단위 테스트가 빌더를 이름·시그니처로 직접 부르고, 10개의 꼬리 문구·인자 관례가 전부 다르다 — 통합은 재작성이다(원칙 3). 잔여 = FB-57 ⓓ.

### C. 호출 관례 — 패치 지점이 한 곳이 되게

- 다른 모듈로 옮겨 간 **함수·경로 상수·한도 상수**는 `모듈.이름` 형태(호출 시점 모듈 속성 조회)로만 쓴다 — `from services.llm_output import _parse_json_payload` 꼴의 이름 복사 금지. 이유: 테스트가 정의 모듈 한 곳만 패치하면 모든 호출자가 그 값을 본다(현행 "한 모듈 전역" 의미의 보존). 예외 = **예외 클래스**(`except` 절 가독성 — 테스트가 클래스를 패치하지 않는다)와 타입 표기용 이름.
- 형제 서비스·라우터의 import 관례: `from services.jobs import convert as convert_job` 꼴(`<kind>_job` 별칭) · 잎은 `from services import format_detect` 꼴.
- `SessionLocal`은 현행처럼 쓰는 모듈이 `from database import SessionLocal`로 묶는다(테스트의 패치 대상 = 그 함수가 사는 모듈 — §2 E T5).
- `_LOGGER = logging.getLogger(__name__)`은 모듈마다 둔다(의도된 변경 ③).

### D. 배선 — 핸들러 등록·레인·구독 순서

- `jobs/__init__.py`가 kind 모듈 10개를 import하고, **등록 10줄**(`register_handler(kind, fn, lane=…, requeue=…)`)과 `job_runner.configure(cleanup=…, classify_failure=…)`를 **한 곳에** 둔다 — 레인·재투입 가능 여부의 유일한 정본이라는 현행 성질 유지(값 10쌍 무변). 등록은 늦은 결합(`lambda job_id, job: convert._do_convert(job_id, job)` 꼴 — 테스트가 kind 모듈의 `_do_*`를 바꿔 끼운다).
- 이벤트 구독 등록 순서(`improve_service` 수집 → `import_run_service` 반입 건 훅 — `convert_service.py:52` 주석)를 `jobs/__init__.py`의 import 순서로 고정한다(PR-A에서 현행 순서를 테스트로 먼저 고정).
- `job_recovery`·`backup_service` 등 "10 kind가 등록돼 있어야 하는" 모듈은 `services.jobs`를 최상위 import한다(stage-70 §7.6 "`lane` 파생이 `convert_service` import에 의존" 승계 — 의존 대상만 바뀐다).
- `configure` 주입 2종(`cleanup`·`classify_failure`)은 **남긴다**(V-R4 임시 표기만 지운다). 근거: `job_runner`의 "표준 라이브러리만" 규칙을 지키는 정식 경계다 — 파일 삭제 호출과 예외 클래스 판정은 `job_runner` 밖에 있어야 한다.
- `__init__` 배선이 순환을 만들면(B-0 ④) 배선을 `jobs/_wiring.py`로 내리고 `__init__`이 그것을 import하는 형태까지만 허용 — 그 밖의 구조는 보고.

### E. 테스트 패치 지점 이전(V-R4 종결) — 허용 수정의 전수 열거

기존 테스트 파일의 수정은 아래 **T1~T5만** 허용한다. 단언식·기대값·테스트 함수의 수·픽스처 로직·매개변수 표는 바꾸지 않는다 · 삭제·skip·xfail 0 · 골든 데이터 파일 diff 0.

| # | 허용 수정 | 예 |
|---|---|---|
| T1 | import 문과 모듈 접두 치환(같은 심볼 · 새 정의 모듈) | `convert_service._detect_import_format(` → `format_detect._detect_import_format(` · `cs._do_convert` → `convert_job._do_convert` |
| T2 | V-R4 이음매 이름 → `job_runner` 정본 이름(고정표 — B-0 ②에서 33개 전수 대응표 작성 · stage-69 §7 "PR-B" 목록 기준) | `cs._JOBS` → `job_runner.JOBS` · `cs._purge_expired_jobs()` → `job_runner.purge_expired()` · `cs.cancel_job(` → `job_runner.cancel(` |
| T3 | 속성 위임 대체 | `cs._CURRENT_JOB_ID = v` → `job_runner.set_current_job_id(v)` · 읽기 → `job_runner.current_job_id()` |
| T4 | 죽은 줄 삭제 | `test_llm_dispatch.py`의 `job["_source_bytes"] = …` 대입(stage-69 §2 B — 읽는 코드 0) |
| T5 | `monkeypatch.setattr` 대상 모듈 선택(이름·값 무변) | `setattr(convert_service, "SessionLocal", …)` → 그 테스트가 부르는 함수가 사는 모듈 · `setattr(cs, "_set_phase", …)` → `setattr(job_runner, "set_phase", …)` |

- **T5의 의미 차이 점검**(B-0 ②): 어댑터를 패치하던 테스트(`_set_phase` 5곳 · 실행기 어댑터 5곳 · `_ensure_worker` 1곳)는 정본을 패치하게 되면 **가로채는 호출자가 늘 수 있다**(`job_runner` 내부 호출까지). 단언이 그 차이로 깨지는 지점은 테스트를 고치지 말고 보고 — 판정 선택지는 "핸들러 쪽 진입점을 `jobs/_base`의 정식 함수 1개로 둔다"(임시 이음매가 아닌 정식 경계 · 목록을 §7에)까지다.
- `_JOBS` 이름 재대입 6곳(`test_integrity_guards.py:43·49·51·178` · `test_job_runner_characterization.py:833·856`)은 `monkeypatch.setattr(job_runner, "JOBS", …)`로 옮긴다 — `job_runner.purge_expired`·`has_active_jobs`가 **호출 시점에 모듈 전역 `JOBS`를 읽는지** B-0 ②에서 확인한 뒤 `jobs` 인자 이음매를 지운다(기본 인자에 묶여 있으면 먼저 보고).
- `conftest.py`의 격리 autouse는 경로 상수의 새 자리(`storage_paths`)를 가리키게 옮긴다(T1 · 격리 대상 상수의 수가 줄어들면 안 된다 — B-0 ⑤).
- 검증: `git diff -U0 -- backend/tests`에서 `assert`·`pytest.raises`·`==`가 든 변경 줄이 전부 T1~T3 접두·이름 치환인지 검토자가 확인한다. 테스트 수 = 기준선 + 이 stage가 더한 것(감소 0).
- T1~T5로 살릴 수 없는 테스트가 나오면 고치지 말고 멈추고 보고한다.

### F. 이음매 제거 범위(V-R4 정본 목록 대비)

- **제거**: 같은 객체 재수출 10(`_JOBS`·`_JOBS_LOCK`·`_QUEUE`·`_QUEUE_RESUME_EVENT`·`_ETA_SAMPLES`·`_ETA_LOCK`·`_ETA_MAX_SAMPLES`·`_TERMINAL_JOB_STATES`·`JOB_TTL`·`_JobCancelled`) · 함수 어댑터 23 · `_run_hook_snapshot` 어댑터 · 모듈 속성 위임 `_CURRENT_JOB_ID`(모듈 클래스 교체 포함) · `jobs` 인자 2(`purge_expired`·`has_active_jobs`) · 실행기 어댑터 3 · `ClaudeCliError` 재수출 · `submit(…, wake=…)` 인자(호출자가 전부 `job_runner.ensure_worker`를 직접 쓰게 되면 — `test_explanation_extra.py:64`의 무력화가 `job_runner.ensure_worker` 패치로 같은 효과인지 B-0 ②에서 확인 · 아니면 인자를 남기고 보고) · 죽은 `_source_bytes` 대입(T4).
- **남기는 것(정식 경계로 승격 — 임시 표기 삭제)**: `configure(cleanup=…, classify_failure=…)`(§2 D) · `configure(store=…)`(stage-70 — lifespan 주입).
- **하지 않는 것**(FB-57로 등재): 잡 레코드 내부 상태 literal `"running"`(대기·실행 공용)의 정리 — 테스트 85건이 그 값을 단언하고(stage-70 §4 표), 바꾸면 "단언 무변"과 "잡 레코드 모양 무변"을 함께 깬다 · `backup_service`의 `engine` import 시점 결합 — 고치면 `backup_service.engine`을 패치하는 테스트를 T1~T5 밖으로 손대야 한다 · `test_job_recovery.py` `jr` 픽스처의 대기 조건(bulk 표지만 본다) — 픽스처 로직 변경.

### G. FB-56 ⓐ — 기록 시점이 아니라 "정리 목록"으로 닫는다

- `_do_fetch` 파일 모드에서 `_write_tmp_file` 직후 · 판별 호출 **이전**에, 그 경로를 잡의 `_extra_tmp_paths`에 `_JOBS_LOCK` 아래에서 추가한다. `_tmp_path` 기록 시점(판별 성공 뒤)은 **그대로** 둔다.
- 근거: 정리(`job_runner`의 종료 시 삭제)는 `_tmp_path` + `_extra_tmp_paths`를 지우고, 실패 수집은 `_tmp_path`만 읽는다 → 판별 실패 잡의 실패 수집 입력은 종전과 같고(원본 없음) 파일만 지워진다. `_extra_tmp_paths`는 DB payload 제외 키라 저장 값 무변 · fetch 재투입은 원본을 다시 내려받으므로 영향 0.
- 같은 경로가 두 목록에 함께 실리는 성공 경로에서 삭제가 중복 호출돼도 무해한지(`unlink(missing_ok=True)` · 재시도 목록에 중복이 쌓이지 않는지) B-0 ⑨에서 확인한다 — 문제가 있으면 `_tmp_path` 기록 때 그 경로를 `_extra_tmp_paths`에서 빼는 1줄까지 허용.
- 같은 꼴의 순서(임시 파일 쓰기 → 예외 가능 호출 → 경로 기록)가 `_do_convert`의 URL 경로·답지 경로에도 있는지 B-0 ⑨에서 본다 — 있으면 **고치지 말고 보고**(이 stage의 의도된 변경은 §2 A 3건뿐).
- 이 변경은 이동 PR과 섞지 않는다(PR-H — `_do_fetch`가 `jobs/fetch.py`로 간 뒤).

### H. 불변 검사 기준선(`scripts/invariant-baseline.json`) — 자리 이동만 허용

- 현행: `fs-mutate` 규칙(패턴 `os\.remove\(|\.unlink\(|shutil\.rmtree\(|shutil\.move\(` · 파일 단위 건수)의 `backend/services/convert_service.py` = **2**(실측: 현행 일치는 `:1191` `target.unlink(` 1건 — 기준선이 실제보다 1 크다 · B-0 ⑦에서 재확인).
- **판정: 갱신한다 — 단 "같은 호출의 자리 이동"뿐.** 허용 = `convert_service.py` 항목을 지우고, `_cleanup_job_tmp`가 간 파일(`jobs/_base.py`)에 **실제 일치 건수**(1 예상)를 새 항목으로 넣는 것 · `fs-mutate` 합계가 늘지 않는다 · 다른 규칙·다른 파일 항목 diff 0 · 삭제 호출을 새로 쓰지 않는다(`_cleanup_job_tmp` 본문 무변 — 이 패키지의 유일한 삭제 지점). 갱신은 `_cleanup_job_tmp`를 옮기는 PR(PR-D)에서 하고, 기준선 JSON의 before/after를 §7에 붙인다. `-UpdateBaseline`이 다른 항목까지 바꾸면 그 PR을 멈추고 보고.
- stage-69가 이 갱신을 금지한 이유(이동과 무관한 PR에서 기준선이 느슨해지는 것 방지)는 그대로 유효하다 — PR-D 밖에서는 기준선 diff 0.

### I. 단계 ⑥ `routers/notes.py` → `note_service.py` — **같은 stage의 독립 PR**(PR-I)

- **판정: 분리하지 않는다.** 근거(실측): `routers/notes.py` 약 275줄 · 헬퍼 11 · 엔드포인트 7 · 외부 직접 import 2곳뿐(`routers/trash.py:25` · `tests/test_notes_duplicate.py:20`) — 한 PR로 끝나는 규모이고, 단계 ⑤의 "블록 검증 2곳"(`routers/notes.py:44` ↔ `document_service.py:74`)이 ⑥과 같은 함수라 stage를 나누면 ⑤가 두 stage에 걸친다. 별도 stage의 문서·발행 한 사이클 비용이 이동량보다 크다.
- **G2와의 분리**: ⑥은 G2 판정 항목이 아니다 — PR-I는 PR-B~H와 파일이 겹치지 않고 순서 의존도 없다. PR-I가 게이트를 통과하지 못하면 **⑥만 떼어 잔여로 남길 수 있다**(그 경우 V3-P2 행 비고 "07 잔여 = ⑥" + `v3.plan.md` V3-07 추기 — 메인 세션이 판정·기록 · G2 마감에는 영향 없음).
- 이동 대상 = 헬퍼 11 + 엔드포인트 본문의 조회·검증·저장 로직. 라우터에는 요청 파싱·`Depends`·서비스 호출·응답 모델만 남긴다. 오류 문구·`reason` 값·상태 코드 · `Page[NoteListItem]` 페이지네이션(설계 §3) · 소프트 삭제(불변 규칙 3) 무변. 커밋 경계(누가 `db.commit()`을 부르는지)는 현행 그대로 옮긴다.
- `_validate_blocks_shape` 통합: 두 본문이 **같으면** 1곳(`document_service` 쪽 또는 공용 자리 — B-0 ⑧에서 판정)으로, 다르면(허용 필드·오류 문구·`reason`이 다르면) 통합하지 않고 차이를 §7에 적는다 — 두 표면의 검증 결과가 달라지는 통합은 금지.
- 테스트 수정 = `test_notes_duplicate.py:20`의 import 1줄(T1).

### J. 지연 import — G2 "5곳 이하"의 이 stage 해석

- **판정 대상** = convert 계열(분할 산출 모듈 전부 + `llm_runner`·`job_runner`) **안**의 함수 내부 지연 import + 다른 `backend/services/**`·`routers/**`가 convert 계열을 함수 내부에서 지연 import하는 줄(역방향). 제3자 선택 의존(`anthropic`·`docx`·`openpyxl`·`pypdf`·`winreg`·`certifi`)과 convert 계열과 무관한 쌍(`llm_engine_service` ↔ 어댑터 · `qnet_api`·`fetchers` 내부 · `settings_service` → `doc_identity`)은 대상이 아니다. **기준선 14 → 5 이하**(합산).
- 줄이는 순서: ⓘ 잎 추출로 풀리는 것 — `import_service.py:326·1578` → `category_path` 최상위 import · `import_run_service.py:519·1211` → `job_runner.job_label`·`set_job_run_label` 최상위(이미 `job_runner`를 최상위 import한다) ⓙ `fetchers.registry` 2줄 → 최상위 승격(`fetch_service.py:23`이 이미 최상위로 import — 순환 없음 예상 · B-0 ④) ⓚ 남는 것은 **진짜 양방향 쌍**(형제 서비스 ↔ 그 kind 모듈: `applied_exam` · `improve_proposal`·`improve_regression` · `split_analyze`) — 쌍마다 **한 방향만 지연, 그 지연은 모듈 안 1곳**(같은 대상을 여러 함수가 각자 지연 import하지 않게 접근 지점을 하나로)으로 둔다. 어느 방향을 지연으로 둘지는 현행(kind 쪽이 서비스를 최상위 import · 서비스 쪽이 지연)을 기본으로 하고, B-0 ④에서 반대가 더 적으면 그쪽.
- 예상 잔여 3~4. 5를 넘기면 본문을 다시 쓰거나 콜백 주입으로 맞추지 말고 수치와 사슬을 보고한다(G2 판정은 메인 세션).
- "엔진 실행기 호출부 1곳"의 판정 = `backend/**`(테스트 제외)에서 `run_claude_cli(`·`run_api(`·`run_codex(` 호출이 `llm_runner.py` 안에만 있다(정의 줄 제외).

### K. 동승 정비 — 나머지 3건

- **FB-55 ⓔ**: `"\n\n## 원본 출처\n"`을 `jobs/_prompting.py`의 상수 1개로 두고 두 빌더가 그것을 쓴다. 조립 결과 바이트 무변(골든 diff 0이 증명) · 프롬프트 파일화는 하지 않는다.
- **FB-49**: 선택지 ⓑ(주석)만 — `fetchers/base.py`·`fetch_service.py`·`import_run_service.py`의 해당 3곳과 `jobs/fetch.py`의 `_exam_ref` 사용처에 "사이트 게시물 키 — `documents.exam_ref`(시험 식별)와 무관" 1줄. **개명(선택지 ⓐ)은 하지 않는다** — 어댑터 인터페이스와 저장된 `fetch_request.exam_ref` 키가 함께 바뀌어 "동작 무변"을 깬다(V3-13 API 타입 생성 때 재론 · FB-49 행은 미종결로 남는다).
- **FB-40 ⓒ**: `preview_store.py:62` 1줄(`fullmatch`) + 새 동작 테스트 1건(끝 개행 id 거부 · 정상 id 통과). `:149·155`의 `_HASH12_RE.match`는 파일명 조각 판별이라 범위 밖(같은 위험이 보이면 보고).
- **단계 ⑤ 통합 규칙**: `_safe_name` 3곳은 본문이 같은 것끼리만 1곳으로(다르면 차이를 §7에 적고 통합하지 않는다) · `_estimate_usage` 3곳은 시그니처·반환 필드를 유지하고 **공통 산식만** 1곳으로 뽑는다(산식이 서로 다르면 통합하지 않는다 — `answer_key_service._estimate_usage`를 직접 부르는 테스트 2건 무수정 통과가 조건) · `_find_claude_executable`은 확인만.

### L. PR 구성·게이트

| PR | 내용 | 운영 코드 | 테스트 수정 |
|---|---|---|---|
| A | 특성 고정 — 등록표(10 kind × lane × requeue)·구독 순서·커버리지 공백 보강 | **0줄** | 추가만 |
| B | 잎 5 추출(`fetch_source`·`format_detect`·`llm_output`·`category_path`·`storage_paths`) + 그 심볼의 외부 사용처 직접화 | 이동 | T1 · T5 |
| C | 디스패치·폴백·엔진 실패 처리 → `llm_runner` · 실행기 어댑터 3 제거 | 이동 | T1 · T5 |
| D | `jobs/` 뼈대(`__init__`·`_base`·`_prompting`) + `job_label` 2함수 → `job_runner` · **기준선 자리 이동**(§2 H) | 이동 | T1 · T2 |
| E | kind 이동 1 — `convert` · `fetch` · `regenerate` · `explain` · `explain_extra` | 이동 | T1 · T5 |
| F | kind 이동 2 — `answer_key` · `applied_exam` · `improve_proposal` · `improve_regression` · `split_analyze` + 역방향 지연 import 정리(§2 J) | 이동 | T1 · T5 |
| G | 이음매 제거(§2 F) · 남은 참조 이전 · **`convert_service.py` 삭제** | 삭제 | T1~T5 |
| H | 동승 정비 — FB-56ⓐ · FB-40ⓒ · FB-55ⓔ · FB-49 주석 · 단계 ⑤ 통합 | 의도된 변경 ①② | 추가만 |
| I | `routers/notes.py` → `note_service.py` + 블록 검증 통합(§2 I) | 이동 | T1 1줄 |
| J | 문서(§3 묶음 D) | 0 | 0 |

- PR-B~F 사이에는 `convert_service.py`에 **다리용 재수출**을 둘 수 있다(아직 옮기지 않은 호출자·테스트를 위해 — 주석 `stage-71 다리`). PR-G에서 0이 된다.
- **PR별 게이트**(전부 §7 표에 기록): `scripts/run-tests.ps1 -Full` 실패 0 · 테스트 수 감소 0 · stage-68 골든 diff 0 · `backend/tests`의 diff가 T1~T5뿐 · `scripts/invariant-scan.ps1` PASS(기준선 diff는 PR-D만) · CI 2잡 통과 · `frontend/**`·`prompts/**`·`alembic/**`·`models`·`schemas/**` diff 0 · `routers/**` diff = import 줄과 접두뿐(PR-I의 `notes.py`·`trash.py` 제외).

## 3. 체크리스트

실행 순서 = §2 L 표(A → J). 소유 파일 밖을 고쳐야 할 것 같으면 **고치지 말고 보고**한다. 서브에이전트 공통: 서버 구동 금지(검증은 프로세스 내 · 리스너 신설 0) · 프로세스 일괄 종료(`taskkill /IM` 류) 금지 · 파일 수정은 Edit 도구 · `frontend/dist` 접근 금지.

### 묶음 B — 백엔드(backend-dev)

소유 파일: `backend/services/convert_service.py`(끝에 삭제) · 신설 = `services/fetch_source.py`·`format_detect.py`·`llm_output.py`·`category_path.py`·`storage_paths.py`·`note_service.py`·`services/jobs/**` · `services/llm_runner.py` · `services/job_runner.py`(`job_label` 2함수 가산 · `jobs` 인자·`wake` 인자 제거 · 주석) · `services/job_recovery.py`·`backup_service.py`·`trash_service.py`·`upload_service.py`·`answer_key_service.py`·`applied_exam_service.py`·`improve_service.py`·`split_service.py`·`import_service.py`·`import_run_service.py`(import·접두 · §2 J · 단계 ⑤ 통합 대상 헬퍼) · `services/preview_store.py`(`:62` 1줄) · `services/document_service.py`(블록 검증 통합 시) · `services/fetchers/base.py`·`fetch_service.py`(주석) · `routers/convert.py`·`documents.py`·`fetch.py`·`imports.py`·`llm.py`·`split.py`(import·접두) · `routers/notes.py`·`routers/trash.py`(PR-I) · `scripts/invariant-baseline.json`(PR-D · §2 H) · 그 밖 주석에만 `convert_service`가 나오는 파일(`claude_cli_adapter`·`codex_adapter`·`doc_extract`·`job_store`·`llm_engine_service`·`web_embed_service` — 주석 포인터만). `models` · `schemas/**` · `alembic/**` · `main.py` · `database.py` · `prompts/**` 변경 0.

- [ ] B-0 착수 실측(코드 0 · 결과를 §7에): ① 전체 테스트 기준선(`scripts/run-tests.ps1 -Full` — 통과 수 기록 · `test_applied_exam`의 `claude` CLI 미탐지 의존 2건은 회귀로 세지 않는다) ② 테스트 패치 지점 전수 — §1 끝 문단(15파일 62곳)과 대조 + V-R4 이음매 33개의 `job_runner` 대응표 + §2 E의 T5 의미 차이 점검 3항(`_set_phase`·실행기 어댑터·`_ensure_worker`/`wake`) + `purge_expired`·`has_active_jobs`가 호출 시점에 전역 `JOBS`를 읽는지 ③ §2 B 이동표의 줄 범위·호출 그래프 확정(둘 이상의 kind가 부르는 함수 목록 → `_base`/`_prompting` 배정 · kind ↔ kind 호출이 남으면 보고) ④ 순환 사슬 — `llm_runner`에 `job_runner`·`settings_service`·`SessionLocal`을 더했을 때 · `llm_output`이 `llm_runner.ClaudeCliError`를 볼 때 · `jobs/__init__` 배선 · `fetchers.registry` 최상위 승격 · 형제 서비스 4쌍의 방향(§2 J) ⑤ 경로 상수의 정의 수(`SOURCES_DIR`·`SOURCES_IMAGES_DIR`·`PROMPTS_DIR`·`CONVERT_TMP_DIR`가 다른 모듈에도 정의돼 있는지)와 `conftest.py` 격리 autouse가 패치하는 상수 목록 ⑥ 예외 클래스의 모듈 경로·로거 이름을 응답·DB·테스트 단언이 쓰는 곳(Grep `__module__`·`services.convert_service`·`caplog`의 `logger=`) ⑦ `fs-mutate` 기준선 2 ↔ 실제 일치 수 ⑧ 단계 ⑤ 대상의 본문 대조(`_safe_name` 3 · `_estimate_usage` 3 · `_validate_blocks_shape` 2 · `_find_claude_executable` 정의 수) ⑨ FB-56ⓐ — 현행 누수 1회 재현(격리 디렉터리) + 중복 경로 삭제의 무해성 + 같은 순서가 다른 경로에 있는지 ⑩ FB-49 주석 대상 3곳의 현행 줄 ⑪ FB-40ⓒ — 끝 개행 id의 현행 응답(상태 코드·`reason`) ⑫ `job_label`·`set_job_run_label`이 레지스트리 밖을 만지는지 ⑬ 설계 3분할의 `convert_service` 포인터 31곳(§3 D-3 목록) 재확인 ⑭ `convert_service.py`·`llm_runner.py`·`job_runner.py`·`routers/notes.py` 줄 수.
- [ ] B-1(PR-B) 잎 5 신설 — §2 B 이동표의 해당 구간을 본문 그대로 이동 · 잎의 import가 §2 B 의존 방향을 지키는지 확인 · 외부 사용처(§1 ①②③ 행의 `파일:라인` + `trash_service.py:52` · `upload_service.py:16` · `import_service.py:321·348·1580` · `split_service.py:724`)를 새 모듈 직접 참조로 · `import_service`의 지연 import 2줄 제거. → 게이트.
- [ ] B-2(PR-C) `llm_runner` — 디스패치·폴백·엔진 실패 처리·잡 훅·프로세스 등록 이동 · 실행기 어댑터 3 제거(디스패치가 본체 `run_claude_cli`·`run_api`·`run_codex`를 직접 호출) · `API_MAX_OUTPUT_TOKENS` 이동. → 게이트 + "실행기 호출부" Grep 수치.
- [ ] B-3(PR-D) `services/jobs/` 뼈대 — `_base.py`·`_prompting.py`·`__init__.py`(배선은 아직 `convert_service`의 핸들러를 가리켜도 된다 — 다리) · `job_label`·`set_job_run_label` → `job_runner` + `import_run_service`의 지연 import 2줄 제거 · `job_recovery`의 `rebuild_job_record`·`sweep_convert_tmp` 참조 이전 · **기준선 자리 이동**(§2 H — before/after 기록). → 게이트.
- [ ] B-4(PR-E) kind 이동 1 — `convert`·`fetch`·`regenerate`·`explain`·`explain_extra`(kind당 1커밋 권장) · 라우터 `convert.py`·`documents.py`·`fetch.py`와 `split_service`·`applied_exam_service.py:301`의 참조 이전 · `fetchers.registry` 최상위 승격. → 게이트.
- [ ] B-5(PR-F) kind 이동 2 — `answer_key`·`applied_exam`·`improve_proposal`·`improve_regression`·`split_analyze` · 형제 서비스 4곳과 `routers/split.py`의 참조 이전 · 역방향 지연 import 정리(§2 J ⓚ). → 게이트 + 지연 import Grep 수치.
- [ ] B-6(PR-G) 이음매 제거(§2 F) — `backup_service`·`routers/llm.py`·`job_recovery`의 잡 제어 호출을 `job_runner` 직접 호출로 · `jobs` 인자 2·`wake` 인자 제거 · `job_runner`·그 밖 파일의 `convert_service` 주석 포인터 정정 · **`convert_service.py` 삭제** · `backend/**/*.py`에서 `convert_service` **0건** 확인. → 게이트.
- [ ] B-7(PR-H) 동승 정비 — FB-56ⓐ(§2 G) · FB-40ⓒ 1줄 · FB-55ⓔ 상수 · FB-49 주석 · 단계 ⑤ 통합(§2 K — B-0 ⑧ 판정대로). 의도된 변경 ①②와 무변 정비는 커밋을 나눈다. → 게이트.
- [ ] B-8(PR-I) `note_service.py` — §2 I · `routers/trash.py:25`의 import 이전. → 게이트.

### 묶음 F — 프론트

- 없음(`frontend/**` 변경 0 · dist 재빌드 불요).

### 묶음 V — 검증(메인 세션 · 테스트 작성은 backend-dev)

소유 파일: `backend/tests/**` — 기존 파일은 §2 E의 T1~T5만 · 신설 = `tests/test_convert_split_characterization.py`(PR-A) · `tests/test_convert_split.py`(새 동작 — PR-H) · 노트 특성 테스트가 필요하면 `tests/test_note_service_characterization.py`(PR-A).

- [ ] V-0(PR-A · 운영 코드 0줄) 특성 고정 — **B-1 이전에** 현행 코드에서 전건 통과: ⓘ 등록표(10 kind × lane × requeue — 기존 테스트가 이미 고정하면 갈음하고 그 테스트 이름을 §7에) ⓙ 이벤트 구독자 등록 순서 ⓚ `start_*`/`get_*`/`apply_*` 중 직접 테스트가 0인 함수 목록을 만들고(Grep), 각각 최소 1건(입력 → 잡 레코드 키·응답 dict 모양) ⓛ `job_label`·`set_job_run_label` ⓜ URL 다운로드 가드(SSRF·크기·리다이렉트)와 판별·출력 파싱은 기존 테스트로 갈음(파일명만 §7에) ⓝ 노트 7 엔드포인트의 검증 오류(`reason`·상태 코드)·목록·복제·삭제·복원 중 기존 테스트가 덮지 않는 것. 통과 수 N1 기록 · 덮지 못한 항목을 §7에.
- [ ] V-1(PR-B~G) PR별 게이트 기록(§2 L) — 전체 테스트 수 · 골든 diff 0 · 테스트 diff의 T 분류(파일별 T1~T5 건수)를 §7 표로. PR-A의 특성 파일은 이후 PR에서 T1~T3 접두 치환만 받는다.
- [ ] V-2(PR-H) 새 동작 테스트 — FB-56ⓐ: 판별 실패 fetch 잡 종료 뒤 격리 `convert_tmp` 파일 0 · 실패 수집이 받은 원본 = 종전과 같음(없음) · 성공 경로의 파일도 0 / FB-40ⓒ: 끝 개행 id 거부 · 정상 id 통과 / FB-55ⓔ: 골든 diff 0으로 갈음.
- [ ] V-3 Grep 판정(§5 DoD 2~6의 패턴) 수치를 §7에.
- [ ] V-4 `scripts/invariant-scan.ps1` PASS — 기준선 diff는 PR-D의 자리 이동뿐(§2 H).
- [ ] V-5 프로세스 내 스모크(메인 세션 1회 · 서버 미구동 · 리스너 신설 0): ⓘ `TestClient` 기동 → `/openapi.json`의 경로·스키마가 이 stage 전(main)과 같음(파일로 떠서 diff 0) ⓙ 가짜 핸들러 없이 가짜 엔진으로 `convert` 잡 1건 완료 → 상태 응답 모양·`convert_tmp` 0 ⓚ 빈 임시 DB에 v2.08.1 형식의 `queued` 행 1개를 넣고 기동 복구 → 재투입·실행(잡 레코드 키 무변의 실증).
- [ ] V-6 실 엔진 호출 1회(메인 세션 · 프로세스 내 · 최소 프롬프트) — 디스패치가 `llm_runner`로 간 뒤 실제 CLI 경로가 도는지(PR-C 뒤 또는 PR-G 뒤 1회 · 엔진 미탐지 환경이면 사유를 §7에 적고 생략).
- [ ] V-7 CI: PR-A~J 각각 `backend`·`frontend` 2잡 통과.

### 묶음 D — 문서(PR-J)

- [ ] D-1 이 문서 체크박스 `[x]` · §7 완료 기록(커밋·PR · B-0 실측 · 게이트 표 · N1 · 확정 이동표 · 모듈별 줄 수 · 지연 import 전후와 잔여 사유 · T 분류 집계 · 기준선 before/after · 통합한 헬퍼와 통합하지 않은 헬퍼의 차이 · 스모크 · 검토 결과).
- [ ] D-2 `v3.plan.md` — V3-07 절 `← 완료(날짜): stage-71` 1줄(실측 + DoD 해석 = "파사드 없음 · `convert_service.py` 소멸" · 지연 import 14 → N) · §2 **G2 행에 "충족"** 추기(3항 각각의 수치) · §8 **V-R4 행 종결 추기** · §6 감사 매핑 표는 무접촉.
- [ ] D-3 설계 — 계약 무변 · **내부 위치 포인터만 실측으로 정정**: `study-app.design.api.md` 본문의 `convert_service` 언급(편성 시점 줄 `:548·598·791·837·848·903·1008·1009·1059·1067·1073·1150·1213·1310·1352·1358·1759·1838·1892·1970·1976·2016·2018·2021·2022·2033`) · `study-app.design.md` `:32`(`:5`는 머리말 변경 이력이면 무접촉). 과거 stage의 경위 서술(그 시점 사실)은 고치지 않고, "현재 어디에 있다"를 말하는 포인터만 새 모듈명으로. Design 판 번호를 올리고 **머리말 회전**(현재 판 + 직전 2건 — 넘치는 줄은 `docs/04-archive/design-changelog.md` 맨 위로 원문 이동).
- [ ] D-4 마스터 계획 — 무접촉 확인(§5 F·§6.2·§14·§15에 이 stage의 추가 0 · 본문이 `convert_service` 위치를 포인터로 적은 곳이 있으면 Grep해 D-3과 같은 규칙으로만 정정하고 판 번호·머리말 회전).
- [ ] D-5 `frontend/**` · `prompts/**` · `alembic/**` · 매뉴얼 **무접촉** 확인(diff 0).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **재작성** — 옮기는 함수의 본문·시그니처·이름(밑줄 포함)·주석 변경 · 오류 문구·`error_info` 어휘 다듬기 · 판별·신뢰 게이트·폴백 로직의 "정리". 표 밖 동작 차이가 필요해지면 멈추고 보고.
- **빌더 10개의 통합·개명·시그니처 변경** · 잔류 3종(지시 줄 생성기 · fetch 구조화 꼬리 · 블록 라벨)의 파일화 · `_do_fetch` 파일 모드를 결정표에 맞추기 · `prompts/**` 변경 · stage-68 골든 재생성.
- **잡 레코드 모양 변경** — `_new_job_base` 키 추가·개명·삭제 · 내부 상태 literal `"running"` 정리(FB-57 ⓐ) · `_job_ref`의 재설계 · `jobs` 테이블·`payload_json` 키.
- **동시성·순서·보존** — 레인 배정·재투입 가능 여부 10쌍 · 워커 수 · 타임아웃·TTL · 기동 복구 규칙 · `convert_tmp/` 청소 규칙.
- **API·응답 계약** — 엔드포인트·스키마·상태 코드·문구 · 새 `kind` · 프론트 표시. `routers/**`는 import·접두 치환뿐(PR-I의 `notes.py`·`trash.py` 제외).
- **FB-49 개명**(`exam_ref` → 다른 이름 · 저장 키 호환 읽기) — V3-13 재론. **FB-40 ⓕ**(프론트) · **FB-34**(adopt 퇴역 — 핵심 stage 동승 조건) · `_HASH12_RE.match` 2곳.
- **`backup_service`의 `engine` 결합 · `jr` 픽스처 대기 조건**(FB-57 ⓑⓒ) · 다른 모듈에 따로 정의된 같은 값 경로 상수의 통합 · convert 계열과 무관한 지연 import(`llm_engine_service` ↔ 어댑터 등).
- **기존 테스트의 T1~T5 밖 수정** · 삭제·skip·xfail · `invariant-baseline.json`의 자리 이동 밖 갱신(§2 H).
- **신규 의존 0** · DDL · Alembic · settings 키 · 마스터 §14 M 행 · R 신설 · 매뉴얼 · `CLAUDE.md`(발행 시 버전 줄만) · stage-54 캡처 지시서.

## 5. DoD

**실행 검증**

1. **외부 계약 무변**: B-0 기준선 전건 + V-0 특성 N1건이 통과하고, `backend/tests`의 기존 파일 diff가 §2 E의 T1~T5뿐(검토자가 `git diff -U0`로 확인 · 단언식·기대값 변경 0) · 테스트 수 감소 0 · V-5 ⓘ `/openapi.json` diff 0 · `schemas/**`·`models`·`alembic/**`·`main.py` diff 0.
2. **G2 ① 분할**: `backend/services/convert_service.py` **부재** · `backend/**/*.py`에서 `convert_service` **0건** · 분할 산출 모듈(잎 5 · `jobs/**` · `llm_runner.py` · `note_service.py`) 중 1,000줄 초과 0(모듈별 줄 수를 §7에 · kind 파일 400줄 초과분은 사유 기재).
3. **G2 ② 호출 경로 1곳**: `backend/**`(테스트 제외)에서 `run_claude_cli(`·`run_api(`·`run_codex(` 호출이 `llm_runner.py` 안에만(정의 줄 제외) · `_dispatch_engine_call` 정의 1곳 = `llm_runner.py`.
4. **G2 ③ 지연 import 5곳 이하**: §2 J 판정 대상의 합산 ≤ 5(기준선 14 · 잔여 줄의 `파일:라인`과 쌍별 사유를 §7에).
5. **의존 방향**(Grep · §2 B): `job_runner.py`의 import = 표준 라이브러리 + `exceptions` · 잎 5에서 `services.jobs|job_runner|llm_runner`(예외 = `llm_output`의 `ClaudeCliError`) 및 형제 서비스 6종 import 0 · `llm_runner.py`에서 `services.jobs` import 0 · `jobs/*.py`(kind 10)에서 다른 kind 모듈 import 0.
6. **이음매 0**(Grep): `backend/**`에서 `V-R4` 표기 0 · `_ConvertServiceModule` 0 · `_source_bytes` 0(테스트 포함 — `preview_store.read_source_bytes`·`source_bytes=` 인자명은 무관) · `register_handler(` 호출 = 10이 `jobs/__init__.py`(또는 `_wiring.py`) 한 파일에.
7. **동승**: FB-56ⓐ V-2 통과(판별 실패 뒤 잔류 0 · 실패 수집 입력 무변) · FB-40ⓒ V-2 통과 · FB-55ⓔ `## 원본 출처` 리터럴이 운영 코드에 1곳 + 골든 diff 0 · FB-49 주석 4곳.
8. **단계 ⑤⑥**: `routers/notes.py`에 DB 질의·검증 로직 0(라우터 함수 본문 = 서비스 호출 + 응답 변환) · `routers/trash.py`가 `routers.notes`를 import하지 않는다 · 통합한 헬퍼의 정의 수와 통합하지 않은 헬퍼의 차이가 §7에 있다.
9. `scripts/run-tests.ps1 -Full` 실패 0 · `scripts/invariant-scan.ps1` PASS(기준선 diff = PR-D의 자리 이동뿐 · `fs-mutate` 합계 증가 0) · CI 2잡이 PR-A~J 전부 통과 · stage-68 골든 diff 0 · `frontend/**`·`prompts/**`·매뉴얼 diff 0.

**사용자 확인** — 없음(사용자 대면 변경 0). 발행 뒤 실사용(파일 변환 · 사이트 수집 · 해설 재생성 · 노트 저장)에서 이상이 보이면 FB 등재로 처리한다.

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.08.2(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정). 항목에 "의도된 동작 변경 3건"(§2 A)을 사용자 말로 명기.
2. `VERSION` · tag · `CLAUDE.md` 머리 버전 줄은 발행 시(release PR)에만 — "다음" 문구의 V3-07을 다음 단계로 교체.
3. `docs/01-plan/stage-index.md` 71행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **V3-P2 행 종결 이동**(§1 → §4 · 상태 `종결(stage-71 · 날짜)` — 단 PR-I를 떼어 냈으면 §1에 두고 비고 "07 잔여 = ⑥") · **FB-56 행 종결 이동**(ⓐ 완료로 전 소항목 종결) · **FB-55 행 종결 이동**(ⓔ 완료로 전 소항목 종결) · **FB-40 행**: ⓕ가 남으므로 종결하지 않고 상태 `미편성`으로 되돌리며 비고 "ⓒ 완료(stage-71 · 날짜) · ⓕ 잔여" · **FB-49 행**: 종결하지 않고 상태 `미편성`으로 되돌리며 비고 "주석 완료(stage-71 · 날짜) · 개명 = V3-13 재론" · FB-57 행은 그대로 · `scripts/backlog-scan.ps1` PASS 확인. 범위 밖 발견은 `/backlog`로 새 FB(이 문서에 구현 추가 금지).
5. 출처 추기 — 별지 §13 **FB-40·FB-49·FB-55·FB-56** 행 `← 완료(날짜): stage-71`(완료 소항목·잔여 명시) · `v3.plan.md` V3-07·G2·V-R4(D-2).
6. 설계 = 포인터 정정만(D-3 — 계약 무변) · 마스터 계획 = 무접촉 또는 포인터 정정만(D-4).
7. 매뉴얼 = **갱신 불요**(사용자 대면 변경 0).
8. 다음 = `backlog.md`에서 고른다(V3-P3 학습 루프 UX는 결정 D-V1·D-V3·D-V4 선행 — `/stage-status` 뒤 `/stage-plan`).

## 7. 완료 기록

(착수 후 추기)
