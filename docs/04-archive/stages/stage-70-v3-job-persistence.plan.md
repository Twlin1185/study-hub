# Stage 70 — V3-06 잡 영속화: `jobs` 테이블 · 기동 복구(대기 잡 재투입 · 실행 중 잡 `interrupted`) · 2레인(bulk / interactive) · 보존 정책 + 사소 동승(FB-56 ⓑⓒ) (v2.0.x · 핵심)

> 상태: **완료(2026-12-08 · v2.08.1 발행 2026-12-08 — 사용자 위임 발행("끝나면 알아서 발행까지 진행해") · DoD 11 실제 서버 재시작은 미실시 상태로 발행, 발행 뒤 사용자 확인)** — 구현 PR #161~#166 + 검토 수정 #167 + 문서 PR · Opus 검토 조건부 통과 → 중요 1·경미 4 수정 → 재검토 통과 · U1·U2 = 권고안 확정(회신 없음) · 경위 = §7 · 편성 2026-12-08 · 번호 70 · 선행 = V3-05(stage-69 · v2.07.7 발행) **충족** · 진행 중 stage 0 · **사용자 확정 대기 2건(비차단 — §2 H의 U1·U2 · 권고안을 기본값으로 적었고, 회신이 없으면 권고안으로 구현한다 · 이견 시 해당 규약만 교체)** · 그 밖의 §2는 위임 판정(2026-12-08 "알잘딱") = 권고안 확정 · **사용자 확인 항목 1**(§5 — 실제 서버 재시작 1회).
> **버전 영향: 핵심**(CHANGELOG 머리 규약 ③ — "저장 계약(DDL/API) 변경 · 새 기능 표면"): `jobs` 테이블 신설(DDL 1 · Alembic 1) + 재시작 복구·2레인이라는 새 동작 표면 + 잡 목록 응답 가산(`interrupted` · `lane`). `v3.plan.md`가 V3-06을 "(핵심 · DDL)"로 명기 · 게이트 **G1** 담당. → 산출 버전 = 규약 ② MM+1·PP=1 = **v2.08.1 예정**(완료·발행 순서로 확정 — 선점 없음). 핵심 = 단독 편성이 원칙이나 FB-56 ⓑⓒ는 등재 권고가 "V3-06과 함께"라 동승(§2 Q). 마스터 §14 **M44** · §15 **R52** · §6.2 `jobs` DDL 등재(이 편성에서) · §5 F 행 추가 없음(기존 F48 작업 센터의 동작 확장 — 새 기능 번호 불요).
> 생성 경위: `backlog.md` §1 **V3-P2**(정본 `v3.plan.md` §4 P2 **V3-06** — 게이트 **G1** · 리스크 **V-R2** 멱등성) + 동승 **FB-56 ⓑⓒ**(별지 §13 — stage-69 검토·B-0 범위 밖 발견). 잔여로 남기는 것: FB-56 ⓐ(V3-07) · V3-P2의 V3-07.
> 정본 포인터: 범위·순서·DoD = `v3.plan.md` V3-06 · 원칙 = 같은 문서 §1 · 멱등성 = §8 **V-R2** · 패치 지점 = §8 **V-R4**(재수출·어댑터는 V3-07까지 유지) · **DDL = 마스터 §6.2 `jobs`(단일 출처 — 이 문서에 다시 적지 않는다)** · 응답 계약 = 설계 `.api.md` **§4.37 `[S70]`**(+ §4.24 `[S70]` 추기) · 화면 = `.screens.md` §5.14 `[S70]` · 리스크 = 마스터 §15 **R52** · 불변 규칙 1·3·4·6·9·10 · D10/R40(신규 의존 0).

## 1. 범위 (코드 실측 2026-12-08 — stage-69 완료 후 · `backend/services/`)

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Read·Grep 근거 `파일:라인`) |
|---|---|---|---|
| **V3-06 ① `jobs` 테이블 + write-through**(backlog §1 V3-P2 · `v3.plan.md` 단계 1) | 기능(DDL) | 잡 메타를 DB에 미러 — 메모리 정본 · 동작 무변 | 잡 저장 지점 = 인메모리뿐: `job_runner.py` `JOBS` `:28` · `QUEUE` `:30` · `JOB_TTL` 1h `:26` · 모듈 머리 "DB 접근 0"(`:4` · import = 표준 라이브러리 + `exceptions` `:14~22`). 잡 레코드 모양 = `convert_service._new_job_base` `:1827~1866`(내부 `status` literal은 대기·실행 공용 `"running"` `:1831` — 실제 실행 여부는 `job_runner.CURRENT_JOB_ID` `:39`). 등록 지점 = `job_runner.submit` `:185~191`(등록 → 워커 확인 → 큐 투입) · 호출 11곳(`start_*` — `convert_service.py:1799·1928·1971·2179·2400·2537·2739·2937·3033·3251·3334`). Alembic head = `f3a7c9e2b815`(`alembic/versions/f3a7c9e2b815_s63_exam_ref.py:22` — 리비전 9개 단일 사슬) |
| **V3-06 ② 정본 전환 · 기동 복구**(단계 2) | 기능 | 기동 시 `queued` 재투입 · `running` → `interrupted` · 반입 건 기동 정리를 이 로직으로 대체 | 기동 훅 = `main._expire_stale_import_runs` `main.py:76~83` → `import_run_service.expire_stale_runs` `:758~781`(진행 상태 4종 run 전부 `expired` + 이벤트 · "잡 재발견 0") · lifespan `main.py:86~90`(자동 백업 → 정리 순). 잡 ↔ run 연결 = 잡 레코드 `_run_id`(`convert_service.py:1864`) → 이벤트 스냅숏 `run_id`(`job_runner.py:435~474`) → 구독자 `import_run_service._on_job_event` `:1197~1230`(훅 4종 `:609·630·699·737`) · 활성 판정 `_has_active_job` `:1035~1037` = `job_runner.is_active` `:167`. 워커 사망 복구 = `_check_worker` `:365~392` · `_fail_orphan` `:337~355`(처리 중 잡 `error` 확정 · 재실행 0) |
| **V3-06 ③ 2레인**(단계 3) | 기능 | bulk / interactive 레인 · 레인당 동시 1 | 큐 1개 · 워커 스레드 1개(`_WORKER_THREAD` `:33` · `worker_loop` `:399~432`) · 실행 중 표지 스칼라 1개(`CURRENT_JOB_ID` `:39` · `_CURRENT_RECORD` `:32`) · 일시정지 판정 지점 1곳(`QUEUE_RESUME_EVENT.wait()` `:406`) · 취소의 실행 중 판정 `job_id == CURRENT_JOB_ID` `:630` · 목록 응답 `"queue": {"paused", "concurrency": 1}` `:788` · 정렬 running → queued(등록순) → 종료(최신순) `:772~785`. 핸들러 등록 10건(`convert_service.py:1213~1229`) |
| **V3-06 ④ 보존 정책**(단계 4) | 기능 | 종료 잡 행의 보존 기한·정리 | 메모리 만료 = `purge_expired` `:306~324`(종료 3상태 + `_finished_at` 기준 1h) · 지우기 = `dismiss` `:654~675`(레코드 pop뿐) |
| **백업·복원 연동**(V3-06 DoD) | 결정 기록 | 백업에 `jobs` 포함 여부 · 복원 후 잡 행 처리 | 백업 = `VACUUM INTO`(DB 전체 사본 — `backup_service.py:47~51`) → 새 테이블 **자동 포함**. 복원 = 활성 잡 가드 2회(`:113·122`) → 파일 덮어쓰기 `:147` → `engine.dispose()` `:167`(복원본의 잡 행을 보는 코드는 없다) |
| **`convert_tmp/` 기동 청소**(stage-69 인계 — `v3.plan.md` V3-05 편성 줄 ⑥) | 정비 | 이전 프로세스가 남긴 임시 파일 | 삭제 지점 = `convert_service._cleanup_job_tmp` `:1179~1195` 1곳(`CONVERT_TMP_DIR` 직속만 · `job_runner.configure(cleanup=…)` `:1207`로 주입) · 기동 시 디렉터리를 보는 코드 0 |
| **FB-56 ⓑ**(backlog §2 · 별지 §13) | 정비(코드) | 워커 사망 복구가 죽은 잡의 CLI 하위 프로세스를 끝내지 않는다 | `_fail_orphan`·`_finish_orphan` `:337~362` — `job["_proc"]`·`_api_stream` 접근 0(취소 경로만 `terminate_process_tree` 호출 `:636~642`). 핸들 등록 = `register_job_proc` `:793~799` |
| **FB-56 ⓒ**(backlog §2 · 별지 §13) | 정비(문서) | 설계의 잡 저장 지점 포인터 2곳이 추출 뒤 낡음 | `study-app.design.api.md:1067`("`convert_service._JOBS`·TTL" · "전 잡 kind 8종") · `:1148`(백엔드 파일 포인터 = `convert_service.py`) — **이 편성에서 정정 완료**(§2 R) |

**프론트 실측**(`frontend/src` — 상태값을 유니온으로 좁혀 쓴다): `api/types.ts` `ConvertJobStatus = 'running'|'done'|'error'|'cancelled'` `:1220` · `LlmJobListStatus = ConvertJobStatus | 'queued'` `:1712` · `LlmErrorKind` 9종 `:1163~1172` · `queue.concurrency: number` `:1736`(렌더 사용처 0 — 타입 선언뿐). 상태 분기 = `components/JobCenterPanel.tsx:25·31·43·49`(배지·문구 `switch`) · `:88`(대기 순번 = **전체 대기 잡 통산**) · `:146·153·154`(종료·취소 가능·지우기 가능 판정) · `components/JobCenterRunGroup.tsx:24·27·49·51`(집계 표) · `api/llm.ts:34·43`(활성 = running·queued) · `hooks/useJobRecovery.ts:81` · `hooks/useImportRuns.ts:45` · `pages/import/RunCard.tsx:127·128·231`(`expired`에도 [다시 시도]). kind별 패널 9곳은 `status === 'cancelled'`/`'error'`만 본다(Grep `'cancelled'`).

**10 kind의 payload 실측**(잡 레코드에 `start_*`가 심는 값 — 원본 바이트는 stage-69에서 제거돼 **바이트·콜백 값 0**. 직렬화 불가 값 = 런타임 핸들 `_proc`·`_api_stream`(`convert_service.py:1859~1860`)과 `datetime` 4종뿐):

| kind | 시작 함수(`convert_service.py`) | 재실행에 필요한 값 | 프로세스 수명 자원 의존 |
|---|---|---|---|
| `convert`(파일) | `start_convert_job` `:1869` | `_tmp_path`(디스크 파일) · `_source_filename` · `_category_path` · `_skip_source_save` · `_split_id` · `_split_chunk_ids` · `_split_chunk_index` · `_run_id` | **`convert_tmp/` 파일**(디스크 — 재시작을 넘긴다) |
| `convert`(URL) | `start_convert_job_from_url` `:1932` | `_url` · `_category_path` · `_run_id` | 없음(핸들러가 내려받는다) |
| `fetch` | `start_fetch_job` `:1750` | `_adapter_id` · `_cert_ref` · `_exam_ref` · `_fetch_source_url` · `_exam_key_override` · `_run_id` | 없음 |
| `regenerate` · `explain` · `explain_extra` | `:2109` · `:2487` · `:2691` | `document_id` · `_prompt`(시작 시 조립한 문자열) · `_overwrite`(`explain_extra`) | 없음 |
| `split_analyze` | `start_split_analyze_job` `:3298` | `_split_id` · `_prompt` · `_run_id` | 분할 상태(`split_service` — 인메모리 TTL + `import/split/` JSON 디스크 복구) |
| `answer_key` | `start_answer_key_job` `:2362` | `_tmp_path` · `_source_filename` · `_key_id` · `_run_id` | **답지 세션 `_KEYS`**(인메모리 `TtlStore` — 재시작 시 소실 · 결과를 받아 줄 곳이 없다) |
| `applied_exam` | `start_applied_exam_job` `:2895` | `gen_id` · `_prompt` · `_basis_docs` · `_requested_count` · `_scope_label` · `_mode` | **생성 세션 `_GENS`**(인메모리) |
| `improve_proposal` | `start_improve_proposal_job` `:3000` | `gen_id` · `_prompt` · `_case_ids` | **제안 세션 `_GENS`**(인메모리) |
| `improve_regression` | `start_improve_regression_job` `:3222` | `_reg_id` · `_case_ids` | **회귀 세션 `_REGS`**(인메모리) |

**테스트 패치 지점**(V-R4 — stage-69 §7 "V3-07 인계" 목록 그대로 살아 있어야 한다): `cs._JOBS`·`_JOBS_LOCK` 재수출 · `monkeypatch.setattr(cs, "_JOBS", …)` 4곳(`test_integrity_guards.py`) · `cs._CURRENT_JOB_ID = …` 직접 대입 11곳(`test_job_center.py`) · `cs._ensure_worker`·`_set_phase`·`_do_*` 패치 · `import_run_service.expire_stale_runs()` 직접 호출 단언(`tests/test_import_runs.py:600~602` — 대상 4건).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · 사용자 확정 대기 = H의 U1·U2뿐)

### A. 의도된 동작 변경 전수(8건 · 이 밖은 전부 무변)

| # | 변경 | PR | 관측 지점 |
|---|---|---|---|
| ① | 잡 메타가 `jobs` 테이블에 기록된다(등록·시작·종료·지우기) | B | DB 행 · API 응답 무변 |
| ② | 재시작 뒤 **대기 잡이 등록순으로 다시 실행**된다(재투입 가능 kind 한정 — F) | C | 작업 센터 목록 · 반입 건 카드가 `expired`가 아니라 진행 상태 유지 |
| ③ | 재시작 때 **실행 중이던 잡은 `interrupted`**로 끝난다(재실행 0) · 종료 잡은 재시작 뒤에도 1시간 창 안이면 목록에 남는다 | C | 목록 `status:'interrupted'` · kind별 상태 응답은 `error` + `error_info.kind:'interrupted'` |
| ④ | 반입 건 기동 정리 = "진행 상태 전부 `expired`" → "**살아 있는 잡이 없는 진행 상태만** `expired`" | C | 대기 잡이 재투입된 run은 닫히지 않는다 |
| ⑤ | 기동 시 `convert_tmp/`의 **미참조 파일 삭제** | C | 재시작 뒤 `convert_tmp/` = 재투입 잡의 파일만 |
| ⑥ | 백업 복원 직후 복원본의 미종료 잡 행을 `interrupted`로 닫는다(재투입 0) | C | 복원 뒤 목록 |
| ⑦ | 워커 스레드 사망 복구가 죽은 잡의 CLI 하위 프로세스·API 스트림을 끝낸다(FB-56ⓑ) | C | 사망 뒤 잔존 프로세스 0 |
| ⑧ | **2레인** — 대량 작업이 쌓여 있어도 대화형 작업이 바로 실행된다(동시 실행 최대 2) · 목록 항목 `lane` 가산 · 대기 순번이 레인별 | D · F | 조각 20개 대기 중 해설 재생성 즉시 시작 |

kind별 시작·상태·적용 엔드포인트의 요청·응답 모양 · 취소·지우기·일시정지의 상태 코드와 문구 · 기존 `error_info` 어휘 9종 · 엔진 선택·폴백 · 프롬프트(stage-68 골든) · 잡 TTL 1h(목록 노출 창) · 일시정지 플래그가 재시작 시 해제되는 것 = **무변**. 표 밖의 차이를 만들어야 통과하는 변경은 이 stage의 것이 아니다 — 멈추고 보고.

### B. 모듈 경계

- **`services/job_store.py`(신설)** — `jobs` 테이블 접근 전담(직렬화 · INSERT · 조건부 UPDATE · 조회 · 삭제). import = `database`·`models` + 표준 라이브러리. 호출마다 **자체 세션 · 단문 1트랜잭션 · 즉시 커밋**(요청 세션·핸들러 트랜잭션과 섞지 않는다).
- **`services/job_runner.py`** — import 규칙 유지(**표준 라이브러리 + `exceptions`만** · `database`·`models` import 0). 영속은 `configure(store=…)`로 주입받은 객체의 메서드 호출로만 한다. `store`가 없으면(미주입) **영속 0 = stage-69 동작 그대로**.
- **`services/job_recovery.py`(신설)** — 오케스트레이션 3함수: `install()`(저장소 주입 — `jobs` 테이블이 없으면 주입하지 않고 경고 1회) · `recover_on_startup()`(G) · `after_restore()`(K). import = `job_runner`·`job_store`·`import_run_service`·`convert_service`.
- **저장소 주입 지점 = `main.py` lifespan 1곳**(모듈 import 시점 주입 금지). 근거: 기존 테스트 1,407건은 lifespan을 거치지 않고 잡을 돌리며 DB에 `jobs` 테이블이 있다는 보장이 없다 — import 시점에 주입하면 무관한 테스트가 전부 DB 쓰기 경로를 탄다. 영속 테스트는 픽스처에서 명시적으로 주입한다. B-0 ③에서 `with TestClient(app)`로 lifespan을 타는 기존 테스트를 실측한다.
- **kind 메타 등록** — `register_handler(kind, fn, *, lane, requeue)`로 확장(둘 다 키워드 · 기본값 = `lane="bulk"` · `requeue=False` — 메타를 안 준 등록은 "재투입 안 함"으로 안전하게 떨어진다). 레인·재투입 표(F · I)가 코드에서 **등록 10줄 1곳**에만 있다.
- **레코드 재구성** — DB 행 → 잡 레코드 변환은 `convert_service`가 `_new_job_base`로 만든 기본 모양에 payload·컬럼 값을 덮어 만든다(`job_runner.configure(rebuild=…)` 주입 또는 `job_recovery`가 직접 호출 — 구현 재량). 레코드 키 추가·개명 0(추가 허용 = `_interrupted` 1개 — H).

### C. DDL — 정본 = 마스터 §6.2 `jobs`

- 컬럼 11개(id · kind · status · payload_json · result_json · error_json · run_id · created_at · started_at · finished_at · updated_at) — `v3.plan.md` 단계 1의 목록 그대로. **인덱스 0**(행 수 상한이 보존 정책으로 형성 — 수백 행 · 조회 = 기동 1회 전수 + 정리). `lane`·`label` 컬럼 없음(레인 = kind에서 파생 · 라벨 = payload).
- 시각 4종은 **앱이 넣는다**(DEFAULT 없음) — 잡 레코드의 `created_at`·`_dequeued_at`·`_finished_at`과 같은 시계(`dt.datetime.now()` 로컬)여야 재구성한 목록의 시각·정렬이 재시작 전과 같다(`import_runs`의 `CURRENT_TIMESTAMP`(UTC)와 섞지 않는다).
- `run_id` = `import_runs(id)` 참조(NULL 허용). `import_runs`는 소프트 지우기뿐(물리 삭제 0)이라 참조 깨짐 0.
- Alembic 리비전 1개(`…_s70_jobs.py` · `down_revision = 'f3a7c9e2b815'` · `create_table` / `drop_table` — 기존 테이블 무접촉이라 FB-42의 batch 재생성 문제와 무관). 모델 = `models.Job`. **불변 규칙 6** — §6.2와 한 글자라도 다르게 만들어야 하면 멈추고 보고(§6.2 먼저 고친다).

### D. 상태 모델 · 쓰기 규율

- **DB 상태 6종**: `queued` → `running` → `done` | `error` | `cancelled` | `interrupted`. 메모리 레코드의 내부 literal(대기·실행 공용 `"running"`)은 **바꾸지 않는다** — 저장소가 사상한다(등록 = `queued` · 워커가 집음 = `running`).
- **쓰기 시점**(전부 `JOBS_LOCK` **밖** — 락 규율 무변 · DB IO를 잡 락 아래 두지 않는다):

| 시점 | 호출 위치 | 문장 | 실패 시 |
|---|---|---|---|
| 등록 | `submit` — 레지스트리 등록 뒤 · **큐 투입 전**(동기) | INSERT `queued` + payload | 경고 로그 · 잡은 메모리로 진행(영속만 빠진다 — 재시작 시 소실 = 종전과 같다) |
| 시작 | 워커가 잡을 집은 뒤 · **핸들러 호출 전**(동기) | `UPDATE … SET status='running', started_at WHERE id=? AND status='queued'` | **1회 재시도 → 그래도 예외면 그 잡을 `error`로 확정하고 핸들러를 부르지 않는다**(LLM 호출 0 · 분류 = 기존 미분류 경로) |
| 종료 | `done`·`error`·`cancelled` 확정 뒤 | `UPDATE … WHERE id=? AND status IN ('queued','running')` + result/error | 경고 로그(행이 `running`으로 남으면 다음 기동에서 `interrupted`가 된다 — 안전 쪽) |
| 지우기 | `dismiss` 뒤 | DELETE | 경고 로그(보존 정리가 나중에 지운다) |

- **조건부 UPDATE가 순서를 정한다** — 메모리에서 이긴 전이만 저장소를 부르고, 저장소는 "아직 종료 전인 행"만 고친다. 취소와 시작이 겹쳐 쓰기 순서가 뒤집혀도 `cancelled` 행이 `running`으로 돌아가지 않는다(`WHERE status='queued'` 불일치 = 0행 · 0행은 오류가 아니다 — 영속되지 않은 잡·이미 닫힌 잡).
- **핵심 불변식(V-R2)**: **DB에 `queued`로 남은 잡은 LLM 호출이 시작된 적이 없다.** 근거 = 위 "시작" 행(커밋 확인 뒤에만 핸들러 호출). 재투입 대상은 이 불변식이 보장하는 행뿐이다.
- 진행 정보(`_phase`·`_usage`·`_last_activity_at`)·폴백으로 바뀐 엔진·ETA 표본은 **영속하지 않는다**(쓰기 빈도 = 잡당 3~4회).
- `list_overview`·kind별 상태 조회는 **메모리에서만** 읽는다(폴링의 DB 접근 0 유지 — 설계 §4.24 ①의 "조회 = 인메모리 파생").
- **SQLite 쓰기 경합**: 쓰는 주체 = 워커 2 + 요청 스레드. 잡 저장소 쓰기는 단문 트랜잭션이고 LLM 호출 동안 열린 트랜잭션 0. WAL + `busy_timeout=5000`(stage-69). 긴 트랜잭션(반입 커밋 · 응용 문제 저장)과 겹치면 최대 5초 대기 뒤 실패할 수 있다 — 위 표의 실패 처리로 수렴(R48 ① 검토 의심과 같은 부류 · R52 ③).

### E. 직렬화 — 무엇을 넣고 무엇을 넣지 않는가

- **`payload_json`** = 잡 레코드에서 아래 **런타임 키를 뺀 나머지**(JSON 객체): `status` · `kind` · `created_at` · `result` · `error` · `_error_info` · `_run_id`(→ 컬럼) · `_started_at` · `_last_activity_at` · `_dequeued_at` · `_finished_at` · `_phase` · `_phase_detail` · `_usage` · `_cancel_requested` · `_proc` · `_api_stream` · `_extra_tmp_paths` · `_cli_recoded_path`(파생 임시 파일 — 재실행 때 다시 만든다). 키 집합은 `job_store` 상수 1곳.
- **재투입 불가 kind(F)는 표시용 키만** 넣는다(`_label` · `_engine` · `_model` · `_run_label` · `document_id` · `gen_id` · `_key_id` · `_reg_id` · `_split_id`) — `_prompt`(최대 20만 자 문맥)를 쓸모없이 저장하지 않는다.
- **원본 바이트 금지** — 잡 레코드에 바이트 값이 없음을 B-0 ④에서 재확인(stage-69 `_source_bytes` 제거). 임시 파일은 **경로 문자열**만 들어간다.
- `json.dumps`에 `default=` 훅을 주지 않는다. 직렬화가 실패하면(예상 밖 값) `payload_json = NULL` + 경고 로그 → 그 행은 기동 때 재투입하지 않는다(`interrupted`).
- **`result_json`** = 핸들러 반환값 그대로(JSON 직렬화 가능할 때). **상한 1,000,000바이트(UTF-8)** — 넘거나 직렬화 실패면 NULL(그 `done` 행은 기동 때 메모리로 올리지 않는다 — 재시작 뒤 조회 404 = 종전과 같다). 재생성·풀이 초안처럼 사용자가 아직 [적용]하지 않은 결과가 재시작을 넘기는 것이 이 컬럼의 용도다.
- **`error_json`** = `{"error": <문자열|null>, "error_info": <dict|null>}`.
- **불변 규칙 1 경계**: `payload_json`·`result_json`에는 프롬프트·LLM 산출(정답·해설 포함 가능)이 들어간다 — **어떤 API 응답도 이 컬럼을 그대로 싣지 않는다.** 응답은 종전대로 메모리 레코드에서 `job_list_item`·`get_*`가 만든다(목록 항목에 산출 원문 0 유지).

### F. 멱등성 — 재투입 표(V-R2 · 10 kind 전수)

원칙 3가지: ⓘ 재투입은 **DB `queued` 행만**(D의 불변식) ⓙ `running` 행은 **어떤 kind도 재실행하지 않는다** → `interrupted` ⓚ 대기 중이었더라도 결과를 받아 줄 자원이 프로세스와 함께 사라지는 kind는 재투입하지 않는다 → `interrupted`.

| kind | 레인(I) | `queued` 재투입 | 근거 · 조건 |
|---|---|---|---|
| `convert`(파일 · 분할 조각 포함) | bulk | **가능 — `_tmp_path` 파일이 있을 때만** | 입력 = 디스크 파일 · 산출 = 미리보기(커밋 아님 — 사용자 검토 대상). 파일이 없으면 `interrupted` |
| `convert`(URL) | bulk | **가능** | 핸들러가 내려받는다 · 프로세스 자원 0 |
| `fetch` | bulk | **가능** | 위와 같다 |
| `split_analyze` | bulk | **가능 — B-0 ⑤ 확인 조건부** | 분할 상태가 `import/split/` JSON에서 복구되고 `apply_analyze_result`가 복구된 상태에 적용되는지 실측. 안 되면 표를 `불가`로 고치고 §7에 기록(코드로 우회하지 않는다) |
| `regenerate` · `explain` | interactive | **가능** | 입력 = payload의 `_prompt` + `document_id` · 산출 = 초안(적용은 사용자 승인) |
| `explain_extra` | interactive | **가능** | 산출을 잡 안에서 저장하지만 `queued`는 실행 전 · 같은 문서 중복 가드는 재구성된 레지스트리가 그대로 본다 |
| `answer_key` | interactive | **불가** | 답지 세션(`_KEYS`)이 소실 — 가공 결과를 적용할 곳이 없다(LLM 비용만 쓴다) |
| `applied_exam` · `improve_proposal` | interactive | **불가** | 생성 세션(`_GENS`)이 소실 — 화면이 `gen_id`로 결과를 찾는다 |
| `improve_regression` | bulk | **불가** | 회귀 세션(`_REGS`)이 소실 |

- 추가 가드: **등록 7일이 지난 `queued` 행은 재투입하지 않는다**(`interrupted`) — 서버를 끈 채 옛 DB 파일을 손으로 되돌린 경우의 방어(K).
- 재투입 순서 = 레인별 `created_at` 오름차순(재시작 전 대기 순서 보존). 재투입된 잡은 **같은 `job_id`**를 쓴다(run의 `job_id` 포인터·프론트 폴링 키 유지) · 시작 이벤트는 워커가 집을 때 종전대로 1회.
- 남는 중복 창(정직 기록 — R52 ①): 없다고 본다 — "시작" 기록이 실패하면 실행하지 않기 때문. 단 **등록 INSERT가 실패한 잡은 영속되지 않아** 재시작 시 사라진다(중복이 아니라 소실 — 종전 동작).

### G. 기동 복구 절차(`job_recovery.recover_on_startup` — lifespan에서 1회 · best-effort: 예외가 기동을 막지 않는다)

1. `install()` — `jobs` 테이블 확인 뒤 저장소 주입. **테이블이 없으면**(마이그레이션 전 DB): 주입하지 않고 경고 로그 1회 → 종전 `import_run_service.expire_stale_runs()`를 그대로 부르고 끝낸다(인메모리 동작으로 폴백).
2. DB에서 `queued`·`running` 행 전수 + 종료 행 중 `finished_at`이 1시간(`JOB_TTL`) 안인 것을 읽는다.
3. 판정: `running` → `interrupted` · `queued` → F 표(가능 + 조건 충족 = 재투입 · 그 밖 = `interrupted`). `interrupted` 확정 = `UPDATE … SET status='interrupted', finished_at=<지금>, error_json=<H의 값>`.
4. `convert_tmp/` 청소(L) — **재투입 잡을 큐에 넣기 전에**.
5. 메모리 재구성: 재투입 잡(대기) · 방금 `interrupted`가 된 잡 · TTL 안의 종료 잡을 레지스트리에 올린다. **세션 의존 4 kind(`answer_key`·`applied_exam`·`improve_proposal`·`improve_regression`)의 `done` 행은 올리지 않는다**(결과를 볼 화면이 세션을 잃었다 — 막다른 항목 방지). 같은 4 kind의 `interrupted`·`error`·`cancelled` 항목은 올리되 `ref`의 id 값은 `null`로 낸다([화면으로 이동] 미노출 — F-0에서 프론트가 null id에 버튼을 숨기는지 실측).
6. `interrupted` 이벤트 발화(신규 5번째 이벤트 — `on_event` 구독자에게 `("interrupted", snap)`). **`failed`를 쓰지 않는 이유**: `improve_service`의 실패 수집 구독자가 재시작 중단을 변환 실패 사례로 사례집에 쌓게 된다. 구독 = `import_run_service`뿐: 분할 조각 잡이면 `_split_piece_ended(run, "failed")` + 타임라인 `job_failed` 이벤트(`detail.error_kind = "interrupted"` · 문구 = H의 message) · 그 밖은 아무것도 하지 않는다(7이 닫는다).
7. **반입 건 정리(= `_expire_stale_import_runs` 대체)**: 진행 상태(`queued|converting|splitting|committing`) run 중 **`jobs`에 그 `run_id`의 `queued` 행이 하나도 없는 것**을 `expired`로 닫는다(이벤트 `expired` · 문구·`detail` 종전 그대로). 재투입 잡이 있는 run은 상태 무변. → "반입 건 고착 0"(G1): 닫히지 않은 진행 상태 run은 전부 살아 있는 잡을 가진다.
8. 재투입 잡을 레인별 큐에 등록순으로 넣고 워커를 깨운다. 일시정지 플래그 = 해제 상태(U2).

- `main._expire_stale_import_runs`는 `_recover_jobs`(이름 재량)로 바뀌고 lifespan 순서는 **복구 → 자동 백업**으로 바꾼다(스냅숏이 복구 뒤 상태를 담는다). `import_run_service.expire_stale_runs` 함수는 **남긴다**(1의 폴백 + `test_import_runs.py:600` 무수정 통과).
- **이전 프로세스의 CLI 하위 프로세스는 건드리지 않는다**(PID를 저장하지 않는다 — M).

### H. `interrupted`의 API·화면 노출

- **메모리 표현**: 재구성한 `interrupted` 잡의 내부 `status` = `"error"` + 표지 `_interrupted = True` + `_error_info.kind = "interrupted"`. 근거: kind별 상태 조회 10곳(`get_*` — `job["status"]`를 그대로 낸다)과 프론트 kind별 패널 9곳이 **무수정으로 "오류 종료"로 처리**한다 · `TERMINAL_JOB_STATES` 무변 · 취소 = 409 · 지우기 = 가능.
- **목록 응답**(`GET /api/llm/jobs`): `job_list_status`가 `_interrupted` 잡을 **`'interrupted'`**로 낸다(목록 전용 상태값 가산 — `queued`가 목록 전용인 전례) · `error_info`는 `error`와 `interrupted`에서 채운다 · 정렬은 종료 묶음(최신순)에 든다.
- **kind별 상태 응답**: `status` 값 집합 무변(`error`) · `error_info.kind`에 **`'interrupted'` 1종 가산**(§4.11 어휘 9 → 10).
- 재시작 버튼은 두지 않는다 — 설계 §4.24 ⓑ의 기존 확정("재시작 = 원 시작 API로 새 잡 · 작업 센터에 재시작 버튼 없음 · [화면으로 이동]으로 유도")을 그대로 따른다(새 결정 아님). 반입 계열은 반입 건 카드의 기존 [다시 시도](`expired`에도 노출 — `RunCard.tsx:231`)가 재시도 경로다.

**사용자 확정 대기(비차단 — 아래 권고안이 기본값)**

| # | 항목 | 권고안(기본값) | 대안 | 확정 시한 |
|---|---|---|---|---|
| **U1** | `interrupted`의 화면 표현 | 배지 **"중단됨"**(경고 토큰 — 오류 색도 취소의 중립색도 아님 · run 그룹 집계 "중단 n") · `error_info.message` = **"서버가 다시 시작되어 작업이 중단됐습니다."** · `action` = **"같은 화면에서 다시 시작하세요."** · 레인 이름은 화면에 보이지 않는다(대기 순번만 레인별) | 배지를 "실패"로 합치고 문구로만 구분 · 레인 이름("대량"/"대화형") 표시 | PR-F(프론트) 착수 전 |
| **U2** | 재시작 뒤 대기 잡의 실행 시점 | **자동 실행**(G1 문언 "대기 잡 재투입" 그대로 — 서버가 뜨면 등록순으로 이어 돈다) | 일시정지 상태로 되살리고 사용자가 [재개]를 눌러야 실행(PC를 켠 직후 예고 없는 LLM 호출·비용을 막는다 — 대신 "켜 두면 알아서 끝난다"가 깨진다) | PR-C 착수 전 |

### I. 2레인

- 레인 2개: **bulk**(`convert` · `fetch` · `split_analyze` · `improve_regression`) / **interactive**(`regenerate` · `explain` · `explain_extra` · `answer_key` · `applied_exam` · `improve_proposal`). `v3.plan.md`가 열거한 6 kind는 그대로이고, 열거에 없던 4 kind의 배정 근거: `explain_extra` = 풀이·복습 중 요청(즉시성) · `applied_exam`·`improve_proposal` = 사용자가 화면에서 기다리는 단발 호출 · `improve_regression` = 사례별 순차 재변환(최대 10건 — 대량).
- 레인마다 큐 1 · 워커 스레드 1 · **레인당 동시 1**(전체 최대 2 — CLI 구독 한도 · R52 ④). 워커 사망 감지·재기동은 레인별.
- **일시정지** = 플래그 1개가 두 레인의 "다음 잡 시작" 지점 모두에 적용(계약 문구 무변 — "실행 중인 작업은 끝까지 · 다음 작업부터 보류").
- **취소** = "실행 중" 판정을 "어느 레인에서든 처리 중"으로(대기 = 큐 제거 · 실행 중 = 프로세스 트리 종료 — 계약 무변).
- **ETA** = kind별 표본 그대로(레인 무관).
- **목록 순서** = 실행 중(최대 2 — 시작 시각순) → 대기(**전 레인 통산 등록순**) → 종료(최신순). 항목에 **`lane: 'bulk'|'interactive'` 가산**. `queue.concurrency` 값은 **1 유지**(의미 = 레인당 — 프론트 사용처 0 · 기존 테스트 단언 무수정).
- **대기 순번(프론트)** = 같은 레인의 대기 잡 안에서 센다(통산으로 세면 대화형 잡이 "21번째"로 보이는데 바로 실행된다).
- `cs._CURRENT_JOB_ID` 대입 11곳(V-R4) 호환: `job_runner.set_current_job_id(x)`는 "지정한 잡 = 실행 중"이라는 현행 의미를 유지한다(레인 표지와 합집합으로 판정 — 구현 재량 · 테스트 무수정이 기준).

### J. 보존 정책

- **목록 노출 창 = 종전 1시간**(메모리 `JOB_TTL` 무변 — 설계 §4.24 ① "TTL 내 레코드만").
- **DB 행 보존 = 종료 후 7일**(`finished_at` 기준 · 상수 1곳). 근거: 재시작을 넘겨 "어제 그 작업이 왜 끝났나"를 `error_json`으로 확인할 최소 창 + 재투입 연령 상한(F)과 같은 값. 화면·API는 이 창을 노출하지 않는다(이력 화면 = 범위 밖).
- **정리 시점** = 기동 복구 끝에 1회 + 프로세스 수명 중 `purge_expired`에 편승해 **24시간에 1회 이하**. 사용자 [목록에서 지우기] = 그 행 즉시 삭제.
- **자동 삭제 범위 확인(불변 규칙 3·4)**: 지우는 것은 `jobs` 행(잡 메타)뿐이다 — 문서·분류·노트·반입 건(`import_runs`)·`sources/` 파일·미리보기 보존 JSON을 지우지 않는다. `jobs`는 문서가 아니라 실행 기록이며 소프트 삭제 대상(불변 규칙 3 = 문서)·반입 원본(불변 규칙 4)이 아니다.

### K. 백업(F27) · 복원

- **백업에 `jobs` 포함 = 포함(코드 0)**. `VACUUM INTO`가 DB 전체를 복사한다 — 빼려면 사본을 다시 열어 지우는 코드가 필요하고 얻는 것이 없다(행 수백 · 복원 시 무력화가 안전을 맡는다).
- **복원 직후**(`backup_service.restore_backup` — 파일 교체·`engine.dispose()` 뒤 · 응답 전) `job_recovery.after_restore()` 1회: ⓘ 복원본의 `queued`·`running` 행 **전부 `interrupted`**(재투입 0 — F 표를 보지 않는다) ⓙ 메모리 레지스트리를 비우고 복원본에서 TTL 안 종료 잡만 다시 올린다(복원 가드가 "활성 잡 0"을 이미 보장) ⓚ 반입 건 정리(G-7과 같은 규칙 — 살아 있는 잡이 없으므로 진행 상태 run은 전부 `expired`). 실패해도 복원 응답은 성공(경고 로그) — 다음 기동의 연령 가드(F)가 2차 방어.
- 복원 가드(`has_active_jobs` 2회)·확인 문구·사전 스냅숏 = 무변.

### L. `convert_tmp/` 기동 청소(stage-69 인계 판정 = **한다**)

- 대상 = `CONVERT_TMP_DIR` **직속 정규 파일** 중 재투입 잡의 `_tmp_path`가 아닌 것(이전 프로세스의 잔류 · `interrupted`가 된 잡의 파일 · FB-56ⓐ 누수분 포함). 하위 디렉터리·디렉터리 밖 = 무접촉.
- 삭제는 **기존 `convert_service._cleanup_job_tmp`에 경로 목록을 넘겨서만** 한다(삭제 호출을 다른 파일에 만들지 않는다 — 불변 검사 `fs-mutate` 기준선 갱신 0). 실패 경로는 기존 재시도 목록으로.
- 시점 = G-4(재투입 잡이 파생 임시 파일을 만들기 전). `interrupted` 잡의 임시 파일을 지우는 것은 "종료 잡 = 임시 파일 삭제"(stage-69 규칙)의 연장 — 그 잡의 재시도는 원 화면에서 다시 올리는 것이다(종전에도 재시작 뒤 그 파일을 쓰는 경로는 없었다).
- 불변 규칙 4 무충돌: `convert_tmp/`는 `sources/`의 형제(겹침 0) · git·백업 제외 파생물.

### M. FB-56ⓑ — 하위 프로세스

- **워커 사망 복구**: `_fail_orphan`이 잡을 `error`로 확정한 뒤(락 밖) 그 레코드의 `_proc`가 있으면 `terminate_process_tree`, `_api_stream`이 있으면 `close()`(취소 경로 `:636~642`와 같은 두 호출 · 예외는 경고 로그). 순서 = 종료 → `failed` 이벤트 → 임시 파일 정리.
- **기동 복구는 프로세스를 끝내지 않는다.** 이전 서버 프로세스의 하위 프로세스는 핸들이 없고, PID를 DB에 적어 두었다가 죽이는 방식은 **PID 재사용 시 무관한 프로세스를 죽인다** — 채택하지 않는다(PID 컬럼 0). 서버가 죽으면 표준 입출력 파이프가 닫혀 CLI가 끝나는 것이 일반적이나 **미실측** → R52 ⑤ 감시(실사용에서 잔존 프로세스 관찰 시 FB 등재).

### N. 테스트 패치 지점(V-R4) — 유지

- `convert_service`의 재수출·어댑터·`jobs` 인자·`_CURRENT_JOB_ID` 속성 위임은 **전부 유지**(제거 = V3-07). 이 stage가 `job_runner` 내부를 레인별로 바꿔도 `cs._JOBS`(같은 dict)·`cs._QUEUE`·`cs._ensure_worker`·`cs._CURRENT_JOB_ID` 대입이 기존 의미로 동작해야 한다. `_QUEUE` 재수출은 bulk 레인 큐를 가리킨다(B-0 ②에서 테스트가 `_QUEUE`에 직접 넣는 kind를 실측 — interactive kind를 넣는 테스트가 있으면 멈추고 보고).
- **기존 테스트 함수 수정 0**(삭제·skip·xfail 0). 영속이 꺼진 상태(저장소 미주입)가 기존 테스트의 기본 환경이다(B). 살릴 수 없는 패치 지점이 나오면 테스트를 고치지 말고 멈추고 보고.
- stage-69 특성 테스트(`test_job_runner_characterization.py` 85건)·판별군 스모크 40건·stage-68 골든 = **파일 diff 0**으로 PR마다 통과.

### O. G1 판정의 자동 재현 · 임시 서버 규칙

- **프로세스 내 "재시작" 픽스처**(리스너 0): 격리 DB(임시 파일 SQLite + `jobs`·`import_runs` 테이블) + 격리 `convert_tmp` → 잡 투입 → **프로세스 사망 모사**(종료 기록 없이 `job_runner`의 메모리 상태만 초기화 — 레지스트리·큐·워커 표지 · 테스트 전용 헬퍼 1개) → `recover_on_startup()`.
- **G1 테스트**(V-3): 가짜 핸들러로 ⓘ 실행 중 1(핸들러 안에서 대기) + 대기 2 → 사망 모사 → 복구 → 대기 2가 등록순으로 실행·완료 · 실행 중이던 1은 목록 `interrupted` + 그 핸들러의 추가 호출 0 ⓙ 그 잡들에 연결한 반입 건: 재투입 잡의 run = 진행 상태 유지 → 완료 뒤 `review_ready` · 중단 잡만 가진 run = `expired` · **진행 상태인데 살아 있는 잡이 없는 run 0건** ⓚ 같은 시나리오를 `with TestClient(app)` 2회(lifespan 2번 = 기동 2번)로 한 번 더(HTTP 목록 응답으로 단언).
- **임시 포트 실서버 검증은 필수가 아니다**(위 테스트가 G1의 실행 검증). 부득이 띄울 때의 규칙: ⓘ **실제 `study.db`·실제 `convert_tmp/`를 보는 두 번째 프로세스를 띄우지 않는다** — 기동 복구가 사용자의 실행 중 잡을 `interrupted`로 만들고 대기 잡을 이중 실행한다(R52 ②). 반드시 격리 클론/워크트리 + 빈 DB ⓙ 포트 8000 금지 · 종료 + 리스너 부재 확인 ⓚ 프로세스 일괄 종료(`taskkill /IM` 류) 금지.

### P. PR 분할(순서 고정 — 한 PR이 게이트를 못 넘으면 다음으로 가지 않는다)

| PR | 내용 | 운영 코드 | 의도된 변경 |
|---|---|---|---|
| A | 특성 테스트 보강 — 이 stage가 건드리는 현행 중 stage-69 85건이 덮지 못한 것(lifespan 기동 정리 · 복원 가드 · 목록 `queue` 모양 · 단일 워커에서 kind 혼합 순서) | 0줄 | 0 |
| B | 단계 1 — `models.Job` + Alembic + `job_store.py` + write-through(`configure(store=…)` · lifespan 주입) | 가산 | ① |
| C | 단계 2 — `job_recovery.py` · 시작 기록 엄격화 · `interrupted` · 반입 건 정리 대체 · 복원 후 무력화 · `convert_tmp/` 기동 청소 · FB-56ⓑ · 목록 `interrupted` + `error_info.kind` 가산 | 기능 | ②③④⑤⑥⑦ |
| D | 단계 3 — 2레인(`register_handler` 메타 · 큐·워커 레인화 · `lane` 가산) | 기능 | ⑧(백엔드) |
| E | 단계 4 — 보존 정책(7일 · 정리 시점 · 지우기 = 행 삭제) | 기능 | — |
| F | 프론트 — `interrupted` 배지·집계 · 레인별 대기 순번 · 타입 가산 · dist 재빌드 | 프론트 | ⑧(화면) · ③(화면) |
| G | 문서(체크박스·§7·CHANGELOG·index·backlog·출처·설계 실측 확정·매뉴얼) | 0 | — |

게이트(PR마다): `scripts/run-tests.ps1 -Full` = 기준선 + 추가분 · 실패 0 · N의 "diff 0" 3종 · `scripts/invariant-scan.ps1` PASS(기준선 갱신 금지) · CI 2잡.

### Q. 동승·잔여 판정

| 항목 | 판정 | 근거 |
|---|---|---|
| FB-56 ⓑ 워커 사망 시 하위 프로세스 | **동승**(PR-C · M) | 등재 권고 "V3-06 복구 설계와 함께" · 같은 함수(`_fail_orphan`) |
| FB-56 ⓒ 설계 포인터 2곳 | **동승 — 편성에서 정정 완료**(R) | 이 stage가 같은 절(§4.24)을 고친다 |
| FB-56 ⓐ fetch 파일 모드 임시 파일 잔류 | 잔여(V3-07) | 기록 시점을 올리면 실패 수집 입력이 달라진다(등재 원문) · 단 **기동 청소(L)가 잔류분을 다음 기동에 지운다** — 누수의 누적은 이 stage로 멈춘다(경로 자체의 수정은 V3-07) |
| 메모리 내부 literal(`"running"` 공용) 정리 | 잔여(V3-07) | 테스트 85건이 그 literal을 단언 |
| 세션 저장소 5곳의 영속화 | 잔여(미등재 — 필요 관찰 시 `/backlog`) | 재투입 불가 4 kind를 가능으로 바꾸는 선행 조건 · 이 stage의 범위를 배로 늘린다 |

### R. 설계·문서 계약(이 편성에서 반영 완료 — 구현 뒤 "실측 확정"으로 재개정)

- 마스터 §6.2 `jobs` DDL · §14 M44 · §15 R52 · 머리말 v0.73.
- 설계 `.api.md` **§4.37 `[S70]`** 신설(영속·상태·복구·레인·응답 가산·보존·백업) + §4.24 `[S70]` 추기 + FB-56ⓒ 포인터 2곳 정정 · `.screens.md` §5.14 `[S70]` · 색인 머리말 Design v1.89.
- 매뉴얼 = 완료 시 갱신(재시작 뒤 대기 작업이 이어짐 · "중단됨" · 대량/대화형 동시 실행 — D-5).

## 3. 체크리스트

실행 순서 = §2 P 표(A → G). 소유 파일 밖을 고쳐야 할 것 같으면 **고치지 말고 보고**한다. 서브에이전트 공통: 서버 구동 금지(검증은 프로세스 내 · §2 O) · 프로세스 일괄 종료(`taskkill /IM` 류) 금지 · 파일 수정은 Edit 도구 · `frontend/dist` 읽기 금지.

### 묶음 B — 백엔드(backend-dev)

소유 파일: `backend/services/job_store.py`(신설) · `backend/services/job_recovery.py`(신설) · `backend/services/job_runner.py` · `backend/services/convert_service.py`(핸들러 등록 메타 10줄 · 레코드 재구성 함수 · `_cleanup_job_tmp` 호출 경로 — `_do_*`·`start_*` 본문 무접촉) · `backend/services/import_run_service.py`(`interrupted` 구독 가지 · 정리 함수 1개 추가 — `expire_stale_runs` 본문 무접촉) · `backend/services/backup_service.py`(복원 끝 호출 1곳) · `backend/main.py`(lifespan) · `backend/models.py`(`Job`) · `backend/alembic/versions/…_s70_jobs.py`(신설) · `backend/schemas/llm.py`(목록 항목 가산). 그 밖 `services/**` · `routers/**` · `prompts/**` · `database.py` 변경 0.

- [x] B-0 착수 실측(코드 0 · 결과를 §7에): ① 전체 테스트 기준선(`scripts/run-tests.ps1 -Full` — 1407 passed 예상 · 다르면 그 수가 기준선 · `test_applied_exam` 2건은 `claude` CLI 미탐지 시 환경 의존 실패) ② 테스트 패치 지점 재실측 — `cs._QUEUE`에 직접 넣는 곳과 그 kind · `_CURRENT_JOB_ID` 대입 11곳 · `expire_stale_runs`·lifespan을 부르는 테스트(§1 끝 문단과 다르면 멈추고 보고) ③ 테스트의 DB 격리 방식(`conftest.py` — 엔진·세션·테이블 생성 경로)과 `with TestClient(app)`로 lifespan을 타는 테스트 목록 ④ 잡 레코드 값 전수 — 11개 `start_*`가 심는 키의 타입(바이트·콜백·비직렬화 값 0 확인 · `_basis_docs`의 모양·크기) ⑤ `split_analyze` 재투입 가능성(§2 F 조건 — `import/split/` 복구 뒤 `apply_analyze_result` 적용) ⑥ 세션 의존 4 kind의 핸들러·`finalize`가 세션 저장소를 실제로 읽는 줄(§2 F "불가" 근거의 줄 번호) ⑦ 기동 스크립트(`2_StartServer.bat` 계열)가 `alembic upgrade head`를 실행하는지(안 하면 §2 G-1 폴백이 실사용 경로가 된다 — 보고) ⑧ `schemas/llm.py` `JobListItem.status`의 타입(Literal이면 가산 대상) ⑨ `job_runner.py`·`convert_service.py`·`main.py` 줄 수 ⑩ Alembic head = `f3a7c9e2b815` 단일 확인.
- [x] B-1(PR-B) `models.Job` + Alembic 리비전 — 마스터 §6.2 `jobs` 그대로(컬럼명·타입·NULL·FK) · 빈 DB `upgrade → downgrade → upgrade` 왕복 + FTS 트리거 3개 유지 확인.
- [x] B-2(PR-B) `job_store.py` — 등록·시작·종료·삭제·조회 + 직렬화(§2 E 상수) · 자체 세션.
- [x] B-3(PR-B) `job_runner.configure(store=…)` + 4시점 호출(§2 D 표 · 이 PR에서는 "시작 기록 실패 = 경고 로그"까지만 — 엄격화는 PR-C) · `job_recovery.install()` + `main.py` lifespan 주입. → 게이트(저장소 미주입 경로 = 기존 테스트 전건 무수정).
- [x] B-4(PR-C) 시작 기록 엄격화(§2 D "시작" 행 — 재시도 1회 → `error` 확정 · 핸들러 미호출).
- [x] B-5(PR-C) `job_recovery.recover_on_startup()` — §2 G 1~8(+ `interrupted` 이벤트 · `_interrupted` 표지 · `job_list_status` 가지 · `error_info` 값 = §2 H) · `import_run_service` 구독 가지 + "살아 있는 잡 없는 진행 상태만 `expired`" 함수 · `main.py` 훅 교체·순서 변경.
- [x] B-6(PR-C) `convert_tmp/` 기동 청소(§2 L — `_cleanup_job_tmp` 경유) · `backup_service` 복원 끝 `after_restore()`(§2 K) · FB-56ⓑ(§2 M). → 게이트.
- [x] B-7(PR-D) 2레인 — `register_handler(…, lane=, requeue=)` 10줄 · 레인별 큐·워커·실행 중 표지 · 일시정지·취소·사망 감지 레인화 · 목록 `lane` 가산 · V-R4 호환(§2 I 끝 항 · N). → 게이트.
- [x] B-8(PR-E) 보존 정책(§2 J — 7일 정리 · 24h 편승 · `dismiss` = 행 삭제). → 게이트.

### 묶음 F — 프론트(frontend-dev · PR-F)

소유 파일: `frontend/src/api/types.ts` · `components/JobCenterPanel.tsx` · `components/JobCenterRunGroup.tsx` · (필요 시) `utils/jobRoutes.ts`. 그 밖 `frontend/src/**` 변경 0 · 색 = 토큰만(불변 규칙 5).

- [x] F-0 착수 실측: `LlmErrorKind`를 전수 분기(`switch`/레코드 맵)하는 곳 · `jobRoutes`가 `ref`의 null id에서 링크를 숨기는지 · kind별 패널 9곳이 `error` + 모르는 `error_info.kind`를 일반 오류로 렌더하는지(코드 판독 — 깨지는 곳이 있으면 보고).
- [x] F-1 타입 가산 — `LlmJobListStatus`에 `'interrupted'` · `LlmErrorKind`에 `'interrupted'` · 목록 항목 `lane`.
- [x] F-2 `JobCenterPanel` — `interrupted` 배지·문구(§2 H U1 확정값) · 종료·지우기 가능 판정에 포함 · 취소 불가 · `error_info.message`/`action` 서버 값 그대로 렌더 · **대기 순번 = 같은 `lane` 안에서**.
- [x] F-3 `JobCenterRunGroup` — 집계에 "중단 n" · [목록에서 지우기] 대상에 포함.
- [x] F-4 `npm run typecheck`·`lint:ci`·`verify`·`build` 통과 · dist 커밋(관례).

### 묶음 V — 검증(메인 세션 · 테스트 작성은 backend-dev)

소유 파일: `backend/tests/test_job_persistence_characterization.py`(신설 — PR-A) · `backend/tests/test_job_store.py` · `test_job_recovery.py` · `test_job_lanes.py`(신설) · `backend/tests/conftest.py`(영속 픽스처·격리 상수 추가만). 기존 테스트 파일 수정 0.

- [x] V-0(PR-A) 특성 테스트(§2 P 표 A 행) — **B-1 이전에** 현행 코드에서 전건 통과 → 통과 수 기록. 이 stage가 뒤집는 현행(기동 시 진행 상태 전부 `expired` · 단일 큐 순서)은 특성 테스트에 넣지 않고 B-0에서 1회 관찰해 §7에 적는다.
- [x] V-1(PR-B) 저장소 테스트 — 4시점 쓰기 · 조건부 UPDATE(취소 뒤 도착한 시작 기록이 `cancelled`를 되돌리지 않는다) · 직렬화(런타임 키 부재 · 재투입 불가 kind = 표시용 키만 · 상한 초과 result = NULL · 비직렬화 값 = payload NULL) · 저장소 미주입 = DB 접근 0.
- [x] V-2(PR-C) 불변식 테스트 — 시작 기록이 2회 실패하면 핸들러 호출 0 + 잡 `error`.
- [x] V-3(PR-C) **G1 테스트**(§2 O ⓘⓙⓚ).
- [x] V-4(PR-C) 재투입 표 테스트(§2 F — 10 kind × `queued`/`running` · `_tmp_path` 없는 파일 변환 · 7일 초과 · payload NULL) · `interrupted`가 실패 수집 구독자를 부르지 않는다 · 분할 run(조각 1 중단 + 2 재투입)의 `chunks_failed`·상태.
- [x] V-5(PR-C) 복원 테스트(미종료 행 = 전부 `interrupted` · 재투입 0 · 진행 상태 run `expired`) · 기동 청소 테스트(미참조 파일 삭제 · 재투입 잡 파일 보존 · `CONVERT_TMP_DIR` 밖·하위 디렉터리 무접촉) · FB-56ⓑ 테스트(사망 복구가 `_proc` 종료 함수를 1회 부른다 — 가짜 핸들).
- [x] V-6(PR-D) 레인 테스트 — **bulk 20잡 대기(첫 잡이 핸들러 안에서 대기) 중 `regenerate` 투입 → bulk가 하나도 끝나기 전에 시작 이벤트** · 레인당 동시 1 · 일시정지가 두 레인 모두 보류 · 실행 중 2잡 각각 취소 · 목록 순서·`lane` · 한 레인 워커 사망이 다른 레인을 막지 않는다.
- [x] V-7(PR-E) 보존 테스트 — 7일 지난 종료 행 삭제 · 미종료 행·7일 안 행 보존 · `jobs` 밖 테이블 행 수 무변 · 지우기 = 행 삭제.
- [x] V-8 PR별 게이트 기록(§2 P) — 전체 테스트 수 · diff 0 3종을 §7 표로 · `scripts/invariant-scan.ps1` PASS(기준선 갱신 0).
- [x] V-9 유출 단언 — 목록·kind별 상태 응답에 `payload_json`·`_prompt` 문자열 부재(불변 규칙 1).
- [x] V-10 CI: PR-A~G 각각 2잡 통과.

### 묶음 D — 문서

- [x] D-1 이 문서 체크박스 `[x]` · §7 완료 기록(커밋·PR · B-0 실측 · 게이트 표 · 편차 · U1·U2 확정값 · 검토 결과 · V3-07 인계 이음매).
- [x] D-2 설계 `.api.md` §4.37·§4.24 `[S70]` · `.screens.md` §5.14 `[S70]`의 "착수 전" → "구현 실측 확정"(편차 기록 · Design 판번 +1 · 머리말 회전).
- [x] D-3 마스터 §6.2 `jobs` "구현 확정"(Alembic 리비전 id) · §14 M44 ✅ · §15 R52 `← 실측` · §6.2 구현 노트의 `import_runs` 기동 정리 문장 갱신(판번 +1 · 머리말 회전).
- [x] D-4 `v3.plan.md` — V3-06 절 `← 완료` 1줄 · §2 G1 행 판정 추기 · §8 V-R2·V-R4 행 추기.
- [x] D-5 `docs/manual/user-manual.html` — 작업 센터 절(재시작 뒤 이어짐 · "중단됨" · 동시 실행 2).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **`convert_service` 분할(V3-07)** — `_do_*`·`start_*`/`get_*`/`apply_*` 이동 · 재수출·어댑터·`jobs` 인자·속성 위임 제거 · 테스트 패치 지점 이전 · 메모리 내부 literal(`"running"` 공용) 정리 · FB-56ⓐ.
- **`running` 잡의 재실행 · 체크포인트 재개** — 어떤 kind도(V-R2). `interrupted` 잡의 자동 재시도 · 작업 센터 재시작 버튼(설계 §4.24 ⓑ 기존 확정).
- **세션 저장소 5곳(`TtlStore`)·미리보기·분할 상태의 영속화** — 재투입 불가 4 kind를 가능으로 바꾸는 일 포함.
- **잡 이력 화면 · 이력 조회 API · 페이지네이션** — 7일 보존 행은 진단용이며 노출하지 않는다. 신규 엔드포인트 0.
- **일시정지 플래그 영속화**(재시작 시 해제 그대로 — U2가 대안으로 확정되면 그 규약만 교체) · settings 키 0.
- **레인 수·동시성 설정화** · 레인 3개 이상 · 우선순위 큐 · kind별 동시성 · 엔진별 레인.
- **이전 프로세스의 하위 프로세스 종료** · PID 저장(§2 M).
- **진행 정보(`_phase`·`_usage`)·ETA 표본·폴백 엔진의 영속**.
- **`import_runs` 계약 변경** — 상태값·이벤트 type 추가 0(중단은 기존 `expired`·`job_failed`로 표현) · `import_run_events` DDL 무접촉 · `expire_stale_runs` 본문.
- **`jobs` 외 DDL** · 인덱스 추가 · `jobs`에 컬럼 추가(`lane`·`label`·`pid`) — 필요해 보이면 멈추고 보고(§6.2 먼저).
- **백업 형식·복원 가드 변경** · 백업에서 `jobs` 제외.
- **`convert_tmp/` 밖 파일 삭제** · `sources/**`·`import/**`·`backups/` 무접촉 · 삭제 호출을 `_cleanup_job_tmp` 밖에 만드는 것 · `invariant-baseline.json` 갱신.
- **기존 테스트 수정**(skip·xfail 포함) · PR-A 이후 특성 테스트 수정 · stage-68 골든 재생성.
- **프롬프트·LLM 호출 경로·엔진 선택·폴백** · `prompts/**` · `database.py` PRAGMA.
- **신규 의존 0** · CLAUDE.md(버전 줄은 발행 시) · stage-54 캡처 지시서.

## 5. DoD

**실행 검증**

1. **G1**: V-3 통과 — 대기 2 재투입(등록순 완료) · 실행 중 1 = 목록 `interrupted`(재실행 0) · 진행 상태인데 살아 있는 잡이 없는 반입 건 0 · `TestClient` 2회 기동 변형 통과.
2. **멱등성(V-R2)**: V-2·V-4 통과 — `running` 행 재실행 0 · 재투입 불가 kind 재투입 0 · 시작 기록 실패 시 핸들러 호출 0.
3. **2레인**: V-6 통과 — bulk 20 대기 중 대화형 잡 즉시 시작 · 레인당 동시 1.
4. **보존**: V-7 통과 — 삭제는 `jobs` 행뿐(다른 테이블 행 수 무변).
5. **백업·복원**: 백업 DB에 `jobs` 테이블 존재(단언) · V-5 복원 테스트 통과 · 결정 기록 = §2 K.
6. **DDL 절차(불변 규칙 6)**: `models.Job` = 마스터 §6.2 `jobs`(컬럼 11 · 인덱스 0) · Alembic 왕복 성공 · head 단일.
7. **단방향 의존**(Grep): `job_runner.py`에서 `^\s*(from|import)\s.*(database|models|convert_service|import_run_service|job_store|job_recovery)` **0건** · `job_store.py`에서 `convert_service|job_runner` import **0건**.
8. **FB-56**: ⓑ V-5의 프로세스 종료 단언 통과 ⓒ 설계 `.api.md` §4.24의 포인터 2곳이 `job_runner`를 가리킨다(편성에서 반영 — 구현 뒤 재확인).
9. **외부 계약**: 기존 테스트 파일 diff 0(B-0 기준선 전건 무수정 통과) · 특성 85 · 스모크 40 · 골든 diff 0 · 응답 가산은 설계 §4.37 `[S70]` 표의 3항(목록 `status` 값 1 · `lane` · `error_info.kind` 값 1)뿐 · V-9 유출 단언 통과.
10. `scripts/run-tests.ps1 -Full` 실패 0 · `scripts/invariant-scan.ps1` PASS(기준선 갱신 0) · 프론트 typecheck·lint·verify·build 통과 · CI 2잡이 PR-A~G 전부 통과 · `convert_tmp/` 밖 삭제 0(V-5).

**사용자 확인**

11. **실제 서버 재시작 1회**(발행 게이트): 변환 2건 이상을 대기에 넣고(일시정지 → 투입) `2_StartServer.bat`로 재시작 → 작업 센터에 대기 잡이 이어서 돌고, 실행 중에 끊은 잡은 "중단됨"으로 보이며, 반입 건 카드가 멈춘 채 남지 않는지. 폰 실기기 확인은 불요(화면 변화 = 배지 1종).

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.08.1(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정). "의도된 동작 변경 8건"(§2 A)을 사용자 말로 명기.
2. `VERSION` · tag · `CLAUDE.md` 머리 버전 줄은 발행 시(release PR)에만 — DoD 11 회신 뒤.
3. `docs/01-plan/stage-index.md` 70행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **V3-P2 행은 §1 잔류**(비고의 "V3-06 = stage-70 편성"을 "V3-06 완료(stage-70 · 날짜)"로 · 잔여 = 07) · **FB-56 행**: ⓐ가 남으므로 종결하지 않고 비고를 "ⓑⓒ 완료(stage-70 · 날짜) · ⓐ 잔여"로 · **R52 행**: `감시(구현 완료 날짜)` + 실측 1구 · `scripts/backlog-scan.ps1` PASS 확인. 범위 밖 발견은 `/backlog`로 새 FB(이 문서에 구현 추가 금지).
5. 출처 추기 — 별지 §13 **FB-56** 행 `← 완료(날짜): stage-70`(ⓑⓒ · ⓐ 잔여) · `v3.plan.md` V3-06·G1·V-R2·V-R4(D-4) · 마스터 §14 M44 ✅ · §15 R52 `← 실측`(D-3).
6. 설계 3분할 = D-2("실측 확정" 재개정).
7. 매뉴얼 = **갱신 필요**(D-5).
8. 다음 = backlog V3-P2의 V3-07(`convert_service` 분할 — 사소 · G2 마감) 편성(`/stage-plan`).

## 7. 완료 기록

### 7.1 B-0 착수 실측 (2026-12-08 · 코드 0)

| # | 결과 |
|---|---|
| ① | 기준선 = **1407 passed**(예상과 같음 · `test_applied_exam` 환경 의존 실패 없음) |
| ② | `_CURRENT_JOB_ID` 대입 11곳(`test_job_center.py`) · `expire_stale_runs` 직접 호출 1건(`test_import_runs.py:600~602`) = §1과 일치. **`cs._QUEUE.put` 직접 투입에 interactive kind가 있다** — `explain`(`test_job_center.py:124·354` · `test_job_runner.py:509`) · 특성 하니스(`test_job_runner_characterization.py:158` — kind 10종 전부) → §2 N 멈춤 조건 해당(PR-D 설계 제약 — 7.3) |
| ③ | `conftest.py` = `migrated_db`(템플릿 복사 + Alembic head)·`db_session`·`client`(lifespan 미실행) + autouse `_isolate_runtime_dirs`(디렉터리 상수 8개) · 파일별 `create_engine(tmp)` + `import_run_service._session_factory` 패치. **lifespan을 타는 기존 테스트 0건**(PR-A 특성 테스트가 처음) |
| ④ | 바이트·콜백 값 0(`_input_size`는 int). 비직렬화 = `_proc`·`_api_stream` + **datetime 5종**(`created_at`·`_started_at`·`_last_activity_at`·`_dequeued_at`·`_finished_at` — §1의 "4종"은 오기 · 전부 §2 E 런타임 키 목록에 이미 있다). `_basis_docs` = `list[dict]`(본문·정답 포함 · 상한 20만 자) — 재투입 불가 kind라 저장하지 않는다(§2 E) |
| ⑤ | `split_analyze` 재투입 **가능** — `apply_analyze_result` → `get_state_or_404`가 `import/split/{id}.json`에서 복구(`split_service.py:107·126~139`) · 원문은 `sources/`에서 재추출. 상태 JSON이 `KEEP_MAX=20`으로 정리됐거나 원본이 없으면 잡 `error`(안전한 실패) |
| ⑥ | 세션 의존 4 kind의 `_do_*` 핸들러는 세션 저장소를 읽지 않는다 — 읽는 곳은 **결과를 받아 가는 쪽**(`answer_key_service.py:208·433` · `applied_exam_service.py:270` · `improve_service.py:892·918`). §2 F "불가"의 근거 = "재투입하면 실행은 되지만 조회가 404 — LLM 비용만 쓴다"(결론 무변) |
| ⑦ | 기동 스크립트가 `alembic upgrade head` 실행(`2_StartServer.bat:22` · `Dev_StartServer.bat:32` · `1_Setup.bat:99`) — §2 G-1 폴백은 실사용 경로 아님 |
| ⑧ | `schemas/llm.py:90` `JobListStatus` = Literal 5종 → `"interrupted"` 가산 대상 |
| ⑨ | `job_runner.py` 799 · `convert_service.py` 3354 · `main.py` 448줄 |
| ⑩ | Alembic head = `f3a7c9e2b815` 단일(리비전 9개 단일 사슬) |

**뒤집는 현행 관찰(1회 · 특성 테스트 미포함)**: ⓘ 일시정지 중 대기 convert 잡이 연결된 `converting` run도 lifespan 기동 시 `expired`가 된다(→ §2 A ④가 뒤집는다) ⓙ 붙잡힌 bulk(`convert`) 뒤의 `regenerate`는 convert가 끝날 때까지 핸들러 호출 0(→ ⑧이 뒤집는다).

### 7.2 PR-A — 특성 테스트 (V-0)

`backend/tests/test_job_persistence_characterization.py` 신설 **15건**(lifespan 기동 정리 4 · 복원 가드 4 · 목록·일시정지·취소·지우기 HTTP 3 · 같은 레인 kind 순서 4) · 운영 코드 0줄 · 기존 테스트 수정 0 · 전체 **1407 → 1422 passed** · `invariant-scan` PASS(기준선 갱신 0). 넣지 않은 것 = 진행 run 무조건 expire(④) · bulk·interactive 혼합 순서(⑧) · 항목 키 정확 일치(`lane` 가산) · "정리 → 백업" 순서(C가 바꾼다).

### 7.3 착수 실측이 낸 설계 제약 (PR-B·D 착수 전 판정 대상)

- **`_QUEUE` 재수출과 interactive kind**(7.1 ②): 기존 테스트가 `cs._QUEUE`에 `explain`·`regenerate`·`explain_extra`를 직접 넣는다.
- **목록 항목 키 정확 일치 단언**: `test_job_runner_characterization.py:762` `assert set(item) == EXPECTED_ITEM_KEYS`(서비스 dict) — `lane`을 서비스 dict에 넣으면 "특성 85건 diff 0"이 깨진다.
- **테스트의 실 DB 쓰기 위험**: lifespan을 타는 테스트가 `install()`을 거치면 실 `study.db`에 `jobs` 행을 쓸 수 있다 → `job_store`는 세션 팩토리를 호출 시점에 `database.SessionLocal`로 조회하고 `conftest.py`에 격리 가드를 둔다.

**판정(2026-12-08 · 메인 세션 — 위임 범위의 구현 방식 결정 · 계약 무변)**: ⓘ 레인 분배는 `submit`에서만 한다 — 워커는 자기 큐에 든 잡을 kind와 무관하게 처리하고 `cs._QUEUE` 재수출은 bulk 큐를 가리킨다(직접 투입 테스트 = 종전처럼 한 워커에서 직렬) ⓙ `lane`은 서비스 목록 dict가 아니라 응답 스키마 `JobListItem`에서 kind로 파생한다(`job_runner.kind_lane` — 표의 정본은 등록 10줄 그대로) ⓚ `job_store`·`job_recovery.install()`은 호출 시점에 `database.SessionLocal`·`database.engine`을 조회하고, `conftest.py` autouse `_isolate_job_store`가 모든 테스트의 기본 환경을 "저장소 미주입 + 빈 임시 DB"로 만든다(실 `study.db` 쓰기 경로 0).

### 7.4 PR-B — `jobs` 테이블 + write-through (B-1~3 · V-1)

Alembic 리비전 `b7d2e4f6a931_s70_jobs.py`(down = `f3a7c9e2b815` · create/drop뿐) · `models.Job`(컬럼 11 · 인덱스 0 = §6.2) · `services/job_store.py`(`JobStore` — 4시점 쓰기 + 조회 · 직렬화 상수 1곳) · `services/job_recovery.py`(`install()`만) · `job_runner.configure(store=…)` + 4시점 호출(락 밖 · 실패 = 경고 로그) · `register_handler(…, lane=, requeue=)` 메타 10줄(레인 동작은 PR-D) · lifespan 주입 1곳. 테스트 `test_job_store.py` 22건 · conftest 픽스처 3(`_isolate_job_store`·`persistent_jobs`·`simulate_process_death`). 전체 **1422 → 1444 passed** · 특성 2파일 diff 0 · `invariant-scan` PASS.

### 7.5 PR-C — 기동 복구 · `interrupted` · 복원 후 무력화 · 기동 청소 · FB-56ⓑ (B-4~6 · V-2~5 · V-9)

구현 위치(§2 G 1~8): `job_recovery.recover_on_startup`(주입·폴백 → `store.list_rows` → `_can_requeue` 판정 + `job_store.mark_interrupted` → `convert_service.sweep_convert_tmp`(삭제 = `_cleanup_job_tmp` 경유) → `convert_service.rebuild_job_record` + `job_runner.restore_record` → `job_runner.emit_interrupted`(구독 = `import_run_service.hook_job_interrupted`뿐) → `import_run_service.expire_runs_without_live_jobs` → `job_runner.requeue_existing`(같은 `job_id` · INSERT 없음)). 시작 기록 엄격화 = `job_runner._record_started`(예외 2회 → `_abort_unstarted` — 핸들러 미호출) · 복원 = `job_recovery.after_restore`(`backup_service.restore_backup` 끝 1곳) · FB-56ⓑ = `_finish_orphan(kill_handles=True)`(워커 사망 복구 경로만) · lifespan = `_recover_jobs` → `_maybe_auto_backup`. 테스트 `test_job_recovery.py` 43건 · 전체 **1444 → 1487 passed** · 특성 2파일 diff 0 · `invariant-scan` PASS(`fs-mutate` 기준선 무변) · `job_runner.py` 금지 import 0.

**편차**: ⓘ `schemas/convert.py` `ErrorKind`에 `"interrupted"` 가산(소유 파일 목록 밖 — `JobListItem.error_info`가 이 Literal을 써서 가산 없이는 목록 응답 검증이 실패한다 · §2 H의 "어휘 9 → 10" 그 자체) ⓙ PR-B가 만든 `test_job_store.py`의 1건에서 `record_started` 실패 주입 1줄 제거(PR-B 범위가 "시작 기록 실패 = 경고까지만"이라 그 단언은 B-4와 정면 충돌 — stage 이전 테스트 수정은 0 · 같은 동작은 V-2 3건이 덮는다) ⓚ `after_restore`는 복원본에 `jobs` 표가 없으면 저장소 주입을 해제한다(규약에 없던 방어).

**범위 밖 관찰(미수정)**: 시작 기록 실패로 `error`가 된 변환 계열 잡은 `failed` 이벤트를 타 실패 사례 수집 대상이 된다(§2 D "기존 미분류 경로" 그대로) · `backup_service`가 `engine`을 import 시점에 묶어 테스트가 `backup_service.engine`을 따로 패치한다.

### 7.6 PR-D — 2레인 (B-7 · V-6)

구조: 큐 `QUEUE`(bulk — `cs._QUEUE` 재수출과 같은 객체) · `IQUEUE`(interactive) · 워커 `_WORKER_THREAD`·`_IWORKER_THREAD` · 실행 중 표지 `CURRENT_JOB_ID`·`ICURRENT_JOB_ID`(판정 = `running_ids()` 합집합 — `cs._CURRENT_JOB_ID` 대입 11곳 무수정 호환) · 분배 = `submit`·`requeue_existing`의 `kind_lane(kind)`뿐 · 일시정지 이벤트 1개 공유 · 사망 감지 = 레인별 `_check_lane_worker`. `lane`은 `schemas/llm.py` `JobListItem`의 `model_validator`가 kind로 파생(서비스 dict 무변 · 라우터 수정 0) · `queue.concurrency` = 1 유지. 테스트 `test_job_lanes.py` 12건 · 전체 **1487 → 1499 passed**(`-Full` 3회 연속 통과 — 타이밍 흔들림 0) · 특성 2파일 diff 0 · 이 stage 테스트 수정 0 · `invariant-scan` PASS · 편차 0.

**관찰(미수정)**: `lane` 파생은 `convert_service` import 시점에 채워지는 등록 표에 의존한다 — 스키마만 단독 import하는 문맥에서는 전부 `bulk`로 떨어진다(현재 그런 사용처 0).

### 7.7 PR-E — 보존 정책 (B-8 · V-7)

`job_store.RETENTION`(7일 · 상수 1곳) + `JobStore.purge_retention`(종료 4종 · `finished_at < now-7일`만 삭제 — 미종료 행은 연령 무관 보존) · `job_runner._maybe_purge_store`(`purge_expired` 편승 — 락 밖 · 24시간에 1회 이하 · 저장소 미주입 = 무동작) · `job_recovery.recover_on_startup` 끝 1회(`after_restore`에는 없음) · 지우기 = `record_dismissed`(PR-B). 테스트 `test_job_retention.py` 7건(`jobs` 밖 4표 행 수 무변 단언 포함) · 전체 **1499 → 1506 passed** · 특성 2파일 diff 0 · `invariant-scan` PASS · 편차 0.

### 7.8 PR-F — 프론트 (F-0~F-4)

F-0 실측: `LlmErrorKind`·`LlmJobListStatus`를 전수 분기(`Record`·exhaustive `switch`)하는 곳 0 · kind별 패널 9곳은 `LlmErrorInfoView`가 `message`·`action`을 서버 값 그대로 렌더(모르는 kind = 일반 오류 박스 — 무수정) · 소유 밖 소비처(`api/llm.ts:34·43` · `useJobRecovery.ts:81` · `useImportRuns.ts:45` · `RunCard.tsx:127·128`)는 `interrupted`를 "활성 아님"으로 취급 · **세션 의존 4 kind의 이동 링크는 고정 경로라 `ref` id가 `null`이어도 보였다**(→ `jobRoutes.ts` 수정). 구현: `types.ts`(`'interrupted'` 2곳 · `LlmJobLane` · `lane` 필수 — `ConvertJobStatus` 무접촉) · `JobCenterPanel`(배지 "중단됨" = `border border-warning text-warning` · `isTerminal` · `message`·`action` 경고 색 렌더 · 대기 순번 = 레인별 카운터) · `JobCenterRunGroup`("중단 n" · 지우기 대상 포함) · `jobRoutes`(세션 의존 4 kind = `ref`의 `key_id`/`gen_id`/`reg_id`가 `null`이면 경로 `null` · `run_id` 딥링크 우선 규칙 무변 — 정상 항목은 id가 실려 경로 무변: `job_runner.job_ref`). typecheck·lint:ci·verify(11/11)·build 성공 · dist 재빌드. 소유 4파일 밖 `frontend/src` 변경 0. **U1 = 권고안 확정**(회신 없음 — 배지 "중단됨" · 레인 이름 미표시). 브라우저 시각 확인(다크·폰 폭)은 미실시.

### 7.9 검토 (stage-reviewer · Opus · 2026-12-08)

**1차 = 조건부 통과**(치명 0 · 중요 1 · 경미 4 · DoD 1~10 중 9 충족 + DoD 5 부분) → **수정(PR #167) → 재검토 통과**(새 결함 0 · 재현 스크립트 2개 재실행으로 닫힘 확인).

| # | 결함 | 수정 |
|---|---|---|
| 중요 1 | 백업 복원 뒤 레인 큐에 남은 옛 `job_id` 때문에 복원본에서 `interrupted`로 닫힌 잡이 재개 시 실행됐다(일시정지 + 취소 + 그 잡이 `queued`로 담긴 백업 복원 — §2 K ⓘ "재투입 0" 위반 · 격리 DB 재현) | `job_runner.worker_loop` 건너뛰기 조건 = 종료 상태 전체(`TERMINAL_JOB_STATES`) · `reset_registry`가 두 레인 큐를 비운다 · 재현 테스트 1 |
| 경미 1 | 등록 INSERT 전에 도착한 취소가 DB 행을 `queued`로 남겨 다음 기동에 재투입됐다 | `job_runner.submit`이 INSERT 뒤 종료 상태를 다시 읽어 종료 기록 재호출 · 재현 테스트 1 |
| 경미 2 | 낡은 주석·docstring 4곳 | 정정(동작 무변) |
| 경미 3 | DoD 5 "백업 DB에 `jobs` 존재"의 직접 단언 부재 | `create_backup` 산출물 단언 테스트 1 |
| 경미 4 | `models.Job.updated_at`의 미사용 `onupdate` | 제거(DDL 무변) |

**남기는 한계(코드로 막지 않음 — R52 `← 실측`에 기록)**: ⓘ 대기 잡 취소(또는 시작 기록 실패 뒤 확정)의 **종료 기록 자체가 DB 경합으로 실패**하면 행이 `queued`로 남아 다음 기동(등록 7일 안)에 실행될 수 있다(취소한 잡의 실행 — 중복 실행 아님 · 덮는 테스트 없음) ⓙ 서버 사망 뒤 CLI 하위 프로세스 잔존 여부 미실측(R52 ⑤) ⓚ 같은 DB를 보는 두 번째 프로세스(R52 ②). **관찰**: 보존 정리의 24시간 편승은 목록 폴링(`list_overview` → `purge_expired`)에 실린다(§2 D의 "폴링 DB 접근 0"은 조회에 대한 것 — 설계 §4.37 문언 정리) · `schemas/llm.py`가 `services.job_runner`를 import(§7.3 ⓙ 판정의 귀결).

### 7.10 게이트 표 · 확정값 · 인계

| PR | # | 전체 테스트 | 특성 2파일 diff | invariant | CI 2잡 |
|---|---|---|---|---|---|
| A 특성 테스트 | #161 | 1407 → 1422 | (신설) | PASS | 통과 |
| B `jobs` + write-through | #162 | 1444 | 0 | PASS | 통과 |
| C 기동 복구 | #163 | 1487 | 0 | PASS | 통과 |
| D 2레인 | #164 | 1499(3회 연속) | 0 | PASS | 통과 |
| E 보존 | #165 | 1506 | 0 | PASS | 통과 |
| F 프론트 | #166 | 1506 · typecheck·lint·verify·build 성공 | 0 | PASS | 통과 |
| 검토 수정 | #167 | **1509**(2회 연속) | 0 | PASS(기준선 갱신 0) | 통과 |

stage 이전 테스트 파일 diff 0(`git diff 31f7bd5 --stat -- backend/tests` = 신설 5파일 + conftest 추가) · 스모크·stage-68 골든 무접촉 · 단방향 의존 Grep 0건(DoD 7).

- **U1·U2 확정값**: 회신 없음 → 지시서 머리말 규약대로 **권고안 확정** — U1 배지 "중단됨"(경고 토큰) · 문구 2종(§2 H) · 레인 이름 미표시 / U2 재시작 뒤 대기 잡 **자동 실행**.
- **DoD**: 실행 검증 1~10 충족(검토 판정) · **11(실제 서버 재시작 1회) = 사용자 확인 대기 — 발행 게이트**. 브라우저 시각 확인("중단됨" 배지의 다크·폰 폭)도 미실시.
- **V3-07 인계**: `convert_service`의 재수출·어댑터·`_CURRENT_JOB_ID` 위임(bulk 표지)·`_QUEUE` 재수출(bulk 큐) 제거 · 메모리 내부 literal(`"running"` 공용) 정리 · FB-56ⓐ · `rebuild_job_record`·`sweep_convert_tmp`의 자리 · `backup_service`의 `engine` import 시점 결합(테스트가 따로 패치) · `test_job_recovery.py` `jr` 픽스처의 대기 조건(bulk 표지만 본다) · `lane` 파생이 `convert_service` import에 의존(§7.6).
- **운영 메모**: 머지된 코드는 서버 재시작부터 적용된다 — `2_StartServer.bat`가 `alembic upgrade head`로 `jobs` 표를 만들고 기동 복구가 돈다. 그 전까지 돌던 프로세스의 잡은 `jobs`에 행이 없어 첫 재시작에서는 종전처럼 사라진다(진행 상태 run은 `expired`).
