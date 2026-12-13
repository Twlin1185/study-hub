# Stage 78 — V3-09 피드백·오류 표면: 경계 화면 · 전역 토스트 · 오류 문구 1곳 · 제출·이탈 저장 실패 안내 (v2.0.x · 핵심)

> 상태: **완료 · 발행(2026-12-13 · v2.10.1 · release PR — tag `v2.10.1`)** — 구현 PR #206(PR-A+B) · #207(PR-C) · 완료 PR(확정 검토 경미 수정 + 문서) · **Opus 확정 검토 조건부 통과(치명 0 · 중요 0 · 경미 4 → 3 수정 · 1 기록) + 수정분 재검토 통과(경미 1 → 수정)** · 서버 꺼짐 실측 V-4 ⓐ~ⓗ·V-5 통과(ⓑ 플래시카드 판정만 데이터 부재로 북마크 경로 갈음) · 범위 밖 FB-63 등재 · **사용자 확인 ⑨⑩ + 사후 확인 6건 = 발행 시점 미실시(발행 뒤 확인)** · 경위 = §7. (편성 2026-12-12 · 기준 = main `50f41dc` · 사용자 확정 = D-V3 ⓐ + 토스트 위치·지속 시간(§2 A) · 그 밖 §2 = 위임 판정)
> **버전 영향: 핵심**(CHANGELOG 머리 규약 ③ "새 기능 표면"): 전역 토스트 · 경계 화면 · 이탈 저장 실패 복구 안내 = 새 UI 표면(`v3.plan.md` "V3-09 (핵심 — 새 UI 표면)"과 일치). DDL 0 · 엔드포인트 0 · 요청·응답 바이트 0 · **백엔드 diff 0** · settings 키 0 · 새 라우트 0 · 신규 의존 0 · 새 색 토큰 0. → 산출 버전 = 규약 ② MM+1·PP=1 = **v2.10.1 예정**(stage-77(사소)이 먼저 완료돼도 같은 번호 — 완료 순서로 확정). 마스터 §14 **M46** 행 추가(핵심) · §5 F 행 **추가 없음**(근거 §2 L) · §15 R 신설 0.
> 생성 경위: `backlog.md` §1 **V3-P3**(정본 `v3.plan.md` §4 P3 **V3-09** · §6 감사 발견 "ErrorBoundary 0 · 토스트 0 · 제출/이탈 저장 실패 삼킴 · `ApiError` 비JSON" · §5 결정 **D-V3**). 사용자 편성 확정 2026-12-12(범위 = **V3-09 단독** — V3-10 러너 수렴·FB-39(D-V1)·시험 모드 별지 아님). `v3.plan.md` §7 "편성 전 실화면 실측"은 이 단계에 한해 **§3 B-0(착수 실측)으로 이행**(stage-72 전례 — 편성 시점 사용자 서버 미기동 · 범위는 코드 실측으로 확정 · 실측 결과가 §2 전제를 깨면 구현 중단 → 메인 세션 보고).
> 정본 포인터: 설계 screens **§5.19 `[S78]`**(화면 계약 — 이 문서 §2의 요약) · screens **§7 `[S78]`**(상태·저장소) · 포인터 1줄 = §5.3·§5.5·§5.6·§5.16 · 설계 색인 §3 에러 포맷(서버 봉투 — 무변) · 토큰 §6(신설 0 — 기존 클래스만) · R37(엔트리 청크 기준선) · R40·D10(신규 의존 0) · 불변 규칙 1(무접촉 — §2 F)·2(무접촉 — 서버 무변)·5(토큰만)·7(sm2 무접촉 — 나머지 실행 스모크)·9·10 · 서버 구동 규약(§2 J).

## 1. 범위 (코드 실측 2026-12-12 — main `50f41dc`)

| 대상 ID(등록부/출처) | 성격 | 요지 | 현행 코드 실측(Grep 근거) |
|---|---|---|---|
| **V3-09 ①**(backlog §1 V3-P3 · `v3.plan.md` V3-09 단계 1) | 신설 | 경계 화면 `RouteErrorBoundary` + 공용 `PageFallback`(청크 로드 실패 포함) | 오류 경계 **0**(`componentDidCatch`·`getDerivedStateFromError`·`ErrorBoundary` Grep 0) · `App.tsx:68`·`:76`·`:84`·`:92` `<Suspense fallback={null}>` **4**(노트 목록·노트 편집·`editor2-poc`·휴지통 — lazy 4 · `App.tsx:26`·`:31-32`·`:36`) · 정적 import 페이지 **19**(`App.tsx:5-23`) · 라우트 24 + `*` · 그 밖 Suspense 3 = `DocEditor.tsx:464`·`DocumentDetail.tsx:281`(fallback 있음) · `NoteFormattingToolbar.tsx:579`(null — 툴바 팝오버 · 범위 밖) · 서비스 워커 `public/sw.js:33-52` = 정적 자산 network-first + 캐시 폴백(**방문 안 한 청크는 서버가 꺼지면 실패** — 청크 오류 재현 경로) |
| **V3-09 ②**(같음 · 단계 2) | 신설 + 치환 | 전역 토스트 + `MutationCache.onError` 기본 처리 · `utils/errMsg.ts` 1개로 치환 · `ApiError` 비JSON·연결 실패 방어 | `main.tsx:10-17` `QueryClient`(mutationCache·queryCache 0) · `useMutation(` **87**(27파일 — `api/*.ts` 25 + `editor2/api/*.ts` 2) · `meta` 사용 **0** · 전역 토스트 **0**(지역 알림 띠 = `ExploreDeleteNotice.tsx:5` "전역 토스트 아님" · 자동 소멸 `:20-25` 성공 4초·실패 유지 · 위치 `:143`) · **오류 문구 지점 55**: 로컬 `errMsg` 헬퍼 **42**(동일 본문 41 — `e instanceof ApiError ? e.message : fallback` · 특수 1 = `ThemeCustomSection.tsx:23`(`detail.base` 덧붙임)) + 인라인 **13**(ApiError형 7 = `api/documents.ts:82` · `components/markdown/embedResolver.ts:84` · `editor2/api/documents.ts:183` · `hooks/useImportRuns.ts:125` · `pages/Settings.tsx:132`·`:151`·`:182` / Error형 6 = `editor2/pages/NoteEditPage.tsx:366` · `editor2/pages/NoteListPage.tsx:81`·`:100`·`:182` · `editor2/blocknote/uploads.ts:75` · `editor2/blocknote/toolbar/ImageCropDialog.tsx:140`) — 감사 "40곳"은 작성 시점 값 · `pages/import/importShared.ts:30` `export function errMsg`(가져오는 곳 3 — `ExamContextPanel.tsx:10` · `ImportPage.tsx:29` · `NewImportPanel.tsx:16`) · **`api/client.ts`**: `:18` `body.error?.message` — 비JSON 오류 응답이면 `body`가 `undefined`라 **생성자가 `TypeError`를 던져 `ApiError`가 아닌 예외로 바뀜** · `:38` `fetch` 예외(서버 꺼짐 = `TypeError: Failed to fetch`)가 그대로 전파 → 41 헬퍼는 `fallback`, Error형 6은 **영어 원문** 표시 · `:51` JSON 파싱 실패 = `SyntaxError` · 상태 코드 분기 사용처 11(`.status === 404/409/422` · `>= 400 && < 500` 재시도 판정 `api/reviewNotes.ts:25`·`editor2/api/notes.ts:60`) — 상태 0과 겹치는 분기 0 · `AbortController`·`signal` 사용 0 · 조용한 낙관적 롤백 2 = `api/documents.ts:247`(북마크) · `api/study.ts:70`(진도) |
| **V3-09 ③**(같음 · 단계 3) | 표시 신설 | 답안 제출 실패 표시 | **실패 표시 없음 3**: `QuizRun.tsx:323`(onError 0 — `:335` onSettled만) · `Study.tsx:346`(학습 문제 카드 · onError 0) · `Study.tsx:947`(단계 퀴즈 · onError 0) — 계획서 "`QuizRun:242` · `Study:324·887`"은 작성 시점 값 · 비교(표시 있음) = `Review.tsx:166-171`(`setError`) · `ExamRun.tsx:264` · 판정 전송 fire-and-forget(onError 0) = `Flashcards.tsx:77`·`:194` · `Review.tsx:127`·`:136`(`useSrsAnswer` — §2 C 기본 토스트 대상) |
| **V3-09 ④**(같음 · 단계 4) | 신설 | 이탈 시 저장 실패 복구 — 실패 페이로드 로컬 보존 → 다음 진입 시 안내 | **언마운트 저장 2곳**: `NoteEditPage.tsx:428-459`(`:440` `updateNote.mutate` 콜백 0 → 이어서 `:454` 스냅샷 삭제 — 저장이 실패해도 편집분·스냅샷 둘 다 사라짐) · `DocBlockEditor.tsx:474-511`(`useLayoutEffect` 정리 · `:476-477` `mutateRef` · `:506` 호출 · `:494` 스냅샷 삭제 선행 · `:496-505` 가드 2) · 구독자 없는 뮤테이션의 콜백은 호출되지 않음(`DocBlockEditor.tsx:528-531` 주석 — TanStack `hasListeners`) · 화면 **안** 저장 실패는 이미 dirty 유지 + 재시도(`NoteEditPage.tsx:362-372`) · 스냅샷 저장소 = `editor2/lib/sessionSnapshotStorage.ts:11-13` 키 `studyhub.<surface>.snapshot.<id>`(surface `note` — `noteSessionSnapshot.ts:11` · `doc` — `docBlockSnapshot.ts:12`) · 보존본 → 스냅샷 형태 변환 선례 = `NoteEditPage.tsx:354`(`toBlockNoteBlocks(body.content_blocks)`) · `DocBlockEditor.tsx:361-387`(패치 → 체크포인트) · 스냅샷 복귀 적용 선례 = `DocBlockEditor.tsx:579-581`(performCancel) · `DocEditor.tsx`(마크다운 편집 모달)는 언마운트 저장 **없음**(명시 저장만 `:242`·`:264`·`:287`·`:310`) · 저장 패치 모양 = `DocBlockEditor.tsx:270-296`(필드 선택적 — 제목·본문 쌍·보기·정답·해설 쌍) |
| **V3-09 ⑤**(같음 · 단계 5) | 결함 정비 | 폴링 겹침 가드를 ref로 | `components/settings/LlmEngineSection.tsx:441-466` — `:449` `if (refreshStatus.isPending) return`을 `setInterval` 콜백이 읽음 = **효과가 실행된 렌더의 값에 고정**(뮤테이션 객체는 렌더마다 새로 생김 · 의존성 `:466`에 없음 · `:465` exhaustive-deps 억제) → 가드 무효(응답 역전 방지 의도 `:448` 미달성) · ref 선례 = 같은 함수 `:416` `closedStreakRef` |
| 셸·위치(§2 A 근거) | 실측 | 토스트 자리 | 모바일 하단 탭 = `Layout.tsx:299` `fixed bottom-0 z-30 … pb-[env(safe-area-inset-bottom)]`(높이 56 + 테두리 1 = **57px** — 설계 screens `[S61]`) · `<main>` = `Layout.tsx:292` · 모달 가림막 = `Modal.tsx:37` `z-50`(같은 `z-50` 4곳 — `BackupManager.tsx:144` · `JobCenterPanel.tsx:270` · `Layout.tsx:312` · `ExamRun.tsx:68`) · 하단 고정 막대 = `Study.tsx:286`(`bottom-[calc(57px+…)]` `z-10`) · 위치 전례 = `ExploreDeleteNotice.tsx:143` `bottom-[calc(57px+env(safe-area-inset-bottom)+0.5rem)] … md:bottom-6` · 아이콘 `close`·`alert`·`check` 있음(`components/ui/icons.ts:24`·`:30`·`:31`) · `Skeleton` 사용례 `DocumentDetail.tsx:281` · 기존 인라인 성공 문구 30곳(14파일 — `저장했습니다|저장됨|복사됨` 등) |

**DDL 0 · 엔드포인트 0 · 요청·응답 바이트 0 · 백엔드 diff 0 · settings 키 0 · 새 라우트 0 · 신규 의존 0 · 새 색 토큰 0.** 예상 diff(프론트만): 신설 `src/utils/errMsg.ts` · `src/stores/toast.ts` · `src/components/ToastViewport.tsx` · `src/components/RouteErrorBoundary.tsx` · `src/components/PageFallback.tsx` · `src/api/queryClient.ts` · `src/editor2/lib/unsavedEdits.ts` · `scripts/s78-feedback-surface.mjs` + 수정 `main.tsx` · `App.tsx` · `api/client.ts`(런타임만) · `api/*.ts`·`editor2/api/*.ts`(뮤테이션 `meta` — §2 C) · 오류 문구 지점 약 50파일 · `QuizRun.tsx`·`Study.tsx` · `NoteEditPage.tsx`·`DocBlockEditor.tsx`·`DocumentDetail.tsx` · `LlmEngineSection.tsx` · `scripts/verify.mjs`(목록 1줄) + `frontend/dist`(재빌드).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본)

### A. D-V3 = ⓐ · 토스트 위치·지속 시간 — **사용자 확정(2026-12-12 회신)**

- **도입 범위 = ⓐ 실패 안내 + 성공 1줄.** 삭제 "실행 취소" 토스트 **0** · 삭제 확인창(`ConfirmDialog`)은 **현행 유지** · 탐색 화면의 지역 알림 띠(S64 `ExploreDeleteNotice` — [되돌리기] 포함)는 무접촉(전역 토스트로 옮기지 않는다).
- **위치 = 하단 중앙**: 모바일(< 768px) = 하단 탭 막대 **위** `bottom: calc(57px + env(safe-area-inset-bottom) + 0.5rem)` · 데스크톱 = `bottom: 1.5rem`(md:bottom-6) · 가로 가운데 · 폭 = `min(100% − 1.5rem, 28rem)`.
- **지속 시간**: 성공 ≈ **4초** 자동 사라짐(포인터가 위에 있거나 토스트 안 버튼에 포커스가 있으면 정지 → 벗어나면 4초 새로 셈 — `ExploreDeleteNotice.tsx` 타이머 ref 전례) · **실패 = 닫을 때까지 유지**(자동 소멸 0 · [닫기] 버튼).

### B. 토스트 부품·저장소 계약(위임 판정 — A의 구현 형식)

- **저장소** `src/stores/toast.ts`(zustand — React 밖에서도 호출: `MutationCache`·언마운트 정리): `toast.success(message)` · `toast.error(message, detail?)` · `dismissToast(id)`. 항목 = `{ id, kind: 'success' | 'error', message, detail? }` — 성공은 **1줄**(`detail` 없음), 실패는 머리 1줄 + 선택 상세 1줄.
- **중복 합치기**: 같은 `kind`·`message`·`detail` 항목이 이미 떠 있으면 새로 쌓지 않는다(성공이면 타이머만 다시 셈) — 서버가 꺼진 동안 같은 안내가 줄줄이 쌓이지 않게.
- **최대 3개**: 넘치면 가장 오래된 **성공**부터, 성공이 없으면 가장 오래된 실패를 내린다. 새 항목은 **아래**(엄지 가까운 쪽)에 붙는다.
- **표시** `src/components/ToastViewport.tsx` — `main.tsx`에서 `<App/>` **바깥**(루트 경계 밖 — 화면이 무너져도 토스트는 산다)에 1회 마운트. 컨테이너 `fixed` · `pointer-events-none`(뒤 화면 클릭 무방해) · 항목만 `pointer-events-auto` · `z-[60]`(모달 가림막 `z-50` 위 — 모달이 열린 채 난 실패도 보인다) · `print:hidden`.
- **모양**(토큰 클래스만 — 불변 규칙 5): `bg-surface-overlay border border-border shadow-overlay rounded-lg text-sm text-primary` · 실패 = 아이콘 `alert` `text-wrong`(설계 §6 "`--wrong`은 채점·오류 전용" — 오류라 정합) · 성공 = 아이콘 `check` `text-correct` · [닫기] = `Button` ghost sm `iconLeft="close"` `aria-label="알림 닫기"`(터치 기기 44px 규칙 — 공용 부품).
- **접근성**: 실패 항목 `role="alert"` · 성공 항목 `role="status"` · 토스트는 **포커스를 빼앗지 않는다** · Esc로 닫지 않는다(Esc = 모달 스택 몫 — S61).
- **알려진 겹침(수용)**: 탐색 화면 지역 띠(`z-30`)·학습 개념 트랙 하단 막대(`z-10`)와 같은 높이 — 토스트가 위에 그려진다. 탐색 삭제 흐름은 §2 C에서 `local`로 분류해 같은 순간 둘이 뜨지 않게 한다.

### C. `MutationCache.onError` 기본 처리 + 뮤테이션 분류(위임 판정 · **권고안 확정(사후 확인)**)

- **`src/api/queryClient.ts`**(신설 — `main.tsx`의 `QueryClient` 생성 이동 · `defaultOptions` 값 무변 `retry: 1`·`staleTime: 30_000`) + `new MutationCache({ onError })`: 뮤테이션 `meta.errorSurface`가 **없으면** `toast.error(meta.errorTitle ?? errMsg(error, '요청을 처리하지 못했습니다.'), meta.errorTitle ? errMsg(error, …) : undefined)` · 있으면 아무것도 하지 않는다.
- **`meta` 타입**: `declare module '@tanstack/react-query' { interface Register { mutationMeta: { errorSurface?: 'local' | 'background'; errorTitle?: string } } }`(같은 파일 — 오타 = tsc 오류).
- **분류 규칙(B-0 전수 · 87 훅)** — 훅 정의(`useMutation` 옵션)에 단다:
  - `local` = **모든** 소비처가 실패를 화면에 직접 표시한다(호출별 `onError`가 문구를 그리거나 렌더가 `mutation.error`/`isError`를 읽음). 문구 없이 ref·상태만 되돌리는 `onError`는 표시로 치지 않는다.
  - `background` = 사람이 누르지 않는 자동 반복 호출(폴링)이고 실패를 화면 상태가 이미 말하거나 다음 주기가 재시도한다.
  - 지정 없음(기본 = 토스트) = 그 밖 전부 — 특히 **fire-and-forget**(판정 전송 `useSrsAnswer` · 진도 `study/events` · 북마크 낙관적 롤백 · 이탈 시점 전송).
  - **혼합 훅**(소비처마다 다름)은 훅에 선택 인자 1개 `useX(opts?: { errorSurface?: 'local' | 'background' })`를 열어 소비처가 지정한다(이름·반환 무변 · 다른 옵션 추가 금지).
- **`errorTitle`**: 기본(토스트) 분류 훅에 머리 문구를 단다 — **필수** = 학습 루프 계열(`useSrsAnswer` "판정을 저장하지 못했습니다" · 진도 · 북마크 · 퀴즈·시험 세션 시작) · 그 밖은 권장(없으면 서버 문구 1줄). 문구는 "~하지 못했습니다" 형.
- **쿼리(조회) 실패 = 전역 토스트 0**: 폴링 8곳·백그라운드 재조회가 서버 꺼짐에 토스트를 쏟는다 — 조회 실패는 **화면 안 표시**가 정본(현행 `errMsg` 분기). B-0 라우트 전수에서 조회 실패 시 **아무 표시도 없는(빈 화면·무한 스켈레톤) 라우트**가 나오면 그 화면에 기존 형식의 오류 1줄(`errMsg`)을 넣는다(새 부품 0).
- **성공 토스트**: `toast.success` API를 제공하고, 적용은 **"성공해도 사용자가 있는 화면에 아무 흔적이 없는 동작"**에만(B-0 목록 · 0건이면 0건으로 기록). 기존 인라인 성공 문구 30곳(§1)은 **옮기지 않는다**(§4).

### D. 오류 문구 1곳 `utils/errMsg.ts` + `ApiError` 방어(위임 판정 · **권고안 확정(사후 확인)** — 연결 실패 문구가 사용자 표면)

- **`errMsg(e: unknown, fallback: string): string`** = `e instanceof ApiError ? e.message : fallback` — **41 헬퍼와 같은 의미**(치환 = 동작 무변).
- **`api/client.ts` 런타임만**(타입 이름·모양 무변 — `ApiErrorBody`·`Paginated<T>` 무접촉 · §2 K): ① `fetch` 예외 → `new ApiError(0, { error: { code: 'NETWORK_ERROR', message: '서버에 연결할 수 없습니다 — PC에서 서버가 켜져 있는지 확인해 주세요.' } })`(클라이언트 합성 코드 — 서버 §3 코드 목록 무변) ② 오류 응답 본문이 JSON이 아니거나 파싱에 실패하면 `body = undefined`로 두고 생성자가 `body?.error?.message ?? '요청 실패 (HTTP {status})'`(현행 폴백 문구 유지) · `code` 기본 `INTERNAL` ③ 생성자 인자 `body?: ApiErrorBody`(선택화 — 시그니처만) ④ 성공 응답 경로·204 처리 무변.
  - 근거: 상태 0은 기존 상태 분기 11곳 어디에도 걸리지 않고(§1) 재시도 판정(`>= 400 && < 500`이면 중단)에서는 재시도 쪽 = 종전 `TypeError`와 같은 동작 · `AbortController` 사용 0이라 중단 예외를 감쌀 위험 0 · 41 헬퍼가 치환 전부터 연결 실패에 한국어 안내를 낸다.
- **치환 대상 = 53곳**: 동일 헬퍼 **41**(파일 안 정의 삭제 → `import { errMsg } from '…/utils/errMsg'` · `importShared.ts:30` export 삭제 + 가져오는 3파일 경로 교체) + 인라인 **12**(ApiError형 7 전부 + Error형 5 — `NoteEditPage.tsx:366` · `NoteListPage.tsx:81`·`:100`·`:182` · `uploads.ts:75`). 각 자리의 `fallback` 문구는 **그대로**.
- **제외 2(사유 기록)**: `ThemeCustomSection.tsx:23`(서버 `detail.base`를 덧붙이는 특수 래퍼 — 이름을 `themeErrMsg`로 구분 · 안의 기본 분기만 `errMsg` 사용 가능) · `ImageCropDialog.tsx:140`(던지는 쪽이 지역 한국어 `Error` — `:129`·`:134` — `instanceof Error` 유지가 맞음).
- 수 정리: 총 지점 **55**(헬퍼 42 + 인라인 13) = 치환 53 + 제외 2. B-0 재측정 값으로 §7에 확정한다.
- **잔존 검사(V-6)**: `src`에서 `instanceof ApiError ? \w+\.message` 0(errMsg.ts 제외) · `function errMsg` 정의 0(errMsg.ts 제외).

### E. 경계 화면 `RouteErrorBoundary` + `PageFallback`(위임 판정 · **권고안 확정(사후 확인)** · V3-12 재사용 계약)

- **배치 2곳 · 같은 부품**: ① `App.tsx` — `<Layout>` 안에서 `<Routes>`를 감싼다(`resetKey = location.pathname` — 다른 화면으로 가면 경계 초기화 · 셸(사이드바·하단 탭)은 살아 있어 이동 가능) ② `main.tsx` — `<App/>`을 `variant="root"`로 감싼다(셸 자체가 무너진 경우 · 전체 화면 가운데 정렬).
- **청크 로드 실패 판정** `isChunkLoadError(error)`(같은 파일 export): `error.name === 'ChunkLoadError'` 또는 메시지가 `/Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module|Unable to preload CSS/i`.
- **경계 화면 문구·버튼**(토큰 클래스만 · 1회째 보이는 버튼):
  - 청크 실패: 제목 "화면 파일을 받지 못했습니다" · 본문 "서버 연결이 끊겼거나 새 버전이 배포됐습니다. 서버가 켜져 있는지 확인한 뒤 새로고침해 주세요." · **[새로고침]**(주 버튼 — `location.reload()`) · [홈으로]. [다시 시도]는 두지 않는다(`React.lazy`는 실패한 import를 캐시해 재렌더로 회복되지 않음).
  - 렌더 예외: 제목 "화면을 표시하지 못했습니다" · 본문 "일시적인 오류일 수 있습니다." · **[다시 시도]**(주 — 경계 상태 초기화) · [새로고침] · [홈으로] · 접힌 `<details>` "자세히" = `error.message` 1줄(스택 0).
  - `variant="root"`는 [홈으로] 대신 링크 없이 버튼 2개(셸 밖이라 라우터 링크 무의존 — `location.assign('/')`).
- **자동 새로고침 0**: 경계는 새로고침을 사용자 버튼으로만(stage-58 자동 새로고침 보류 · `useAppUpdate` 재로드 가드와 독립 — 루프 위험 0).
- **`PageFallback`**(`src/components/PageFallback.tsx`): 인자 없이 쓸 수 있다(`label?` 선택 — 기본 "화면을 불러오는 중…") · **200ms 지연 뒤** 표시(빠른 로드의 깜빡임 방지) · 내용 = `PageContainer` + `Skeleton variant="text" lines={3}` + `role="status"` · 데이터·라우터 의존 0. `App.tsx` `fallback={null}` 4곳을 이것으로 교체.
- **V3-12 재사용 계약**: V3-12(초기 로드 분할)는 페이지 lazy화 때 `<Suspense fallback={<PageFallback />}>`를 쓰고 청크 실패는 **이 경계에 맡긴다**(경계를 새로 만들지 않는다). 부품 이름·경로·인자(`label?` · `variant?` · `resetKey?`)는 V3-12까지 바꾸지 않는다.

### F. 답안 제출 실패 표시(위임 판정 · **권고안 확정(사후 확인)**)

- **대상 3**: `QuizRun.tsx:323` · `Study.tsx:346` · `Study.tsx:947`. `useSubmitAttempt`는 `errorSurface: 'local'`(소비처 4 — 위 3 + `Review.tsx:166` 이미 표시 · B-0 확인).
- **표시 = 화면 안 1줄**(토스트 아님 — 손이 있는 보기 바로 아래): 보기 목록 아래 `role="alert"` `text-wrong` 줄 "답안을 제출하지 못했습니다 — {errMsg(e, '잠시 뒤 다시 선택해 주세요.')}" + 보조 1구 "같은 보기를 다시 누르면 다시 제출합니다". 답안은 기록되지 않은 상태 그대로라(성공 콜백에서만 기록) **다시 선택 = 재제출**(현행 가드 `submittingRef`·`isPending`은 onSettled로 풀림 — 확인). 다음 제출 성공·문항 이동 시 줄 소멸.
- **불변 규칙 1·2 무접촉**: 실패 표시는 서버 응답이 **없을 때만** 그린다(정답·해설을 클라이언트가 만들지 않는다) · 서버 트랜잭션 무변.
- `ExamRun`·`Review` 기존 표시 무변 · 판정 전송(`useSrsAnswer`)은 §2 C 기본 토스트("판정을 저장하지 못했습니다").

### G. 이탈 시 저장 실패 복구(위임 판정 · **권고안 확정(사후 확인)**)

- **대상 2**: `NoteEditPage.tsx:440` · `DocBlockEditor.tsx:506`의 언마운트 저장. 두 저장 훅(`useUpdateNote` · `useUpdateDocumentBlocks`)은 `errorSurface: 'local'`(화면 안 실패는 기존 "저장 실패" 표시 + 재시도 — 무변).
- **언마운트 저장 = `mutateAsync(payload).catch(…)`**(약속은 구독자 없이도 거절된다 — 호출별 콜백과 달리 `hasListeners` 게이트 밖): 실패 시 ① `saveUnsaved(surface, id, payload)` ② 토스트 실패 1건 — 보존 성공 "노트를(문서를) 저장하지 못했습니다" + 상세 "편집 내용은 이 브라우저에 보관했습니다 — 다시 열면 되살릴 수 있습니다" / 보존 실패 "… 저장하지 못했습니다" + 상세 "이 브라우저에 보관하지도 못했습니다(저장 공간 부족)". 기존 가드(`saveBlocked` · 본문 쌍 누락 시 건너뜀)·스냅샷 삭제 순서 무변.
- **저장소 `src/editor2/lib/unsavedEdits.ts`**(표면 중립 — `sessionSnapshotStorage.ts` 형제 · 이원화 금지 원칙의 같은 계열):
  - 키 = **`studyhub.<surface>.unsaved.<id>`**(surface = `note` | `doc` — 스냅샷 키 체계와 같은 접두) · **localStorage**(탭을 닫아도 남아야 한다 — 크래시 스냅샷과 같은 이유 · stage-72 세션 저장의 `sessionStorage`와는 목적이 다름: 그쪽은 탭 수명 세션).
  - 값 = `{ v: 1, savedAt: <ISO>, payload: <보낸 PATCH 본문 그대로> }` · 읽기 = 파싱·형태 검증(`v === 1` · `savedAt` 문자열 · `payload` 객체) 실패 시 키 삭제 + 없음.
  - **용량 상한 = 직렬화 1,500,000자** — 넘거나 `setItem` 예외면 쓰지 않고 실패 반환(`'ok' | 'too_large' | 'failed'`) · **만료 0**(사용자 데이터 — 자동 삭제 금지) · **대상당 슬롯 1**(새 실패가 덮어쓴다 — 최신 의도 우선 · 수용한 경계).
  - 지우는 때 = ① [버리기] 확정 ② [되살리기] 뒤 **첫 저장 성공**(화면 안 자동 저장이든 언마운트 저장이든) ③ 진입 시 보존본 내용이 서버 내용과 같으면(이미 반영됨) 조용히 삭제. 그 밖의 저장 성공은 **지우지 않는다**(사용자가 고르지 않은 보존본을 없애지 않음).
- **복구 안내(다음 진입)**:
  - 노트 편집 · 문서 편집 표면 상단에 안내 띠(`role="status"` · `border-warning` 토큰 클래스): "지난번 화면을 떠날 때 저장하지 못한 편집이 있습니다({savedAt 로컬 시각})" · **[되살리기]**(주) · [버리기](`ConfirmDialog` danger "저장하지 못한 편집을 버릴까요? 되돌릴 수 없습니다." — D-V3 ⓐ: 확인창 유지).
  - **문서 상세 보기 모드**(`/docs/:id` — 편집 전)에도 1줄 "저장하지 못한 편집이 있습니다 — [편집 열기]"(1회째 보이는 동작 — 편집에 들어가야만 보이는 안내 금지 · 마운트 1회 localStorage 읽기).
  - **[되살리기] = 편집기에 적용 → 자동 저장 경로**: 보존 패치 → 스냅샷 형태 변환(명시 저장 성공 시 체크포인트 재커밋과 **같은 함수·같은 경로** — `NoteEditPage.tsx:354` · `DocBlockEditor.tsx:361-387`) → 크래시 복구·[취소]의 복귀 적용 함수로 편집기에 반영(단일 되돌리기 단계) → dirty → **자동 저장**(명시 저장 아님 — 체크포인트 무이동 → [취소]는 여전히 진입 시점 서버 내용으로 돌아간다 = 되살리기의 탈출구). 패치에 **있는 필드만** 적용(문서 패치는 필드 선택적 — `DocBlockEditor.tsx:270-296`). 변환 결과 `unsupported > 0`이면 적용하지 않고 띠에 "되살릴 수 없는 형식입니다"(보존본 유지 — 이론상 0건 · §7 기록).
  - 크래시 복구 다이얼로그(모달)와 동시면 **다이얼로그가 먼저**(띠는 그 아래 그대로).
- 범위 밖(§4): 탭 닫기·브라우저 종료 중 저장(`beforeunload` 경고가 현행 담당) · `DocEditor.tsx` 마크다운 모달(언마운트 저장 없음 — 해당 0) · 서버 재접속 시 자동 재전송.

### H. 폴링 가드 ref화(위임 판정 · **권고안 확정(사후 확인)** — 정비)

- `LlmEngineSection.tsx:449` → `inFlightRef`(`useRef(false)`): 호출 직전 `true` · `onSettled`에서 `false` · 콜백은 ref만 읽는다. 겹침 0 = 응답 역전 방지 의도(`:448`) 달성. `useRefreshLlmStatus`는 혼합 훅(수동 [다시 확인] + 폴링) → §2 C 선택 인자로 폴링 쪽만 `background`.
- `:465` exhaustive-deps 억제 주석은 의존성이 실제로 바뀌지 않으면 유지(이 단계에서 의존성 재설계 0).

### I. 검증 방식(위임 판정)

- **`scripts/s78-feedback-surface.mjs`**(신설 · `verify` 편입 — s72·s73 관례: jiti로 소스 그대로 로드 · jsdom): ⓐ `errMsg` — ApiError·연결 실패·일반 Error·문자열 ⓑ `client` 오류 매핑 — `fetch` 대역으로 연결 예외 → `ApiError` 상태 0 · `NETWORK_ERROR` / 비JSON 502 → `ApiError` 502 + 폴백 문구 / 깨진 JSON 400 → `ApiError` 400 / 정상 JSON 오류 → 서버 문구 ⓒ 토스트 저장소 — 중복 합치기 · 최대 3(성공 먼저 내림) · 성공 4초 소멸(가짜 타이머) · 실패 유지 ⓓ `MutationCache` 기본 처리 — `meta` 없음 → 토스트 1 · `local`/`background` → 0 · `errorTitle` → 머리+상세 ⓔ `unsavedEdits` — 쓰기·읽기·손상 폐기·상한 초과 `'too_large'`·`setItem` 예외 `'failed'`·키 체계 ⓕ `RouteErrorBoundary`(jsdom + React) — 렌더 중 던지는 자식 → 경계 문구·[다시 시도] 존재 · 청크 오류 모양 → [새로고침] · `resetKey` 바뀌면 자식 다시 렌더 ⓖ `PageFallback` — 200ms 전 비표시 · 뒤 `role="status"`.
- **서버 꺼짐 실측**(V-4 — 사용자 확인과 별개로 구현자가): 임시 서버(§2 J)로 화면을 연 뒤 **서버 종료** → 아래 경로마다 안내 확인 → 서버 재기동 → 복구 경로 확인.

### J. 서버 구동 규약(이 stage의 실측)

- 사용자 서버(8000)·`2_StartServer.bat` **무접촉** · 실측 서버 = **임시 포트 8765 · 사본 DB 또는 빈 DB + alembic**(실 `study.db`·`sources/`·`convert_tmp/` 무접촉) · 끝나면 **프로세스 종료 + 8765 리스너 부재 확인**(§7에 기록) · 프로세스 일괄 종료 명령(`taskkill /IM` 류) 금지 — 띄운 PID만.
- 브라우저 실측 = PC 폭 + 390px(에뮬 가능) · 서비스 워커 캐시 주의(방문한 청크는 캐시 폴백으로 뜬다 — 청크 실패는 **처음 여는 lazy 화면**으로 재현 · 필요하면 SW 해제 후).

### K. stage-77·V3-12와의 경계(필수)

- **stage-77**(착수 전 — `api/types.ts` 생성 타입 교체 · `api/clientTypes.ts` 신설 · OpenAPI 스냅숏·CI 신선도)은 `client.ts`의 `ApiErrorBody`·`Paginated<T>`를 손대지 않는다(그쪽 §2 E·§4). 이 stage의 `client.ts` 변경은 **런타임 로직만**(타입 이름·모양 무변 · 생성자 인자 선택화만) → 충돌 최소.
- 이 stage는 `api/*.ts`의 훅 옵션(`meta`·선택 인자)을 손대고 stage-77 PR-C는 같은 파일의 타입 import·응답 별칭(`documents.ts:64`·`embeds.ts:13` 등)을 손댈 수 있다 — **구현 순서 무관 · 충돌 시 나중에 머지하는 쪽이 rebase + `npm run build` 재실행 + `dist` 재커밋**(dist는 항상 충돌한다 — 손으로 합치지 않고 재빌드).
- **V3-12**(초기 로드 분할 — 선행 = 이 단계)는 §2 E의 `PageFallback`·`RouteErrorBoundary`를 그대로 재사용한다(새 경계·새 fallback 0).

### L. 마스터 §5 F 행 추가 없음(위임 판정)

- 근거: 토스트·경계 화면·제출·이탈 저장 실패 안내는 **기존 기능 전반의 실패 표면**(횡단 정비)이지 사용자가 고르는 새 기능이 아니다 — M45(세션 연속성 · stage-72)가 "기존 기능의 동작 확장"으로 F 행을 두지 않은 전례와 같다. 버전 영향은 "새 UI 표면"이라 핵심(§14 **M46** 행만).

## 3. 체크리스트

**백엔드 = 0**(변경 없음 — V-3에서 diff 0 확인). **PR 분할 권고**(각각 독립 머지 · 구현 PR마다 `stage-reviewer` 검토 · 각 PR `npm run build` + `dist` 커밋): **PR-A** 기반(F-1~F-9 — 클라이언트 방어 · `errMsg` 치환 · 토스트 · `MutationCache` + 분류 · 경계·fallback · 폴링 가드) → **PR-B** 제출 실패 표시(F-10) → **PR-C** 이탈 저장 실패 복구(F-11~F-14 — 편집기 2표면). PR-B는 작으면 PR-A에 합쳐도 된다(합치면 §7 명기). PR-C는 편집기 표면이라 단독 권고.

### 묶음 B — 착수 실측(구현자 · 코드 0)

- [x] B-0 실화면 실측(`v3.plan.md` §7 이행분 — §2 J 임시 서버 · PC + 390px): ⓐ 서버를 끈 상태의 **현행 기준선** — 퀴즈 답 선택 · 학습 문제 답 선택 · 플래시카드 판정 · 북마크 토글 · 노트 편집 후 다른 화면 이동 · 문서 편집 후 [편집 종료]/이동 · 처음 여는 lazy 화면(`/notes`·`/trash`) 이동 · 정적 화면 이동 각 경로에서 **무엇이 보이는지(무표시·영어 문구·빈 화면)** 기록 ⓑ 라우트 24 전수: 조회 실패 시 화면 안 표시 유무(§2 C 마지막 줄 대상 목록) ⓒ 뮤테이션 87 전수 분류표(훅 · 소비처 · 분류 `local`/`background`/기본 · 혼합 여부 · `errorTitle`) → §7 ⓓ 성공 흔적 없는 동작 목록(§2 C 성공 토스트 대상 — 0건 가능) ⓔ 오류 문구 지점 재Grep(§1 55 대비 변동 시 §2 D 규칙으로 재분류) ⓕ 전제 확인: `useSubmitAttempt` 소비처 4 · 제출 실패 뒤 같은 보기 재선택 가능(가드 해제) · 언마운트 저장 2곳 외 0 — 하나라도 어긋나면 **구현 중단 → 메인 세션 보고**
- [x] B-1 기준선 수치: `npm run typecheck` 0 · `lint:ci` 경고 수 · `verify` 통과 수 · `build` 엔트리 청크 바이트(R37) · `invariant-scan.ps1` PASS

### 묶음 F — 프론트(frontend-dev · PR-A → PR-B → PR-C)

**PR-A — 기반**

- [x] F-1 `api/client.ts` 런타임 방어(§2 D ①~④ — `fetch` try/catch → `ApiError(0, NETWORK_ERROR)` · 비JSON·파싱 실패 → `body` undefined · 생성자 `body?.error?.message` · 인자 선택화) — `ApiErrorBody`·`Paginated<T>` 무접촉(§2 K)
- [x] F-2 `utils/errMsg.ts` 신설 + 치환(§2 D — 동일 헬퍼 41 정의 삭제·import · `importShared.ts` export 삭제 + 3파일 경로 · 인라인 12) · 제외 2 유지(`ThemeCustomSection` → 이름 `themeErrMsg` · 기본 분기만 `errMsg` 사용 가능 · `ImageCropDialog` 무변) · `fallback` 문구 무변
- [x] F-3 `stores/toast.ts` 신설(§2 B — `toast.success`·`toast.error`·`dismissToast` · 중복 합치기 · 최대 3 · React 밖 호출 가능)
- [x] F-4 `components/ToastViewport.tsx` 신설(§2 A·B — 하단 중앙 · 모바일 탭 위 safe-area · `z-[60]` · `pointer-events` · 성공 4초 + 정지 규칙(타이머 ref) · 실패 유지 · `role` · 토큰 클래스만) + `main.tsx`에 `<App/>` 바깥 1회 마운트
- [x] F-5 `api/queryClient.ts` 신설(§2 C — `QueryClient` 이동 · `defaultOptions` 무변 · `MutationCache.onError` · `Register` 타입) + `main.tsx` 교체
- [x] F-6 뮤테이션 분류 적용(B-0 ⓒ 표대로 — `meta.errorSurface` · `errorTitle`(학습 루프 계열 필수) · 혼합 훅 선택 인자) · 조회 무표시 라우트에 오류 1줄(B-0 ⓑ 대상만) · 성공 토스트(B-0 ⓓ 대상만)
- [x] F-7 `components/RouteErrorBoundary.tsx` 신설(§2 E — 클래스 경계 · `resetKey` · `variant` · `isChunkLoadError` export · 문구·버튼 · 자동 새로고침 0) + `App.tsx` `<Routes>` 감싸기(`useLocation().pathname`) + `main.tsx` 루트 경계
- [x] F-8 `components/PageFallback.tsx` 신설(§2 E — 200ms 지연 · `Skeleton` · `role="status"`) + `App.tsx` `fallback={null}` 4곳 교체
- [x] F-9 `LlmEngineSection.tsx` 폴링 가드 `inFlightRef`(§2 H) + `useRefreshLlmStatus` 폴링 쪽 `background`

**PR-B — 제출 실패 표시**

- [x] F-10 `QuizRun.tsx:323` · `Study.tsx:346` · `Study.tsx:947`에 `onError` → 화면 안 1줄(§2 F — 보기 아래 `role="alert"` · 재선택 = 재제출 · 성공·이동 시 소멸) · `useSubmitAttempt` `local`

**PR-C — 이탈 저장 실패 복구**

- [x] F-11 `editor2/lib/unsavedEdits.ts` 신설(§2 G — 키 `studyhub.<surface>.unsaved.<id>` · 값 `{v:1, savedAt, payload}` · 검증 · 1,500,000자 상한 · `'ok'|'too_large'|'failed'` · 만료 0 · 읽기·쓰기·삭제)
- [x] F-12 언마운트 저장 2곳을 `mutateAsync(payload).catch(…)`로(§2 G — 보존 + 실패 토스트 2문구) · 저장 훅 2개 `local` · 기존 가드·스냅샷 삭제 순서 무변 · StrictMode 합성 언마운트에서 보존 오기록 0 확인(개발 서버)
- [x] F-13 복구 안내 띠(노트 편집 · 문서 편집) — [되살리기](스냅샷 형태 변환 → 복귀 적용 함수 → 자동 저장 · 있는 필드만 · `unsupported` 방어) · [버리기](`ConfirmDialog` danger) · 지우는 때 3규칙 · 크래시 복구 다이얼로그 우선
- [x] F-14 문서 상세 보기 모드 1줄 안내 "저장하지 못한 편집이 있습니다 — [편집 열기]"(§2 G)

**공통(PR마다)**

- [x] F-15 `scripts/s78-feedback-surface.mjs` 신설(§2 I ⓐ~ⓖ — PR-A에서 ⓐ~ⓓ·ⓕ·ⓖ · PR-C에서 ⓔ 추가) + `scripts/verify.mjs` 목록에 `s78-feedback-surface` 1줄(머리 주석 개수 갱신)
- [x] F-16 PR마다 `npm run build` + `frontend/dist` 커밋 · 엔트리 청크 Δ 기록(R37 — 기준선 대비 · 앱 셸 증가 허용 · 사유 기록)

### 묶음 V — 검증

- [x] V-1 PR마다 `npm run typecheck` 0 · `lint:ci`(경고 ≤ B-1 기준선) · `verify`(s78 포함 전부 통과) · `node scripts/source-hash.mjs --check`(빌드 커밋 뒤) · `build` 통과
- [x] V-2 `invariant-scan.ps1` **PASS**(새 색 리터럴 0 — 기준선 갱신 금지) · `run-tests.ps1 -Full` B-1 대비 새 실패 0(백엔드 무변 — 기지 환경 의존 `applied_exam` 실패는 같은 집합이면 통과)
- [x] V-3 백엔드 diff 0: `git diff --stat <기준 main> -- backend` = 0 · 신규 의존 0(`package.json`·`package-lock.json` 의존 블록 diff 0)
- [x] V-4 **서버 꺼짐 실측**(§2 I·J — PC + 390px): ⓐ 퀴즈·학습 문제 답 선택 → 보기 아래 실패 줄 · 서버 재기동 뒤 같은 보기 재선택 → 정상 채점 ⓑ 플래시카드 판정·북마크 토글 → 실패 토스트(중복 합치기 — 연속 실패에도 1개) ⓒ 노트 편집 → 다른 화면 이동 → 실패 토스트("보관했습니다") → 서버 재기동 → 노트 재진입 → 안내 띠 → [되살리기] → 내용 복귀 + 자동 저장 성공 → 키 삭제 확인 ⓓ 문서 편집 → 이동 → 같은 흐름 + 상세 보기 모드 1줄 ⓔ 처음 여는 lazy 화면 이동 → 청크 실패 경계 화면 · [새로고침] ⓕ 정적 화면 이동 → 화면 안 오류 1줄(무표시 0) ⓖ 모달이 열린 채 실패 → 토스트가 가림막 위 · [닫기] 동작 ⓗ 390px에서 토스트가 하단 탭에 가려지지 않음 · 성공 토스트 4초 소멸·호버 정지 · 실패 유지 — 결과만 §7(콘솔 오류 문구 패턴 필터)
- [x] V-5 **렌더 예외 주입**(로컬 · 되돌림 필수): 페이지 1곳에 임시 `throw` → 셸 유지 + 경계 화면 · [다시 시도] · 다른 화면 이동 시 초기화 → 되돌림 · 결과만 §7
- [x] V-6 잔존 Grep: `instanceof ApiError \? \w+\.message` 0(`utils/errMsg.ts` 제외) · `function errMsg` 정의 0(같음) · `fallback=\{null\}` = `NoteFormattingToolbar.tsx` 1곳만 · `refreshStatus.isPending` 0
- [x] V-7 서버 정리: 임시 서버 PID 종료 + 8765 리스너 부재 확인(§2 J) · 실 `study.db` 크기·수정 시각 무변
- [x] V-8 `stage-reviewer`(Opus) — 구현 PR마다: 특히 ① 상태 0 `ApiError`가 기존 상태 분기·재시도 판정에 새로 걸리지 않는지 ② 분류표의 `local` 판정이 실제 화면 표시와 맞는지(문구 없는 `onError`를 표시로 치지 않았는지) ③ 토스트가 포커스를 빼앗지 않는지·`role` ④ 경계 `resetKey`·청크 판정·자동 새로고침 0 ⑤ 언마운트 `mutateAsync`가 StrictMode 합성 언마운트에서 거짓 보존을 만들지 않는지 · 지우는 때 3규칙 ⑥ [되살리기]가 체크포인트를 옮기지 않는지 · 불변 규칙 1(실패 표시에 정답·해설 0)

### 묶음 D — 문서

- [x] D-1 설계 screens §5.19 `[S78]` 신설 + §7 `[S78]` + 포인터(§5.3·§5.5·§5.6·§5.16) + 색인 머리말 Design v2.01(**편성 시 완료 2026-12-12** — v1.98 줄 archive 이동)
- [x] D-2 설계 `[S78]`의 "착수 전" → "구현 실측 확정(날짜)" + 편차 기록 + 색인 머리말 다음 판번(완료 시 — 편차 0이어도 판번 · 머리말 회전 의무)
- [x] D-3 매뉴얼 `docs/manual/user-manual.html` — 알림(토스트) 1단락 · 저장하지 못한 편집 되살리기 1단락 · 화면 오류 시 [새로고침] 1단락(사용자 표면 변경)
- [x] D-4 §7 완료 기록 — B-0 실측표 · 뮤테이션 분류표 · 치환 수(확정) · 엔트리 청크 Δ · 서버 꺼짐 실측 결과 · 서버 정리 기록 · 체크박스 `[x]` 갱신(불변 규칙 10)

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **삭제 "실행 취소" 토스트**(D-V3 ⓑ — 사용자가 ⓐ 선택) · 확인창 대체 · 탐색 지역 띠(S64)의 전역 토스트 이전.
- **기존 인라인 성공 문구 30곳의 토스트 이전**(§1 — 화면 안 표시가 정본 · 대상은 §2 C "흔적 없는 동작"만).
- **조회(쿼리) 실패 전역 토스트**(`QueryCache.onError`) · 전역 "오프라인/서버 꺼짐" 배너 · 연결 상태 폴링.
- **서버 재접속 시 자동 재전송**(실패 뮤테이션 큐 · 오프라인 큐) · 탭 닫기·브라우저 종료 중 저장(`sendBeacon` 등 — 현행 `beforeunload` 경고 유지) · 보존본 만료·개수 정리 · 삭제된 노트·문서의 고아 보존 키 청소.
- `DocEditor.tsx`(마크다운 편집 모달)·홈 레이아웃 편집기 등 **언마운트 저장이 없는 표면**의 저장 경로 변경.
- 성공 응답 경로의 비JSON 방어(오류 응답만 — §2 D ④) · 서버 에러 코드 목록·설계 §3 봉투 변경 · 백엔드 일체.
- **V3-10**(풀이 러너 수렴·단축키 · FB-39/D-V1 · `useRevealOnAnswer` 공용화) · **V3-12**(페이지 lazy화 — 이 단계는 부품만 제공) · **V3-14**(폴링 8곳 정리 — 이 단계는 `LlmEngineSection` 가드 1곳만) · 시험 모드 별지(`exam-mode.plan.md`).
- `api/types.ts`·`client.ts` 타입 정비(stage-77 몫 — §2 K) · FB-46 잔여(화면별 부품 치환·터치 타깃).
- 신규 의존(토스트 라이브러리 · Mantine notifications 등 — Mantine은 편집기 지연 청크 전용이라 엔트리에 끌어오면 R37 위반) · 새 색 토큰.
- 범위 밖 발견은 이 문서에 구현을 추가하지 않고 `/backlog`로 새 FB 등재.

## 5. DoD

**실행 검증**

1. **서버를 끈 상태에서** 답안 제출(퀴즈·학습 2곳)·판정 전송·노트 저장(이탈)·문서 저장(이탈)·화면 이동(lazy·정적) 각 경로에 **사용자 안내가 뜬다**(V-4 — 무표시 0 · 영어 원문 0).
2. **렌더 예외 주입 시 백지 대신 경계 화면**(V-5) · 청크 로드 실패 = 경계 화면 + [새로고침](V-4 ⓔ) · `fallback={null}` 4곳 → `PageFallback`.
3. 이탈 저장 실패 → 보존 → 재진입 안내 → [되살리기] → 저장 성공 → 보존 키 삭제(V-4 ⓒⓓ) · [버리기] 확인창 · 보존 실패 시 문구 분기(s78 ⓔ).
4. 토스트: 하단 중앙 · 모바일 탭 위 · 성공 4초(정지 규칙) · 실패 유지 · 중복 합치기 · 최대 3 · 모달 위(V-4 ⓖⓗ · s78 ⓒ).
5. 오류 문구 1곳: 잔존 Grep 0(V-6) · 치환 수 §7 확정 · `MutationCache` 기본 처리·분류표(s78 ⓓ · B-0 ⓒ).
6. 폴링 가드 ref(V-6 · 코드 판독 + 검토).
7. typecheck 0 · `lint:ci` ≤ 기준선 · `verify` 전부(s78 포함) · `build` · dist 신선도 · `invariant-scan.ps1` PASS · CI 2잡(`backend`·`frontend`) green · 백엔드 diff 0 · 신규 의존 0 · 엔트리 청크 Δ 기록.
8. 임시 서버 종료 + 리스너 부재(V-7).

**사용자 확인**(발행 뒤 확인 가능 — 2026-12-08 상시 위임 관례): ⑨ **폰 실기기**에서 실패 토스트가 하단 탭 막대 **위**에 보이고(홈 인디케이터·탭에 가림 0) 성공 토스트가 약 4초 뒤 사라짐 ⑩ PC 사용감 — 토스트 위치·문구·경계 화면·되살리기 띠. **사후 확인 6건**(§2 C·D·E·F·G·H 위임 판정 — 이견 시 해당 규약만 교체).

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.10.1(발행 대기)**(규약 ② 핵심 = MM+1·PP=1 · 완료 순서와 무관하게 같은 번호) — 사용자 말로: "서버가 꺼졌거나 저장이 실패하면 화면 아래에 알림이 뜹니다(실패는 닫을 때까지 · 성공은 잠깐) · 답을 골랐는데 제출이 안 되면 보기 아래에 알려 주고 다시 누르면 다시 제출 · 노트·문서를 저장 못 하고 떠나면 이 브라우저에 보관했다가 다시 열 때 되살리기 · 화면이 깨지면 백지 대신 [새로고침] 화면".
2. 발행 시(release PR): `VERSION` = `2.10.1` · tag · `CLAUDE.md` 머리 버전 줄 1곳 · 이 문서를 `docs/04-archive/stages/`로 `git mv`(이동만).
3. `docs/01-plan/stage-index.md` 78행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **V3-P3 행은 종결하지 않는다**(V3-10 잔여): 상태를 `미편성`으로 되돌리고 비고 머리를 "09 완료(stage-78 · 날짜) · 10 잔여(D-V1 선행)"로(행의 상태·비고만 — 경과 서사 금지) · `scripts/backlog-scan.ps1` PASS 확인. 범위 밖 발견은 `/backlog`로 새 FB.
5. 출처 추기 — `v3.plan.md` V3-09 절 `← 완료(날짜): stage-78` · §6 "ErrorBoundary 0 · 토스트 0 …" 행 `← 완료(날짜): stage-78` · §4 V3-12 "선행: V3-09" 끝 `← 충족(날짜): stage-78`.
6. 마스터 계획 §14 **M46** 행 ✅ + 완료 요약(머리말 판번 · 회전 의무) · 설계 = §3 D-2(머리말 회전 의무 — 넘치는 가장 오래된 `(vX.Y: …)` 줄은 `design-changelog.md` 맨 위로 원문 이동).
7. 매뉴얼 = §3 D-3(사용자 표면 변경).
8. 다음 = `backlog.md`에서 고른다(`/stage-status` 뒤 `/stage-plan`) — V3-P4 V3-12(선행 V3-09 충족) · V3-P3 V3-10(D-V1 선행).

## 7. 완료 기록

### 7.1 경위·판정

- **구현 PR 3개**: PR-A+B #206(F-1~F-10 — PR-B 제출 실패 표시는 작아서 합침 · 머지 2026-12-12) · PR-C #207(F-11~F-14 + 머지 전 검토 경미 정리 — errMsg 치환 5곳 추가 · 정지 중 성공 토스트 타이머 재가동 방지 · 문서 [편집 종료] = 언마운트 저장에 위임 · 머지 2026-12-12) · **완료 PR**(이 사이클 · 2026-12-13 — 확정 검토 경미 3건 수정 + 문서). 머지 당시 검토 판정이 이 문서에 기록되지 않아 **발행 전 stage 전체(`6eb8e3b..3935d18`, dist 제외 103파일) 확정 검토**를 다시 받았다.
- **Opus 확정 검토(2026-12-13)**: **조건부 통과 — 치명 0 · 중요 0 · 경미 4**. V-8 ①~⑥ 전부 통과(⑤는 코드상 — 두 표면 모두 `!dirtyRef.current` 조기 반환으로 StrictMode 합성 언마운트 거짓 보존 0). 경미 처분:
  1. 지우는 때 ③("이미 반영됨" 조용한 삭제) 비교가 표 열 정렬 사이드카를 보지 않음 → 정렬만 바꾼 보존본이 재진입 시 지워질 수 있음 — **수정**(`unsavedEdits.ts` `sidecarsEqual` · 노트·문서 ③ 판정에 사이드카 비교 추가 · 애매하면 "다르다" = 보존 유지 · 기존 equal 함수 무변).
  2. 문서 상세 보기 모드 1줄이 [편집 종료] 직후 실패분을 놓침(닫힘 렌더의 동기 읽기가 비동기 보존보다 먼저) — **실측으로도 재현** → **수정**(보존본 쓰기·삭제 시 같은 탭 이벤트 `studyhub:unsaved-changed` · 상세 화면 구독 재읽기). 수정 뒤 실측: 서버 끈 채 [편집 종료] 직후 1줄 즉시 표시.
  3. 폴링을 별도 인스턴스로 떼면서 수동 [다시 확인]과 폴링이 겹칠 수 있음 — **수정**(세 버튼 `disabled`·"확인 중…" = `refreshStatus.isPending || pollStatus.isPending`).
  4. V-6 문구 "`refreshStatus.isPending` 0"이 글자 그대로는 미충족 — **기록만**: 남은 8곳(`EngineSelect.tsx` 2 · `LlmEngineSection.tsx` 6)은 렌더 중 버튼 표시용(기준선부터 존재) · §2 H가 겨눈 interval 콜백 안 사용 = 0(`inFlightRef`만 읽음) → 충족 판정.
- **수정분 재검토(Opus · 2026-12-13): 통과 — 치명 0 · 중요 0 · 경미 1**(수동 [다시 확인] 비행 중에도 다음 폴링 tick이 나가던 남은 방향 → 수동 호출도 `inFlightRef`를 올리고 `onSettled`에서 내리도록 **수정** — ref 단일 진실). 이벤트 순환·이중 읽기 0 · `parts.sidecar === undefined` 분기 타당 · 회귀 0 판정.

### 7.2 B-0·B-1 (착수 실측 · 기준선)

- B-0은 PR-A 구현 중 코드 실측으로 이행(ⓑ 라우트 전수 → 조회 실패 무표시 보강 = `/print` · `/settings` · `/suggestions` 빈 상태 오표시 · `/docs/:id` 404 외 오류 분기 · ⓓ 성공 흔적 없는 동작 = **0건 → `toast.success` 호출 0** · ⓕ 전제 3건 일치). **ⓐ 서버 꺼짐 "현행 기준선"은 구현 전에 기록되지 않았다** — 종전 동작은 §1 코드 실측(무표시·영어 원문·빈 화면)이 근거이고, 완료 실측 V-4(7.4)로 갈음한다.
- B-1 기준선(main `6eb8e3b`): typecheck 0 · `lint:ci` 상한 21 · verify 13 · 엔트리 청크 1,587,758 B · invariant PASS · 전체 테스트 1737 passed.

### 7.3 확정 수치

- **뮤테이션 분류(재집계 2026-12-13 — `api/*.ts`·`editor2/api/*.ts` Grep · 분류표 정본 = 각 훅의 `meta`)**: `useMutation` **87** = `local` **68** · `background` **1** · 혼합(선택 인자 `errorSurface`) **7** · 기본(토스트) **11**(PR-A 본문 "89 · 기본 13"은 집계 방식 차이 — 이 줄이 확정). 학습 루프 기본 분류 `errorTitle` 필수분 충족(`useSrsAnswer` "판정을 저장하지 못했습니다" · 북마크 "북마크를 저장하지 못했습니다" 등).
- **오류 문구 1곳**: 치환 **58**(PR-A 53 = 헬퍼 41 + 인라인 12 · PR-C 검토 정리 +5) · 제외 2(`ThemeCustomSection` → `themeErrMsg` · `ImageCropDialog` 무변). 잔존 Grep(V-6): `instanceof ApiError ? x.message` 0 · `function errMsg` 0(둘 다 `utils/errMsg.ts` 제외) · `fallback={null}` = `NoteFormattingToolbar.tsx:579` 1곳 · `QueryCache.onError` 0(`getQueryCache()` 조회 1은 무관).
- **엔트리 청크(R37)**: 1,587,758(기준선) → PR-A 1,594,573(**+6,815** — 앱 셸 신설분: 토스트·경계·`queryClient`) → PR-C 1,410,820(**−183,753** — 지연 import 분리 · 초기 로드 목록에 `preload-helper` 1 추가 · 나머지 동일) → 완료 PR 1,411,499(+679) = **순감 −176,259 B**.
- 게이트(완료 PR): typecheck 0 · `lint:ci` 경고 21(상한 무변) · verify **14/14**(s78 포함) · `build` · `source-hash --check` 최신 · invariant **PASS**(기준선 무갱신) · 전체 테스트 **1737 passed · 실패 0** · 백엔드 diff 0 · `package.json`·lock diff 0.

### 7.4 서버 꺼짐·예외 주입 실측(V-4·V-5 — 2026-12-13 · 임시 서버 8765 · 사본 DB(실 DB 읽기 전용 백업 API 복사) · Playwright · PC 1280 + 390)

| 경로 | 결과 |
|---|---|
| ⓐ 퀴즈 답 선택(서버 꺼짐) | 보기 아래 `role=alert` "답안을 제출하지 못했습니다 — 서버에 연결할 수 없습니다 — PC에서 서버가 켜져 있는지 확인해 주세요." + "같은 보기를 다시 누르면 다시 제출합니다" · 토스트 0 · 재선택 = 재제출 시도 |
| ⓐ 학습 문제 카드(`/study/18`) | 같은 줄 · 재기동 뒤 같은 보기 재선택 → "정답입니다" + 해설 · 실패 줄 소멸 |
| ⓑ 북마크 토글 2회 | 토스트 **1개**(중복 합치기) "북마크를 저장하지 못했습니다" + 상세 1줄 · 하단 24px 가운데 · `z-index 60` · 포커스는 누른 버튼 그대로 |
| ⓑ 플래시카드 판정 | **실화면 재현 불가**(사본 DB 오늘 플래시카드 0 · 복습 큐 문제형은 `attempts` 경로) — 같은 기본 토스트 경로를 북마크로 실측 + `useSrsAnswer` `errorTitle` 코드 확인 · s78 ⓓ |
| ⓒ 노트 편집 → 이동 | 토스트 "노트를 저장하지 못했습니다 / 편집 내용은 이 브라우저에 보관했습니다 — 다시 열면 되살릴 수 있습니다" · 키 `studyhub.note.unsaved.21`(`{v:1,savedAt,payload}`) → 재기동 · 재진입 → 띠(저장 시각) → [되살리기] → 본문 복귀 · 자동 저장 "저장됨" · 서버 반영 · 키 삭제 |
| ⓓ 문서 편집 → [편집 종료] | 토스트 "문서를 저장하지 못했습니다 …" · 키 생성 · (수정 전) 보기 모드 1줄 미표시 → 경미 2 수정 뒤 즉시 표시 · 재진입 1줄 → [편집 열기] → 띠 → [되살리기] → 자동 저장 · 서버 반영 · 키 삭제 · [버리기] → 확인창 → 띠·키·1줄 소멸 |
| ⓔ 처음 여는 lazy 화면(`/notes`) | 경계 화면 "화면 파일을 받지 못했습니다" · [새로고침] · [홈으로] · [다시 시도] 없음 · 셸 유지 · 홈 이동 시 경계 해제 · 재기동 뒤 재로드로 회복 |
| ⓕ 정적 화면 이동(오답노트·설정·홈) | 화면 안 한국어 오류 1줄(무표시 0) |
| ⓖ 모달 열린 채 실패 | 퀴즈 [종료] 확인창 위에서 토스트 중심 hit-test = 토스트(가림막 위) · [알림 닫기] → 토스트만 닫힘 · 모달 유지 |
| ⓗ 390px | 토스트 하단 779 / 하단 탭 상단 787 = **8px 위** · 폭 366(좌우 12px) · 가림 0 · 성공 토스트 4초·호버 정지 = 호출처 0건이라 실화면 대상 없음 → s78 ⓒ(가짜 타이머) |
| V-5 렌더 예외(`/print` 쿼리 조건부 임시 `throw` · 되돌림 완료) | 셸 유지 + "화면을 표시하지 못했습니다" · [다시 시도]·[새로고침]·[홈으로] · 접힌 "자세히" = 메시지 1줄 · 계속 던지면 [다시 시도] 뒤에도 경계 유지 · 원인 제거 뒤 회복 · 다른 화면 이동 시 초기화 |

- 실측 중 관찰(정상): 편집 중 페이지 재로드 뒤 재진입 시 크래시 복구 다이얼로그가 띠보다 먼저 뜸(§2 G 우선순위 그대로).

### 7.5 서버 정리(V-7)

- 임시 서버는 띄운 PID만 종료(8회 기동·종료) · 마지막 종료 뒤 8765 리스너 **0** · 실 `study.db` 크기 991,232 B · 수정 시각 2026-12-08 22:50:08 **무변**(사본은 워크트리 안 · 워크트리와 함께 삭제).

### 7.6 범위 밖 발견(`/backlog` 등재 — FB-63)

- ⓐ (검토 · stage-78 이전부터) 자동 저장이 진행 중(`dirty=false · inFlight=true`)일 때 화면을 떠나면 그 저장이 실패해도 언마운트 저장이 돌지 않고 호출별 콜백도 구독자가 없어 불리지 않으며 훅이 `local`이라 토스트도 0 — 편집분·스냅샷이 함께 사라지는 조용한 손실(노트·문서 두 표면).
- ⓑ (실측 · stage-78 이전부터) 문서 상세에서 백그라운드 재조회가 실패하면(예: 서버 꺼짐 중 북마크 실패 → 롤백 재조회) `docQuery.isError || !doc` 분기가 이미 받은 문서 화면 전체를 오류 1줄로 바꾼다(stage-78은 문구만 404/그 밖으로 분기).

### 7.7 사용자 확인(발행 뒤 확인 — 2026-12-08 상시 위임 관례)

- ⑨ 폰 실기기: 실패 토스트가 하단 탭 막대 위에 보이고(홈 인디케이터·탭 가림 0) 성공 토스트가 약 4초 뒤 사라짐(현재 성공 토스트 호출처 0 — 실패 토스트 위치 확인으로 충분) · ⑩ PC 사용감(토스트 위치·문구 · 경계 화면 · 되살리기 띠) · 사후 확인 6건(§2 C·D·E·F·G·H 위임 판정 — 이견 시 해당 규약만 교체). **발행 시점 모두 미실시.**
