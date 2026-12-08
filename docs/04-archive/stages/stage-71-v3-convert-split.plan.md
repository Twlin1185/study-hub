# Stage 71 — V3-07 `convert_service` 분할·공용화: 잎 모듈 4 + `services/jobs/<kind>` 10 + 디스패치의 `llm_runner` 이전 · V-R4 이음매 전부 제거 · `convert_service.py` 소멸 · `routers/notes.py` 로직 → `note_service.py` + 사소 정비 동승(FB-40ⓒ · FB-49 주석 · FB-55ⓔ · FB-56ⓐ) (v2.0.x · 사소)

> 상태: **구현 완료(2026-12-09) — PR-A~I 머지(#171~#179) · **검토 통과(치명 0 · 중요 0 · 경미 4 — §7.14)** · v2.08.2 발행(2026-12-09 · tag `v2.08.2` · 사용자 상시 위임)** — 편성 2026-12-08 · 번호 71 · 선행 = V3-03(stage-67)·V3-05(stage-69) **충족** · V3-06(stage-70 · v2.08.1 발행) 뒤 · 진행 중 stage 0(stage-54 캡처는 착수 전 보류 그대로 — 무접촉) · **사용자 확정 대기 0**(§2는 위임 판정 = 권고안 확정 · 이견 시 해당 규약만 교체 — 특히 §2 B의 `convert_service.py` 소멸과 §2 H의 불변 검사 기준선 자리 이동) · **사용자 확인 항목 0**(§5).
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

- [x] B-0 착수 실측(코드 0 · 결과를 §7에): ① 전체 테스트 기준선(`scripts/run-tests.ps1 -Full` — 통과 수 기록 · `test_applied_exam`의 `claude` CLI 미탐지 의존 2건은 회귀로 세지 않는다) ② 테스트 패치 지점 전수 — §1 끝 문단(15파일 62곳)과 대조 + V-R4 이음매 33개의 `job_runner` 대응표 + §2 E의 T5 의미 차이 점검 3항(`_set_phase`·실행기 어댑터·`_ensure_worker`/`wake`) + `purge_expired`·`has_active_jobs`가 호출 시점에 전역 `JOBS`를 읽는지 ③ §2 B 이동표의 줄 범위·호출 그래프 확정(둘 이상의 kind가 부르는 함수 목록 → `_base`/`_prompting` 배정 · kind ↔ kind 호출이 남으면 보고) ④ 순환 사슬 — `llm_runner`에 `job_runner`·`settings_service`·`SessionLocal`을 더했을 때 · `llm_output`이 `llm_runner.ClaudeCliError`를 볼 때 · `jobs/__init__` 배선 · `fetchers.registry` 최상위 승격 · 형제 서비스 4쌍의 방향(§2 J) ⑤ 경로 상수의 정의 수(`SOURCES_DIR`·`SOURCES_IMAGES_DIR`·`PROMPTS_DIR`·`CONVERT_TMP_DIR`가 다른 모듈에도 정의돼 있는지)와 `conftest.py` 격리 autouse가 패치하는 상수 목록 ⑥ 예외 클래스의 모듈 경로·로거 이름을 응답·DB·테스트 단언이 쓰는 곳(Grep `__module__`·`services.convert_service`·`caplog`의 `logger=`) ⑦ `fs-mutate` 기준선 2 ↔ 실제 일치 수 ⑧ 단계 ⑤ 대상의 본문 대조(`_safe_name` 3 · `_estimate_usage` 3 · `_validate_blocks_shape` 2 · `_find_claude_executable` 정의 수) ⑨ FB-56ⓐ — 현행 누수 1회 재현(격리 디렉터리) + 중복 경로 삭제의 무해성 + 같은 순서가 다른 경로에 있는지 ⑩ FB-49 주석 대상 3곳의 현행 줄 ⑪ FB-40ⓒ — 끝 개행 id의 현행 응답(상태 코드·`reason`) ⑫ `job_label`·`set_job_run_label`이 레지스트리 밖을 만지는지 ⑬ 설계 3분할의 `convert_service` 포인터 31곳(§3 D-3 목록) 재확인 ⑭ `convert_service.py`·`llm_runner.py`·`job_runner.py`·`routers/notes.py` 줄 수.
- [x] B-1(PR-B) 잎 5 신설 — §2 B 이동표의 해당 구간을 본문 그대로 이동 · 잎의 import가 §2 B 의존 방향을 지키는지 확인 · 외부 사용처(§1 ①②③ 행의 `파일:라인` + `trash_service.py:52` · `upload_service.py:16` · `import_service.py:321·348·1580` · `split_service.py:724`)를 새 모듈 직접 참조로 · `import_service`의 지연 import 2줄 제거. → 게이트.
- [x] B-2(PR-C) `llm_runner` — 디스패치·폴백·엔진 실패 처리·잡 훅·프로세스 등록 이동 · 실행기 어댑터 3 제거(디스패치가 본체 `run_claude_cli`·`run_api`·`run_codex`를 직접 호출) · `API_MAX_OUTPUT_TOKENS` 이동. → 게이트 + "실행기 호출부" Grep 수치.
- [x] B-3(PR-D) `services/jobs/` 뼈대 — `_base.py`·`_prompting.py`·`__init__.py`(배선은 아직 `convert_service`의 핸들러를 가리켜도 된다 — 다리) · `job_label`·`set_job_run_label` → `job_runner` + `import_run_service`의 지연 import 2줄 제거 · `job_recovery`의 `rebuild_job_record`·`sweep_convert_tmp` 참조 이전 · **기준선 자리 이동**(§2 H — before/after 기록). → 게이트.
- [x] B-4(PR-E) kind 이동 1 — `convert`·`fetch`·`regenerate`·`explain`·`explain_extra`(kind당 1커밋 권장) · 라우터 `convert.py`·`documents.py`·`fetch.py`와 `split_service`·`applied_exam_service.py:301`의 참조 이전 · `fetchers.registry` 최상위 승격. → 게이트.
- [x] B-5(PR-F) kind 이동 2 — `answer_key`·`applied_exam`·`improve_proposal`·`improve_regression`·`split_analyze` · 형제 서비스 4곳과 `routers/split.py`의 참조 이전 · 역방향 지연 import 정리(§2 J ⓚ). → 게이트 + 지연 import Grep 수치.
- [x] B-6(PR-G) 이음매 제거(§2 F) — `backup_service`·`routers/llm.py`·`job_recovery`의 잡 제어 호출을 `job_runner` 직접 호출로 · `jobs` 인자 2·`wake` 인자 제거 · `job_runner`·그 밖 파일의 `convert_service` 주석 포인터 정정 · **`convert_service.py` 삭제** · `backend/**/*.py`에서 `convert_service` **0건** 확인. → 게이트.
- [x] B-7(PR-H) 동승 정비 — FB-56ⓐ(§2 G) · FB-40ⓒ 1줄 · FB-55ⓔ 상수 · FB-49 주석 · 단계 ⑤ 통합(§2 K — B-0 ⑧ 판정대로). 의도된 변경 ①②와 무변 정비는 커밋을 나눈다. → 게이트.
- [x] B-8(PR-I) `note_service.py` — §2 I · `routers/trash.py:25`의 import 이전. → 게이트.

### 묶음 F — 프론트

- 없음(`frontend/**` 변경 0 · dist 재빌드 불요).

### 묶음 V — 검증(메인 세션 · 테스트 작성은 backend-dev)

소유 파일: `backend/tests/**` — 기존 파일은 §2 E의 T1~T5만 · 신설 = `tests/test_convert_split_characterization.py`(PR-A) · `tests/test_convert_split.py`(새 동작 — PR-H) · 노트 특성 테스트가 필요하면 `tests/test_note_service_characterization.py`(PR-A).

- [x] V-0(PR-A · 운영 코드 0줄) 특성 고정 — **B-1 이전에** 현행 코드에서 전건 통과: ⓘ 등록표(10 kind × lane × requeue — 기존 테스트가 이미 고정하면 갈음하고 그 테스트 이름을 §7에) ⓙ 이벤트 구독자 등록 순서 ⓚ `start_*`/`get_*`/`apply_*` 중 직접 테스트가 0인 함수 목록을 만들고(Grep), 각각 최소 1건(입력 → 잡 레코드 키·응답 dict 모양) ⓛ `job_label`·`set_job_run_label` ⓜ URL 다운로드 가드(SSRF·크기·리다이렉트)와 판별·출력 파싱은 기존 테스트로 갈음(파일명만 §7에) ⓝ 노트 7 엔드포인트의 검증 오류(`reason`·상태 코드)·목록·복제·삭제·복원 중 기존 테스트가 덮지 않는 것. 통과 수 N1 기록 · 덮지 못한 항목을 §7에.
- [x] V-1(PR-B~G) PR별 게이트 기록(§2 L) — 전체 테스트 수 · 골든 diff 0 · 테스트 diff의 T 분류(파일별 T1~T5 건수)를 §7 표로. PR-A의 특성 파일은 이후 PR에서 T1~T3 접두 치환만 받는다.
- [x] V-2(PR-H) 새 동작 테스트 — FB-56ⓐ: 판별 실패 fetch 잡 종료 뒤 격리 `convert_tmp` 파일 0 · 실패 수집이 받은 원본 = 종전과 같음(없음) · 성공 경로의 파일도 0 / FB-40ⓒ: 끝 개행 id 거부 · 정상 id 통과 / FB-55ⓔ: 골든 diff 0으로 갈음.
- [x] V-3 Grep 판정(§5 DoD 2~6의 패턴) 수치를 §7에.
- [x] V-4 `scripts/invariant-scan.ps1` PASS — 기준선 diff는 PR-D의 자리 이동뿐(§2 H).
- [x] V-5 프로세스 내 스모크(메인 세션 1회 · 서버 미구동 · 리스너 신설 0): ⓘ `TestClient` 기동 → `/openapi.json`의 경로·스키마가 이 stage 전(main)과 같음(파일로 떠서 diff 0) ⓙ 가짜 핸들러 없이 가짜 엔진으로 `convert` 잡 1건 완료 → 상태 응답 모양·`convert_tmp` 0 ⓚ 빈 임시 DB에 v2.08.1 형식의 `queued` 행 1개를 넣고 기동 복구 → 재투입·실행(잡 레코드 키 무변의 실증).
- [x] V-6 실 엔진 호출 1회(메인 세션 · 프로세스 내 · 최소 프롬프트) — 디스패치가 `llm_runner`로 간 뒤 실제 CLI 경로가 도는지(PR-C 뒤 또는 PR-G 뒤 1회 · 엔진 미탐지 환경이면 사유를 §7에 적고 생략).
- [x] V-7 CI: PR-A~J 각각 `backend`·`frontend` 2잡 통과.

### 묶음 D — 문서(PR-J)

- [x] D-1 이 문서 체크박스 `[x]` · §7 완료 기록(커밋·PR · B-0 실측 · 게이트 표 · N1 · 확정 이동표 · 모듈별 줄 수 · 지연 import 전후와 잔여 사유 · T 분류 집계 · 기준선 before/after · 통합한 헬퍼와 통합하지 않은 헬퍼의 차이 · 스모크 · 검토 결과).
- [x] D-2 `v3.plan.md` — V3-07 절 `← 완료(날짜): stage-71` 1줄(실측 + DoD 해석 = "파사드 없음 · `convert_service.py` 소멸" · 지연 import 14 → N) · §2 **G2 행에 "충족"** 추기(3항 각각의 수치) · §8 **V-R4 행 종결 추기** · §6 감사 매핑 표는 무접촉.
- [x] D-3 설계 — 계약 무변 · **내부 위치 포인터만 실측으로 정정**: `study-app.design.api.md` 본문의 `convert_service` 언급(편성 시점 줄 `:548·598·791·837·848·903·1008·1009·1059·1067·1073·1150·1213·1310·1352·1358·1759·1838·1892·1970·1976·2016·2018·2021·2022·2033`) · `study-app.design.md` `:32`(`:5`는 머리말 변경 이력이면 무접촉). 과거 stage의 경위 서술(그 시점 사실)은 고치지 않고, "현재 어디에 있다"를 말하는 포인터만 새 모듈명으로. Design 판 번호를 올리고 **머리말 회전**(현재 판 + 직전 2건 — 넘치는 줄은 `docs/04-archive/design-changelog.md` 맨 위로 원문 이동).
- [x] D-4 마스터 계획 — 무접촉 확인(§5 F·§6.2·§14·§15에 이 stage의 추가 0 · 본문이 `convert_service` 위치를 포인터로 적은 곳이 있으면 Grep해 D-3과 같은 규칙으로만 정정하고 판 번호·머리말 회전).
- [x] D-5 `frontend/**` · `prompts/**` · `alembic/**` · 매뉴얼 **무접촉** 확인(diff 0).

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

### 7.1 B-0 착수 실측 (2026-12-09)

> 실측 기준 = 브랜치 `stage-71a-characterization`(main `564d730` 분기 · 코드 0 수정). 서버·리스너 신설 0(프로세스 내 스크립트·pytest만). 수치가 지시서 §1/§2와 같으면 "일치"로만 적는다. **★ = 판정 필요**(고치지 않고 보고한 것).

**① 기준선** — `scripts/run-tests.ps1 -Full` = **1509 passed · 0 failed**(31.5s · `test_applied_exam`의 claude CLI 의존 2건도 이 환경에서는 통과).

**② 테스트 패치 지점 · V-R4 이음매**
- 15파일 62곳 **일치**(Grep `setattr\((cs|convert_service),` 리터럴 49 + `cs._CURRENT_JOB_ID =` 13 — 변수명 루프 4곳(`test_job_lanes.py:110` · `test_job_persistence_characterization.py:389` · `test_job_recovery.py:183` · `test_job_runner_characterization.py:102`)은 별도). 분류 차이: `_do_*` 바꿔 끼우기는 **15**건이고 §1의 "16"은 `_ensure_worker` 1건(`test_explanation_extra.py:64`)을 포함한 값 — 합계 62 불변. 그 밖 = `_JOBS` 6 · `_set_phase` 5(`test_explanation_extra.py:205·222·236·247` + `test_llm_dispatch.py:126`) · 실행기 어댑터 5(`test_llm_dispatch.py:123~125` · `test_doc_format_detect.py:721` · `test_job_center.py:726`) · `SessionLocal` 3(`test_engine_controls.py:343·372` → `_handle_engine_failure` = `llm_runner.SessionLocal` · `test_explanation_extra.py:188` → `jobs/explain_extra.SessionLocal`) · `_handle_engine_failure` 2 · `_parse_json_payload` 2 · 경로·한도 4(`test_doc_format_detect.py:650` · `test_improve.py:575` → `storage_paths.CONVERT_TMP_DIR` · `test_trash.py:88` → `storage_paths.SOURCES_IMAGES_DIR` · `test_security_guards.py:224` → `fetch_source.MAX_DOWNLOAD_BYTES`) · 그 밖 6.
- 참조 규모 **일치**: `convert_service` 문자열 391줄/51파일(테스트 263줄/25파일) · `cs.` 별칭 13파일.
- **V-R4 이음매 33 ↔ `job_runner` 정본**(테스트 사용 줄 수 = `cs.|convert_service.` 접두 · 0 = 테스트 미사용 · 삭제만):

| # | `convert_service` 이음매 | `job_runner` 정본 | 테스트 사용 | # | `convert_service` 이음매 | `job_runner` 정본 | 테스트 사용 |
|---|---|---|---|---|---|---|---|
| 1 | `_JOBS` | `JOBS` | 116 | 18 | `has_active_jobs()` | `has_active_jobs()` | 8 |
| 2 | `_JOBS_LOCK` | `JOBS_LOCK` | 108 | 19 | `cancel_job` | `cancel` | 40 |
| 3 | `_QUEUE` | `QUEUE` | 9 | 20 | `dismiss_job` | `dismiss` | 15 |
| 4 | `_QUEUE_RESUME_EVENT` | `QUEUE_RESUME_EVENT` | 0 | 21 | `pause_queue` | `pause` | 32 |
| 5 | `_ETA_SAMPLES` | `ETA_SAMPLES` | 13 | 22 | `resume_queue` | `resume` | 36 |
| 6 | `_ETA_LOCK` | `ETA_LOCK` | 0 | 23 | `is_queue_paused` | `is_paused` | 7 |
| 7 | `_ETA_MAX_SAMPLES` | `ETA_MAX_SAMPLES` | 0 | 24 | `_job_list_status` | `job_list_status` | 0 |
| 8 | `_TERMINAL_JOB_STATES` | `TERMINAL_JOB_STATES` | 0 | 25 | `_job_ref` | `job_ref` | 1 |
| 9 | `JOB_TTL` | `JOB_TTL` | 0 | 26 | `_job_list_item` | `job_list_item` | 4 |
| 10 | `_JobCancelled` | `JobCancelled` | 6 | 27 | `list_jobs_overview` | `list_overview` | 41 |
| 11 | `_set_phase` | `set_phase` | 3(+패치 5) | 28 | `_raise_if_cancelled` | `raise_if_cancelled` | 0 |
| 12 | `_touch_activity` | `touch_activity` | 0 | 29 | `_terminate_process_tree` | `terminate_process_tree` | 1 |
| 13 | `_record_eta_sample` | `record_eta_sample` | 0 | 30 | `_register_job_proc` | `register_job_proc` | 0 |
| 14 | `_estimate_eta_ms` | `estimate_eta_ms` | 0 | 31 | `_ensure_worker` | `ensure_worker` | 19(+패치 1) |
| 15 | `_progress_snapshot` | `progress_snapshot` | 0 | 32 | `_worker_loop` | `worker_loop`(lane 기본 `bulk` = 어댑터와 같음) | 0 |
| 16 | `_purge_expired_jobs()` | `purge_expired()` | 7 | 33 | `_process_job` / `_run_hook_snapshot` | `process_job` / `run_hook_snapshot` | 2 / 1 |
| 17 | `_CURRENT_JOB_ID`(속성 위임 · 34번째) | `current_job_id()` / `set_current_job_id(v)` | 14(대입 13 + 읽기 1) | | | | |

  (stage-69 §7 "PR-B" 항 목록 = 재수출 10 + 어댑터 23(`_process_job`·`_run_hook_snapshot` 각각 1개로 셈) 일치. **목록 밖 이음매 1건 추가 발견** = `_claude_cli_args = claude_cli_adapter.stream_args`(`convert_service.py:566` · 같은 객체 재수출 · 사용 = `test_security_guards.py:291·302`) — §2 B 이동표에 없음 → 삭제 + T1(`claude_cli_adapter.stream_args`)로 처리 제안. 또 §2 B 이동표는 `_register_job_proc`(`:1364`)을 `llm_runner` 이동으로 적었으나 V-R4 어댑터 23개 중 하나(`job_runner.register_job_proc`로 위임)라 **이동이 아니라 삭제**(`llm_runner._job_run_hooks`가 `job_runner.register_job_proc`을 직접 부른다).)
- **`purge_expired`·`has_active_jobs`의 `JOBS` 읽기 시점**: `job_runner.py:504~533` — 기본 인자는 `None`이고 본문에서 `if jobs is None: jobs = JOBS`(**호출 시점 모듈 전역**) → 기본 인자에 묶임 없음. `monkeypatch.setattr(job_runner, "JOBS", …)`로 옮겨도 동작하고 `jobs` 인자 이음매 제거 가능(보고 조건 해당 없음). 차이 = 패치가 이 두 함수만이 아니라 `job_runner` 전 함수에 보인다(더 일관됨 · 단언 영향은 `test_integrity_guards.py:43·49·51·178`·`test_job_runner_characterization.py:833·856`의 본문상 없음 — 같은 dict만 읽는다).
- **T5 의미 차이 점검 3항**
  1. `_set_phase`(5곳): `job_runner.set_phase`를 패치해도 `job_runner` **내부** 호출자는 없다(Grep — 정의 `:396`뿐) → 가로채는 호출자 증가 0. `test_llm_dispatch`의 `rig.phases` 단언은 핸들러·디스패치 호출만 받으므로 동일. **안전.**
  2. `_ensure_worker`(1곳 패치 · `test_explanation_extra.py:64`): `submit`이 `(wake or ensure_worker)()`로 호출 시점 전역을 읽으므로(`job_runner.py:309`) `job_runner.ensure_worker` 패치 = 같은 효과. **그러나 §2 F의 `submit(…, wake=…)` 인자 제거는 불가 ★** — 테스트가 `wake=`로 직접 인자를 넘긴다: `test_job_lanes.py:96·101·145~148·158·331·357` · `test_job_recovery.py:780`(`wake=noop`/`lambda: None`/`wake or cs._ensure_worker`) 외 `wake=cs._ensure_worker` 11곳(`test_job_recovery`·`test_job_persistence_characterization`·`test_job_store`; 이 11곳은 T2로 `job_runner.ensure_worker` 치환 가능). `wake=noop` 계열은 T1~T5 어느 것으로도 못 옮긴다 → 지시서 §2 F 문구("아니면 인자를 남기고 보고")대로 **`submit`·`requeue_existing`의 `wake` 인자는 남긴다**(제안).
  3. 실행기 어댑터(5곳) **단언이 깨지는 지점 ★**: `test_llm_dispatch.py:77·84·91`의 가짜 실행기는 어댑터 시그니처 `(prompt, *, timeout_seconds, job_id, model=None)` · `(…, file_blocks, …, job_id, model)`이고 기록값 `"job_id"`를 `:354·386·490`에서 단언한다. `test_job_center.py:721`(`_fake_llm(…, job_id, …)` 안에서 `cs.cancel_job(job_id)` 호출) · `test_doc_format_detect.py:714`(`file_blocks`·`job_id` 시그니처)도 같다. 어댑터가 소멸하고 `llm_runner.run_*`(인자 = `hooks=`, `job_id` 없음)를 패치하면 가짜가 TypeError(필수 kw `job_id` 누락)이거나 `job_id` 단언 불성립 → **T5(이름 치환)만으로 불가**. 지시서가 허용한 판정 선택지 = "핸들러 쪽 진입점을 정식 함수로 둔다": 어댑터 3개(`_run_claude_cli_streaming`·`_run_codex_streaming`·`_run_api_streaming` — 시그니처 `job_id` 포함)를 `llm_runner`(또는 `jobs/_base`)의 **정식 공개 함수 3개**로 승격해 디스패치가 그것을 부르고 테스트는 그 이름을 패치(T5) — §2 B의 "어댑터 3개는 소멸"·§2 F의 "실행기 어댑터 3 제거"와 충돌하므로 **메인 판정 필요**. (`_do_*` 바꿔 끼우기는 영향 없음 — `jobs/__init__` 늦은 결합 람다가 kind 모듈 속성을 호출 시점에 조회.)
  4. (T5 추가 발견 ★) 변수명 루프 4곳 — `for name in KIND_HANDLERS.values(): monkeypatch.setattr(cs, name, handler)`(`test_job_lanes.py:109~110` · `test_job_recovery.py:182~183` · `test_job_persistence_characterization.py:389` · `test_job_runner_characterization.py:102`): `_do_*` 10개가 10개 모듈로 흩어지면 대상 모듈이 이름마다 달라 **단일 `setattr(모듈, name, …)`로 치환 불가** — 이름→모듈 매핑 한 줄(예: 테스트 상단 dict)이 필요한데 T1~T5 정의 밖. 판정 선택지: (a) T5를 "이름→kind 모듈 매핑 도입"까지 확장 (b) `jobs/__init__`가 `_do_*` 10개를 같은 이름으로 재수출(§2 B 파사드 금지와 충돌 — 비권장).

**③ §2 B 이동표 줄 범위 · 호출 그래프**(AST로 `convert_service.py` 최상위 142 심볼의 참조를 목적지별로 집계 — 스크립트는 스크래치패드 · 저장소 무변)
- **줄 범위 전부 일치**(§1 표의 `:123~258` `:275~560` `:663~760` `:894~1075` `:1590~1654` `:1414~1514` `:1668~1878` `:2095~2331` `:2332~2501` `:2510~2702` `:2703~2887` `:2888~3033` `:3036~3128` `:3131~3356` `:3357~3430` · 핸들러 10 · 등록 `:1289~1305`). 이동표에 **빠진 3곳**: ⓐ `_safe_name`(`:762~764`) ⓑ `_claude_cli_args`(`:566`) ⓒ `_run_hook_snapshot` 어댑터(`:1097`)는 삭제 구간(`:1076~1102`)에 이미 포함. 미배정 2건(ⓐⓑ)은 아래 ★.
- **kind ↔ kind 호출 = 0**(전수). 둘 이상의 kind가 (전이적으로) 쓰는 모듈 내부 심볼은 전부 이동표가 이미 `_base`/`_prompting`/잎으로 배정한 것뿐이다 — 새로 `_base`/`_prompting`으로 옮길 kind 소속 함수 **0**. 배정 확인: `_base` = `_write_tmp_file`(answer_key·convert·fetch·improve_regression) · `_read_job_source`(answer_key·convert·fetch) · `_ensure_cli_recoded_tmp`(answer_key·convert) · `_run_text_prompt`(explain·explain_extra) · `_resolve_engine_and_model`·`_new_job_base`(9~10 kind) · `DEFAULT_TIMEOUT_SECONDS`(10 kind) · `_classify_job_failure`·`_cleanup_job_tmp`·`rebuild_job_record`·`sweep_convert_tmp` · `_prompting` = `_assemble_source_prompt`·`_source_attach_mode`·`_api_text_block`·convert 빌더 3 + 임베디드 2·`_IMAGE_MEDIA_TYPES`·`_api_content_blocks_for_file`(answer_key·convert·fetch·improve_regression) · `_category_directive_lines`(convert·fetch) · `_explanation_spec_lines`(explain·regenerate).
- 의존 방향 위반 후보(목적지 간 간선 집계):
  - ★ **`format_detect` → `import_service`**: `_unsupported_error` `:429` · `_doc_parse_failed` `:442` · `_too_large_error` `:457`이 `import_service.save_source_file(...)`을 호출(원본 보존 — 불변 규칙 4와 무관한 쓰기 1회). §2 B "잎 5 = 형제 서비스(`import_service` …) import 0"에 위배. 순환은 **없음**(`import_service` 최상위 import = `doc_identity`·`embed_service`·`import_run_service`·`preview_store`·`settings_service`·`source_match`·`tag_rule_service` · 이 중 `format_detect`를 import하는 것 0 · `import_service`의 `convert_service` 지연 import 2줄은 `category_path` 최상위로 바뀐다). 선택지: (a) 잎 규칙에 "`format_detect` → `import_service` 허용(순환 0 확인)" 예외 추가 (b) 모듈 안 지연 import(지연 수 +1 → 예상 5 — G2 상한) (c) 호출을 호출자에게 넘기는 재작성(§4 금지). **판정 필요.**
  - ★ **`fetch_source`(잎) → `_safe_name`**: `_filename_from_url`(`:160`)이 `_safe_name`(미배정)을 쓴다. `_safe_name`의 사용자 = `fetch_source`·`_base._write_tmp_file`·convert(`:1979`)·answer_key(`:2458`)·improve_regression. 잎이 잎에서만 import하려면 **잎(예: `storage_paths` 또는 `fetch_source`)에 둬야** 한다 — 단계 ⑤ 통합(3곳 본문 동치 · §7.1 ⑧)과 한 번에. **배정 판정 필요**(권고: `storage_paths.py` — 경로·파일명 정화 공용 잎).
  - **`llm_output` → `llm_runner`**: `_looks_truncated`(`:695`)의 `API_MAX_OUTPUT_TOKENS` 참조 1건(예외 클래스 `ClaudeCliError`는 `llm_output` 안에서 쓰이지 않는다 — `_classify_job_failure`(`_base`)만 쓴다). `llm_runner`는 `llm_output`·`format_detect`를 import하지 않으므로 순환 0. DoD 5의 예외 문구("`llm_output`의 `ClaudeCliError`")를 "`llm_output`의 `llm_runner` import(`API_MAX_OUTPUT_TOKENS`)"로 바꿔 읽어야 한다(또는 상수를 잎에 두는 대안 — 이동표 `:86` 변경). 판정 경미.
  - `llm_runner` → `{job_runner · settings_service · database.SessionLocal · llm_engine_service}`만(잎·`llm_output` 의존 0) · `_base` → `{llm_output · format_detect · llm_runner(ClaudeCliError) · storage_paths · job_runner · llm_engine_service · codex_adapter · fetchers.base}` · `_prompting` → `{fetch_service · prompt_store · llm_engine_service · codex_adapter · fetchers.base · 잎}`(§2 B가 `_prompting`에 허용한 목록 밖의 일반 서비스 3 — 형제 6종엔 없음) · `_prompting` ↔ `_base` 간선 0.
- 지연 import 14 기준선 **일치**(`convert_service.py` 4 + `applied_exam_service.py` 2 + `import_run_service.py` 2 + `import_service.py` 2 + `improve_service.py` 4).

**④ 순환 사슬**(정적 분석 — 구현 전 import 그래프)
| 사슬 | 결론 |
|---|---|
| `llm_runner` + `job_runner` + `settings_service` + `SessionLocal` | 순환 **없음** — `llm_runner`를 import하는 모듈은 현재 `convert_service`뿐 · `job_runner`(표준 라이브러리 + `exceptions`)·`settings_service`(`models`·`exceptions`)·`database`는 서비스를 import하지 않는다 |
| `llm_output` ← `llm_runner` | 순환 없음(위 ③). `ClaudeCliError`는 `llm_output`이 아니라 `_base._classify_job_failure`가 필요로 함 |
| `jobs/__init__` 배선 | 순환 **없음** — `services.jobs.<x>` 임포트는 항상 `__init__`(10 kind 임포트)을 먼저 실행하나, kind가 최상위로 import하는 서비스(`import_service`·`improve_service`·`document_service`·`applied_exam_service`·`fetch_service`·`prompt_store`·`preview_store`·`source_match`·`tag_rule_service`) 중 **`services.jobs.*`를 최상위로 import하는 것은 0**이어야 한다(그 조건이 §2 J의 "서비스 쪽 지연 · kind 쪽 최상위" 기본 방향의 근거). `_wiring.py` 하향 불필요(필요 시 보고) |
| `fetchers.registry` 최상위 승격 | 안전 — `registry`의 최상위 import = `net_safety`·`fetchers.base`(+ 표준 라이브러리) · `fetch_service.py:23`이 이미 최상위로 import |
| 형제 서비스 4쌍 방향 | **현행 방향 유지**(kind 최상위 · 서비스 지연) 권고. 지연 사이트: `applied_exam_service` 2(`:237·268`) → 접근 지점 1 · `improve_service` 4(`:867·890·965·988`; proposal 2 + regression 2) → 접근 지점 2 · `split_analyze`(kind) → `split_service` 2(`:3360·3385`) → 접근 지점 1 ⇒ 합 **4**(+ ★ `format_detect` (b)안 시 5). 반대 방향(서비스 최상위 · kind 지연)은 kind 안 사용 함수가 applied_exam 1 · proposal 1 · regression 2~3 · split 2로 사이트는 더 적거나 같지만(합 ≈ 6~7 > 5) `__init__` 선행 실행 때문에 서비스가 최상위로 `services.jobs.<kind>`를 import하면 부분 초기화 모듈을 거쳐 취약해진다 |

**⑤ 경로 상수** — 정의 수: `SOURCES_DIR` **4**(`convert_service.py:1515` · `backup_service.py:25` · `import_service.py:65` · `preview_store.py:30`) · `SOURCES_IMAGES_DIR` 1(`convert_service.py:1516` — `upload_service.py:16`이 이름을 **복사**해 쓴다(별도 속성 · conftest가 둘 다 패치) · `trash_service.py:52`는 `convert_service.SOURCES_IMAGES_DIR`를 호출 시점에 읽음 → 새 자리 `storage_paths`) · `PROMPTS_DIR` **3**(`convert_service.py:74` · `improve_service.py:51` · `prompt_store.py:17`) · `CONVERT_PROMPT_PATH` 2(`convert_service.py:75` · `improve_service.py:52`) · `CONVERT_TMP_DIR` 1(`convert_service.py:76`). §2 H·K의 "다른 모듈의 같은 값 상수와 합치지 않는다"에 따라 `storage_paths`는 이 파일이 가진 5개(`PROMPTS_DIR`·`CONVERT_PROMPT_PATH`·`CONVERT_TMP_DIR`·`SOURCES_DIR`·`SOURCES_IMAGES_DIR`)만. **`conftest.py:173~202` `_isolate_runtime_dirs`(autouse) 격리 대상 8개**: `convert_service.CONVERT_TMP_DIR` · `improve_service.CASES_DIR`·`PROPOSALS_DIR` · `backup_service.BACKUPS_DIR` · `preview_store.AUTO_DIR` · `split_service.SPLIT_DIR` · `convert_service.SOURCES_IMAGES_DIR` · `upload_service.SOURCES_IMAGES_DIR` → 이전 대상 2개(`convert_service` 2 → `storage_paths` 2, 수 유지). `SOURCES_DIR`·`PROMPTS_DIR`(convert 쪽)은 격리 대상이 아니다(현행 그대로).

**⑥ 로거·`__module__`** — `__module__` 사용 0 · 예외 클래스 모듈 경로·`type(exc).__name__`을 응답·DB에 싣는 곳 0(`__name__` 사용은 `claude_cli_adapter.py:187`·`codex_adapter.py:236`의 로그 문구뿐). `services.convert_service` 문자열 = `caplog.at_level(..., logger="services.convert_service")` **4곳**(`test_job_runner.py:321·639` · `test_job_runner_characterization.py:354·391`) + 주석 2. 이들은 `_cleanup_job_tmp`(WARNING)·`_classify_job_failure`(ERROR) 로그를 본다 — 둘 다 `jobs/_base`로 가므로 새 로거 `services.jobs._base`. `at_level(logger=…)`는 핸들러 레벨도 올리고 레코드는 루트로 전파되므로 **문자열을 안 고쳐도 통과**(고치면 T1 문자열 치환). 로그 문구로 이름을 단언하는 곳 0. 이동 대상 `_LOGGER` 사용 4곳: `:736`(`_raise_invalid_output` → `llm_output`) · `:1125`·`:1193`(`_base`) · `:2224`(`regenerate`).

**⑦ `fs-mutate`** — 기준선 `convert_service.py` = **2** ↔ 실제 일치 **1**(`:1191` `target.unlink(missing_ok=True)`; `Select-String -AllMatches` 기준) — §2 H 기재 일치. 전체 `invariant-scan` = 15 hit / 9 파일 · PASS. 이동 후 `jobs/_base.py` 새 항목은 **1**(1 예상 일치).

**⑧ 단계 ⑤ 본문 대조**
- `_safe_name` **3곳 = 동작 동치**(`convert_service.py:762` · `improve_service.py:202` 본문 동일 · `import_service.py:120`은 같은 연산을 2문장으로 나눠 쓰고 docstring만 다름 — `Path(name).name` → `\\`·`/`→`_` → `strip()` → `or "source"`) → 통합 가능(배치 = ③ ★). (`preview_store._safe_component`는 다른 함수 — 대상 아님.)
- `_estimate_usage` **3곳 + 1**: `answer_key_service.py:98`(`extract_available·extracted_chars·byte_size` 3인자 — 추출 불가 시 `byte_size // 6` · `assumed=True`) · `applied_exam_service.py:155`(`total_chars` 1인자 — `assumed=False` 고정) · `improve_service.py:812`(`total_chars, *, assumed=False`) · `fetch_service.estimate_usage`(문항 수 기반 — 대상 아님). **공통 산식 = `{"approx_input_tokens": max(int(chars / 1.5), 1), "assumed": …}`** — applied_exam·improve는 완전 동치(improve는 `assumed` 인자), answer_key는 추출 가능 분기만 같고 불가 분기(`byte_size // 6`)가 다름 → "공통 산식만 1곳"(= `max(int(chars/1.5), 1)` 1줄)으로 뽑으면 이득이 거의 없다(3줄 함수 3개) — **통합 효과 대비 시그니처 3종 유지 비용**을 고려해 H 단계에서 "통합 안 함 · 차이 기재"도 선택지(판정 경미).
- `_validate_blocks_shape` **2곳 = 검증 로직 동치 · 오류 표면이 다름 → 통합 금지(§2 I 규칙)**: `routers/notes.py:44`는 `_err(reason, message)` + 메시지 "노트 내용을 저장할 수 없습니다(형식 오류) — …", `document_service.py:74`는 `_blocks_invalid_error()` + 메시지 "문서 내용을 저장할 수 없습니다(형식 오류) — …"(둘 다 `reason="blocks_invalid"` · 422). 메시지의 "노트"/"문서"가 다르다 → 합치면 한쪽 문구가 바뀐다. 함수 **정의 수는 2 유지**, 차이를 §7에 기재.
- `_find_claude_executable` 정의 **1곳**(`llm_engine_service.py:234` · 호출 `:243·281`) — 일치.

**⑨ FB-56 ⓐ**
- **현행 누수 재현**(스크래치 스크립트 · 임시 디렉터리 · 저장소 무변 — `git status` 깨끗): 가짜 어댑터가 `FetchedFile("x.bin", 쓰레기 바이트)`를 반환하는 `_do_fetch` → `UnsupportedFormatError` 발생 후 `convert_tmp`(임시)에 `ftc_leak001_x.bin` **1개 잔류** · `job["_tmp_path"] = None` · `_extra_tmp_paths = []` · `job_runner._job_tmp_paths(job) = []`(정리 대상에 안 잡힘) — 지시서 §1 FB-56 행 서술 일치.
- **중복 경로 삭제 무해**: `_cleanup_job_tmp([p, p])` → 실패 `[]` · 파일 부재(`unlink(missing_ok=True)`) 확인. 삭제 실패(OSError) 시 `release_tmp`·`release_paths`·`_retry_pending_tmp`의 `_PENDING_TMP.extend(p for p in failed if p not in _PENDING_TMP)`가 제너레이터 평가 중 목록을 갱신해 **중복이 쌓이지 않는다**(`job_runner.py:117·133·149`). → `_tmp_path` 기록 때 `_extra_tmp_paths`에서 빼는 1줄 **불필요**.
- **같은 꼴(임시 파일 쓰기 → 예외 가능 호출 → 경로 기록) 다른 경로**: `_do_convert` URL 경로(`:1420` 쓰기 → `:1421~1424` 락 안 대입 — 사이에 예외 가능 호출 0) · `_ensure_cli_recoded_tmp`(`:1407~1409` 쓰기 직후 기록) · `_regression_run_case`(`:3195~3197` 쓰기 직후 기록) · `start_convert_job`(`:1980`)·`start_answer_key_job`(`:2459`)은 쓰기 직후 `_new_job_base`(순수 dict)→`submit`(영속 실패는 `_store_call`이 삼킴) → 해당 꼴 **없음**. `_save_fetch_images`(`:1689`)는 `sources/images/` 쓰기(임시 아님). → **같은 누수 꼴은 `_do_fetch` 파일 모드 1곳뿐**(보고 조건 해당 없음).

**⑩ FB-49 주석 대상(현행 줄)**: `fetchers/base.py:30`(`ExamEntry.exam_ref`) 일치 · `fetch_service.py:228`(`"exam_ref": entry.exam_ref`) 일치 · `import_run_service.py` — 등재 시점 `:818`은 **어긋남** → 현행 `:883`(`fetch_request` 허용 키 튜플) · `:1238`(`fetch_summary(exam_ref: str, …)` 인자 — 의미 정의 자리 후보) · `:1249`(저장 dict) · 그리고 `convert_service.py:1724`(`job["_exam_ref"]` 사용)·`:1864`(`"_exam_ref": exam_ref` 기록) · `fetchers/base.py:191`(`fetch_exam(…, exam_ref, …)` 인자). 주석 위치 판정 = H 단계 구현자(권고: `base.py:30` · `fetch_service.py:228` · `import_run_service.py:1238` · `jobs/fetch.py`의 `_exam_ref` 사용처 — 지시서 "4곳"과 개수 일치).

**⑪ FB-40 ⓒ 현행 응답**: `is_valid_preview_id("pvabc123\n")` = **True**(버그 확인) · `find("pvabc123\n")` = None(glob가 `pvabc123\n__*.json`을 못 찾음) · `save("pvnl\n", …)` = None(Windows가 파일명 개행을 거부 → OSError → **경고 로그 + 트레이스백** 후 None 반환) · HTTP `GET /api/import/preview/pvabc123%0A` = **404 `NOT_FOUND`**, 메시지 "미리보기를 찾을 수 없습니다…" · `detail.preview_id = "pvabc123\n"`(없는 id `nope`·`nope%0A`와 같은 코드·문구) — `fullmatch` 적용 후 **HTTP 응답 무변**, 차이 = `is_valid_preview_id` 반환값 + `save` 경로의 경고 로그 소멸(의도된 변경 ②의 관측 지점은 이 두 가지로 적는 것이 정확 — 지시서 표 ②의 "그런 id의 요청이 '없는 id'와 같은 경로"는 **현행에서도 이미 같음**).

**⑫ `job_label`·`set_job_run_label`** — 각각 `_JOBS_LOCK` 아래 `_JOBS`(레지스트리)만 읽고(`_label`)·쓴다(`_run_label`)(`convert_service.py:2051~2067`). 레지스트리 밖 접근 0 → `job_runner` 이전 가능(표준 라이브러리 규칙 유지).

**⑬ 설계 포인터** — `study-app.design.api.md` 26줄(`:548·598·791·837·848·903·1008·1009·1059·1067·1073·1150·1213·1310·1352·1358·1759·1838·1892·1970·1976·2016·2018·2021·2022·2033` — 지시서 목록과 **일치** · 한 줄에 2~3회 나오는 `:1067`×3·`:1150`×2 포함 29회) + `study-app.design.md` `:5·:32`(2회) = **31곳 일치** · `.screens.md` 0.

**⑭ 줄 수**: `convert_service.py` **3430** · `llm_runner.py` **280** · `job_runner.py` **1086** · `routers/notes.py` **276** — 메인 실측과 **일치**.

**지시서 §1/§2 대비 어긋남 요약**: (a) `_do_*` 16 → 실제 15 + `_ensure_worker` 1 · (b) `import_run_service.py:818` → 현행 `:883`·`:1238` · (c) 이동표에 `_safe_name`·`_claude_cli_args` 누락 · `_register_job_proc`은 이동이 아니라 삭제 · (d) §2 B 잎 규칙 위배 후보 3(`format_detect`→`import_service` · `fetch_source`→`_safe_name` · `llm_output`→`llm_runner`) · (e) T5 불가 2(실행기 어댑터 시그니처 `job_id` · 변수명 루프 4곳) + `wake` 인자 제거 불가 · (f) FB-40 ⓒ 의도된 변경 ②의 관측 지점(현행도 404 동일).

### 7.2 PR-A 특성 고정 (2026-12-09 · 운영 코드 0줄 · 기존 테스트 파일 수정 0)

- 신설 2파일: `backend/tests/test_convert_split_characterization.py`(**117건**) · `backend/tests/test_note_service_characterization.py`(**40건**). **N1 = 157** — `-Full` **1666 passed · 0 failed**(기준선 1509 + 157 · 3회 연속 동일) · `scripts/invariant-scan.ps1` **PASS**(기준선 diff 0). 신설 파일만 `-Path` 117 / 40 통과. 서버·리스너 신설 0(새 인터프리터 서브프로세스 1건은 import만 하고 즉시 종료 · TestClient만 사용).
- **작성 규약**: `convert_service` 참조는 `test_convert_split_characterization.py` 상단 **별칭 블록 한 곳**(`fetch_source = format_detect = llm_output = category_path = storage_paths = _cs` · `jobs_base` · `labels` · kind별 `*_job` · `_ENTRY_MODULE`)뿐 — PR-B~G는 이 블록의 별칭과 진입 모듈 문자열만 새 정의 모듈로 바꾼다(T1~T3). 단언은 `job_runner` 정본 이름과 공개 동작에만(V-R4 이음매 이름 0 — `job_runner.JOBS`·`reset_registry`·`kind_lane` 등). 레인 큐는 `test_job_lanes.py` 관례대로 새 `queue.Queue`로 갈아 끼우고 `ensure_worker`를 무력화(워커 스레드 0 — 처음 시도한 "큐 일시정지 + `QUEUE.queue` 검사"는 풀 스위트에서 이미 떠 있는 워커가 id를 집어 가 불안정 → 큐 교체로 수정).
- **ⓘ~ⓝ 매핑**

| 항목 | 처리 | 근거(테스트) |
|---|---|---|
| ⓘ 등록표 10 kind × lane × requeue | **신규 + 갈음** | 신규 `test_registration_table_covers_exactly_the_ten_kinds` · `test_registration_lane_and_requeue_per_kind[10]` · `test_failure_classifier_and_cleanup_are_injected_into_job_runner`(주입 2종 유지). 갈음(동작 면) = `test_job_lanes.py::test_lane_table_matches_design_and_queue_reexport_is_the_bulk_queue` · `test_job_recovery.py::test_requeue_table_queued_rows` · `test_requeue_table_running_rows_are_always_interrupted` |
| ⓙ 구독자 등록 순서 | **신규** | `test_event_subscribers_register_improve_collect_before_import_run_hook` — 새 인터프리터에서 `_ENTRY_MODULE`만 import해 `job_runner._SUBSCRIBERS`의 `improve_service._on_job_event` < `import_run_service._on_job_event` 확인(현행 `["…improve_service._on_job_event", "…import_run_service._on_job_event"]`) |
| ⓚ `start_*` 11 진입점(10 kind + `convert_from_url`) | **신규** | `test_start_function_builds_record_with_pinned_keys_and_enters_its_lane_queue[11]`(기본 키 33 + kind별 추가 키 집합 · `_label`·`_timeout`·`_engine`·`_model` · id 접두 · 레인 큐 투입) + `test_start_convert_*`·`test_start_answer_key_*`·`test_start_split_analyze_*`·`test_start_convert_from_url_*`·`test_start_functions_reject_unselectable_engine_*` · 잡 레코드 기본 키 33 고정 `test_new_job_base_key_set_is_pinned` |
| ⓚ `get_*` 9종 + `delete_explanation_extra` | **신규** | `test_get_function_response_shape_for_done_job[9]` · `…_for_failed_job[9]` · `…_missing_job_is_404_with_job_id_detail[9]` · `…_scope_mismatch_is_404[6]` · `test_get_convert_job_accepts_fetch_kind_…` · `test_get_explain_job_without_draft_…` · `test_delete_explanation_extra_is_idempotent_…`. 직접 테스트 0이던 것 = `get_convert_job`·`get_applied_exam_job`·`get_improve_proposal_job`·`get_improve_regression_job`·`get_split_analyze_job`·`delete_explanation_extra`(+ `get_regenerate_job`·`get_explain_job`·`get_answer_key_job`은 모의 대체만) |
| ⓚ `rebuild_job_record` | **신규**(직접 0 · 복구 테스트 경유만) | `test_rebuild_job_record_*`(대기·종료 4상태·`_interrupted` 1키·깨진 JSON) |
| ⓚ `apply_*` | **갈음** | `apply_regenerate_job` = `test_explanation_extra.py`(2건) · `apply_explain_job` = `test_answer_key_explain.py`(4건) |
| ⓚ `sweep_convert_tmp` | **갈음** | `test_job_recovery.py::test_startup_sweep_deletes_unreferenced_files_only_directly_under_convert_tmp` · `test_startup_sweep_goes_through_cleanup_job_tmp` |
| ⓛ `job_label`·`set_job_run_label` | **신규**(직접 0) | `test_job_label_reads_server_label_or_none` · `test_set_job_run_label_plants_only_on_existing_jobs_and_ignores_empty_label` |
| ⓜ URL 다운로드 가드(SSRF·크기·리다이렉트·content-type) | **갈음 불가 → 신규(`test_download_*` 13함수 + `test_filename_from_url` 11)** | **지시서의 "기존 테스트로 갈음" 전제가 어긋남 — `_download_source_url`·`_assert_public_host`·`_filename_from_url`·`net_safety`를 부르는 기존 테스트 0**(Grep 확인). `test_download_*`(스킴·호스트 없음·사설/루프백/링크로컬 5종·DNS 실패·hop별 재검증·상대 리다이렉트·Location 없음·5회 초과·HTTP/전송 오류·content-type 4종·크기(헤더·스트림·깨진 헤더)·빈 본문·성공) + `test_filename_from_url[11]`. 가짜 opener(`urllib.request.build_opener` 패치) + 공개 IP 리터럴(DNS 0) |
| ⓜ 판별 · 출력 파싱 | **갈음** | 판별 = `test_doc_format_detect.py`(31 참조 · `_detect_import_format`·`DocParseFailedError`·`TooLargeError`·`_fallback_error_info`) · 출력 파싱 = `test_convert_directives.py`(`_parse_json_payload`·잘림 안내·`_invalid_output_action`·원문 비노출) · `test_llm_dispatch.py`(`_parse_json_payload` 7) · `test_convert_trust_gate.py` |
| ⓜ `normalize_category_path_lenient`(직접 0) | **신규** | `test_normalize_category_path_lenient[12]` · `…_applies_nfc`(엄격판 = `test_convert_directives.py` 6건) |
| ⓝ 노트 7 엔드포인트 | **신규 + 갈음** | 신규 40건 = 생성 검증(`title_too_long`·`projection_required` 5형·`blocks_invalid` 12형·`too_large` 2형·경계값 200/200,000) · 조회·삭제 후 조회 · 수정(제목만·블록+본문·불완전 쌍·무효 블록·`null` 제목·빈 본문·`updated_at` onupdate + 정렬) · 목록(봉투·발췌 공백 접기·200자 절단·페이지네이션·범위 422·검색·`include_inactive`) · 삭제(소프트·멱등·물리 삭제 0·404). 갈음 = 복제 `test_notes_duplicate.py`(15건) · 복원·휴지통 `test_trash.py::test_note_restore_roundtrip_and_duplicate_after`·`test_note_restore_missing_id_404` |

- **덮지 못한 항목**(보고용 — 모두 의도적):
  1. `_do_*` 핸들러 10종의 **끝에서 끝까지(LLM → 저장) 실행**은 새로 쓰지 않았다 — 기존 `test_llm_dispatch.py`(convert·fetch·regenerate·answer_key·applied_exam·improve_proposal·split_analyze 디스패치·판별·프롬프트 경로) · `test_explanation_extra.py`(explain_extra) · `test_job_center.py`(improve_regression의 `_regression_run_case` 패치) 경유로만 덮인다. `_do_explain_job`·`_do_improve_regression_job` 본문의 단위 고정은 얇다(PR-E/F 이동 시 검토자가 `git diff --color-moved`로 갈음).
  2. URL 다운로드의 **실 소켓·TLS·DNS 해석**과 IPv6 루프백(`[::1]`)은 환경 의존이라 제외(리터럴 IPv4 + 가짜 opener까지).
  3. 노트 PATCH의 "`content`가 문자열이 아님" 분기(`routers/notes.py:223~227`)는 Pydantic(`content: Optional[str]`)이 먼저 걸러 **HTTP로 도달 불가** — 직접 단언 없음.
  4. 이벤트 구독 순서 테스트는 서브프로세스(`sys.executable`)를 쓴다 — 이 환경(임베디드 파이썬)에서 동작 확인. 느린 환경에서 120초 타임아웃.
  5. 의도된 변경 ③(로거 이름)은 단언 대상 아님(caplog `logger=` 문자열 4곳은 그대로 통과 — §7.1 ⑥).
- **PR-B 이후 이 파일에 필요한 치환 예**: `format_detect = _cs` → `from services import format_detect` 등 별칭 블록 교체 + `_ENTRY_MODULE = "services.jobs"`(PR-G) — 본문 단언 수정 0. 단 `jobs_base._new_job_base`·`labels.job_label`은 PR-D에서 각각 `jobs._base`·`job_runner`(`labels = job_runner`)로.

### 7.3 B-0 판정 (메인 세션 · 2026-12-09 — §2의 해당 문구보다 이 절이 우선)

| # | 사안(§7.1 근거) | 판정 | 영향받는 규약 |
|---|---|---|---|
| P1 | 실행기 어댑터 3종(`_run_claude_cli_streaming`·`_run_api_streaming`·`_run_codex_streaming`)을 지우면 가짜 실행기 시그니처(`job_id` kw)·`call["job_id"]` 단언 5곳이 T5로 살지 않는다 | **소멸시키지 않고 `llm_runner.py`로 이름·시그니처·본문 그대로 옮겨 정식 경계로 승격**(V-R4 임시 표기만 삭제). `_dispatch_engine_call`은 `llm_runner` 모듈 전역 이름으로 호출 → 테스트는 `setattr(llm_runner, "_run_*_streaming", …)`(T5). G2 ②(실행기 본체 `run_*(` 호출이 `llm_runner.py` 안에만)는 그대로 충족 | §2 B 이동표 "어댑터 3개는 소멸" · §2 F "실행기 어댑터 3" · B-2 → **이동으로 교체** |
| P2 | `for name in KIND_HANDLERS.values(): setattr(cs, name, …)` 루프 4곳 — `_do_*`가 10모듈로 흩어진다 | **T5 확장 허용**: 루프가 kind로 대상 모듈을 고른다(`for kind, name in KIND_HANDLERS.items(): setattr(importlib.import_module(f"services.jobs.{kind}"), name, …)` 꼴 — kind 모듈 파일명 = kind 문자열). 패치하는 이름·값·단언 무변. 테스트 전용 매핑 표를 새로 만들지 않는다 | §2 E T5 |
| P3 | `submit`·`requeue_existing`의 `wake=` 인자를 테스트가 직접 넘긴다(`wake=noop` 등 10곳) | **인자를 남긴다**(§2 F가 예고한 분기 — 정식 인자로 승격 · V-R4 표기만 삭제). `wake=cs._ensure_worker` 11곳은 T2 | §2 F |
| P4 | `format_detect`의 `_unsupported_error`·`_doc_parse_failed`·`_too_large_error`가 `import_service.save_source_file`을 부른다(순환 없음) | **잎 규칙 예외 1건**: `format_detect` → `import_service` 최상위 모듈 import 허용(`import_service.save_source_file(` 접두 무변 · 지연 import로 풀지 않는다 — G2 ③ 여유 유지). 조건 = `import_service`가 `format_detect`를 import하지 않는다(PR-B 게이트에서 Grep) | §2 B 의존 방향 · DoD 5 |
| P5 | `_safe_name`(`convert_service.py:762`)이 이동표에 없다 — 잎 `fetch_source._filename_from_url`이 쓴다 | → **`storage_paths.py`**(PR-B). 단계 ⑤의 3곳 통합 판정은 PR-H에서 본문 대조대로 | §2 B 이동표 |
| P6 | `llm_output._looks_truncated`가 `API_MAX_OUTPUT_TOKENS`를 쓴다 · `ClaudeCliError`는 `llm_output`이 아니라 `_classify_job_failure`(`jobs/_base`)가 쓴다 | `llm_output` → `llm_runner` **모듈 import 허용**(`llm_runner.API_MAX_OUTPUT_TOKENS` — §2 C 관례). PR-B 시점에는 상수가 아직 `convert_service`에 있으므로 다리로 두고 PR-C에서 확정 | DoD 5 예외 문구 = "`llm_output`의 `llm_runner` import" |
| P7 | `_register_job_proc`는 V-R4 어댑터 23 중 하나 · `_claude_cli_args`는 같은 객체 재수출 | 둘 다 **삭제**(이동 아님) — 테스트 2곳은 T1(`claude_cli_adapter.stream_args`) | §2 B 이동표 |
| P8 | `_estimate_usage` 3곳 — 공통 산식 1줄뿐 · `answer_key_service`는 `byte_size//6` 분기가 다르다 | **통합하지 않는다**(차이 = §7.1 ⑧) | §2 K |
| P9 | `_validate_blocks_shape` 2곳 — 로직 동일 · 오류 문구("노트 내용…" / "문서 내용…") 상이 | **통합하지 않는다**(§2 I 규칙 — 정의 수 2 유지) | §2 I · DoD 8 |
| P10 | FB-40ⓒ — 끝 개행 id는 현행도 404 `NOT_FOUND` | 의도된 변경 ②의 관측 지점 정정: 응답 무변 · 바뀌는 것 = `is_valid_preview_id` 반환(True→False)과 `save()` 경고 로그뿐. V-2는 그 함수 반환으로 단언 | §2 A ② |
| P11 | 수치 정정 | `_do_*` 바꿔 끼우기 15(+`_ensure_worker` 1) · FB-49 대상 `import_run_service.py:883·1238` · URL 다운로드 가드는 기존 테스트 0 → PR-A가 신규 고정 | §1 |

### 7.4 PR-B 잎 5 추출 (2026-12-09 · 브랜치 `stage-71b-leaves`)

- **커밋**: `e9a1bce`(운영 이동 + 호출부 접두 + 테스트 T1·T5 — 한 커밋) · 이 소절(문서)이 마지막 커밋. 잎별 분리 커밋은 하지 않았다 — `convert_service.py` 한 파일에서 5개 구간이 동시에 빠져 비대화형 스테이징으로 잎별 hunk를 가를 수 없었다(검증은 `git show HEAD:…`의 원본 줄과 새 잎 본문을 줄 단위로 대조 — 아래).
- **이동 대조(본문 무변 증명)**: 원본 구간 ↔ 새 모듈 본문 diff — `storage_paths` 0줄 · `format_detect` 0줄 · `category_path` 0줄 · `fetch_source` 접두 1줄(`return _safe_name(name)` → `return storage_paths._safe_name(name)`) · `llm_output` 접두 1줄(`API_MAX_OUTPUT_TOKENS` → `llm_runner.API_MAX_OUTPUT_TOKENS` — P6) + 구간 사이 빈 줄 1개 차이. 그 밖 `convert_service.py` 안 호출 줄 39곳은 `모듈.이름` 접두(토큰 단위 치환 — 문자열·주석 무변).
- **잎별 줄 수 · 옮긴 심볼**

| 잎 | 줄 수 | 원 구간(`convert_service.py`) | 심볼 |
|---|---|---|---|
| `storage_paths.py` | 22 | `:74~76` · `:1515~1516` · `:762~764` | `PROMPTS_DIR`·`CONVERT_PROMPT_PATH`·`CONVERT_TMP_DIR`·`SOURCES_DIR`·`SOURCES_IMAGES_DIR`·`_safe_name`(P5) |
| `fetch_source.py` | 151 | `:120~258` | `MAX_DOWNLOAD_BYTES`·`DOWNLOAD_TIMEOUT_SECONDS`·`MAX_REDIRECTS`·`_ALLOWED_CONTENT_TYPES`·`_assert_public_host`·`_filename_from_url`·`_download_source_url` |
| `format_detect.py` | 311 | `:266~560` | 판별 일체 20심볼(`TooLargeError`·`DocParseFailedError`·`ImportDetection`·`_detect_import_format`·`_detect_image_magic` 등) |
| `llm_output.py` | 295 | `:660~760` · `:894~1070` | `InvalidLlmOutputError`·`_looks_truncated`·`_looks_impure`·`_parse_json_payload`·`_raise_invalid_output`·`_invalid_output_action`·`_fallback_error_info`·상수 2 |
| `category_path.py` | 77 | `:1587~1654` | `normalize_category_path`·`normalize_category_path_lenient`·상수 3 |
| (참고) `convert_service.py` | 3430 → **2638** | | |
| (참고) `llm_runner.py` | 280 → **287** | | `API_MAX_OUTPUT_TOKENS`(상수 + 주석 6줄) 추가 |

  `:1073~1075` "잡 큐" 배너는 `_TERMINAL_JOB_STATES`(seam) 몫이라 `llm_output` 구간을 `:894~1070`으로 잡았다(§2 B 표의 `:894~1075`와 3줄 차이 — 배너뿐).
- **남긴 다리 재수출**: **1줄** — `API_MAX_OUTPUT_TOKENS = llm_runner.API_MAX_OUTPUT_TOKENS  # stage-71 다리`(`convert_service.py`; 내부 `_run_api_streaming`이 쓴다 · PR-C에서 삭제). 그 밖 이동 심볼의 재수출 0 — 외부 호출자·테스트를 전부 새 모듈로 옮겼다. (다리 없이도 `convert_service`가 `TooLargeError`·`DocParseFailedError`·`InvalidLlmOutputError`를 이름으로 import해 쓰는 것은 예외 클래스 규칙 — 재수출 목적이 아님.)
- **외부 사용처 이전(운영)**: `routers/convert.py`(`MAX_DOWNLOAD_BYTES`·`normalize_category_path`) · `routers/imports.py`(`MAX_DOWNLOAD_BYTES` 3 — `convert_service` import 자체가 사라짐) · `routers/split.py` · `answer_key_service.py`(`_detect_import_format`·`DocParseFailedError`·`TooLargeError`) · `split_service.py`(판별 2·다운로드 1·예외 2·`InvalidLlmOutputError` 7·`normalize_category_path` 1) · `import_service.py`(`normalize_category_path_lenient` 3 → **지연 import 2줄 제거**, `category_path` 최상위) · `trash_service.py:52` · `upload_service.py:16`(`SOURCES_IMAGES_DIR`는 기존 이름 복사 유지 — conftest가 `upload_service` 속성을 따로 패치) · 이 밖 `convert_service.UnsupportedFormatError`(fetchers.base 재수출 — 이 PR 대상 아님 · PR-G).
  - `category_path` 모듈명이 같은 이름 지역변수(`category_path` 매개변수)와 충돌하는 두 파일은 `from services import category_path as category_path_mod`로 import(`convert_service.py` · `routers/convert.py`) — 이동 규칙이 아닌 import 표기 선택.
- **테스트 diff의 T 분류**(단언식·기대값·테스트 수 무변 — 변경 줄은 접두 치환 + import 줄뿐):

| 파일 | T1(접두) | T5(`setattr` 대상 모듈) | import 줄 |
|---|---|---|---|
| `test_doc_format_detect.py` | 57 | 1(`CONVERT_TMP_DIR`) | 1 |
| `test_convert_directives.py` | 23 | 0 | 1 |
| `test_job_runner_characterization.py` | 7 | 0 | 1 |
| `test_convert_trust_gate.py` | 6 | 0 | 1 |
| `test_improve.py` | 5 | 1(`CONVERT_TMP_DIR`) | 1 |
| `test_job_recovery.py` | 5 | 0 | 1 |
| `test_llm_dispatch.py` | 5 | 2(`_parse_json_payload`) | 1 |
| `test_job_runner.py` | 4 | 0 | 1 |
| `test_explanation_extra.py` | 4 | 0 | 1 |
| `test_applied_exam.py` | 3 | 0 | 1 |
| `test_split_import.py` | 3 | 0 | 1 |
| `test_trash.py` | 2 | 1(`SOURCES_IMAGES_DIR`) | 1 |
| `test_security_guards.py` | 0 | 1(`MAX_DOWNLOAD_BYTES`) | 1 |
| `conftest.py`(격리 autouse) | 0 | 2(`CONVERT_TMP_DIR`·`SOURCES_IMAGES_DIR` → `storage_paths` · 격리 대상 8개 유지) | 1(`convert_service` → `storage_paths`) |
| `test_convert_split_characterization.py`(PR-A 특성 파일) | 0 | 0 | 별칭 블록 1줄(`fetch_source = format_detect = … = _cs` → 실제 import) |
| **합계** | **124** | **8** | 15 |

- **게이트**: `run-tests.ps1 -Full` **1666 passed · 0 failed**(= 기준선 1509 + PR-A 157 · 테스트 수 감소 0) · `invariant-scan.ps1` **PASS**(`fs-mutate` 15 hit/9 파일 · 기준선 diff 0) · 골든(`test_prompt_snapshots.py` 데이터) diff 0 · `frontend/**`·`prompts/**`·`alembic/**`·`models`·`schemas/**`·`main.py`·`database.py` diff 0 · `routers/**` diff = import 줄·접두뿐 · `scripts/invariant-baseline.json` diff 0.
- **의존 방향·순환 확인**(Grep + 새 인터프리터 개별 import): 잎 5의 `job_runner`·`services.jobs`·형제 서비스 import = **`format_detect` → `import_service` 1건(P4 예외) · `llm_output` → `llm_runner` 1건(P6)**뿐. 12개 모듈(`storage_paths`·`category_path`·`fetch_source`·`format_detect`·`llm_output`·`upload_service`·`import_service`·`split_service`·`answer_key_service`·`trash_service`·`llm_runner`·`main`)을 각각 새 인터프리터에서 단독 import → 전부 성공(순환 0).
- **P4 Grep(조건)**: `import_service.py`에서 `format_detect`·`llm_output`·`fetch_source` 매칭 **0건** — `import_service`가 `format_detect`를 import하지 않는다(조건 충족).
- **지연 import 현황(§2 J 기준선 14)**: `import_service.py:326·1578` 제거 → **12**(잔여 = `convert_service.py` 4 · `applied_exam_service.py` 2 · `import_run_service.py` 2 · `improve_service.py` 4).
- **판정 필요**: 없음.

### 7.5 PR-C llm_runner 이전 (2026-12-09 · 브랜치 `stage-71c-llm-runner`)

- **커밋**: `b00b16f`(운영 이동 + 테스트 T1·T5) · 이 소절(문서)이 마지막 커밋.
- **옮긴 심볼(`convert_service.py` → `llm_runner.py`, 본문 그대로)**: `_job_run_hooks` · `_run_claude_cli_streaming` · `_run_api_streaming` · `_run_codex_streaming`(§7.3 P1 — 어댑터 3종은 소멸이 아니라 이름·시그니처(`job_id` kw 포함)·본문 그대로 정식 경계로 이동 · "테스트 패치 지점" 문구는 정식 경계 설명으로 그대로 둠) · `_handle_engine_failure` · `PromptBuilder` · `_dispatch_engine_call` · `_run_llm_with_fallback`. `_dispatch_engine_call`은 어댑터를 같은 모듈의 전역 이름으로 호출(현행 맨이름 호출 무변).
- **바뀐 줄(본문 무변 증명)**: 이동 텍스트에서 달라진 것은 ⓘ 이음매 이름 → `job_runner` 정본 접두 11곳(`_JOBS_LOCK`→`job_runner.JOBS_LOCK` · `_JOBS`→`job_runner.JOBS` · `_touch_activity`→`job_runner.touch_activity` · `_register_job_proc`→`job_runner.register_job_proc` · `_JobCancelled`→`job_runner.JobCancelled` · `_raise_if_cancelled`→`job_runner.raise_if_cancelled` · `_set_phase`→`job_runner.set_phase`) ⓙ 자기참조 접두 제거(`llm_runner.RunHooks`·`run_claude_cli(`·`run_api(`·`run_codex(` → 맨이름) 뿐. `convert_service.py` 남은 호출자 9곳은 `llm_runner._run_llm_with_fallback(` 접두. `llm_runner`의 새 import = `database.SessionLocal` · `job_runner` · `settings_service`(+`typing.Tuple`) — 순환 0(`llm_runner`를 import하는 모듈은 `convert_service`·`llm_output`뿐이고 `llm_runner`는 둘 다 import하지 않는다 · `main`·`convert_service`·`llm_output`·`job_runner`·`llm_runner` 새 인터프리터 단독 import 전부 성공).
- **`llm_runner → services.jobs` 의존: 없음**(어댑터·훅·디스패치는 `_IMAGE_MEDIA_TYPES`·`_api_content_blocks_for_file`을 부르지 않는다 — 그 둘은 convert 빌더용이라 `convert_service`에 남고 PR-D `_prompting` 몫).
- **줄 수**: `llm_runner.py` 287 → **457**(1,000 이하) · `convert_service.py` 2638 → **2470**.
- **남긴 다리**: **0**(`API_MAX_OUTPUT_TOKENS` 다리 1줄 삭제 — 상수 사용처가 전부 `llm_runner`로 갔다). 삭제 대상으로 `convert_service.py`에 남겨 둔 것(P7 — PR-G): `_register_job_proc` 어댑터(호출자는 `llm_runner`로 가며 `job_runner.register_job_proc` 직접 호출로 바뀌어 이제 `convert_service` 안 호출자 0) · `_claude_cli_args`.
- **테스트 diff의 T 분류**(단언·기대값·테스트 수 무변):

| 파일 | T1(접두) | T5(`setattr` 대상) | import 줄 |
|---|---|---|---|
| `test_llm_dispatch.py` | 1(`inner_handle = llm_runner._handle_engine_failure`) | 6(어댑터 3 · `_handle_engine_failure` 2 → `llm_runner` · `_set_phase` → `job_runner.set_phase`) | 1 |
| `test_engine_controls.py` | 2(`_handle_engine_failure(`) | 2(`SessionLocal` → `llm_runner`) | 2(함수 안 `convert_service` → `llm_runner`) |
| `test_explanation_extra.py` | 0 | 4(`_set_phase` → `job_runner.set_phase`) | 1 |
| `test_improve.py` | 0 | 1(`_run_claude_cli_streaming`) | 1 |
| `test_job_center.py` | 1(`_handle_engine_failure(`) | 1(`_run_claude_cli_streaming`) | 1 |
| `test_doc_format_detect.py` | 0 | 1(`_run_api_streaming`) | 1 |
| **합계** | **4** | **15** | 7 |

  - T5 중 `_set_phase` 5곳은 `job_runner.set_phase` 패치로 옮겼다 — §7.1 ② 점검대로 `job_runner` 내부 호출자 0이라 가로채는 호출자가 늘지 않고, `convert_service._set_phase` 어댑터도 호출 시점에 `job_runner.set_phase`를 찾아 `rig.phases`가 같은 순서로 쌓인다(전건 통과로 확인). 어댑터 5곳은 시그니처(`job_id` kw)가 그대로라 `call["job_id"]` 단언이 무수정 통과.
- **게이트**: `-Full` **1666 passed · 0 failed**(감소 0) · `invariant-scan` **PASS**(기준선 diff 0) · 골든 diff 0 · `frontend/**`·`prompts/**`·`alembic/**`·`models`·`schemas/**`·`routers/**` diff 0.
- **"실행기 호출부" Grep**(`backend/**` 테스트 제외): `run_claude_cli(`·`run_api(`·`run_codex(` — 정의 3줄(`llm_runner.py:58·188·270`) + 호출 3줄(`llm_runner.py:327·341·356` 어댑터 안) = **전부 `llm_runner.py`**, 그 밖 파일 **0**. `_dispatch_engine_call` 정의 **1곳**(`llm_runner.py:414`) · 호출은 같은 파일 `:445·452`뿐.
- **판정 필요**: 없음.

### 7.6 PR-D jobs 뼈대 (2026-12-09 · 브랜치 `stage-71d-jobs-skeleton`)

- **커밋**: `696d929`(운영 이동 + 호출부 접두 + 기준선 자리 이동 + 테스트 T1·T5) · 이 소절(문서 · §7.5 `llm_runner.py` 줄 수 정정 "287 → 382" → **"287 → 457"** 포함)이 마지막 커밋.
- **옮긴 심볼(본문 그대로 — 바뀐 것은 이음매 이름 → `job_runner` 정본 접두 7곳뿐: `_JOBS_LOCK`→`job_runner.JOBS_LOCK` · `_set_phase`→`job_runner.set_phase`)**
  - `services/jobs/_base.py`(256줄): `DEFAULT_TIMEOUT_SECONDS` · `_write_tmp_file` · `_classify_job_failure` · `_cleanup_job_tmp` · `_read_job_source` · `_loads_json` · `rebuild_job_record` · `sweep_convert_tmp` · `_ensure_cli_recoded_tmp` · `_resolve_engine_and_model` · `_new_job_base` · `_run_text_prompt`.
  - `services/jobs/_prompting.py`(214줄): `_IMAGE_MEDIA_TYPES` · `_api_content_blocks_for_file` · `_assemble_source_prompt` · `_api_text_block` · `_source_attach_mode` · convert 빌더 3 + 임베디드 2(`_build_convert_prompt_cli/api/codex` · `_build_embedded_text_prompt(_api)`) · 지시 줄 생성기 4(`_fetch_category_path` · `_category_directive_lines` · `_fetch_directives` · `_manual_category_directives`) · `_explanation_spec_lines`. `## 원본 출처` 리터럴은 PR-H까지 그대로.
  - `services/jobs/__init__.py`(37줄): `job_runner.configure(cleanup=_base._cleanup_job_tmp, classify_failure=_base._classify_job_failure)` + `register_handler` 10줄(주석 포함 본문 그대로 · lane/requeue 값 무변).
  - `job_runner.py`: `job_label` · `set_job_run_label` 추가(레지스트리만 — import = 표준 라이브러리(+`Sequence`) + `exceptions` 그대로) → `import_run_service`의 지연 import 2줄 제거(`job_runner.job_label(`·`set_job_run_label(` 최상위 접두) · `job_recovery`의 `rebuild_job_record`·`sweep_convert_tmp` 참조 → `jobs_base.`.
- **줄 수**: `convert_service.py` 2470 → **1993** · `job_runner.py` 1086 → **1105** · `jobs/_base.py` 256 · `jobs/_prompting.py` 214 · `jobs/__init__.py` 37.
- **배선 현황 · 순환 실측**(§2 D 보고 조건 — 해당 없음, 깔끔히 풀림)
  - 방향: `convert_service` →(최상위) `services.jobs._base`·`_prompting` → 패키지 `__init__` 선행 실행 → `__init__`이 `from services import convert_service`(부분 초기화 모듈 — 속성은 **호출 시점**에만 조회: 핸들러는 늦은 결합 lambda) · 반대 진입(`services.jobs`·`services.jobs._base` 먼저)은 `__init__` → `convert_service` → `jobs._base`(패키지 부분 초기화 중 서브모듈 import)로 안전. `_base`·`_prompting`은 `convert_service`·kind 모듈을 import하지 않는다(`_wiring.py` 분리 불필요).
  - **등록 시점**: `convert_service` 단독 import · `services.jobs` · `services.jobs._base` · `job_recovery`(`_base` 경유) · `backup_service` · `main` 어느 진입이든 10 kind 등록됨(새 인터프리터 개별 import로 `sorted(job_runner._HANDLERS)` = 10 kind 확인). `import_run_service` 단독 import는 종전에도 등록이 없다(무변).
  - **구독 순서**: 위 진입점 전부 `['services.improve_service', 'services.import_run_service']`(PR-A 서브프로세스 테스트 `_ENTRY_MODULE = services.convert_service` 통과 · `__init__` 맨 위에 `improve_service` → `import_run_service` 순서를 명시).
- **남긴 다리**: ⓘ `jobs/__init__.py`의 `from services import convert_service` + lambda 10개가 `convert_service._do_*`를 가리킴(PR-E/F에서 kind 모듈로 교체) ⓙ 이 PR이 새로 만든 재수출 **0**(이동한 심볼은 호출자를 `jobs_base.`·`prompting.`·`job_runner.`로 직접 바꿈 — `convert_service.py`의 import 별칭: `from services.jobs import _base as jobs_base` · `from services.jobs import _prompting as prompting` — PR-E/F의 kind 모듈도 같은 별칭을 쓴다). 기존 V-R4 이음매·`_register_job_proc`·`_claude_cli_args`는 PR-G.
- **기준선 자리 이동(§2 H)**: `scripts/invariant-baseline.json` — `fs-mutate`
  - before: `"backend/services/convert_service.py":  2,` (실제 일치 1 — `_cleanup_job_tmp`의 `target.unlink(`)
  - after: `"backend/services/jobs/_base.py":  1,` (실제 일치 **1**) — 같은 줄 자리에서 교체. `fs-mutate` 합계 16 → **15**(증가 0 · 느슨했던 1 정리) · 다른 규칙·파일 항목 diff 0 · `-UpdateBaseline` 미사용(수동 1줄). 삭제 호출 본문 무변.
- **테스트 diff의 T 분류**(단언·기대값·테스트 수 무변):

| 파일 | T1(접두) | T5(`setattr` 대상) | 비고 |
|---|---|---|---|
| `test_doc_format_detect.py` | 7 | 0 | import 줄 2(`jobs_base`·`prompting`) |
| `test_prompt_snapshots.py` | 7 | 1(`_api_content_blocks_for_file` → `prompting`) | |
| `test_import_runs.py` | 7 | 0 | |
| `test_convert_directives.py` | 5 | 0 | |
| `test_job_center.py` | 5 | 0 | |
| `test_job_runner_characterization.py` | 5 | 0 | |
| `test_job_runner.py` | 4 | 0 | |
| `test_job_recovery.py` | 3 | 0 | |
| `test_split_import.py` | 2 | 0 | |
| `test_explanation_extra.py` | 1 | 1(`_run_text_prompt` → `jobs_base`) | |
| `test_job_lanes.py` · `test_job_persistence_characterization.py` · `test_job_retention.py` · `test_job_store.py` · `test_llm_dispatch.py` | 각 1 | 0 | `test_llm_dispatch.py`는 `_fixed_builder`의 `getattr(convert_service, func_name)`을 `getattr(jobs_base if hasattr(jobs_base, func_name) else convert_service, func_name)`로 — **이름 해석 모듈 선택**(T5 변형 1줄 — `_run_text_prompt`가 `_base`로 가 이름→모듈 매핑이 둘이 됨 · 단언 무변) |
| `test_convert_split_characterization.py`(PR-A 특성) | 0 | 0 | 별칭 블록 2줄: `jobs_base`(실제 import) · `labels = job_runner`(T2 — §7.2 끝 메모대로) |
| **합계** | **51** | **2 (+선택 1)** | 테스트에서 `cs.job_label`·`set_job_run_label` 사용 0이라 T2 접두 치환은 특성 파일 별칭 1건뿐 |

  conftest 격리 대상 수 무변(8).
- **게이트**: `-Full` **1666 passed · 0 failed**(감소 0) · `invariant-scan` **PASS**(기준선 diff = 위 자리 이동 1줄뿐) · 골든 diff 0 · `frontend/**`·`prompts/**`·`alembic/**`·`models`·`schemas/**`·`routers/**` diff 0.
- **`job_runner.py` import(Grep)**: 표준 라이브러리(`datetime`·`logging`·`os`·`queue`·`subprocess`·`threading`·`typing`) + `exceptions` — 서비스 import 0 유지.
- **지연 import 수**(§2 J 기준선 14 → PR-B 12): `import_run_service.py:519·1211` 제거 → **10**(잔여 = `convert_service.py` 4 · `applied_exam_service.py` 2 · `improve_service.py` 4 — 전부 PR-F 정리 대상). 모듈 단독 import 순환 0(`jobs._prompting`·`jobs._base`·`jobs`·`convert_service`·`job_recovery`·`import_run_service`·`llm_runner`·`job_runner`·`main`).
- **판정 필요**: 없음.

### 7.7 PR-E kind 이동 1 (2026-12-09 · 브랜치 `stage-71e-kinds-1`)

- **커밋**: `4efc8f2`(운영 이동 + 호출부 접두 + 테스트 T1·T5 — kind 5개를 한 커밋으로: `convert_service.py` 한 파일에서 5구간이 동시에 빠져 비대화형 스테이징으로 kind별 hunk 분리 불가 · 아래 대조로 갈음) · 이 소절(문서)이 마지막 커밋.
- **kind별 옮긴 심볼 · 줄 수**(전부 ≤ 400 — 사유 기재 불요)

| 모듈 | 줄 수 | 심볼 |
|---|---|---|
| `jobs/convert.py` | 246 | `_do_convert` · `start_convert_job` · `start_convert_job_from_url` · `get_convert_job` |
| `jobs/fetch.py` | 232 | `_save_fetch_images` · `_fetched_exam_to_text` · `_do_fetch` · `start_fetch_job` (+ 사이트 반입 배너) |
| `jobs/regenerate.py` | 252 | `_build_regenerate_prompt` · `_normalize_regenerate_draft` · `_do_regenerate` · `start_regenerate_job` · `get_regenerate_job` · `apply_regenerate_job` |
| `jobs/explain.py` | 200 | `_build_explain_prompt` · `_normalize_explain_draft` · `_do_explain_job` · `start_explain_job` · `get_explain_job` · 표식 상수 2 · `_build_explain_marker` · `apply_explain_job` |
| `jobs/explain_extra.py` | 196 | 표식 상수 2 · `_strip_explain_marker` · `_build_explain_extra_prompt` · `_normalize_explain_extra` · `_build_explain_extra_marker` · `_raise_if_extra_job_active` · `start_explain_extra_job` · `_do_explain_extra_job` · `get_explain_extra_job` · `delete_explanation_extra` |

  `convert_service.py` 1993 → **965** · `jobs/__init__.py` 37 → 42.
- **본문 무변 대조**: HEAD의 `convert_service.py`에 없는 새 줄(= 바뀐 줄)이 kind당 16~22줄(+ 모듈 docstring·import) — 전부 ⓘ V-R4 어댑터 호출 → `job_runner` 정본 접두(`_set_phase`→`job_runner.set_phase` · `_touch_activity`→`touch_activity` · `_progress_snapshot`→`progress_snapshot` · `_purge_expired_jobs()`→`purge_expired()` · `_ensure_worker`→`ensure_worker` · `_JOBS`·`_JOBS_LOCK`→`JOBS`·`JOBS_LOCK` · `_raise_if_cancelled`→`raise_if_cancelled`) ⓙ `fetchers.registry` 지연 import 2줄 삭제(→ 최상위 import). 그 밖 본문·주석·docstring 무변.
- **kind ↔ kind 공유**: AST 전수 — kind 5개 사이·kind 5개와 `convert_service`에 남은 5개 사이 함수·상수 간선 **0**(B-0 호출 그래프와 동일, `_base`/`_prompting` 추가 배정 0). Grep `jobs/*.py`에서 다른 kind 모듈 import **0**(`jobs/__init__.py`만 5개를 import).
- **배선**: `jobs/__init__.py`가 5 kind 모듈을 import하고 등록 lambda 5개를 `convert_job._do_convert` 등 kind 모듈 속성으로 교체(나머지 5는 `convert_service._do_*` 다리). 구독 순서는 `__init__` 맨 위 import 순서(improve → import_run) 그대로 — 새 인터프리터에서 `convert_service` · `services.jobs` · 5 kind 모듈 각각 · `split_service` · `job_recovery` · 라우터 3 · `main` 어느 진입이든 `_HANDLERS` 10 · 구독 `['improve_service', 'import_run_service']`(`import_run_service` 단독은 종전대로 0 · PR-A 서브프로세스 테스트 통과). 순환 0(`_wiring.py` 불필요).
- **외부 참조 이전**: `routers/convert.py`(3) · `routers/documents.py`(9) · `routers/fetch.py`(1) · `split_service.py`(`start_convert_job` 2) — `from services.jobs import <kind> as <kind>_job` + `<kind>_job.X(` 접두(각 라우터에서 `convert_service` import 제거) · `applied_exam_service.py:301`은 주석 포인터(`jobs.regenerate._normalize_regenerate_draft`).
- **`fetchers.registry` 최상위 승격**: `jobs/fetch.py` 최상위 `from services.fetchers import registry as fetch_registry`(순환 0 — §7.1 ④ 예상대로).
- **남긴 다리**: `jobs/__init__.py`의 `from services import convert_service` + lambda 5개(PR-F) · 새 재수출 0 · V-R4 이음매·`_register_job_proc`·`_claude_cli_args`는 PR-G.
- **테스트 diff의 T 분류**(단언·기대값·테스트 수 무변)
  - T1(접두 `<kind>_job.`) **65**: `test_explanation_extra.py` 24 · `test_prompt_snapshots.py` 10 · `test_job_center.py` 6 · `test_engine_controls.py` 6(함수 안 import 5줄 가산) · `test_answer_key_explain.py` 5 · `test_llm_dispatch.py` 5 · `test_job_recovery.py` 3 · `test_doc_format_detect.py` 2 · `test_explanation_spec.py` 2 · `test_applied_exam.py` 1 · `test_job_runner.py` 1(그 파일은 지역변수 `convert_job`과 충돌해 모듈 별칭만 `convert_kind` — 이름 충돌 회피).
  - T5(`setattr` 대상 모듈) **리터럴 21 + 루프 4**: `test_import_runs.py` 6(`start_*`·`_do_convert`) · `test_job_store.py` 5 · `test_job_center.py` 4 · `test_job_lanes.py` 3 · `test_explanation_extra.py` 2(`_build_explain_extra_prompt` · `SessionLocal` → `explain_extra_job`) · `test_job_persistence_characterization.py` 1 + `_do_*` 바꿔 끼우기 **루프 4곳**(`test_job_lanes.py` · `test_job_recovery.py` · `test_job_persistence_characterization.py` · `test_job_runner_characterization.py`).
  - **P2 루프의 중간 꼴(PR-F 말미에 최종 꼴로)**: `for kind, name in KIND_HANDLERS.items(): monkeypatch.setattr(importlib.import_module(f"services.jobs.{kind}") if kind in ("convert", "fetch", "regenerate", "explain", "explain_extra") else cs, name, handler)` — 아직 `convert_service`에 있는 5 kind를 위한 삼항 한 줄뿐이며 PR-F에서 `importlib.import_module(f"services.jobs.{kind}")`만 남긴다(`import importlib` 1줄 가산).
  - `test_llm_dispatch.py::_fixed_builder`의 이름 해석: `getattr(next(m for m in (jobs_base, regenerate_job, convert_service) if hasattr(m, func_name)), func_name)` — PR-D의 1줄 확장(승인된 T5 변형) · PR-F에서 나머지 kind 모듈이 늘면 같은 방식.
  - PR-A 특성 파일: 별칭 블록 `convert_job … explain_extra_job`을 실제 import 5줄로 교체(본문 무변).
- **게이트**: `-Full` **1666 passed · 0 failed**(감소 0) · `invariant-scan` **PASS**(기준선 diff **0** — `jobs/*.py`에 fs-mutate 신규 일치 0) · 골든 diff 0 · `routers/**` diff = import 줄·접두뿐 · `frontend/**`·`prompts/**`·`alembic/**`·`models`·`schemas/**` diff 0.
- **지연 import 수**(직전 10): `convert_service.py`의 `fetchers.registry` 2줄이 최상위로 승격 → **8**(잔여 = `convert_service.py` 2(`split_service`) · `applied_exam_service.py` 2 · `improve_service.py` 4 — PR-F 정리 대상).
- **판정 필요**: 없음.

### 7.8 PR-F kind 이동 2 (2026-12-09 · 브랜치 `stage-71f-kinds-2`)

- **커밋**: `bf8466a`(운영 이동 + 호출부 접두 + 지연 import 정리 + 테스트 T1·T5 — kind 5개 한 커밋: `convert_service.py` 한 파일에서 5구간이 동시에 빠져 비대화형 스테이징으로 kind별 hunk 분리 불가) · 이 소절(문서)이 마지막 커밋.
- **kind별 옮긴 심볼 · 줄 수**(전부 ≤ 400)

| 모듈 | 줄 수 | 심볼 |
|---|---|---|
| `jobs/answer_key.py` | 192 | 답지 빌더 5(`_build_answer_key_prompt_cli/codex/api` · `_build_answer_key_embedded_prompt(_api)`) · `_answer_key_instructions` · `_normalize_answer_key_items` · `_do_answer_key_job` · `start_answer_key_job` · `get_answer_key_job` |
| `jobs/applied_exam.py` | 180 | `_build_applied_exam_prompt` · `_normalize_applied_exam_items` · `_do_applied_exam_job` · `start_applied_exam_job` · `get_applied_exam_job` |
| `jobs/improve_proposal.py` | 110 | `_do_improve_proposal_job` · `start_improve_proposal_job` · `get_improve_proposal_job` |
| `jobs/improve_regression.py` | 238 | `_regression_kind_of` · `_REGRESSION_KIND_LABELS` · `_regression_kind_label` · `_regression_run_case` · `_do_improve_regression_job` · `start_improve_regression_job` · `get_improve_regression_job` |
| `jobs/split_analyze.py` | 102 | `_do_split_analyze_job` · `start_split_analyze_job` · `get_split_analyze_job` + `_split_service()` 접근 함수 |

  분할 산출 모듈 전체 줄 수(§2 B · 1,000 이하): `jobs/` 13개 최대 **256**(`_base.py`) · `convert_service.py` **231**(1993 → 965 → 231) · 잎 5 최대 311 · `llm_runner.py` 457.
- **본문 무변 대조**: HEAD `convert_service.py`에 없는 새 줄 kind당 13~22줄 — 전부 V-R4 어댑터 호출 → `job_runner` 정본 접두(`set_phase` · `purge_expired` · `ensure_worker` · `JOBS`·`JOBS_LOCK` · `progress_snapshot` · `raise_if_cancelled`) + `split_analyze`의 `split_service.X` → `_split_service().X`(아래). 새 kind↔kind 공유·`_base`/`_prompting` 추가 배정 **0**(AST 전수 — 간선 0).
- **배선**: `jobs/__init__.py` — 등록 lambda 10개 전부 kind 모듈 속성으로, **`from services import convert_service` 다리 제거**(`convert_service`를 import하지 않는다). 구독 순서 = `__init__` 맨 위 `improve_service` → `import_run_service` import 순서. PR-A 서브프로세스 테스트 `_ENTRY_MODULE`을 `"services.jobs"`로 바꿔도 통과(T1 — 별칭 블록 5줄도 실제 import).
- **역방향 지연 import 정리(§2 J ⓚ)** — 직전 8 → **4**(목표 ≤ 5)

| 쌍 | 지연 줄 | 방향 | 사유 |
|---|---|---|---|
| `applied_exam` | `applied_exam_service.py:232`(`_applied_exam_job()` 접근 함수 1개 — 호출 2곳 공유) | 서비스 쪽 지연 | kind 모듈이 `applied_exam_service`를 최상위 import · 서비스가 kind를 최상위 import하면 순환 |
| `improve_proposal` | `improve_service.py:869`(`_improve_proposal_job()`) | 서비스 쪽 지연 | 위 + **`improve_service`가 `services.jobs`를 최상위 import하면 패키지 `__init__`이 `import_run_service`를 먼저 끌어와 `improve_service` 하단의 구독 등록보다 앞서 등록 → 이벤트 구독 순서(수집 → 반입 건 훅) 역전** — 지연이 순서 보호도 겸함 |
| `improve_regression` | `improve_service.py:971`(`_improve_regression_job()`) | 서비스 쪽 지연 | 위와 같음 |
| `split_analyze` | `jobs/split_analyze.py:20`(`_split_service()` — 호출 5곳 공유) | **kind 쪽 지연**(현행 유지) | `split_service`가 이미 `jobs.convert`·`jobs.split_analyze`를 최상위 import(→ 패키지 `__init__` 선행 실행)하므로 kind가 `split_service`를 최상위 import하면 `split_service → jobs.* → split_analyze → split_service` 순환 |

  `answer_key_service`는 kind(`jobs.answer_key`)를 최상위 import(kind가 `answer_key_service`를 쓰지 않아 순환 0) → 지연 0 · `split_service`→`split_analyze_job.get_split_analyze_job`도 최상위. 지연 import Grep(`^\s{4,}(from|import) services` · convert 계열 판정 대상) = **4줄** 위 표 그대로(`convert_service.py`·`import_run_service.py`·`import_service.py`의 convert 관련 지연 0 — 남은 `import_run_service.py:1004·1028`·`import_service.py:1210`은 convert 계열과 무관한 쌍(§2 J 제외 대상)).
- **외부 참조 이전**: `answer_key_service.py`(`get_answer_key_job` 3 · `start_answer_key_job` 1 → `answer_key_job.`) · `split_service.py`(`get_split_analyze_job` 2) · `routers/split.py`(`start_split_analyze_job` 1 — `convert_service` import 제거) · `applied_exam_service.py` · `improve_service.py`(접근 함수 경유 8곳). `convert_service.UnsupportedFormatError`(fetchers.base 재수출) 사용 2곳(`answer_key_service.py:127` · `split_service.py:432`)은 PR-G 몫으로 남김.
- **테스트 diff의 T 분류**(단언·기대값·테스트 수 무변): T1(접두) **39**(`test_applied_exam.py` 8 · `test_job_center.py` 7 · `test_prompt_snapshots.py` 7 · `test_llm_dispatch.py` 6 · `test_engine_controls.py` 5(+함수 안 import 6줄) · `test_improve.py` 3 · `test_answer_key_explain.py` 1 · `test_job_runner.py` 1 · `test_split_import.py` 1) · T5(`setattr` 대상 모듈) 리터럴 **4**(`test_import_runs.py` 2 · `test_answer_key_explain.py` 1 · `test_job_center.py` 1) + **P2 루프 4곳을 최종 꼴로**(`test_job_lanes.py` · `test_job_recovery.py` · `test_job_persistence_characterization.py` · `test_job_runner_characterization.py` — 삼항 삭제 → `importlib.import_module(f"services.jobs.{kind}")`) · `test_llm_dispatch.py::_fixed_builder` 이름 해석을 kind 모듈 6개(`jobs_base` · `regenerate_job` · `answer_key_job` · `applied_exam_job` · `improve_proposal_job` · `split_analyze_job`) 순회로 확장(승인된 T5 변형) · PR-A 특성 파일 `_ENTRY_MODULE`·별칭 블록(T1).
- **게이트**: `-Full` **1666 passed · 0 failed**(감소 0) · `invariant-scan` **PASS**(기준선 diff 0 · `jobs/*.py` fs-mutate 신규 일치 0) · 골든 diff 0 · `routers/**` diff = import 줄·접두뿐 · `frontend/**`·`prompts/**`·`alembic/**`·`models`·`schemas/**` diff 0.
- **순환 0 확인**(새 인터프리터 단독 import 24종): kind 10 · `_base` · `_prompting` · `services.jobs` · `convert_service` · `applied_exam_service` · `improve_service` · `split_service` · `answer_key_service` · `import_service` · `import_run_service` · `job_recovery` · `backup_service` · `llm_runner` · `main` 전부 성공. 등록된 핸들러 10(서비스 단독 import — `applied_exam_service`·`improve_service`·`import_service`·`import_run_service`·`llm_runner` — 는 종전대로 0) · 구독 순서 `['improve_service', 'import_run_service']`(`improve_service` 단독은 자기 구독 1개뿐 — 종전 동일).
- **kind↔kind import**: Grep `jobs/*.py` — 다른 kind 모듈 import **0**(`jobs/__init__.py`만 10개를 import).
- **PR-G 입력 — `convert_service.py`(231줄)에 남은 최상위 심볼**(전부 V-R4 이음매·PR-G 삭제 대상 · 이동표 밖 심볼 **없음**): 재수출 `JOB_TTL` · `_JOBS` · `_JOBS_LOCK` · `_QUEUE` · `_QUEUE_RESUME_EVENT` · `_JobCancelled` · `_ETA_LOCK` · `_ETA_SAMPLES` · `_ETA_MAX_SAMPLES` · `_TERMINAL_JOB_STATES` · `_claude_cli_args`(P7) · 모듈 클래스 `_ConvertServiceModule`(+ `sys.modules[...].__class__ = …`) · 어댑터 `_raise_if_cancelled` · `_set_phase` · `_touch_activity` · `_record_eta_sample` · `_estimate_eta_ms` · `_progress_snapshot` · `_purge_expired_jobs` · `has_active_jobs` · `_ensure_worker` · `_worker_loop` · `_run_hook_snapshot` · `_process_job` · `_terminate_process_tree` · `cancel_job` · `dismiss_job` · `pause_queue` · `resume_queue` · `is_queue_paused` · `_job_list_status` · `_job_ref` · `_job_list_item` · `list_jobs_overview` · `_register_job_proc`(P7) · `_LOGGER` + 이동으로 남은 import·`from services.jobs import _base as jobs_base`·`_prompting as prompting` · 재수출 import(`ClaudeCliError` · `UnsupportedFormatError` · `TooLargeError` · `DocParseFailedError` · `InvalidLlmOutputError` 등).
  PR-G에서 호출자 이전이 필요한 외부 사용(Grep): `routers/llm.py`(`list_jobs_overview`·`cancel_job`·`dismiss_job`·`pause_queue`·`resume_queue`) · `backup_service.py`(`has_active_jobs` 2) · `job_recovery.py`(`_ensure_worker` wake) · `answer_key_service.py:127`·`split_service.py:432`(`UnsupportedFormatError`) · 테스트의 `cs.` 이음매(§7.1 ② 대응표).
- **판정 필요**: 없음.

### 7.9 PR-G 이음매 제거 · `convert_service.py` 소멸 (2026-12-09 · 브랜치 `stage-71g-seams`)

- **커밋**: `7d5da09`(삭제 + 호출자 이전 + 주석 정정 + 테스트 T1~T5 — 한 커밋) · 이 소절(문서)이 마지막 커밋.
- **삭제 목록**(`backend/services/convert_service.py` 231줄 전체 — §7.8 "PR-G 입력" 그대로): 재수출 10(`JOB_TTL` · `_JOBS` · `_JOBS_LOCK` · `_QUEUE` · `_QUEUE_RESUME_EVENT` · `_JobCancelled` · `_ETA_LOCK` · `_ETA_SAMPLES` · `_ETA_MAX_SAMPLES` · `_TERMINAL_JOB_STATES`) · `_claude_cli_args`(P7) · `_ConvertServiceModule`(속성 위임 `_CURRENT_JOB_ID` + `sys.modules[...].__class__` 교체) · 어댑터 23(`_raise_if_cancelled` · `_set_phase` · `_touch_activity` · `_record_eta_sample` · `_estimate_eta_ms` · `_progress_snapshot` · `_purge_expired_jobs` · `has_active_jobs` · `_ensure_worker` · `_worker_loop` · `_run_hook_snapshot` · `_process_job` · `_terminate_process_tree` · `cancel_job` · `dismiss_job` · `pause_queue` · `resume_queue` · `is_queue_paused` · `_job_list_status` · `_job_ref` · `_job_list_item` · `list_jobs_overview` · `_register_job_proc`(P7)) · `_LOGGER` · 남은 재수출 import(`ClaudeCliError` · `UnsupportedFormatError` · `TooLargeError` · `DocParseFailedError` · `InvalidLlmOutputError` 등).
- **`job_runner.py`**: `purge_expired()`·`has_active_jobs()`의 `jobs` 인자 2개 제거(본문이 전역 `JOBS`를 읽음 — B-0 ② 확인대로 동작 무변) · `submit`·`requeue_existing`의 **`wake=` 인자는 정식 인자로 유지**(P3 — V-R4 문구 삭제 · "워커 기동 함수를 대신 넘기는 정식 인자") · `set_current_job_id`·`QUEUE` 주석의 임시 표기 삭제(PR-D 직후 1105 → 현재 **1096**줄).
- **호출자 이전(운영)**: `routers/llm.py` 5곳(`list_overview` · `cancel` · `dismiss` · `pause` · `resume`) · `backup_service.py` 2곳(`job_runner.has_active_jobs()`) · `job_recovery.py`(`wake=job_runner.ensure_worker`) · `answer_key_service.py`·`split_service.py`(`convert_service.UnsupportedFormatError` → 정의 모듈 `services.fetchers.base`에서 이름 import). **10 kind 등록이 필요한 모듈**은 `services.jobs` 최상위 import: `routers/llm.py`·`backup_service.py`(`from services import …, jobs  # noqa: F401`) · `job_recovery.py`(기존 `jobs._base` import) · 그 밖은 kind 모듈·`jobs._base`·`services.jobs` 경유. `main.py` 무변 — 새 인터프리터에서 `import main` 뒤 `_HANDLERS` **10** · 구독 `['improve_service', 'import_run_service']`.
- **주석 포인터 정정**(로직 변경 0): `backend/**/*.py`의 `convert_service` 언급 40여 곳을 현재 위치(`llm_runner` · `jobs/_base` · `jobs/_prompting` · `format_detect` · `fetch_source` · `storage_paths` · `category_path`) 또는 "분할 전 단일 서비스 모듈"로. 잎·kind 모듈 머리 docstring의 "`convert_service.py`에서 옮겨 왔다"는 "분할 전 단일 서비스 모듈에서 옮겨 왔다".
- **테스트 diff의 T 분류**(단언식·기대값·테스트 수 무변 — 1666 유지):

| 분류 | 건수 | 내용 |
|---|---|---|
| T2(이음매 이름 → `job_runner` 정본) + T1(`ClaudeCliError`→`llm_runner` 등 접두) | **496** | `cs._JOBS`→`job_runner.JOBS`(121) · `_JOBS_LOCK`→`JOBS_LOCK`(108) · `list_jobs_overview`→`list_overview`(41) · `cancel_job`→`cancel`(40) · `resume_queue`/`pause_queue`→`resume`/`pause`(70) · `_ensure_worker`→`ensure_worker`(19, `wake=` 11곳 포함) · `dismiss_job`→`dismiss`(15) · `_ETA_SAMPLES`(14) · `_QUEUE`(9) · `has_active_jobs`(8) · `is_queue_paused`→`is_paused`(7) · `_purge_expired_jobs()`→`purge_expired()`(7) · `_job_list_item`(4) · `_JobCancelled`(6) · `ClaudeCliError`→`llm_runner.ClaudeCliError`(6) · `_set_phase`(3) · `_process_job`(2) · `_terminate_process_tree`·`_run_hook_snapshot`·`_job_ref`(각 1) · `UnsupportedFormatError`(8 → `fetchers.base`) · `convert_service.llm_engine_service`·`import_service`(4 → 직접) · `_claude_cli_args`→`claude_cli_adapter.stream_args`(2) |
| T3(속성 위임 대체) | **14** | `cs._CURRENT_JOB_ID = v` 13 → `job_runner.set_current_job_id(v)`(`test_job_center.py` 11 · `test_job_lanes.py` 2) · 읽기 1 → `job_runner.current_job_id()`(`test_job_runner_characterization.py`) |
| T5/T2(`setattr` 대상) | **7 + 문자열 4** | `monkeypatch.setattr(cs, "_JOBS", …)` 6곳(`test_integrity_guards.py` 4 · `test_job_runner_characterization.py` 2) → `setattr(job_runner, "JOBS", …)` · `setattr(cs, "_ensure_worker", lambda: None)`(`test_explanation_extra.py`) → `setattr(job_runner, "ensure_worker", …)`(`submit`이 호출 시점 전역을 읽어 효과 동일 — 전건 통과로 확인) · caplog `logger="services.convert_service"` 4곳 → `"services.jobs._base"`(`_cleanup_job_tmp`·`_classify_job_failure`의 새 로거) |
| T4(죽은 줄 삭제) | **6** | `test_llm_dispatch.py`의 `job["_source_bytes"] = …` 5줄 + `test_job_runner_characterization.py`의 `_source_bytes=src.read_bytes()` 1줄(읽는 코드 0) |
| import 줄 정리 | 24파일 | `convert_service` import 삭제 · 필요한 `job_runner`·`llm_runner`·`claude_cli_adapter`·`fetchers.base` import 가산 |

  파일별 주요 건수: `test_job_runner_characterization.py` 119 · `test_job_center.py` 96 · `test_job_recovery.py` 50 · `test_import_runs.py` 44 · `test_job_runner.py` 37 · `test_job_lanes.py` 28 · `test_split_import.py` 26 · `test_explanation_extra.py` 25 · `test_job_persistence_characterization.py` 22 · `test_answer_key_explain.py` 17 · `test_job_store.py` 13 · `test_doc_format_detect.py` 11 · `test_applied_exam.py` 10 · `test_job_retention.py` 5 · `test_integrity_guards.py` 8 · `test_llm_dispatch.py` 3(+T4 5) · `test_security_guards.py` 2 · `test_engine_controls.py` 3 · `test_convert_split_characterization.py`(PR-A 특성 — 별칭 블록 `_cs` 제거 + 문서 문구). docstring·주석의 이름 정정은 `conftest.py` 2 · 특성 파일 · `test_llm_dispatch.py`·`test_job_runner_characterization.py` 머리말.
  - **T1~T5로 안 되어 남긴 것(고치지 않고 보고)**: `test_job_runner.py:379·391·392` — "`_source_bytes` 키가 없다"를 **단언하는** 테스트 1건(함수명 + `assert "_source_bytes" not in …` 2줄)이 `_source_bytes` 문자열을 가진다. 단언 삭제는 T1~T5 밖이라 그대로 둔다 → DoD 6의 "`_source_bytes` 0"은 이 테스트 3줄 외 0.
- **DoD Grep 수치**

| 항목 | 결과 |
|---|---|
| `backend/services/convert_service.py` | **부재** |
| `backend/**/*.py`의 `convert_service` 문자열(`__pycache__` 제외) | **0**(운영 · 테스트 전부 — `alembic/**`도 0 · 별도 표기 불요) |
| `V-R4` | **0** · `_ConvertServiceModule` **0** |
| `_source_bytes`(`read_source_bytes`·`source_bytes=` 인자명 제외) | **테스트 단언 3줄**(`test_job_runner.py` — 위 사유) · 운영 0 |
| `register_handler(` 호출 | **10 = `jobs/__init__.py` 1파일**(그 밖: 정의 `job_runner.py`) |
| `job_runner.py` import | 표준 라이브러리(`datetime` · `logging` · `os` · `queue` · `subprocess` · `threading` · `typing`) + `exceptions` |
| 잎 5의 `services.jobs`·`job_runner`·`llm_runner`·형제 서비스 import | `format_detect.py:14` → `import_service`(P4) · `llm_output.py:10` → `llm_runner`(P6) **2건뿐**(허용 예외) |
| `llm_runner.py`의 `services.jobs` import | **0** |
| kind ↔ kind import | **0**(`jobs/__init__.py`만 10개를 import) |
| 실행기 호출부(`run_claude_cli(`·`run_api(`·`run_codex(`, 정의 제외) | **`llm_runner.py`만**(`:327·341·356`) · `_dispatch_engine_call` 정의 1곳(`llm_runner.py:414`) |
| 지연 import(§2 J 판정 대상) | **4**(직전 4 유지): `applied_exam_service.py:232` · `improve_service.py:869·971`(PR-G 시점 줄 — **PR-H 뒤 현행 `:864·966`** · 검토 정정 §7.14 ③) · `jobs/split_analyze.py:20` (기준선 14 → 4) — `import_run_service.py:1028`·`import_service.py:1210`은 convert 계열 무관 쌍(§2 J 제외 · 기준선 14에도 없음) |

- **분할 산출 모듈 줄 수 표**(§2 B · 1,000 이하 — **전부 충족**)

| 구분 | 모듈 : 줄 수 |
|---|---|
| 잎 5 | `storage_paths` 22 · `category_path` 77 · `fetch_source` 151 · `llm_output` 295 · `format_detect` 311 |
| `jobs/**` 13 | `__init__` 46 · `_base` 256 · `_prompting` 214 · `convert` 246 · `fetch` 232 · `regenerate` 252 · `explain` 200 · `explain_extra` 196 · `answer_key` 192 · `applied_exam` 180 · `improve_proposal` 110 · `improve_regression` 238 · `split_analyze` 102 |
| 공용 | `llm_runner` 457 · `job_runner` 1096(**§2 B "분할 산출" 아님 — stage-69 산출물 · G2 1,000 판정은 이 stage의 분할 산출 모듈 기준** · 참고로 기재) |

  kind 파일 400 초과 0.
- **게이트**: `-Full` **1666 passed · 0 failed** · `invariant-scan` **PASS**(기준선 diff 0) · 골든 diff 0 · `frontend/**`·`prompts/**`·`alembic/**`·`models`·`schemas/**`·`main.py`·`database.py` diff 0 · `routers/**` diff = import 줄·접두 + `llm.py`의 `jobs` import.
- **단독 import 순환 0**(새 인터프리터 31종: `services.jobs` 패키지·`_base`·kind 10 · `applied_exam_service` · `improve_service` · `split_service` · `answer_key_service` · `import_service` · `import_run_service` · `job_recovery` · `backup_service` · `llm_runner` · `job_runner` · `upload_service` · `trash_service` · 라우터 6 · `main`): 핸들러 등록 10이 필요한 진입(`jobs.*` · `split_service` · `answer_key_service` · `job_recovery` · `backup_service` · 라우터 6 · `main`)은 전부 **10**, 구독 순서 `['improve_service', 'import_run_service']`. 서비스 단독 import(`applied_exam_service` · `improve_service` · `import_service` · `import_run_service` · `llm_runner` · `job_runner` · `trash_service`)는 핸들러 0(`upload_service`는 `format_detect`→`import_service` 경로로 구독 2). **검토 정정(§7.14 ③ⓐ)**: 이 중 `applied_exam_service`·`improve_service`·`import_service`·`import_run_service`·`llm_runner`·`job_runner`는 종전에도 0이었으나, **`trash_service`·`upload_service`(·`routers.trash`) 단독 import는 옛 코드에서 `convert_service` import 부수효과로 10을 등록했고 지금은 0**이다 — "종전대로"가 아니다. 운영 진입점 `main`은 옛·새 모두 10이라 운영 영향 0.
- **판정 필요**: `job_runner.py` 1,096줄은 이 stage가 만든 분할 산출이 아니라 stage-69 산출물 — "분할 산출 모듈 1,000줄 이하" DoD 해석을 메인이 확인(§2 B가 `llm_runner` 포함 분할 산출 모듈만 대상으로 적었음). `test_job_runner.py`의 `_source_bytes` 부재 단언 3줄은 위 사유로 남김(DoD 6 "0(테스트 포함)"과의 관계 판정).

**PR-G 판정 (메인 세션 · 2026-12-09)**
- **P12** `job_runner.py` 1,096줄 — G2 ①의 판정 대상이 아니다(§2 B "분할 산출 모듈" = 잎 5 · `jobs/**` · `llm_runner.py` · `note_service.py` — `job_runner`는 stage-69 산출물이고 이 stage의 가산은 `job_label` 2함수뿐). 분할 산출 모듈 1,000줄 초과 **0**.
- **P13** `_source_bytes` 잔존 3줄(`test_job_runner.py:379·391·392`) — "그 키가 잡 레코드에 **없다**"를 단언하는 테스트의 이름·단언이다. 지우면 §2 E(단언 삭제 금지)를 깨므로 **그대로 둔다**. DoD 6의 `_source_bytes` 0은 "대입·사용 0"(운영 코드 0건 · 테스트의 죽은 대입 6줄 삭제 완료)으로 읽는다.

### 7.10 PR-H 동승 정비 (2026-12-09 · 브랜치 `stage-71h-riders`)

- **커밋(의도된 변경 ①②와 무변 정비를 나눔)**: `b3025ba` FB-56 ⓐ(의도된 변경 ①) · `384cb40` FB-40 ⓒ(의도된 변경 ②) · `bf831d9` 무변 정비(FB-55 ⓔ · FB-49 주석 · `_safe_name` 통합) · V-2 새 동작 테스트 커밋(`backend/tests/test_convert_split.py` 신설) · 이 소절(문서)이 마지막 커밋. **기존 테스트 파일 수정 0**(`git diff --stat` — 신설 파일 1개뿐).
- **의도된 변경 ① FB-56 ⓐ 전후**: `jobs/fetch.py` `_do_fetch` 파일 모드 — 전: `_write_tmp_file` → `_detect_import_format`(예외 가능) → `_tmp_path` 기록(판별 실패 시 파일이 `_tmp_path`·`_extra_tmp_paths` 어디에도 없어 `convert_tmp/`에 잔류 → 다음 기동 청소) · 후: `_write_tmp_file` 직후 · 판별 이전에 `job["_extra_tmp_paths"]`에 경로 추가(`JOBS_LOCK` 아래 · `_ensure_cli_recoded_tmp`와 같은 꼴) · `_tmp_path` 기록 시점(판별 성공 뒤)은 그대로 → **실패 수집 입력(`tmp_path`)은 종전과 같이 없음**. 성공 경로는 같은 경로가 두 목록에 실리지만 삭제가 무해(`unlink(missing_ok=True)` · `_PENDING_TMP` 중복 0 — B-0 ⑨) → `_extra_tmp_paths`에서 빼는 1줄 **불필요**. 같은 꼴의 다른 경로는 B-0 ⑨ 결과대로 없음.
- **의도된 변경 ② FB-40 ⓒ 전후**: `preview_store.is_valid_preview_id` — 전: `_PREVIEW_ID_RE.match`(끝 개행 id `"pv\n"` = True · `find` = None · `save`는 Windows에서 파일명 OSError → 경고 로그 + None · HTTP 404 `NOT_FOUND`) · 후: `fullmatch`(False · `save`는 경고 없이 None · **HTTP 응답은 종전과 같은 404 `NOT_FOUND`**). 함수명은 `is_valid_preview_id`(§7.3 P10의 `is_validate_…`는 오기 — PR-J에서 정정). `_HASH12_RE.match` 2곳은 범위 밖 — 같은 위험 없음(해시 조각 판별).
- **무변 정비**
  - FB-55 ⓔ: `jobs/_prompting.py` `SOURCE_BLOCK_HEADER = "\n\n## 원본 출처\n"` 1개 · `jobs/regenerate.py`·`jobs/explain.py`가 `prompting.SOURCE_BLOCK_HEADER + source_note` — 운영 코드의 리터럴 **1곳**(Grep) · 골든 diff 0.
  - FB-49(주석만 · 개명 없음) **4곳**: `fetchers/base.py` `ExamEntry.exam_ref` · `fetch_service.py` 회차 dict의 `"exam_ref"` · `import_run_service.py` `fetch_summary(exam_ref)`(§7.1 ⑩ — 등재 시점 `:818` → 현행 `:1238`) · `jobs/fetch.py`의 `job["_exam_ref"]` 사용처(`adapter.fetch_exam(...)` 호출 위) — "사이트 게시물 키(어댑터가 쓰는 회차 식별자) — `documents.exam_ref`(시험 식별)와 무관".
  - 단계 ⑤ `_safe_name`: 3곳(`storage_paths` · `import_service.py:121` · `improve_service.py:202`) **본문 동치**(`Path(name).name` → `\`·`/` → `_` → `strip()` → `or "source"` — import_service만 2문장으로 나눠 쓰고 docstring 있음) · 기존 테스트의 `_safe_name` 직접 참조·패치 **0**(Grep) → 두 정의를 삭제하고 `storage_paths._safe_name(` 접두로 통합(**정의 3 → 1**).
  - **통합하지 않은 헬퍼와 차이**: `_estimate_usage` 3곳(P8) — `answer_key_service.py:98`(`extract_available·extracted_chars·byte_size` 3인자 · 추출 불가 시 `byte_size // 6` · `assumed=True`) · `applied_exam_service.py:155`(`total_chars` 1인자 · `assumed=False` 고정) · `improve_service.py:812`(`total_chars, *, assumed=False`) — 공통 산식은 `max(int(chars / 1.5), 1)` 1줄뿐이고 시그니처·반환 필드가 서로 달라 통합하지 않음(`answer_key_service._estimate_usage` 직접 호출 테스트 2건 무수정 유지). `_validate_blocks_shape` 2곳(P9 · PR-I 몫 — `routers/notes.py:44`와 `document_service.py:74`는 로직 동치 · 오류 문구 "노트 내용…"/"문서 내용…"이 달라 통합 안 함). `_find_claude_executable` 정의 **1곳**(`llm_engine_service.py:234`) 확인.
- **V-2 신규 테스트 N = 30**(`test_convert_split.py`): FB-56 ⓐ 5(판별 실패 뒤 `convert_tmp` 0 · 실패 수집 `tmp_path` 없음 · 정리 목록 선등록 · 성공 경로 0 + `_PENDING_TMP` 0 · 중복 경로 삭제 무해) · FB-40 ⓒ 16(유효 id 4 · 끝 개행·비정상 10 · `save` 경고 소멸·`find` None 1 · 개행 id 요청 = 없는 id와 같은 404 `NOT_FOUND` 1) · FB-55 ⓔ 1 · `_safe_name` 8(동작 7 + 정의 1곳 1). 변이 확인: 수정 2건을 되돌리면 5건 실패(FB-56 3 · FB-40 2) — 새 동작을 실제로 가른다.
- **게이트**: `-Full` **1696 passed**(1666 + 30 · 실패 0) · `invariant-scan` **PASS**(기준선 diff 0 · fs-mutate 신규 일치 0) · 골든 diff 0 · 기존 테스트 파일 diff **0** · `## 원본 출처` 리터럴 운영 코드 1곳 · FB-49 주석 4곳 · `frontend/**`·`prompts/**`·`alembic/**`·`models`·`schemas/**` diff 0.
- **판정 필요**: 없음.

### 7.11 PR-I note_service (2026-12-09 · 브랜치 `stage-71i-note-service`)

- **커밋**: `05dc8bb`(운영 이동 + T1 1줄) · 이 소절(문서)이 마지막 커밋.
- **옮긴 헬퍼·상수(본문 그대로)** → `services/note_service.py`: 상수 `TITLE_MAX_LEN`·`CONTENT_MAX_LEN`·`BLOCKS_SERIALIZED_MAX_LEN`·`EXCERPT_LEN` · 헬퍼 11(`_err`·`_check_title`·`_validate_blocks_shape`·`_check_size`·`_projection_required`·`_make_excerpt`·`_to_note_out`·`_to_list_item`·`_duplicate_title`·`_get_note_or_404`·`_list_notes`). 서비스는 `NoteOut`/`NoteListItem` 응답 모델을 반환한다(`_to_note_out`·`_to_list_item`이 서비스로 가므로 본문 변화가 가장 적은 쪽).
- **신설 서비스 함수(엔드포인트당 1개 · 엔드포인트 본문 문장 무변)**: `list_notes`(= `_list_notes` 위임 — `(items, total)` 반환 · `Page`는 라우터가 만든다) · `create_note` · `get_note` · `update_note` · `delete_note` · `restore_note` · `duplicate_note`. 라우터 함수 본문 = 서비스 호출(+ `list_notes`의 `Page[NoteListItem]` 응답 변환).
- **줄 수**: `routers/notes.py` 276 → **64** · `services/note_service.py` **257**(신설). `routers/notes.py`의 `db.`·`select(`·`query(` 잔존 Grep: 서비스 호출 인자 `db`·`Depends(get_db)`·`db: Session` 시그니처 외 **0**(DB 질의·검증 로직 0 — DoD 8).
- **커밋 경계 대조**: 이동 전 → 후가 같다 — `create_note`: 검증 3종 통과 후 `db.add` → `db.commit()` → `db.refresh` · `update_note`: 검증/대입 후 `db.commit()` 1회 · `delete_note`·`restore_note`: 상태가 바뀔 때만 `db.commit()`(재삭제·이미 활성 = 커밋 0) · `duplicate_note`: `db.add` → `db.commit()` · 조회·목록: 커밋 0. 호출 주체만 라우터 → 서비스(요청 스코프 `db` 세션을 그대로 받음). 오류 문구·`reason`·상태 코드·소프트 삭제·페이지네이션 무변.
- **통합하지 않은 `_validate_blocks_shape`**(P9 · 정의 수 2 유지): `note_service._validate_blocks_shape`(오류 = `_err("blocks_invalid", "노트 내용을 저장할 수 없습니다(형식 오류) — …")`) vs `document_service._validate_blocks_shape`(오류 = `_blocks_invalid_error()` → "문서 내용을 저장할 수 없습니다(형식 오류) — …") — 검증 로직(객체·`version` 정수(bool 제외·≥1)·`blocks` 배열)은 같고 **메시지의 "노트"/"문서"만 다르다**(둘 다 `detail.reason="blocks_invalid"` · 422). 합치면 한쪽 문구가 바뀌므로 통합 금지.
- **참조 이전**: `routers/trash.py` — `from routers.notes import _list_notes` → `from services import note_service` + `note_service._list_notes(`(**`routers.notes` import 0**) · `services/trash_service.py` 머리 주석 포인터 · 테스트 수정 = `test_notes_duplicate.py:20` import 1줄(T1: `from services.note_service import _duplicate_title, TITLE_MAX_LEN`)뿐. PR-A 특성 파일(`test_note_service_characterization.py` 40건)·`test_trash.py`는 **무수정 통과**. (`schemas/note.py` 머리 주석의 "routers/notes.py에서 수행" 문구는 소유 밖(`schemas/**` 변경 금지)이라 그대로 — 주석 포인터만 낡음.)
- **게이트**: `-Full` **1696 passed · 0 failed** · `invariant-scan` **PASS**(기준선 diff 0) · **`/openapi.json` 비교**: 이 작업 시작 전(PR-H 커밋 상태)과 작업 뒤를 프로세스 내 `main.app.openapi()`(정렬 JSON, 경로 123)로 떠서 **diff 0**(`cmp` 동일) · `frontend/**`·`prompts/**`·`alembic/**`·`models`·`schemas/**`·`main.py` diff 0 · 서버 구동 0.
- **판정 필요**: 없음.

### 7.12 V-5·V-6 스모크 (2026-12-09 · 브랜치 `stage-71i-note-service` 구현 PR-I 직후 · 코드·테스트 수정 0)

공통: 스크립트·임시 DB·덤프는 전부 스크래치패드(저장소 밖). 저장소의 `study.db`·`sources/`·`convert_tmp/`·`import/`·`improve/`는 쓰지 않는다 — 잡 경로 상수(`storage_paths`·`import_service.SOURCES_DIR`·`preview_store`·`improve_service`)와 `database.engine/SessionLocal`·`jobs.convert.SessionLocal`·`llm_runner.SessionLocal`·`import_run_service._session_factory`를 임시 경로·임시 DB로 패치했고, 각 스크립트 끝에서 `git status --short` = **빈 출력**을 확인했다. **서버·리스너 신설 0**(`TestClient`·직접 호출뿐 — 포트를 연 프로세스 없음). 기준 비교 코드 = 커밋 `564d730`(main · stage-71 편성 직후)을 `git archive 564d730 backend | tar -x -C <스크래치>/pre`로 풀어 사용(워크트리·브랜치 전환 0).

| 항목 | 결과 | 방법 · 수치 |
|---|---|---|
| **V-5 ⓘ** `/openapi.json` 전후 | **PASS** | 옛 `backend/`(`564d730`)와 현재 `backend/`를 각각 `sys.path`에 올려 `main.app.openapi()`를 정렬 JSON(`sort_keys`)으로 덤프 → `cmp` **diff 0** · 경로 **123** · 스키마 **248** 동일 |
| **V-5 ⓙ** 가짜 엔진 `convert` 잡 1건 | **PASS** | 실행기 본체 `llm_runner.run_claude_cli`만 가짜(훅 `on_activity` 2회 호출 — 진짜 `job_runner.touch_activity` 경로) · 어댑터·`_dispatch_engine_call`·`_run_llm_with_fallback`·`jobs/convert._do_convert`·`create_preview`·`job_runner` 워커 스레드는 진짜. `start_convert_job` → `get_convert_job` 폴링 → **0.06s에 `done`** · 응답 키 집합 = `{job_id, status, result_preview_id, notes, error, error_info, progress}`(7) · `progress` 키 = `{phase, detail, elapsed_ms, eta_ms, last_activity_at, usage}` · `result_preview_id` 발급 · 가짜 엔진 호출 **1회** · 종료 뒤 격리 `convert_tmp` 파일 **0** · 잡 레코드 키 **37**(기본 33 + convert 추가 4) · 핸들러 등록 10 · 구독 순서 `['improve_service', 'import_run_service']` |
| **V-5 ⓚ** v2.08.1 형식 `queued` 행 기동 복구 | **PASS** | 빈 임시 DB에 `alembic upgrade head` → `jobs`에 `queued` 행 1개(kind `convert`, 재투입 가능) 삽입. `payload_json`은 **옛 코드(`564d730`)의 `job_store.serialize_payload(requeueable=True)`로 생성**(키 18개: `_category_path`·`_engine`·`_engine_requested`·`_fallback_used`·`_input_size`·`_label`·`_model`·`_notes`·`_run_label`·`_skip_source_save`·`_source_filename`·`_split_chunk_ids`·`_split_chunk_index`·`_split_id`·`_timeout`·`_tmp_path`·`_url`·`document_id`) · 현재 코드로 `job_recovery.install()` → `recover_on_startup()`(= lifespan 순서) → 요약 `requeued=['cvt_oldfmt01']` → 진짜 워커가 가짜 엔진으로 실행 → **`done`**(`result_preview_id` 발급) · 잡 레코드 키 **37 = 옛 `start_convert_job` 레코드 키 37 = 옛 `rebuild_job_record` 키 37**(집합 동일) · 새 `jobs_base.rebuild_job_record` 키도 옛과 동일 · DB 행 `done`·`result_json` 있음·`error_json` NULL · 임시 원본 파일 정리됨(`convert_tmp` 0) · 가짜 엔진 호출 1회 |
| **V-6** 실 엔진 1회 | **PASS** | `llm_runner._run_llm_with_fallback(…, fallback=False)`(디스패치 → `_run_claude_cli_streaming` 어댑터 → 실제 `claude.exe` — `C:\Users\TwT\.local\bin\claude.exe`) 최소 프롬프트 "OK 한 단어만 답하라" **1회**(재시도·폴백 0) → 응답 `'OK'` · 소요 **1.98s** · 예외 없음(= 종료 코드 정상 — 실행기가 비정상 종료를 `ClaudeCliError`로 올린다) · 사용량 `input 2 / output 4 tokens`(`cost_usd` 보고됨) · 잡 레코드 `_last_activity_at` 갱신(훅 경로 실증) · 엔진 `claude-cli` · `fallback_used=False` |

- **FAIL·생략 0.** 판정 필요 없음.

### 7.13 완료 요약 (2026-12-09 · PR-J 문서)

- 구현 PR 9개 전부 main 머지 · 각 PR CI `backend`·`frontend` 2잡 통과(V-7). V-5·V-6은 §3에 "메인 세션" 항목으로 적혀 있으나 **실행은 backend-dev 위임**(프로세스 내 · 서버·리스너 0) — 결과 정본 = §7.12.
- §2 본문은 고치지 않았다 — §2와 어긋나는 확정은 §7.3(P1~P11)·§7.9(P12·P13)가 우선한다. 이 PR에서 고친 본문은 §7.3 P10의 함수명 오기 1곳(`is_valid_preview_id`)뿐.

**PR 표**

| PR | 번호 | 내용 | `-Full` 통과 수 | 기록 |
|---|---|---|---|---|
| A | #171 | 특성 고정(운영 코드 0줄) — 신설 2파일 157건 | 1509 → **1666** | §7.2 |
| B | #172 | 잎 5 추출(`fetch_source`·`format_detect`·`llm_output`·`category_path`·`storage_paths`) | 1666 | §7.4 |
| C | #173 | 디스패치·폴백·엔진 실패 처리 → `llm_runner`(실행기 어댑터 3종은 이동 — P1) | 1666 | §7.5 |
| D | #174 | `services/jobs/` 뼈대 + `job_label` 2함수 → `job_runner` + 불변 검사 기준선 자리 이동 | 1666 | §7.6 |
| E | #175 | kind 이동 1 — `convert`·`fetch`·`regenerate`·`explain`·`explain_extra` | 1666 | §7.7 |
| F | #176 | kind 이동 2 — `answer_key`·`applied_exam`·`improve_proposal`·`improve_regression`·`split_analyze` + 역방향 지연 import 정리 | 1666 | §7.8 |
| G | #177 | V-R4 이음매 제거 · **`convert_service.py` 삭제** | 1666 | §7.9 |
| H | #178 | 동승 정비 — FB-56ⓐ · FB-40ⓒ · FB-55ⓔ · FB-49 주석 · `_safe_name` 통합 + 새 동작 테스트 30건 | 1666 → **1696** | §7.10 |
| I | #179 | `routers/notes.py` → `services/note_service.py` | 1696 | §7.11 |
| J | #180 | 문서 — 이 지시서 · `v3.plan.md` · 설계 포인터 정정 15곳(Design v1.90 → v1.91) · 마스터 계획 §15 R52 포인터 1곳(Draft v0.74 → v0.75) · CHANGELOG · stage-index · backlog · 별지 §13(완료 추기 4 + FB-58 등재) · 검토 결과 §7.14 | 코드 0 | 이 소절 |

**DoD 충족 근거**(§5 — 수치 정본은 가리킨 소절)

| DoD | 판정 | 근거 |
|---|---|---|
| 1 외부 계약 무변 | 충족 | 기준선 1509 + 특성 N1 157 전건 통과(§7.1 ① · §7.2) · 기존 테스트 diff = T1~T5뿐(PR별 T 분류 표 §7.4~§7.9 · PR-H 기존 파일 수정 0 · PR-I T1 1줄) · `/openapi.json` 전후 diff 0 — 경로 123(§7.12 V-5 ⓘ) |
| 2 G2 ① 분할 | 충족 | `convert_service.py` 부재 · `backend/**/*.py` `convert_service` 0건 · 분할 산출 모듈 1,000줄 초과 0 · kind 400줄 초과 0(§7.9 Grep 표·줄 수 표 · §7.11 `note_service` 257 · `job_runner.py`는 판정 대상 밖 — P12 · §7.9 줄 수 표는 PR-G 시점 값 — **PR-H 뒤 현행** `jobs/fetch.py` 232 → 235 · `jobs/_prompting.py` 214 → 217 · 그 밖 무변) |
| 3 G2 ② 호출 경로 1곳 | 충족 | 실행기 본체 호출이 `llm_runner.py`에만 · `_dispatch_engine_call` 정의 1곳(§7.9 Grep 표 · 어댑터 3종의 정식 경계 승격 = §7.3 P1) |
| 4 G2 ③ 지연 import ≤ 5 | 충족 | 14 → **4** — 잔여 `파일:라인`과 쌍별 사유(§7.8 · §7.9 Grep 표) · PR-H 뒤 현행 줄 = `applied_exam_service.py:232` · `improve_service.py:864·966` · `jobs/split_analyze.py:20` |
| 5 의존 방향 | 충족 | `job_runner` = 표준 라이브러리 + `exceptions` · `llm_runner` → `services.jobs` 0 · kind ↔ kind 0 · 잎의 허용 예외 2건(`format_detect` → `import_service` P4 · `llm_output` → `llm_runner` P6)(§7.9 Grep 표) |
| 6 이음매 0 | 충족 | `V-R4` 0 · `_ConvertServiceModule` 0 · `register_handler(` 10 = `jobs/__init__.py` 1파일 · `_source_bytes`는 "키가 없다"를 단언하는 테스트 3줄만 잔존(대입·사용 0 — P13)(§7.9) · 정식 경계로 남긴 것 = `configure(cleanup·classify_failure)` · `configure(store)` · `wake=` 인자(P3) · 실행기 어댑터 3종(P1) |
| 7 동승 | 충족 | FB-56ⓐ · FB-40ⓒ V-2 통과(변이 확인 포함) · FB-55ⓔ 리터럴 운영 코드 1곳 + 골든 diff 0 · FB-49 주석 4곳(§7.10) |
| 8 단계 ⑤⑥ | 충족 | `routers/notes.py` DB 질의·검증 로직 0(276 → 64줄) · `routers/trash.py`의 `routers.notes` import 0(§7.11) · `_safe_name` 정의 3 → 1 · 통합하지 않은 `_estimate_usage` 3(P8)·`_validate_blocks_shape` 2(P9)의 차이(§7.10 · §7.11) |
| 9 게이트 | 충족 | `-Full` **1696 passed** · 실패 0 · `invariant-scan` PASS(기준선 diff = PR-D 자리 이동뿐 — §7.6) · PR-A~I CI 2잡 통과 · PR-J = #180 CI 2잡 · 골든 diff 0 · `frontend/**`·`prompts/**`·매뉴얼 diff 0 |

- **의도된 동작 변경 3건**(§2 A · P10 정정 반영): ① fetch 파일 모드에서 형식 판별이 실패해도 임시 파일이 잡 종료 때 지워진다(종전 = 다음 기동 청소까지 1개 잔류) ② preview id 검증이 문자열 전체 일치 — 끝 개행 id는 `is_valid_preview_id` False(HTTP 응답은 종전과 같은 404) ③ 서버 로그의 로거 이름이 옮겨 간 모듈 이름으로.
- **사용자 확인 항목**: 없음(§5).
- **잔여(이 stage가 닫지 않은 것 — 등록부 정본)**: FB-40 ⓕ · FB-49 개명(V3-13 재론) · FB-57 ⓐ~ⓓ · FB-34.
- **범위 밖 발견**: **FB-58**(별지 §13 · `backlog.md` §2 — 낡은 위치 포인터·주석 정비 + fetch 임시 파일 중복 목록 · 미편성).
- **검토 결과**: **통과 — 치명 0 · 중요 0 · 경미 4**(stage-reviewer · Opus · 2026-12-09 · 재검토 0회) — §7.14.
- **발행**: 2026-12-09 · v2.08.2 · stage-71 단독 · release PR(`release/v2.08.2`) — `VERSION` 2.08.2 · tag `v2.08.2` · 이 문서 archive 이동 · 사용자 확인 항목 0(발행 뒤 확인 항목 없음)

### 7.14 검토 (stage-reviewer · Opus · 2026-12-09 · 기준 커밋 `7599c1f` ↔ `564d730`)

- **판정: 통과 — 치명 0 · 중요 0 · 경미 4**(재검토 0회). DoD 1~8 = 실행으로 충족 확인 · DoD 9 = 코드 부분 충족(PR-J CI = #180). 의도된 변경 3건 밖의 동작 차이는 운영 경로에서 발견 0.
- **검토자가 독립 재현한 것**
  - `-Full` **1696 passed**(옛 코드 수집 1509 + 157 + 30 — 감소 0) · `invariant-scan` PASS · PR #171~#179 CI 2잡 SUCCESS.
  - `/openapi.json` 옛·새 `cmp` 동일(경로 123 · 스키마 248).
  - 옛 `convert_service.py` 최상위 이름 **183개 AST 전수 대조**: 본문 동일 92 · 접두·정본 이름만 다른 것 52 · 차이 7 · 사라진 34(92 + 52 + 7 + 34 = 185 — 합계가 183과 2 어긋난다 · 검토 보고 수치 그대로 옮김). 차이 7 = 전부 승인된 변경 — `has_active_jobs`의 `jobs` 인자 제거 · `_do_fetch`·`start_fetch_job`(registry 최상위 승격 · FB-49 주석 · FB-56ⓐ) · 빌더 2(FB-55ⓔ 상수) · split_analyze 2(`_split_service()` 접근 지점). 사라진 34 = V-R4 재수출·어댑터 + P7 2종.
  - 기존 테스트 `-U0` diff **663 hunk** 전부 T1~T5 범위(단언식·기대값 변경 0) · PR-A 특성 2파일을 옛 코드에 붙여 157 passed.
  - FB-56ⓐ 변이 검증(2줄 되돌리면 3건 실패).
  - 진입 모듈별 등록 10·구독 순서 옛·새 동일(`main` · `job_recovery` · `backup_service` · `split_service` · `answer_key_service` · 라우터).
- **검토자가 재현하지 않은 것**: V-5 ⓙⓚ · V-6(§7.12 구현자 기록에 의존).
- **경미 4건과 처분**

| # | 내용 | 처분 |
|---|---|---|
| ① | 낡은 주석 2곳 — `job_runner.py:33`(`cs._QUEUE` 재수출 호환) · `jobs/_base.py:64` 절 머리("핸들러 등록 … PR-B 임시") | FB-58 ⓒ 등재 |
| ② | fetch 성공 경로에서 같은 경로가 `_tmp_path`·`_extra_tmp_paths` 두 목록에 실려, 삭제가 OSError로 실패하는 드문 경우 경고 로그가 2번 남을 수 있다(코드 추론 · 미재현 · 삭제 자체는 무해 — `_PENDING_TMP` 중복 0) | FB-58 ⓓ 등재 |
| ③ | 이 문서의 정확도 3곳 — ⓐ §7.9 "서비스 단독 import는 종전대로 핸들러 0": `trash_service`·`upload_service`(·`routers.trash`) 단독 import는 옛 코드에서 10을 등록했고 지금은 0(운영 진입점 `main`은 옛·새 모두 10 — 운영 영향 0) ⓑ 지연 import 줄 번호 `improve_service.py:869·971` → 현행 `:864·966`(PR-H 뒤 변동) ⓒ 줄 수 `jobs/fetch.py` 232 → 235 · `_prompting.py` 214 → 217(PR-H 뒤) | **PR-J에서 정정** — ⓐ §7.9 해당 문장 · ⓑ §7.9 Grep 표 주기 + §7.13 DoD 4 + `v3.plan.md` §2 G2 추기 · ⓒ §7.13 DoD 2("PR-H 뒤 현행" 표기 — PR별 기록의 그 시점 수치는 그대로) |
| ④ | 코드 밖 낡은 위치 포인터 — `.gitignore:9`(`convert_service.CONVERT_TMP_DIR`) · `frontend/src/components/CategoryPathField.tsx:11`(`convert_service.normalize_category_path`) · `backend/schemas/note.py` 머리 주석("routers/notes.py에서 수행") | FB-58 ⓑ 등재 |

- 문서 에이전트 발견(같은 FB-58에 등재): ⓐ `capture.plan.md`·`stage-54-capture-slice-1.plan.md`의 `convert_service` 포인터 각 3건(stage-54 착수 전 정정 필요) · ⓔ `upload_service.py:17` `SOURCES_IMAGES_DIR` 이름 복사.
