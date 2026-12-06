# Stage 65 — V3-01 테스트 기반: 공용 픽스처 · 파일 시스템 격리 · 코어 API 스모크 · 쿼리 수 상한 + 사소 결함 동승(FB-40ⓓ · FB-42 · FB-51) (v2.0.x · 사소)

> 상태: **발행 완료 — v2.07.4(2026-12-07 · stage-65·66 한 발행 단위 · v2.07.3 합류 · 사용자 위임 발행(2026-12-06 "알아서 발행") · 사용자 대면 기능 변경 0)** · 이하 = 발행 전 기록 그대로 — **완료 (발행 대기)** · 구현·검토 2026-12-07 · DoD 8/8 · Opus 통과(치명 0 · 중요 0 · 경미 3 반영) · 경위 = §7 · 편성 2026-12-06 · 번호 65 · **사용자 확정 대기 0** — 사용자 지시(2026-12-06) "알아서 스테이지로 묶고 알아서 편성" → 묶음·세부 규약(§2)은 위임 판정 = **권고안 확정 · 이견 시 해당 규약만 변경**(stage-57·59~64 전례). 사용자 조작이 필요한 항목 0.
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기·문서·운영 정비"): 테스트 토대 정비 + 잠재 결함 2건 수정. 새 기능 표면 0 · DDL 0(스키마 결과 무변 — §2 F) · 신규 엔드포인트 0 · 응답 스키마 변경 0 · settings 키 0 · 신규 의존 0 · 기능 퇴역 0 · 사용자 대면 변경 0. → 산출 버전 = 규약 ② PP+1 = **v2.07.3 예정**(직전 발행 v2.07.2 · 미발행 stage 0 · "선점 없음" 규약 — 완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0.
> 생성 경위: `backlog.md` §1 **V3-P1**(정본 `v3.plan.md` §4 P1 **V3-01** 50~59행 — 2026-11-10 감사 기반 V3 계획 · "다음 편성 1순위") + 동승 3건 — **FB-40ⓓ**(backlog §2 · 별지 `editor-v2.plan.md` §13 541행 — 테스트의 실 `convert_tmp/` 오염 · V3-01 단계 2가 이미 흡수 명기) · **FB-42**(backlog §2 · 별지 §13 548행 — Alembic downgrade 2건의 FTS 트리거 소실) · **FB-51**(backlog §2 · 별지 §13 581행 — 공용 `ui/Icon` 재렌더 시 안쪽 노드 교체). FB-40의 ⓐⓑⓒⓔⓕ는 이 stage 밖(행 미종결).
> 정본 포인터: 범위·순서 = `v3.plan.md` V3-01 · 설계 계약 **무변**(API 0 · 화면 0 — 설계 3분할 판번 올리지 않음) · DDL 단일 출처 마스터 §6.2 **무변** · 불변 규칙 4(`sources/` 무접촉)·6(§2 F에 관계 명기)·7(필수 테스트 = `sm2.py` — 이 stage의 테스트는 "실행 스모크"의 자동화)·9·10 · D10/R40(신규 의존 0) · R37(엔트리 청크 Δ 기록) · 후속 = **stage-66(V3-02 CI)** — 이 stage의 격리·밀폐가 선행 조건.

## 1. 범위 (백엔드 테스트 토대 + 마이그레이션 2파일 + 프론트 1파일 · 코드 실측 2026-12-06)

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep·Read 근거) |
|---|---|---|---|
| **V3-01 ① 공용 픽스처**(backlog §1 V3-P1 · `v3.plan.md` 54행) | 정비(테스트) | conftest에 `migrated_db` · `db_session` · `client` | `backend/tests/conftest.py` = **6행**(환경변수 `STUDY_HUB_ALLOWED_HOSTS` 1줄뿐 `:5` · 픽스처 0). 테스트 파일 44개(Glob `backend/tests/test_*.py`) 중 로컬 `db`/`client` 픽스처 정의 = 34곳(Grep `^def (client\|db…)` — 예 `test_category_delete.py:35·59`) · 전부 `sqlite:///:memory:` + `Base.metadata.create_all`(예 `test_category_delete.py:36~48`) → **FTS 가상 테이블·트리거 없음**(트리거는 Alembic에만 — `70c7e667765f_s9_fts_trigram_rebuild.py:64·72·80`), 한 파일은 트리거를 손으로 재현(`test_title_cleanup.py:27~28`). 실 엔진 = `database.py:17~29`(WAL + `foreign_keys=ON` 리스너) · `get_db` `:39` · Alembic URL = `alembic/env.py:13·22`가 `database.DATABASE_URL`로 ini 값을 덮어씀(= 실 `study.db`) |
| **V3-01 ② 파일 시스템 격리 = FB-40ⓓ**(`v3.plan.md` 55행 · 별지 §13 541행 ⓓ) | 결함(테스트 오염) | 전체 실행 1회당 실 `convert_tmp/` 7개(약 1.6MB) 누적 | 대상 5개 = 모듈 전역 상수: `services/convert_service.py:67` `CONVERT_TMP_DIR` · `services/improve_service.py:49·50` `CASES_DIR`·`PROPOSALS_DIR` · `services/backup_service.py:23` `BACKUPS_DIR` · `services/preview_store.py:29` `AUTO_DIR`. `from … import <이 이름>` 재결속 = Grep 1줄 형태 0건(여러 줄 import는 B-0에서 재확인). 개별 테스트의 자체 격리(`tmp_path`·`monkeypatch` 사용) = 22파일 — 나머지가 실 경로에 쓴다 |
| **V3-01 ③ 코어 API 스모크**(`v3.plan.md` 56행) | 신설(테스트) | 8라우터 통합 테스트 `tests/test_core_api_smoke.py` | 파일 없음(Glob). 라우터 실측: `routers/documents.py:44` `/api/documents` · `search.py:14·17` `GET /api/search` · `stats.py:19·37·42·51` `/api/dashboard`·`/api/stats/streak`·`/weakness`·`/accuracy-trend`(prefix 없음 `:16`) · `srs.py:19·22` `GET /api/srs/today` · `quiz.py:18·25` `POST /api/quiz/session`·`POST /api/attempts`(prefix 없음 `:15`) · `exam.py:23·26·40` `POST /api/exam/session`·`GET /history` · `settings.py:12·15·20` GET·PUT · `backups.py:11·14·19·24` POST·GET·restore |
| **V3-01 ④ 쿼리 수 상한**(`v3.plan.md` 57행) | 신설(테스트) | `before_cursor_execute` 훅으로 엔드포인트별 상한을 현재 값으로 고정 | 현행 계측 0(Grep `before_cursor_execute` · `backend/` — B-0에서 확인) · 낮추는 일은 V3-15 |
| **환경 의존 2건 밀폐**(V3-01 목표 "회귀 0을 증명" · stage-66 CI 선행) | 정비(테스트) | `test_applied_exam.py` 2건이 실 PATH의 claude CLI 탐지에 의존 | `test_start_applied_exam_job_stores_mode_in_job_record_label_unchanged` · `test_get_status_result_includes_mode_field` — `llm_engine_service.is_engine_available("claude-cli")`를 스텁 없이 탄다(2026-08-23 실측 기록 · 이 PC는 `exe_locate` 도입 뒤 통과 — **현재 코드에서 B-0 재확인**). CLI 없는 CI 러너에서는 실패 |
| **FB-42**(backlog §2 · 별지 §13 548행) | 결함(잠재 · 마이그레이션) | downgrade 2건이 `documents` 재생성으로 FTS 트리거 3개 소실 | `alembic/versions/9b1e0f7c4a2d_s35_documents_blocks.py:39~44` — `batch_alter_table('documents', recreate='always')` 안에서 `drop_column` 3건(`blocks_version`·`explanation_blocks`·`content_blocks`) · `a1c9f3d8e421_s28_document_style.py:34~37` — 같은 형태로 `drop_column('style')`. 두 파일 docstring이 "DROP COLUMN 미지원 버전 호환을 위해 batch(recreate)"라고 적음(`9b1e…:10~11` · `a1c9…:7~8`). 네이티브 전례 = `e8b3c5d1f402_s59_explanation_extra.py:34` · `f3a7c9e2b815_s63_exam_ref.py:39`(`op.drop_column('documents', …)` — 후자는 왕복 뒤 트리거 3개 유지 실측 · R51). upgrade 본문은 두 파일 모두 재생성 없음(`add_column`만) |
| **FB-51**(backlog §2 · 별지 §13 581행) | 결함(잠재 · 공용 부품) | 렌더마다 새 `{ __html }` 객체 → 재렌더 때 svg 안쪽 노드 교체 → 누르는 도중 재렌더 시 click 유실 | `frontend/src/components/ui/Icon.tsx:36` `dangerouslySetInnerHTML={{ __html: ICONS[name] }}`(렌더마다 새 객체) · 아이콘 표 = `ui/icons.ts:8` `ICONS` · `:54` `IconName = keyof typeof ICONS` · 우회 중인 곳 = `components/ExploreDeleteNotice.tsx:34~36`(타이머 ref) · `:165`(`memo`). 프론트 테스트 러너 없음(`frontend/package.json:6~12` scripts = dev·build·postbuild·lint·preview) |

기준선: 전체 테스트 **915 passed**(2026-12-06 실측 — `v3.plan.md` 58행의 "755건"은 2026-11-10 수치 · 낡음).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · **사용자 확정 대기 0**)

**A. 묶음 판정** — V3-01 전 단계 + FB-40ⓓ + FB-42 + FB-51 + 환경 의존 2건 밀폐를 한 stage로 묶는다. 근거: ⓓ는 V3-01 단계 2 자체 · FB-42의 검증(왕복 뒤 트리거 단언)은 `migrated_db`와 같은 Alembic 구동 표면을 쓴다 · FB-51은 1파일 수정이고 백엔드 묶음과 파일이 겹치지 않아 병렬 가능 · 환경 의존 2건은 stage-66(CI)이 깨끗이 돌기 위한 전제다. **뺀 것**: FB-40 ⓐⓑⓔ(V3-P2 잡 러너 흡수 예정) · ⓒⓕ(성격이 달라 미편성 유지) — §4.

**B. 픽스처 3종**(conftest — 이름 고정)
- `migrated_db`(function): **Alembic head를 적용한 임시 SQLite 파일**의 엔진을 준다. 구현 = 세션 범위 내부 픽스처가 템플릿 DB 1개를 `tmp_path_factory` 아래에 만들고(`command.upgrade(cfg, "head")` 1회), 테스트마다 그 파일을 `tmp_path`로 복사해 엔진을 연다. 엔진에는 `database.py:23~29`와 **같은 PRAGMA 리스너**(WAL + `foreign_keys=ON`)를 단다. 종료 시 `engine.dispose()`.
- Alembic URL 주입: `env.py` **무수정**이 원칙 — `env.py:13`이 실행 때마다 `database` 모듈에서 `DATABASE_URL`을 읽으므로, 템플릿을 만드는 동안만 `database.DATABASE_URL`을 임시 경로로 바꿨다가 **즉시 원복**한다(세션 범위라 `pytest.MonkeyPatch()` 컨텍스트 사용). `Config`는 ini 파일 없이 만들고 `script_location`만 지정한다(`env.py:26~27`의 `fileConfig`가 pytest 로깅을 재설정하지 않게). **안전 단언**: `upgrade` 호출 직전 URL이 임시 디렉터리 아래임을 `assert`(실 `study.db` 무접촉 — 실패하면 테스트가 아니라 수집 단계에서 멈춘다). 이 방식이 통하지 않으면 `env.py`에 "호출자가 넘긴 URL 우선" 분기 **1개**까지 허용(기본 동작 무변 조건 · §7에 사유 기록).
- `db_session`(function): `migrated_db` 엔진의 세션(`autoflush=False`·`autocommit=False` — `database.py:32`와 동일) · 종료 시 close.
- `client`(function): `main.app.dependency_overrides[get_db]` → `db_session` · `TestClient(main.app)`(`with` 없이 — lifespan 미실행 · 기존 전례 `test_category_delete.py:59~67`) · 종료 시 override 제거.
- **기존 파일의 로컬 픽스처는 손대지 않는다**(V3-01 "하지 않는 것"). 같은 이름(`client`)을 파일 안에서 정의한 곳은 pytest 규칙대로 로컬이 이긴다 — 충돌 0.

**C. 파일 시스템 격리**(autouse · function) — §1 ②의 5개 모듈 상수를 `monkeypatch.setattr`로 `tmp_path` 아래 하위 디렉터리로 바꾼다(디렉터리는 미리 만든다). 모듈 import는 픽스처 **안에서**(conftest 머리의 환경변수 설정 `:5`가 먼저 실행돼야 한다). 자체 격리하는 기존 테스트는 autouse 뒤에 자기 값을 덮어쓰므로 무영향. B-0에서 ① 이 상수에서 **import 시점에 파생된 다른 상수·기본 인자**가 있는지 ② 실 디렉터리의 기존 파일을 **읽는** 테스트가 있는지 확인 — 있으면 그 지점만 추가 처리하고 §7에 기록(기존 테스트 본문 수정이 5곳을 넘으면 **멈추고 보고**).

**D. 코어 API 스모크**(`tests/test_core_api_smoke.py` — 공용 `client`·`db_session` 사용)
- 시드는 파일 안 헬퍼로 최소 구성(분류 1 · 개념 문서 1 · 문제 문서 2 이상 — `models`로 직접 삽입 · 반입 경로·LLM 호출 0).
- 라우터별 최소 1건(§1 ③의 경로): 문서 목록 · 검색(**2자 질의 1건 + 한글·영숫자 혼합 토큰 1건** — 시드에 맞춘 기대 건수를 **현재 동작 값으로 고정**) · 통계(대시보드 + streak·weakness·accuracy-trend) · SRS today · 퀴즈 세션 + 답안 제출 1회 · 모의고사 세션 + history · 설정 GET·PUT 왕복 · 백업 **GET 목록만**.
- 단언: 상태 코드 · 응답 골격(설계 §3 페이지네이션·에러 포맷 키) · **퀴즈·모의고사 세션 응답에 정답·해설 키 부재**(불변 1).
- `POST /api/backups`·`restore`는 넣지 않는다 — `backup_service`가 실 `DB_PATH`를 VACUUM 대상으로 삼는다(격리 대상은 디렉터리 5개뿐 · DB 경로 격리는 이 stage 밖).
- 요청 본문은 `schemas/`의 현행 모델을 읽어 맞춘다. 스모크가 **현행 결함을 드러내면 테스트를 현재 동작에 맞추지 말고 멈추고 보고**(FB 등재 대상 — 이 stage에서 운영 코드 수정 0).

**E. 쿼리 수 상한** — conftest에 계수 도우미(예 `query_counter` 픽스처 — `event.listen(engine, "before_cursor_execute", …)` · 컨텍스트 블록 안의 실행 수 반환 · 종료 시 `event.remove`). 스모크 파일 머리에 `QUERY_BUDGET = {"<METHOD> <path>": <실측값>}` 상수 1곳 → 각 호출을 `<=`로 단언. 값은 **구현 시 실측한 그대로**(여유분 0 — 시드가 고정이라 결정적). 주석으로 "V3-15에서 낮춘다 · 올리려면 사유를 PR에 적는다"를 남긴다.

**F. FB-42 수정 방식 = 네이티브 `op.drop_column`**(1순위) — 두 downgrade를 `op.drop_column('documents', '<컬럼>')` 나열로 바꾼다(전례 `e8b3c5d1f402:34`·`f3a7c9e2b815:39`). 대상 4컬럼은 인덱스·트리거·뷰에서 참조되지 않는다(FTS 트리거는 `title`·`content`·`explanation`만 참조 — `70c7e667765f:64~`) → SQLite 네이티브 DROP COLUMN 조건 충족. 낡은 docstring 문장(§1 실측)도 사실에 맞게 고친다. 네이티브가 실패하면 2순위 = 재생성 유지 + 같은 downgrade 끝에서 트리거 3개 재작성(정의는 그 리비전 시점의 정본 `70c7e667765f` upgrade 블록 그대로) — 채택 시 §7에 사유.
- **불변 규칙 6과의 관계**: 이 수정은 "스키마 변경"이 아니다 — 리비전 id·`down_revision`·upgrade 본문·각 리비전 지점의 테이블 정의가 전부 그대로이고, 바뀌는 것은 downgrade가 **트리거를 지우지 않게 되는 것**뿐(잘못 사라지던 것을 보존). 따라서 마스터 §6.2 갱신·새 Alembic 리비전·§15 R 행 **불요**. 운영 DB는 head에 있고 downgrade를 실행한 적이 없으면 무영향(FB-42 등재 실측).
- **검증 테스트** `tests/test_migration_roundtrip.py`(자체 임시 DB — 공용 템플릿을 오염시키지 않게 따로 만든다 · URL 주입 방식은 B와 같은 헬퍼): head → `630a4c2531e8`(= `9b1e0f7c4a2d`의 부모)로 downgrade → 트리거 3개(`documents_fts_ai/ad/au`) 존재 + 3컬럼 부재 단언 → `70c7e667765f`(= `a1c9f3d8e421`의 부모)로 downgrade → 트리거 3개 존재 + `style` 부재 + **기능 단언**(문서 1행 INSERT 뒤 `documents_fts` MATCH 1건) → `upgrade head` → 트리거 3개 + 4컬럼 복귀. 수정 전 코드에서 이 테스트가 **실패함을 먼저 확인**한다(재현 → 수정 → 통과). 경로 중간의 다른 리비전 downgrade가 **다른 이유로** 실패하면 고치지 말고 멈추고 보고(새 FB 후보).

**G. FB-51 수정 방식 = 아이콘 이름별 `{ __html }` 객체를 모듈 상수로** — `Icon.tsx` 모듈 범위에서 `ICONS`의 모든 키에 대해 객체를 1회 만들어 두고(예 `ICON_HTML: Record<IconName, { __html: string }>`), 렌더에서는 `dangerouslySetInnerHTML={ICON_HTML[name]}`로 **같은 참조**를 넘긴다. 대안(`svg *`에 `pointer-events: none`)은 채택하지 않는다 — 노드 교체 자체(원인)를 없애는 쪽이 낫고, CSS 대안은 `ui` 밖에서 쓰인 Icon까지 선택자를 넓혀야 한다. props·마크업·`icons.ts` 무변 · 1파일.
- 검증은 브라우저 실측(프론트 테스트 러너 신설 0 — 신규 의존 0): 안쪽 `path` 노드에 표식을 달고 재렌더를 일으킨 뒤 **같은 노드가 남아 있는지** + 재렌더가 끼는 아이콘 버튼의 빠른 클릭.
- stage-64 `ExploreDeleteNotice.tsx`의 우회(ref 타이머 · `memo`)는 **그대로 둔다**(§4).

**H. 환경 의존 2건 밀폐** — `test_applied_exam.py`의 해당 2개 테스트에서만 엔진 가용성 판정을 `monkeypatch`로 스텁한다(운영 코드 수정 0 · 다른 테스트 무변). B-0에서 현재도 PATH에 의존하는지 먼저 확인하고, 이미 의존하지 않으면 **수정하지 않고** 그 사실을 §7에 적는다. (옛 메모에 "사용자 승인 후 착수"로 남아 있던 항목 — 2026-12-06 위임 지시 범위로 편성 · 이견 시 이 규약만 뺀다.)

**I. 실행·분배** — 테스트 실행은 `scripts/run-tests.ps1`만(임베디드 파이썬 — `python -m pytest` 불가). 묶음 B(backend-dev)와 묶음 F(frontend-dev)는 소유 파일이 겹치지 않아 **병렬**. 서버가 필요한 실측(V-3)은 임시 포트(8000 금지) + 사본 DB · 끝나면 종료 + 리스너 부재 확인 · 프로세스 일괄 종료 명령 금지.

**J. 문서 영향** — 설계 3분할 **무변**(판번 그대로) · 마스터 계획 무변 · 매뉴얼 **갱신 불요**(사용자 대면 변경 0 — FB-51은 잠재 결함의 선제 수정이라 화면·조작 설명이 바뀌지 않는다).

## 3. 체크리스트

실행 순서: **(B ∥ F) → V → D**. 소유 파일 밖을 고쳐야 할 것 같으면 **고치지 말고 보고**한다(B의 `env.py` 예외는 §2 B 조건으로만).

### 묶음 B — 백엔드(backend-dev)

소유 파일: `backend/tests/conftest.py` · `backend/tests/test_core_api_smoke.py`(신설) · `backend/tests/test_migration_roundtrip.py`(신설) · `backend/tests/test_applied_exam.py`(해당 2개 테스트만) · `backend/alembic/versions/9b1e0f7c4a2d_s35_documents_blocks.py` · `backend/alembic/versions/a1c9f3d8e421_s28_document_style.py`(둘 다 downgrade 본문 + docstring만). `services/**`·`routers/**`·`models.py`·`database.py`·`main.py` 변경 0.

- [x] B-0 착수 실측(코드 0): ① `scripts/run-tests.ps1` 전체 실행으로 기준선 확인(915 passed 예상 — 다르면 수치를 §7에 적고 그 값을 기준선으로) ② 실 디렉터리 파일 수 **실행 전** 기록 — `convert_tmp/` · `improve/`(하위 포함) · `backups/` · `import/auto/` ③ §1 ②의 5개 상수에 대해 여러 줄 `from … import` 재결속 · import 시점 파생 상수 · 기본 인자 포착 여부 Grep ④ 실 디렉터리의 기존 파일을 읽는 테스트 유무 ⑤ `before_cursor_execute` 기존 사용 0 확인 ⑥ §1 "환경 의존 2건"이 현재도 실 PATH를 타는지 코드로 확인 ⑦ 스모크 대상 엔드포인트가 `get_db` 의존성으로만 DB에 닿는지(서비스 안 `SessionLocal()` 직접 생성 여부) — 직접 생성하는 엔드포인트는 스모크에서 빼고 §7에 적는다.
- [x] B-1 `conftest.py` — §2 B: 세션 범위 템플릿(Alembic head · URL 임시 주입 + 원복 + 안전 단언 · ini 없는 `Config`) → `migrated_db` → `db_session` → `client`. 머리의 환경변수 설정 줄은 그대로 맨 위.
- [x] B-2 `conftest.py` — §2 C: 파일 시스템 격리 autouse(5개 상수 → `tmp_path` 하위). B-0 ③④에서 나온 추가 지점 처리.
- [x] B-3 `conftest.py` — §2 E: 쿼리 계수 도우미.
- [x] B-4 `test_core_api_smoke.py` 신설 — §2 D: 시드 헬퍼 + 8라우터 호출·단언 + 정답·해설 키 부재 단언 + `QUERY_BUDGET` 실측값 고정.
- [x] B-5 `test_migration_roundtrip.py` 신설 — §2 F 검증 테스트. **수정 전 실패 확인**(실패 메시지 1줄을 §7에 기록).
- [x] B-6 마이그레이션 2파일 downgrade 수정 — §2 F(네이티브 `drop_column` · docstring 정정) → B-5 통과 확인.
- [x] B-7 `test_applied_exam.py` 2건 밀폐 — §2 H(B-0 ⑥ 결과에 따라 수정 또는 "불요" 기록).
- [x] B-8 자기 점검: `scripts/run-tests.ps1` 전체 실패 0(기준선 + 신규 건수 기록) · 신규 테스트만 `-Path`로 2회 연속 실행해 결과 동일(순서·잔류 상태 의존 0) · 소유 파일 밖 변경 0(`git diff --stat -- . ':!frontend/dist'`).

### 묶음 F — 프론트(frontend-dev)

소유 파일: `frontend/src/components/ui/Icon.tsx` 1개(+ 빌드 산출 `frontend/dist` — 저장소 관례대로 커밋).

- [x] F-0 착수 실측(코드 0): `Icon.tsx:36` 현행 확인 · `<Icon` 사용처에 `dangerouslySetInnerHTML`·`children`을 넘기는 곳이 없는지 Grep(타입상 `children` 제외 — `Icon.tsx:6`).
- [x] F-1 `Icon.tsx` — §2 G: 모듈 상수 표 1회 생성 → 렌더에서 참조 고정. props·a11y 분기·`forwardRef`·기본 크기 무변.
- [x] F-2 자기 점검: `npx tsc --noEmit` 0 · `npm run build` 성공(성공/실패 + 엔트리 청크 바이트 — 직전 기준선 1,571.48 kB(stage-64 §7) 대비 Δ 기록 · R37) · 소유 파일 밖 소스 변경 0.

### 묶음 V — 검증

- [x] V-1 자동: `scripts/run-tests.ps1` 전체 실패 0(기준선 + 신규) · `scripts/invariant-scan.ps1` PASS(기준선 갱신 0 예상 — 필요하면 사유 보고) · `npx tsc --noEmit` 0 · `npm run build` 성공.
- [x] V-2 격리 실측(FB-40ⓓ): 전체 실행 **뒤** 실 디렉터리 파일 수를 B-0 ②와 같은 방법으로 다시 세어 **4곳 모두 무변**(사용자 서버가 변환·백업 중이면 수치가 흔들리므로 한가한 때 측정 · 어긋나면 1회 재측정 후 원인 파일을 특정해 보고).
- [x] V-3 FB-51 브라우저 실측 — **임시 포트(8000 금지) + 사본 DB**(원본 `study.db` 무접촉 · 끝나면 서버 종료 + 리스너 부재 확인 · 프로세스 일괄 종료 명령 금지):
  - ⓐ 아이콘 버튼 1개의 안쪽 `path` 노드에 표식(임의 속성)을 단다 → 그 버튼이 재렌더되게 한다(호버·포커스·상위 상태 변경) → **표식이 남아 있다**(수정 전 빌드에서는 사라지는 것을 대조로 1회 확인 — 가능하면).
  - ⓑ 재렌더가 끼는 아이콘 버튼의 빠른 클릭(진입과 누름이 붙어 오는 입력) 10회 — click 유실 0. 대상 예: 모바일 헤더 아이콘 버튼 · 탐색 카드 ⋯ · 탐색 삭제 알림 띠 [닫기].
  - ⓒ 회귀: 아이콘 표시(크기 16·20·24 · 라벨 있는 아이콘의 `role="img"`) · 3테마에서 색(`currentColor`) · 콘솔 에러 0.
  - 실측하지 못한 항목은 §7에 **미실측**으로 적는다(추정 통과 금지).
- [x] V-4 stage-reviewer(Opus) 검토 — 특히 ① 템플릿 생성이 어떤 경우에도 실 `study.db`에 닿지 않는지(안전 단언 · 원복 누락 경로) ② autouse 격리가 기존 테스트의 자체 격리를 덮어쓰지 않는지 · 빠진 쓰기 경로 ③ 스모크가 "현재 동작 고정"인지(결함을 통과시키는 단언 0) · 정답·해설 부재 단언의 실효성 ④ 쿼리 상한 값이 실측값인지(임의 여유 0) ⑤ downgrade 수정이 upgrade·리비전 그래프를 건드리지 않았는지 · 왕복 테스트의 기능 단언 ⑥ `Icon.tsx` 참조 고정이 모든 아이콘 이름에 적용되는지 ⑦ 소유 파일·§4 경계 준수.

### 묶음 D — 문서

- [x] D-1 이 문서 체크박스 `[x]` · §7 완료 기록(커밋 · 테스트 수 전/후 · `QUERY_BUDGET` 실측표 · 파일 수 전/후 · 엔트리 청크 Δ · V-3 항목별 결과 · 미실측 · 편차 · 검토 결과).
- [x] D-2 `v3.plan.md` V3-01 항목에 `← 완료(날짜): stage-65` 1줄 + DoD 문구의 낡은 수치("755건")는 추기로만 바로잡는다(본문 재작성 금지).
- [x] D-3 설계 3분할 · 마스터 계획 · 매뉴얼 **무접촉** 확인(diff 0).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **기존 테스트의 픽스처 이관** — 로컬 `db`/`client` 34곳은 그대로(`v3.plan.md` 59행 — 리팩토링 stage가 그 파일을 건드릴 때 같이). 기존 테스트 본문 수정은 §2 C의 불가피한 지점(5곳 이하)과 §2 H의 2건뿐.
- **운영 코드 수정** — `services/**`·`routers/**`·`models.py`·`database.py`·`main.py` 변경 0. 스모크·쿼리 계수가 드러낸 결함·N+1은 **고치지 않고** 기록한다(결함 = FB 등재 · 쿼리 수 = V3-15).
- **쿼리 수 낮추기** · 인덱스 · DDL · 새 Alembic 리비전 · 마스터 §6.2 변경.
- **다른 마이그레이션 손질** — `c0ede2ef9ea5`의 `category_documents` 재생성(`:46·105`) 등 FB-42 밖의 downgrade는 무접촉(문제가 보이면 보고만).
- **DB 경로 격리**(실 `DB_PATH`를 쓰는 백업·복원·기동 훅의 테스트화) · 백업 POST·복원 스모크.
- **FB-40 ⓐⓑⓒⓔⓕ**(형제 레지스트리 TTL · 진단 ping 도구 집합 · `fullmatch` · 워커 사망 잡 잔류 · 렌더 중 ref 대입) — 행 미종결로 남긴다.
- **프론트 테스트 러너 도입**(vitest 등) · 프론트 단위 테스트 — V3-01 "하지 않는 것" · 신규 의존 0.
- **`ExploreDeleteNotice.tsx`의 우회 제거**(ref 타이머 · `memo`) — FB-51 수정 뒤에도 그대로 둔다. `icons.ts`·`ui/Button` 등 다른 `ui/**` 파일 무접촉.
- **CI·워크플로·`package.json` scripts·lint 설정** — 전부 stage-66.
- `editor2/**` · stage-54 캡처 지시서 · CLAUDE.md 무접촉.

## 5. DoD

**실행 검증**

1. 전체 테스트 실패 0 — 기존 **915건 회귀 0** + 신규(스모크 · 왕복 · 픽스처 사용분) 통과 · 같은 명령 2회 연속 결과 동일.
2. **격리**: 전체 실행 전후 실 `convert_tmp/` · `improve/` · `backups/` · `import/auto/` 파일 수 무변(V-2).
3. **공용 픽스처**: `migrated_db`가 Alembic head + FTS 트리거 3개 + WAL·FK PRAGMA를 갖고, 생성 과정에서 실 `study.db`에 닿지 않는다(안전 단언 존재 · 실 DB 파일 mtime 무변).
4. **스모크**: 코어 라우터 8개 통합 테스트가 `tests/test_core_api_smoke.py`에 있고, 세션 응답의 정답·해설 부재 단언과 엔드포인트별 쿼리 수 상한 단언을 포함한다.
5. **FB-42**: 왕복 테스트가 수정 전 실패 · 수정 후 통과 — 두 downgrade 뒤 트리거 3개 존재 + 색인 동기화 기능 확인 · upgrade 본문·리비전 그래프 diff 0.
6. **환경 독립**: `test_applied_exam.py` 2건이 PATH의 CLI 유무와 무관하게 통과(또는 "이미 독립" 실측 기록).
7. **FB-51**: 재렌더 뒤 아이콘 안쪽 노드 동일 · 빠른 클릭 유실 0 · 아이콘 표시 회귀 0(V-3).
8. `tsc` 0 · `npm run build` 성공(엔트리 청크 Δ 기록) · `invariant-scan` PASS · 신규 의존 0 · 운영 백엔드 코드 diff 0(마이그레이션 2파일 downgrade 제외).

**사용자 확인**

- 없음(사용자 대면 변경 0). 발행은 저장소 관례대로(회신 또는 위임) 별도 PR — 실사용 중 아이콘 버튼 이상이 보이면 FB 등재.

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.07.3(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정 · stage-66과의 발행 단위 합류 여부는 발행 시점 판정).
2. `VERSION`은 발행 시(release PR)에만 갱신 · tag 동일 · `CLAUDE.md` 머리 버전 줄도 발행 시에만.
3. `docs/01-plan/stage-index.md` 65행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **FB-42 · FB-51 행을 §2 → §4(종결)로 이동**(`종결(stage-65 · 날짜)`) · **FB-40 행은 §2 잔류**(요지에서 ⓓ를 완료로 표기 · 상태 미편성 유지) · **V3-P1 행은 §1 잔류**(상태를 `편성 = stage-66(V3-02)`로 — V3-01 완료 표기 · stage-66 완료 때 종결) · 기준일 줄 추기 · `scripts/backlog-scan.ps1` PASS 확인. 구현·검토에서 나온 범위 밖 발견(스모크가 드러낸 결함 · 다른 downgrade 문제 · 빠진 쓰기 경로)은 `/backlog`로 새 FB(이 문서에 구현 추가 금지).
5. 출처 추기 — 별지 `editor-v2.plan.md` §13 FB-42·FB-51 행 `← 완료(날짜): stage-65` · FB-40 행 `← ⓓ 완료(날짜): stage-65 — ⓐⓑⓒⓔⓕ 잔여(미편성)` · `v3.plan.md` V3-01 `← 완료`(D-2).
6. 설계 3분할 · 마스터 계획 = **무접촉**(사소 · 계약 변경 0 · 스키마 결과 무변).
7. 매뉴얼 = **갱신 불요**(사용자 대면 변경 0).
8. 다음 = `/stage-implement 66`(V3-02 CI — 이 stage 머지가 선행).

## 7. 완료 기록

- **커밋**: `da46da4` 편성(65·66) · `e3c0d26` fix(Icon — FB-51 + dist) · `cf2d735` test(백엔드 묶음) · 검토 반영 커밋 · 완료 절차 문서 커밋 · 브랜치 `stage-65-v3-test-foundation`.
- **테스트 수**: 기준선 915 → **919 passed**(스모크 2 + 왕복 1 + 픽스처 자가 점검 1 · 2회 연속 동일) · `invariant-scan` PASS(기준선 갱신 0) · `tsc` 0 · `npm run build` 성공 — 엔트리 청크 1,571.48 → 1,571.48 kB(표시 단위 무변 · 신규 의존 0 · R37).
- **B-0 실측**: 5개 상수의 `from … import` 재결속·기본 인자 포착 0 · 실 디렉터리 기존 파일을 읽는 테스트 0 · `before_cursor_execute` 기존 사용 0 · 스모크 대상 8라우터는 `get_db`로만 DB 접근 · 환경 의존 2건은 실제로 PATH를 탔다(`start_applied_exam_job` → `assert_engine_selectable` → `is_engine_available`).
- **격리 실측(FB-40ⓓ · V-2)**: 기준선 실행 1회에 `convert_tmp/` 88 → 95(+7 — 오염 재현) → 격리 적용 뒤 전체 실행 전후 **convert_tmp 95 · improve 2 · backups 61 · import/auto 5 무변** · 실 `study.db`(+`-wal`·`-shm`) mtime 무변(검토자 재확인 — 실행 중 프로젝트 트리 수정 파일 0).
- **픽스처**: `run_alembic`(ini 없는 `Config` · `database.DATABASE_URL` 임시 교체 + finally 원복 · 안전 단언 = 실 DB 아님 · 프로젝트 트리 밖 · 실제 사용 URL = 주입 URL) → 세션 범위 템플릿 → `migrated_db`(테스트마다 복사 · WAL + FK) → `db_session` → `client`(`get_db` 오버라이드 · startup 훅 미실행) · `query_counter` · `alembic_runner`. **`env.py` 무수정.**
- **`QUERY_BUDGET` 실측표**(여유 0 · 검토자 재실측 15/15 일치): documents 목록 10 · search `개념` 2 · search `SQL기초` 2 · dashboard 9 · stats/streak 6 · stats/weakness 1 · stats/accuracy-trend 1 · srs/today 4 · quiz/session 6 · attempts 10 · exam/session 5 · exam/history 1 · settings GET 1 · settings PUT 3 · backups GET 0. 문서 3건에 목록 10쿼리 · attempts 10 · dashboard 9 = V3-15 N+1 점검 후보(고치지 않음).
- **FB-42**: 수정 전 실패 `AssertionError: downgrade(s35) 뒤 FTS 트리거 소실: {documents_fts_au, documents_fts_ad, documents_fts_ai}` → 두 downgrade를 네이티브 `op.drop_column`으로 → 통과(head → `630a4c2531e8` → `70c7e667765f` → head · 단계마다 트리거 3개·컬럼 증감·FTS MATCH) · upgrade·`revision`·`down_revision` diff 0.
- **환경 독립(DoD 6)**: `test_applied_exam.py` 2건에 `llm_engine_service.is_engine_available` 스텁 — 검토자 대조: CLI 미설치를 흉내 낸 환경에서 브랜치 2 passed · main 2 failed.
- **FB-51 브라우저 실측**(Playwright · 격리 워크트리 + 사본 DB · 임시 포트 8765 — 종료·리스너 부재 확인): ⓐ 탐색 카드 ⋯ 아이콘의 안쪽 path에 표식 → 메뉴 열기·닫기(재렌더) 뒤 **표식 유지**(수정 전 = stage-64 실측에서 소실 확인) ⓑ 카드 ⋯ 빠른 클릭 10/10 · 삭제 알림 [닫기] 5/5 · 모바일 390 헤더 [메뉴] 열림 ⓒ 아이콘 239개 빈 svg 0 · 크기 16/20/22 표시 · 콘솔 오류 0 — 통과.
- **검토(Opus)**: **통과** — 치명 0 · 중요 0 · **경미 3 전건 반영**: ① 안전 단언 보강(프로젝트 트리 안 전부 거부 + Alembic이 실제 쓴 URL = 주입 URL 단언 · 동어반복 단언 제거) ② 정답·해설 부재 단언을 접두사(`answer*`·`explanation*`) + 시드 해설 원문 값 기반으로 ③ `migrated_db` 자가 점검 테스트(head · 트리거 3 · WAL · FK) + 404 `code == "NOT_FOUND"`. 등재 권고 1건 → **FB-52**(격리 autouse에 `SPLIT_DIR`·`SOURCES_IMAGES_DIR` 누락 — 현재 오염 0).
- **지시서 대비 편차**: 격리 루트 = `tmp_path_factory.mktemp("iso")`(기존 테스트의 `tmp_path` 나열과 섞이지 않게) · 묶음 F는 메인 대화가 직접 구현(1파일) · 기존 테스트 본문 수정 = §2 H의 2건뿐.
- **미실측(통과 아님)**: FB-51 ⓒ 중 3테마 색 · 크기 24 · `role="img"` 라벨 아이콘(화면 표본 0 — svg 속성 코드 무변 근거) · 스텁 전 코드가 축소 PATH에서 실패하는지의 메인 측 재현(검토자가 대체 확인).
- **문서**: CHANGELOG v2.07.3(발행 대기) · stage-index · backlog(FB-42·FB-51 종결 · FB-40ⓓ 완료 · V3-P1 = stage-66 잔여 · FB-52 등재) · 별지 §13 · `v3.plan.md` V3-01 `← 완료` · 설계 3분할·마스터 계획·매뉴얼 무접촉.
