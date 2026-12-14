# Study Hub — 상세 설계 (API 명세 · 화면 상세)

> (2026-07-31 문서 구조 변경 — 판번 유지: §4 API 명세 → `study-app.design.api.md`, §5~7 화면·테마·상태 → `study-app.design.screens.md`로 **내용 이동만** 분할. § 번호·[S#] 태그는 그대로 — "설계 §4.x" 참조는 api 파일, "§5~7"은 screens 파일에서 `### <번호>` Grep)
> 상태: **Design v2.03** — v2.02 대비: **색인 §3 `[S77]`의 "착수" → "구현 실측 확정(2026-12-14)" + 끝 1항 "구현 실측 편차" 신설 + `response_model` 의무 예외 1구(stage-77 V3-13 API 타입 생성 구현·검토 반영 — 문서만 · **계약 무변** · Opus 검토 2회 — A+B 조건부(중요 1·경미 4 전부 반영) · C 통과(경미 3) · V3 게이트 G3 충족 → v2.10.2 발행 대기)**: ① 사슬·정규화·CI·의무 절차·생성물 밖 = 편성 규약 그대로 ② 구현 실측 편차 5(이 항 끝에 원문): 생성기 = 자체 변환기(신규 의존 0 — `openapi-typescript` TS 6 peer 충돌로 기각) · 응답 전용 필수화(`-Output` 분리 전제 실측 0 → 응답 전용 187 스키마 · 필수화 363 속성) · `response_model` 예외 `GET /api/categories/tree` 1(`responses=` 문서화 · 허용 목록 = 파일·CSV 2 + 문서화 1 · `(method, path)` 대조) · `types.ts` 허용 형식 편차 2(`Alias[]` · 생성 유니온) · 신설 `CategoryNodePipeline` ③ 드리프트 47건 처분(보정 별칭 37 · 필드 추가 0) ④ 범위 밖 = FB-66(오답노트 인쇄 본문 결함 — 응답 계약에 `content` 없음) · FB-67(계약 정비 후보) 등재. api·screens 무변. **DDL 0 · 엔드포인트 0 · 요청·응답 바이트 0 · 화면 0 · 신규 의존 0.** 경위 정본 = `stage-77-v3-api-types.plan.md` §7.
> (v2.02: v2.01 대비: **screens §5.19 `[S78]` 머리 + §7 `[S78]` 1항 + 포인터 4곳(§5.3·§5.5·§5.6·§5.16)의 "착수 전" → "구현 실측 확정(2026-12-13)"(stage-78 V3-09 피드백·오류 표면 구현·검토 반영 — 문서만 · **계약 무변** · Opus 확정 검토 조건부 통과 — 치명 0 · 중요 0 · 경미 4(3 수정 · 1 기록) + 수정분 재검토 통과(경미 1 수정) → v2.10.1)**: ① 규약 = 구현 그대로 ② 구현 실측 편차 4(§5.19 끝 1항에 원문): 성공 토스트 호출처 0건(API만) · 문서 보기 모드 1줄 = 진입·편집 닫힘 읽기 + 보존본 쓰기·삭제 시 같은 탭 이벤트 `studyhub:unsaved-changed` 재읽기 · "이미 반영됨" 조용한 삭제 판정에 표 정렬 사이드카 포함 · 문서 [편집 종료] = 언마운트 저장에 위임 ③ 서버 꺼짐 실측 V-4·예외 주입 V-5 통과(지시서 §7.4) ④ 범위 밖 = FB-63 등재. api·색인 §3 무변. **DDL 0 · 엔드포인트 0 · 백엔드 0 · 새 색 토큰 0 · 신규 의존 0.** 경위 정본 = `stage-78-v3-feedback-error-surface.plan.md` §7.)
> (v2.01: v2.00 대비: **screens §5.19 `[S78]` 신설 + §7 `[S78]` 1항 + 포인터 4곳(§5.3·§5.5·§5.6·§5.16) + §5 머리 표면 목록 1구(stage-78 편성 — V3-09 피드백·오류 표면, 2026-12-12 — 문서만 · 코드 0 · **착수 전** · 사용자 확정 = D-V3 ⓐ(실패 안내 + 성공 1줄 · "실행 취소" 0 · 삭제 확인창 유지) + 토스트 위치(하단 중앙 · 모바일 탭 위)·지속 시간(성공 ≈4초 · 실패 닫을 때까지) · 그 밖 = 지시서 §2 위임 판정(사후 확인 6건) · 실측 재개정은 완료 시 다음 판번)**: ① 전역 토스트(루트 1회 마운트 · `z-[60]` · 중복 합치기 · 최대 3 · `role` alert/status · 포커스 이동 0) ② 경계 화면(라우트 영역 + 루트 · 청크 로드 실패 = [새로고침] · 렌더 예외 = [다시 시도] · 자동 새로고침 0) + `PageFallback`(200ms 지연 · V3-12 재사용 계약) ③ 뮤테이션 실패 기본 처리(`MutationCache` + `meta.errorSurface` `local`/`background` 분류 · 조회 실패 전역 처리 0) · `utils/errMsg.ts` · `api/client.ts` 연결 실패 = `ApiError` 상태 0 `NETWORK_ERROR`(클라이언트 합성) · 비JSON 오류 본문 방어(타입 무변 — stage-77 경계) ④ 답안 제출 실패 = 보기 아래 1줄 + 재선택 = 재제출 ⑤ 이탈 저장 실패 보존본 localStorage `studyhub.<surface>.unsaved.<id>`(1,500,000자 상한 · 만료 0 · 슬롯 1) + 다음 진입 안내 띠 [되살리기]·[버리기] + 문서 보기 모드 1줄. api·색인 §3 무변(§3 에러 봉투는 서버 계약 그대로). **DDL 0 · 엔드포인트 0 · 요청·응답 바이트 0 · 백엔드 0 · 새 색 토큰 0 · 신규 의존 0 · 버전 영향 핵심(v2.10.1 예정).** 규약·근거 정본 = `stage-78-v3-feedback-error-surface.plan.md` §2.)
> (v1.71 이하 설계 이력 원문(v1.12~v1.71 + "이전 이력 v1.11 이하" 요약 줄)은 `docs/04-archive/design-changelog.md`로 이관 — v1.47 이하 = 2026-08-31 stage-44 · v1.48 = 2026-09-01 stage-43 편성 시 · v1.49 = 2026-09-01 stage-43 완료 반영(v1.53) 시 · v1.50 = 2026-09-02 stage-46 완료 반영(v1.54) 시 · v1.51 = 2026-09-12 stage-47 편성 추기(v1.55) 시 · v1.52 = 2026-09-12 stage-47 완료 반영(v1.56) 시 · v1.53 = 2026-09-12 stage-48 편성 추기(v1.57) 시 · v1.54 = 2026-09-12 stage-48 완료 반영(v1.58) 시 · v1.55 = 2026-09-13 stage-49 편성 추기(v1.59) 시 · v1.56 = 2026-09-13 stage-49 완료 반영(v1.60) 시 · v1.57 = 2026-09-13 stage-50 편성 추기(v1.61) 시 · v1.58 = 2026-09-13 stage-50 완료 반영(v1.62) 시 · v1.59 = 2026-09-13 stage-51 편성 추기(v1.63) 시 · v1.60 = 2026-09-13 stage-51 완료 반영(v1.64) 시 · v1.61 = 2026-09-14 stage-52 편성 추기(v1.65) 시 · v1.62 = 2026-09-15 stage-52 완료 반영(v1.66) 시 · v1.63 = 2026-09-27 stage-53 편성 추기(v1.67) 시 · v1.64 = 2026-09-27 stage-53 완료 반영(v1.68) 시 · v1.65 = 2026-09-27 stage-54 편성 추기(v1.69) 시 · v1.66 = 2026-11-08 stage-55 편성 추기(v1.70) 시 · v1.67 = 2026-11-08 stage-55 완료 반영(v1.71) 시 · v1.68 = 2026-11-08 stage-56 편성 추기(v1.72) 시 · v1.69 = 2026-11-08 stage-56 완료 반영(v1.73) 시 · v1.70 = 2026-11-09 stage-57 편성 추기(v1.74) 시 · v1.71 = 2026-11-09 stage-57 완료 반영(v1.75) 시 · v1.72 = 2026-11-10 stage-58 편성 추기(v1.76) 시 밀려남. 위에는 현행 상태 줄 + 최근 3건(v1.75~v1.73)만 잔류.)
> (v1.73~v1.85 이력 원문도 같은 파일로 이관 — 2026-12-07 · 머리말에는 현재 판 + 직전 2건만 둔다 · 원문 이동만 · v1.86 = 2026-12-08 stage-70 편성(v1.89) 시 이관 · v1.87 = 2026-12-08 stage-70 완료 반영(v1.90) 시 이관 · v1.88 = 2026-12-09 stage-71 완료 반영(v1.91) 시 이관 · v1.89 = 2026-12-09 stage-72 편성(v1.92) 시 이관 · v1.90 = 2026-12-09 stage-72 완료 반영(v1.93) 시 이관 · v1.91 = 2026-12-10 stage-73 편성(v1.94) 시 이관 · v1.92 = 2026-12-10 stage-73 완료 반영(v1.95) 시 이관 · v1.93 = 2026-12-10 stage-74 편성(v1.96) 시 이관 · v1.94 = 2026-12-10 stage-74 완료 반영(v1.97) 시 이관 · v1.95 = 2026-12-11 stage-76 편성(v1.98) 시 이관 · v1.96 = stage-76 완료 반영(v1.99) 시 이관 · v1.97 = 2026-12-11 stage-77 편성(v2.00) 시 이관 · v1.98 = 2026-12-12 stage-78 편성(v2.01) 시 이관 · v1.99 = 2026-12-13 stage-78 완료 반영(v2.02) 시 이관 · v2.00 = 2026-12-14 stage-77 완료 반영(v2.03) 시 이관)
> 작성일: 2026-07-22 · 갱신: 2026-08-13
> 상위 문서: `docs/01-plan/study-app.plan.md` (Draft v0.39)
> 구현 계획: `docs/01-plan/stage-1-skeleton.plan.md` ~ `stage-13-fetch-cleanup-manual-import.plan.md`(S13) · `stage-14-qnet-openapi.plan.md`(S14) · `stage-15-multi-engine-codex.plan.md`(S15 — §4.17) · `stage-16-doc-formats.plan.md`(S16 — 착수 2026-07-29, §4.18) · `stage-17-doc-transclusion.plan.md`(S17 — 계약 확정 2026-08-02, §4.19) · `stage-18-answer-explanation.plan.md`(S18 — 계약 확정 2026-08-02, §4.20) · `stage-19-applied-exam.plan.md`(S19 — 계약 확정 2026-08-02, §4.21) · `stage-20-import-self-improve.plan.md`(S20 — 계약 확정 2026-08-02, §4.22) · `stage-21-engine-controls.plan.md`(S21 — 계약 확정 2026-08-03, §4.23) · `stage-22-llm-job-center.plan.md`(S22 — 계약 확정 2026-08-03, §4.24) · `stage-23-llm-split-import.plan.md`(S23 — 계약 확정 2026-08-04, §4.25) · `stage-24-applied-exam-mode.plan.md`(S24 — 계약 확정 2026-08-04, §4.21 S24 개정 블록) · `stage-25-explanation-display.plan.md`(S25 — 계약 확정 2026-08-04, screens §5.3 · **착수 순서 최우선**) · `stage-26-inline-formatting.plan.md`(S26 — 결정 확정 2026-08-09·지시서 2026-08-10, screens §5.3·§6 — 프론트 전용·§4 무변경) · `stage-27-editable-preview.plan.md`(S27 — 계약 확정 2026-08-11, screens §5.3 — 프론트 전용·§4 무변경) · `stage-28-doc-style.plan.md`(S28 — 결정 확정 2026-08-09·지시서 2026-08-13, **§4.26** + screens §5.3·§5.11·§6·§7) · `stage-29-image-upload.plan.md`(S29 — §4.27) · `stage-30-wysiwyg.plan.md`(S30 — screens §5.3 S30) · **에디터 v2**: `stage-31-blocknote-analysis.plan.md`(S31 — API·DDL 0) · `stage-32-transform-layer.plan.md`(S32 — API·DDL 0) · **`stage-33-notes-surface.plan.md`(S33 — §4.28 + screens §5.16·§5.11, `notes` DDL 1건)** · **`stage-34-notes-dialect.plan.md`(S34 — §4 무변경, screens §5.16 방언·참조 칩·이미지·붙여넣기 · **M33 게이트**)

---

## 1. 범위

계획서의 데이터 모델(§6)을 전제로, **REST API 명세**와 **화면 상세**를 확정한다.
스키마 DDL은 계획서 §6.2가 단일 출처(source of truth)이며 여기서 반복하지 않는다.

## 2. 프로젝트 구조

```
study-hub/
├─ backend/
│  ├─ main.py               # FastAPI 앱 생성, 라우터 등록, 정적 파일(frontend/dist) 서빙, GET /manual(S12 — §4.15)
│  ├─ database.py           # engine(SQLite WAL), SessionLocal, get_db
│  ├─ models.py             # SQLAlchemy 모델 (계획서 §6.2 그대로)
│  ├─ schemas/              # Pydantic 요청/응답 모델 (리소스별 파일)
│  ├─ routers/              # categories, documents, imports, study, quiz, srs,
│  │                        # review_notes, stats, search, tags, suggestions, settings, exam(S11)
│  ├─ services/             # sm2.py, import_service.py, stats_service.py,
│  │                        # tag_rule_service.py, backup_service.py(M6),
│  │                        # LLM 변환(M6 — 구 convert_service.py · stage-71에서 분할·소멸): jobs/(kind 10 + _base·_prompting · 등록 = __init__),
│  │                        #   job_runner.py, llm_runner.py, format_detect.py, fetch_source.py, llm_output.py, storage_paths.py, category_path.py,
│  │                        # note_service.py(stage-71 — 구 routers/notes.py 로직),
│  │                        # fetchers/(S10 — base·registry·qnet, §4.13. S13: 사설 어댑터 comcbt·cbtbank 제거), exam_service.py(S11 — §4.14)
│  └─ alembic/              # 마이그레이션
├─ frontend/
│  └─ src/
│     ├─ api/               # client.ts(fetch 래퍼), 리소스별 React Query 훅
│     ├─ components/        # 공용: Tree, DocCard, MarkdownView, ProgressBar, TagChip, …
│     ├─ pages/             # 화면 12개 (§5)
│     ├─ stores/            # zustand: quizSession, flashcardSession, examSession(S11), theme, sidebar(S7)
│     ├─ styles/tokens.css  # 디자인 토큰 (§6)
│     └─ App.tsx            # React Router 라우트
├─ sources/                 # 원본 파일 (불변)
├─ import/                  # 반입 JSON — 최상위: 사람이 넣은 파일(Claude Code 산출물 등)
│  └─ auto/                 # S13(F40-①): 앱이 변환한 반입 JSON 자동 보존(최근 50건, git·백업 제외 — §4.3)
├─ prompts/convert.md       # LLM 변환 프롬프트 템플릿
└─ study.db
```

## 3. API 공통 규약

- Base URL: `/api` — JSON, UTF-8. 프론트는 같은 origin에서 서빙되므로 CORS 불필요.
- **에러 포맷** (모든 4xx/5xx):
  ```json
  { "error": { "code": "NOT_FOUND", "message": "문서를 찾을 수 없습니다", "detail": null } }
  ```
  코드: `VALIDATION_ERROR`(422) · `NOT_FOUND`(404) · `CONFLICT`(409) · `INTERNAL`(500)
  - **`[S74]`(편성 2026-12-10 · Design v1.96 → 구현 실측 확정 2026-12-10 · Design v1.97 · 정본 = `stage-74-v3-search-recall-ops.plan.md` §2 F)**: 프레임워크가 요청 본문을 해석하지 못해 내는 **400은 422 `VALIDATION_ERROR` · `detail.reason:"bad_body"` · 한국어 문구**로 바꿔 응답한다(전역 `http_exception_handler` — 앱 코드가 의도적으로 400을 내는 곳은 0건 · 400 외 상태 매핑 무변). 적용 지점 = api §4.3 `[S74]`.
  - **`[S76]`(편성 2026-12-11 · Design v1.98 → 구현 실측 확정 2026-12-12 · Design v1.99 · 정본 = `stage-76-backend-input-robustness.plan.md` §2 C·D)**: 프레임워크가 아니라 **앱 코드가 직접 본문을 해석하는 입구**(변환·분할의 JSON 분기 · 이미지 업로드 multipart)도 해석 실패 = 같은 422 `VALIDATION_ERROR` · `detail.reason:"bad_body"` · 같은 문구 — **파서 원문(영어 예외 문구)은 `message`·`detail` 어디에도 싣지 않는다**(전역 핸들러가 못 잡는 경로라 각 입구에서 변환). 적용 지점 = api §4.3 `[S76]` · §4.27 ⑥ `[S76]`.
- **상류(외부 공식 API) 실패 규약 — S14 확정(2026-07-27)**: 큐넷 오픈API 같은 **외부 서비스가 요청을 거절**한 경우(쿼터 초과·서비스키 오류·토큰 만료 등)는 **HTTP `502` + `code:"INTERNAL"`** 로 응답한다.
  - **코드 집합은 위 4종에서 늘리지 않는다.** 괄호 안 상태 코드는 각 코드의 *기본값*이며, `INTERNAL`만 예외적으로 **500(우리 쪽 결함) / 502(상대편 사정)** 두 상태를 쓴다.
  - **이렇게 정한 이유**(구현 확정 사항의 사후 검토 결과 — 그대로 채택): ① 이 실패를 **"검색 결과 0건"으로 위장시키지 않는 것**이 목적인데(§4.13 S14 — 0건은 "이 종목의 공개문제가 없습니다"라는 **정상 안내**라 뜻이 정반대다), 그 구분은 상태 코드 하나로 충분히 달성된다. ② 프론트는 **`code`로 분기하지 않는다** — `client.ts`가 `code`를 열린 문자열로 두고 화면은 서버가 준 **사람 말 `message`를 그대로 렌더**하므로 새 코드를 만들어도 소비자가 없다(YAGNI). ③ 원인 구분자가 필요하면 이미 `detail.reason`(`quota`|`key`|`token`|`no_key`|`other` — 서버 내부 분류)이 실려 온다.
  - `message`는 항상 **한국어 사람 말 + 다음 행동**이며, **원문 XML/JSON·서비스키 원문은 어떤 필드에도 담지 않는다**(§4.11 원칙 동일).
  - **후속 조건(기록만 — 지금 만들지 않는다)**: `code` 값으로 분기해야 하는 소비자(예: 자동 재시도 클라이언트)가 실제로 생기면, 그때 `UPSTREAM_ERROR`(502)를 계획서에 먼저 확정한 뒤 신설한다. 현재는 코드 신설이 **프론트 유니온 타입 수정만 유발하고 얻는 것이 없다.**
- **Host/Origin 가드 `[S58]`(구현·검토 2026-11-10 · 실측 확정 — 정본 `stage-58-security-integrity.plan.md` §2 C)**: 홈 네트워크 전용 앱의 신뢰 경계(R12가 막지 못하는 DNS 리바인딩·교차 사이트 요청 — R49). `main.py` ASGI 미들웨어 1개가 **모든 HTTP 요청**에 적용한다.
  - **Host**: 포트를 뗀 호스트가 `localhost` · IP 리터럴(v4·v6) · PC 이름(`socket.gethostname()` — 대소문자 무시 · `.local` 허용) · 환경변수 `STUDY_HUB_ALLOWED_HOSTS`(쉼표 구분 · 기동 시 1회) 중 하나가 아니면 거부. 폰 `http://<PC-IP>:8000`은 IP 리터럴이라 무영향.
  - **Origin**: `/api` 하위 `POST·PUT·PATCH·DELETE`에서 `Origin` 헤더가 있고 그 `host[:port]`가 Host와 다르면 거부(`null` 포함 · 헤더 부재 = 통과 · GET 미검사).
  - **거부 응답 = HTTP `403` + `code:"VALIDATION_ERROR"`** · `detail.reason` = `host_not_allowed` | `origin_mismatch`. **코드 집합은 늘리지 않는다**(위 S14 원칙 그대로 — `VALIDATION_ERROR`가 422 외에 403을 쓰는 예외 1건 · 기존 `http_exception_handler`의 "404 외 = `VALIDATION_ERROR`" 매핑과 같은 선).
- **페이지네이션**: `?page=1&size=50` → `{ "items": [...], "total": 231, "page": 1, "size": 50 }`
- **날짜**: ISO 8601, 서버 로컬(Asia/Seoul) 기준. DATE는 `YYYY-MM-DD`. **← S57 실측(2026-11-09 · FB-33 — 계약 변경 아님 · 현행 코드 기록)**: DATETIME의 실제 표기는 **2종**이다 — ⓐ **DB 컬럼 유래**(`server_default=current_timestamp` — documents·notes·review_notes 등 + `import_runs`·`import_run_events`)는 **오프셋 없는 UTC**(이 규약과 다름 — 프론트는 `parseServerDate`로 해석) ⓑ **인메모리·파일 유래**(잡 `created_at`·`started_at`·`finished_at`·`progress.last_activity_at` · LLM 상태 `resets_at`·`last_success_at` · improve 사례·제안의 `created_at`·`last_seen_at`·`run_at`·`decided_at`)는 **오프셋 없는 서버 로컬**(이 규약 그대로 — 프론트는 `new Date(iso)`) · DATE 키(히트맵 등)는 서버 로컬 날짜(`date(col, 'localtime')`) — 프론트가 로컬 `Date`를 날짜 키로 바꿀 때는 `toISOString()`(UTC) 금지 · `toLocalDateKey`. 표기 통일(오프셋 부착·UTC 일원화)은 응답 값 계약 변경이라 **별도 결정**(stage-57 범위 밖). 전제 = 서버·브라우저 같은 시간대.
- **소프트 삭제**: 삭제된 문서(`is_active=0`)는 모든 목록에서 기본 제외, `?include_inactive=1`로 노출.
- ID는 정수 PK. `doc_no`(DOC-0001)는 표시·반입 참조용.
- **프론트 API 타입 = OpenAPI 생성물 `[S77]`(편성 2026-12-11 · Design v2.00 · **구현 실측 확정(2026-12-14) · Design v2.03** — 편차 = 이 항 끝 "구현 실측 편차" · 정본 = `stage-77-v3-api-types.plan.md` §2 · V3 게이트 G3)**: 계약 무변(요청·응답 바이트 0 · **DDL 0** · 엔드포인트 0 · **화면 0** · **신규 의존 0**) — 타입의 출처만 백엔드로 일원화한다.
  - **사슬**: 백엔드 `response_model` → `app.openapi()` → 정규화 스냅숏 **`frontend/openapi.json`**(커밋 · `backend/scripts/dump_openapi.py` — 파이썬 import로 덤프 · **서버 구동 0** · DB 연결 0) → **`npm run gen:api`**(`frontend/scripts/gen-api.mjs` = **저장소 자체 변환기**(`node:` 내장만 — 외부 생성기 의존 0) · 입력 = `components.schemas`(+ `paths`는 도달 계산용 `$ref` 수집만) · **응답에서만 도달하는 스키마는 모든 속성을 필수로 출력**(FastAPI가 `response_model` 전 필드를 직렬화하는데 스냅숏은 기본값 필드를 선택으로 기술하므로 — 값 타입·`null`은 그대로 · 예외 = 직렬화 옵션 3곳, 아래 보정 별칭 · 전제는 백엔드 테스트가 고정) · OpenAPI 3.1 키워드 화이트리스트(지원 표 정본 = 지시서 §2 C) · **표 밖 키워드·구성 = 생성 실패(exit 3 — 조용한 오역 0)** · 변환 규칙 테스트 = `scripts/s77-gen-api.mjs`(`npm run verify`)) → **`frontend/src/api/schema.gen.ts`**(커밋 · 수기 수정 금지 · `export interface components`만 — `types.ts`는 `components['schemas']['X']`로 색인) → **`api/types.ts` = 생성 타입의 별칭·재수출만**(프론트 전용 타입 = `api/clientTypes.ts` — 쿼리 묶음·UI 유니온·`Any` 필드의 해석).
  - **정규화**: 주석 키 `description`·`summary` 제거(필드 이름 맵 `properties` 안은 제외 — docstring만 고친 백엔드 PR이 사슬을 흔들지 않게) · 키 정렬 · 들여쓰기 2 · UTF-8 · LF · 끝 개행 1(`.gitattributes` `-text`).
  - **`response_model` 의무**: `/api` 라우트 중 JSON 본문을 내는 것은 `response_model`(또는 반환 주석) 필수. 예외 = `204` · 파일·CSV를 `Response`로 직접 반환(현행 2 — `GET /api/stats/export` · `GET /api/import/preview/{id}/json`) · `responses=`로만 문서화(현행 1 — `GET /api/categories/tree` — 응답 Union) · `include_in_schema=False`(현행 4 — `main.py`의 앱 버전·매뉴얼·이미지·SPA). 백엔드 테스트가 강제한다(허용 목록 = `(method, path)` 쌍 대조 — 목록 밖 비-204 무모델 라우트 = 실패).
  - **CI**: `backend` 잡 pytest = 스냅숏이 `app.openapi()` 정규화본과 같음 + 위 의무 + 세션 응답 스키마에 정답·해설 필드 0(불변 규칙 1) · `frontend` 잡 step "API 타입 신선도" = `npm run gen:api:check`(생성 결과 = 커밋본). 잡 id 무변.
  - **백엔드 스키마(요청·응답 모양)를 바꾸는 PR의 의무 절차**: 덤프 → `npm run gen:api` → `npm run typecheck`(오류 = 프론트 사용처 정합) → `npm run build` + dist 커밋 — 한 PR에서. `gen:api`가 미지원 구성으로 실패(exit 3)하면 같은 PR에서 변환기 지원 표 1행 + `s77` 테스트를 늘린다(선제 지원 0).
  - **생성물 밖(이 절이 정본)**: 에러 봉투(위 "에러 포맷" — 프론트 `client.ts` `ApiErrorBody`) · 페이지 봉투(위 "페이지네이션" — `Paginated<T>`). OpenAPI에 FastAPI 기본 422 스키마(`HTTPValidationError`)가 실리지만 **실제 응답과 다르므로 프론트가 쓰지 않는다**.
  - **OpenAPI가 실제 바이트보다 넓은 곳**(직렬화 옵션 — 문서 batch `response_model_exclude` 1 · `response_model_exclude_none` 2)과 백엔드가 `Any`·`str`로 내보내는 필드의 프론트 해석·좁히기는 `types.ts`에서 생성 타입 위 보정 별칭(`DRIFT-n` 표기 — 목록 정본 = 지시서 §7)으로만 한다. 계약에 없는 필드를 덧붙이는 보정은 금지.
  - **구현 실측 편차(2026-12-14 · 계약 무변 · 경위 정본 = 지시서 §7)**: ① 생성기 = **저장소 자체 변환기**(편성 판정 `openapi-typescript`는 peer `typescript ^5.x` ↔ 저장소 TS 6 ERESOLVE로 기각 · 신규 의존 0 · 새 lock 항목 0) ② **응답 전용 필수화**(편성 전제 "`-Output` 분리 스키마"가 실측 0 — 응답 전용 187 스키마 · 필수화 속성 363 · 양쪽 도달 2 `CertSource`·`ExamCut`은 `required` 그대로 · 422 `HTTPValidationError` 계열도 응답 루트로 집계되나 프론트 미사용) ③ `response_model` 예외에 `GET /api/categories/tree` `get_tree` 1(`responses=` 문서화 — 모델을 붙이면 직렬화 경로가 바뀌어 보강하지 않음) · 허용 목록 = 파일·CSV 2 + 문서화 1, `(method, path)` 대조 ④ `types.ts` 허용 형식 편차 2 — 같은 파일 별칭의 배열 `Alias[]`(원소가 보정 별칭인 응답 4) · 생성 타입 유니온(`ExamSubmitResponse`·`ExamResultItem` — 수기 1타입이 두 응답을 겸하던 것) ⑤ 신설 export `CategoryNodePipeline`(`GET /api/categories/tree`의 pipeline 모양 — `CategoryNode`에 필드를 덧붙이는 보정이 금지라 별도 별칭) · 보정 별칭 37(`DRIFT-n` 47건 중 ⓓⓔⓕ) · 필드 추가 보정 0.

## 파일 분할 지도 (2026-07-31)

| 파일 | 내용 |
|---|---|
| (이 파일) | §1 범위 · §2 프로젝트 구조 · §3 API 공통 규약 · §8 비고 — 모든 구현 에이전트 공통 선행 지식 |
| `study-app.design.api.md` | §4 API 명세(4.1~4.30, [S1]~[S37] 단계 태그 — §4.26 = S28 문서 스타일·전역 테마, §4.27 = S29 이미지 업로드, **§4.28 = S33 노트(베타) CRUD**, **§4.29 = S35 documents 블록 저장(+⑦ = S36 POST 확장)**, **§4.30 = S37 웹 임베드 메타 조회**) — 백엔드 구현 시 해당 절만 부분 읽기 |
| `study-app.design.screens.md` | §5 화면 상세(13개 + 전역 패널 §5.14 + 분할 반입 위저드 §5.15 + **베타 표면 §5.16** — 5.13 제안함은 S20, 5.14 작업 센터는 S22, 5.15 분할 반입 위저드는 S23, **5.16 노트(베타)는 S33·S34** 신설. **§5.3에 S26~S30·S35·S36 편집기 계약 누적** — **S30(F56 WYSIWYG 인라인 편집)은 API 0건이라 §5.3 S30 절이 단독 계약 정본**, **S35 = 에디터 v2 documents 탑재·S36 = 표면 통합·UX 마감**) · §6 테마 토큰 · §7 상태 관리 — 프론트 구현 시 해당 절만 부분 읽기 |

## 8. 비고

- 서버 채점 원칙: 정답·해설은 `quiz/session`·`exam/session` 응답에 포함하지 않는다 (풀기 전 노출 방지, 기록 무결성).
- attempts 저장과 SM-2 갱신·오답노트 생성은 하나의 트랜잭션 (모의고사 일괄 제출은 **배치 전체가 한 트랜잭션** — §4.14).
- 이 문서와 실제 구현의 갭은 각 stage 완료 시 `/pdca analyze`로 점검.
