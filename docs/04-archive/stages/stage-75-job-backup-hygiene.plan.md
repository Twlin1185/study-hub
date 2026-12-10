# Stage 75 — 잡·백업 계열 백엔드 정비: 호출 시점 참조 전환 · 픽스처 대기 조건 · fetch 임시 경로 중복 · 낡은 주석·포인터 (v2.0.x · 사소)

> 상태: **완료(2026-12-11 · 번호 재부여 = stage-74 → stage-75 · §7.6 · 검토 통과 · **v2.09.4 발행 2026-12-11**(구현 PR #198 머지 · release PR · tag `v2.09.4`))** — 구현 `c2ecb39` · 전체 테스트 1697 passed · 실패 0(main 병합 뒤 1723 passed · 실패 0) · Opus 검토 통과(치명 0 · 중요 0 · 경미 1 정정) · 범위 밖 발견 → FB-62 · 경위 = §7. (편성 당시:) 착수 전 — 편성 2026-12-11 · 번호 74 · 기준 = main `cf52932`(v2.09.2) · 선행 0 · 진행 중 stage 0(stage-54 캡처는 착수 전 보류 그대로 — 이 편성은 그 지시서의 낡은 포인터만 정정했다 · §3 D-1) · **사용자 확정 대기 0** — §2는 위임 판정을 근거와 함께 확정(이견 시 해당 규약만 교체) · 사용자 확인 항목 0(사용자 체감 0).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기·문서·운영 정비"): 백엔드 모듈 참조 방식 2곳(호출 시점 조회 — 운영 동작 무변) · fetch 정리 목록 중복 1곳(드문 경고 로그 2회 → 1회) · 주석 3곳 · 테스트 7파일 정비 · 계획 문서 포인터 정정. 새 기능 표면 0 · DDL 0 · API 0 · 응답 스키마 0 · settings 키 0 · 프론트 0 · 신규 의존 0 · 퇴역 0. → 산출 버전 = 규약 ② PP+1 = **v2.09.4 예정**(완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0.
> 생성 경위: `backlog.md` §2 **FB-57**(별지 `editor-v2.plan.md` §13 — stage-71 편성 등재 · 권고 "ⓑⓒ = 다음 잡·백업 계열 stage 동승(테스트 로직 수정 동반)") ⓑⓒ + **FB-58**(별지 §13 — stage-71 검토 등재 · 권고 "ⓐ stage-54 착수 전 정정 · ⓒⓓ 다음 잡 계열 백엔드 stage 동승(ⓓ는 새 동작 테스트 1건) · ⓔ FB-57과 묶어 재론") 잔여 ⓐⓒⓓⓔ 전건(ⓑ = stage-73 완료). 사용자 위임("알잘딱" — 결정 불요 항목만). 잔여로 남기는 것: FB-57 ⓐⓓ(§4).
> 정본 포인터: 잡 러너·2레인 = 설계 api §4.37(`[S70]` ⑤ 2레인 · ⑦ 백업·복원 · ⑧ 임시 파일 · 끝 "구현 앵커(실측)" `[S71]` 현행 위치 표) · 백업 복원 = §4.10(무변) · 이미지 업로드 = §4.27(무변 — `storage_paths.SOURCES_IMAGES_DIR` 재사용 명기 그대로) · 호출 시점 조회 선례 = `backend/services/trash_service.py:9-13`(docstring 사유)·`:51-52`(`_images_dir`) · `backend/services/job_recovery.py:47-50`(`_jobs_table_exists` — `database.engine` 호출 시점 조회) · 두 레인 유휴 대기 선례 = `backend/tests/test_job_lanes.py:121-127`(`lab` 픽스처) · fetch 정리 목록 = FB-56 ⓐ(stage-71 §2 G — 판별 전 등재) · 불변 규칙 4(`sources/` 불변 — 무접촉)·7(sm2 무접촉)·9·10 · 서버 구동 0(테스트만).

## 1. 범위 (코드 실측 2026-12-11 — main `cf52932`)

| 대상 ID(등록부/출처) | 성격 | 요지 | 현행 코드 실측(Grep 근거) |
|---|---|---|---|
| FB-57 ⓑ(backlog §2 · 별지 §13) | 정비(코드·테스트) | `backup_service`가 `engine`을 import 시점에 묶어, 테스트가 `database.engine`과 별도로 `backup_service.engine`을 패치해야 한다 | `backend/services/backup_service.py:18` `from database import BASE_DIR, DB_PATH, engine` · 사용 = `:168` `engine.dispose()` · `:169` `engine.connect()` 2곳뿐 · 비테스트 코드에서 `database`의 `engine`을 이름 복사하는 곳 = 이 1곳(Grep `^from database import` — 나머지는 `get_db`·`SessionLocal`·`BASE_DIR`·`Base`) · **테스트 패치 4곳**(편성 지시는 2곳 — Grep으로 2곳 추가 발견): `backend/tests/test_integrity_guards.py:177`(`_EngineStub()`) · `backend/tests/test_security_guards.py:66`(`_EngineStub()`) · `backend/tests/test_job_recovery.py:552`(`live_engine` — `:553`이 같은 값으로 `database.engine`도 패치) · `:583`(`live_engine` — `database` 패치 없음) · conftest는 이미 `database.engine`을 패치(`backend/tests/conftest.py:224`·`:241`) |
| FB-57 ⓒ(같음) | 정비(테스트) | `jr` 픽스처 정리 대기가 bulk 레인 표지만 본다 — interactive 레인 잡이 핸들러에서 놓여나는 중이면 끝까지 기다리지 않고 정리한다 | `backend/tests/test_job_recovery.py:181-197` `jr` · `:195` `_wait_until(lambda: job_runner.CURRENT_JOB_ID is None and job_runner.QUEUE.empty(), timeout=5)` · 레인 표지 = `backend/services/job_runner.py:36-37`(`QUEUE`·`IQUEUE`)·`:48-49`(`CURRENT_JOB_ID`·`ICURRENT_JOB_ID`) · 이 파일은 interactive kind도 시드한다(예 `:534` `jr.seed("explain", …)`) · 선례 = `test_job_lanes.py:121-127`(4항 대기) |
| FB-58 ⓐ(backlog §2 · 별지 §13) | 문서 | 착수 전 캡처 문서가 소멸한 `convert_service.py`를 가리킨다 | `docs/01-plan/capture.plan.md` §2 표 3행(`:20` CLI 프롬프트·API 이미지 블록 · `:21` 잡 큐 · `:22` JSON 검증(`:855~898` 약식 표기) · `:23` URL 50MB 상한) + §7 ④ `_process_job` · `docs/01-plan/stage-54-capture-slice-1.plan.md` §1 표 `:12`·`:13` · B-4 `:41` — 현행 대상 실재 확인(Grep): `services/format_detect.py:113` `_detect_image_magic` · `services/storage_paths.py:16` `SOURCES_DIR` · `services/job_runner.py:27` `JOB_TTL`·`:635` `ensure_worker`·`:654` `worker_loop`·`:736` `process_job`·`:859` `cancel`·`:989` `job_ref`·`:1014` `job_list_item`·`:242` `register_handler` · `services/jobs/_prompting.py:31` `_api_content_blocks_for_file`·`:77` `_build_convert_prompt_cli` · `prompts/attach.convert.cli_path.md` · `services/llm_output.py:47·59·77` · `services/fetch_source.py:18` `MAX_DOWNLOAD_BYTES` · `services/jobs/convert.py:23` `_do_convert` — **편성 시 정정 완료(§3 D-1)** |
| FB-58 ⓒ(같음) | 주석 | 재수출 제거 뒤 남은 주석 · 실제 내용과 다른 절 머리 | `backend/services/job_runner.py:33` 끝 "(`cs._QUEUE` = bulk 큐 재수출 호환)" — 백엔드에 `_QUEUE` 재수출 0(Grep) · `backend/services/jobs/_base.py:63-65` 절 머리 "job_runner 배선 — 실패 분류 주입 · 핸들러 등록(늦은 결합) · 훅 콜백(PR-B 임시)" — 그 아래(`:66`~끝 `:257`) 실제 내용 = `_cleanup_job_tmp`·`_read_job_source`·`_loads_json`·`rebuild_job_record`·`sweep_convert_tmp`·`_ensure_cli_recoded_tmp`·`_resolve_engine_and_model`·`_new_job_base`·`_run_text_prompt` · 실패 분류(`_classify_job_failure`)는 절 머리 **위**(`:35`) · 주입 2종·핸들러 등록 = `services/jobs/__init__.py:23`·`:30-46` · **같은 사실(동승)**: `backend/tests/test_job_lanes.py:141` `assert job_runner.QUEUE is job_runner.QUEUE and …  # \`_QUEUE\` = bulk 큐`(앞 절반은 항진식 — 재수출 제거 뒤 남은 흔적) |
| FB-58 ⓓ(같음) | 정비(코드·테스트) | fetch 파일 모드 성공 시 같은 임시 경로가 `_tmp_path`·`_extra_tmp_paths` 두 목록에 실려, 삭제가 `OSError`로 실패하는 드문 경우 경고 로그가 2번 남을 수 있다(코드 추론 — 미재현 · 삭제는 `unlink(missing_ok=True)`라 무해) | `backend/services/jobs/fetch.py:98-100`(판별 전 `_extra_tmp_paths` 등재 — FB-56 ⓐ) · `:107-114`(잠금 안 `:110` `_tmp_path` 기록) · 합류 지점 `backend/services/job_runner.py:96-101` `_job_tmp_paths`(두 목록 단순 연결) → `release_tmp`(`:104`)·`active_tmp_paths`(`:358`) · 삭제 콜백 `services/jobs/_base.py:66-82`(실패 경로마다 경고 1줄) · `_extra_tmp_paths` 추가 지점 3곳 중 `_tmp_path`와 같은 경로를 올리는 곳 = fetch 1곳뿐(`_base.py:180` cp949 재인코딩은 `utf8_` 접두 별도 파일 · `jobs/improve_regression.py:89`는 `_tmp_path` 미기록) · 현행 동작을 고정한 단언 = `backend/tests/test_convert_split.py:122` `assert job["_tmp_path"] in job["_extra_tmp_paths"]` |
| FB-58 ⓔ(같음) | 정비(코드·테스트) | `upload_service`가 `SOURCES_IMAGES_DIR` 이름을 import 시점에 복사 → 테스트가 `storage_paths`와 별도로 패치 | `backend/services/upload_service.py:17` `from services.storage_paths import SOURCES_IMAGES_DIR` · 사용 `:161-164`(`_store_image` 3곳) · 테스트 패치 2곳(편성 지시는 conftest 1곳 — Grep으로 1곳 추가 발견): `backend/tests/conftest.py:198`(+ 머리 docstring `:9-10` · 주석 `:187-188`) · `backend/tests/test_uploads.py:31`(`isolated_images_dir` 픽스처) · 선례 `services/trash_service.py:9-13`(docstring이 "upload_service.py가 겪은 함정"으로 이 문제를 명시)·`:51-52` · 같은 상수를 이미 호출 시점에 읽는 곳 = `services/jobs/fetch.py:31`·`:47` |

**DDL 0 · API 0 · 응답 스키마 0 · settings 키 0 · 프론트 0 · 신규 의존 0 · 운영 동작 변화 = FB-58 ⓓ의 경고 로그 중복 해소 1건뿐.** 백엔드 diff 예상 = `services/` 6파일(`backup_service.py`·`job_runner.py`·`jobs/_base.py`·`jobs/fetch.py`·`upload_service.py`·`trash_service.py` docstring 1구) · `tests/` 7파일(`conftest.py`·`test_job_recovery.py`·`test_integrity_guards.py`·`test_security_guards.py`·`test_uploads.py`·`test_convert_split.py`·`test_job_lanes.py`).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · 사용자 확정 대기 0)

### A. FB-57 ⓑ — `backup_service`는 `engine`을 호출 시점에 `database.engine`으로 읽는다

- `backup_service.py:18`을 `from database import BASE_DIR, DB_PATH` + `import database`로 나누고, `:168`·`:169`를 `database.engine.dispose()` · `with database.engine.connect() as verify_conn:`으로 바꾼다. 바로 위에 주석 1줄: "`engine`은 호출 시점에 `database.engine`으로 읽는다(테스트 격리 — conftest가 `database.engine`을 패치 · `job_recovery._jobs_table_exists`와 같은 방식)".
- **운영 동작 무변 근거**: 비테스트 코드에서 `database.engine`을 재대입하는 곳 0(Grep — 재대입은 테스트 `monkeypatch`뿐) → 운영에서는 종전과 같은 객체.
- **`BASE_DIR`·`DB_PATH`는 손대지 않는다**(판단 근거): `BASE_DIR`는 import 때 모듈 상수 `BACKUPS_DIR`·`SOURCES_DIR`(`:24-25`)를 만드는 데만 쓰이고 테스트는 그 파생 상수를 `backup_service`에 직접 패치한다(conftest `:194` + 개별 테스트) · `DB_PATH`는 테스트 6곳이 일관되게 `backup_service.DB_PATH`를 패치하고 `database.DB_PATH`를 패치하는 곳은 0이라 이중 패치 문제가 없다 — 그리고 `database.DB_PATH`는 conftest `run_alembic`(`:41-47`)의 "실 DB를 가리키면 중단" 안전 단언의 기준점이라 패치 대상으로 만들면 그 단언이 약해진다.
- 부수 이득: 앞으로 어떤 테스트가 `engine` 패치 없이 복원 끝(`:168`)까지 가도 운영 엔진이 아니라 conftest의 격리 엔진을 dispose·connect한다.

### B. FB-57 ⓑ — 테스트 패치 대상 4곳을 `database`로

| 파일:줄 | 종전 | 교체 |
|---|---|---|
| `tests/test_job_recovery.py:552` | `monkeypatch.setattr(backup_service, "engine", live_engine)` | **행 삭제**(`:553`이 이미 `monkeypatch.setattr(database, "engine", live_engine)`) |
| `tests/test_job_recovery.py:583` | `monkeypatch.setattr(backup_service, "engine", live_engine)` | `monkeypatch.setattr(database, "engine", live_engine)` |
| `tests/test_integrity_guards.py:177` | `monkeypatch.setattr(backup_service, "engine", _EngineStub())` | `monkeypatch.setattr(database, "engine", _EngineStub())` + 머리 `import database` 추가 |
| `tests/test_security_guards.py:66` | `monkeypatch.setattr(backup_service, "engine", _EngineStub())` | `monkeypatch.setattr(database, "engine", _EngineStub())` + 머리 `import database` 추가 |

- **누락은 즉시 드러난다**: 전환 뒤 `backup_service`에는 `engine` 속성이 없으므로 남은 `setattr(backup_service, "engine", …)`는 `monkeypatch` 기본(`raising=True`)으로 `AttributeError`가 난다.
- **스텁 2곳의 부수 영향(단언 영향 0)**: 스텁이 `database.engine`에 놓이면 복원 끝 `job_recovery.after_restore()` → `_jobs_table_exists()`(`job_recovery.py:50`)의 `inspect(스텁)`이 예외 → 그 함수 자신의 `except`가 `False` + 경고 로그 1줄. 종전(conftest 빈 가드 DB = `jobs` 표 없음 → `False`)과 **같은 가지**(`job_runner.clear_store()`)다. `test_security_guards`의 복원 호출은 id 가드에서 404라 `engine`에 닿지 않는다(방어용 스텁 그대로).
- `:583` 테스트는 `after_restore`를 예외 함수로 대체하므로 `database.engine` 패치의 추가 영향 0 · `:531` 테스트가 이미 같은 모양(`database.engine` = `live_engine`)으로 통과 중이라 `jr` 정리 순서 조건도 같다.

### C. FB-57 ⓒ — `jr` 픽스처는 두 레인이 모두 유휴일 때까지 기다린다

- `test_job_recovery.py:195`의 대기 조건을 `test_job_lanes.py:121-127` 선례와 같은 4항으로: `job_runner.CURRENT_JOB_ID is None and job_runner.ICURRENT_JOB_ID is None and job_runner.QUEUE.empty() and job_runner.IQUEUE.empty()`.
- `if fake.entered.is_set():` 조건 · `timeout=5` · 반환값 미단언(종전 그대로) · 이후 `simulate_process_death()`·`resume()` 순서 무변.

### D. FB-58 ⓓ — 정리 목록 중복은 **만드는 곳(fetch)에서 없앤다**

- **채택 ①(출처 제거)**: `jobs/fetch.py:107-114` 잠금 블록 안, `:110` `job["_tmp_path"] = str(tmp_path)`와 같은 블록에서 `job["_extra_tmp_paths"] = [p for p in (job.get("_extra_tmp_paths") or []) if p != str(tmp_path)]` 1줄 가산. `:99` 주석에 "판별 성공 시 같은 잠금 안에서 `_tmp_path`로 옮긴다(`[S75]` FB-58 ⓓ — 중복 0)" 1구 가산.
- **불채택 ②(소비처 중복 제거 — `job_runner._job_tmp_paths`에서 순서 보존 dedupe)**. 근거 1줄: 중복을 만드는 곳은 fetch 1곳뿐인데 ②는 10 kind 공용 경로(`release_tmp`·`active_tmp_paths`)와 특성 테스트가 고정한 공용 코어를 건드리고, 잡 레코드에는 중복이 그대로 남는다 — ①은 원인 지점 1줄로 끝나고 "임시 파일은 언제나 정확히 한 목록에" 불변식을 세운다.
- **FB-56 ⓐ 보장 유지**: 판별 전 = `_extra_tmp_paths`에만 · 판별 성공 기록 후 = `_tmp_path`에만 · 이동은 한 번의 `JOBS_LOCK` 안이라 어느 목록에도 없는 순간 0 → 판별 예외·취소 어느 시점에도 정리 대상에서 빠지지 않는다. cp949 재인코딩 tmp(`utf8_` 접두 · 다른 경로)는 필터에 걸리지 않는다. `_extra_tmp_paths`는 `job_store.RUNTIME_KEYS`(영속 제외 — `services/job_store.py:36-41`)라 저장 형식 영향 0.
- **테스트**: ① `test_convert_split.py:122`의 종전 동작 고정 단언을 `assert job["_tmp_path"] not in job["_extra_tmp_paths"]`로 뒤집고 주석을 "`[S75]` FB-58 ⓓ — 판별 성공 시 정리 목록이 `_tmp_path`로 옮겨진다(중복 0)"로 ② **새 동작 테스트 1건** `test_fetch_file_mode_success_cleanup_callback_gets_each_path_once` — `:112` 테스트와 같은 성공 경로 준비 + `monkeypatch.setattr(job_runner, "_CLEANUP", 기록용 래퍼)`(래퍼는 패치 전 원래 콜백에 위임하고 받은 경로 목록을 기록) → 이 잡의 정리 호출에서 받은 경로 목록에 임시 파일 경로가 **정확히 1회** · `len(paths) == len(set(paths))` · 정리 뒤 `_tmp_dir_files() == []`. ③ `:105-109`(판별 실패 시 `_extra_tmp_paths` 1건)·`:127`(`test_cleanup_with_duplicate_paths_is_harmless` — 삭제 콜백의 중복 내성은 별개 보장) **무변**.

### E. FB-58 ⓔ — `upload_service`는 `storage_paths.SOURCES_IMAGES_DIR`를 호출 시점에 읽는다

- `upload_service.py:16-17`을 `from services import format_detect, storage_paths`로 합치고, `_store_image`(`:154`) 첫머리에서 `images_dir = storage_paths.SOURCES_IMAGES_DIR`를 1회 읽어 `:161-164`의 3곳에 쓴다(한 호출 안에서는 같은 디렉터리). 주석 1줄: "호출 시점에 읽는다(테스트 격리 — `trash_service._images_dir`와 같은 이유)".
- 테스트: `conftest.py:198`(`(upload_service, "SOURCES_IMAGES_DIR")`) **행 삭제** → `dirs` 8 → 7 · `:187-188` 주석을 "`sources/images/` — `upload_service`·`trash_service`·`jobs/fetch`는 모두 `storage_paths.SOURCES_IMAGES_DIR`를 호출 시점에 읽는다(1행으로 충분 — FB-52 · FB-58 ⓔ)"로 · 머리 docstring `:9-10` "모듈 전역 디렉터리 상수 8개" → "7개" · "storage_paths/upload_service.SOURCES_IMAGES_DIR" → "storage_paths.SOURCES_IMAGES_DIR"(괄호 안 FB 번호는 유지) · `fixture import`의 `upload_service`가 쓰이지 않게 되면 제거.
- `test_uploads.py:31` → `monkeypatch.setattr(storage_paths, "SOURCES_IMAGES_DIR", images_dir)` + import에 `storage_paths` 추가(`upload_service`가 그 파일의 다른 곳에서 쓰이지 않으면 import 정리).
- `trash_service.py:13` docstring "`upload_service.py`가 겪은 함정과 동일" → "`upload_service.py`도 같은 이유로 호출 시점에 읽는다 — stage-75" (사실 갱신 1구 · 코드 무변).
- 운영 동작 무변 근거: `storage_paths.SOURCES_IMAGES_DIR`를 재대입하는 비테스트 코드 0(Grep).

### F. FB-58 ⓒ — 주석 문안(동작 무변)

| 파일:줄 | 종전 | 교체 |
|---|---|---|
| `services/job_runner.py:33` | `… 워커는 자기 큐에 든 잡을 kind와 무관하게 처리한다(\`cs._QUEUE\` = bulk 큐 재수출 호환).` | 괄호 삭제 — `… 워커는 자기 큐에 든 잡을 kind와 무관하게 처리한다.` |
| `services/jobs/_base.py:64` | `# job_runner 배선 — 실패 분류 주입 · 핸들러 등록(늦은 결합) · 훅 콜백(PR-B 임시)` | `# 임시 파일·잡 레코드 공용 — 정리 콜백(\`job_runner.configure(cleanup=…)\` 주입 대상)·기동 청소·cp949 재인코딩 tmp · 레코드 기본 모양·\`jobs\` 행 재구성·원본 읽기 · 엔진·모델 해석 · 텍스트 프롬프트 1회 호출 (주입 2종·핸들러 등록 배선 = \`services/jobs/__init__.py\`)` — 구현자가 `:66`~끝 실제 함수 목록과 대조 후 확정(목록이 다르면 실제에 맞춘다 · 1~2줄 이내) |
| `tests/test_job_lanes.py:141`(동승) | `assert job_runner.QUEUE is job_runner.QUEUE and job_runner.QUEUE is not job_runner.IQUEUE  # \`_QUEUE\` = bulk 큐` | `assert job_runner.QUEUE is not job_runner.IQUEUE  # bulk 큐 = job_runner.QUEUE뿐(재수출 제거 — stage-71)` — 항진식 절반만 제거(테스트 함수 이름은 유지 — 과거 문서의 이름 인용 보존) |

### G. FB-58 ⓐ — 편성에서 정정 완료(문서만)

- 방식: 종전 표기를 지우지 않고 현행 위치로 바꾼 뒤 `← [S75] 포인터 정정(2026-12-11): 종전 표기 …` 표식으로 보존(설계 문서의 `[S71]` 정정 관례와 같음). 줄 번호는 함수·상수 이름 위주로(줄 번호는 착수 문서화 때 재실측).
- 정정분: `capture.plan.md` §2 표 4칸(`:20`·`:21`·`:22`·`:23`) + §7 ④(`_process_job` → kind 핸들러 `_do_*`) · `stage-54-capture-slice-1.plan.md` §1 표 2칸(`:12`·`:13`) + B-4(`:41`).
- stage-54 B-4에는 **결정 아님 · 표시만**: 등록 인자 `lane=`·`requeue=`(stage-70 2레인)는 stage-54 착수 문서화 때 정한다 · capture §2·§3·§7 ③의 "동시 1개"는 2026-09-27 사실. 캡처 문서의 그 밖 서술(D-C1~D-C5 · DDL 후보 · 화면)은 무접촉.

### H. 검증 원칙

- 전부 pytest(래퍼) — 서버 구동 0 · LLM 0 · 네트워크 0 · 실 `study.db`·`sources/`·`convert_tmp/` 무접촉(conftest 격리 그대로).
- `scripts/run-tests.ps1`은 `backend/`로 Push-Location — `-Path`는 `tests/…` 형식(stage-73 §7.3 교훈).
- 기지 환경 의존: `claude` CLI가 PATH에 없으면 `applied_exam` 테스트 2건이 실패할 수 있다(코드 회귀 아님) — `-Full`은 변경 전 기준선과 같은 실패 집합이면 통과로 판정하고 §7에 기록.

## 3. 체크리스트

### 묶음 B — 백엔드(backend-dev)

- [x] B-1 `services/backup_service.py`: `engine` 이름 복사 제거 · `import database` · `:168-169` 호출 시점 조회 + 주석 1줄(§2 A) · `BASE_DIR`·`DB_PATH` 무접촉
- [x] B-2 `services/jobs/fetch.py`: `:107-114` 잠금 안 `_extra_tmp_paths`에서 `tmp_path` 제거 1줄 + `:99` 주석 1구(§2 D)
- [x] B-3 `services/upload_service.py`: `storage_paths` 모듈 import · `_store_image` 첫머리 1회 조회 + 주석 1줄(§2 E)
- [x] B-4 `services/job_runner.py:33` · `services/jobs/_base.py:64` 주석 교체(§2 F — `_base.py` 절 머리는 실제 함수 순서대로 2줄 · §7.2) · `services/trash_service.py:13` docstring 1구(§2 E)

### 묶음 T — 테스트(backend-dev)

- [x] T-1 패치 대상 4곳 `database`로(§2 B 표) — `test_job_recovery.py:552` 삭제 · `:583` 교체 · `test_integrity_guards.py:177`·`test_security_guards.py:66` 교체 + 각 `import database`
- [x] T-2 `test_job_recovery.py:195` `jr` 대기 조건 4항(§2 C)
- [x] T-3 `test_convert_split.py:122` 단언 뒤집기 + 새 동작 테스트 1건 `test_fetch_file_mode_success_cleanup_callback_gets_each_path_once`(§2 D)
- [x] T-4 `conftest.py:198` 삭제 · `:187-188` 주석 · 머리 docstring `:9-10`(§2 E) · `test_uploads.py:31` 패치 대상 `storage_paths`(§2 E)
- [x] T-5 `test_job_lanes.py:141` 항진식·주석 정리(§2 F)

### 묶음 V — 검증

- [x] V-1 변경 전 기준선: `powershell -ExecutionPolicy Bypass -File scripts/run-tests.ps1 -Full` 1회(통과·실패 수 기록 — §2 H 환경 의존 실패 식별용)
- [x] V-2 부분 실행 통과: `-Path tests/test_job_recovery.py` · `tests/test_integrity_guards.py` · `tests/test_security_guards.py` · `tests/test_uploads.py` · `tests/test_trash.py` · `tests/test_convert_split.py` · `tests/test_job_lanes.py` · `tests/test_job_persistence_characterization.py` · `tests/test_job_store.py` — **V-3 전체 실행으로 갈음**(대상 9파일 전부 포함 · 실패 0 · 부분 실행 별도 생략 — §7.1)
- [x] V-3 `scripts/run-tests.ps1 -Full` 전체 통과(V-1 기준선 대비 새 실패 0 · 테스트 수 = 기준선 + 1)
- [x] V-4 `powershell -ExecutionPolicy Bypass -File scripts/invariant-scan.ps1` **PASS**(`fs-mutate` 파일별 개수 무변 — `upload_service.py` 1 · `jobs/_base.py` 1 · `backup_service.py` 1)
- [x] V-5 Grep 0건 확인: `backend/services`에서 `from database import[^\n]*\bengine\b` · `backend/tests`에서 `setattr\(backup_service, "engine"` · `backend/services`에서 `from services.storage_paths import SOURCES_IMAGES_DIR` · `backend/tests`에서 `upload_service, "SOURCES_IMAGES_DIR"` · `backend`에서 `cs\._QUEUE` · `services/jobs/_base.py`에서 `PR-B 임시`
- [x] V-6 (권고) 전체 테스트 전후 워크트리 실 디렉터리 `sources/images/`·`convert_tmp/` 생성·증가 0(FB-52 기준 유지 — §7에 전후 값)
- [x] V-7 `stage-reviewer`(Opus) 검토 — 특히 §2 D 이동이 한 잠금 안인지(어느 목록에도 없는 순간 0) · §2 B 스텁 2곳의 `after_restore` 가지가 종전과 같은지 · 운영 경로에서 `database.engine`·`storage_paths.SOURCES_IMAGES_DIR` 재대입 0

### 묶음 D — 문서

- [x] D-1 FB-58 ⓐ 포인터 정정 — `capture.plan.md` §2 표 4칸 + §7 ④ · `stage-54-capture-slice-1.plan.md` §1 표 2칸 + B-4(§2 G · **편성 시 완료 2026-12-11** — 각 현행 대상 Grep 실재 확인 = §1 FB-58 ⓐ 행)
- [x] D-2 §7 완료 기록 · 체크박스 `[x]` 갱신(불변 규칙 10)
- [x] D-3 설계 문서 변경 0 확인(§6 6 — 판정 근거 그대로면 무접촉)

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **FB-57 ⓐ** — 잡 레코드 내부 상태 literal `"running"`(대기·실행 공용) 정리: 테스트 85건 단언 + 잡 레코드 모양 변경 → 잡 모델을 다시 손대는 stage에 동승(단독 판정 필요).
- **FB-57 ⓓ** — 엔진별 프롬프트 빌더 10개 통합: 골든 30건이 빌더를 이름·시그니처로 직접 호출 → 프롬프트 계열 stage에서 이득 실측 후.
- `backup_service`의 `BASE_DIR`·`DB_PATH` 호출 시점 전환(§2 A 근거 — 이중 패치 없음 · 안전 단언 기준점 보존).
- `database.SessionLocal` 이름 복사(`main.py:25` · `services/applied_exam_service.py:29` · `services/jobs/convert.py:14` · `services/jobs/explain_extra.py:15` · `services/jobs/fetch.py:15` · `services/llm_runner.py:19`) — 같은 결의 import 시점 결합이지만 등록 항목이 아니고 테스트가 모듈별로 패치해 쓰는 중(예 `test_job_recovery.py:184-185`) · 이 stage에서는 **관찰만**(등재 여부는 완료 보고에서 메인이 판단 — 범위 밖 발견 관례). `BASE_DIR` 이름 복사(다수 모듈)는 실행 중 불변 상수라 대상 아님.
- FB-58 ⓓ 대안 ②(`job_runner._job_tmp_paths` 중복 제거) · 삭제 콜백 경고 문구·재시도 목록 규칙 변경 · `test_cleanup_with_duplicate_paths_is_harmless` 삭제.
- `test_job_lanes.py` 테스트 함수 이름 변경(§2 F) · 다른 테스트의 단언 변경(§2 D ①의 1줄 외).
- 캡처 문서의 결정·서술 개정(D-C1~D-C5 · "동시 1개" 문장 자체 · DDL 후보 · 화면) — 포인터 표식만(§2 G) · stage-54 착수·보류 상태 무변.
- FB-49(`exam_ref` 개명) · FB-48 · 그 밖 잡 계열 후보 — 무접촉.
- 프론트·DDL·API·settings·신규 의존 — 0.
- 범위 밖 발견은 이 문서에 구현을 추가하지 않고 `/backlog`로 새 FB 등재.

## 5. DoD

**실행 검증**

1. **FB-57 ⓑ**: `backup_service.py`가 `engine`을 이름으로 import하지 않고 복원 후처리가 `database.engine`을 호출 시점에 읽는다(V-5 Grep 0) · `backup_service`에 `engine`을 패치하는 테스트 0(V-5) · 복원 테스트 4파일 통과(V-2).
2. **FB-57 ⓒ**: `jr` 정리 대기 조건이 두 레인 표지·큐 4항(코드 판독) · `test_job_recovery.py` 전체 통과.
3. **FB-58 ⓓ**: 새 동작 테스트 통과(정리 콜백이 받은 경로 목록에 임시 파일 1회 · 중복 0) · 뒤집은 `:122` 단언 통과 · 판별 실패 경로 테스트(`:105-109`) 무변 통과.
4. **FB-58 ⓔ**: `upload_service`의 이름 복사 0 · 테스트의 `upload_service.SOURCES_IMAGES_DIR` 패치 0(V-5) · `test_uploads.py`·`test_trash.py` 통과.
5. **FB-58 ⓒ**: V-5 Grep(`cs._QUEUE` · `PR-B 임시`) 0 · 주석 diff만(동작 무변 — 검토 판독).
6. **FB-58 ⓐ**: `capture.plan.md`·`stage-54-capture-slice-1.plan.md`의 `convert_service` 표기가 전부 `[S75]` "종전 표기" 표식 안에만 있다(Grep 판독 — 편성 시 충족).
7. `run-tests.ps1 -Full` 통과(V-3 — 기준선 대비 새 실패 0 · 테스트 수 +1) · `invariant-scan.ps1` PASS · CI 2잡 통과 · DDL·API·프론트 diff 0 · `backend/services` diff = §1 끝 6파일뿐.

**사용자 확인**: 없음(화면·동작 변화 0 — 발행 뒤 확인할 시나리오 없음).

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.09.4(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정 · 규약 ②) — 사용자 말로: "내부 정비 — 화면·동작 변화 없음" · 드문 경우 임시 파일 정리 경고가 두 번 남던 것을 한 번으로 · 테스트 격리 정비(백업 복원·이미지 업로드·잡 복구 테스트).
2. 발행 시(release PR): `VERSION` = `2.09.4` · tag · `CLAUDE.md` 머리 버전 줄 1곳 · 이 문서를 `docs/04-archive/stages/`로 `git mv`(이동만).
3. `docs/01-plan/stage-index.md` 75행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **FB-58 행 종결 이동**(ⓐⓒⓓⓔ 완료로 전 소항목 종결 — ⓑ = stage-73 → §4 · 상태 `종결(stage-75 · 날짜)`) · **FB-57 행**: 종결하지 않고 상태를 `미편성`으로 되돌리며 비고에 "ⓑⓒ 완료(stage-75 · 날짜) · ⓐⓓ 잔여" · 경과 서사 추기 금지 · `scripts/backlog-scan.ps1` PASS 확인.
5. 출처 추기 — 별지 `editor-v2.plan.md` §13 **FB-57·FB-58** 행 배정 셀 끝에 `← 완료(날짜): stage-75 — …`(완료 소항목·잔여 명시) · `v3.plan.md` §8 V-R4 행 끝 "미정리로 남긴 관찰 = `backup_service`의 `engine` 결합(FB-57ⓑ …)" 뒤에 `← 완료(날짜): stage-75` 1구.
6. 설계 = **변경 0**(판정: API·화면·DDL 무변 · §4.37 ⑧과 §4.27의 서술(`_cleanup_job_tmp` 삭제 지점 1 · `storage_paths.SOURCES_IMAGES_DIR` 재사용)이 이 stage 뒤에도 그대로 참 · fetch 정리 목록 규약은 설계에 적혀 있지 않음(Grep `_extra_tmp_paths` — 설계 3분할 0건) → `[S75]` 추기 불요) · 마스터 계획 = 무접촉(사소 — §14 M 행 없음 · §15 R 없음).
7. 매뉴얼 = 무접촉(사용자 표면 0).
8. 범위 밖 관찰(§4 `SessionLocal` 이름 복사)은 완료 보고에 1줄 — 등재 여부는 메인 판단.
9. 다음 = `backlog.md`에서 고른다(`/stage-status` 뒤 `/stage-plan`).

## 7. 완료 기록

### 7.1 구현·검증 (2026-12-11)

- 브랜치 `stage-75-job-backup-hygiene` · 편성 `8730911` · 구현 `c2ecb39` · PR = 이 브랜치. 변경 = `services/` 6파일(`backup_service`·`job_runner`·`jobs/_base`·`jobs/fetch`·`trash_service`·`upload_service`) + `tests/` 7파일 — §1 끝 목록과 일치. DDL·API·프론트·설계 diff 0.
- V-1 기준선(변경 전 `-Full`) = **1696 passed · 실패 0**(§2 H의 `applied_exam` 환경 의존 2건도 이번 환경에서는 통과).
- V-2 = V-3 전체 실행으로 갈음(대상 9파일 전부 포함 · 부분 실행 별도 생략).
- V-3 `-Full` = **1697 passed · 실패 0**(기준선 +1 = 새 테스트 `test_fetch_file_mode_success_cleanup_callback_gets_each_path_once`).
- V-4 `invariant-scan.ps1` **PASS** — `fs-mutate` 15 hit / 9 files, 기준선 그대로(파일별 개수 무변).
- V-5 Grep 6패턴 → `backend` 0건.
- V-6 워크트리 실 디렉터리 `sources/images/`·`convert_tmp/` — 전체 테스트 전후 모두 부재(생성·증가 0).

### 7.2 §2 대비 편차

- §2 F `_base.py` 절 머리: 지시서의 위임대로 실제 함수 목록과 대조해 **2줄**로 확정(`_base.py:64-65`). `_classify_job_failure`는 절 머리 위(`:35`)라 목록에서 뺐다.
- §2 D 새 테스트: `job_runner._CLEANUP`이 모듈 전역에서 조회됨을 확인한 뒤, 이를 기록용 래퍼로 패치했다(원래 콜백에 위임). 단언 = 전체 호출을 통틀어 tmp 경로가 **정확히 1회** · 호출별 중복 0 · 정리 뒤 `_tmp_dir_files() == []`.
- 그 밖은 §2 그대로.

### 7.3 검토 (V-7 — Opus `stage-reviewer`)

- 판정 **통과** — 치명 0 · 중요 0 · 경미 1.
- 실행 검증: 사본에서 `fetch.py:111` 필터 1줄을 지우면 `test_convert_split.py`가 2 failed(뒤집은 `:122` 단언 + 새 테스트 `assert 2 == 1`) → 새 테스트가 종전 결함을 실제로 잡는다.
- V-7 세 가지 확인: ① §2 D 이동이 한 `JOBS_LOCK` 안이라 어느 목록에도 없는 순간 0 ② §2 B 스텁 2곳의 `after_restore` 가지 = 종전과 같은 `clear_store` · 함수 범위 `monkeypatch`라 누수 0 ③ 운영 경로에서 `database.engine`·`storage_paths.SOURCES_IMAGES_DIR` 재대입 0.
- 경미 처분: `stage-54-capture-slice-1.plan.md:12`의 `backup_service.py:25`(`SOURCES_DIR`)가 import 2줄 분리로 현재 `:26` → 완료 문서 작업에서 `:26`으로 정정(그 칸만 · `[S75]` "종전 표기" 무변).
- CI 2잡 = PR에서 확인(이 기록 시점 미검증).

### 7.4 범위 밖 발견 → FB-62 등재(별지 §13 · `backlog.md` §2 · 미편성 · 사소 · 코드 0)

- ⓐ `job_runner.active_tmp_paths()`(`:358-365`)가 잡 목록만 잠금 안에서 뜨고 `_job_tmp_paths(job)`은 잠금 밖에서 읽음 — §2 D 이동과 교차하면 경로를 놓칠 수 있다. 유일 호출처 `job_recovery.recover_on_startup`(`:217` · lifespan 1회 · 핸들러 실행 전)이라 현행 도달 불가(검토 확인).
- ⓑ §4의 `database.SessionLocal` 이름 복사 6곳 관찰을 등재(§6 8의 "메인 판단" → 등재로 처분).
- ⓒ 캡처 문서의 `upload_service`·`import_service` 기존 줄 번호 어긋남(FB-58 ⓐ 범위 밖) — stage-54 착수 문서화 때 재실측.

### 7.5 완료 절차 이행 (§6)

- CHANGELOG `v2.09.4(발행 대기)` 절 1항목 · stage-index 75행(완료 · 2026-12-11 · v2.09.4 발행 대기) · `backlog.md` FB-58 → §4 종결 · FB-57 = `미편성`(ⓐⓓ 잔여) · FB-62 §2 추가 · 별지 §13 FB-57·FB-58 `← 완료` 추기 + FB-62 행 · `v3.plan.md` §8 V-R4 `← 완료` 1구.
- 설계·마스터·매뉴얼 무접촉(§6 6·7). 발행(`VERSION` 2.09.4 · tag · `CLAUDE.md` 버전 줄 · 이 문서 archive `git mv`) = release PR 몫.

### 7.6 번호 재부여 (2026-12-11 — 병행 세션 충돌)

- 편성(`8730911`)·구현(`c2ecb39`)은 main `cf52932` 기준 "stage-74"로 진행했다. 같은 때 병행 세션이 stage-74(V3-16 검색 recall + V3-17 운영 정비 일부)를 편성·구현해 **v2.09.3으로 먼저 발행**하고 FB-61을 등재했다(main `804c3ba` · PR #194~#197).
- PR #198이 충돌(`DIRTY`)이라 CI가 기동하지 않아 발견. 처리 = main을 이 브랜치로 **병합**(rebase·force-push 없음 — CLAUDE.md PR 머지 위임 규칙) · 이 stage가 더한 줄만 `stage-74 → stage-75` · `FB-61 → FB-62` · `v2.09.3 → v2.09.4` · `[S74] → [S75]`로 옮김(main의 stage-74 서술 무접촉) · 지시서 파일명 = `stage-75-job-backup-hygiene.plan.md`. 위 §1~§7.5 본문의 "기준 = main `cf52932`" 줄 번호 실측은 병합 전 값 그대로 둔다.
- 코드 충돌 1곳 = `backend/services/upload_service.py` import(main의 `BAD_BODY_MESSAGE` + 이 stage의 `storage_paths` 모듈 import 병존). 병합 뒤 전체 테스트 **1723 passed · 실패 0**(main 1722 + 새 테스트 1) · invariant PASS · backlog-scan PASS.
- 브랜치 이름 `stage-74-job-backup-hygiene`은 PR #198 유지를 위해 그대로 둔다.
