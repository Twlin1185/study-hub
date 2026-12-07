# Stage 69 — V3-05 잡 러너 추출: 잡 레지스트리·워커·취소·일시정지·ETA → `job_runner.py` · 이벤트 구독 · 세션 저장소 `TtlStore` · `_source_bytes` 제거 · 워커 사망 복구 + 사소 정비 동승(FB-40ⓐⓔ · FB-55ⓐ~ⓓ) (v2.0.x · 사소)

> 상태: **완료(2026-12-07)** — 구현 PR #152~#157 머지(PR-A~F) + 문서 PR-G · Opus 조건부 통과 → 경미 4건 수정 → 재검토 통과(치명 0 · 중요 0 · 미수정 3건 = FB-56 등재) · 전체 테스트 1226 → 1407 passed · 특성 테스트 85건 diff 0 · 의도된 동작 변경 5건(§2 A) · **v2.07.7 발행(2026-12-07 · 단독 — release PR)** · 경위 = §7 · 편성 2026-12-07 · 번호 69 · 선행 = V3-01(stage-65)·V3-03(stage-67) **충족** · V3-04(stage-68 · v2.07.6 발행) 뒤 · 진행 중 stage 0 · **사용자 확정 대기 0**(§2는 위임 판정 = 권고안 확정 · 이견 시 해당 규약만 교체 — 특히 §2 G의 `synchronous=NORMAL`과 §2 B의 테스트 정정 1줄) · **사용자 확인 항목 0**(§5).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기·문서·운영 정비"): 내부 구조 이동 + 운영 정비. 새 기능 표면 0 · DDL 0 · API 0 · 응답 스키마 0 · settings 키 0 · 기능 퇴역 0 · 프론트 0 · 사용자 대면 화면 변경 0. `v3.plan.md`가 V3-05를 "(사소 · 동작 무변)"으로 명기. **의도된 동작 변경 5건은 §2 A에 전수 열거**(그 밖은 동작 무변 — 테스트로 증명). → 산출 버전 = 규약 ② PP+1 = **v2.07.7 예정**(완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0.
> 생성 경위: `backlog.md` §1 **V3-P2**(정본 `v3.plan.md` §4 P2 **V3-05** 101~111행 — 게이트 **G2**의 셋째 조각 · 마감 아님) + 동승 **FB-40 ⓐⓔ**(별지 §13 — V3-05 단계 3·5가 곧 이것) + **FB-55 ⓐⓑⓒⓓ**(별지 §13 — stage-68 검토 범위 밖 발견). 잔여로 남기는 것: FB-40 ⓒⓕ · FB-55 ⓔ(§2 K) · V3-P2의 V3-06·07.
> 정본 포인터: 범위·순서 = `v3.plan.md` V3-05 · 원칙 = 같은 문서 §1("옮기되 다시 쓰지 않는다" · "동작 무변을 테스트로 증명") · 패치 지점 = `v3.plan.md` §8 **V-R1·V-R4**(어댑터·재수출 단계 유지 → V3-07 일괄 이전) · 잡 계약 = 설계 `.api.md` §4.24(잡 목록·취소·일시정지)·§4.34(반입 건 훅) — **설계 3분할 무변 · DDL 0 · API 0**(설계가 적는 것은 "저장 지점 = 인메모리 `_JOBS`"와 응답 계약뿐이고 둘 다 그대로다 — `.api.md` 1067·1144·1148행 · B-0 ⑨에서 재확인) · 불변 규칙 2·4·9·10 · D10/R40(신규 의존 0).

## 1. 범위 (코드 실측 2026-12-07 — `convert_service.py` 약 3,797줄 · stage-68 완료 후)

`v3.plan.md` 103행의 행 번호(81-93 · 936-1020 · 1238-1710)는 작성 시점 값 — **아래가 현행**이다.

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep·Read 근거 `파일:라인` — `backend/services/`) |
|---|---|---|---|
| **V3-05 ① 기계적 이동**(backlog §1 V3-P2 · `v3.plan.md` 105행) | 리팩토링(동작 무변) | 잡 레지스트리·큐·워커·취소·지우기·일시정지·목록·ETA → 신규 `job_runner.py` · kind 분기 → `register_handler` | `convert_service.py`: 전역 상태 `:84~97`(`_JOBS`·`_JOBS_LOCK`·`_QUEUE`·`_WORKER_LOCK`·`_WORKER_STARTED`·`_CURRENT_JOB_ID`·`_QUEUE_PAUSED`·`_QUEUE_RESUME_EVENT`) · `_JobCancelled`·`_raise_if_cancelled` `:100~111` · 진행 `_set_phase` `:764`·`_touch_activity` `:774` · ETA `:787~812` · `_progress_snapshot` `:815` · 잡 큐 절 `:1124~1371`(`_TERMINAL_JOB_STATES` `:1127` · `_purge_expired_jobs` `:1130` · `has_active_jobs` `:1145` · `_ensure_worker` `:1151` · `_worker_loop` `:1160` · `_run_hook_snapshot` `:1192` · `_process_job` `:1216~1371`) · 목록·취소 절 `:1374~1615`(`_terminate_process_tree` `:1380` · `cancel_job` `:1417` · `dismiss_job` `:1480` · `pause_queue`/`resume_queue`/`is_queue_paused` `:1504~1525` · `_job_list_status`·`_job_ref`·`_job_list_item` `:1528~1585` · `list_jobs_overview` `:1588`) · `_register_job_proc` `:1674`. **kind 분기 = 명시 9 + `else` 1 = 10 kind**(`:1223~1251` — `convert`·`fetch`·`regenerate`·`answer_key`·`applied_exam`·`improve_proposal`·`improve_regression`·`split_analyze`·`explain_extra` + `else` = `explain`) — `v3.plan`의 "9분기"는 `else`를 뺀 수 |
| **V3-05 ② private 접근 제거 · 훅 뒤집기**(106행) | 리팩토링(동작 무변) | `is_active(job_id)` 공개 API · 훅을 `on_event` 구독으로 · 지연 import 축소 | private 접근 = `import_run_service._has_active_job` `:1032~1040`(`convert_service._JOBS_LOCK`·`_JOBS` 직접 — 호출 1곳 `:1052`). 훅 호출 = **4종 + 수집 1**(`v3.plan`의 "3종"에 취소 훅이 빠져 있다): `hook_job_started` `convert_service.py:1179` · `hook_job_done` `:1272` · `hook_job_failed` `:1357` · `hook_job_cancelled` `:1470` · `improve_service.collect_job_failure` `:1346`(정의 `improve_service.py:322`). **지연 import 기준선 = 12줄**(Grep `^\s{4,}(from|import) ` — `convert_service.py:1344·1745·2055·2550·3407·3531·3631` = `improve_service` 7 · `:2036·2164` = `fetchers.registry` 2 · `:3310` = `applied_exam_service` 1 · `:3724·3749` = `split_service` 2). 역방향(다른 서비스 → `convert_service` 지연 import): `import_run_service.py:516·1036·1152` · `applied_exam_service.py:239·270` · `improve_service.py:869·892·971·994` · `import_service.py:326·1578` = 11줄(이 stage가 없애는 것은 `:1036` 1줄 — 나머지는 V3-07) |
| **V3-05 ③ `TtlStore` · FB-40ⓐ**(107행 · backlog §2 FB-40) | 정비(의도된 변경 ②) | 인메모리 세션 저장소 5곳을 한 구현으로 · 연결 잡이 진행 중이면 만료 금지 | `answer_key_service._KEYS` `:46~55`(`KEY_TTL` `:44`) · `applied_exam_service._GENS` `:92~102`(`GEN_TTL` `:56`) · `improve_service._GENS`·`_REGS` `:90~93` · `_purge_gen` `:816` · `_purge_reg` `:913`(`GEN_TTL`·`REG_TTL` `:63~64`) · `split_service._STATE` `:61~77`(`STATE_TTL` `:57` · 기준 키 `_mem_since` · 만료 뒤 디스크 복구). 앞 4곳은 상태 무관 `created_at` 기준 삭제 · 연결 잡 키 = `job_id`(4곳) · `analyze_job_id`(split `:501`). 테스트가 dict·락을 직접 조작(`_KEYS[...] =` · `.pop` · `.clear()` · `with _GENS_LOCK` — 테스트 6파일) |
| **V3-05 ④ `_source_bytes` 제거 · tmp 정리 · PRAGMA**(108행) | 정비(의도된 변경 ①④⑤) | 잡 레코드의 원본 바이트 상주 제거(경로 참조) · 종료 시 `convert_tmp/` 잔류 0 · `database.py` PRAGMA 2줄 | `_source_bytes` 잡 키 **10곳**: 기본값 `:2242` · 쓰기 `:1739`(URL)·`:2073`(fetch 파일 모드)·`:2316`(업로드)·`:2807`(답지) · 읽기 `:1337`(실패 수집)·`:1752`·`:1817`(convert)·`:2134`(fetch)·`:2746`(답지). tmp 쓰기 = `_write_tmp_file` `:253` · `:2304~2307` · `:2795~2798` · 파생 tmp = `_ensure_cli_recoded_tmp` `:1712~1724` · `_tmp_for_case` `:3553`(둘 다 `_extra_tmp_paths`에 등록). **삭제 지점은 `_process_job`의 `finally` 1곳뿐**(`:1365~1371`). `database.py:23~29` = `journal_mode=WAL`·`foreign_keys=ON` 2줄(`busy_timeout`·`synchronous` 없음 · `connect_args` = `check_same_thread`뿐) |
| **V3-05 ⑤ 워커 사망 · FB-40ⓔ**(109행 · backlog §2 FB-40) | 정비(의도된 변경 ③) | 워커 스레드가 죽어도 대기열이 다시 돈다 · 처리 중이던 잡이 `running`으로 굳지 않는다 | `_ensure_worker` `:1151~1157` — `_WORKER_STARTED` 플래그만 보고 스레드 생존은 보지 않는다. 죽을 수 있는 경로(코드 판독 · 미재현): ⓘ 시작 훅이 `try` 밖 `:1178~1184` ⓙ `_process_job`의 `finally` 삭제 `:1368·1371`이 예외를 올리는 경우(Windows에서 열려 있는 파일의 `unlink` = `PermissionError`) ⓚ `Exception`이 아닌 `BaseException` |
| **FB-55 ⓐ**(backlog §2 · 별지 §13) | 정비(테스트) | 잡 수준 `_build_prompt`를 pdf·image·docx·xlsx 판별군에서도 거치는 스모크 | `tests/test_llm_dispatch.py:187~202` — `_build_convert`·`_build_answer_key`가 `.txt`만 만든다(`_tmp_path` = 실제 파일 + `_source_bytes` 주입 `:192·200`) · 회귀 묶음 `:478~` 동일 |
| **FB-55 ⓑⓒ** | 정비(테스트) | 미사용 변수 제거 · 끝 개행 검사를 CRLF 작업본에서도 유효하게 | `tests/test_prompt_snapshots.py:382` `_B = ("docx", "xlsx")`(참조 0) · `:333` `raw.endswith(b"\n") and not raw.endswith(b"\n\n")`(`\r\n\r\n` 통과) |
| **FB-55 ⓓ** | 정비(주석) | `_do_convert`의 B군 임베드 설명 주석 위치 | `convert_service.py` `_do_convert` `:1729~` 안 `_build_prompt` 지역 함수(B-0 ⑧에서 줄 확정) |

**테스트 패치 지점 실측**(V-R4 — 이동해도 살아 있어야 하는 것): `convert_service._JOBS`·`_JOBS_LOCK` 등 잡 전용 private 참조 = 테스트 6파일 31곳 + `import_run_service` 2곳 · **이름 재대입**(`monkeypatch.setattr(cs, "_JOBS", …)`) = `test_integrity_guards.py:43·49·51·178` · 함수 패치 = `cs._ensure_worker`(`test_explanation_extra.py:64`) · `cs._set_phase`(`test_explanation_extra.py:205·222·236·247` · `test_llm_dispatch.py:126`) · `cs._do_convert`(`test_import_runs.py:355·386` · `test_job_center.py:276·300`) · `cs._do_explain_job`(`test_job_center.py:113·349`) · **`_source_bytes` 직접 읽기 1곳** = `test_split_import.py:349`.

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · **사용자 확정 대기 0**)

### A. "동작 무변"의 경계 — 의도된 동작 변경 전수(5건 · 이 밖은 전부 무변)

| # | 변경 | 단계 | 관측 지점 | 근거 |
|---|---|---|---|---|
| ① | `synchronous=NORMAL`(+ `busy_timeout=5000` 명시 — 값 무변) | 4 | 커밋 지연 시간 · 전원 차단 시 내구성(§2 G) | `v3.plan.md` 108행 명기 |
| ② | 세션 저장소: 연결 잡이 진행 중이면 만료하지 않고, 기준 시각 = max(생성, 연결 잡 종료) | 3 | 1시간 넘게 걸린 잡의 상태 조회가 404 대신 정상 응답 | FB-40ⓐ(FB-38ⓐ와 같은 부류 — stage-58 규약 F를 형제 저장소에 적용) |
| ③ | 워커 스레드 사망 감지·재기동 + 구독자·임시 파일 삭제의 예외가 워커를 죽이지 않음 | 5 | 사망 뒤에도 대기열 진행 · 처리 중이던 잡 = `error` | FB-40ⓔ |
| ④ | `convert_tmp/` 누수 경로 폐쇄 — 대기 중 취소된 잡의 임시 파일 삭제 · 삭제 실패 재시도 | 4 | 잡 종료 뒤 `convert_tmp/` 파일 0 | `v3.plan.md` DoD "잔류 0" |
| ⑤ | 잡 레코드에서 `_source_bytes` 제거(원본은 `_tmp_path`에서 읽는다) | 4 | 응답·산출 무변 — 프로세스 메모리 상주만 감소 | `v3.plan.md` 108행 |

API 응답(`GET /api/llm/jobs` 항목·정렬 · 각 kind 상태 엔드포인트 · 취소·지우기·일시정지의 상태 코드·메시지 · `error_info` 어휘) · 잡 상태 전이 · 폴백·엔진 선택 · 프롬프트 문자열(stage-68 골든) · 반입 건 이벤트 종류·순서 = **무변**. 표 밖의 차이를 만들어야 통과하는 변경은 이 stage의 것이 아니다 — 멈추고 보고.

### B. 테스트 패치 지점 보존(V-R4) — 어댑터·재수출 규칙

- `convert_service`에 **같은 이름**을 남긴다. 상태 객체(`_JOBS`·`_JOBS_LOCK`·`_QUEUE`·`_QUEUE_RESUME_EVENT`·`_ETA_SAMPLES`)는 **같은 객체 재수출**, 함수는 **얇은 어댑터**(호출 시점에 `convert_service` 모듈 전역을 찾는 늦은 결합). 다시 대입되는 스칼라(`_CURRENT_JOB_ID`·`_QUEUE_PAUSED`·`_WORKER_STARTED`)는 재수출하지 않는다(값 복사가 돼 어긋난다) — 정본은 `job_runner`이고 `convert_service`에서 읽는 코드는 `job_runner` 접근자를 쓴다. B-0 ②에서 테스트가 이 셋을 직접 읽거나 쓰는 곳이 나오면 멈추고 보고.
- **보완(2026-12-07 · B-0 ② 실측 반영)**: `test_job_center.py`가 `cs._CURRENT_JOB_ID = …`를 **직접 대입 11곳**(`:65` 정리 픽스처 + `:150·173·226·269·294·379·579·663·719·759`) — 위 "멈추고 보고" 조건 해당. 판정 = 테스트 무수정 · `convert_service` 모듈에 **속성 위임**(모듈 클래스를 `types.ModuleType` 하위 클래스로 바꿔 `_CURRENT_JOB_ID`의 읽기·쓰기를 `job_runner` 정본으로 넘긴다 — 현행 의미 "대입 = 실행 중 잡 지정" 그대로 · `job_runner` 시그니처 무오염). `_QUEUE_PAUSED`·`_WORKER_STARTED`는 테스트 접근 0이라 위임하지 않는다. V3-07에서 제거할 임시 이음매(`V-R4` 주석). 같은 실측에서 나온 **열거 밖 이름**(`_process_job`·`_terminate_process_tree`·`_job_ref`·`_job_list_item`·`_run_hook_snapshot`·`_progress_snapshot`·`JOB_TTL`·`_JobCancelled`)은 이 절 첫 항 규칙 그대로 어댑터·재수출로 남긴다(`_run_hook_snapshot`은 PR-C 뒤에도 같은 키를 돌려주는 어댑터).
- **이름 재대입 4곳**(`test_integrity_guards.py` — `cs._JOBS`를 새 dict로 바꾼 뒤 `cs._purge_expired_jobs()`·`cs.has_active_jobs()`·`backup_service` 복원 가드를 부른다)을 살리기 위해: `job_runner.purge_expired(jobs=None)`·`job_runner.has_active_jobs(jobs=None)`은 레지스트리를 인자로 받을 수 있고, `convert_service._purge_expired_jobs()`·`has_active_jobs()` 어댑터가 **자기 모듈 전역 `_JOBS`를 넘긴다**. `backup_service.py:113·122`는 이 stage에서 `convert_service.has_active_jobs()` 호출을 유지한다. 이 `jobs` 인자와 어댑터는 **V3-07에서 제거할 임시 이음매** — 코드 주석에 `V-R4` 표기.
- 핸들러 등록은 늦은 결합: `register_handler("convert", lambda job_id, job: _do_convert(job_id, job))` 꼴(테스트가 `cs._do_convert`·`cs._do_explain_job`을 바꿔 끼운다). `start_*` 함수는 `convert_service._ensure_worker`(어댑터)를 거쳐 워커를 깨운다(`test_explanation_extra.py:64`가 무력화한다) · 핸들러는 `convert_service._set_phase`(어댑터)를 부른다.
- **기존 테스트 함수 수정 = 아래 1줄만 허용**(전수 열거 — 이 밖의 수정·삭제·skip 0): `test_split_import.py:349` `uploaded_bytes = cs._JOBS[job_id]["_source_bytes"]` → 같은 잡의 `_tmp_path` 파일 바이트를 읽는 식으로 정정(PR-E). 근거: 이 줄은 동작이 아니라 **제거 대상인 private 키의 표현**을 읽는다 — 검증하려는 사실("투입된 조각 바이트 = 원문의 그 구간")은 정정 뒤에도 같은 단언으로 지켜진다. `test_llm_dispatch.py:192·200`의 `job["_source_bytes"] = …`는 죽은 키가 될 뿐이라 **건드리지 않는다**(V3-07 일괄 정리).
- 어댑터로 살릴 수 없는 패치 지점이 나오면 테스트를 고치지 말고 멈추고 보고한다.

### C. `job_runner.py` — 경계·공개 이름

- **의존 방향**: `job_runner`는 표준 라이브러리와 `exceptions`만 import한다(`convert_service`·`import_run_service`·`improve_service`·`llm_*`·`database`·`models` import 0 — DB 접근 0). 의존은 `convert_service` → `job_runner` 한 방향.
- **옮기는 것**(본문 그대로 — 이름에서 밑줄만 조정): §1 ① 행의 전역 상태 · `JobCancelled`·`raise_if_cancelled` · `set_phase`·`touch_activity` · ETA 3종 · `progress_snapshot` · `purge_expired`·`has_active_jobs` · 워커(`ensure_worker`·루프·`process_job`) · `terminate_process_tree` · `cancel`·`dismiss`·`pause`·`resume`·`is_paused` · 목록 4함수(`_job_ref` 포함 — kind→참조 표는 순수 dict 매핑이라 그대로 옮긴다) · `register_job_proc`. 신규 공개 API = `register_handler(kind, fn)` · `on_event(fn)` · `submit(job_id, job)`(등록 + 워커 확인 + 큐 투입) · `get(job_id)` · `is_active(job_id)` · `configure(classify_failure=…)`.
- **남기는 것**(`convert_service`): `_new_job_base`(잡 레코드 모양 — V3-06의 payload 설계 대상) · `start_*`/`get_*`/`apply_*` · `_do_*` 핸들러 10개 · `_fallback_error_info` · `_handle_engine_failure`·`_dispatch_engine_call`·`_run_llm_with_fallback`(디스패치의 `llm_runner` 이전은 V3-07) · `_job_run_hooks` · `job_label`·`set_job_run_label`.
- **실패 분류 주입**: `_process_job`의 실패 가지(`:1284~1323` — 예외 종류별 `job["error"]` · `_fallback_error_info` · 미분류 traceback 로그)는 `convert_service`에 함수로 남기고 `job_runner.configure(classify_failure=fn)`로 주입한다 — `fn(exc, job) -> {"error", "error_info", "raw_output"}`. 예외 클래스 판정 순서·메시지·로그 문구·로거 이름(`services.convert_service`) 무변.
- **미등록 kind**: 현행 `else` = `explain`을 **명시 등록**으로 바꾼다(10 kind 전부 등록). 등록되지 않은 kind는 실패 분류를 거쳐 `error`가 된다 — 현행에서 도달할 수 없는 입력이라 관측 차이 0.
- **락 규율 무변**: 잡 레코드 상태의 읽기·쓰기는 `_JOBS_LOCK` 한 락 아래(설계 §4.24 ⓑ 취소-완료 레이스 직렬화) · 훅·구독자 호출과 파일·프로세스 IO는 락 밖 · 신규 락 추가 0(ETA 락은 기존 그대로).

### D. 이벤트 구독(`on_event`) — 훅 4종 + 실패 수집

- 이벤트 = `started` · `done` · `failed` · `cancelled` 4종. 구독자 시그니처 `fn(event: str, snap: dict)`. `snap` = 현행 `_run_hook_snapshot`의 키 전부(`:1203~1213`) + 실패 수집이 쓰던 값(`engine` · `source_filename` · `tmp_path` · `error_info` · `raw_output`). 스냅숏은 락 아래에서 만들고 호출은 락 밖(현행과 같다).
- **발화 조건·순서 무변**: `started` = 워커가 잡을 집은 직후 · `done` = 완료 확정 뒤 · `failed` = 오류 확정 뒤 · `cancelled` = `cancel` 확정 뒤. 취소가 이긴 완료·예외에서는 `done`·`failed`를 내지 않는다(`:1254~1258`·`:1295~1298`). `_run_id` 없는 잡은 반입 건 구독자가 스스로 건너뛴다(DB 접근 0 유지).
- **`failed`는 임시 파일 삭제보다 먼저** 낸다 — 실패 수집이 원본 바이트를 `tmp_path`에서 읽는다(§2 F).
- 구독자 = `import_run_service`(4종 → 기존 `hook_job_*` 4함수를 그대로 호출 — 인자 무변) · `improve_service`(`failed`만 → `collect_job_failure` · 대상 kind 3종 필터 `convert`·`fetch`·`split_analyze`는 구독자 쪽으로 옮긴다). 구독자는 **모듈 전역을 호출 시점에 찾는다**(테스트가 `hook_job_*`·`collect_job_failure`를 바꿔 끼울 수 있다 — B-0 ②에서 실측).
- 등록 = 구독자 모듈 import 시 1회(같은 함수 중복 등록 무시). **등록 보장** = `convert_service`가 두 구독자 모듈을 모듈 수준에서 import한다(`import_run_service`는 이미 최상단 `:49` · `improve_service`는 §2 E로 최상단 승격). 실패 시 두 구독자의 호출 순서는 현행 "수집 → 반입 건 훅"을 유지한다(등록 순서 = 호출 순서 · `convert_service`의 import 순서로 고정).
- `job_runner`는 구독자 호출을 `try/except Exception` + 경고 로그로 감싼다(의도된 변경 ③의 일부 — 현행은 시작 훅 예외가 워커를 죽인다).

### E. 지연 import 축소 — 기준선 12 → **6 이하**

- 판정식 = `convert_service.py`에서 Grep `^\s{4,}(from|import) ` 줄 수(기준선 12 — §1 ② 행). DoD = **6 이하**.
- 수단(순서대로 · 본문 재작성 금지): ⓘ `:1344`는 이벤트 구독으로 소멸 ⓙ `improve_service`(나머지 6줄)·`applied_exam_service`(1줄)를 모듈 수준 import로 승격 — 두 모듈은 `convert_service`를 함수 안에서만 import하므로(§1 ② 역방향 표) 한쪽을 최상단으로 올려도 순환이 생기지 않는다는 **코드 판독 가설**이다. B-0 ④에서 두 모듈의 모듈 수준 import 사슬에 `convert_service`가 없는지 확인한 뒤 진행한다. → 예상 잔여 4줄(`fetchers.registry` 2 · `split_service` 2 — `split_service`는 `convert_service`를 모듈 수준에서 쓴다).
- 가설이 틀려 6 이하가 안 되면 **핸들러 본문을 옮겨 맞추지 않는다**(V3-07) — 수치와 막힌 사슬을 §7에 적고 보고한다.
- `import_run_service._has_active_job` → `job_runner.is_active(job_id)`(모듈 수준 import · 함수 이름은 유지 · `convert_service._JOBS` 접근 0). `import_run_service.py:516·1152`(`job_label`·`set_job_run_label`)는 무접촉.

### F. `_source_bytes` 제거 · `convert_tmp/` 정리

- 원본 바이트의 정본 = `_tmp_path` 파일. 읽기는 헬퍼 1곳(`_job_source_bytes(job) -> Optional[bytes]` — `_tmp_path`가 없으면 `None`). 대체표: `:1752`·`:2746` → 헬퍼 · `:1817`·`:2134` → 헬퍼(`skip_source_save`·구조화 fetch처럼 지금 `None`이 가는 경로는 그대로 `None` — 구조화 fetch는 `_tmp_path`가 없다) · `:1337` → 구독자가 `snap["tmp_path"]`에서 읽는다 · 쓰기 4곳·기본값 1곳 삭제. `_ensure_cli_recoded_tmp`·`_tmp_for_case`의 파생 파일은 원본이 아니다 — 헬퍼 대상 아님.
- **바이트 동일 근거**: tmp 파일은 같은 바이트를 `write_bytes`한 것(`:256`·`:2307`·`:2798`)이라 `sources/` 저장분(`create_preview`가 받는 값)·판별 입력이 종전과 같다. PR-A의 FB-55ⓐ 스모크가 이 연결을 판별군별로 고정한다.
- **삭제 규칙**(의도된 변경 ④): 잡이 종료 3상태로 확정되면 그 잡의 `_tmp_path` + `_extra_tmp_paths`를 지운다 — ⓘ 워커가 처리한 잡 = 현행 `finally` 위치(이벤트 발화 뒤) ⓙ **대기 중 취소된 잡 = `cancel` 안에서 즉시**(현행은 워커가 `:1170~1173`에서 건너뛰어 `finally`를 타지 않는다 — 취소 뒤 [지우기]까지 하면 경로 정보도 사라진다 · 코드 판독 · B-0 ⑥에서 1회 재현 기록) ⓚ 실행 중 취소 = ⓘ(프로세스 종료 뒤 `finally`). 삭제는 `OSError`를 잡아 경고 로그 + 재시도 목록에 넣고 `purge_expired` 때 다시 시도한다(Windows에서 종료 직후 파일이 잠겨 있을 수 있다).
- **불변 규칙 4와 무충돌**: 삭제 대상은 잡 레코드에 적힌 경로뿐이고, 지우기 전에 `Path(p).resolve().parent == CONVERT_TMP_DIR.resolve()`를 확인한다(`convert_service.py:70` `BASE_DIR / "convert_tmp"` — `sources/`·`sources/images/`와 형제 디렉터리 · 겹침 0). 테스트는 실제 파일을 `_tmp_path`로 주는 경우가 있으므로(`test_llm_dispatch.py:190`) 이 확인이 테스트 원본도 지킨다 — 현행에서 그 파일이 지워지던 테스트가 있으면(B-0 ②) 보고. 디렉터리 일괄 비우기·기동 시 청소는 하지 않는다(§4).
- `convert_tmp/`는 git·백업 제외 파생물(R18 관례) — 지워도 복구 수단(`import/auto/` 보존 JSON · `sources/` 원본)에 영향 0.

### G. `database.py` PRAGMA — 값·근거

- 추가 2줄(기존 `connect` 리스너 안 · WAL·FK 뒤): `PRAGMA busy_timeout=5000` · `PRAGMA synchronous=NORMAL`.
- **`busy_timeout=5000` = 값 무변의 명시화.** Python `sqlite3.connect`의 기본 `timeout`이 5.0초이고 엔진이 이를 덮어쓰지 않으므로(`database.py:17~20`) 현재도 5000ms로 동작한다는 판독 — B-0 ⑤에서 엔진 연결의 `PRAGMA busy_timeout` 조회값으로 확인(5000이 아니면 멈추고 보고 · 임의 조정 금지). 올리지 않는 이유: 쓰기 경합 실측 없음(워커 1 + 요청 스레드 · 짧은 트랜잭션 · WAL).
- **`synchronous=NORMAL` = 의도된 변경 ①.** WAL에서 NORMAL은 커밋마다의 fsync를 생략하고 체크포인트에서만 동기화한다 — DB 손상 위험은 없고 앱 크래시에도 유실 0, **OS 크래시·전원 차단 때만 마지막 몇 커밋이 되돌아갈 수 있다**(되돌아가도 트랜잭션 단위). 연결 단위 설정이라 파일에 남지 않는다(되돌리기 = 1줄 삭제 · Alembic·DDL 무관 — 불변 규칙 6 비대상).
- **불변 규칙 2와 무충돌**: attempts 저장 + 오답노트 + SM-2 갱신은 한 트랜잭션 그대로 — NORMAL은 원자성이 아니라 내구성 시점만 바꾼다(유실되면 셋이 함께 유실 · 부분 반영 0).
- **백업·복원과 무충돌**: `VACUUM INTO`는 엔진과 무관한 별도 `sqlite3` 연결(`backup_service.py:46~49`)이라 리스너가 닿지 않고 스냅숏 일관성은 SQLite가 보장 · 복원의 `wal_checkpoint(TRUNCATE)`(`:138`)와 활성 잡 가드(`:113·122`)는 무변. Alembic은 자체 연결.
- 이견(내구성을 FULL로 유지) 시 이 줄만 빼면 된다 — 의도된 변경 ①이 "명시화뿐"으로 줄고 나머지 규약 무영향.

### H. `TtlStore` · FB-40ⓐ

- 신규 잎 모듈 `services/ttl_store.py`(import = 표준 라이브러리 + `job_runner`). `TtlStore(ttl, *, stamp_key="created_at", job_key="job_id")` — 내부 dict·락을 속성으로 내놓는다.
- **기존 모듈 전역 이름 유지**(테스트가 직접 조작): `_KEYS`/`_KEYS_LOCK` · `_GENS`/`_GENS_LOCK`(2모듈) · `_REGS`/`_REGS_LOCK` · `_STATE`/`_STATE_LOCK`는 저장소의 **같은 dict·락 객체**에 묶는다 · `_purge_expired`·`_purge_gen`·`_purge_reg` 함수 이름도 얇은 호출로 유지 · TTL 상수 5개 값(1시간) 무변.
- **만료 규칙**(의도된 변경 ②): 항목은 `연결 잡이 없거나 job_runner.is_active(job_id)가 False`일 때만 만료 대상이고, 기준 시각 = max(항목의 `stamp_key` 값, 연결 잡의 `_finished_at`(레지스트리에 남아 있을 때)). 연결 잡이 없는 항목(준비만 하고 시작 안 함)은 현행대로 생성 1시간 뒤 만료. `split`은 `stamp_key="_mem_since"`·`job_key="analyze_job_id"` — 만료 뒤 디스크 복구(`import/split/`) 동작 무변 · 조각 convert 잡은 대상 아님(상태에 잡 id를 두지 않는다 — 현행 그대로).
- 세션 항목의 내용·키·404 메시지·중복 실행 409 판정은 무변. 저장소를 디스크에 쓰거나 5곳의 항목 모양을 통일하지 않는다.

### I. 워커 사망 감지·재기동 · FB-40ⓔ

- `ensure_worker()`가 플래그 대신 **스레드 객체의 `is_alive()`**를 본다. 호출 시점 = 잡 투입(현행) + `list_overview()`·`has_active_jobs()`(잡 센터 폴링·복원 가드가 주기적으로 부른다 — 추가 비용은 `is_alive()` 1회).
- 사망을 발견하면(락 아래): 처리 중이던 잡(`_CURRENT_JOB_ID`)이 종료 전이면 `error`로 확정(`_finished_at` · `error_info` = 실패 분류에 `RuntimeError`를 넣은 **기존 미분류 경로의 값** — 새 `kind`·새 문구 0) → `_CURRENT_JOB_ID` 해제 → 새 스레드 시작. 그 뒤(락 밖) `failed` 이벤트 + 임시 파일 삭제. 대기열(`_QUEUE`)은 객체가 살아 있으므로 순서 그대로 이어진다. 일시정지 플래그 무변.
- 예방: 워커 루프의 1회전(훅 → 처리 → 정리)에서 `Exception`이 새지 않게 감싼다(로그 + 다음 잡). `BaseException`은 삼키지 않는다 — 사망 감지가 맡는다.
- 처리 중이던 잡을 **다시 실행하지 않는다**(LLM 비용 중복 — V-R2 · 재투입은 V3-06의 멱등성 결정 뒤).

### J. 동작 무변 증명 · PR 분할

- **특성 테스트를 이동 전에 먼저 고정한다**(PR-A = 운영 코드 0줄). 신규 `tests/test_job_runner_characterization.py` — 가짜 핸들러(`cs._do_*` 패치)·기록용 훅으로 **실제 워커 스레드**를 돌려 고정: ⓘ 10 kind 각각 완료 전이 + `result` 기록 ⓙ 실패 전이(예외 종류별 `error`/`error_info` — 엔진 오류 · `AppError` · 미분류) ⓚ 훅 4종의 호출 시점·인자(`_run_id` 유무) + 실패 시 수집 → 훅 순서 ⓛ 취소 3경로(대기 중 · 실행 중 · 완료와의 경합에서 취소 승) ⓜ 일시정지 중 투입 → 재개 뒤 등록순 실행 ⓝ 목록 정렬(running → queued 등록순 → 종료 최신순)·파생 상태·`ref` 10 kind ⓞ 지우기 404·409 ⓟ ETA 표본 기록·추정 ⓠ 처리한 잡의 `_tmp_path`·`_extra_tmp_paths` 삭제 ⓡ 세션 저장소 5곳의 현행 만료(생성 기준). 기존 테스트(`test_job_center.py` 등)가 이미 덮는 항목은 중복하지 않고 §7에 "기존 테스트 = <이름>"으로 적는다.
- ⓡ와 "대기 중 취소 잡의 tmp 잔류"처럼 **의도된 변경이 뒤집는 현행**은 특성 테스트에 넣지 않는다(넣으면 뒤에 고쳐야 한다) — 해당 PR에서 새 동작 테스트를 추가하고, 현행은 B-0에서 1회 관찰해 §7에 적는다. ⓡ는 "연결 잡 없는 항목이 생성 1시간 뒤 만료"만 고정한다(변경 뒤에도 참).
- FB-55ⓐ 스모크(`test_llm_dispatch.py` **추가만**): `_do_convert`·`_do_answer_key_job`·`_regression_run_case` × 대표 판별군(pdf · image · docx · xlsx) × 엔진 3 — 첨부 방식별로 빌더가 받는 인자(`tmp_path` / 추출 텍스트 / API 블록)와 `create_preview`에 가는 `source_bytes`를 단언. 표본 파일은 기존 테스트 유틸(`test_doc_format_detect.py`의 docx·xlsx 생성기 등)을 재사용 — 저장소에 새 바이너리 표본 0.
- 게이트(PR마다): `scripts/run-tests.ps1 -Full` = 기준선 + 추가분 · 실패 0 · 특성 테스트 파일 diff 0(PR-A 이후 · PR-E의 열거된 1줄 제외) · stage-68 골든 디렉터리 diff 0 · `scripts/invariant-scan.ps1` PASS(기준선 갱신 금지) · CI 2잡.

| PR | 내용 | 운영 코드 | 의도된 변경 |
|---|---|---|---|
| A | 특성 테스트 + FB-55ⓐ 스모크 + FB-55ⓑⓒ | 0줄 | 0 |
| B | 단계 1 — `job_runner.py` 신설·기계적 이동 · 핸들러 등록 · 실패 분류 주입 · 어댑터·재수출 | 이동만 | 0 |
| C | 단계 2 — `on_event` 구독 · `is_active` · 지연 import 축소 + FB-55ⓓ | 구조 | 0(구독자 예외 감싸기는 PR-F로 미룬다) |
| D | 단계 3 — `ttl_store.py` · 5곳 적용 | 정비 | ② |
| E | 단계 4 — `_source_bytes` 제거 · tmp 정리 · PRAGMA 2줄 · `test_split_import.py:349` 정정 | 정비 | ①④⑤ |
| F | 단계 5 — 워커 사망 감지·재기동 · 구독자·정리 예외 감싸기 | 정비 | ③ |
| G | 문서(체크박스·§7·CHANGELOG·index·backlog·출처) | 0 | — |

PR-B는 **잘라 붙이기**다 — 함수 본문의 정리·개명·주석 다듬기 금지(리뷰가 "이동 diff"로 읽히게). 한 PR이 게이트를 못 넘으면 다음 PR로 가지 않는다.

### K. 동승·잔여 판정

| 항목 | 판정 | 근거 |
|---|---|---|
| FB-40 ⓐ 형제 레지스트리 TTL | **동승**(단계 3) | `v3.plan.md` 107행이 지목 |
| FB-40 ⓔ 워커 사망 시 잡 잔류 | **동승**(단계 5) | 109행이 지목 |
| FB-40 ⓒ `preview_store._PREVIEW_ID_RE` `fullmatch` | 잔여 | 잡 러너 표면이 아니다(`preview_store` 무접촉) · 입력 검증 변경이라 "의도된 변경" 목록을 늘린다 |
| FB-40 ⓕ `useAppUpdate.ts` 렌더 중 ref 대입 | 잔여 | 프론트 — 이 stage는 프론트 0 |
| FB-55 ⓐ 판별군별 잡 수준 스모크 | **동승**(PR-A) | 권고 시점은 V3-07 전이지만, 단계 4가 고치는 줄(`_do_convert`·`_do_answer_key_job`의 원본 바이트·`tmp_path` 연결)이 곧 이 스모크가 덮는 연결이다 — 지금 없으면 단계 4의 무변을 `.txt`로만 증명하게 된다 |
| FB-55 ⓑ 미사용 `_B` · ⓒ 끝 개행 검사 | **동승**(PR-A) | 테스트 파일 정비 · 운영 코드 0 |
| FB-55 ⓓ `_do_convert` 주석 위치 | **동승**(PR-C) | 같은 파일 · 주석만 |
| FB-55 ⓔ `## 원본 출처` 리터럴 2곳 | 잔여 | 등재 원문이 "V3-07에서 재론" · 프롬프트 조립 표면이라 이 stage의 "프롬프트 무접촉"을 깬다 |

FB-55 ⓒ 세칙: 기존 단언(`test_prompt_snapshots.py:333`)은 고치지 않고 **단언 1줄을 덧붙인다**(`\r\n`을 `\n`으로 정규화한 뒤 같은 "개행 정확히 1개" 검사) — 기존 테스트 함수 "수정 0"의 예외가 아니라 추가다. ⓑ는 모듈 수준 미사용 변수 1줄 삭제(테스트 함수 밖).

### L. 설계·문서 계약

- **설계 3분할 무변 · DDL 0 · API 0 · Alembic 불요**(불변 규칙 6 비대상). 설계의 잡 내부 서술은 "저장 지점 = 인메모리 `_JOBS`"(`.api.md` 1067·1144·1148행)와 응답 계약이며 둘 다 유지된다 — `[S69]` 태그 절 없음. B-0 ⑨에서 설계가 `convert_service`의 다른 내부 이름(워커·큐·`_source_bytes`·`convert_tmp`)을 계약으로 적은 곳이 나오면 고치지 말고 보고.
- 마스터 계획 · 별지 본문 · 매뉴얼 무접촉(사용자 대면 변경 0).

## 3. 체크리스트

실행 순서 = §2 J 표(A → G). 소유 파일 밖을 고쳐야 할 것 같으면 **고치지 말고 보고**한다. 서브에이전트 공통: 서버 구동 금지(검증은 프로세스 내 · 리스너 신설 0) · 프로세스 일괄 종료(`taskkill /IM` 류) 금지 · 파일 수정은 Edit 도구.

### 묶음 B — 백엔드(backend-dev)

소유 파일: `backend/services/job_runner.py`(신설) · `backend/services/ttl_store.py`(신설) · `backend/services/convert_service.py` · `backend/services/import_run_service.py`(`_has_active_job` + 구독자 등록) · `backend/services/improve_service.py`(구독자 등록 + 저장소 2곳) · `backend/services/answer_key_service.py`·`applied_exam_service.py`·`split_service.py`(저장소 선언·purge만) · `backend/database.py`(PRAGMA 2줄). 그 밖 `backend/services/**` · `routers/**` · `models` · `schemas` · `alembic/**` · `main.py` · `prompts/**` 변경 0.

- [x] B-0 착수 실측(코드 0 · 결과를 §7에): ① 전체 테스트 기준선(`scripts/run-tests.ps1 -Full` — 1226 passed 예상 · 다르면 그 수가 기준선 · `test_applied_exam`의 2건은 `claude` CLI 미탐지 시 실패하는 환경 의존 — 회귀로 세지 않는다) ② 테스트 패치 지점 전수 — `backend/tests`에서 §1 ① 행의 이름을 `cs.`/`convert_service.` 접두로 쓰는 곳 · `setattr(…, "_…")` · `hook_job_`·`collect_job_failure` 패치 · `_CURRENT_JOB_ID`·`_QUEUE_PAUSED`·`_WORKER_STARTED` 직접 접근 · `_source_bytes`(§1 끝 문단과 대조 — 다르면 멈추고 보고) ③ §1 표의 줄 번호·시그니처 재확인 ④ `improve_service`·`applied_exam_service`의 모듈 수준 import 사슬에 `convert_service`가 없는지(§2 E 가설) ⑤ 엔진 연결에서 `PRAGMA busy_timeout`·`PRAGMA synchronous` 현재값(5000 · 2 예상) ⑥ 대기 중 취소 잡의 `convert_tmp/` 잔류 1회 재현(격리 디렉터리 — 일시정지 → 투입 → 취소 → 재개 → 파일 유무) ⑦ `_progress_snapshot`·`_job_ref`·`_terminate_process_tree`·`_register_job_proc`가 `convert_service`의 다른 심볼에 기대는지(기대면 §2 C 목록 조정 전 보고) ⑧ FB-55ⓓ 주석의 현재 줄 ⑨ 설계 3분할에서 `_JOBS|convert_tmp|워커|_source_bytes` Grep — 계약 서술 여부 ⑩ `convert_service.py`·`import_run_service.py` 줄 수.
- [x] B-1(PR-B) `job_runner.py` 신설 — §2 C "옮기는 것"을 본문 그대로 이동 · `register_handler`·`submit`·`get`·`is_active`·`configure` 추가. `job_runner.py`의 import가 표준 라이브러리 + `exceptions`뿐인지 확인.
- [x] B-2(PR-B) `convert_service` — 재수출·어댑터(§2 B) · 10 kind 늦은 결합 등록 · 실패 분류 함수 분리·주입 · `start_*` 10곳의 등록+투입을 `submit` 경유로(어댑터 `_ensure_worker` 호출 유지). → 게이트.
- [x] B-3(PR-C) 이벤트 — `job_runner.on_event` + 4종 발화(조건·순서 §2 D) · `import_run_service`·`improve_service` 구독자 · `convert_service`의 `hook_job_*` 4호출과 `:1344` 수집 호출 삭제.
- [x] B-4(PR-C) `_has_active_job` → `job_runner.is_active` · 지연 import 승격(§2 E — B-0 ④ 통과분만) · FB-55ⓓ 주석 이동. → 게이트 + Grep 수치 기록.
- [x] B-5(PR-D) `ttl_store.py` + 5곳 적용(§2 H — 전역 이름·락 객체 유지). → 게이트.
- [x] B-6(PR-E) `_source_bytes` 10곳 정리 + `_job_source_bytes` 헬퍼 · 삭제 규칙 ⓘⓙⓚ + 경로 확인 + 재시도 목록 · `database.py` PRAGMA 2줄(§2 G). → 게이트.
- [x] B-7(PR-F) 워커 사망 감지·재기동 + 루프 1회전·구독자 호출 예외 감싸기(§2 I · §2 D 끝 항). → 게이트.

### 묶음 F — 프론트

- 없음(`frontend/**` 변경 0 · dist 재빌드 불요).

### 묶음 V — 검증(메인 세션 · 테스트 작성은 backend-dev)

소유 파일: `backend/tests/test_job_runner_characterization.py`(신설) · `backend/tests/test_job_runner.py`(신설 — 새 동작) · `backend/tests/test_llm_dispatch.py`(**추가만**) · `backend/tests/test_prompt_snapshots.py`(ⓑ 1줄 삭제 · ⓒ 단언 1줄 추가) · `backend/tests/test_split_import.py`(`:349` 1줄 — PR-E) · `backend/tests/conftest.py`(격리 autouse에 새 모듈 상수가 필요할 때만 추가). 그 밖 기존 테스트 함수의 수정·삭제·skip 표시 0.

- [x] V-0(PR-A) 특성 테스트(§2 J ⓘ~ⓡ) — **B-1 이전에** 현행 코드에서 전건 통과 → 통과 수 N1 기록 · 덮지 못한 항목과 기존 테스트로 갈음한 항목을 §7에. 테스트가 워커 스레드·전역 상태를 남기지 않는지(끝에 잡 제거 · 일시정지 해제) 확인.
- [x] V-1(PR-A) FB-55ⓐ 스모크(N2) + ⓑⓒ — 현행 코드에서 통과 · ⓒ는 CRLF로 바꾼 사본에 끝 빈 줄을 넣어 **실패가 관찰되는지** 변이 확인 뒤 원복(`git status`로 잔존 0).
- [x] V-2(PR-D) 새 동작 테스트 — 연결 잡 진행 중 항목은 TTL이 지나도 남는다 · 잡 종료 + TTL 뒤 만료 · 연결 잡 없는 항목은 생성 기준(5곳 각각 또는 `TtlStore` 단위 + 적용 확인).
- [x] V-3(PR-E) 새 동작 테스트 — 완료·실패·실행 중 취소·**대기 중 취소** 4경로 뒤 격리 `convert_tmp` 파일 0 · `CONVERT_TMP_DIR` 밖 경로는 지우지 않는다 · 실패 수집이 tmp에서 읽은 바이트 = 원본 · 잡 레코드에 `_source_bytes` 키 없음 · 엔진 연결의 `PRAGMA busy_timeout` = 5000·`synchronous` = 1.
- [x] V-4(PR-F) 새 동작 테스트 — 핸들러가 `BaseException` 계열을 던져 워커가 죽은 뒤: 다음 투입(또는 목록 조회)에서 재기동 · 죽을 때 처리 중이던 잡 = `error` + `failed` 이벤트 1회 · 대기 잡은 등록순 실행 · 구독자가 예외를 던져도 다음 잡 처리.
- [x] V-5 PR별 게이트 기록(§2 J) — 전체 테스트 수 · 특성 테스트 diff 0 · 골든 diff 0을 §7 표로.
- [x] V-6 `scripts/invariant-scan.ps1` PASS(신규 위반 0 — 기준선 갱신 금지).
- [x] V-7 Grep 판정(§5 DoD 2~4의 패턴) 수치를 §7에.
- [x] V-8 프로세스 내 스모크(메인 세션 1회 · 서버 미구동 · LLM 호출 0): 격리 디렉터리에서 가짜 핸들러로 잡 1건 완료 → 목록 응답 모양 = 기존 스키마 · `convert_tmp` 0 · 리스너 신설 0.
- [x] V-9 CI: PR-A~G 각각 `backend`·`frontend` 2잡 통과. (PR-A~F 통과 · PR-G는 머지 시 확인)

### 묶음 D — 문서

- [x] D-1 이 문서 체크박스 `[x]` · §7 완료 기록(커밋·PR · B-0 실측 · 게이트 표 · N1·N2 · 지연 import 전후 · 줄 수 전후 · 어댑터·임시 이음매 목록(V3-07 인계) · 변이 확인 · 스모크 · 검토 결과).
- [x] D-2 `v3.plan.md` — V3-05 절 `← 완료(날짜): stage-69` 1줄(실측 = 10 kind · 훅 4종 · 지연 import 12 → N · 테스트 정정 1줄 + DoD 해석 포함) · §2 G2 행에 "V3-05 조각 완료" 추기 · §8 V-R4 행에 이 stage의 이음매 추기.
- [x] D-3 설계 3분할 · 마스터 계획 · 매뉴얼 · `frontend/**` · `prompts/**` · `routers/**` **무접촉** 확인(diff 0).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **잡 영속화(V3-06)** — `jobs` 테이블 · DDL · Alembic · write-through · 기동 시 재투입 · `interrupted` 상태 · 2레인 · `main._expire_stale_import_runs` 대체. 잡은 인메모리 + TTL 그대로(재시작 시 소실).
- **`convert_service` 분할(V3-07)** — `_do_*` 핸들러·`start_*`/`get_*`/`apply_*`의 다른 모듈 이동 · 빌더 통합 · 디스패치(`_dispatch_engine_call`·`_run_llm_with_fallback`)의 `llm_runner` 이전 · 어댑터·재수출·`jobs` 인자 제거 · 테스트 패치 지점 일괄 이전 · `test_llm_dispatch.py`의 죽은 `_source_bytes` 대입 정리.
- **잡 레코드 모양 변경** — `_new_job_base`의 키 추가·개명(삭제는 `_source_bytes` 1개뿐) · 내부 상태 literal(`running` = 대기·실행 공용) 정리 · `_job_ref`를 핸들러 등록 정보로 재설계.
- **동시성·순서 변경** — 워커 수 · 큐 우선순위 · 죽은 워커가 처리하던 잡의 재실행 · 타임아웃·TTL 값.
- **API·응답 계약** — 라우터(`routers/llm.py` 등) · 스키마 · `error_info` 어휘·문구 · 새 `kind` · 새 엔드포인트(워커 상태 조회 등) · 프론트 표시.
- **`convert_tmp/` 일괄 청소** — 기동 시 디렉터리 비우기 · 오래된 파일 쓸기(V3-06이 재투입에 임시 파일을 쓸 수 있다 — 그 설계와 함께) · 기존 잔류 파일의 자동 삭제. `sources/`·`sources/images/`·`import/**`·`backups/` 무접촉.
- **PRAGMA 그 밖** — `busy_timeout` 값 조정 · `cache_size`·`mmap_size`·`temp_store`·`wal_autocheckpoint` · 연결 풀 설정 · `backup_service` 연결.
- **세션 저장소의 영속화·항목 모양 통일** · `preview_store`(FB-40ⓒ 포함) · 프론트(FB-40ⓕ).
- **프롬프트** — `prompts/**` · 빌더 · `prompt_store` · FB-55ⓔ. stage-68 골든 재생성 금지.
- **기존 테스트 수정**(§2 B의 1줄 외) · skip·xfail 표시 · `invariant-baseline.json` 갱신 · PR-A 이후 특성 테스트 수정.
- **신규 의존 0** · DDL · Alembic · settings 키 · 설계 3분할 · 마스터 계획 · 매뉴얼 · CLAUDE.md · stage-54 캡처 지시서.

## 5. DoD

**실행 검증**

1. **외부 계약 무변**: B-0 기준선 전건이 무수정 통과(기존 테스트 파일 diff = §3 묶음 V 소유 목록의 허용분뿐 — `git diff`로 확인) · V-0 특성 테스트 N1건이 PR-A(운영 코드 0줄)에서 통과했고 PR-B~F 내내 그 파일 diff 0으로 통과 · `routers/**`·`schemas/**` diff 0.
2. **단방향 의존**(Grep): `job_runner.py`에서 `^\s*(from|import)\s.*(convert_service|import_run_service|improve_service|llm_|database|models)` **0건** · `backend/services`(테스트 제외)에서 `convert_service\._JOBS` **0건** · `convert_service.py`에서 `hook_job_`·`collect_job_failure` **0건**.
3. **핸들러 등록**: `register_handler(` 호출 = 10(kind 10) · `job_runner`의 처리 함수에 kind 문자열 분기 0(`_job_ref`의 참조 표 제외).
4. **지연 import 절반 이하**: `convert_service.py`에서 `^\s{4,}(from|import) ` = **6 이하**(기준선 12). 미달이면 §2 E 끝 항대로 보고(본문 이동으로 맞추지 않는다).
5. **`_source_bytes` 제거**: `backend/services`에서 `_source_bytes` **0건**(테스트 제외 — `source_bytes` 인자명은 무관).
6. **잡 종료 후 `convert_tmp/` 잔류 0**: V-3의 4경로 통과 + V-8 스모크에서 0 · `CONVERT_TMP_DIR` 밖 삭제 0.
7. **FB-40**: ⓐ V-2 통과 · 5곳이 `TtlStore`를 쓴다(Grep `TtlStore(` = 5) ⓔ V-4 통과.
8. **FB-55**: ⓐ 스모크 N2건 통과(판별군 4 × 묶음 3을 덮는다 — 덮지 못한 조합은 §7에) ⓑ `_B` 0건 ⓒ 변이 확인에서 실패 관찰 ⓓ 주석 이동.
9. **PRAGMA**: 엔진 연결에서 `busy_timeout` = 5000 · `synchronous` = 1 · `journal_mode` = wal · `foreign_keys` = 1.
10. `scripts/run-tests.ps1 -Full` = 기준선 + N1 + N2 + 새 동작 테스트 · 실패 0 · `scripts/invariant-scan.ps1` PASS(기준선 갱신 0) · CI 2잡이 PR-A~G 전부 통과 · stage-68 골든 diff 0 · `frontend/**`·설계 3분할·마스터 계획·매뉴얼·`prompts/**`·`alembic/**` diff 0.

**사용자 확인** — 없음(사용자 대면 변경 0). 발행 뒤 실사용에서 잡 센터·반입·백업 복원에 이상이 보이면 FB 등재로 처리한다.

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.07.7(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정). 항목에 "의도된 동작 변경 5건"(§2 A)을 사용자 말로 명기.
2. `VERSION` · tag · `CLAUDE.md` 머리 버전 줄은 발행 시(release PR)에만.
3. `docs/01-plan/stage-index.md` 69행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **V3-P2 행은 §1 잔류**(상태 `미편성` 유지 · 비고의 "V3-05 = stage-69 편성"을 "V3-05 완료(stage-69 · 날짜)"로 · 잔여 = 06·07) · **FB-40 행**: 잔여 ⓒⓕ가 남으므로 종결하지 않고 상태를 `미편성`으로 되돌리며 비고를 "ⓐⓔ 완료(stage-69 · 날짜) · ⓒⓕ 잔여"로 · **FB-55 행**: 같은 방식(ⓐ~ⓓ 완료 · ⓔ 잔여 = V3-07 재론) · `scripts/backlog-scan.ps1` PASS 확인. 범위 밖 발견(살리지 못한 패치 지점 · 순환 사슬 · 설계의 내부 이름 계약 등)은 `/backlog`로 새 FB 또는 V3-P2 행 비고(이 문서에 구현 추가 금지).
5. 출처 추기 — 별지 §13 **FB-40**·**FB-55** 행 `← 완료(날짜): stage-69`(완료 소항목·잔여 명시) · `v3.plan.md` V3-05·G2·V-R4(D-2).
6. 설계 3분할 · 마스터 계획 = **무접촉**.
7. 매뉴얼 = **갱신 불요**(사용자 대면 변경 0).
8. 다음 = backlog V3-P2의 V3-06(잡 영속화 — 핵심 · DDL · G1 · 착수 전 결정 = 멱등성 V-R2) 편성(`/stage-plan`).

## 7. 완료 기록

### 커밋·PR (전부 2026-12-07 · main 머지)

| PR | 번호 | 내용 | 머지 커밋 | CI(`backend`·`frontend`) |
|---|---|---|---|---|
| 편성 | #151 | 이 지시서 · index 행 · backlog 상태 · 출처 추기 | — | — |
| PR-A | #152 | 특성 테스트 85 + FB-55ⓐ 스모크 40 + FB-55ⓑⓒ(운영 코드 0줄) | `68e99db` | 통과 |
| PR-B | #153 | 단계 1 — `job_runner.py` 신설·기계적 이동 | `f44d679` | 통과 |
| PR-C | #154 | 단계 2 — `on_event` 구독 · `is_active` · 지연 import 축소 + FB-55ⓓ | `a5ec968` | 통과 |
| PR-D | #155 | 단계 3 — `ttl_store.py` · 5곳 적용 | `9805aea` | 통과 |
| PR-E | #156 | 단계 4 — `_source_bytes` 제거 · tmp 정리 · PRAGMA 2줄 | `4c09872` | 통과 |
| PR-F | #157 | 단계 5 — 워커 사망 감지·재기동 + 검토 반영 커밋 `457a645` | `9208a63` | 통과 |
| PR-G | #158 | 완료 절차 문서(이 기록 · 코드 0) | `e5f773e` | 통과 |

### B-0 착수 실측 (2026-12-07)

- ① 기준선 = **1226 passed · 실패 0**(`test_applied_exam` 환경 의존 2건도 통과).
- ② 패치 지점: §1 끝 문단과 일치(`_JOBS` 재대입 4 · `_source_bytes` 읽기 1 · 함수 패치 목록) + **어긋남 2건** — ⓘ `cs._CURRENT_JOB_ID` 직접 대입 11곳(`test_job_center.py`) → §2 B 보완 항(속성 위임) ⓙ 열거 밖 이름 8개 직접 사용(`_process_job` `test_job_center.py:278·302` · `_terminate_process_tree` `:809` · `_job_ref` `test_explanation_extra.py:172` · `_job_list_item` `test_import_runs.py:371·752·776·777` · `_run_hook_snapshot` `:425` 등) → 어댑터·재수출. `hook_job_*`·`collect_job_failure`를 패치하는 기존 테스트 0 · `_QUEUE_PAUSED`·`_WORKER_STARTED` 접근 0.
- ③ §1 표 줄 번호·시그니처 전부 일치(`_source_bytes` 10곳 · 지연 import 12 · 역방향 11).
- ④ `improve_service`·`applied_exam_service`의 모듈 수준 import 사슬에 `convert_service` 없음(새 인터프리터 실측) — §2 E 가설 확인.
- ⑤ 엔진 연결 PRAGMA: `busy_timeout=5000` · `synchronous=2` · `journal_mode=wal` · `foreign_keys=1`(예상과 일치).
- ⑥ 대기 중 취소 잡의 tmp: 일시정지 → 투입 → 취소 → 재개 뒤 파일 **잔류** 재현(상태 `cancelled` · 대조군 `done` 잡은 삭제).
- ⑦ 심볼 의존: `_purge_expired_jobs` → `JOB_TTL` · `_progress_snapshot` → `_estimate_eta_ms`(함께 이동 · `get_*` 9곳이 호출 → 어댑터) · `_terminate_process_tree` → `os`·`subprocess`·로거 · `_register_job_proc` → `_JOBS`·락뿐 · `_job_ref` 순수 매핑 · `_process_job` → 예외 클래스들·`_fallback_error_info`(§2 C 주입으로 해소).
- ⑧ FB-55ⓓ 주석 = `convert_service.py:1775~1776`(`cli_path` 분기 안 · 실제 임베드 분기는 `:1785~1786`).
- ⑨ 설계 Grep: 계약 서술 없음 · 포인터만(`.api.md:1067` "`convert_service._JOBS`·TTL"·"잡 kind 8종" · `:1144` · `:1148` 백엔드 파일 포인터 = `convert_service.py`) — 추출 뒤 포인터 드리프트 후보(무수정 · 완료 시 `/backlog`).
- ⑩ 줄 수: `convert_service.py` 3797 · `import_run_service.py` 1194.

### PR-A (운영 코드 0줄)

- **N1 = 85**(`test_job_runner_characterization.py` — 실제 워커 스레드 · 3회 연속 통과) · **N2 = 40**(FB-55ⓐ — `_do_convert`·`_do_answer_key_job`·`_regression_run_case` × 4군 × 3엔진 = 36 + `_skip_source_save` × 4군 · 덮지 못한 조합 0) · 전체 **1351 passed** · `invariant-scan` PASS.
- §2 J ⓘ~ⓡ 전 항목을 덮음. 기존 테스트와 겹치는 항목(대기·실행 중 취소 · 경합 · 지우기 · 일시정지 · 목록 파생·정렬 = `test_job_center.py`의 `test_cancel_*`·`test_race_cancel_wins_*`·`test_dismiss_*`·`test_pause_*`·`test_list_jobs_*`)은 그쪽이 `_CURRENT_JOB_ID` 직접 대입 방식이라 **실제 워커 경유**로 보완해 넣었다. 의도적 제외 = 대기 중 취소 tmp 잔류 · 연결 잡 진행 중 만료 · 훅 예외의 워커 사망 · `_source_bytes` 키 존재.
- FB-55ⓑ `_B` 삭제 · ⓒ 단언 추가 + **변이 확인**: `prompts/answer_key.md`를 CRLF + 끝 빈 줄로 바꾸자 새 단언에서 실패(기존 `:333` 단언은 통과) → 원복(SHA256 동일 · `prompts/**` diff 0).

### PR-B (단계 1 — 기계적 이동 · 의도된 변경 0)

- `job_runner.py` 신설(688줄 · import = 표준 라이브러리 + `exceptions`) · `convert_service.py` 3797 → 3374줄. 게이트: 전체 **1351 passed** · `backend/tests` diff 0 · `invariant-scan` PASS · `register_handler(` 10.
- **지시서 대비 차이(수용)**: ⓘ `classify_failure(exc, job, job_id)` — 미분류 예외 로그 문구에 `job_id`가 들어가 인자 1개 추가 ⓙ `submit(job_id, job, *, wake=None)` — `start_*`가 `wake=_ensure_worker`(어댑터)를 넘겨 `test_explanation_extra`의 무력화가 유지된다 ⓚ **임시 파일 삭제는 `convert_service._cleanup_job_tmp`에 남기고 `configure(cleanup=…)`로 주입** — 삭제 2줄을 `job_runner`로 옮기면 불변 검사(fs-mutate · 파일 단위 기준선)가 신규 위반으로 잡고 기준선 갱신은 §4 금지 · `CONVERT_TMP_DIR`도 `convert_service`에 있어 PR-E의 경로 확인이 이 함수 몫이 된다 ⓛ `_terminate_process_tree` 경고 로그의 로거 이름 `services.convert_service` → `services.job_runner`(문구 무변 · 단언하는 테스트 0) ⓜ PR-B 한정 임시 수단 = 훅 4종 + 실패 수집을 `configure`의 콜백 5개로 주입(PR-C에서 `on_event`로 대체).
- **V-R4 임시 이음매(V3-07 인계)**: 같은 객체 재수출 = `_JOBS`·`_JOBS_LOCK`·`_QUEUE`·`_QUEUE_RESUME_EVENT`·`_ETA_SAMPLES`·`_ETA_LOCK`·`_ETA_MAX_SAMPLES`·`_TERMINAL_JOB_STATES`·`JOB_TTL`·`_JobCancelled` · 함수 어댑터 = `_set_phase`·`_touch_activity`·`_record_eta_sample`·`_estimate_eta_ms`·`_progress_snapshot`·`_ensure_worker`·`_worker_loop`·`_process_job`·`_run_hook_snapshot`·`_purge_expired_jobs`·`has_active_jobs`(둘은 `jobs` 인자 이음매)·`cancel_job`·`dismiss_job`·`pause_queue`·`resume_queue`·`is_queue_paused`·`_job_list_status`·`_job_ref`·`_job_list_item`·`list_jobs_overview`·`_raise_if_cancelled`·`_terminate_process_tree`·`_register_job_proc` · 속성 위임 = `_ConvertServiceModule._CURRENT_JOB_ID`.

### PR-C (단계 2 — 이벤트 구독 · 의도된 변경 0)

- `job_runner.on_event` + 4종 발화 · `event_snapshot`(기존 훅 스냅숏 키 + `engine`·`source_filename`·`tmp_path`·`error_info`·`raw_output`·`source_bytes`(PR-E에서 제거)) · 구독자 = `improve_service`(`failed` · kind 3종 필터) → `import_run_service`(4종 · `run_id` 없으면 건너뜀) · PR-B 임시 콜백 5개 제거(`configure` = `cleanup`·`classify_failure`만).
- **지연 import 12 → 4**(잔여 = `fetchers.registry` 2 · `split_service` 2) · `_has_active_job` → `job_runner.is_active` · 새 인터프리터 단독 import 5종(`convert_service`·`improve_service`·`import_run_service`·`applied_exam_service`·`main`) 순환 0 · FB-55ⓓ 주석을 `mode == "embedded"` 분기로 이동.
- 게이트: 전체 **1351 passed** · `backend/tests` diff 0 · `invariant-scan` PASS · Grep = `convert_service.py`의 `hook_job_`·`collect_job_failure` 0 · `services`의 `convert_service\._JOBS` 0 · `job_runner.py` 금지 import 0.
- **지시서 대비 차이(수용)**: 구독자 호출 순서 "수집 → 반입 건 훅"을 `convert_service`의 import 순서가 아니라 **`import_run_service`가 `improve_service`를 모듈 수준에서 먼저 import**하는 것으로 고정(어느 모듈이 먼저 로드돼도 등록 순서 동일). `_run_hook_snapshot` 어댑터는 기존 키만 돌려준다.

### PR-D (단계 3 — `TtlStore` · 의도된 변경 ②)

- `ttl_store.py` 신설(import = 표준 라이브러리 + `job_runner`) · 5곳 적용(`ttl_store.TtlStore(` 5건 — `answer_key` 1 · `applied_exam` 1 · `improve` 2 · `split` 1) · 모듈 전역 이름은 저장소의 같은 dict·락 객체(`Lock` 그대로) · purge 함수 이름 유지(1줄 위임) · `job_runner.finished_at(job_id)` 접근자 1개 추가.
- stamp 5곳과 `_finished_at`이 모두 `datetime`이라 변환 없이 비교. purge는 저장소 락 아래에서 후보만 뜨고 잡 조회는 락 밖 · 제거 때 재확인(판정 뒤 연결 잡이 바뀐 항목은 건너뜀).
- 새 동작 테스트 `tests/test_job_runner.py` **30건**(`TtlStore` 단위 10 + 5곳 × 4시나리오) · 전체 **1381 passed** · 기존·특성 테스트 diff 0 · `invariant-scan` PASS · 단독 import 7종 순환 0.
- **지시서 대비 차이(수용)**: stamp 키가 없는 항목은 만료하지 않는다(종전 split만 그랬고 4곳은 `KeyError` — 도달 불가 입력의 방어).

### PR-E (단계 4 — `_source_bytes` 제거 · tmp 정리 · PRAGMA · 의도된 변경 ①④⑤)

- 읽기 헬퍼 = `convert_service._read_job_source(job)`(지시서의 `_job_source_bytes`는 DoD 5의 Grep에 걸려 개명) · 쓰기 4곳·기본값 1곳 삭제 · `event_snapshot`의 `source_bytes` 필드 제거(실패 수집 구독자가 `snap["tmp_path"]`에서 읽는다 · `failed` → 삭제 순서).
- 삭제 = `convert_service._cleanup_job_tmp(paths) -> 실패 경로 목록`(모듈의 유일한 `unlink` · 호출 시점의 `CONVERT_TMP_DIR` 직속만 · `OSError` = 경고 + 반환) · 재시도 목록 = `job_runner._PENDING_TMP`(`JOBS_LOCK` 아래 · `purge_expired` 맨 앞에서 재시도) · `job_runner.release_tmp(job)`가 ⓘ `process_job`의 `finally`(이벤트 뒤) ⓙ 대기 중 취소 = `cancel` 안 `cancelled` 이벤트 뒤 즉시 ⓚ 실행 중 취소 = ⓘ에서 호출. `job_runner.py` 파일 변경 호출 0.
- `database.py` 리스너에 `busy_timeout=5000`·`synchronous=NORMAL` 2줄 · `test_split_import.py:349` 정정 1줄(`_tmp_path` 파일 읽기 — 단언 무변).
- 새 동작 테스트 +11(`test_job_runner.py` 41건) · 전체 **1392 passed** · 특성 테스트·FB-55ⓐ 스모크 diff 0 · `prompts/**`·골든 diff 0 · `invariant-scan` PASS.
- **DoD 5 해석**: `backend/services`의 `_source_bytes` 부분 문자열에는 무관한 기존 함수명 `preview_store.read_source_bytes`(+호출 5곳)가 걸린다 — 잡 키 참조(`(?<![A-Za-z])_source_bytes`)는 **0건**.

### PR-F (단계 5 — 워커 사망 감지·재기동 · 의도된 변경 ③)

- 사망 판정 = `job_runner._WORKER_THREAD`(`None` = 시작된 적 없음 · 객체가 있고 `is_alive()` 거짓 = 죽음 — `WORKER_STARTED` 플래그 제거). `ensure_worker()`(투입)는 없으면 시작·죽었으면 복구 · `list_overview()`·`has_active_jobs()`는 **죽었을 때만** 복구(시작된 적 없으면 띄우지 않는다).
- 복구 순서: `WORKER_LOCK` → `JOBS_LOCK` 아래에서 처리 중이던 잡을 `error` 확정(`_finished_at` · 기존 미분류 분류값) → `CURRENT_JOB_ID` 해제 → 새 스레드 → 락 밖에서 `failed` 1회 → `release_tmp`. 재실행 0 · 대기열·일시정지 무변.
- 예방: `_emit` 구독자별 `try/except Exception` · `release_tmp` 예외 = 경고 + 재시도 목록 · 워커 루프 1회전 `Exception` 감싸기(잡이 종료 전이면 `error` 확정) · `BaseException`은 삼키지 않는다.
- **지시서 대비 차이(수용)**: `CURRENT_JOB_ID` 해제를 `finally`에서 정상·`Exception` 경로로 옮김(사망 시점에 남아 있어야 복구가 잡을 찾는다) · `process_job`의 `finally`는 `BaseException` 때 `release_tmp`를 건너뜀(복구가 이벤트 뒤에 삭제).
- 새 동작 테스트 +11(`test_job_runner.py` 52건) · 전체 **1403 passed × 3회 연속** · 기존·특성 테스트 diff 0 · `invariant-scan` PASS.
- 남은 지연(설계상 허용): 죽은 워커의 잡은 다음 투입·목록 조회·활성 확인 때 `error`로 확정된다(잡 센터가 폴링하므로 실사용에선 수 초).

### 검토 (stage-reviewer · opus · 2026-12-07)

- 판정 **조건부 통과** — DoD 1~9 충족 · DoD 10 코드 충족(기록·PR-G CI 대기) · 치명 0 · 중요 0 · 경미 5.
- **수정(PR-F 추가 커밋)**: ① 실행 중 취소 → [지우기] → 핸들러 복귀 시 tmp 잔류 — `process_job`이 원래 레코드 참조로 `release_tmp` · 사망 복구도 `_CURRENT_RECORD`(워커가 집은 `(job_id, 레코드)`)로 같은 경로 폐쇄 ③ 실패 분류 함수가 예외를 내면 `error_info`·`failed` 누락 — `_classify_safely`(기본 분류 폴백 · 기존 미분류 값) ④ 사망 복구 로그의 빈 traceback — 실제 `RuntimeError` 컨텍스트에서 분류 ⑤ `TtlStore.purge` 제거 직전 재확인에 stamp 비교 추가 + 약한 단언 1곳 보강. 새 테스트 +4(`test_job_runner.py` 56건) · 전체 **1407 passed × 3회** · `invariant-scan` PASS.
- **미수정 → 백로그 등재**: ② fetch 파일 모드에서 판별(`_detect_import_format`)이 실패하면 `_tmp_path` 기록 전이라 tmp 잔류(기존 누수 · 고치면 실패 수집이 원본 바이트를 받게 돼 동작이 달라진다) · 사망 복구가 죽은 잡의 CLI 하위 프로세스를 종료하지 않음(R24 부류 · `BaseException` 사망 한정) · 설계 `.api.md:1067·1148`의 `convert_service` 파일 포인터·"잡 kind 8종" 드리프트(B-0 ⑨).
- 검토가 확인한 §2 A③의 부수 차이: 구독자 예외를 삼키게 되면서 ⓘ `done` 훅이 예외를 내도 잡이 `error`로 뒤집히지 않는다 ⓙ 취소 API가 훅 예외로 500을 내지 않는다.
- 참고: 기준 커밋 표기 — 구현 전 기준은 편성 커밋 `bc4c0ba`(머지 커밋 해시는 로컬 워크트리에 없음).

### V-8 프로세스 내 스모크 (메인 세션 · 2026-12-07)

- 격리 디렉터리 + 가짜 `_do_convert`로 잡 1건: `done` · 핸들러가 `_read_job_source`로 tmp 원본 바이트 수신 · 이벤트 `started → done` · 목록 응답 = `{items, queue}` · 항목 키 14개가 `schemas/llm.py`의 잡 목록 항목과 일치 · 격리 `convert_tmp` 잔류 0 · `_source_bytes` 키 없음 · 서버·리스너·`study.db` 생성 0.

### 게이트 표 (V-5 · V-6)

| PR | 전체 테스트(`run-tests.ps1 -Full` · 실패 0) | 특성 테스트 파일 diff | stage-68 골든·`prompts/**` diff | `invariant-scan` | CI 2잡 |
|---|---|---|---|---|---|
| (기준선) | 1226 passed | — | — | — | — |
| PR-A | **1351 passed**(+N1 85 · +N2 40) | (생성) | 0 | PASS | 통과 |
| PR-B | 1351 passed | 0 | 0 | PASS | 통과 |
| PR-C | 1351 passed | 0 | 0 | PASS | 통과 |
| PR-D | 1381 passed(+새 동작 30) | 0 | 0 | PASS | 통과 |
| PR-E | 1392 passed(+11) | 0 | 0 | PASS | 통과 |
| PR-F | 1403 passed(+11) | 0 | 0 | PASS | 통과 |
| PR-F 검토 반영 | **1407 passed**(+4 · 3회 연속) | 0 | 0 | PASS | 통과 |

- 최종 = 기준선 1226 + N1 85 + N2 40 + 새 동작 56(`test_job_runner.py`) = **1407** · `invariant-scan` 기준선 갱신 0(전 PR).
- 기존 테스트 파일의 변경 = §3 묶음 V 허용분뿐(`test_llm_dispatch.py` 추가 · `test_prompt_snapshots.py` ⓑ 1줄 삭제·ⓒ 단언 1줄 추가 · `test_split_import.py:349` 1줄).

### Grep 판정 (V-7 — `backend/services` · 테스트 제외)

| 패턴(DoD) | 기대 | 실측 |
|---|---|---|
| `job_runner.py`의 금지 import(DoD 2) | 0 | **0** |
| `services`의 `convert_service\._JOBS`(DoD 2) | 0 | **0** |
| `convert_service.py`의 `hook_job_`·`collect_job_failure`(DoD 2) | 0 | **0** |
| `register_handler(` 호출(DoD 3) | 10 | **10** |
| `convert_service.py`의 `^\s{4,}(from\|import) `(DoD 4) | 6 이하(기준선 12) | **4**(`fetchers.registry` 2 · `split_service` 2) |
| 잡 키 `_source_bytes`(DoD 5 — 해석은 PR-E 절) | 0 | **0**(무관한 `preview_store.read_source_bytes` 제외) |
| `ttl_store.TtlStore(`(DoD 7) | 5 | **5** |

### 줄 수 전후

- `convert_service.py` 3797 → **3354**(PR-B 직후 3374) · `job_runner.py` 신설 **774**(PR-B 직후 688) · `ttl_store.py` 신설 · `import_run_service.py` 1194 → 1230.

### DoD 판정

1. 외부 계약 무변 — **충족**: 기준선 1226건이 허용분 외 무수정 통과 · 특성 테스트 85건이 PR-A(운영 코드 0줄)에서 통과한 뒤 PR-B~F 내내 파일 diff 0 · 라우터·스키마 무접촉(검토 확인).
2. 단방향 의존 — **충족**: Grep 3패턴 0건.
3. 핸들러 등록 — **충족**: `register_handler(` 10(kind 10 전부 명시 등록).
4. 지연 import 절반 이하 — **충족**: 12 → 4.
5. `_source_bytes` 제거 — **충족**: 잡 키 참조 0건(Grep 해석 = PR-E 절).
6. `convert_tmp/` 잔류 0 — **충족**: V-3의 4경로 + V-8 스모크 0 · `CONVERT_TMP_DIR` 밖 삭제 0(경로 확인 테스트) · 검토에서 나온 "실행 중 취소 → [지우기]" 경로도 폐쇄. 남은 누수 1경로(fetch 파일 모드 판별 예외 — stage-69 이전부터)는 미수정 등재(FB-56ⓐ).
7. FB-40 — **충족**: ⓐ V-2 통과 · `TtlStore(` 5 ⓔ V-4 통과.
8. FB-55 — **충족**: ⓐ N2 40건(판별군 4 × 묶음 3 × 엔진 3 + `_skip_source_save` 4 · 덮지 못한 조합 0) ⓑ `_B` 0건 ⓒ 변이에서 실패 관찰 후 원복 ⓓ 주석 이동.
9. PRAGMA — **충족**: 엔진 연결 `busy_timeout` 5000 · `synchronous` 1(종전 2) · `journal_mode` wal · `foreign_keys` 1(V-3 단언).
10. 종합 게이트 — **충족**(PR-G CI만 머지 시 확인): 1407 passed · 실패 0 · `invariant-scan` PASS(기준선 갱신 0) · CI 2잡 #152~#157 통과 · 골든 diff 0 · 프론트·설계 3분할·마스터 계획·매뉴얼·`prompts/**`·`alembic/**` 무접촉.

### V3-07 인계 (임시 이음매 — V-R4)

- 정본 목록 = 위 "PR-B" 절의 **V-R4 임시 이음매** 항(같은 객체 재수출 10 · 함수 어댑터 23 · `jobs` 인자 2 · 모듈 속성 위임 `_CURRENT_JOB_ID`).
- 그 목록 밖(PR-B의 주입 2종 + PR-C~F에서 늘어난 것): ⓘ `_run_hook_snapshot` 어댑터 — `job_runner.event_snapshot`에서 기존 훅 키만 골라 돌려준다(테스트 `test_import_runs.py`가 직접 호출) ⓙ `convert_service._cleanup_job_tmp` + `job_runner.configure(cleanup=…)` 주입 — 삭제 호출을 `convert_service`에 남긴 이유는 불변 검사 fs-mutate 기준선(파일 단위)이고, V3-07에서 `CONVERT_TMP_DIR`와 함께 옮기려면 기준선 갱신 여부를 그 편성에서 먼저 정한다 ⓚ `tests/test_llm_dispatch.py`의 죽은 `job["_source_bytes"] = …` 대입(§2 B — 무해 · 일괄 정리 대상) ⓛ `configure(classify_failure=…)` 주입(실패 분류 함수가 `convert_service`에 남아 있다).
- 이 stage가 없애지 않은 역방향 지연 import(다른 서비스 → `convert_service` — 편성 실측 11줄 중 `import_run_service` 1줄만 제거 · 현재 수는 V3-07 편성 때 재실측)와 `convert_service.py`의 잔여 4줄도 V3-07 몫(G2 판정 = 5곳 이하).

### 남은 것

- **발행**: v2.07.7 — release PR에서 `VERSION`·tag·CLAUDE.md 버전 줄·이 문서의 archive 이동.
- **등재(미수정)**: 별지 §13 **FB-56** ⓐ fetch 파일 모드 판별 예외 시 tmp 잔류(권고 V3-07) ⓑ 워커 사망 복구가 CLI 하위 프로세스를 종료하지 않음(권고 V3-06) ⓒ 설계 `.api.md` 잡 저장 지점 포인터 드리프트(권고 V3-06 설계 갱신).
- **잔여(행 미종결)**: FB-40 ⓒⓕ · FB-55 ⓔ · V3-P2의 V3-06·07.
- 다음 = V3-06 잡 영속화 편성(`/stage-plan` — 핵심 · DDL · G1 · 착수 전 결정 = 멱등성 V-R2).
