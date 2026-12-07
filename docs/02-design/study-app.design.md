# Study Hub — 상세 설계 (API 명세 · 화면 상세)

> (2026-07-31 문서 구조 변경 — 판번 유지: §4 API 명세 → `study-app.design.api.md`, §5~7 화면·테마·상태 → `study-app.design.screens.md`로 **내용 이동만** 분할. § 번호·[S#] 태그는 그대로 — "설계 §4.x" 참조는 api 파일, "§5~7"은 screens 파일에서 `### <번호>` Grep)
> 상태: **Design v1.88** — v1.87 대비: **screens §5.2 `[S64]`의 "착수 전" → "구현 실측 확정"(stage-64 완료 2026-12-06 — 실측 편차 4건 명기: 제목·문구 두 줄 · 소멸 정지 사유에서 컨테이너 포커스 제외 · 되돌리는 중 [삭제] 비활성 + 늦은 되돌리기 결과는 해당 띠가 떠 있을 때만 · 띠 재렌더 0(FB-51 우회) · API 신규 0 · DDL 0 · api 문서 무변)**.
> (v1.87: v1.86 대비: **screens §5.2 `[S64]` 블록 1개 신설(stage-64 편성 — FB-50 탐색 카드 ⋯ 메뉴 [삭제] + 즉시 삭제·[되돌리기] 알림 띠, 2026-12-06 — 문서만 · 코드 0 · **착수 전** · 사용자 확정 대기 0(즉시 삭제 + [되돌리기] = 사용자 확정 · 알림 띠 위치·문구·소멸 시간 = 권고안 확정·이견 시 변경) · API 신규 0 · DDL 0 · api 문서 무변 · 실측 재개정은 완료 시 다음 판번)**.)
> (v1.86: v1.85 대비: **api §4.36 `[S63]` + §4.3·§4.10·§4.21 `[S63]` 포인터 3곳 + screens §5.9·§5.11 `[S63]` 2곳의 "편성 · 착수 전" → "구현 실측 확정(2026-12-06)" 표기 + 편차 기록(stage-63 문서 제목 규칙 통일 + 반입 중복 판정 개편 구현·검토 완료 반영, 2026-12-06 — 문서만 · 커밋 `fed8094`·`96236f1` + 검토·실측 반영 `84a1b13` · Alembic `f3a7c9e2b815` 빈 DB 왕복(FTS 트리거 3개 유지) · `tsc` 0 · build 성공(엔트리 청크 1,545.96 → 1,567.31 kB · Δ +21.4 kB · R37) · 전체 테스트 805 → 915 · invariant PASS(기준선 갱신 0) · Opus 검토 조건부 통과 — 치명 0 · 중요 0 · 경미 5 전건 반영 · API 스모크(사본 DB · TestClient) 전 항목 통과 · **브라우저 실측 통과**(Chrome 확장 미연결 → Playwright · 사본 DB 임시 서버 — 발견 1건 수정·재실측) · 잔여 = DoD 7 실제 DB 일괄 정리 + DoD 8 실제 반입·AI 응용 생성·변환 LLM + DoD 9 폰 실기기 회신 → **v2.07.1 발행 대기**)**: ① **§4.3 `preview` 응답 예시 제목 정정** — 구 `"2023-2회 17번: 정규화"` → `"2023-2회 필기 17번"`(편성 실측 불일치 해소) ② **§4.36 실측 확정 문단 ③④⑤⑥⑦⑧** — 추정 패턴 보강(필기/실기 그룹 · 날짜형 연도) · `exam-context`(종목 제안은 싣되 `needs` 유지 · 회차 기억 대상 · 422 범위) · `title-cleanup`(채움 순서 추정 → 요청 → 설정 표 · 종목은 요청에서만 · 과목 우선순위 · `summary` 산식 · `conflicts` 범위) · 설정 병합 단위 · 판정 세부(15자 = 지문+보기 합산 · 후보 정렬 · 폴백 일치 표기) · 재계산 경고 4종 승계 제외 · 재출제 관계 양방향 확인 ③ **한계 명기** — 병합·복구 미리보기는 입력한 시험 정보를 잃는다 · `[img]` 고정 토큰의 2단계 오탐 가능성(표본 미확인) · 일괄 정리에서 추정이 틀린 문서는 제외뿐 ④ **이름 충돌 주의** — fetch 계열 `exam_ref`(게시물 키) ≠ `documents.exam_ref`(별지 §13 FB-49 등재) ⑤ **screens** — 배지 색 · 결과 요약 표기 위치 · 재생성 초안 제목 칸 숨김 · 설정 구역 소속("데이터" 그룹 `QnetKeySection` 다음) · 정리 화면 자동 1회 재미리보기·[적용] 잠금·종목 미입력 시 과목 표 숨김. **DDL 1 · 신규 엔드포인트 3 · 기존 스키마 순수 가산 7 · settings 키 1 · 신규 의존 0 — 편성 대비 계약 수 무변 · 버전 영향 핵심(v2.07.1 발행 대기).** 정본 = `stage-63-title-rule-import-dedupe.plan.md` §7. (※ "최근 3건 잔류" 밀림분의 `docs/04-archive/design-changelog.md` 이동은 이번에도 보류 — 원문 이동만 필요.))
> (v1.71 이하 설계 이력 원문(v1.12~v1.71 + "이전 이력 v1.11 이하" 요약 줄)은 `docs/04-archive/design-changelog.md`로 이관 — v1.47 이하 = 2026-08-31 stage-44 · v1.48 = 2026-09-01 stage-43 편성 시 · v1.49 = 2026-09-01 stage-43 완료 반영(v1.53) 시 · v1.50 = 2026-09-02 stage-46 완료 반영(v1.54) 시 · v1.51 = 2026-09-12 stage-47 편성 추기(v1.55) 시 · v1.52 = 2026-09-12 stage-47 완료 반영(v1.56) 시 · v1.53 = 2026-09-12 stage-48 편성 추기(v1.57) 시 · v1.54 = 2026-09-12 stage-48 완료 반영(v1.58) 시 · v1.55 = 2026-09-13 stage-49 편성 추기(v1.59) 시 · v1.56 = 2026-09-13 stage-49 완료 반영(v1.60) 시 · v1.57 = 2026-09-13 stage-50 편성 추기(v1.61) 시 · v1.58 = 2026-09-13 stage-50 완료 반영(v1.62) 시 · v1.59 = 2026-09-13 stage-51 편성 추기(v1.63) 시 · v1.60 = 2026-09-13 stage-51 완료 반영(v1.64) 시 · v1.61 = 2026-09-14 stage-52 편성 추기(v1.65) 시 · v1.62 = 2026-09-15 stage-52 완료 반영(v1.66) 시 · v1.63 = 2026-09-27 stage-53 편성 추기(v1.67) 시 · v1.64 = 2026-09-27 stage-53 완료 반영(v1.68) 시 · v1.65 = 2026-09-27 stage-54 편성 추기(v1.69) 시 · v1.66 = 2026-11-08 stage-55 편성 추기(v1.70) 시 · v1.67 = 2026-11-08 stage-55 완료 반영(v1.71) 시 · v1.68 = 2026-11-08 stage-56 편성 추기(v1.72) 시 · v1.69 = 2026-11-08 stage-56 완료 반영(v1.73) 시 · v1.70 = 2026-11-09 stage-57 편성 추기(v1.74) 시 · v1.71 = 2026-11-09 stage-57 완료 반영(v1.75) 시 · v1.72 = 2026-11-10 stage-58 편성 추기(v1.76) 시 밀려남. 위에는 현행 상태 줄 + 최근 3건(v1.75~v1.73)만 잔류.)
> (v1.73~v1.85 이력 원문도 같은 파일로 이관 — 2026-12-07 · 머리말에는 현재 판 + 직전 2건만 둔다 · 원문 이동만)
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
│  │                        # tag_rule_service.py, convert_service.py(M6), backup_service.py(M6),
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
