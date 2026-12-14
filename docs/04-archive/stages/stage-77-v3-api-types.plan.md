# Stage 77 — V3-13 API 타입 생성: OpenAPI 스냅숏 · `schema.gen.ts` · `types.ts` 생성 타입 재수출 · CI 신선도 검사 (v2.0.x · 사소)

> 상태: **완료 · 발행(2026-12-14 · v2.10.2 · release PR — tag `v2.10.2`)** — 구현 PR #220 — 권고 분할(PR-A·B·C1~C4) 대신 한 PR(§7.1) · 편성 재판정 2건(§2 H 생성기 = 자체 변환 `gen-api.mjs` · 신규 의존 0 — `openapi-typescript` TS6 peer ERESOLVE / §2 C 응답 전용 필수화 — `-Output` 분리 전제 실측 불일치) · Opus 검토 2회(A+B 조건부 — 중요 1·경미 4 전부 반영 · C 통과 — 경미 3) · **G3 충족** · 드러난 드리프트 47건 처분 완료(§7.5) · 범위 밖 등재 FB-66·FB-67 · 사용자 확인 0 · 사후 확인 3건(§2 B·D·H — 발행 뒤) | 편성 2026-12-11 · 번호 77(stage-index 마지막 = 76) · 기준 = main(v2.09.5 발행 뒤) · 선행 = V3-02(충족 — stage-66) · 진행 중 stage 0(stage-54 캡처는 착수 전 보류 그대로 — 무접촉) · **사용자 확정 대기 0** — §2는 전부 위임 판정을 근거와 함께 확정(이견이 오면 해당 규약만 교체) · **사후 확인 3건**(§2 B 산출물 위치·정규화 · §2 D CI 배치 · §2 H 생성기 자체 구현(의존 0 — 2026-12-14 재판정) — stage-72·73 "권고안 확정(사후 확인)" 관례) · 사용자 확인 항목 0(화면 변화 0).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "다듬기·운영 정비"): 개발 도구·타입 정비. 새 기능 표면 0 · DDL 0 · 엔드포인트 0 · **요청·응답 바이트 0**(백엔드 앱 코드 diff 0 — §2 G) · settings 키 0 · 화면 0 · **신규 의존 0**(생성기 = 자체 스크립트 · `node:` 내장 모듈만 — 2026-12-14 재판정 · 편성 당시 "개발 의존 1(`openapi-typescript`)"은 TS6 peer 충돌로 기각 — §2 H). `v3.plan.md` V3-13 "(사소 · 계약 무변)"과 일치. → 산출 버전 = 규약 ② PP+1 = **v2.10.2 예정**(2026-12-14 정정 — 편성 시 "v2.09.6 예정"이었으나 stage-78이 v2.10.1로 먼저 발행 · 완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0(R40 감시 행에 실측 추기만 — §6).
> 생성 경위: `backlog.md` §1 **V3-P4**(정본 `v3.plan.md` §4 P4 **V3-13** — 게이트 **G3** · §6 감사 발견 "`api/types.ts` 수기 1,925줄") + **FB-49 개명 재론**(별지 `editor-v2.plan.md` §13 — "개명 = V3-13 재론" · 판정 = **하지 않음** — §2 J). 사용자 편성 확정 2026-12-11(범위 = V3-13 단독 · 편성만 — 구현은 새 세션). 같은 행의 V3-12(선행 V3-09 미충족)·V3-14(FB-34 흡수)는 이 stage가 아니다.
> 정본 포인터: 설계 색인 §3 `[S77]`(프론트 API 타입 = OpenAPI 생성물 — 이 문서 §2의 요약) · 설계 §3 에러 포맷·페이지네이션(생성물 밖 — §2 E) · `v3.plan.md` §2 G3 행(판정 방법) · CI 규약 = `.github/workflows/ci.yml` 머리 주석(stage-66 — 잡 id 불변 · paths 필터·조건부 skip 금지) · 라이선스 = 별지 D10 · R40(허용 = MPL·MIT·Apache-2.0·BSD · ISC 계열은 stage-31 전수 검사 전례로 허용) · R37(번들 기준선) · 불변 규칙 1(quiz/session 정답·해설 0 — 생성 타입으로도 단언)·5(생성 파일 색상 검사)·7·8(에러 포맷 §3)·9·10 · **서버 구동 0**(OpenAPI = 파이썬 import로 덤프).

## 1. 범위 (코드 실측 2026-12-11 — main · v2.09.5 발행 뒤)

| 대상 ID(등록부/출처) | 성격 | 요지 | 현행 코드 실측(Grep 근거) |
|---|---|---|---|
| **V3-13 ①**(backlog §1 V3-P4 · `v3.plan.md` V3-13 단계 ①) | 판정 + 규칙 테스트 | `response_model` 누락 라우트 보강 | 라우터 데코레이터 **140**(26파일 — `documents.py` 27 · `improve.py` 13 · `imports.py`·`llm.py` 10 …) + `main.py` 4(`:286` `/api/app-version` · `:305` `/manual` · `:327` `/images/…` · `:430` SPA — 전부 `include_in_schema=False`). `response_model` 없음 **11** = **204 9**(`documents.py:156` `delete_document` · `:185` `remove_link` · `:200` `remove_relation` · `:315` `delete_explanation_extra` · `llm.py:55` `remove_api_key` · `tag_rules.py:62` · `improve.py:58` `delete_case` · `study.py:21` `post_event` · `tags.py:43`) + **파일·CSV 직접 반환 2**(`stats.py:59-71` `export_stats` → `Response(text/csv)` · `imports.py:106-111` `download_preview_json` → `FileResponse`) → **JSON 본문 라우트 중 누락 0**(계획서 "129/134"는 작성 시점 값). 느슨한 모델: `settings.py:15`·`:20` `response_model=Dict[str, Any]` |
| **V3-13 ②**(같음 · 단계 ②) | 신설(개발 도구) | OpenAPI → `api/schema.gen.ts` 생성(`npm run gen:api`) | `backend/main.py:94` `FastAPI(title="Study Hub API", lifespan=_lifespan)`(openapi 비활성화 0 · lifespan은 import만으로 돌지 않음) · import 시점 부수 효과 = `_warn_if_frontend_stale()` 출력(`:422`) · `/assets` 마운트(`:424-428` — 스키마 밖) · `database.py:17` 엔진 생성(연결은 지연 — import만으로 DB 접속 0). 저장소에 OpenAPI 덤프·생성 스크립트 **0** · `frontend/package.json:6-15` scripts에 `gen:api` 없음 · devDependencies(`:43-60`)에 `openapi-typescript` 없음 · `typescript` `~6.0.2`(`:55` — 생성기 peer 범위 확인 필요 · §2 H → **착수 실측 2026-12-14: `openapi-typescript` peer `^5.x` = ERESOLVE → 자체 생성기로 재판정**) · 앱 OpenAPI 실측(재판정 시 import 덤프): `openapi` 3.1.0 · paths 123 · `components.schemas` 248 · 사용 키워드 = §2 C 지원 표 그대로(`allOf`·`oneOf`·`discriminator`·`prefixItems`·`-Input/-Output` 분리·3.0식 `nullable` **0**) · FastAPI `0.139.2`·pydantic `2.13.4` 고정(`backend/requirements.txt:17`·`:34`) |
| **V3-13 ③**(같음 · 단계 ③) | 교체(타입만) | `types.ts`를 생성 타입 별칭으로(documents → quiz/exam → import → improve 순) | `frontend/src/api/types.ts` **2,097줄** · `export type|interface` **273** · `import … from '…/types'` **120파일**(api 모듈 30 · 컴포넌트·페이지·스토어·유틸 90 — 이름·경로 유지 시 무접촉). 다른 api 모듈의 export 17(`categories.ts:31·46·62·78` `*Input` · `client.ts:4` `ApiErrorBody` · `:26` `Paginated<T>` · `convert.ts:28`·`:102` · `documents.ts:53·64·98·160`(`:64` `CreateDocumentResult` = 응답 모양) · `embeds.ts:13` `EmbedResolveItem`(응답 모양) · `import.ts:13` · `split.ts:21` · `study.ts:7` · `trash.ts:15`). api 밖 응답 타입: `editor2/api/documents.ts`(5)·`editor2/api/notes.ts`(6)·`editor2/blocknote/webEmbed/api.ts`(2) · 인라인 제네릭 `hooks/useAppUpdate.ts:70`·`pages/Settings.tsx:500`(`/api/app-version` — 스키마 밖 라우트). 컴파일 제약: `tsconfig.app.json:14` `verbatimModuleSyntax` · `:23` `erasableSyntaxOnly`(생성물에 enum 금지) · `:26` `include: ["src"]` |
| **V3-13 ④**(같음 · 단계 ④) | CI step 가산 | "생성 결과 = 커밋본" 검사 | `.github/workflows/ci.yml:21-41` `backend`(windows · python 3.12 · `:36-38` `python -m pytest -q`) · `:43-73` `frontend`(ubuntu · Node 24 · npm ci → typecheck → lint:ci → verify → `source-hash --check` → build) · 머리 주석 `:2-3`(잡 id = 필수 체크 이름 · paths 필터·skip 금지) |
| 드리프트 위험 지점(편성 실측 — §2 F) | 정합 | OpenAPI가 실제 응답 바이트보다 넓게 기술하는 곳 · 백엔드가 `Any`로 내보내는 곳 · 별칭 직렬화 | **직렬화 옵션 3**: `documents.py:86` `response_model_exclude={"__all__": {content_blocks, explanation_blocks, blocks_version}}`(문서 batch) · `srs.py:30` · `stats.py:27` `response_model_exclude_none=True`(필드 생략 — OpenAPI는 `X \| null`로 기술) · **`Any` 필드 9**: `schemas/document.py:184-185` · `import_runs.py:97`·`:133` · `improve.py:59`·`:132`·`:140` · `llm.py:116` · `note.py:30` + settings 2라우트 · **별칭**: `schemas/dashboard.py:29` `continue` · `title_cleanup.py:16`·`:24` `from`(기본 `by_alias` — OpenAPI도 별칭 이름) · 에러 봉투: `schemas/common.py:11-18`(`ErrorResponse` — 라우트에 미연결 · OpenAPI 422 = FastAPI 기본 `HTTPValidationError`로 실제와 다름) · `Page[T]` `:21-25` |
| **FB-49**(backlog §2 · 별지 §13 — "개명 = V3-13 재론") | 판정만 | fetch 계열 `exam_ref`(게시물 키) 개명 여부 | fetch `exam_ref`는 **API 요청·응답 필드**: `schemas/fetch.py:51`(회차 목록 응답) · `:76`(수집 시작 요청) · 프론트 `components/FetchImportWizard.tsx:181`(요청 조립) · `pages/import/ImportPage.tsx:284`([다시 시도] — `summary_json.fetch_request.exam_ref` 읽기) · `api/types.ts:1631`·`:1654` → 개명 = 계약 변경 → **하지 않음**(§2 J) |
| dist·번들(§2 I) | 영향 확인 | 타입만 바뀌어도 dist 재빌드가 필요한지 | `frontend/scripts/source-hash.mjs:23-34` 입력 = `src/**`·`public/**` + `package.json`·`package-lock.json`·설정 7 → `src/api/*.ts`·`package.json` 변경 = 해시 변경 → CI `dist 신선도`(`ci.yml:70-71`)가 재빌드·커밋을 요구 · `frontend/openapi.json`(§2 B 위치)은 입력 밖 · `.gitattributes:11-12`(골든 스냅숏 `-text` 전례 — stage-68) · invariant `hardcoded-color` Roots `frontend/src`(`scripts/invariant-scan.ps1:69-77` · 주석 제외) · oxlint `ignorePatterns: ["dist/**"]`(`.oxlintrc.json:4`) · `lint:ci` `--max-warnings 21` |

**DDL 0 · 엔드포인트 0 · 요청·응답 바이트 0 · settings 키 0 · 화면 0 · 신규 의존 0(2026-12-14 재판정 — §2 H).** 예상 diff: 백엔드 = 신설 `openapi_export.py`·`scripts/dump_openapi.py`·`tests/test_openapi_contract.py`(앱 코드 — `main.py`·`routers/`·`schemas/`·`services/`·`models.py`·`alembic/` — **0**) · 프론트 = 신설 `openapi.json`·`scripts/gen-api.mjs`·`scripts/s77-gen-api.mjs`(변환 테스트)·`src/api/schema.gen.ts`·`src/api/clientTypes.ts` + `src/api/types.ts`(재작성) + `package.json`(scripts 2줄만 — 의존 항목 무변) · `scripts/verify.mjs`(목록 1줄) · `package-lock.json` **무변** + tsc가 요구하는 사용처 최소 수정 + `dist/`(재빌드) · `.github/workflows/ci.yml`(step 1) · `.gitattributes`(2줄).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · 사용자 확정 대기 0)

### A. V3-13 ① — `response_model` 의무 규칙 · 보강 대상 = 0(위임 판정)

- **규칙**: `include_in_schema`인 `/api` 라우트 중 **JSON 본문을 내는 라우트는 `response_model`(데코레이터 또는 반환 주석 추론) 필수**. 예외 = ⓐ `status_code=204`(본문 없음) ⓑ 파일·CSV를 `Response`/`FileResponse`로 **직접 반환**하는 라우트(현행 2 — `export_stats` · `download_preview_json`) ⓒ `include_in_schema=False`(현행 4 — `main.py` · 스키마 밖이라 생성 대상 아님).
- **판정**: 편성 실측 누락 11 = ⓐ 9 + ⓑ 2 → **보강 대상 0** · 백엔드 앱 코드 수정 0(§2 G). 착수 시 재측정(§3 B-0)에서 JSON 라우트 누락이 새로 나오면(편성 뒤 추가분) 그 라우트에 `response_model`을 붙이되 **§2 G 응답 비교 테스트를 동반**하고 §7에 기록.
- **강제**: 규칙을 테스트로 고정(§3 T-1 ②) — 예외 ⓑ는 엔드포인트 함수 이름 허용 목록 2개로 명시(목록 밖 비-204 무모델 라우트 = 실패). 새 라우트가 모델 없이 JSON을 내면 CI `backend` 잡이 잡는다.
- `settings.py:15`·`:20`의 `Dict[str, Any]`는 "모델 있음"으로 친다(자유 키-값 저장소 — 구체화는 계약 정비 과제 · §4).

### B. OpenAPI 스냅숏 — 산출·위치·정규화·결정성(위임 판정 · 사후 확인)

- **산출 = 파이썬 import로 덤프**(서버 구동 0 · uvicorn 0 · 포트 0 · DB 연결 0): `from main import app` → `app.openapi()`. lifespan은 import로 돌지 않고 `database.engine`은 지연 연결이라 실 `study.db` 무접촉(§3 V-2로 확인).
- **모듈 배치**:
  - `backend/openapi_export.py`(신설 — `exceptions.py`·`database.py`와 같은 최상위 · 앱은 import하지 않음): `SNAPSHOT_PATH`(= 저장소 루트 `frontend/openapi.json`) · `canonical_openapi(app) -> str`(아래 정규화 — **`app.openapi()` 결과를 deep copy한 뒤** 가공 · 런타임 `/openapi.json` 캐시 오염 0).
  - `backend/scripts/dump_openapi.py`(신설 — 얇은 CLI): `sys.path.insert(0, <backend>)`(`scripts/recompute_embeds.py:16` 전례 — **임베디드 파이썬 `._pth` 제약에서도 동작**) → `canonical_openapi(app)`를 `SNAPSHOT_PATH`에 UTF-8·`newline="\n"`으로 기록 → 1줄 요약(경로 · 바이트 · paths 수) 출력. 실행: 로컬 `python-embed\python.exe backend\scripts\dump_openapi.py` · 그 밖 `python backend/scripts/dump_openapi.py`(백엔드 의존이 설치된 아무 파이썬 · cwd 무관).
- **커밋 산출물 위치 = `frontend/openapi.json`**. 근거: ① 생성기(Node)의 입력이라 `package.json` 옆이 자연스럽고 frontend 잡(파이썬 없음)이 그대로 읽는다 ② `source-hash.mjs` 입력(`src/**`·`public/**`·설정 9) **밖** — 스냅숏만 바뀌는 PR은 dist 재빌드 불요 ③ `src/` 밖이라 vite·tsc 무관. (대안 `backend/openapi.json` = 생성기가 `../backend`를 읽어 잡 경계를 넘음 · `src/api/openapi.json` = 해시 입력에 들어감 → 기각.)
- **정규화(결정성)**: ① 주석 키 **`description`·`summary` 제거** — 연산·스키마·파라미터 객체의 주석 키만 지우고 **`properties` 맵 안의 키(필드 이름)는 건드리지 않는다**(필드 이름이 `description`인 모델 보호) ② `json.dumps(spec, ensure_ascii=False, indent=2, sort_keys=True)` + 끝 개행 1 · LF · UTF-8(BOM 없음). `title`·`default`·`enum`·`required`·`$ref` 등은 그대로.
  - 주석 키 제거 근거: 라우터 함수 docstring·스키마 클래스 docstring·`Field(description=)`·`Query(description=)`이 OpenAPI `description`이 되고, 생성기는 이를 JSDoc 주석으로 옮긴다 — 이 저장소는 docstring에 stage 경위를 자주 추기하므로, 그대로 두면 **주석만 고친 백엔드 PR마다** 스냅숏 → `schema.gen.ts` → dist 재빌드가 연쇄된다. 계약(모양)과 무관한 변동을 사슬에서 뺀다. 타입 의미 손실 0(설명은 설계 문서가 정본).
- **줄바꿈 고정**: `.gitattributes`에 `frontend/openapi.json -text` · `frontend/src/api/schema.gen.ts -text`(stage-68 `backend/tests/prompt_snapshots/** -text` 전례 — windows `backend` 잡 체크아웃의 autocrlf가 바이트 비교를 깨지 않게). 비교 쪽도 CRLF→LF 정규화 후 비교(이중 안전).
- **분리 스키마 설정 = FastAPI 기본 그대로**(`separate_input_output_schemas=True` · `main.py` 무수정). ~~응답 별칭은 `-Output` 접미 스키마를 쓴다(기본값 있는 필드가 응답에서 필수로 정확히 기술됨)~~ → **편성 전제 실측 불일치(2026-12-14 PR-B 실측)**: 덤프의 `-Input`/`-Output` 분리 스키마 **0** — FastAPI 0.139.2 + pydantic 2.13 조합에서 응답(직렬화 모드) 스키마도 기본값 필드를 `required`에서 빼고 `default` 키도 원본 `app.openapi()`부터 싣지 않는다(예: `QuizQuestionOut.choices` `Optional[List[str]] = None` → `required` 밖 · `default` 없음). 응답에서 "항상 오는 필드"의 필수 기술은 스냅숏이 아니라 **생성기의 응답 전용 필수화 규칙**(§2 C)이 맡는다 — 백엔드 설정(`json_schema_serialization_defaults_required` 등)으로 맞추지 않는다(§4 백엔드 앱 코드 0).
- OS 중립: 스냅숏에 OS·호스트 의존 값이 실리면(예: 경로 기본값) **출처에서 정규화**하고 §7에 기록 — 편성 판독상 해당 0(호스트명은 미들웨어 모듈 값이라 스키마 밖).

### C. 생성 파이프라인 — 2단(파이썬 덤프 / Node 생성) · `npm run gen:api`(위임 판정)

- **2단으로 나눈다** — `gen:api`는 파이썬을 부르지 않는다. 근거: ① CI `frontend` 잡(ubuntu)에 파이썬·백엔드 의존이 없다 ② 로컬은 임베디드 파이썬(`python -m` 제약 · 경로 고정) — Node 스크립트가 파이썬 위치를 추측하면 OS별 분기가 생긴다 ③ 스냅숏이 사슬의 중간 커밋물이라 두 링크를 각자의 잡이 독립 검사할 수 있다(§2 D).
- `frontend/scripts/gen-api.mjs`(신설 · `source-hash.mjs`처럼 모드 인자): `--write`(기본) = `openapi.json` → `src/api/schema.gen.ts` 기록 · `--check` = 메모리에서 생성해 커밋본과 비교(LF 정규화) → exit **0 일치 / 1 불일치(재생성 필요 — 명령 안내 1줄) / 2 입력 없음 / 3 미지원 구성(생성 불가 — 두 모드 공통 · 메시지 = JSON 포인터 경로 + 키워드)**. 출력 머리에 2줄 배너 고정: "생성물 — 수기 수정 금지 · 갱신 = `python backend/scripts/dump_openapi.py` → `npm run gen:api`(설계 §3 `[S77]`)".
- **생성 방식 = 저장소 자체 변환(2026-12-14 재판정 — §2 H)**: `gen-api.mjs`가 순수 함수 `generateSchemaTs(spec) → string`을 export하고(테스트가 import — §3 F-2) CLI는 직접 실행일 때만 돈다(`process.argv[1]` 대조). `--write`·`--check`는 같은 함수로 같은 바이트를 낸다. import = `node:` 내장 모듈만(npm 의존 0). **입력 범위 = `components.schemas`(변환·화이트리스트 대상) + `paths`(도달 계산용 `$ref` 수집만 — 2026-12-14 추가 판정 · 아래 "응답 전용 필수화")** · **출력은 여전히 `components`만**(요청 본문 모델도 FastAPI가 `components.schemas`에 싣는다(multipart = `Body_*`) · 쿼리 묶음은 `clientTypes.ts` ①). `spec.openapi`가 `3.1.`로 시작하지 않으면 exit 3(3.0식 `nullable` 의미 차이 차단).
  - **출력 모양(§2 E 허용 형식이 그대로 쓰이게)**: `export interface components { schemas: { <Name>: <타입>; … }; }` **1개만** export(`paths`·`operations`·`$defs`·`webhooks` 미출력) → `types.ts`는 `components['schemas']['X']`로 색인. 런타임 export·`enum`·`declare`·`namespace` 0(`erasableSyntaxOnly`). 형식 = 들여쓰기 4칸 · 멤버 끝 `;` · LF · 끝 개행 1 · 스키마 이름·속성 이름은 **코드 유닛 순 정렬**(스냅숏 `sort_keys`와 같음 — 입력 순서에 기대지 않는 이중 안전) · `anyOf`·`enum` 원소는 입력 순서 유지 · 이름 = `^[A-Za-z_$][A-Za-z0-9_$]*$`면 그대로, 아니면 `JSON.stringify` 따옴표(예약어 `from`·`continue`도 TS 속성 이름으로 유효 — 그대로).
  - **지원 키워드 = 화이트리스트(앱 실측 집합 — §1 V3-13 ②)**:

    | 키워드 | 변환 |
    |---|---|
    | `$ref` | `#/components/schemas/<Name>`만 · 대상 존재 필수 → `components["schemas"]["<Name>"]` |
    | `type` | `string` → `string` · `integer`·`number` → `number` · `boolean` → `boolean` · `null` → `null` · `object`·`array` → 아래 · 배열 표기(`["string","null"]`) → 각 변환의 유니온 |
    | `enum` · `const` | 값의 리터럴 유니온 / 리터럴(`JSON.stringify` — 문자열·수·불리언·`null`) · 같은 층의 `type`보다 우선 |
    | `anyOf` | 원소 변환의 유니온(`A \| B` — 배열 원소 안에선 `(A \| B)[]`로 괄호) |
    | `properties` · `required` | `{ name: T; opt?: T; }` — `required`에 있으면 필수, 없으면 `?:` · **단 응답 전용 스키마는 모든 속성 필수(아래 규칙)** · `required`에 `properties` 밖 이름 = exit 3(응답 전용에도 적용) |
    | `additionalProperties` | `properties` 없을 때: 스키마 → `{ [key: string]: T; }` · `true`·`{}`·미기재 → `{ [key: string]: unknown; }` · `false` → `Record<string, never>` / `properties`와 함께: `false`·미기재 = 속성만 · `true`·`{}` = 속성 + `[key: string]: unknown;` · **비어 있지 않은 스키마 = exit 3**(인덱스 시그니처 호환 문제 — 실측 0) |
    | `items` | `T[]` · `type: array`에 `items` 없음 = `unknown[]` |
    | 주석·검증 키워드(무시) | `title` · `description` · `default` · `format` · `maxLength` · `minLength` · `minItems` · `maxItems`(튜플화 0) · `minimum` · `maximum` · `contentMediaType`(→ `string` 그대로) — 필수 여부는 **`required` 배열 + 응답 전용 규칙으로만** 판정(`default` 키 유무로 필수화하지 않음 — 응답 스키마에선 기본값 필드에도 `default`가 빠지는 실측 사례가 있어 신호로 못 쓴다 · §2 B) |
    | 형을 정하는 키워드가 없는 스키마 | `unknown`(백엔드 `Any` = `{}`·`{title}`) |

  - **미지원 = 실패(조용한 오역 차단)**: 위 표 밖 키워드(예: `allOf`·`oneOf`·`not`·`discriminator`·`prefixItems`·`patternProperties`·`if`/`then`/`else`·`nullable`·`$defs`·`readOnly`·`writeOnly`·`pattern`·`examples`)를 **한 번이라도** 만나면 exit 3 · 외부·비-schemas `$ref` = exit 3 · 같은 층에 형을 정하는 키워드가 충돌 = exit 3 — `$ref`·`anyOf`가 서로 또는 `type`·`properties`·`items`·`additionalProperties`·`enum`·`const`와 공존 · `enum`과 `const` 공존 · `properties`·`additionalProperties`가 `type: object` 아닌 층에 · `items`가 `type: array` 아닌 층에(주석 키워드 공존은 허용 · **`enum`/`const` + `type`은 정상** — pydantic `Literal`·`Enum`의 기본 출력 · 리터럴이 우선하고 값 형이 `type`과 어긋나면 exit 3). **`properties` 맵 안의 키는 필드 이름이지 키워드가 아니다**(§2 B 정규화와 같은 원칙 — 필드 이름 `description`·`items` 등을 키워드로 오판 금지). 백엔드가 새 구성을 쓰기 시작하면 = 그 PR에서 표 1행 + 변환 + `s77` 테스트 가산(§4 — 선제 지원 0).
  - **PR-B에서 실 스냅숏이 exit 3을 내면**(편성 실측의 빈틈): 그 구성의 TS 의미가 하나로 정해지면(예: 표에 없는 주석·검증 키워드 = 무시 쪽) 이 표에 1행 추가 + `s77` 테스트 + §7 기록으로 진행 · 의미가 둘 이상 갈리거나(합성 `allOf`·`oneOf` 등) 출력 형식을 바꿔야 하면 **구현 중단 → 메인 세션 보고**.
  - **응답 전용 필수화 규칙(2026-12-14 추가 판정 — PR-B 실측 뒤)**:
    - **근거(정본 = 실제 바이트)**: FastAPI는 `response_model`의 **모든 필드를 직렬화**한다(기본값 필드 포함 · 라우트 기본 `exclude_unset`·`exclude_defaults`·`exclude_none` 미사용). 직렬화 우회 = 파일·CSV 직접 반환 2라우트뿐(§2 A ⓑ — 스키마 밖) · 옵션 예외 = §2 F ⓕ 3곳(`documents.py:86` exclude · `srs.py:30`·`stats.py:27` exclude_none)뿐 · `Field(exclude=True)`·`model_serializer`·`field_serializer` 0(Grep 2026-12-14). 그런데 스냅숏은 기본값 필드를 `required` 밖으로 기술한다(§2 B 실측) → 응답에서 **항상 오는** 필드가 `?:`로 나와 PR-C에서 "ⓒ 생성이 더 넓음" 대량 발생(응답 전용 185 스키마 중 104개 · 선택 필드 360 — 2026-12-14 실측) · `??` 방어 대량 삽입은 런타임 코드 변동(dist/assets)·동작 무변 원칙을 흔든다.
    - **도달 계산**: `paths`의 각 path item에서 연산(`get`·`put`·`post`·`delete`·`patch`·`options`·`head`·`trace`)마다 — `responses`(모든 상태 코드 · 모든 content type) 아래의 `$ref` = **응답 루트** · `requestBody`·`parameters`(연산 수준 + path item 수준) 아래의 `$ref` = **요청 루트**. 루트에서 `components.schemas` 본문의 `$ref`를 따라 닫는다(`properties`·`items`·`anyOf`·`additionalProperties` 어디서든 — 중첩 A → B → C 전부). paths 쪽은 `$ref` 수집만(키워드 화이트리스트는 `components.schemas`에만 적용) · 단 paths 안 `$ref`가 `#/components/schemas/<존재하는 이름>`이 아니거나 연산의 위 3구역 밖(·path item의 `parameters` 밖)에서 나오면 exit 3(도달 판정 불가 — 조용한 누락 차단).
    - **분류·출력**: 응답 도달 ∧ 요청 미도달 = **응답 전용 → 그 스키마 본문의 모든 `properties` 멤버를 필수(`:`)로 출력**(값 타입은 그대로 — `X | null`의 `| null` 유지) · 요청 도달(요청 전용 + 양쪽 도달 — 실측 2: `CertSource`·`ExamCut`) · 어느 쪽에서도 미도달 = `required` 배열 그대로. 양쪽 도달 스키마의 응답 쪽 넓음은 §2 F ⓒ로 처리(2건 — 스키마 이중 출력 0).
    - **ⓕ 3곳**: 생성물은 필수로 나오고 `types.ts` overlay(§2 F ⓕ — batch 3필드 `Omit` · exclude_none 필드 "선택·`null` 제외")가 실제 바이트로 되돌린다 — §2 F 표가 예정한 방향 그대로(표 무변).
    - **전제 고정**: 위 근거가 깨지는 백엔드 변경(새 직렬화 옵션 라우트 · `Field(exclude=True)`·직렬화 훅 · 라우터의 `JSONResponse` 직접 반환)은 백엔드 테스트가 잡는다(§3 T-2) — 그때는 그 PR에서 ⓕ 허용 목록·overlay를 함께 늘린다.
    - 기각 대안: ⓐ `types.ts`에서 `Required<>` 별칭 = 얕아서 중첩 스키마의 선택 필드가 남고 별칭마다 반복 · ⓑ 백엔드 `json_schema_serialization_defaults_required`·`-Output` 분리 유도 = 백엔드 앱 코드 변경(§4 · §2 G 응답 바이트 증명 방식과 충돌) · ⓒ 그대로 두기 = 360필드 사용처 방어로 동작 무변 원칙 훼손.
- `package.json` scripts: `"gen:api": "node scripts/gen-api.mjs --write"` · `"gen:api:check": "node scripts/gen-api.mjs --check"`.
- **백엔드 스키마를 바꾸는 PR의 의무 절차**(설계 §3 `[S77]` 명기): 덤프 → `npm run gen:api` → `npm run typecheck`(오류 = 프론트 사용처 정합) → `src/` 변경이므로 `npm run build` + dist 커밋. 주석만 고친 PR은 스냅숏 무변(§2 B 정규화).

### D. CI 배치 — 링크별로 잡을 나눈다 · 잡 id 불변(위임 판정 · 사후 확인)

- **링크 1(백엔드 → `openapi.json`) = `backend` 잡의 pytest**(`tests/test_openapi_contract.py` — §3 T-1). `ci.yml` 수정 0. 로컬은 `scripts/run-tests.ps1`이 그대로 돈다.
- **링크 2(`openapi.json` → `schema.gen.ts`) = `frontend` 잡 step 1개 가산**: `npm ci` 바로 뒤 `- name: API 타입 신선도` / `run: npm run gen:api:check`(typecheck 앞 — 생성물이 낡으면 tsc 오류보다 먼저 원인을 말한다). 잡 id·이름·`runs-on`·트리거·concurrency 무변 · paths 필터·조건부 skip 0(stage-66 규약).
- G3 판정 문구 "`npm run gen:api` 결과와 커밋본 diff 0을 CI가 검사" = 링크 2 step(같은 생성 함수의 `--check` 모드)로 충족 · 링크 1은 스냅숏이 백엔드와 어긋난 채 링크 2를 통과하는 구멍을 막는다.
- 기각한 대안: frontend 잡에 파이썬 설치(setup-python + 백엔드 의존 설치로 잡 시간 증가 · 의존 이중 관리) · backend 잡에 Node 설치(windows 잡 시간 증가 · npm 캐시 이중) · 새 잡 신설(필수 체크 등록 = 사용자 조작 필요 — G4 전례).

### E. `types.ts` = 생성 타입의 재수출만 — 허용 형식·이관 규칙(위임 판정)

- **경로·export 이름 불변** — `api/types.ts`의 export 이름 273개를 유지(이름만 별칭으로 바뀜) → 가져오는 120파일 무접촉(tsc가 요구하는 사용처 수정만 — §2 F).
- **`types.ts`에 허용하는 형식(기계 검사 — §3 V-7)**:
  1. 생성 별칭: `export type X = components['schemas']['Y']`(+ 색인 접근 `['field']` · `[number]` · `NonNullable<…>`) — `paths`·`operations` 색인도 허용(요청 본문·쿼리) · 같은 파일 안 다른 별칭의 색인 접근(`export type Y = X['items'][number]`)도 이 형식으로 친다.
  2. 생성 타입 위의 유틸리티 파생: `Omit`·`Pick`·`Partial`·`Required`·`&` — **덧씌우기(overlay) 멤버는 §2 F ⓓⓔⓕ 3종만** · 줄마다 `// DRIFT-<n>` 주석(§7 표 번호와 1:1).
  3. 재수출: `export type { … } from './clientTypes'` · `export type { components } from './schema.gen'`(2026-12-14 재판정 — 생성물은 `components`만 export · §2 C. 1의 `paths`·`operations` 색인 허용은 해당 없음).
  - **금지**: `export interface` · 생성 타입을 바탕에 두지 않는 객체 리터럴 타입(`export type X = { … }`) · `enum`·`const`·`function`·`class` export · 필드를 **추가**하는 overlay(계약에 없는 필드 = §2 F ⓐ로 해소).
  - `import type`만 쓴다(`verbatimModuleSyntax`).
- **`api/clientTypes.ts`(신설) = 프론트 전용 타입의 집** — OpenAPI가 기술하지 않는 모양: ① 쿼리 파라미터 묶음·함수 인자 모양 ② UI 파생 유니온·라벨 키 ③ 백엔드 `Any`·`Dict[str, Any]`의 프론트 해석(settings 값 모양 · 잡 `detail`·`payload`·`result` · `content_blocks`) ④ 백엔드가 `str`로 내보내는 필드의 프론트 좁히기 유니온(§2 F ⓓ). `types.ts`는 이것을 재수출만 한다. 각 타입 머리 주석에 분류 ①~④ 1구.
- **`api/*.ts` 모듈 타입**: 응답 모양 2(`documents.ts:64` `CreateDocumentResult` · `embeds.ts:13` `EmbedResolveItem`)는 생성 별칭으로(대응 스키마가 없으면 사유를 §7에 기록하고 유지). 입력 묶음(`*Input`·`*Filters`·`*Options`·`StartConvertInput`·`SplitStartInput`) · `convert.ts:102` `JobUnavailable`(클라이언트 상태)은 클라이언트 인자 모양이라 **유지**.
- **생성물 밖으로 남기는 것(정본이 따로 있음)**: `client.ts` `ApiErrorBody`(설계 §3 에러 포맷이 정본 — OpenAPI의 FastAPI 기본 422 `HTTPValidationError`·`ValidationError` 스키마는 이 앱의 실제 응답과 **다르므로 프론트가 쓰지 않는다** · V-7에서 Grep 0) · `client.ts` `Paginated<T>`(설계 §3 페이지네이션 봉투 — 구조 제네릭 · 백엔드 `Page[T]`와 같은 모양).
- **교체 순서**(계획서 순서 + 나머지): C1 문서 계열(문서·분류·관계·태그·문서 스타일·일괄 작업·휴지통·배치 조회) → C2 학습 계열(퀴즈·모의고사·응용 모의고사·SRS·오답노트·학습 진도·대시보드·통계) → C3 반입 계열(반입·변환·분할·fetch·반입 건·답지·LLM 엔진·잡 진행) → C4 개선·나머지(improve·설정·테마·검색·태그 규칙·제안함·업로드·제목 정리·백업 등) + `types.ts` 최종 정리·G3 판정. 경계는 `types.ts`의 `// ---- … ----` 절 머리로 나눈다(줄 번호는 착수 시점 값 — 여기 고정하지 않는다).

### F. 드리프트 분류·처분 규칙 — 정본 = 백엔드 `response_model`(위임 판정)

- **정본 판정 근거**: 실제 응답 바이트는 FastAPI가 `response_model`로 직렬화해 만든다(모델 밖 필드는 걸러진다). 따라서 "타입이 어긋나면 백엔드가 맞다" — 단 직렬화 옵션(ⓕ)은 OpenAPI가 바이트보다 넓게 기술하므로 예외. **이 stage는 백엔드 스키마를 고쳐 드리프트를 맞추지 않는다**(§2 G — 응답 바이트 0).
- 교체 시 `tsc` 오류 = 드리프트 목록. 건마다 `DRIFT-<n>`(§7 표: 타입 · 필드 · 분류 · 처분 · 사용처 수정 파일) — **처분이 없는 건 0이 DoD**.

| 분류 | 내용 | 처분 |
|---|---|---|
| ⓐ 수기에만 있는 필드 | 응답에 오지 않는 필드(항상 `undefined`) | 사용처 0 = 별칭 교체로 자연 소멸 · 사용처 있음 = 그 필드가 "없음"일 때의 분기만 남긴다(런타임에 이미 그 분기만 탄다 → **동작 무변**). 분기 판단이 애매하면(쓰기 경로·캐시 직접 구성 등) **구현 중단 → 메인 세션 보고**(overlay로 필드를 덧붙여 덮는 것 금지) |
| ⓑ 생성에만 있는 필드 | 백엔드가 보내지만 프론트가 선언 안 한 필드 | 생성 타입 채택(추가만 — 사용처 수정 0) · 건수만 §7 |
| ⓒ null·선택 여부 차이 | 생성이 더 넓음(`\| null`·선택) / 더 좁음 | 생성 채택. 넓어진 쪽의 tsc 오류는 **최소 방어**(옵셔널 체이닝·`??` 기본값 — 값이 있을 때 동작 동일 · `as`·`!` 단언으로 덮기 금지) · 방어가 화면 문구·분기를 바꾸면 §7에 "잠복 결함 정리"로 명기 |
| ⓓ 프론트 좁히기 | 백엔드 `str` ↔ 프론트 문자열 유니온 | overlay 허용(`Omit<Gen,'kind'> & { kind: KindUnion }` — 유니온은 `clientTypes.ts`) · 백엔드 `Literal` 승격은 하지 않음(응답 검증 실패 = 500 위험 · 요청 쪽은 422 계약 변경) — §7 목록이 후속 후보 |
| ⓔ `Any`·`Dict` 해석 | 백엔드 `Any`(§1 실측 9필드 + settings 2라우트) | overlay 허용(해석 타입은 `clientTypes.ts` ③) · settings 응답 전체 해석은 `clientTypes.ts` |
| ⓕ 직렬화 옵션 보정 | OpenAPI가 바이트보다 넓음(§1 실측 3곳) | overlay 허용: `documents.py:86` batch = 3필드 `Omit` · `srs.py:30`·`stats.py:27` = `exclude_none` 대상 필드를 **선택(`?:`)·`null` 제외**로 — 현행 프론트가 `=== null`로 판정하는 곳이 있으면 ⓒ 방어와 같은 기준으로 정합 |
| ⓖ 형·이름 불일치 | 정수↔문자열 · 날짜 표기 · 필드 이름 | 생성 채택 + 사용처 최소 수정 · 이름 불일치(프론트가 다른 이름으로 읽음)는 ⓐ와 같은 규칙(런타임에 그 이름은 항상 없음) |

- **불변 규칙 1 교차 단언**: 생성 타입에서 `quiz/session`·`exam/session` 응답 스키마(및 그 `$ref` 하위)에 `correct_answer`·`explanation` 속성 **0**(§3 T-1 ③ — 백엔드 쪽 단언 · 수기 타입 주석 `types.ts:456`의 약속을 생성물로 승계).
- 드리프트가 **백엔드 결함**을 드러내면(예: 응답 모델이 실제 서비스 반환과 어긋나 필드가 늘 비어 있음) 이 stage에서 고치지 않고 §7 기록 + 완료 시 `/backlog` 등재 후보로 넘긴다.

### G. 응답 바이트 무변 증명(위임 판정)

- 증명 방식 = **백엔드 앱 코드 diff 0**: `git diff --stat <기준 main> -- backend/main.py backend/routers backend/schemas backend/services backend/models.py backend/database.py backend/exceptions.py backend/alembic` = 0(§3 V-3). 응답을 만드는 코드가 그대로면 응답 바이트도 그대로다. 신설 3파일(`openapi_export.py`·`scripts/dump_openapi.py`·`tests/test_openapi_contract.py`)은 앱이 import하지 않는다(V-3에서 `main.py`·`routers`·`services`의 `openapi_export` 참조 0 Grep).
- §2 A 재측정에서 보강 대상이 생기면(예외 경로) 그 라우트마다 **보강 전후 TestClient 응답 JSON 동일 단언 테스트**(대표 데이터 1건 이상 · 필드 집합·값)를 같은 PR에 넣는다 — `response_model` 필터링으로 필드가 빠지는 위험 차단.

### H. 생성기 = 저장소 자체 변환 스크립트 · 신규 의존 0(위임 판정 · 사후 확인 — 2026-12-14 재판정)

- **재판정 경위**: 편성 판정(2026-12-11)은 `openapi-typescript`(MIT) 개발 의존 1 + 버전 게이트 "peer가 `typescript ~6.0`을 허용하는 판이 없으면 우회 없이 중단 → 대안 선정은 R40 절차 재실행"이었다. 착수 실측(2026-12-14): latest 7.13.0(2026-02-11)·next 7.0.0-rc.1 모두 `peerDependencies = { typescript: "^5.x" }`(meta 없음) ↔ 저장소 6.0.3 → `npm install -D -E openapi-typescript@7.13.0 --dry-run` = **ERESOLVE** → 게이트 ② 발동 · 구현 중단 · 이 절을 재작성한다(R40 절차 재실행 결과 = 아래 선정).
- **선정 = 자체 변환 `frontend/scripts/gen-api.mjs`(§2 C — `node:` 내장만 · 신규 의존 0)**. 근거: ① **R40·D10 — 신규 의존 0**이라 peer 충돌·라이선스 전수·전이 의존 감시가 원천 소멸 ② **출력 형식을 저장소가 소유** — 외부 생성기 버전 갱신이 커밋본 바이트를 바꿔 CI를 깨는 위험 0(편성 판정의 "정확 고정" 근거 자체가 사라짐) ③ **입력이 한 앱의 FastAPI/pydantic 산출물로 고정**되고 실측 키워드가 좁다(§2 C 표 — `allOf`·`oneOf`·`discriminator`·`prefixItems` 0) → 화이트리스트 변환 + 미지원 즉시 실패(exit 3)로 정확성 경계가 명확 ④ 변환 결과의 사용처 정합은 `tsc`가 전수 검증(§2 F)하고 변환 규칙 자체는 `s77` 테스트(§3 F-2)가 고정. 비용 = 생성기 유지보수(백엔드가 새 구성을 쓸 때 표 1행 확장 — §4)·변환 테스트.
- **기각한 대안(실측 2026-12-14 · npm view)**:

  | 대안 | 기각 사유 |
  |---|---|
  | `openapi-typescript` 7.13.0 / 7.0.0-rc.1 | peer `typescript ^5.x` → ERESOLVE(위 경위) |
  | `--legacy-peer-deps` · `overrides`로 강제 설치 | 편성 게이트 ②가 금지 — peer 계약 위반 상태를 lock에 고정(생성기가 TS 컴파일러 API로 출력하므로 TS6에서의 동작 보증 없음) |
  | 생성기 TS6 지원 대기 | G3 무기한 정지 |
  | `typescript` 5로 강등 | 빌드 스택 역행 · 프론트 전체 typecheck 영향 — 타입 생성 도구 하나 때문에 컴파일러를 내리는 것은 비례 위반 |
  | 생성기 전용 하위 패키지(별도 `package.json` + TS 5) | lock 이중 · CI `npm ci` 2회 · `source-hash` 입력 판단 추가 — 의존 0 대안보다 무겁다 |
  | `@hey-api/openapi-ts` 0.99.0(MIT · peer `>=5.5.3 \|\| >=6.0.0` 통과) | 1.0 이전(출력 형식 변동 위험 — 커밋본 바이트 비교와 상충) · 직접 의존 10(`@hey-api/*` 5 + `commander`·`get-tsconfig` 등) · 기본이 SDK 런타임 코드 생성(타입만 = 플러그인 설정 필요) |
  | `swagger-typescript-api` 13.15.0(MIT) | 직접 의존 15+(biome wasm·`c12` 등 무거움) · 클라이언트 코드 생성 중심 |
  | `@openapi-codegen/typescript` 12.1.0 · `openapi-typescript-codegen` 0.32.0 | fetcher·런타임 클라이언트 생성 계열(handlebars 등) — 편성 판정의 "런타임 코드·번들 증가 = 기각"(§4) 그대로 |

- **의존 게이트(R40 실측 — §3 F-3)**: `package.json` `dependencies`·`devDependencies` diff **0**(scripts 2줄만) · `package-lock.json` diff **0** · `gen-api.mjs`·`s77-gen-api.mjs`의 `import`가 전부 `node:` 접두(Grep). 1건이라도 어긋나면 중단·보고. 라이선스 표 불요(새 lock 항목 0 — §7에 "0" 1줄).
- **생성기 변경 규율**: `gen-api.mjs` 변환 규칙을 바꾸는 PR = `npm run gen:api` 재생성 + `s77` 테스트 갱신 + (`src/` 변경이므로) `npm run build`·dist 커밋을 같은 PR에.
- 런타임 import 0(`schema.gen.ts`는 타입만이라 번들 0 B · §2 I) — 편성 판정과 같음.

### I. dist 신선도 · 번들(R37) · lint · 불변 검사(위임 판정)

- **dist**: `src/api/*.ts`·`package.json`(scripts 2줄 — 의존 항목은 무변 · §2 H) 변경 = 소스 해시 변경 → **프론트 파일을 바꾸는 PR마다 `npm run build` + `frontend/dist` 커밋**(stage-73 F-9 관례 · CI `dist 신선도`). `frontend/openapi.json`만 바뀌는 PR(PR-A)은 해시 입력 밖이라 재빌드 불요.
- **타입만 바뀐 PR의 기대값**: 타입은 지워지므로 `dist/assets/**` 바이트 **무변**(`.source-hash`만 갱신)이 정상. `assets`가 바뀌면 = 런타임 코드가 바뀐 것(§2 F ⓐⓒⓖ 사용처 수정) → §7에 사유·파일. R37: 엔트리 청크 Δ를 PR마다 기록(타입만 = 0 B 기대 · 기준선 = R37 행 현행값 대비).
- **lint**: `npm run lint:ci`(최대 경고 21) 경고 수 기준선 대비 무증가. 생성 파일에서 경고가 나면 `.oxlintrc.json` `ignorePatterns`에 `src/api/schema.gen.ts` 1개 추가(생성물 — 수기 수정 금지) · 다른 파일 추가 금지.
- **불변 검사**: `invariant-scan.ps1` `hardcoded-color`가 `frontend/src`를 훑는다 — 생성 파일에서 신규 위반이 나오면 **기준선 갱신(`-UpdateBaseline`) 금지** · 원인(스키마 `default`의 색 문자열 등)을 §7에 보고하고 메인 세션 판정.

### J. FB-49 개명 재론 = 하지 않음(위임 판정 — 별지 §13 FB-49 · backlog FB-49 비고에 추기)

- 판정 근거: ① fetch 계열 `exam_ref`는 **API 요청·응답 필드**다(`schemas/fetch.py:51` 회차 목록 응답 · `:76` 수집 시작 요청 · 프론트 `FetchImportWizard.tsx:181` 요청 조립) — 개명은 요청·응답 바이트를 바꾸는 **계약 변경**(설계 §4.13 개정 · 버전 판정 핵심 쪽)이라 "계약 무변" V3-13과 양립하지 않는다 ② 저장된 `import_runs.summary_json.fetch_request.exam_ref`를 [다시 시도]가 읽는다(`ImportPage.tsx:284`) — 옛 키 호환 읽기 + 어댑터 인터페이스(`fetchers/base.py`) 동반 변경 ③ 값이 섞이는 경로 0 · 주석 완료(stage-71)로 혼동 위험은 이미 낮다.
- 재론 조건(갱신): **fetch 계약을 개정하는 stage가 생길 때 동승**(실수요 시). G3 이후에는 개명이 생성 타입을 통해 프론트 사용처를 `tsc`로 전수 드러내므로 그때 비용이 낮아진다. FB-49 행은 미종결 유지.

### K. 검증 원칙

- 서버 구동 0(uvicorn·vite·임시 포트 포함 0 — OpenAPI는 import 덤프 · 응답 검증은 TestClient) · LLM 0 · 네트워크 0(npm 설치 제외) · 실 `study.db`·`sources/`·`convert_tmp/` 무접촉.
- `scripts/run-tests.ps1`은 `backend/`로 Push-Location — `-Path`는 `tests/…` 형식(stage-73 §7.3 교훈).
- 기지 환경 의존: `claude` CLI가 PATH에 없으면 `applied_exam` 테스트 일부가 실패할 수 있다(stage-75·76 §2 H) — `-Full`은 변경 전 기준선과 같은 실패 집합이면 통과로 판정하고 §7에 기록.
- 새 테스트는 저장소 관례대로 가산(불변 규칙 7은 sm2만 필수 — 나머지는 회귀 방지용).

## 3. 체크리스트

**PR 분할 권고**(각각 독립 머지 · 순서 고정 · 구현 PR마다 `stage-reviewer` 검토): **PR-A** 백엔드 스냅숏 + 규칙 테스트(B·T · 프론트 `src/` 무접촉 → dist 불요) → **PR-B** 생성 파이프라인 + CI step(F-1~F-8) → **PR-C1~C4** `types.ts` 교체 영역별(F-9~F-13 — C4에서 G3 판정). C1~C4는 변경량이 작으면 합쳐도 된다(합치면 §7에 명기) — 단 **PR-C 하나에 2개 영역 이상을 합칠 때도 DRIFT 표는 영역별로**.

### 묶음 B — 백엔드(backend-dev · PR-A)

- [x] B-0 착수 재측정: 라우트 수·`response_model` 없는 라우트 목록(§1 대비 변동 시 §2 A 규칙으로 재분류 → §7) · 직렬화 옵션(`response_model_exclude`·`exclude_none`)·`Any` 필드 지점 재Grep(→ 누락 12 — `get_tree` 1 추가 · §7.3)
- [x] B-1 `backend/openapi_export.py` 신설 — `SNAPSHOT_PATH` · `canonical_openapi(app)`(deep copy → `description`·`summary` 주석 키 제거(`properties` 맵 안 제외) → `json.dumps(ensure_ascii=False, indent=2, sort_keys=True)` + `"\n"`) · 모듈 docstring 1단락(`[S77]` · 정규화 근거 1줄 · "앱은 import하지 않음")
- [x] B-2 `backend/scripts/dump_openapi.py` 신설 — `sys.path` 자기 보정(`recompute_embeds.py:16` 전례) · `from main import app` · UTF-8·`newline="\n"` 기록 · 1줄 요약 출력 · docstring에 실행 명령 2종(임베디드·일반)
- [x] B-3 `frontend/openapi.json` 최초 덤프·커밋
- [x] B-4 `.gitattributes`에 2줄(`frontend/openapi.json -text` · `frontend/src/api/schema.gen.ts -text`) + 주석 1줄(§2 B)

### 묶음 T — 테스트(backend-dev · PR-A)

- [x] T-1 (구현 편차 2 — §7.3: ② 허용 목록 = 함수 이름 2개 → `(method, path)` 3쌍(파일·CSV 2 + `responses=` 문서화 `get_tree` 1) · ③ 금지 속성 = `correct_answer` → 런타임 스모크와 같은 `{answer, explanation, explanation_extra}` + 접두 `answer`·`explanation`(검토 중요-1)) `backend/tests/test_openapi_contract.py` 신설: ① `test_s77_openapi_snapshot_is_current` — `canonical_openapi(app)` == `SNAPSHOT_PATH` 내용(CRLF→LF 정규화) · 실패 메시지에 재생성 명령 2단(덤프 → `npm run gen:api`) ② `test_s77_json_routes_declare_response_model` — `app.routes`의 `APIRoute` 중 `include_in_schema`: `response_model is None`이면 `status_code == 204` 또는 엔드포인트 이름 ∈ `{"export_stats", "download_preview_json"}` · 허용 목록 2개가 실제로 존재(목록 낡음 방지) ③ `test_s77_session_schemas_have_no_answer_fields` — 스냅숏에서 `GET`/`POST /api/quiz/session`·`/api/exam/session`(실제 경로는 B-0에서 확인) 200 응답 스키마를 `$ref`로 따라가 속성 이름에 `correct_answer`·`explanation` 0(불변 규칙 1) ④ `test_s77_snapshot_has_no_doc_keys` — 스냅숏에 주석 키 `description`·`summary` 0(`properties` 맵의 필드 이름은 제외) · `canonical_openapi` 호출 뒤 `app.openapi()` 원본에는 `description`이 남아 있음(deep copy 확인)
- [x] T-2 (2026-12-14 추가 판정 — 응답 전용 필수화 규칙의 전제 고정 · F-1b와 같은 PR · 테스트 파일만 — 앱 코드 0) `backend/tests/test_openapi_contract.py`에 `test_s77_response_fields_always_serialized` 추가: ① `app.routes`의 `APIRoute`(`include_in_schema`) 중 `response_model_include`·`response_model_exclude`가 비어 있지 않거나 `response_model_exclude_unset`·`response_model_exclude_defaults`·`response_model_exclude_none`이 참인 라우트의 엔드포인트 이름 집합 == 허용 목록 3(`documents.py:86`·`srs.py:30`·`stats.py:27`의 함수 이름 — 구현 시 확인) · 허용 목록 3개 실재 ② `backend/schemas/**/*.py` 원문에 `exclude=True`·`model_serializer`·`field_serializer`·`exclude_if` 0(주석 줄 제외) ③ `backend/routers/**/*.py` 원문에 `JSONResponse` 0(에러 핸들러는 `main.py` — 범위 밖) · 실패 메시지 = "응답 전용 필수화 전제(§2 C) 변경 — 허용 목록·`types.ts` ⓕ overlay를 같은 PR에서 갱신"

### 묶음 F — 프론트(frontend-dev · PR-B → PR-C1~C4)

**PR-B — 생성 파이프라인 + CI**

*(2026-12-14 재판정 — F-1~F-3 교체: 외부 생성기 설치 → 자체 변환 · 원 F-1 버전·라이선스 게이트 / F-2 `openapi-typescript` 정확 고정 설치는 폐기)*

- [x] F-1 `frontend/scripts/gen-api.mjs` 신설(§2 C) — 순수 함수 `export function generateSchemaTs(spec)`(입력 = 파싱된 `openapi.json` 객체 · 출력 = `schema.gen.ts` 전체 문자열 · 미지원 구성 = JSON 포인터 경로·키워드를 담은 `Error` throw) + 직접 실행 시에만 도는 CLI(`--write` 기본 · `--check` · exit 0 일치 / 1 불일치 / 2 입력 없음 / 3 미지원 구성) · 변환 = §2 C 지원 키워드 표 그대로(화이트리스트 밖 = 실패 · `properties` 맵 키는 키워드 검사 대상 아님 · `openapi` 3.1.x 아니면 실패) · 출력 = `export interface components { schemas: {…} }` 1개 · 배너 2줄 · 4칸 들여쓰기 · 이름 코드 유닛 순 정렬 · LF · 끝 개행 1 · `import`는 `node:` 내장만 · 머리 주석에 사슬·명령·"지원 표 정본 = 지시서 §2 C"
- [x] F-2 `frontend/scripts/s77-gen-api.mjs` 신설(`node:assert/strict` · 인라인 픽스처 · 의존 0) + `scripts/verify.mjs` `SCRIPTS`에 `'s77-gen-api'` 1줄(머리 주석 개수 갱신 — CI `verify` step이 그대로 돌림 · `ci.yml` 추가 수정 0): ① **지원 변환** — §2 C 표 각 행마다 최소 1건 기대 문자열 단언(`$ref` · `type` 7종 + 배열 표기 · `enum`·`const` 리터럴(따옴표·이스케이프 포함 · `type`과 공존한 pydantic 기본형 포함) · `anyOf` + `null` 유니온 · 배열 안 유니온 괄호 · `required` 유무 → `:`/`?:` · `additionalProperties` 5경우(스키마 · `true` · `{}`/미기재 · `false` · 속성과 `true` 동반) · `items` 없음 → `unknown[]` · 주석 키워드 무시 · 형 키워드 없는 스키마 → `unknown` · 식별자 아닌 이름 따옴표) ② **미지원 = 실패** — `allOf` · `oneOf` · `prefixItems` · `discriminator` · `nullable` 각각 1건이 throw하고 메시지에 JSON 포인터 경로가 담김 · 외부 `$ref`·없는 스키마 `$ref` · `properties`에 없는 `required` 이름 · 같은 층 형 키워드 충돌(`$ref` + `type` · `enum` + `const` 등) · `enum` 값 형 ≠ `type` · `properties` + 비어 있지 않은 `additionalProperties` 스키마 · `openapi: "3.0.3"` 입력 = throw ③ **오판 방지** — 필드 이름이 `allOf`·`description`·`items`인 `properties`는 실패 없이 속성으로 출력 ④ **결정성** — 키 순서를 뒤섞은 같은 스펙 2개 → 출력 바이트 동일 ⑤ **실 스냅숏** — `frontend/openapi.json`·`src/api/schema.gen.ts`가 둘 다 있으면 `generateSchemaTs` throw 0 + 결과 = 커밋된 `src/api/schema.gen.ts`(LF 정규화)
- [x] F-1b (2026-12-14 추가 판정) `gen-api.mjs`에 **응답 전용 필수화**(§2 C 같은 이름 절) — `paths` 순회로 응답 루트(`responses` 아래 `$ref` · 모든 상태 코드·content type)·요청 루트(`requestBody`·연산 `parameters`·path item `parameters` 아래 `$ref`) 수집 → `components.schemas` 본문의 `$ref`를 따라 각각 닫힘 계산 → 응답 도달 ∧ 요청 미도달 스키마는 본문의 모든 `properties` 멤버를 `:`로 출력(값 타입 그대로 · `\| null` 유지) · 그 밖(요청 도달 · 미도달)은 `required` 그대로 · paths는 `$ref` 수집만(화이트리스트 검사는 `components.schemas`에만) · paths 안 `$ref`가 `#/components/schemas/<존재 이름>`이 아니거나 연산의 `responses`·`requestBody`·`parameters`(+ path item `parameters`) 밖에서 나오면 exit 3 · 머리 주석에 규칙 1줄("응답 전용 = 전 속성 필수 — FastAPI가 `response_model` 전 필드를 직렬화 · 예외 ⓕ는 `types.ts` overlay") → `npm run gen:api` 재생성 · `npm run build` + dist 커밋(F-8 재실행 — `dist/assets` 무변 기대) · §7에 응답 전용·요청 도달·양쪽 도달·미도달 스키마 수와 필수화된 속성 수(메인 실측 2026-12-14 기대 = 응답 전용 185 · 요청 도달 61(양쪽 2 포함) · 양쪽 2 · 미도달 = 248 − 246 · 필수화 속성 360(104 스키마) — 편차는 사유 기록)
- [x] F-2b (2026-12-14 추가 판정) `s77-gen-api.mjs`에 ⑥ **응답 전용 필수화** 픽스처 추가: ⓐ 응답에서만 `$ref`되는 스키마의 `required` 밖 속성 → `:` 출력(`X \| null`은 `\| null` 유지) ⓑ `requestBody`에서만 도달 → `required` 그대로(`?:` 유지) ⓒ 연산 `parameters`(쿼리 enum 등)에서만 도달 → `required` 그대로 ⓓ 응답·요청 양쪽 도달 → `required` 그대로 ⓔ 응답 A → `properties` 안 `$ref` B → `items` 안 `$ref` C 중첩 = B·C도 응답 전용으로 필수화 ⓕ 요청 X → `$ref` B이고 응답 A → `$ref` B = B는 양쪽 도달(`required` 그대로) ⓖ 어디서도 미도달 → `required` 그대로 ⓗ 200 외 상태 코드(예: 201·422) 응답도 응답 루트 ⓘ 실패: paths 안 외부 `$ref`·없는 이름 `$ref`·`callbacks` 등 3구역 밖 `$ref` = throw · paths 안의 화이트리스트 밖 키워드(예: `examples`)는 실패 아님(수집만)
- [x] F-3 의존 게이트(§2 H — R40 실측): PR-B diff에서 `package.json` `dependencies`·`devDependencies` 무변 · `package-lock.json` 무변 · `gen-api.mjs`·`s77-gen-api.mjs`의 `import … from` 전부 `node:` 접두(Grep) — 1건이라도 어긋나면 중단·보고 · §7에 "새 lock 항목 0" 1줄
- [x] F-4 `package.json` scripts `gen:api` · `gen:api:check`
- [x] F-5 `npm run gen:api` → `src/api/schema.gen.ts` 커밋(타입만 — `export (interface|type)`만 · `enum`·런타임 export 0 · Grep 확인)
- [x] F-6 `.github/workflows/ci.yml` `frontend` 잡: `npm ci` 뒤 `- name: API 타입 신선도` / `run: npm run gen:api:check`(§2 D — 다른 줄 무변)
- [x] F-7 `npm run lint:ci` 경고 수 확인 — 생성 파일 경고 시 `.oxlintrc.json` `ignorePatterns`에 그 1파일만(§2 I)
- [x] F-8 `npm run build` → `frontend/dist`(해시 파일 포함) 커밋 · `dist/assets` 무변 확인(이 PR은 런타임 코드 0)

**PR-C1~C4 — `types.ts` 교체**

- [x] F-9 `src/api/clientTypes.ts` 신설(§2 E — 분류 ①~④ 머리 주석) · `types.ts` 머리에 `import type { components } from './schema.gen'` + 규약 주석 3줄(재수출만 · 허용 형식 · DRIFT 번호 = 지시서 §7)
- [x] F-10 C1 문서 계열 교체(§2 E 순서) → `npm run typecheck` 오류 = DRIFT 목록 → §2 F 처분 → §7 표
- [x] F-11 C2 학습 계열 · C3 반입 계열 · C4 개선·나머지 — F-10과 같은 절차(영역별 DRIFT 표)
- [x] F-12 `api/*.ts` 응답 모양 2건(`CreateDocumentResult` · `EmbedResolveItem`) 별칭화 또는 유지 사유 기록(§2 E)
- [x] F-13 C4 끝: `types.ts`에서 수기 정의 전부 제거 확인(V-7) · 남은 프론트 전용 타입은 `clientTypes.ts`에만
- [x] F-14 (PR-C 1개로 합침 — §7.1 · PR-B 0 B · PR-C +116 B 사유 §7.5) 각 PR-C마다 `npm run build` + dist 커밋 · `dist/assets` 변경 시 사유(§2 I) · 엔트리 청크 Δ 기록

### 묶음 V — 검증

- [x] V-1 기준선(변경 전 main): `run-tests.ps1 -Full` 통과·실패 수 · `npm run typecheck` 0 · `lint:ci` 경고 수 · `verify` · `build` 엔트리 청크 바이트(R37) · `invariant-scan.ps1` PASS
- [x] V-2 덤프 결정성·무접촉: 덤프 2회 연속 → 바이트 동일 · 실 `study.db`(+`-wal`·`-shm`) 크기·수정 시각 무변 · 저장소 루트 새 디렉터리 0 · 출력 = `frontend/openapi.json` 1파일
- [x] V-3 응답 바이트 무변 증명(§2 G): 백엔드 앱 코드 경로 diff 0 · `backend/main.py`·`routers`·`services`에서 `openapi_export` 참조 Grep 0
- [x] V-4 음성 확인(로컬 · 되돌림 필수): ⓐ 임시로 응답 스키마 1필드 추가 → T-1 ① 실패 + 재생성 명령 출력 확인 → 되돌림 ⓑ 임시로 `openapi.json`의 형 1곳 변경(2026-12-14 정정 — 종전 "1바이트 변경": 주석 키워드 `title`만 바꾸면 생성물 무변이라 exit 0 · 그 경우는 링크 1 T-1 ①이 잡음 · §7.6) → `gen:api:check` exit 1 → 되돌림 ⓒ 라우터 docstring 1줄 임시 수정 → 덤프 결과 무변(§2 B 정규화) → 되돌림 · 셋 다 §7에 결과만
- [x] V-5 생성 결정성: `npm run gen:api` 2회 → `git status` 무변 · `gen:api:check` exit 0
- [x] V-6 PR마다 `npm run typecheck` · `lint:ci`(경고 ≤ 기준선) · `verify` · `node scripts/source-hash.mjs --check`(빌드 커밋 뒤) · `build` 통과
- [x] V-7 **G3 기계 검사**(C4 끝): `types.ts`에서 Grep 0 — `^export interface` · `^export type \w+(<[^>]*>)? = \{` · `^export (const|function|enum|class) ` · `HTTPValidationError|ValidationError`(`src` 전체 — `schema.gen.ts`만 제외) · 모든 `export type X =` 줄이 `components[`·`paths[`·`operations[`·`Omit<`·`Pick<`·`Partial<`·`Required<`·`NonNullable<` 또는 `types.ts` 안 다른 별칭 이름의 색인 접근(`Y['field']`)으로 시작하거나 `export type {` 재수출 · overlay 줄 수 = §7 DRIFT 표의 ⓓⓔⓕ 건수 · 필드 추가 overlay 0
- [x] V-8 `run-tests.ps1 -Full` 통과(V-1 대비 새 실패 0 · 증가 = 신규 테스트 수) · `invariant-scan.ps1` **PASS**(생성 파일 신규 위반 0 — §2 I)
- [x] V-9 (한 PR이라 묶음별 2회 — A+B · C · §7.7) `stage-reviewer`(Opus) — 구현 PR마다: 특히 ① 정규화가 `properties` 안 필드 이름을 지우지 않는지 · deep copy ② 규칙 테스트 허용 목록이 좁은지 ③ CI step 위치·잡 무변 ④ 의존 diff 0(§2 H) · 생성기 화이트리스트가 §2 C 표와 1:1인지(표 밖 키워드를 조용히 무시하는 분기 0 · `properties` 맵 키 오판 0) ⑤ DRIFT 처분이 §2 F 표를 벗어나지 않는지(특히 ⓐ의 "분기만 남기기"가 동작 무변인지 · `as`·`!` 단언 0) ⑥ `dist/assets` 변경 사유 ⑦ 응답 전용 필수화의 도달 계산이 중첩 `$ref`·path item `parameters`·비-200 응답을 빠짐없이 닫는지 · 양쪽 도달을 응답 전용으로 오분류 0 · T-2 허용 목록 3개가 좁은지

### 묶음 D — 문서

- [x] D-1 설계 색인 §3 `[S77]` 1항 + 머리말 Design v2.00(**편성 시 완료 2026-12-11** — v1.97 줄 archive 이동)
- [x] D-2 (Design v2.03 · v2.00 줄 archive 이동) 설계 `[S77]`의 "착수 전" → "구현 실측 확정(날짜)" + 편차 기록 + 머리말 다음 판번(완료 시 — 편차 0이어도 판번 올림 · 머리말 회전 의무)
- [x] D-3 §7 완료 기록 — DRIFT 표(영역별) · 의존 게이트 결과(새 lock 항목 0) · 생성기 지원 키워드 집합(§2 C 표 대비 편차) · 음성 확인 결과 · 엔트리 청크 Δ · 백엔드 결함 의심(있으면) · 체크박스 `[x]` 갱신(불변 규칙 10)

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **백엔드 앱 코드 수정**(`main.py`·`routers/`·`schemas/`·`services/`·`models.py`·Alembic) — `response_model` 보강 대상 0(§2 A) · 드리프트를 백엔드 쪽으로 맞추기(`str` → `Literal` 승격 · `Optional` 조이기 · `Any` 구체화 · settings 응답 모델화) 0 — §7 목록이 후속 후보(완료 시 `/backlog` 판단).
- **FB-49 개명**(§2 J — 하지 않음 · 재론 조건 갱신만).
- OpenAPI 문서 교정: FastAPI 기본 422 `HTTPValidationError` → 실제 에러 봉투(`responses=` 전역 오버라이드) · 연산 요약·태그 정리 · `operationId` 맞춤 생성 — 생성물에서 쓰지 않는 것으로 갈음(§2 E).
- `include_in_schema=False` 4라우트 공개 전환 · `/api/app-version` 인라인 제네릭(`useAppUpdate.ts:70`·`Settings.tsx:500`).
- `editor2/api/**`(`documents.ts`·`notes.ts`)·`editor2/blocknote/webEmbed/api.ts`의 응답 타입 — **V3-14 "`editor2/api` → `api/`" 이관 때 동승**.
- `api/*.ts` 입력 묶음 타입 · `client.ts` `Paginated<T>`·`ApiErrorBody`(§2 E — 정본이 설계 §3).
- 외부 OpenAPI 생성기 의존 도입(`openapi-typescript` 등 — §2 H 재판정) · 생성기의 `paths`·`operations` 출력 · 실측에 없는 키워드(`allOf`·`oneOf` 등)의 선제 지원(백엔드가 쓰기 시작하는 PR에서 §2 C 표 1행 + 테스트로 확장).
- 런타임 응답 검증(zod 등) · 타입 기반 fetch 클라이언트(`openapi-fetch`) · 호출부 URL·메서드 타입화 · `api/*.ts` 함수 시그니처 재설계.
- `/docs`·`/openapi.json` 런타임 노출 변경(FastAPI 기본 유지 — 홈 네트워크 전용 R12).
- 타입 교체가 요구하지 않는 사용처 리팩토링 · 이름 바꾸기 · 파일 이동(가져오는 120파일 경로 무변).
- dist 추적 정책(D-V2 — V3-18) · V3-12(초기 로드 분할) · V3-14(정리·퇴역 · FB-34).
- 파이썬 쪽 신규 의존 0 · `requirements*.txt` 무변.
- 범위 밖 발견은 이 문서에 구현을 추가하지 않고 `/backlog`로 새 FB 등재.

## 5. DoD

**실행 검증**

1. **링크 1**: `frontend/openapi.json` = `canonical_openapi(app)`(T-1 ①) · 덤프 결정성·실 DB 무접촉(V-2) · 주석 키 0(T-1 ④) · 음성 ⓐⓒ(V-4).
2. **`response_model` 규칙**: T-1 ② 통과 · 보강 대상 0 판정(또는 재측정 신규분 + 응답 비교 테스트) §7 기록.
3. **링크 2**: `schema.gen.ts` = `npm run gen:api` 결과 · `gen:api:check` exit 0(V-5) · 음성 ⓑ(V-4) · CI `frontend` 잡 "API 타입 신선도" step 통과 · **응답 전용 필수화**(§2 C — F-1b·F-2b ⑥ 통과 · 전제 고정 T-2 통과 · §7에 분류별 스키마 수·필수화 속성 수).
4. **G3 — `types.ts` 재수출만**: V-7 Grep 전부 0 · DRIFT 표 처분 누락 0 · 필드 추가 overlay 0 · 불변 규칙 1 단언(T-1 ③).
5. **계약 무변**: 백엔드 앱 코드 diff 0(V-3) → 요청·응답 바이트 무변 · DDL 0.
6. typecheck 0 · `lint:ci` 경고 ≤ 기준선 · `verify` · `build` · dist 신선도 · 엔트리 청크 Δ 기록(타입만 PR = 0 B 기대 · 아니면 사유).
7. 의존 0(§2 H — 2026-12-14 재판정): `package.json` 의존 항목·`package-lock.json` diff 0 · 생성기·테스트 import = `node:` 내장만(F-3) · 변환 테스트 `s77-gen-api` 통과(지원 변환·미지원 실패·오판 방지·결정성·실 스냅숏 — F-2 · `verify`에 포함).
8. `run-tests.ps1 -Full` 통과(V-8) · `invariant-scan.ps1` PASS · CI 2잡(`backend`·`frontend`) green(잡 id 무변).

**사용자 확인**: 없음(화면·동작 변화 0 — §2 F ⓒ 방어 수정이 문구·분기를 바꾼 건이 있으면 §7에 적고 발행 뒤 해당 화면 1회 확인으로 갈음). **사후 확인 3건**(§2 B·D·H 위임 판정 — 이견 시 해당 규약만 교체).

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.10.2(발행 대기)**(2026-12-14 정정 — v2.10.1 = stage-78 발행분 · 완료 시점의 미발행 stage 상황으로 번호 확정 · 규약 ②) — 사용자 말로: "화면 변화 없음 — 서버가 주고받는 데이터 모양에서 화면 쪽 타입을 자동으로 만들고, 둘이 어긋나면 검사가 실패하도록 바꿈(개발 정비) + 드러난 어긋남 n건 정리".
2. 발행 시(release PR): `VERSION` = `2.10.2`(완료 순서로 확정) · tag · `CLAUDE.md` 머리 버전 줄 1곳 · 이 문서를 `docs/04-archive/stages/`로 `git mv`(이동만).
3. `docs/01-plan/stage-index.md` 77행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **V3-P4 행은 종결하지 않는다**(12·14 잔여): 상태를 `미편성`으로 되돌리고 비고 머리를 "13 완료(stage-77 · 날짜) · 12·14 잔여"로(행의 상태·비고만 — 경과 서사 금지) · FB-49 행 무변(편성 시 판정 추기 완료) · `scripts/backlog-scan.ps1` PASS 확인. 범위 밖 발견(§7 백엔드 결함 의심 · `Literal` 승격 후보 등)은 `/backlog`로 새 FB(이 문서에 구현 추가 금지).
5. 출처 추기 — `v3.plan.md` V3-13 절 끝 `← 완료(날짜): stage-77` · §2 **G3 행** 담당 단계 칸 끝 `← 날짜 stage-77: **충족**(판정 3항 요지)` · §6 "`api/types.ts` 수기" 행 `← 완료(날짜): stage-77` · 별지 `editor-v2.plan.md` §9 **R40** 행 끝에 `← 실측(stage-77)`: 신규 의존 0 — OpenAPI 타입 생성기 = 자체 변환 스크립트(`openapi-typescript` 7.x는 peer `typescript ^5.x` ↔ 저장소 TS 6 ERESOLVE로 기각 · 대안 생성기는 1.0 이전·전이 의존 다수·런타임 코드 생성으로 기각 — 지시서 §2 H) · 새 lock 항목 0 · GPL 계열 0 · `v3.plan.md` V3-13 "단계" 줄 ②의 "`openapi-typescript`로 … 생성" 구절 뒤에 `← 생성기 = 자체 변환(stage-77 §2 H 재판정 2026-12-14 — TS6 peer 충돌)` 추기(위 V3-13 `← 완료` 추기와 같은 작업 — 편성 재판정 PR에서는 `v3.plan.md` 무접촉).
6. 설계 = §3 D-2(`[S77]` 실측 확정 + 머리말 판번 · 머리말 회전 의무 — 넘치는 가장 오래된 `(vX.Y: …)` 줄은 `design-changelog.md` 맨 위로 원문 이동) · 마스터 계획 = 무접촉(사소 — §14 M 행 없음 · §15 R 없음).
7. 매뉴얼 = 무접촉(사용자 표면 0).
8. 다음 = `backlog.md`에서 고른다(`/stage-status` 뒤 `/stage-plan`) — V3-P4 잔여(V3-12는 V3-09 선행 · V3-14) 또는 V3-P3(결정 D-V1·D-V3 선행).

## 7. 완료 기록

### 7.1 경위·PR 구성 (2026-12-14)

- **PR 구성 편차**: §3 권고는 PR-A·B·C1~C4 분할이었으나 **한 PR #220**으로 합쳤다. 커밋 = `75a1c47`(편성 재판정 문서 — §2 H 생성기) · `91c7eee`(PR-A 스냅숏 + 규칙 테스트) · `fd81799`(PR-B 생성기·`schema.gen.ts`·CI step + T-2·F-1b·F-2b · 응답 전용 필수화 추가 판정 문서) · `bfdceb1`(PR-C — C1~C4 합침 · DRIFT 표는 영역별 §7.5) · `bef0422`(A+B 검토 반영) · 완료 문서 커밋(이 절). 검토는 묶음별 2회(A+B · C — §7.7).
- **편성 재판정 1(§2 H)**: `openapi-typescript` 7.13.0(latest)·7.0.0-rc.1(next) 모두 peer `typescript ^5.x` ↔ 저장소 6.0.3 → dry-run ERESOLVE → 자체 생성기(신규 의존 0). 대안 표 = §2 H.
- **편성 재판정 2(§2 C 응답 전용 필수화)**: §2 B의 "`-Output` 분리 스키마" 전제가 실측과 불일치(분리 0) → 생성기가 응답 전용 스키마의 전 속성을 필수로 출력 · 전제 고정 = T-2.

### 7.2 기준선 (V-1 — main `68471af`)

pytest **1737 passed** · 실패 0 · typecheck 0 · lint 경고 21(상한 21) · verify 14/14 · 엔트리 청크 `index-Dpfd0sr1.js` **1,411,499 B** · invariant PASS.

### 7.3 백엔드 (PR-A — B·T)

- **B-0 재측정**: APIRoute 144 · 스키마 포함 140 · `response_model` 없음 **12** = 204 9 + 파일·CSV 2 + **`GET /api/categories/tree` `get_tree` 1**(§1 누락 — `responses={200: Union}`으로만 문서화). 모델을 붙이면 직렬화 경로가 바뀌어 §4(백엔드 앱 코드 0)와 충돌 → **보강하지 않고** 허용 목록 `DOCUMENTED_VIA_RESPONSES`에 둔다(검토자 수용 — pydantic 객체 반환이라 전 필드 직렬화 · 런타임 키 집합 일치 실측). JSON 라우트 보강 대상 = 0(§2 A 판정 유지).
- `Any` 필드 추가 지점(§1 9필드 외): `schemas/document.py` 77·78·100·101(`Optional[Any]`) · `note.py` 17·23. 직렬화 옵션 3곳 = §1과 일치.
- FastAPI 0.139.2는 `include_router`를 `_IncludedRouter`로 지연 래핑 → 테스트가 `original_router`를 재귀로 펼친다(len > 100 가드 · 연산 140 = 라우트 140).
- **테스트** `tests/test_openapi_contract.py` `test_s77_` 5건(T-1 ①~④ + T-2) · `-Full` **1742 passed**(+5) · 실패 0.
  - 허용 목록 = **`(method, path)` 쌍**(A+B 검토 경미-3 — 함수 이름 대조에서 변경) · T-1 ② = 파일·CSV 2 + `responses=` 문서화 1.
  - T-1 ③ 금지 규칙 = 런타임 스모크와 같은 `{answer, explanation, explanation_extra}` + 접두 `answer`·`explanation`(A+B 검토 **중요-1** — 지시서 원문의 `correct_answer`는 이 앱에 없는 이름이라 정답 쪽 단언이 공허했음).
  - T-2 허용 목록 = `/api/documents/batch`·`/api/srs/summary`·`/api/stats/heatmap` + 라우터 직접 응답 2(`stats.py` `Response` · `imports.py` `FileResponse`).

### 7.4 생성 파이프라인 (PR-B — F-1~F-8 · F-1b · F-2b)

- **응답 전용 필수화 실측**: 스키마 전체 248 · 응답 도달 189 · 요청 도달 61 · 양쪽 2(`CertSource`·`ExamCut`) · **응답 전용 187** · 미도달 0 · 필수화 속성 **363**(106 스키마) · 선택 속성 488 → 125. 편성 기대(185 · 360 · 미도달 2)와의 차이 = 422 응답의 `HTTPValidationError`·`ValidationError`(속성 `detail`·`ctx`·`input`) — 규칙대로 모든 상태 코드를 응답 루트로 친 결과이며 무해(V-7에서 사용 금지).
- **지원 키워드**: §2 C 표 무변(행 추가 0 — 실 스냅숏 exit 3 0). 가산 = 환경변수 `GEN_API_INPUT`·`GEN_API_OUTPUT`(지시서 밖 — 테스트용) · path item `$ref`·비객체 연산 값 = exit 3(A+B 검토 경미-2) · 정션 경로 실행 시 무동작 통과 → realpath 비교(경미-1 · 재확인 = 실제 검사 수행).
- 생성기 단위 테스트 `s77-gen-api.mjs` **76 단언**(`verify` 15/15에 편입).
- `schema.gen.ts`: 1,580줄 · export 1(`export interface components`) · enum·런타임 0.
- **의존 게이트(F-3)**: `package.json` = scripts 2줄만 · lock 무변 · **새 lock 항목 0** · import = `node:`만.

### 7.5 `types.ts` 교체 (PR-C — F-9~F-14) · DRIFT 표

**영역별 건수**(`types.ts` 줄·사용처 수정이 있는 DRIFT 번호 기준 · 다중 분류는 각 칸에 1씩):

| 영역 | 번호 수 | ⓓ | ⓔ | ⓕ | ⓒ | ⓐ | ⓑ | ⓖ |
|---|---|---|---|---|---|---|---|---|
| C1 | 9 | 6 | 2 | 1 | 0 | 0 | 0 | 1 |
| C2 | 18 | 11 | 0 | 2 | 2 | 1 | 0 | 3 |
| C3 | 14 | 11 | 1 | 0 | 4 | 0 | 0 | 0 |
| C4 | 6 | 4 | 1 | 0 | 0 | 0 | 1 | 0 |
| **계** | **47** | **32** | **4** | **3** | **6** | **1** | **1** | **4** |

(ⓒ 계 = 6 — C 검토 경미-② 정정(종전 집계 5). 처분 없는 건 0.)

**전수 필드 차이**(자동 비교 — 수기 interface vs 생성 스키마 · 필드 단위):

| 영역 | A 수기에만 | B 생성에만 | C 선택·null 차이 | T 타입 표기 차이(유니온 포함) |
|---|---|---|---|---|
| C1 | 2 | 7 | 4 | 17 |
| C2 | 2 | 3 | 11 | 48 |
| C3 | 0 | 5 | 58 | 85 |
| C4 | 0 | 22 | 20 | 34 |

(B = 생성이 더 많은 필드 → 채택(사용처 수정 0). T 중 유니온 이름 vs 리터럴 동일 집합은 별칭 파생으로 소멸 · `string` vs 유니온만 ⓓ 덧씌움.)

**C1 문서 계열**

| 번호 | 타입 | 필드 | 분류 | 처분 | 사용처 수정 |
|---|---|---|---|---|---|
| DRIFT-1 | CategoryTreeResponse | - | ⓖ | alias | - (미사용 타입 — 응답은 배열이라 형을 바로잡음) |
| DRIFT-2 | DocumentListItem | type | ⓓ | overlay | - |
| DRIFT-3 | RelatedDocument | type,relation | ⓓ | overlay | - |
| DRIFT-4 | DocumentStyle | font,size,bg | ⓓ | overlay | - |
| DRIFT-5 | DocumentDetail | type,style,relations | ⓓⓔ | overlay | - |
| DRIFT-6 | DocumentBulkResult | action | ⓓ | overlay | - |
| DRIFT-28 | DocumentBatchResponse | content_blocks,explanation_blocks,blocks_version | ⓕ | overlay | - |
| DRIFT-46 | CategoryNodePipeline | children,stage_progress | ⓔ | overlay | api/categories.ts · utils/tree.ts(findCategory 제네릭) · pages/Exam.tsx · pages/CurriculumDetail.tsx |
| DRIFT-47 | EmbedResolveItem (api/embeds.ts) | type | ⓓ | overlay(embeds.ts) | components/markdown/embedResolver.ts · editor2/blocknote/refPicker/RefUiProvider.tsx(미발견 폴백 객체에 null 필드 명시 — ⓒ) |

**C2 학습 계열**

| 번호 | 타입 | 필드 | 분류 | 처분 | 사용처 수정 |
|---|---|---|---|---|---|
| DRIFT-10 | StudyTrackItem | type,status | ⓓ | overlay | - |
| DRIFT-11 | StudyTrackResponse | items | ⓓ | overlay | - |
| DRIFT-12 | QuizSessionRequest | types | ⓖ | alias | pages/CurriculumDetail.tsx · pages/Study.tsx · api/clientTypes.ts(QuizTypeFilter) |
| DRIFT-13 | QuizQuestion | type | ⓓ | overlay | - |
| DRIFT-14 | QuizSessionResponse | items | ⓓ | overlay | - |
| DRIFT-15 | AttemptResponse | answer | ⓒ | alias | pages/Study.tsx(WrongEntry.answer: string \| null) |
| DRIFT-16 | ExamCut | subject_min,pass_avg | ⓒ | alias | pages/ExamRun.tsx(`subject_min ?? 40`) |
| DRIFT-17 | ExamSubjectSession | items | ⓓ | overlay | - |
| DRIFT-18 | ExamSessionResponse | subjects | ⓓ | overlay | - |
| DRIFT-19 | ExamResultItem | - | ⓖ | alias | pages/ExamRun.tsx(`basis` → `'basis' in result`) |
| DRIFT-20 | ExamSubmitResponse | - | ⓖ | alias | pages/ExamRun.tsx |
| DRIFT-21 | AppliedExamBasisDoc | type | ⓓ | overlay | - |
| DRIFT-22 | SrsQueueItem | type | ⓓ | overlay | - |
| DRIFT-23 | SrsSummaryResponse | dday_boost | ⓕ | overlay | - |
| DRIFT-24 | ReviewNoteDocument | type | ⓓⓐ | overlay | components/print/WrongNotePrintView.tsx(`content`는 계약에 없음 → `content={null}`, 종전과 같은 "내용 없음" 렌더 — **백엔드 결함 의심 → FB-66**) |
| DRIFT-25 | ReviewNote | wrong_reason,document | ⓓ | overlay | - |
| DRIFT-26 | HeatmapEntry | goal_met | ⓕ | overlay | - |
| DRIFT-27 | WeaknessItem | type | ⓓ | overlay | - |

**C3 반입 계열**

| 번호 | 타입 | 필드 | 분류 | 처분 | 사용처 수정 |
|---|---|---|---|---|---|
| DRIFT-7 | ImportItem | type,status,warnings | ⓓⓒ | overlay | pages/import/PreviewStep.tsx(type null 방어) |
| DRIFT-8 | ImportExamContext | kind,needs | ⓓ | overlay | - |
| DRIFT-9 | ImportPreviewResponse | items,exam_context | ⓓ | overlay | - |
| DRIFT-31 | LlmEngineStatus | id | ⓓ | overlay | - |
| DRIFT-32 | LlmLimitInfo | kind,resets_at | ⓒ | alias | components/LlmLimitBanner.tsx · components/settings/LlmEngineSection.tsx |
| DRIFT-33 | LlmStatusResponse | priority,engines | ⓓ | overlay | - |
| DRIFT-34 | ConvertJobStartResponse | run_id | ⓒ | alias | components/FetchImportWizard.tsx(`run_id ?? undefined`) |
| DRIFT-37 | FetchAdapter | id | ⓓ | overlay | - |
| DRIFT-38 | FetchCertSource | adapter | ⓓ | overlay | - |
| DRIFT-39 | FetchCertResult | sources | ⓓ | overlay | - |
| DRIFT-40 | FetchExamItem | adapter,also_on | ⓓ | overlay | - |
| DRIFT-41 | LlmJobItem | kind,ref | ⓓⓔ | overlay | - |
| DRIFT-42 | LlmJobsResponse | items | ⓓ | overlay | - |
| DRIFT-43 | SplitStartResponse | run_id | ⓒ | alias | components/SplitImportWizard.tsx(`run_id ?? undefined`) |

**C4 개선·나머지**

| 번호 | 타입 | 필드 | 분류 | 처분 | 사용처 수정 |
|---|---|---|---|---|---|
| DRIFT-29 | SearchResultItem | type | ⓓ | overlay | - |
| DRIFT-30 | TagRule | mode | ⓓ | overlay | - |
| DRIFT-35 | ImproveCaseOrigin | origin | ⓑ | alias | components/improve/labels.ts(ORIGIN_LABEL → Partial) |
| DRIFT-36 | ImproveProposalDetail | payload | ⓔ | overlay | - |
| DRIFT-44 | TitleCleanupGroup | kind,needs | ⓓ | overlay | - |
| DRIFT-45 | TitleCleanupPreview | groups | ⓓ | overlay | - |

- **export**: 273 전부 유지 + 신설 2 — `CategoryNodePipeline`(`GET /categories/tree`의 pipeline 모양 · `CategoryNode`에 `stage_progress`를 덧붙이면 금지된 필드 추가 overlay라 유일 경로 · 사용처 4) · `components` 재수출(§2 E 허용).
- **V-7**: 위반 0. **허용 형식 편차 수용 2**: ② 같은 파일 별칭 배열 `Alias[]` 4줄(`SrsTodayResponse`·`FetchAdaptersResponse`·`FetchCertsResponse`·`FetchExamsResponse` — 원소가 overlay 별칭) ③ 생성 유니온 2줄(`ExamSubmitResponse` = `ExamSubmitReport | AppliedExamSubmitReport` · `ExamResultItem` 동형 — 수기 1타입이 두 응답을 겸했음 · DRIFT-19·20).
- **overlay 줄 수**: 36(`types.ts` 35 + `api/embeds.ts` 1 = DRIFT-47) + DRIFT-28(`Omit`만) = **37 = ⓓⓔⓕ 번호 37**(분류 태그 합 39 = ⓓⓔ 겸 2건 DRIFT-5·41 — 세는 기준 = 번호). **필드 추가 overlay 0**(검토자 기계 확인 — 모든 `& {}` 키 ⊆ `Omit` 키 ⊆ 생성 스키마).
- **F-12**: `EmbedResolveItem` → 별칭(DRIFT-47) · `CreateDocumentResult` **유지** — `POST /documents` + `POST …/links`를 잇는 클라이언트 합성 `{document, linkError?}`(대응 스키마 없음).
- ⓑ인데 사용처를 고친 1건: `components/improve/labels.ts` `ORIGIN_LABEL` → `Partial<Record>`(생성 계약에 `split_analyze_job` 추가 · 호출부 3곳이 이미 `?? c.origin` 폴백 · 타입만).
- **런타임 수정 사용처**(전부 값이 있을 때 동작 동일 — 검토자 확인 · 신규 `as`·`!` 0): FetchImportWizard·SplitImportWizard `run_id ?? undefined`(받는 쪽 `!= null` 판정) · LlmLimitBanner `resets_at == null` return(종전 `new Date(null)` → epoch → 같은 결과) · LlmEngineSection `limit.kind`·PreviewStep `item.type` null 방어(종전도 미렌더) · ExamRun `subject_min ?? 40`(백엔드 int=40 null 불가 · 공용 스키마라 선택) + `'basis' in result`(`AppliedExamResultItem.basis`는 `default_factory` list라 항상 키 존재 · 일반 응답엔 없음 → 종전 `!= null`과 동치) · Study `WrongEntry.answer` 넓힘(타입만) · CurriculumDetail·Study `QuizTypeFilter`(clientTypes ①) · WrongNotePrintView `content={null}`(MarkdownView `!content` → undefined와 동일 렌더) · embedResolver·`editor2/blocknote/refPicker/RefUiProvider.tsx` 폴백 객체 null 필드 명시(§4 제외 대상 `editor2/api/**`가 아닌 소비처 — tsc 요구). 화면 문구·분기 변경 = 0(잠복 결함 정리 없음).
- **ⓕ 정확성**: batch = `Omit` 3필드. `exclude_none`은 중첩에도 재귀로 걸리지만 실제로 걸리는 nullable 필드는 `SrsSummary.dday_boost`(하위 `DDayBoostOut` 6필드 non-null)·`HeatmapItem.goal_met` 각 1개뿐 · 두 스키마는 재사용 0이라 overlay 2건으로 닫힌다.
- **불변 규칙 1**: Quiz/Exam 세션 생성 타입에 answer·explanation 계열 0 · overlay 재부착 0.
- **ⓓ 유니온 표본 대조**(검토자): DocumentType · LlmJobKind(10) · ImproveCaseOrigin · AnyRelationType · ImportItemWarning(10) · LlmEngineId(3) · FetchAdapterId · ImportItemStatus — 빠진 값 0.
- **엔트리 청크(R37)**: PR-B **0 B**(`dist`는 `.source-hash`만) · PR-C **+116 B**(`index-RAN_uctm.js` 1,411,615 B — 위 런타임 최소 방어) · lazy 청크 48개는 import 경로 해시만 변경.

### 7.6 검증 (V-2~V-8)

- **V-2**: 덤프 2회 sha256 동일(`c77affa5…bb217`) · 370,309 B · paths 123 · schemas 248 · 실 `study.db`(`-wal`·`-shm`) 무변 · 산출 1파일 · OS 경로 문자열 0.
- **V-3**: 백엔드 앱 코드 경로 diff 0 · `openapi_export` 앱 참조 0.
- **V-4**: ⓐ 스키마 필드 임시 추가 → T-1 ① 실패 + 재생성 명령 출력 → 되돌림 ⓑ `openapi.json`의 `"type"` 1곳 형 변경 → `gen:api:check` exit 1 → 되돌림(`title`만 바꾸면 exit 0 — 주석 키워드 · 링크 1 T-1 ①이 잡음 → 체크리스트 문구 "1바이트 변경"을 "형 변경"으로 정정) · exit 2 = `GEN_API_INPUT` 환경변수로 확인 ⓒ docstring 수정 → 덤프 무변.
- **V-5**: `gen:api` 2회 무변 · `gen:api:check` exit 0.
- **V-6·V-8**: lint 21(무증가) · typecheck 0 · verify 15/15 · invariant PASS(생성 파일 신규 위반 0) · `-Full` 1742 passed · CI #220(`fd81799` head) `backend`·`frontend` green — 최종 head 재확인은 메인 세션.

### 7.7 검토 판정 (V-9 — Opus · 묶음별 2회)

- **A+B**: 조건부 — 중요 1(T-1 ③ 공허) + 경미 4(정션 실행 · path item `$ref` · 함수 이름 대조 · T-2 원문 검사 좁음) → **전부 반영**(`bef0422`). 문서 결함 5(체크박스 · §7 · 허용 목록 개수 · index 상태 · V-4 ⓑ 문구) → 이 완료 문서에서 정리.
- **C**: **통과**(치명·중요 0) · 경미 3 — ① §7 미기록 → 이 절 ② ⓒ 건수 5 → 6 정정 → §7.5 ③ `pages/ExamRun.tsx:472` `cut.subject_min ?? 40`이 `stores/examSession.ts:30` `DEFAULT_CUT`과 상수 중복(런타임 영향 0) → **미처분 · FB-67 (g) 등재**.

### 7.8 범위 밖 발견 → `/backlog` 등재

- **FB-66**(결함) 오답노트 인쇄 뷰 문항 본문이 항상 "내용 없음" — `ReviewNoteDocSummary`에 `content` 없음(stage-77 이전부터 · 생성 타입이 드러냄 · 코드 확인만 — 런타임 실측 안 함).
- **FB-67**(계약 정비 후보) (a) `str` → `Literal` 승격 후보 (b) 요청·응답 공용 스키마의 응답 쪽 선택 기술 (c) `get_tree` `response_model` 없음 (d) settings `Dict[str, Any]`·`Any` 구체화 (e) 프론트 `T | null` 과잉 방어 정리 (f) improve origin `split_analyze_job` 라벨 없음 (g) `ExamRun` `?? 40` 상수 중복 — 정본 = 별지 §13 FB-67 행.

### 7.9 사후 확인·참고

- **사후 확인 3건**(위임 판정 · 이견 시 해당 규약만 교체): §2 B 산출물 위치·정규화 · §2 D CI 배치 · §2 H 생성기 자체 구현(의존 0). 화면 변화 0 → 사용자 확인 항목 없음.
- 참고: 검토 중 재빌드 시 lazy 청크 2개 해시가 커밋본과 달랐다(엔트리 크기 동일 · 원인 미확인 · CI 신선도는 소스 해시 기준이라 무영향).
