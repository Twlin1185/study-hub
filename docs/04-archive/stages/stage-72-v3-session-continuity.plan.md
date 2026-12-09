# Stage 72 — V3-08 세션 연속성: 풀이 세션 3종(퀴즈·모의고사·플래시카드) 새로고침·탭 폐기 복원 · 퀴즈 `returnTo` 복귀 · 결과 화면 다음 행동 · 복습·플래시카드 완료 화면 다음 행동 (v2.0.x · 핵심)

> 상태: **구현·검토 완료(2026-12-09) — PR-A #183 · PR-B #185 · PR-C·D 합본 #186 머지(전 PR CI 2잡 통과) · **검토 조건부 통과(치명 0 · 중요 0 · 경미 4 — 3건 같은 사이클 수정 · 1건 FB-60 등재 — §7.4)** · v2.09.1 발행(2026-12-09 · tag `v2.09.1` · 사용자 상시 위임) · 사용자 확인 2건(§5 10·11) 발행 시점 미실시 — 발행 뒤 확인** — 편성 2026-12-09 · 번호 72 · 선행 없음(V3-P2 = stage-71까지 완료 · v2.08.2 발행 대기와 무접촉 — 이 stage는 프론트 전용) · 진행 중 stage 0(stage-54 캡처는 착수 전 보류 그대로 — 무접촉) · **사용자 확정 대기 0**(§2의 UX 선택지 U1~U6은 권고안 확정 · **사후 확인** — 이견 시 해당 규약만 교체) · **사용자 확인 항목 2**(§5 — 폰 실기기 백그라운드 복귀 · PC 사용감).
> **버전 영향: 핵심**(CHANGELOG 머리 규약 ③ — "새 기능 표면"): 세션 복원(새로고침·탭 폐기 뒤 이어 풀기) · 퀴즈 종료 목적지 변경(`returnTo`) · 퀴즈 결과 화면의 새 버튼 2 · 복습·플래시카드 완료 화면의 새 버튼 — 사용자 체감이 큰 동작 변화. `v3.plan.md`가 V3-08을 "(핵심)"으로 명기 · 게이트 **G5** 담당. → 산출 버전 = 규약 ② MM+1·PP=1 = **v2.09.1 예정**(현재 `VERSION` 2.08.1 · stage-71 v2.08.2 발행 대기 — 핵심이라 어느 쪽이 먼저 발행돼도 2.09.1 · 완료·발행 순서로 확정 — 선점 없음). 단독 편성(동승 0). 마스터 §14 **M45** · §5 F 행 추가 없음(기존 퀴즈·모의고사·플래시카드 기능의 동작 확장 — stage-70/M44 선례) · §15 R 신설 0(DDL 0 — 리스크 정본 = `v3.plan.md` §8 **V-R3**).
> 생성 경위: `backlog.md` §1 **V3-P3**(정본 `v3.plan.md` §4 P3 **V3-08** — 게이트 **G5** · V3-10의 선행). 같은 행의 V3-09(D-V3 미확정)·V3-10(D-V1 미확정 · FB-39)·V3-11(이행 완료)은 이 stage가 아니다. FB·D 출처 없음(감사 기반 계획 단계).
> 정본 포인터: 범위·순서·DoD = `v3.plan.md` V3-08 · 게이트 = 같은 문서 §2 **G5** · 리스크 = §8 **V-R3** · 미검증 한계 = §7(실화면 실측 — 이 stage는 §2 A로 이행) · 화면·상태 계약 = 설계 `.screens.md` **§7 `[S72]`**(저장 스키마·복원 규칙 정본) + §5.6·§5.7·§5.12 `[S72]` · **DDL 0 · API 0 · 백엔드 0 · 신규 의존 0**(`zustand` ^5.0.14의 `persist` 미들웨어는 기존 패키지 내장 — D10/R40 무관) · 불변 규칙 1·2·5·9·10.

## 1. 범위 (코드 실측 2026-12-09 — `frontend/src` · origin/main `50341ff`)

`v3.plan.md` V3-08의 줄 번호(`QuizRun:130` · `ExamRun:85`)와 "시작 호출부 5곳"은 작성 시점 값 — **아래가 현행**이다.

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep·Read 근거 `파일:라인`) |
|---|---|---|---|
| **V3-08 ① 세션 복원**(backlog §1 V3-P3 · `v3.plan.md` V3-08 단계 1 · **G5**) | 기능(새 표면) | 스토어 3개에 `persist`(sessionStorage · 버전 키) · 타이머 복원 규칙 · idle 가드를 hydration 뒤 판정으로 | persist 사용 **0** — `stores/examSession.ts:81~82` 주석 "persist 없음(새로고침·이탈 시 세션이 사라진다…)". 스토어 = `quizSession.ts`(76줄 · `create` `:45`) · `examSession.ts`(133줄 · `:83`) · `flashcardSession.ts`(101줄 · `:64`). idle 가드 = `QuizRun.tsx:156~160`(`navigate('/quiz', {replace:true})`)·`:261` · `ExamRun.tsx:88~90`(`navigate('/exam', …)` · `allowLeaveRef` 가드)·`:218`. 플래시카드는 가드 대신 **마운트 시 시작·언마운트 시 리셋** = `Flashcards.tsx:73~78`(`status==='idle'`이면 `start(cards)`) · `:80~83`(`return () => reset()`) · 쿼리 결과 0건이면 세션보다 먼저 빈 화면 `:101~111`. `beforeunload` = `QuizRun.tsx:139~147` · `ExamRun.tsx:100~108`. 모의고사 뒤로가기 가드의 더미 히스토리 = `ExamRun.tsx:130~149`(진입 시 `pushState({examGuard:true})`) |
| **V3-08 ① 타이머 기준값** | 규약 확정 | 무엇이 시간의 기준인지 | 퀴즈 = `startedAt`(경과 표시 전용 — `QuizRun.tsx:268·280` · 서버 미전송) + `cardShownAt`(문항별 `time_spent` — `:284` → `attempts` 전송 → 일일 학습 시간 집계에 쓰인다). 모의고사 = `deadlineAt` **절대 시각**(`examSession.ts:115` · 남은 시간 `ExamRun.tsx:240`) · 0초 자동 제출 `:200~207` · 제출 `elapsed_seconds` = `now − startedAt`(`:185`)를 문항 수로 균등 배분해 `time_spent`로 전송(`:163~179`). 플래시카드 = 타이머 없음 |
| **V3-08 ① 저장 대상과 불변 1**(V-R3) | 규약 확정 | 저장소에 무엇이 들어가는가 | `QuizQuestion`(`api/types.ts:459~467`) = 7필드 · **정답·해설 없음**. `quizSession.answers[id].result` = `AttemptResponse`(`:491~499` — `answer`·`explanation`·`explanation_extra` · **제출 뒤 응답**). `ExamFlatItem`(`examSession.ts:7~17`) = 9필드 · 정답 없음 · `report` = `ExamSubmitResponse`(`types.ts:586~594` — 제출 뒤 정답·해설). `FlashcardCard`(`flashcardSession.ts:7~18`) = 큐 경로는 `answer`·`explanation`·`explanation_extra`를 실어 온다(`Flashcards.tsx:53~66` — `type === 'flashcard'` 필터 `:54`) · 범위 경로는 메타만(`:45~52` · `embedded:false`) |
| **V3-08 ② `returnTo`**(단계 2) | 기능 | 퀴즈 종료 목적지 = 출발 경로 | 종료 목적지 하드코딩 = `QuizRun.tsx:272`(결과 화면 [퀴즈 설정으로])·`:415`(중도 종료 확인). `start` 시그니처 = `quizSession.ts:24·48` `start(questions, mode, categoryId)`. **퀴즈 시작 호출부 = 7곳**(`v3.plan`의 "5곳"과 다름): `pages/Quiz.tsx:58` · `pages/ReviewNotes.tsx:61`(오답만)·`:210`(카드별 재도전) · `pages/Study.tsx:659`(`retryAllWrong` `:638`) · `pages/CurriculumDetail.tsx:124` · `components/WeaknessWidget.tsx:39` · `pages/ExamRun.tsx:567`(결과의 틀린 문제 재도전). 모의고사 시작 2곳(`pages/Exam.tsx:255` · `components/AppliedExamPanel.tsx:184`) · 플래시카드 시작 1곳(`Flashcards.tsx:75`) |
| **V3-08 ③ 결과 화면 다음 행동**(단계 3) | 기능 | `QuizSummary`에 "틀린 N문제 다시 풀기"·"오답노트" | `QuizSummary` = `QuizRun.tsx:423~479` — 버튼은 [퀴즈 설정으로] 1개(`:474`). 같은 동작의 전례 = 모의고사 결과 `ExamRun.tsx:555~573`(`sequential + document_ids`)·`:637~662`(재도전 · 오답노트 가기 · 설정으로) · 학습 `Study.tsx:638~665` |
| **V3-08 ④ 복습·플래시카드 종료**(단계 4) | 기능 | 완료 화면의 다음 행동 | 복습(`Review.tsx` — **스토어 아님 · 페이지 지역 상태** `:107~119`) 완료 화면 `ReviewSummary` `:527~627` = [이어하기로 계속](`:617~621`) + [홈으로](`:622`) · 중도 종료 `:300~303` → `/`. 플래시카드 완료 화면 `Flashcards.tsx:220~247` = [홈으로] 1개(`leaveHome` `:182~187`) · 중도 종료 `:305~314` → `/` · 빈 화면 `:123` → `/`. 진입점 = 홈 위젯(`components/home/TodayReviewWidget.tsx:15·18` · `DailyStartWidget.tsx:29`) + 셸 내비 "복습"(`components/Layout.tsx:30`) |
| **V3-08 ⑤ stage-58 새로고침 보류 정합**(단계 5) | 재검토(판정) | 보호 라우트 목록 | `hooks/useAppUpdate.ts:26` `DEFERRED_EXACT` = `/quiz/run`·`/exam/run`·`/review`·`/flashcards`·`/docs/new` · `:27` 패턴 3 · 판정 함수 `:29~32` |
| **V-R3 테스트 수단** | 검증 | "저장 스키마를 타입으로 고정 + 테스트"의 현실 형태 | `frontend/package.json` — 테스트 러너(vitest·jest) **없음**. 검증 = `npm run verify`(`scripts/verify.mjs` — `s*.mjs` 11개 순차 실행 · CI 프론트 잡 편입) · TS 소스 로드 = `jiti`(devDependencies · `scripts/s47-mark-escape.mjs:33~57` 전례) · `typecheck` = `tsc -b` · `lint:ci` = `oxlint --max-warnings 21` |

**백엔드·API 실측**: 이 stage가 쓰는 엔드포인트는 전부 기존 — `POST /api/quiz/session`(`document_ids` 지원 — 재도전) · `GET /api/study/continue`(`useContinueList` — `Review.tsx:544`) · `attempts` · `srs/*` · `exam/*`. **신규·변경 0 · 응답 스키마 0 · DDL 0 · settings 키 0.**

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · **사용자 확정 대기 0**)

### A. 실화면 실측의 자리 — 구현 첫 단계 B-0 (`v3.plan.md` §7 이행 방식)

`v3.plan.md` §7은 "V3-08~11 편성 전 사용자 기동 서버에서 PC·390px 실측"을 요구한다. 판정: **이 stage는 B-0(착수 실측·판정 — stage-71 선례)으로 이행한다.** 근거: V3-08은 G5 필수 단계이고 V3-10의 선행이라 P3 안에서 실측 결과로 순서가 바뀔 여지가 없다(실측의 목적 "우선순위 재확인"이 이 단계에는 해당 없음) · 편성 시점에 사용자 서버·브라우저가 꺼져 있다. B-0에서 §1의 전제(새로고침 유실 · 복귀 탭 수 · 종료 목적지)를 재현 기록하고, **전제와 다르면 구현 전에 멈추고 보고**한다. V3-09~11의 우선순위 재확인용 실측은 이 stage 범위가 아니다(그 편성 때).

### B. 저장소·키·버전

- 저장소 = **`sessionStorage`**(탭 단위). `localStorage` 불채택: 탭 사이에 세션이 공유돼 두 탭이 같은 세션을 이어 쓰고, 탭을 닫은 뒤에도 낡은 세션이 남는다. 탭 폐기·새로고침·브라우저의 탭 복원은 `sessionStorage`가 유지된다(= G5 대상). **탭을 닫으면 소멸**(의도 — §2 H).
- 키 3개 = `study-hub:session:quiz` · `study-hub:session:exam` · `study-hub:session:flashcard`(기존 `study-hub:reloaded-for-asset` 접두 관례) · `version: 1`.
- **버전 불일치·형태 손상 = 폐기**(초기 상태로 · 키 삭제 · 마이그레이션 함수 없음 — 세션은 일회성). 손상 판정 = 복원 함수가 필수 필드 타입·`currentIndex`/`index` 범위·`status` 어휘를 검사해 하나라도 어긋나면 `null`.
- **쓰기 실패(용량 초과 등) = 저장만 포기**하고 세션은 메모리로 계속(화면 오류 0 · `console.warn` 1회). 읽기 실패도 같다(`sessionStorage` 접근 예외 → 저장 없음으로 동작).
- `status === 'idle'`이면 저장하지 않는다(키 삭제 또는 초기 상태 — 구현 선택 · 복원 결과가 idle이면 됨).

### C. 저장 스키마 — 허용 필드 화이트리스트(정본 = 설계 `.screens.md` §7 `[S72]` · 여기는 구현 지시)

순수 모듈 `frontend/src/stores/sessionPersist.ts`(신규 — React·DOM import 0 · 타입 import만)에 **저장 타입 3개와 변환 함수**를 둔다. 스토어의 `partialize`/복원은 이 함수만 부른다. **객체 전개(`...state`·`...q`) 금지 — 필드를 하나씩 적는다**(서버 타입에 필드가 늘어도 저장소로 새지 않게).

| 스토어 | 저장하는 필드(전수) | 저장하지 않는 필드 |
|---|---|---|
| quiz | `status` · `mode` · `categoryId` · `returnTo`(§2 I) · `questions[]` = `document_id`·`doc_no`·`type`·`title`·`content`·`choices`·`difficulty`(7) · `currentIndex` · `answers{}` = `my_answer`·`time_spent`·`result`(= 서버 `AttemptResponse` 그대로) · `startedAt` · `finishedAt` | `cardShownAt`(복원 시 현재 시각으로 — §2 E) · `restored`(§2 G — 런타임 전용) · 액션 |
| exam | `status` · `items[]` = `document_id`·`doc_no`·`type`·`title`·`content`·`choices`·`difficulty`·`subject_category_id`·`subject_name`(9) · `subjectsMeta[]` · `currentIndex` · `answers{}`(내 답) · `cut` · `timeLimitMinutes` · `order` · `startedAt` · `deadlineAt` · `finishedAt` · `report`(= 서버 `ExamSubmitResponse` — 제출 뒤에만 non-null) · `applied` · `appliedRunCategoryId` | `restored` · 액션 |
| flashcard | `status` · `scope`(§2 F — 신규 필드 `number \| null`) · `cards[]` = `document_id`·`doc_no`·`type`·`title`·`embedded`·`content`·`answer`·`explanation`·`explanation_extra` · `index` · `results{}` · `pending` | `flipped`(복원 = 앞면) · `restored` · 액션 |

### D. 불변 규칙 1 판정(V-R3) — "채점 전 문항의 정답·해설이 저장소에 0"

- **규칙**: 서버가 아직 채점하지 않은 문항에 대해, 저장소 JSON 어디에도 그 문항의 정답·해설이 없다. 보장 수단 = ⓘ `questions[]`·`items[]`는 §2 C의 필드만(타입에 `answer`·`explanation` 키 없음 — 컴파일 타임 단언) ⓙ 정답이 실리는 자리는 **서버의 제출 후 응답**뿐(`answers[id].result` · `report`) — 답한 문항·제출한 시험에만 존재.
- **허용(훼손 아님)**: 답한 뒤 서버가 돌려준 `AttemptResponse` · 제출 뒤 `ExamSubmitResponse`를 저장한다 — 이미 화면에 공개된 값이고, 복원된 화면이 판정 줄·해설·결과 리포트를 다시 그리려면 필요하다(지우면 "답은 했는데 해설이 없는" 화면이 된다).
- **플래시카드 = 불변 1 범위 밖**: 뒷면(`answer`·`explanation`)은 채점 대상이 아니라 사용자가 스스로 판정하는 카드의 내용이고, `srs/today`가 본래 실어 준다(설계 §4.7). 단 스토어에 들어오는 카드는 `type === 'flashcard'`뿐이어야 한다(현행 필터 `Flashcards.tsx:54` · 범위 경로 `type:'flashcard'` 질의 `:35`) — 저장 변환 함수가 `type !== 'flashcard'`인 카드의 `answer`·`explanation`·`explanation_extra`를 떨어뜨린다(방어).
- **FB-39와 무관**: 답 전 문서 상세 조회(`QuizRun.tsx:164`)로 정답이 브라우저에 닿는 기존 경로는 D-V1 미확정(V3-10) — 이 stage는 그 경로를 넓히지도 닫지도 않는다. 조회 응답(TanStack Query 캐시)은 저장 대상이 아니다.

### E. 타이머 복원 규칙

| 값 | 복원 규칙 | 근거 |
|---|---|---|
| 퀴즈 `startedAt` | **절대 시각 그대로**(자리를 비운 시간도 경과에 포함) | 표시 전용(서버 미전송). 탭이 얼었다 깨어나는 현행 동작과 같다 — 회귀 0. 보정은 YAGNI(거슬리면 FB) |
| 퀴즈 `cardShownAt` | **저장하지 않고 복원 시각으로 재설정** | `time_spent`가 `attempts`로 가 일일 학습 시간 집계에 쓰인다 — 자리 비운 시간이 섞이면 통계가 오염된다(적게 세는 쪽이 안전) |
| 모의고사 `deadlineAt` | **절대 시각 그대로 — 자리를 비워도 시간은 흐른다**(U1) | 실제 시험과 같다 · G5 "남은 시간 유지" = 같은 마감 시각 유지 · 멈추는 방식은 새로고침으로 시간을 버는 구멍이 된다 |
| 모의고사 — **복원 시점에 이미 마감이 지난 경우** | **자동 제출하지 않는다 → 확인 창**(U2): 제목 "시험 시간이 끝났습니다" · 본문 "자리를 비운 사이 제한 시간이 지났습니다. 지금까지 고른 답(N/M문항)을 제출할까요?" · [제출하고 결과 보기](주) / [기록 없이 끝내기](→ `reset()` → `/exam`) · 닫기(Esc·바깥) 불가 — 둘 중 하나 | 종전에는 새로고침하면 세션이 사라져 이 경우가 없었다. 복원이 생기면 "어제 닫은 탭을 브라우저가 되살린 순간, 미응답 80문항이 오답으로 제출돼 오답노트 80건 + SM-2 갱신"이 **사용자 동작 없이** 일어난다 — 1회째 안 보이는 동작 금지. 화면이 살아 있는 채 0초에 도달하는 현행 자동 제출(설계 §5.12)은 **무변** |
| 모의고사 제출 `elapsed_seconds` | `min(now, deadlineAt) − startedAt`(상한 = 제한 시간) | 마감 뒤 확인 창에서 제출하면 `now − startedAt`이 수 시간이 돼 `time_spent` 균등 배분(→ 일일 학습 시간)이 오염된다. 마감 전 제출은 값 무변 |
| 플래시카드 | 타이머 없음 | — |

### F. hydration·가드

- `sessionStorage`는 동기라 zustand `persist` + `createJSONStorage`는 스토어 생성 시점에 동기 복원한다(첫 렌더 전) — **B-0 ①에서 설치본으로 확인**. 그래도 idle 가드(`QuizRun.tsx:156` · `ExamRun.tsx:88`)는 `persist.hasHydrated()`가 참일 때만 판정한다(비동기 저장소로 바뀌어도 "복원 전 idle → 설정 화면으로 튕김"이 생기지 않게).
- **모의고사 더미 히스토리 중복 금지**: 새로고침은 현재 히스토리 항목(= 더미)을 다시 연다. 복원 진입에서 `ExamRun.tsx:132`가 더미를 또 쌓으면 뒤로가기 확정의 `history.go(-2)`(`:157`)가 원래 `/exam/run` 항목에 떨어져 빈 화면이 된다. → **`window.history.state?.examGuard`가 이미 참이면 쌓지 않는다.** B-0 ④에서 새로고침 뒤 `history.state`를 실측해 전제를 확인한다(다르면 보고).
- **퀴즈 자동 다음**: 복원된 현재 문항이 "정답 + 자동 다음 on"이면 화면이 뜨자마자 다음 문항으로 넘어간다 → 복원 진입에서는 그 문항의 자동 다음을 끈다(`autoCancelledIndex` = 현재 인덱스 — S59 규약 L과 같은 수단 · 사용자가 [다음]).
- **플래시카드**: ⓘ `start(cards, scope)` — `scope` = `category_id` 또는 `null`(큐 모드). 복원된 세션의 `scope`가 현재 URL과 다르면 `reset()` 뒤 새로 시작(같은 탭에서 다른 범위 주소를 연 경우) ⓙ **렌더 순서 변경** — 복원된 세션(`status !== 'idle'` · `scope` 일치)이 있으면 쿼리 로딩·0건 분기(`:85~111`)보다 **먼저** `FlashcardSession`을 그린다(큐 모드에서 다 판정한 뒤 새로고침하면 `srs/today`가 0건이라 완료 화면 대신 빈 화면이 뜬다) ⓚ 언마운트 시 `reset()`(`:80~83`)은 유지 — 화면을 떠나면 세션 종료(종전 그대로) · 복원은 새로고침·탭 폐기에만 ⓛ `pending`(미전송 판정)이 저장되므로 복원 뒤 다음 판정·이탈에서 종전 경로로 전송된다(추가 전송 지점 0).

### G. 복원 안내 — 진행 화면 위 1줄(U3)

저장소에서 복원된 세션으로 화면이 열렸으면 진행 화면 머리(종료 버튼 줄 아래)에 **보조 글자 1줄**: 퀴즈 "풀던 퀴즈를 이어서 엽니다" · 모의고사 "응시 중이던 시험을 이어서 엽니다 — 남은 시간은 계속 흘렀습니다" · 플래시카드 "보던 카드부터 이어서 엽니다". 사용자의 첫 동작(답 선택·이동·뒤집기·판정)에서 사라진다. 완료·결과 화면 복원에는 표시하지 않는다(화면 자체가 결과). 구현 = 스토어의 런타임 전용 `restored: boolean`(저장 안 함 · 복원 콜백에서 `status === 'active'`일 때만 참 · `start()`와 상태를 바꾸는 액션에서 거짓). 토스트는 쓰지 않는다(V3-09 · D-V3). 색 = 토큰(`text-muted` — 불변 5). 전례 = 설계 §5.12 S22 "진행 중 작업을 복원했습니다" 소표기.

### H. `beforeunload` 유지 · stage-58 보호 라우트 목록 무변(`v3.plan.md` 단계 5 재검토 결과 · U4)

- **`beforeunload` 경고(퀴즈·모의고사)는 그대로 둔다**: 새로고침은 이제 복원되지만 **탭 닫기는 소멸**(§2 B)이고 브라우저는 둘을 구분해 주지 않는다. 앱 안 종료 확인 문구("지금 나가면 이번 세션 진행 상황이 사라집니다")도 명시 종료에는 여전히 참 — 무변.
- **`useAppUpdate.ts` `DEFERRED_EXACT`·패턴 = 무변**(코드 0 · 주석 1줄만 갱신). 근거: ⓘ `beforeunload`가 살아 있어 자동 `location.reload()`가 "사이트를 나가시겠습니까?" 창을 띄운다 ⓙ 새로고침은 전송 중인 답안 제출을 자를 수 있다 ⓚ 복원되는 것은 스토어뿐 — 페이지 지역 상태(틀린이유 선택 · 메모 입력 · 네비게이터)는 사라진다 ⓛ `/review`는 저장하지 않는다(§2 L). 보류의 비용(배너 + 이탈 뒤 새로고침)은 종전 그대로라 손해 0.

### I. `returnTo` — 퀴즈 종료 목적지 = 출발 경로

- 시그니처: `start(questions, mode, categoryId, returnTo?: string | null)`(4번째 선택 인자 · 기본 `null`). 상태 필드 `returnTo: string | null`(저장 대상).
- **종료 목적지 = `returnTo ?? '/quiz'`** — 결과 화면 종료(`QuizRun.tsx:272`)와 중도 종료 확인(`:415`) 둘 다. **세션이 없어 튕기는 idle 가드(`:158`)는 `/quiz` 그대로.**
- **검증**(순수 함수 `sanitizeReturnTo` — `sessionPersist.ts`): 문자열 · `/`로 시작 · `//`로 시작하지 않음 · `/quiz/run`이 아님 → 아니면 `null`. 시작 시와 복원 시 둘 다 통과시킨다.
- 호출부 값(7곳 — 값은 `useLocation()`의 `pathname + search`를 넘긴다 · 문자열 하드코딩 금지):

| 호출부 | `returnTo` | 종료 버튼 글자 |
|---|---|---|
| `Quiz.tsx:58`(퀴즈 설정) | 넘기지 않음(`null`) | 퀴즈 설정으로(종전) |
| `Study.tsx:659`(챕터 틀린 문제 재도전) | 현재 경로(`/study/<id>`) | 학습으로 돌아가기 |
| `ReviewNotes.tsx:61`·`:210`(오답만 · 카드별 재도전) | 현재 경로(`/review-notes` + 쿼리) | 오답노트로 돌아가기 |
| `CurriculumDetail.tsx:124` | 현재 경로 | 커리큘럼으로 돌아가기 |
| `WeaknessWidget.tsx:39`(홈 약점 위젯) | 현재 경로(`/`) | 홈으로 |
| `ExamRun.tsx:567`(모의고사 결과의 재도전) | `/exam/run`(결과 리포트가 `examSession`에 남아 있어 그 화면으로 복귀 · 세션이 없으면 그 화면의 idle 가드가 `/exam`으로) | 모의고사 결과로 돌아가기 |
| 그 밖의 경로 | — | 돌아가기 |

- 버튼 글자 = 목적지에서 파생하는 순수 함수 1개(`returnLabel(returnTo)` — 접두 일치: `null` · `/` · `/study/` · `/review-notes` · `/exam/run` · 커리큘럼 라우트 접두(B-0 ⑤에서 `App.tsx` 실측) · 그 밖). **목적지가 글자로 보여야 한다**(1회째 안 보이는 동작 금지).
- 모의고사·플래시카드·복습에는 `returnTo`를 두지 않는다(`v3.plan.md` 단계 2 = 퀴즈만 · 모의고사 종료 = `/exam` 종전).

### J. 퀴즈 결과 화면(`QuizSummary`)의 다음 행동(U5)

- 틀린 문항 N ≥ 1일 때 버튼 3개(위 → 아래 · 모바일 세로 · `sm` 이상 가로 — `ExamRun.tsx:637` 배치 전례): **[틀린 N문제 다시 풀기]**(주) · **[오답노트]**(보조 → `/review-notes`) · **[<돌아가기 글자>]**(보조 — §2 I). N = 0이면 [<돌아가기 글자>]만(주 · 종전 자리).
- **[틀린 N문제 다시 풀기]** = `POST /api/quiz/session` `{ mode:'sequential', count:N, document_ids:[틀린 문항], category_id: 세션의 categoryId(있으면) }`(설계 §5.8 관례 — `Study.tsx:651` · `ExamRun.tsx:559`와 같은 요청) → 성공 시 `start(items, 'sequential', categoryId, 현재 returnTo 승계)` — 같은 `/quiz/run`에서 새 세션이 열린다(이동 0). 0문항 응답·실패 = 버튼 아래 오류 1줄(`ExamRun.tsx:563~570` 문구 관례) · 전송 중 버튼 비활성(중복 시작 방지).
- **[오답노트]** = 이동만(세션 리셋 없음 — 모의고사 결과의 [오답노트 가기]와 같다 · 뒤로가기로 결과 화면 복귀 가능). 돌아가기 목적지가 `/review-notes…`이면 이 버튼은 그리지 않는다(같은 곳 2개 방지).
- 버튼은 `components/ui`의 `Button`으로(신규 색 0 — 불변 5). **기존 3곳(`Study`·`ExamRun`·`ReviewNotes`)의 재도전 코드를 공용 훅으로 묶지 않는다**(V3-10 — §4).

### K. 복습·플래시카드 종료(`v3.plan.md` 단계 4 해석 · U6)

| 화면 | 종전 | 이 stage |
|---|---|---|
| 복습 완료(`ReviewSummary`) | [이어하기로 계속](있을 때) · [홈으로] | + **[오답노트]**(이번 세션에서 틀린 문제 ≥ 1일 때만 — `quizAnswers` 중 `is_correct === false` · 보조 · → `/review-notes`). 순서 = 이어하기 → 오답노트 → 홈으로. 이탈은 전부 기존 `leave(to)` 경유(미전송 판정 확정) |
| 플래시카드 완료 | [마지막 판정 되돌리기] · [홈으로] | + **[이어하기로 계속 ▶]**(`useContinueList` 첫 카드 → `/study/<category_id>` — 복습 완료 화면과 같은 규칙·같은 글자 · 있을 때 주 버튼, [홈으로]는 보조). 이탈은 기존 `leaveHome`과 같은 확정 전송 경유(목적지만 인자로) |
| 플래시카드 완료 — **[오답노트]는 두지 않는다** | — | `v3.plan.md` 문구("오답노트 · 이어서 학습")와의 편차: 플래시카드 판정(`srs/answer`)은 풀이 기록·오답노트를 만들지 않는다 — 갈 곳에 이번 세션의 흔적이 없다 |
| 복습·플래시카드 **중도 종료**(`Review.tsx:300~303` · `Flashcards.tsx:305~314`) · 빈 화면 [홈으로] | → `/` | **무변**(→ `/`). 진입점이 홈 위젯 2 + 셸 내비라 `/`가 곧 "온 곳"이고, 중간 요약 화면을 끼우면 그만두는 길이 1탭 늘어난다 |

### L. 복습(`Review.tsx`)은 저장하지 않는다

세션이 페이지 지역 상태(신규 스토어 도입 회피 — `Review.tsx:53` 주석)이고, **서버 큐가 곧 진행 상태**다: 답한 문제·전송된 판정은 `srs/today`에서 빠지므로 새로고침하면 남은 항목부터 다시 시작한다(잃는 것 = 완료 화면 집계 · 미전송 판정 최대 1건 — 그 카드가 한 번 더 나온다). B-0 ②에서 재현 확인 — "남은 항목부터"가 아니면(처음부터 다시 · 답한 문제 재등장) **구현 전 보고**. 스토어 신설·저장은 이 stage에서 하지 않는다(§4).

### M. V-R3 검증 형태 — 타입 + 스크립트(테스트 러너 신설 없음)

- **타입**: `sessionPersist.ts`의 저장 타입 3개가 §2 C의 필드를 그대로 적는다 + 컴파일 타임 단언(저장 문항 타입에 `answer`·`explanation`·`explanation_extra` 키가 있으면 `tsc` 실패 — 조건부 타입 1줄).
- **스크립트** `frontend/scripts/s72-session-persist.mjs`(신규 — `jiti`로 `sessionPersist.ts` 로드 · DOM 불요 · `verify.mjs` `SCRIPTS`에 추가해 11 → 12 · CI 프론트 잡 자동 편입). 단언: ⓐ 세 저장 결과의 **키 집합이 §2 C와 정확히 일치**(문항·카드 원소 포함) ⓑ 입력 문항·시험 문항에 `answer`·`explanation`·`explanation_extra`·임의 키를 **주입해도** 저장 결과에 없다 ⓒ 미답 문항 id에 대해 저장 JSON 문자열에 주입한 정답 표식 문자열이 0회 ⓓ `type !== 'flashcard'` 카드의 뒷면 3필드 탈락 ⓔ `cardShownAt`·`flipped`·`restored` 미저장 ⓕ 버전 불일치·필수 필드 누락·인덱스 범위 밖·`status` 어휘 밖 → 복원 `null` ⓖ 왕복(저장 → 복원)이 저장 필드에서 동치 ⓗ `sanitizeReturnTo` 표(정상 4 · 거부 `//x`·`http://x`·`quiz`·`/quiz/run`·비문자열) ⓘ `returnLabel` 표(§2 I 7행) ⓙ 마감 판정·`elapsed` 상한 순수 함수(§2 E — 마감 전·정각·후).
- 테스트 러너(vitest 등) 도입은 하지 않는다(신규 의존 0 · V3-P4 소관).

### N. UX 선택지 — 권고안 확정(사후 확인 · 이견 시 해당 규약만 교체)

| # | 질문 | 선택지 | 확정(권고) | 근거 | 교체 범위 |
|---|---|---|---|---|---|
| U1 | 모의고사 타이머는 자리를 비운 동안 | ⓐ 흐른다(절대 마감) ⓑ 멈춘다 | **ⓐ** | 실제 시험 규칙 · G5 문구 · ⓑ는 새로고침으로 시간 벌기 | §2 E 3행 |
| U2 | 마감이 지난 뒤 복원되면 | ⓐ 즉시 자동 제출 ⓑ 확인 창(제출 / 기록 없이 끝내기) | **ⓑ** | 사용자 동작 없는 대량 오답 기록 방지 | §2 E 4행 |
| U3 | 복원됐다는 표시 | ⓐ 없음 ⓑ 머리 1줄(첫 동작에 사라짐) ⓒ 확인 창("이어서 / 새로") | **ⓑ** | 1회째 보이는 동작 · ⓒ는 매번 1탭 추가 | §2 G |
| U4 | 새로고침·닫기 브라우저 경고 | ⓐ 유지 ⓑ 제거 | **ⓐ** | 탭 닫기는 여전히 소멸 | §2 H |
| U5 | 퀴즈 결과 화면의 주 버튼(틀린 문제 있을 때) | ⓐ 틀린 문제 다시 풀기 ⓑ 돌아가기 | **ⓐ** | 모의고사 결과와 같은 위계(`ExamRun.tsx:639~646`) · 학습 루프의 다음 행동 | §2 J |
| U6 | 복습·플래시카드 중도 종료 | ⓐ 홈으로(종전) ⓑ 중간 요약 화면 | **ⓐ** | 출발지가 홈 · 탭 수 증가 0 | §2 K 4행 |

### O. PR 구성·게이트

| PR | 내용 | 게이트 |
|---|---|---|
| (B-0) | 착수 실측·판정 — 코드 0 · 기록은 §7.1(PR-A에 실어 커밋) | 전제 불일치 시 정지·보고 |
| **PR-A** | `sessionPersist.ts` + `s72` 스크립트 + `verify.mjs` 등록 · 퀴즈·모의고사 스토어 `persist` · idle 가드 · 더미 히스토리 · 마감 뒤 확인 창 · `elapsed` 상한 · 복원 안내 · 자동 다음 억제 | **G5 실행 검증**(V-3 ⓐ~ⓔ) |
| **PR-B** | 플래시카드 스토어 `persist` · `scope` · 렌더 순서 | V-3 ⓕⓖ |
| **PR-C** | `returnTo`(스토어 필드 · 호출부 7 · 종료 2곳 · 글자) + `QuizSummary` 다음 행동 | V-3 ⓗ~ⓙ |
| **PR-D** | 복습·플래시카드 완료 화면 버튼 · `useAppUpdate.ts` 주석 | V-3 ⓚⓛ |
| **PR-E** | 문서(D 묶음) · 매뉴얼 | backlog-scan PASS |

각 프론트 PR 공통 게이트 = `npm run typecheck` · `npm run lint:ci`(경고 21 이하 — 증가 0) · `npm run verify`(12/12) · `npm run build` 성공 + `frontend/dist` 갱신 커밋(기존 관례 — CI dist 신선도) · `scripts/invariant-scan.ps1` PASS. PR-A가 크면 "순수 모듈 + 스크립트"를 먼저 떼어도 된다(같은 stage).

## 3. 체크리스트

### 묶음 B — 백엔드: 변경 0 (B-0 = 착수 실측 · 메인 세션 또는 `browser-debugger`)

- [x] **B-0 착수 실측·판정**(코드 0 · 결과를 §7.1에 · 전제와 다르면 **구현 전 보고**). 서버 규칙: 격리 워크트리 + **사본 또는 빈 DB**(실제 `study.db`를 보는 두 번째 프로세스 금지 — 기동 복구가 사용자 잡을 건드린다 · stage-70 §2) · 임시 포트(8000 금지) · 종료 + 리스너 부재 확인 · 프로세스 일괄 종료(`taskkill /IM` 류) 금지.
  - ① `node_modules/zustand/package.json` 설치 버전 · `persist` + `createJSONStorage(() => sessionStorage)`의 동기 복원 여부 · `setItem` 예외가 호출자로 전파되는지(§2 B 래퍼 필요 범위 확정).
  - ② 현행 재현(PC 폭 + 390px): 퀴즈 진행 중 새로고침 → 어디로 가는가 · 모의고사 진행 중 새로고침 · 플래시카드(큐·범위) 새로고침 · **복습 새로고침 → 남은 항목부터인가**(§2 L) · 각 화면의 종료 목적지 · 학습 챕터의 [틀린 문제 다시 풀기] → 결과 → 챕터 복귀까지의 탭 수(`v3.plan`의 "3탭").
  - ③ 저장 크기: 문항 수가 가장 많은 시험 구성 1개의 `JSON.stringify` 길이(진행 중 · 제출 뒤 `report` 포함) — **2MB 초과면 보고**(`report` 저장 제외로 축소 판정).
  - ④ 모의고사 진행 중 새로고침 전·후 `history.length`·`history.state`(§2 F 더미 히스토리 전제).
  - ⑤ Grep 재확인: 퀴즈 `start(` 호출부 7 · 모의고사 2 · 플래시카드 1(§1과 다르면 표 갱신) · 커리큘럼 라우트 접두(`App.tsx`) · 학습 화면 재진입 시 첫 화면(복귀 뒤 사용자가 보는 것 — 기록만).
  - ⑥ `jiti`로 `stores/*.ts`(타입 import만 있는 순수 모듈) 로드 가능 확인 → `s72` 스크립트 형태 확정.
  - ⑦ (가능하면) 데스크톱 Chrome의 탭 폐기(`chrome://discards`) 뒤 `sessionStorage` 유지 확인 — 폰 실기기 확인(§5)의 사전 근거. 불가면 "미실측"으로 기록.
- [x] B-1 백엔드 무변 확인 — 구현 PR 전체에서 `backend/**`·`alembic/**`·`prompts/**` diff 0.

### 묶음 F — 프론트(frontend-dev · 수정은 Edit 도구로)

**PR-A 퀴즈·모의고사 복원**
- [x] F-1 `stores/sessionPersist.ts` 신설 — 저장 타입 3 · 버전 상수 · 키 3 · 저장 변환 3(필드 명시 — 전개 금지) · 복원 검증 3(§2 B — 실패 시 `null`) · `sanitizeReturnTo` · `returnLabel` · 마감 판정·`elapsed` 상한 순수 함수 · 안전 저장소 래퍼(읽기·쓰기 예외 흡수 + `console.warn` 1회) · 컴파일 타임 단언(§2 M). React·DOM 최상위 import 0.
- [x] F-2 `scripts/s72-session-persist.mjs` 신설(§2 M ⓐ~ⓙ) + `scripts/verify.mjs` `SCRIPTS`에 추가.
- [x] F-3 `stores/quizSession.ts` — `persist` 적용(키·버전·`partialize`·복원 = F-1 함수) · `returnTo` 필드와 `start` 4번째 인자(값 사용은 PR-C — 필드·저장만 먼저) · `restored` 런타임 필드 · 복원 시 `cardShownAt = Date.now()`(active일 때) · 머리 주석 갱신.
- [x] F-4 `stores/examSession.ts` — `persist` 적용 · `restored` · `:81~82` 주석("persist 없음…") 갱신.
- [x] F-5 `pages/QuizRun.tsx` — idle 가드 2곳을 hydration 뒤 판정으로 · 복원 안내 1줄(§2 G) · 복원 진입 시 현재 문항 자동 다음 억제(§2 F).
- [x] F-6 `pages/ExamRun.tsx` — idle 가드 hydration 뒤 판정 · 더미 히스토리 중복 금지(`history.state?.examGuard`) · **마감 뒤 복원 확인 창**(§2 E — 그 동안 자동 제출 효과 `:200~207` 미발동 · [제출하고 결과 보기] = 기존 `doSubmit` · [기록 없이 끝내기] = `allowLeaveRef` 경로로 `reset()` → `/exam` · Esc·바깥 닫기 불가) · `doSubmit`의 `elapsedSeconds` 상한(§2 E) · 복원 안내 1줄. 화면이 살아 있는 채 0초 도달 = 자동 제출 무변.

**PR-B 플래시카드 복원**
- [x] F-7 `stores/flashcardSession.ts` — `scope` 필드 · `start(cards, scope)` · `persist` 적용 · `restored` · 판정·뒤집기 액션에서 `restored` 해제.
- [x] F-8 `pages/Flashcards.tsx` — `start(cards, categoryId)` · 복원 세션 `scope` 불일치 시 `reset()` 뒤 새 시작 · 렌더 순서(복원 세션 우선 — §2 F ⓙ) · 언마운트 `reset()` 유지 · 복원 안내 1줄.

**PR-C `returnTo` + 퀴즈 결과 화면**
- [x] F-9 호출부 6곳에 `returnTo` 전달(§2 I 표 — `Study.tsx:659` · `ReviewNotes.tsx:61`·`:210` · `CurriculumDetail.tsx:124` · `WeaknessWidget.tsx:39` · `ExamRun.tsx:567`) · `Quiz.tsx:58`은 무변. 그 밖의 줄(요청 본문·오류 처리)은 건드리지 않는다.
- [x] F-10 `QuizRun.tsx` 종료 2곳(`:272`·`:415`) → `returnTo ?? '/quiz'` · 결과 화면 종료 버튼 글자 = `returnLabel`.
- [x] F-11 `QuizSummary` — [틀린 N문제 다시 풀기]·[오답노트](§2 J — 표시 조건 · 요청 본문 · `returnTo` 승계 · 오류 1줄 · 전송 중 비활성 · `Button` 부품).

**PR-D 복습·플래시카드 완료 화면**
- [x] F-12 `Review.tsx` `ReviewSummary` — [오답노트](§2 K 1행 · 기존 `leave(to)` 경유).
- [x] F-13 `Flashcards.tsx` 완료 화면 — [이어하기로 계속 ▶](§2 K 2행 · `leaveHome`을 목적지 인자를 받는 형태로 — 확정 전송 순서 무변).
- [x] F-14 `hooks/useAppUpdate.ts` — 목록 무변 · `:24~25` 주석에 "세션은 복원되지만 보류 유지(stage-72 §2 H)" 1구.

### 묶음 V — 검증(메인 세션 · 브라우저 왕복은 `browser-debugger` 위임 가능)

- [x] V-1 PR마다: `npm run typecheck` · `npm run lint:ci` · `npm run verify`(12/12 — `s72` PASS) · `npm run build`(성공/실패만) · `scripts/invariant-scan.ps1` PASS(신규 위반 0 — 색 하드코딩 포함).
- [x] V-2 불변 1 정적 확인: `sessionPersist.ts` 밖에서 `sessionStorage`의 세션 키 3개를 쓰는 코드 0(Grep `study-hub:session:`) · 스토어 3개의 `partialize`가 F-1 함수만 호출 · 저장 변환 함수에 객체 전개 0.
- [x] V-3 브라우저 스모크(B-0과 같은 서버 규칙 · PC 폭 + 390px · 결과를 §7에 표로):
  - ⓐ **G5**: 모의고사 진행 중(답 3개 이상 · 다른 문항으로 이동) 새로고침 → 같은 문항·답안 유지 · 남은 시간이 새로고침 전 마감 시각 기준으로 이어짐(초 단위 대조) · 복원 안내 1줄 → 첫 동작에 사라짐.
  - ⓑ 저장소 확인: 진행 중 `sessionStorage['study-hub:session:exam']`·`…:quiz` 문자열에 `"answer"`·`"explanation"` 키가 **미답 문항에 대해 0**(퀴즈는 답한 문항의 `result` 안에만 · 시험은 제출 전 0회).
  - ⓒ 모의고사 마감 뒤 복원: 저장소의 `deadlineAt`을 과거로 고친 뒤 새로고침 → 자동 제출 **없음** + 확인 창 → [기록 없이 끝내기] = `/exam` · 서버 `attempts` 증가 0 / [제출하고 결과 보기] = 결과 화면 · `elapsed_seconds` ≤ 제한 시간.
  - ⓓ 모의고사 새로고침 뒤 뒤로가기 → 이탈 확인 창 → 확정 시 빈 화면 없이 이전 화면 · 결과 화면에서 새로고침 → 결과 유지.
  - ⓔ 퀴즈: 답한 문항(해설 표시 중)에서 새로고침 → 판정 줄·해설 유지 · 자동 다음 on이어도 넘어가지 않음 · 미답 문항에서 새로고침 → 그 문항 · 제출 `time_spent`가 새로고침 이후 시간만(네트워크 요청 본문) · 결과 화면 새로고침 → 결과 유지 · 저장소를 지우고 `/quiz/run` 진입 → `/quiz`.
  - ⓕ 플래시카드(범위): 3장 판정 뒤 새로고침 → 4번째 카드 앞면 · 완료 화면 집계 유지 · 판정한 카드에 `srs/answer` 중복 전송 0(네트워크).
  - ⓖ 플래시카드(큐): 전부 판정 → 완료 화면에서 새로고침 → **완료 화면**(빈 화면 아님) · 다른 범위 주소를 같은 탭에서 열면 새 세션 · 화면을 떠났다 돌아오면 새 세션(종전).
  - ⓗ `returnTo`: 호출부 6곳 각각 시작 → 결과 화면 종료 버튼 글자·목적지 일치 · 중도 종료도 같은 목적지 · `Quiz.tsx` 시작 = `/quiz`.
  - ⓘ 학습 챕터 [틀린 문제 다시 풀기] → 결과 → 종료 = 챕터 화면(탭 수를 B-0 ②와 대조 기록).
  - ⓙ `QuizSummary`: 틀린 2문제 → [틀린 2문제 다시 풀기] → 2문항 세션 → 결과 → 종료 목적지 승계 · [오답노트] 이동 뒤 뒤로가기 = 결과 화면 · 전부 정답이면 버튼 1개 · 오답노트에서 시작한 세션은 [오답노트] 버튼 없음.
  - ⓚ 복습 완료: 틀린 문제 있을 때만 [오답노트] · 이동 시 미전송 판정 전송(네트워크 1건). 복습 중 새로고침 = 남은 항목부터(종전 동작 기록).
  - ⓛ 플래시카드 완료: [이어하기로 계속 ▶] 이동 시 미전송 판정 전송 · 이어할 분류가 없으면 [홈으로]만.
  - ⓜ 저장 실패 내성: `sessionStorage.setItem`을 예외를 던지게 바꾼 뒤(콘솔) 퀴즈 진행 → 화면 정상 · 경고 1회.
  - ⓝ 3테마(시험지·독서실·다크)에서 복원 안내 줄·확인 창·새 버튼 대비 육안 확인(테마는 설정 토글로만).
- [x] V-4 `stage-reviewer` 검토(Opus) — 중점: 불변 1(§2 D) · 미전송 판정의 중복·누락 전송 0 · `time_spent` 오염 0 · 모의고사 히스토리 가드 · §4 준수.

### 묶음 D — 문서(PR-E)

- [x] D-1 이 문서 체크박스 `[x]` · §7 완료 기록(B-0 실측 · PR별 요약 · V-3 표 · 검토 결과 · 편차).
- [x] D-2 설계 `.screens.md` §7·§5.6·§5.7·§5.12 `[S72]`의 "착수 전" → "구현 실측 확정" + 편차(판번 +1 · 머리말 회전 — 넘치는 줄은 `docs/04-archive/design-changelog.md`로 원문 이동).
- [x] D-3 `docs/manual/user-manual.html` — 퀴즈·모의고사·플래시카드 절에 "새로고침해도 이어서" · 모의고사 "시간은 계속 흐름 · 마감 뒤에는 확인 창" · 퀴즈 결과 화면 버튼 · 복귀 목적지.
- [x] D-4 §6 완료 절차 전건(CHANGELOG · stage-index · backlog · `v3.plan.md` · 마스터 M45).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **FB-39 / D-V1**(답 전 문서 상세 조회로 정답이 브라우저에 닿는 경로) — V3-10. `QuizRun.tsx:164`의 조회를 바꾸지 않는다.
- **V3-10 소관 전부** — 풀이 화면 5벌의 부품 수렴(`QuestionCard`) · 단축키 통일·신설(`ExamRun` 키보드 선택 포함) · `?` 도움말 · 중복 제출 가드의 공용 훅화 · **`useRevealOnAnswer` 3벌 공용화**(FB-46 ⑦) · 재도전 코드 3곳(`Study`·`ExamRun`·`ReviewNotes`)의 공용 훅화.
- **V3-09 소관** — 전역 토스트(D-V3) · `RouteErrorBoundary` · `errMsg` 통합 · 답안 제출 실패 표시 개선. 복원 안내는 화면 안 1줄로만.
- **FB-34**(adopt 엔드포인트 퇴역) — 조건(사용자 기기 전부 `/import` 1회 접속)을 이 편성에서 확인할 수 없다 → V3-14. "다음 핵심 stage 동승" 의무는 조건 미충족으로 이월.
- **복습(`Review.tsx`) 세션의 스토어화·저장**(§2 L) · 복습·플래시카드·모의고사의 `returnTo` · 복습·플래시카드 중도 종료 목적지 변경 · 플래시카드 "모른다 N장 다시 보기".
- **타이머 재설계** — 모의고사 일시정지·시간 연장 · 퀴즈 경과 시간에서 자리 비운 시간 빼기 · 화면이 살아 있는 채 0초 도달 시의 자동 제출 변경.
- **`localStorage`·서버 저장으로의 세션 영속**(탭을 닫아도 남는 세션 · 기기 간 이어 풀기) · 여러 탭 사이 세션 동기화 · 탭 복제 시 중복 제출 방지.
- **`beforeunload` 제거 · `useAppUpdate.ts` 보호 라우트 목록 변경**(§2 H — 주석만).
- 백엔드 · DDL · Alembic · API · 응답 스키마 · settings 키 · **신규 의존**(테스트 러너 포함) · `components/ui` 부품 신설·variant 추가 · 손대는 화면의 그 밖 부품 치환·터치 타깃 정비(FB-46 ①).
- `CLAUDE.md`(발행 시 버전 줄만) · stage-54 캡처 지시서 · V3-09~11의 실화면 우선순위 실측.

## 5. DoD

**실행 검증**

1. **G5(자동 검증분)**: V-3 ⓐ 통과 — 모의고사 진행 중 새로고침 뒤 문항 위치·답안·마감 시각 유지(PC 폭 + 390px).
2. **불변 1(V-R3)**: `s72` 스크립트 ⓐ~ⓙ 전건 통과 + V-2 정적 확인 + V-3 ⓑ(실제 저장소 문자열) — 미답 문항의 정답·해설 0.
3. 퀴즈·플래시카드 복원: V-3 ⓔⓕⓖ 통과 · `time_spent` 오염 0 · `srs/answer` 중복·누락 전송 0.
4. 마감 뒤 복원: V-3 ⓒ 통과 — 사용자 동작 없는 제출 0 · `elapsed_seconds` 상한.
5. `returnTo`·결과 화면: V-3 ⓗⓘⓙ 통과 — 호출부 7곳의 종료 목적지·버튼 글자가 §2 I 표와 일치 · 챕터 재도전 뒤 복귀 탭 수가 B-0 대비 감소(수치 기록). ← 실측: **챕터 복귀 4클릭 이상 → 1클릭**(§7.3 ⓘ).
6. 복습·플래시카드 완료 화면: V-3 ⓚⓛ 통과.
7. 회귀 0: 모의고사 뒤로가기·링크 이탈 가드(V-3 ⓓ) · 화면이 살아 있는 채 0초 자동 제출 · 플래시카드 undo · 복습 흐름이 종전과 같다.
8. 게이트: `typecheck` · `lint:ci`(경고 증가 0) · `verify` 12/12 · `build` · `invariant-scan` PASS · CI 2잡 전 PR 통과 · `backend/**` diff 0 · 신규 의존 0(`package.json` dependencies·devDependencies diff 0).
9. `stage-reviewer` 검토 통과(치명 0 · 중요 0 또는 같은 사이클 수정).

**사용자 확인**

10. **폰 실기기 백그라운드 복귀(G5 판정 절차의 나머지)**: 폰에서 모의고사 응시 중 다른 앱으로 나갔다가(탭이 폐기될 만큼 — 다른 앱 여러 개 사용 또는 수 분 뒤) 돌아옴 → 답안·남은 시간 유지. 퀴즈·플래시카드도 같은 방법으로 1회.
11. PC 사용감: 복원 안내 1줄의 문구·자리 · 퀴즈 결과 화면 버튼 위계(U5) · 마감 뒤 확인 창 문구(U2) · 모의고사 시간이 흐르는 방식(U1) — 이견은 §2 N의 해당 행만 교체(후속 사소 stage 또는 FB).

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.09.1(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정 — 규약 ② · 선점 없음). 사용자 말로: 새로고침·탭 폐기 뒤 이어 풀기 · 모의고사 시간 규칙(U1·U2) · 퀴즈가 온 곳으로 돌아감 · 결과 화면의 새 버튼.
2. `VERSION` · tag · `CLAUDE.md` 머리 버전 줄("다음" 문구의 V3-08 → 다음 단계)은 발행 시(release PR)에만. 사용자 확인 10·11은 게이트로 기재하되 발행 시점 판정은 발행 관례를 따른다.
3. `docs/01-plan/stage-index.md` 72행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **V3-P3 행은 종결하지 않는다**(09·10·11 잔여): 상태를 `미편성`으로 되돌리고 비고 머리를 "08 완료(stage-72 · 날짜) · 09~11 잔여"로(행의 상태·비고만 — 경과 서사 금지) · `scripts/backlog-scan.ps1` PASS 확인. 범위 밖 발견은 `/backlog`로 새 FB(이 문서에 구현 추가 금지).
5. 출처 추기 — `v3.plan.md` V3-08 절 `- **← 완료(날짜): stage-72** — …`(실측 요약 · DoD 해석 · 편차) · §2 **G5** 행 충족 표기(자동 검증분 / 폰 실기기 확인 상태 구분) · §8 **V-R3** 종결 여부 판정(스크립트·타입으로 닫혔으면 종결 표기) · §7 실화면 실측 항목에 "V3-08분 = stage-72 B-0에서 이행" 1구.
6. 마스터 계획 §14 **M45 ✅**(완료 요약 · 판번 +1 · 머리말 회전).
7. 설계 = D-2(`[S72]` 실측 확정).
8. 매뉴얼 = **갱신 필요**(D-3).
9. 다음 = `backlog.md`에서 고른다 — V3-10은 이 stage의 스토어 구조 확정이 선행 조건이었으므로 D-V1 확정 시 편성 가능 · V3-09는 D-V3 확정 선행 · V3-P4 이후는 등록부의 편성 조건대로.

## 7. 완료 기록

### 7.1 B-0 착수 실측·판정 (2026-12-09 — 임시 서버 `127.0.0.1:8765` · 워크트리 사본 DB · PC 폭 1323px + 390px iframe) — **전제 일치 · 구현 진행**

| 항목 | 결과 |
|---|---|
| ① zustand | 설치본 **5.0.14**. `persist` + 동기 저장소 = 스토어 생성 시점 **동기 복원**(`toThenable` 동기 실행). **`setItem` 예외는 `set()`을 부른 액션까지 전파**되고, `createJSONStorage`의 `getItem` 파싱 예외는 hydrate를 catch로 빠뜨려 `hasHydrated()`가 거짓으로 남는다 → **자체 `PersistStorage` 래퍼 필수**(읽기·파싱·버전·형태 검증을 `getItem` 안에서 — 예외 0 · `setItem` 예외 흡수) |
| ② 퀴즈 새로고침 | 2/15(순차)에서 새로고침 → `/quiz` 설정 화면(진행 소멸 · `/quiz/run`을 replace) · 390px 동일. 브라우저 "사이트를 나가시겠습니까?" 창이 뜬다(beforeunload) |
| ② 모의고사 새로고침 | 214문항 · 답 3 + 7번 이동 → `/exam` 설정 화면(진행 소멸) · 390px(34문항) 동일 |
| ② 플래시카드(범위) | 4장 중 3장 판정 뒤 새로고침 → "0/4" 첫 카드부터(beforeunload 없음). **큐 모드 = 미실측**(사본 DB의 `srs/today` 0건 — 코드상 마운트 시 `start` · 언마운트 시 `reset`) |
| ② 복습 새로고침(§2 L) | **B-0 미실측**(큐 0건) → 사본 DB의 `srs_cards.due_date`를 오늘로 고쳐 V-3 ⓚ에서 확인 |
| ② 종료 목적지 | 퀴즈 중도 종료·결과 [퀴즈 설정으로] = `/quiz`(**학습 챕터 재도전으로 시작해도 `/quiz`**) · 모의고사 결과 [모의고사 설정으로] = `/exam` · 플래시카드 중도 [종료]·완료 [홈으로] = `/` |
| ② 챕터 재도전 복귀 | `/study/3` [틀린 문제 다시 풀기] → `/quiz/run` → 결과 화면에는 [퀴즈 설정으로]뿐(→ `/quiz`) · 챕터로 가는 버튼 0. **UI로 챕터까지 = 최소 4클릭**([퀴즈 설정으로] → 커리큘럼 → 카드 → 챕터 · `v3.plan`의 "3탭"보다 많다) 또는 브라우저 뒤로가기 2회. 재진입 첫 화면 = 그 챕터의 첫 단계(진행 미복원) |
| ③ 저장 크기 | 214문항(문항 수 최대 구성): `exam/session` 응답 69,268자 · 제출 응답(report) 64,077자 → 진행 중 ≈ 70KB · 제출 뒤 ≈ 135KB — **2MB 기준 한참 아래**(`report` 저장 유지) |
| ④ 히스토리 | `/exam/run` 진입 직후 `history.state = {"examGuard":true}` · `pushState({examGuard:true})` 뒤 `location.reload()` → `history.length` 불변 · state = `{examGuard:true, idx:0}`(**`examGuard` 유지** — react-router가 `idx`만 추가) → §2 F "이미 참이면 쌓지 않는다" 전제 성립 |
| ⑤ 호출부 | 퀴즈 `start(` 7 · 모의고사 2 · 플래시카드 1 — §1과 일치 · 커리큘럼 라우트 = `/curriculum` · `/curriculum/:id` |
| ⑥ jiti | `sessionPersist.ts`(타입 import만) 로드 가능 — `s72` 스크립트가 그 형태 |
| ⑦ 탭 폐기 | `sessionStorage`는 새로고침 뒤 유지 확인 · `chrome://discards`는 자동화 도구가 내부 URL을 거부 → **미실측**(§5 사용자 확인 10이 담당) |

부수 관찰(범위 밖 — 기록만): 퀴즈 랜덤 모드·일부 챕터에 보기 없는 주관식 문항이 섞이면 답할 UI가 없어 진행이 막힌다(사본 DB 실측). → §7.6 FB-60ⓔ로 등재.

### 7.2 PR별 요약 (전부 main 머지 · PR마다 CI 2잡 통과)

| PR | 내용 | 게이트 |
|---|---|---|
| **PR-A #183** | 신규 `frontend/src/stores/sessionPersist.ts`(저장 타입 3 · 변환 3 · 복원 검증 3 · `sanitizeReturnTo` · `returnLabel` · `isPastDeadline` · `examElapsedSeconds` · 자체 `PersistStorage` 래퍼 `createSessionStorage` · 컴파일 타임 단언 `NoAnswerKeys`) + 신규 `frontend/scripts/s72-session-persist.mjs`(단언 **91** — §2 M ⓐ~ⓙ) + `scripts/verify.mjs` 등록(11 → 12) · `stores/quizSession.ts`·`examSession.ts` persist · `restored` · 퀴즈 `returnTo` 필드(저장만) · `pages/QuizRun.tsx`·`ExamRun.tsx` — hydration 뒤 idle 가드 · 더미 히스토리 중복 금지 · 마감 뒤 복원 확인 창 · `elapsed_seconds` 상한 · 복원 안내 1줄 · 자동 다음 억제 | V-3 ⓐ~ⓔ |
| **PR-B #185** | `stores/flashcardSession.ts` persist · `scope` · `restored` · `pages/Flashcards.tsx` `start(cards, scope)` · 범위 불일치 시 `reset()` 뒤 새 시작 · 렌더 순서(복원 세션이 쿼리 로딩·0건 분기보다 먼저) · 언마운트 `reset()` 유지 | V-3 ⓕⓖ |
| **PR-C·D 합본 #186** | `returnTo` 호출부 6곳(`Study.tsx` · `ReviewNotes.tsx` 2 · `CurriculumDetail.tsx` · `components/WeaknessWidget.tsx` · `ExamRun.tsx` 결과 재도전) · `QuizRun.tsx` 종료 2곳 + `returnLabel` 글자 · `QuizSummary` [틀린 N문제 다시 풀기]·[오답노트] · `Review.tsx` 완료 [오답노트] · `Flashcards.tsx` 완료 [이어하기로 계속 ▶] · `hooks/useAppUpdate.ts` 주석 1구(목록 무변) + 스모크 결함 ⓗ 수정(`leavingRef`) + 검토 경미 ②③④ 수정 | V-3 ⓗ~ⓛ |
| **PR-E**(이 문서 묶음) | 지시서 §7 · 설계 `[S72]` 실측 확정(Design v1.93) · 매뉴얼 7·8·10장 · CHANGELOG · stage-index · backlog · `v3.plan.md` · 마스터 M45 · 별지 FB-60 | backlog-scan PASS |

**게이트(최종)**: `typecheck` 통과 · `lint:ci` 경고 21(증가 0) · `verify` **12/12**(`s72` 91 PASS) · `build` 성공 + `frontend/dist` 갱신 커밋 · `invariant-scan` PASS(신규 위반 0) · `backend/**`·`alembic/**`·`prompts/**`·`package.json`·`package-lock.json` diff 0(B-1 · 신규 의존 0) · CI 2잡 전 PR 통과.

**구현 방식 요점**: ⓐ B-0 ①에 따라 zustand `createJSONStorage` 대신 자체 `PersistStorage`(읽기·파싱·버전·형태 검증을 `getItem` 안에서 — 실패 = 키 삭제 + `null` · `setItem` 예외 흡수 + `console.warn` 1회 · idle이면 키 삭제) ⓑ 마감 뒤 복원 확인 창 = `ExamRun.tsx` 지역 컴포넌트 `ExpiredExamDialog`(공용 `Modal`·`ConfirmDialog`는 닫기를 항상 제공해 미사용 · 기존 훅 `useOverlay(closeOnEsc:false)` 재사용 · `components/ui` 신설·variant 0) · 판정은 마운트 시점 1회 ⓒ 퀴즈 명시 종료 시 idle 가드가 `returnTo` 이동을 덮지 않게 `leavingRef`(`ExamRun`의 `allowLeaveRef`와 같은 구조) ⓓ 결과 화면 [틀린 N문제 다시 풀기]는 화면을 떠나지 않고 새 세션을 열므로 세션이 바뀌면(`startedAt` 변화) 자동 다음 억제 인덱스를 지운다 ⓔ 복원 시 자동 다음 억제는 **이미 답한 문항으로 복원됐을 때만**(미답 문항은 답한 뒤 종전대로 자동 다음 — 검토 경미 ②).

**V-2 정적 확인**: `sessionPersist.ts` 밖에서 `study-hub:session:`·`sessionStorage`를 직접 쓰는 코드 0(주석 제외) · 스토어 3개 `partialize` = `toPersisted*`만 · 저장 변환에 객체 전개 0.

### 7.3 V-3 브라우저 스모크 (임시 서버 `127.0.0.1:8765` · 사본 DB · PC 폭 + 390px iframe — 여러 회차 · 종료 + 리스너 부재 확인)

| 항목 | 결과 |
|---|---|
| ⓐ G5 | **통과**(PC·390px) — 진짜 reload(`navigation.type=reload`) 전후 `/exam/run` · 같은 문항(5/10) · 답 3개 · `deadlineAt` 동일 · 화면 남은 시간 = `deadlineAt − now`(오차 0초) · 안내 1줄 → 첫 동작에 사라짐 |
| ⓑ 저장소 | **통과** — 시험 제출 전 `"answer"`·`"explanation"` 0회 · `items[0]` 키 9 · 퀴즈 `questions[0]` 키 7 · `"explanation"`은 답한 문항의 `answers.{id}.result` 안에만 · `cardShownAt`·`restored` 문자열 없음 |
| ⓒ 마감 뒤 복원 | **통과** — `deadlineAt`을 과거로 고쳐 reload: 5초간 submit 요청 0 + 확인 창(문구·N/M 일치 · Esc·바깥 클릭 불가) · [기록 없이 끝내기] → `/exam` · 키 삭제 · submit 0 / [제출하고 결과 보기] → 결과 화면 · `elapsed_seconds` = 900(15분 제한 · 마감 15분 지난 조건 — 상한 적용). 대조: `deadlineAt = now+9초`로 reload → 확인 창 없이 0초 자동 제출(무변) |
| ⓓ 히스토리 | **통과** — reload 전후 `history.length` 15→15 · state `{examGuard:true}` → `{examGuard:true, idx:0}`(더미 추가 0) · 뒤로가기 → 이탈 확인 → [나가기] → `/exam`(빈 화면 아님) · 결과 화면 reload → 결과 유지 |
| ⓔ 퀴즈 | **통과** — 미답 문항 reload → 같은 문항 + 안내 → 답하면 사라짐 · `time_spent` = 24(reload 이후 24.3초 · reload 전 37초 미포함) · 답한 문항 reload → 판정 줄·해설 유지 · 자동 다음 on + 정답 문항 reload → 넘어가지 않음(진짜 reload로 3.5초 확인 — 메인 세션 재확인 포함) · 미답 문항 복원 뒤 정답 → 자동 다음 정상 · 결과 화면 reload → 유지 · 저장소 없이 `/quiz/run` → `/quiz` |
| ⓕ 플래시카드(범위) | **통과**(PC·390px) — 3장 판정 뒤 reload → 3/4 4번째 카드 앞면 + 안내 · `pending` 복원 · `srs/answer` 카드 4장 각 1회(중복 0 · 되돌린 판정 미전송) · 완료 화면 reload → 유지 · 복원 뒤 undo 정상 |
| ⓖ 플래시카드(큐) | **통과** — 1장 판정 뒤 reload → 2번째 카드 · 전부 판정 뒤 완료 화면에서 reload → **완료 화면 유지**(그때 `srs/today` flashcard 1건 = 미전송분) · 범위 세션 뒤 `/flashcards`로 이동 → 범위 세션 폐기(새 세션) · 화면을 떠났다 돌아오면 새 세션 · 중도 [종료] → `/` · 키 삭제 |
| ⓗ `returnTo` | **1차 실패 → 수정 → 재실측 통과** — 1차: 버튼 글자·저장값은 맞는데 도착이 전부 `/quiz`(`reset()`이 status를 idle로 바꾸는 순간 idle 가드가 `navigate('/quiz',{replace})`로 덮음 — **검토(코드 대조)는 놓쳤고 브라우저 스모크가 잡았다**) → `leavingRef` 수정 → 7 출발지 전부 기대 도착(결과 화면 돌아가기 + 중도 종료 · `/exam/run` 복귀 시 결과 리포트 재표시 · 키 삭제) |
| ⓘ 챕터 복귀 | **통과** — 결과 화면 → 챕터 = **1클릭**(B-0 기준선 = 최소 4클릭 또는 뒤로가기 2회) · 도착 `/study/3` 첫 화면 = 그 챕터의 첫 단계(진행 미복원 — 종전 그대로) |
| ⓙ `QuizSummary` | **통과** — 버튼 3개 순서·PC 가로/390px 세로(가로 넘침 0) · [틀린 2문제 다시 풀기] → 같은 `/quiz/run`에서 2문항 세션(요청 `{mode:'sequential',count:2,document_ids:[…],category_id:3}`) · `returnTo` 승계(2차 세션 종료 → `/study/3`) · [오답노트] 이동 뒤 뒤로가기 = 결과 화면 · 전부 정답 = 버튼 1개 · 오답노트 출발 세션 = [오답노트] 없음 · 새 세션에서 자동 다음 정상 · 재도전 실패 문구 = 버튼 묶음 아래 |
| ⓚ 복습 | **통과** — 복습 새로고침(§2 L): 4건 중 1건 답 → reload → 남은 3건 1/3 · 답한 문제 재등장 0 · 완료 화면(틀린 문제 있는 세션): 버튼 순서 [마지막 판정 되돌리기] → [이어하기로 계속 ▶](주) → **[오답노트]**(보조) → [홈으로](보조) · [오답노트] 클릭 → `/review-notes` + 미전송 플래시카드 판정 1건 전송(중복 0) · 대조: 틀린 문제 없는 세션 = [오답노트] 없음 |
| ⓛ 플래시카드 완료 | **통과** — [마지막 판정 되돌리기]·[이어하기로 계속 ▶](주)·[홈으로](보조) · [이어하기로 계속 ▶] → `/study/9` + 마지막 판정 1건 전송(중복 0) + 키 삭제 · `study/continue` 0건일 때 [홈으로]만 = **미실측**(§7.5) |
| ⓜ 저장 실패 | **통과** — `setItem`이 QuotaExceededError를 던져도 화면 오류 0 · `console.warn` "[session-persist] …" 1회 |
| 손상 폐기 | **통과** — `{bad json`·`version:99` → 초기 상태 + 키 삭제(퀴즈) · 플래시카드 손상 값 → 새 세션 |
| ⓝ 3테마 | **통과** — 대비비(getComputedStyle): 복원 안내 5.23/5.28/7.69 · 주 버튼 10.34/9.54/7.43 · 보조 버튼 15.52/14.33/13.38 · 마감 확인 창 본문 15.81/14.88/10.2(시험지/독서실/다크) |

**DoD 판정**: 1(G5 자동 검증분) = ⓐ 통과 · 2(불변 1) = `s72` 91 + V-2 + ⓑ 통과 · 3 = ⓔⓕⓖ 통과(`time_spent` 오염 0 · `srs/answer` 중복·누락 0 — 세션 안 경로 기준 · 앱 안 이동 이탈의 기존 누락 1건은 §7.6 FB-60ⓐ) · 4 = ⓒ 통과 · 5 = ⓗⓘⓙ 통과 — **챕터 재도전 뒤 복귀 4클릭 이상 → 1클릭** · 6 = ⓚⓛ 통과 · 7(회귀 0) = ⓓ·ⓒ 대조·ⓕ undo·ⓚ 통과 · 8 = §7.2 게이트 · 9 = §7.4. **사용자 확인 10·11 = 미실시**(발행 뒤 확인 — 발행 관례).

### 7.4 검토 (`stage-reviewer` · Opus · 2026-12-09) — **조건부 통과: 치명 0 · 중요 0 · 경미 4 + 관찰 1**

검토는 스토어를 가짜 `sessionStorage` 위에 실제로 띄워 13건을 확인했다.

| # | 지적 | 처리 |
|---|---|---|
| 경미 ① | 개발 서버(`npm run dev`)의 StrictMode 이중 마운트에서는 플래시카드 페이지 언마운트 `reset()`이 복원 직후 돌아 복원이 안 된다 — **배포본(서빙 `dist`)은 무영향** | 미수정 · **FB-60ⓒ 등재** |
| 경미 ② | 복원 시 미답 문항까지 자동 다음을 억제 | **같은 사이클 수정** — 이미 답한 문항으로 복원됐을 때만 억제(§7.2 요점 ⓔ) |
| 경미 ③ | 재도전 실패 문구 위치가 설계(버튼 아래)와 다름 | **같은 사이클 수정** — 버튼 묶음 아래 |
| 경미 ④ | `s72` 단언 1건이 `null`에도 통과 | **같은 사이클 수정** — `!== null` 추가 |
| 관찰 | 마감 뒤 복원 판정·자동 다음 억제 초기값이 마운트 시점 `getState()`라 저장소를 비동기로 바꾸면 hydration 가드 밖 — 현행 동기 저장소에서는 정상 | 기록만 |

**검토가 놓친 것 1건 = V-3 ⓗ**(명시 종료 중 idle 가드가 `returnTo` 이동을 덮음 — 코드 대조로는 안 보이고 브라우저 스모크가 잡았다 · `leavingRef`로 수정 후 재실측 통과).

### 7.5 편차·미실측

- **편차 ①(PR 구성)**: §2 O는 PR-C·PR-D를 따로 뒀으나 `frontend/dist` 신선도(한 빌드 = 한 `dist`) 때문에 **합본 1 PR(#186)**. 게이트·범위 무변.
- **편차 ②(저장소 래퍼)**: §2 F 첫 줄의 `createJSONStorage` 대신 **자체 `PersistStorage`**(B-0 ① 판정 — `setItem` 예외 전파 · 파싱 예외 시 `hasHydrated()` 거짓 고착). 동기 복원·hydration 뒤 판정 규약은 그대로.
- **편차 ③(확인 창 부품)**: 마감 뒤 복원 확인 창은 공용 `Modal`/`ConfirmDialog`가 닫기를 항상 제공해 §2 E "닫기 불가"를 만족하지 못하므로 `ExamRun.tsx` **지역 컴포넌트**로(기존 `useOverlay` 재사용 · `components/ui` 신설·variant 0 — §4 준수).
- **편차 ④(자동 다음 억제 범위)**: §2 F "복원된 현재 문항의 자동 다음을 끈다"를 **답한 문항으로 복원됐을 때만**으로 좁힘(검토 경미 ② — 미답 문항은 복원 뒤 답하면 종전대로 자동 다음).
- **미실측**: ⑴ 탭 폐기(`chrome://discards` — 자동화 도구가 내부 URL 거부 → 사용자 확인 10) ⑵ 오답노트 필터 쿼리가 걸린 출발 경로(이 화면은 필터를 URL에 싣지 않아 해당 경우 없음) ⑶ `study/continue` 0건일 때 플래시카드 완료 [홈으로]만(사본 DB에서 0건을 만들 수 없음 — 코드 조건만).

### 7.6 범위 밖 발견 → **FB-60** 등재(별지 `editor-v2.plan.md` §13 · `backlog.md` §2 — 이 stage에 구현 추가 0)

번호: 지시서 작성 시점 예상 "FB-59"는 같은 날 사용자 등재(수식 원시 텍스트 노출)가 먼저 차지해 **FB-60**.

- ⓐ **(결함 · stage-72 이전부터)** 플래시카드 진행 중 앱 안 이동(하단 탭·사이드바·뒤로가기)으로 떠나면 마지막 판정 1건의 `srs/answer`가 빠진다 — `Flashcards.tsx` 페이지의 언마운트 `reset()`(부모 정리)이 `FlashcardSession`의 언마운트 flush(자식 정리)보다 먼저 돌아 `pending`이 지워진 뒤 자식이 `null`을 읽는다(React 19.2.8 실행 확인: parent-cleanup → child-cleanup).
- ⓑ 복원된 플래시카드 세션의 범위가 현재 URL과 달라 `reset`할 때 미전송 판정 1건이 버려진다(종전에도 새로 열면 전부 소실 — 회귀 아님).
- ⓒ 개발 서버 StrictMode에서 플래시카드 복원 불가(§7.4 경미 ①).
- ⓓ (관찰 — 수용된 잔여) 답안·시험 제출 요청이 진행 중일 때 새로고침하면 서버엔 기록되고 화면은 미답으로 복원돼 다시 제출할 수 있다 · 탭 복제도 같다(§4 제외 범위).
- ⓔ (관찰) 퀴즈 랜덤 모드·일부 챕터에 보기 없는 주관식 문항이 섞이면 답할 UI가 없어 진행이 막힌다(사본 DB 실측 — 기존 FB 중복 없음).
- ⓕ (관찰) 설정에서 테마를 "독서실" → "시스템 따름"으로 되돌리면 `localStorage.theme_light`가 `reading`으로 남는다(의도 여부 미확인).
