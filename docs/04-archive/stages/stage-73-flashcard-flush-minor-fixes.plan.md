# Stage 73 — 플래시카드 이탈 시 미전송 판정 확정(FB-60 ⓐⓑⓒ) + 렌더 중 ref 대입 정리(FB-40 ⓕ) + 낡은 위치 포인터 3곳(FB-58 ⓑ) (v2.0.x · 사소)

> 상태: **완료(2026-12-10) · v2.09.2 발행(2026-12-10 · release PR — 사용자 확인 1건·사후 확인 2건 미실시 → 발행 뒤 확인)** — 구현 커밋 `b288902`(브랜치 `stage-73-flashcard-flush` · 기준 main `b322d20`) · Opus 검토 조건부 통과(치명 0 · 중요 0 · 경미 1 — 이 문서 V-5·DoD 8 테스트 경로 오기 정정) · 사후 확인 2건(§2 C·D) = 사용자 미확인 · DoD 9 실사용 = 미실시(발행 뒤 확인) · 경위 = §7. (편성 당시 머리말:) 편성 2026-12-10 · 번호 73 · 기준 = main `436c99e`(v2.09.1) · 선행 = stage-72(V3-08 · v2.09.1 발행) **충족** · 진행 중 stage 0(stage-54 캡처는 착수 전 보류 그대로 — 무접촉) · **사용자 확정 대기 0** — §2는 위임 판정 = 권고안 확정이고 그중 **사후 확인 2건**(§2 C StrictMode 방어 방식 · §2 D 이탈 전송 주인 일원화 — 이견 시 해당 규약만 교체) · 사용자 확인 항목 = §5 실사용 1건(비차단 — 발행 뒤 확인 가능).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기·문서·운영 정비"): 플래시카드 판정 누락 버그픽스 + 프론트 정비 1 + 주석 3. 새 기능 표면 0 · DDL 0 · API 0 · 응답 스키마 0 · settings 키 0 · 세션 저장 스키마(`[S72]`) 0 · 백엔드 동작 0(docstring 1곳) · 신규 의존 0 · 화면 배치 변경 0. → 산출 버전 = 규약 ② PP+1 = **v2.09.2 예정**(완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0.
> 생성 경위: `backlog.md` §2 **FB-60**(별지 §13 — stage-72 검토·스모크 등재 · 분해 권고 "ⓐⓑⓒ = 한 수정 — 다음 프론트 사소 stage 동승") + 동승 **FB-40 ⓕ**(별지 §13 — 마지막 잔여 · `v3.plan.md` §6 매핑은 V3-09였으나 1곳 정비라 사소 선행) + **FB-58 ⓑ**(별지 §13 — 권고 "프론트·스키마·저장소 설정을 건드리는 stage 동승 · 주석·포인터만"). 잔여로 남기는 것: FB-60 ⓓⓔⓕ · FB-58 ⓐⓒⓓⓔ(§4).
> 정본 포인터: 플래시카드 계약 = 설계 `.screens.md` §5.7(F36-⑧ 전송 지연 · `[S72]` 세션 연속성 · **`[S73]` 이탈 전송 — 이 편성에서 추기**) · 상태 = `.screens.md` §7(`[S72]` 저장 스키마 무변 · `[S73]` 1줄 추기) · `srs/answer` = `.api.md` §4.12(무변) · StrictMode 방어 선례 = `frontend/src/editor2/pages/NoteEditPage.tsx:237-242`·`:447-454`(+ 같은 선례 `editor2/documents/DocBlockEditor.tsx:173`·`:246`·`:492`) · 불변 규칙 5·9·10 · D10/R40(신규 의존 0).

## 1. 범위 (코드 실측 2026-12-10 — main `436c99e`)

| 대상 ID(등록부/출처) | 성격 | 요지 | 현행 코드 실측(Grep 근거) |
|---|---|---|---|
| FB-60 ⓐ(backlog §2 · 별지 §13) | 결함(stage-72 이전부터) | 플래시카드 진행 중 앱 안 이동(하단 탭·사이드바·뒤로가기)으로 떠나면 마지막 판정 1건의 `srs/answer` 누락 | `frontend/src/pages/Flashcards.tsx:103-106` 페이지 언마운트 정리 = `reset()` 단독 · `:227-234` 자식 `FlashcardSession` 언마운트 정리 = `getState().pending` 읽고 `srsAnswer.mutate` — React 19.2.8은 **부모 정리 → 자식 정리** 순서라 자식이 `null`을 읽는다(stage-72 검토 실행 확인) |
| FB-60 ⓑ(같음) | 결함 | 복원된 세션의 범위(`scope`)가 현재 URL과 달라 `reset`할 때 미전송 판정 1건 폐기 | `Flashcards.tsx:86` `sessionMismatch` · `:88-91` 효과가 `reset()` 단독 |
| FB-60 ⓒ(같음) | 결함(개발 서버 전용 · 배포본 무영향) | StrictMode 이중 마운트에서 페이지 언마운트 `reset()`이 복원 직후 돌아 복원 불가 | `Flashcards.tsx:103-106`(같은 정리) · `frontend/src/main.tsx:1`·`:20` `<StrictMode>` |
| (관련 — 같은 수정이 건드리는 경로) | — | 세션을 끝내는 경로 2곳 + 판정 교체 경로 1곳 | `Flashcards.tsx:220-225` `leaveTo`(flush → `clearPending` → `reset` → `navigate`) · `:355-360` [종료](`flush(pending)` → `reset` → `navigate('/')`) · `:208-213` `handleGrade`(`flush(pending)` → `grade` — **교체**이지 종료가 아님) · 스토어 `frontend/src/stores/flashcardSession.ts:87` `start` · `:118` `clearPending` · `:120` `reset` · 스토어 사용처 = `pages/Flashcards.tsx` 1곳뿐(Grep) · 전송 훅 `frontend/src/api/srs.ts:30-42` `useSrsAnswer`(성공 시 invalidate 4종) |
| FB-40 ⓕ(backlog §2 · 별지 §13) | 정비 | 렌더 중 ref 대입 | `frontend/src/hooks/useAppUpdate.ts:38-39` `pathRef.current = pathname`(렌더 본문) · 읽는 곳 = `:74`(비동기 `check()` 안) 1곳 |
| FB-58 ⓑ-1(backlog §2 · 별지 §13) | 주석(저장소 설정) | `.gitignore` 주석의 소멸 모듈 포인터 | `.gitignore:9` `convert_service.CONVERT_TMP_DIR` → 현행 `backend/services/storage_paths.py:14` `CONVERT_TMP_DIR = BASE_DIR / "convert_tmp"`(`:9` `from database import BASE_DIR`) |
| FB-58 ⓑ-2(같음) | 주석(프론트) | 미러링 대상 포인터 | `frontend/src/components/CategoryPathField.tsx:11` `convert_service.normalize_category_path` → 현행 `backend/services/category_path.py:19` `normalize_category_path` |
| FB-58 ⓑ-3(같음) | docstring(백엔드) | 얕은 형태 검증 위치 | `backend/schemas/note.py:3-5` "routers/notes.py에서 수행" → 현행 `backend/services/note_service.py:39` `_validate_blocks_shape`(`routers/notes.py`에 해당 로직 0 — Grep) |

범위 확인 Grep(편성 시점): `.gitignore` · `frontend/src/**` · `backend/schemas/**`에서 `convert_service|routers/notes\.py` = 위 3줄뿐.

무접촉 확인: `/review`(`frontend/src/pages/Review.tsx:118-139`)는 미전송 판정을 **같은 컴포넌트의 ref**에 두고 같은 컴포넌트 언마운트 정리에서 보낸다 — 부모·자식 순서 문제 없음 · 저장소 복원 없음(StrictMode 합성 정리 시 ref가 비어 있음) → 이 stage 범위 밖(무변).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · 사용자 확정 대기 0)

### A. 미전송 판정 "꺼내기" — 읽고 비우기 1회(중복 전송 0의 근거)

- 스토어(`stores/flashcardSession.ts`)에 액션 **`takePending(): PendingJudgment | null`** 가산 — `get().pending`을 읽어 non-null이면 `set({ pending: null })` 후 그 값을 돌려준다(동기 1회). `results`(판정 집계)·`index`·`status`는 건드리지 않는다.
- persist는 `set` 때 동기로 저장하므로 꺼낸 순간 `sessionStorage`의 `pending`도 `null` — 전송 직후 새로고침해도 같은 판정이 복원·재전송되지 않는다(종전 대비 개선 · 저장 스키마 무변).
- **결과: 어느 경로가 먼저 돌든 판정 1건은 1번만 전송된다.** 수정이 React의 정리 순서(부모 → 자식)에 기대지 않는다 — React가 순서를 바꿔도 안전.

### B. 세션 종료 헬퍼 1개 — `endFlashcardSession(send)`: 꺼내기 → 전송 → `reset` 순서 고정

- 위치 = `stores/flashcardSession.ts`의 export 함수. React·DOM·`api` import 0 — 전송은 인자 `send: (p: PendingJudgment) => void`로 주입(§2 H 검증 스크립트가 Node에서 직접 부를 수 있게).
- 본문 = `const p = takePending(); if (p) send(p); reset()`.
- **세션을 끝내는 모든 경로가 이 헬퍼를 쓴다**: ① 페이지 언마운트 정리(§2 C — 지연 실행) ② 범위 불일치 효과(§2 E — ⓑ) ③ 완료 화면 `leaveTo`(헬퍼 호출 뒤 `navigate`) ④ 진행 화면 [종료](헬퍼 호출 뒤 `navigate('/')`). ③④는 종전 동작과 같다(전송 → 종료 → 이동) — 경로를 하나로 모으는 것뿐.
- 판정 교체(`handleGrade` — `flush(pending)` → `grade`)는 세션 종료가 아니므로 **종전 그대로**.
- `send` = 컴포넌트의 `useSrsAnswer().mutate`(설계 §4.12 · invalidate 4종 무변). 언마운트 뒤 호출해도 TanStack Query v5는 `useMutation`에 넘긴 mutation 수준 옵션(`onSuccess`)을 실행한다 — 종전 자식 정리(`:228-234`)가 같은 전제를 써 왔다.
- `clearPending`은 ③ 교체 뒤 호출처가 0이 되면 **액션째 제거**(인터페이스 포함).

### C. StrictMode 합성 언마운트 방어 — 페이지 정리는 "한 틱 지연 + 재마운트 시 취소" (**사후 확인**)

- **선례**: `NoteEditPage.tsx:237-242`·`:447-454`(+ `DocBlockEditor.tsx:173`) — "React StrictMode(dev) 합성 언마운트가 파괴적 정리를 밟지 않게 막는다"(노트는 "크래시 복구 결정 전" ref 플래그로 스냅샷 삭제를 막는다).
- **선례를 그대로 옮기지 않는 이유**: 플래시카드에 "복원 표시(`restored`)가 켜진 동안 정리 생략"을 쓰면, 복원 직후 아무 동작 없이 실제로 떠날 때 미전송 판정이 남아 ⓐ가 다른 모양으로 재발한다(노트 스냅샷은 "보존이 맞다"지만 판정은 "보내는 것이 맞다").
- **채택**: 모듈 수준 타이머 1개(ref가 아니라 모듈 변수 — 새 인스턴스 마운트도 취소할 수 있게).
  - `scheduleFlashcardLeave(run)` = 기존 예약이 있으면 취소 후 `window.setTimeout(run, 0)`으로 예약.
  - `cancelFlashcardLeave()` = 예약 취소.
  - 페이지(`FlashcardsPage`) 마운트 효과(의존성 `[]`): **setup에서 `cancelFlashcardLeave()`** · **cleanup에서 `scheduleFlashcardLeave(() => endFlashcardSession(send))`**.
- **근거**: StrictMode(dev)는 마운트 직후 cleanup → setup을 같은 커밋 안에서 동기로 다시 돌린다 → 예약이 곧바로 취소 → 세션·미전송 판정 보존(ⓒ 해소). 실제 언마운트는 setup이 다시 오지 않으므로 다음 틱에 실행(ⓐ 해소). 같은 틱에 플래시카드 페이지가 새로 마운트되면 예약 취소 = 같은 세션 계속(의도된 동작).
- **배포본 체감 차이 = 0**: 세션 종료가 0ms 타이머 1틱 늦어질 뿐 · 자동 새로고침 보류의 이탈 새로고침(`useAppUpdate.ts:16` 1,500ms)보다 먼저 전송이 시작된다.
- 헬퍼 2개도 `stores/flashcardSession.ts`에 둔다(§2 B와 같은 이유 — 순수 · Node 검증 가능).

### D. 이탈 전송 주인 = 페이지 1곳 — 자식 언마운트 flush 제거 (**사후 확인**)

- `FlashcardSession`의 언마운트 정리 효과(`Flashcards.tsx:227-234`)를 **제거**한다.
- 근거(코드 판독 — `:84`·`:118`·`:148`): 자식이 페이지보다 먼저·따로 언마운트되는 경우는 `sessionMatches`가 거짓이 되는 때뿐 — (i) `status === 'idle'`(= `reset` 뒤 → `pending`은 이미 `null`) (ii) 범위 불일치(→ §2 E가 처리). `:118`과 `:148`의 `<FlashcardSession />`은 같은 자리·같은 타입이라 분기 전환으로 재마운트되지 않는다.
- 두 곳이 같은 일을 하면 StrictMode에서 자식의 합성 언마운트가 미전송 판정을 꺼내 보내(dev) 되돌리기가 사라진다 — 주인을 하나로 둬야 §2 C 방어가 완결된다.

### E. 범위 불일치 경로 — ⓑ

- `Flashcards.tsx:88-91` 효과를 `if (sessionMismatch) endFlashcardSession(send)`로 교체(의존성 `[sessionMismatch]` 그대로).
- StrictMode 이중 실행 시 두 번째는 꺼낼 것이 없고 `reset` 반복은 무해 · 앱 안에서 `category_id`만 바뀌는 전환(같은 페이지 인스턴스)도 같은 경로.
- 종전 "범위가 다르면 새 세션"(`[S72]` ①) 규약은 무변 — 버리기 전에 보낸다는 것만 가산.

### F. FB-40 ⓕ — `pathRef` 동기화는 effect에서

- `useAppUpdate.ts:39`의 렌더 본문 대입을 지우고 `useEffect(() => { pathRef.current = pathname }, [pathname])`를 **이 훅의 첫 효과**로 둔다(선언 순서 = 실행 순서 — `:43` 보류 새로고침 효과보다 앞).
- `useRef(pathname)` 초깃값은 유지(첫 `check()` 전에 값 보장).
- 동작 무변 근거: 읽는 곳은 비동기 `check()`(`:74`) 1곳 — 렌더와 커밋 사이 틈은 `/api/app-version` 응답 대기보다 짧다. `useLayoutEffect` 불필요(레이아웃 읽기 0). 보류 라우트 목록(`:27-28`)·`isReloadDeferredPath` 무변.

### G. FB-58 ⓑ — 주석·docstring만(동작 무변 · 다른 줄 무접촉)

| 파일:줄 | 종전 | 교체 |
|---|---|---|
| `.gitignore:9` | `convert_service.CONVERT_TMP_DIR = database.BASE_DIR 기준 — S15 검토 실측` | `services/storage_paths.CONVERT_TMP_DIR = database.BASE_DIR 기준 — S15 검토 실측 · stage-71 이후 위치` |
| `frontend/src/components/CategoryPathField.tsx:11` | `서버(convert_service.normalize_category_path)` | `서버(services/category_path.normalize_category_path)` |
| `backend/schemas/note.py:4-5` | `blocks)은 routers/notes.py에서 수행해` | `blocks)은 services/note_service.py(_validate_blocks_shape)에서 수행해` |

`.gitignore`의 패턴 줄(`/convert_tmp/` 등)은 손대지 않는다.

### H. 검증 — `frontend/scripts/s73-flashcard-leave.mjs` 신설 + `npm run verify` 편입

- 실행 = `node scripts/s73-flashcard-leave.mjs`(frontend/) · `scripts/verify.mjs`의 `SCRIPTS`에 `'s73-flashcard-leave'` 추가(12 → 13) + 머리 주석 "12개" → "13개".
- **부분 1 — 순수(필수)**: `s72-session-persist.mjs`의 jiti 로더 관례로 `src/stores/flashcardSession.ts`를 로드(Node 전역 `sessionStorage` 없음 → 저장소 가드가 흡수). 단언: ① `takePending` 연속 2회 → 첫 번째만 non-null · 뒤 상태 `pending === null` ② `endFlashcardSession(send)` → `send` 1회(같은 `document_id`·`q`) · 뒤 `status === 'idle'` ③ `pending`이 `null`이면 `send` 0회 · `reset`은 수행 ④ `scheduleFlashcardLeave` 직후 동기 `cancelFlashcardLeave` → 타이머 경과 뒤 `run` 0회 ⑤ `schedule`만 → `run` 1회 ⑥ `schedule` 2회 연속 → `run` 1회.
- **부분 2 — React 실측(권고 · ⓐ 재현)**: `jsdom`(기존 devDependency) 전역 + `react-dom/client` `createRoot` + `react`의 `act` + `<StrictMode>`. 페이지 파일(`Flashcards.tsx`)은 로드하지 않는다(라우터·쿼리·`MarkdownView` 의존) — **페이지와 같은 모양의 최소 부모/자식 컴포넌트 + 실제 export 헬퍼**로:
  - ⓟ 전제 고정 — 종전 배선(부모 정리 = `reset()` · 자식 정리 = `getState().pending` 읽기)을 스크립트 안에 재현 → 자식이 `null`을 읽음 = 이 React 판의 정리 순서(부모 → 자식) 기록(새 코드는 이 순서에 의존하지 않는다 — §2 A).
  - ⓐ 새 배선 — 스토어를 `active` + `pending` 있는 상태로 두고 StrictMode 마운트 → 직후 `status === 'active'`·`pending` 보존·`send` 0회(**ⓒ**) → 언마운트 + 타이머 경과 → `send` 1회(그 판정)·`status === 'idle'`(**ⓐ**).
  - ⓑ 범위 불일치 — 다른 `scope` 세션 + `pending`으로 마운트 → `send` 1회 · `idle`(**ⓑ**).
  - jsdom·React 환경 구성이 막히면 부분 2를 빼고 §7에 사유를 적으며 §3 V-4(브라우저 실측)를 **필수로 승격**한다.
- 페이지가 §2 C·D·E 모양을 따르는지는 검토자 코드 판독(§5 DoD 1).

### I. 실측 데이터 원칙

- 플래시카드 판정은 SM-2 상태(`srs_cards`)를 바꾼다 → **사용자 DB(`localhost:8000`)에서 판정하는 브라우저 실측 금지**. 실측은 사본 DB + 임시 포트(8765 · 8000 금지)로만, 끝나면 **종료 + 리스너 부재 확인**(프로세스 일괄 종료 명령 금지 — 띄운 PID만). 사본 준비가 부담이면 V-4는 생략하고 부분 2로 갈음(부분 2가 빠졌다면 생략 불가 — §2 H).

## 3. 체크리스트

### 묶음 F — 프론트(frontend-dev)

- [x] F-1 `stores/flashcardSession.ts`: 인터페이스·구현에 `takePending` 가산(§2 A) · export 함수 `endFlashcardSession(send)`(§2 B) · `scheduleFlashcardLeave(run)`·`cancelFlashcardLeave()`(모듈 변수 타이머 1개 · §2 C) — 주석에 `[S73]`·근거 1줄씩
- [x] F-2 `pages/Flashcards.tsx` `FlashcardsPage`: `useSrsAnswer()` 추가 · `:101-106` 언마운트 효과를 §2 C 모양으로 교체(setup = 취소 · cleanup = 예약) · 위 주석 2줄을 새 규칙으로 갱신(새로고침·탭 폐기는 종전 그대로라는 문장 유지)
- [x] F-3 같은 파일 `:88-91` 범위 불일치 효과 → `endFlashcardSession(send)`(§2 E)
- [x] F-4 `FlashcardSession`: 언마운트 flush 효과(`:227-234`) 제거(§2 D) · `leaveTo`(`:220-225`) = `endFlashcardSession(flush 대체)` → `navigate(to)` · [종료](`:355-360`) = 같은 방식 → `navigate('/')` · `handleGrade` 무변
- [x] F-5 `clearPending` 호출처 0 확인 → 스토어 인터페이스·구현에서 제거(§2 B) · `Flashcards.tsx`에서 쓰이지 않게 된 셀렉터(`:72`·`:179` `reset` · `:178` `clearPending`) 제거
- [x] F-6 `hooks/useAppUpdate.ts`: `:39` 렌더 중 대입 삭제 → 첫 효과로 동기화(§2 F)
- [x] F-7 `components/CategoryPathField.tsx:11` 주석 교체(§2 G)
- [x] F-8 `frontend/scripts/s73-flashcard-leave.mjs` 신설(부분 1 필수 · 부분 2 권고 — §2 H) + `scripts/verify.mjs` 편입·머리 주석 갱신
- [x] F-9 `npm run build` → `frontend/dist` + 소스 해시 파일 갱신분 커밋(CI "dist 신선도" 검사 — 저장소 관례)

### 묶음 B — 주석만(frontend-dev가 함께 처리해도 됨 · 백엔드 동작 0)

- [x] B-1 `backend/schemas/note.py:4-5` docstring 교체(§2 G)
- [x] B-2 `.gitignore:9` 주석 교체(§2 G)

### 묶음 V — 검증

- [x] V-1 `npm run typecheck` 성공 · `npm run lint:ci` 성공(경고 예산 21 — 이 stage가 경고를 늘리지 않음 · 전후 경고 수를 §7에)
- [x] V-2 `npm run verify` 13/13 통과(s72 포함 — `[S72]` 회귀 0)
- [x] V-3 `npm run build` 성공 → `node scripts/source-hash.mjs --check` 통과
- [x] V-4 (선택 — §2 I 조건이면 필수) 사본 DB·임시 포트 브라우저 실측, 네트워크 필터 `srs/answer`: ① 범위 플래시카드 3장 판정 → 하단 탭(또는 사이드바)으로 이동 → `srs/answer` 3건·중복 0 ② 같은 시나리오를 뒤로가기로 ③ 판정 1건 뒤 범위가 다른 `/flashcards?category_id=` 주소 열기 → 미전송 1건 전송 후 새 세션 ④ 판정 뒤 새로고침 → 복원·되돌리기 대상 유지(`[S72]` 회귀 0) ⑤ 완료 화면 [홈으로]·[이어하기로 계속]·진행 화면 [종료] → 각 1건 · 중복 0 — **생략**(§2 H·I 조건: 부분 2 통과 → 필수 승격 아님 · 사용자 DB 판정 금지 · 자동 실측으로 갈음 — §7)
- [x] V-5 `powershell -ExecutionPolicy Bypass -File scripts/run-tests.ps1 -Path tests/test_note_service_characterization.py` 통과(래퍼가 `backend/`로 Push-Location — 경로는 `backend/` 기준 · 편성 시 `backend/tests/…` 오기를 완료 시 정정 — §7)(docstring 변경 import 확인) · `scripts/invariant-scan.ps1` PASS
- [x] V-6 (선택) 개발 서버 StrictMode 복원 — 임시 포트 vite로 판정 1건 뒤 새로고침 → 복원 확인 → 종료 + 리스너 부재 확인. 부분 2 ⓐ의 ⓒ 단언이 통과했으면 생략 가능 — **생략**(부분 2 ⓐ의 ⓒ 단언 통과 — §7)
- [x] V-7 `stage-reviewer`(Opus) 검토 — 특히 §2 C 타이머가 실제 언마운트에서 1회 실행·StrictMode에서 0회인지, 세션 종료 경로 4곳이 전부 헬퍼 경유인지

### 묶음 D — 문서

- [x] D-1 설계 `.screens.md` §5.7 `[S73]` 블록 "착수 전" → "구현 실측 확정(날짜)" + 같은 절 `[S72]` 블록의 "알려진 한계(FB-60)" 앞 3건에 "→ `[S73]` 해소" 표시 · §7 `[S73]` 줄 같은 갱신 · 색인 `study-app.design.md` 머리말 판번 +1(머리말 회전 의무 — 넘치는 가장 오래된 줄은 `docs/04-archive/design-changelog.md` 맨 위로 원문 이동)
- [x] D-2 매뉴얼 `docs/manual/user-manual.html:1690` "다른 화면으로 갔다가 돌아오거나 … 새로 시작합니다" 문장에 "(떠날 때 마지막 판정은 먼저 확정됩니다)" 1구 가산
- [x] D-3 §7 완료 기록 · 체크박스 `[x]` 갱신(불변 규칙 10)

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **FB-60 ⓓ** — 제출 요청 진행 중 새로고침·탭 복제 시 재제출 가능: 서버 쪽 멱등성(답안 중복 제출 판정) 과제 · stage-72 §4 제외 범위 · 실수요 시 별도 결정.
- **FB-60 ⓔ** — 보기 없는 주관식 문항이 퀴즈에 섞이면 진행 막힘: 해당 문항의 `type`·`choices` 데이터 확인이 먼저(반입 품질인지 러너 UI 결손인지) · V3-10 `QuestionCard` 수렴과 경계.
- **FB-60 ⓕ** — 테마 "독서실" → "시스템 따름" 복귀 시 `localStorage.theme_light` 잔류: 의도 여부 확인이 먼저(의도면 종결).
- **FB-58 ⓐ**(`capture.plan.md`·`stage-54-capture-slice-1.plan.md`의 `convert_service` 포인터 — stage-54 착수 문서화 때) · **ⓒ**(`job_runner.py:33`·`jobs/_base.py:64` 낡은 주석 — 다음 잡 계열 백엔드 stage) · **ⓓ**(fetch 임시 경로 2목록 등재 — 같은 stage · 새 동작 테스트 동반) · **ⓔ**(`upload_service.py:17` `SOURCES_IMAGES_DIR` 이름 복사 — FB-57과 묶어 재론).
- `/review`(`Review.tsx`)의 미전송 판정 경로 — 같은 컴포넌트 ref라 이 결함과 무관(§1 무접촉 확인) · 손대지 않는다.
- 세션 저장 스키마·키·버전(`stores/sessionPersist.ts`)·복원 규약(`[S72]`) 변경 · 되돌리기(undo) 규칙 변경 · 플래시카드 화면 배치·문구 변경.
- `srs/answer` 서버 쪽 중복 판정(멱등성) · API·DDL·신규 의존 — 0.
- 자동 새로고침 보류 목록(`useAppUpdate.ts:27-28`)·폴링 주기 변경(FB-40 ⓕ는 ref 대입 위치만).
- `lint:ci` 경고 예산(21) 하향 조정 — 경고가 줄어도 예산은 이 stage에서 바꾸지 않는다(V3-14 정리 몫).
- 범위 밖 발견은 이 문서에 구현을 추가하지 않고 `/backlog`로 새 FB 등재.

## 5. DoD

**실행 검증**

1. **ⓐ**: `s73-flashcard-leave.mjs` 부분 2 ⓐ 통과(부분 2를 뺐다면 V-4 ①② 통과) · 코드 판독 — 페이지 언마운트 정리가 `scheduleFlashcardLeave(() => endFlashcardSession(...))`이고 setup이 `cancelFlashcardLeave()` · `FlashcardSession`에 언마운트 전송 정리 0.
2. **ⓑ**: 부분 2 ⓑ 통과(또는 V-4 ③) · 범위 불일치 효과가 `endFlashcardSession` 경유.
3. **ⓒ**: 부분 2 ⓐ의 StrictMode 마운트 직후 단언 통과(또는 V-6).
4. **중복 전송 0**: 부분 1 ①②⑥ 통과 · 세션을 끝내는 4경로(언마운트·범위 불일치·`leaveTo`·[종료])가 전부 `endFlashcardSession` 경유(Grep: `Flashcards.tsx`에서 `reset()` 직접 호출 0 — 헬퍼 안에만).
5. **`[S72]` 회귀 0**: `npm run verify` 13/13(s72 포함) · `stores/sessionPersist.ts` diff 0 · `PersistedFlashcard` 필드 무변.
6. **FB-40 ⓕ**: `useAppUpdate.ts`의 컴포넌트 렌더 본문에 `.current =` 대입 0(효과·비동기 함수 안 대입만).
7. **FB-58 ⓑ**: `.gitignore` · `frontend/src/**` · `backend/schemas/**`에서 `convert_service|routers/notes\.py` Grep 0건 · 세 파일의 diff가 주석·docstring 줄뿐.
8. `npm run typecheck`·`lint:ci`·`verify`·`build`·`source-hash --check` 통과 · `run-tests.ps1 -Path tests/test_note_service_characterization.py` 통과(완료 시 경로 정정 — §7) · `invariant-scan.ps1` PASS · CI 2잡 통과 · DDL·API·`backend/**` 동작 코드 diff 0.

**사용자 확인**(비차단 — 발행 뒤 확인 가능)

9. 폰 또는 PC 실사용: 플래시카드 몇 장 판정 → 하단 탭(또는 뒤로가기)으로 떠남 → 문서 상세의 SRS 표시(또는 다음 날 복습 큐)에 마지막 카드 판정이 반영돼 있다. 이상 시 FB 등재.

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.09.2(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정 · 규약 ②) — 사용자 말로: "플래시카드를 하단 탭·사이드바·뒤로가기로 떠나도 마지막 판정이 기록된다(종전: 1건 누락)" · "다른 범위 주소로 열 때도 직전 판정을 먼저 기록" · 정비 2건(내부).
2. 발행 시(release PR): `VERSION` = `2.09.2` · tag · `CLAUDE.md` 머리 버전 줄 1곳 · 이 문서를 `docs/04-archive/stages/`로 `git mv`(이동만).
3. `docs/01-plan/stage-index.md` 73행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **FB-40 행 종결 이동**(ⓕ 완료로 전 소항목 종결 → §4 · 상태 `종결(stage-73 · 날짜)`) · **FB-60 행**: 종결하지 않고 상태 `미편성`으로 되돌리며 비고 "ⓐⓑⓒ 완료(stage-73 · 날짜) · ⓓⓔⓕ 잔여" · **FB-58 행**: 같은 방식으로 `미편성` 복귀 + 비고 "ⓑ 완료(stage-73 · 날짜) · ⓐⓒⓓⓔ 잔여" · 경과 서사 추기 금지 · `scripts/backlog-scan.ps1` PASS 확인.
5. 출처 추기 — 별지 `editor-v2.plan.md` §13 **FB-40·FB-58·FB-60** 행 배정 셀 끝에 `← 완료(날짜): stage-73 — …`(완료 소항목·잔여 명시) · `v3.plan.md` §6 매핑 FB-40ⓕ 행에 `← 완료`.
6. 설계 = §3 D-1 · 마스터 계획 = 무접촉(사소 — §14 M 행 없음).
7. 매뉴얼 = §3 D-2(1구 가산).
8. 다음 = `backlog.md`에서 고른다(V3-P3 잔여 09~11은 결정 D-V1·D-V3·D-V4 선행 — `/stage-status` 뒤 `/stage-plan`).

## 7. 완료 기록

### 7.1 구현·검토 (2026-12-10)

- 구현 커밋 `b288902`(브랜치 `stage-73-flashcard-flush` · 기준 main `b322d20`) — `frontend-dev`(opus 승격) 구현 · F-1~F-9 · B-1·B-2 전부 이행(B 묶음 = 주석·docstring만).
- 검토 = `stage-reviewer`(Opus) **조건부 통과 — 치명 0 · 중요 0 · 경미 1**(조건 = 완료 문서 처리 · 아래 7.3). V-7 중점 2건 확인: §2 C 타이머 = 실제 언마운트에서 1회 · StrictMode 합성 언마운트에서 0회 · 세션 종료 4경로(언마운트 · 범위 불일치 · `leaveTo` · [종료]) 전부 `endFlashcardSession` 경유.
- 리뷰어 판독(§2 B 전제 확인): TanStack Query 5.101.4 — 언마운트 뒤 `mutate`도 mutation 수준 `onSuccess`(invalidate 4종)를 실행 · `mutate`는 `useCallback([observer])`로 고정이라 마운트 효과가 첫 렌더의 `send`를 잡아도 낡은 클로저 문제 없음.
- 편차 0 — §2 A~G 규약 그대로(설계 screens §5.7·§7 `[S73]` = 구현 실측 확정 · Design v1.95 · 계약 무변).

### 7.2 검증 결과

| 항목 | 결과 |
|---|---|
| V-1 `typecheck` · `lint:ci` | PASS · 경고 **21 → 21**(예산 21 — 증가 0 · 예산 무변) |
| V-2 `verify` | **13/13**(s72 포함 — `[S72]` 회귀 0) |
| `s73-flashcard-leave.mjs` | **36 PASS / 0 FAIL** — 부분 1(순수 ①~⑥) + 부분 2(jsdom 29.1.1 · React 19.2.8 `<StrictMode>` 실측): ⓟ 종전 배선 = 부모 → 자식 정리 순서 재현(자식이 `null`) · ⓟ' 종전 배선 = StrictMode 세션 소실 재현 · **ⓒ** StrictMode 마운트 직후 `active`·`pending` 보존·`send` 0회 · **ⓐ** 언마운트 + 타이머 뒤 `send` 1회·`idle` · ⓐ' 같은 틱 재마운트 = 예약 취소(세션 계속) · **ⓑ** 범위 불일치 `send` 1회·`idle` |
| V-3 `build` · `source-hash --check` | 성공 · `ec4fc3facd52` up to date |
| V-5 노트 특성 테스트 · invariant | **40 passed**(`-Path tests/test_note_service_characterization.py`) · invariant-scan PASS |
| V-4 브라우저 실측 | **생략** — §2 H: 부분 2 통과로 필수 승격 아님 · §2 I: 사용자 DB 판정 금지 · 자동 실측으로 갈음 |
| V-6 개발 서버 StrictMode | **생략** — 부분 2 ⓐ의 ⓒ 단언 통과(§3 V-6 생략 조건) |
| 계약 | DDL 0 · API 0 · 백엔드 diff = docstring 1줄(`schemas/note.py`) · `stores/sessionPersist.ts` diff 0 · 신규 의존 0 |
| CI 2잡 | PASS(PR #191 — backend 1m48s · frontend 1m54s) |

DoD 대조: 1~7 충족(1·2·3 = 부분 2 · 4 = 부분 1 + 코드 판독 · 5 = verify 13/13 · 6·7 = 검토 판독) · 8 = CI 2잡 외 충족(CI = PR에서 확인) · **9(사용자 실사용) = 미실시**(비차단 — 발행 뒤 확인).

### 7.3 문서 정정 (검토 경미 1)

- 이 문서 §3 V-5와 §5 DoD 8의 테스트 경로가 `-Path backend/tests/test_note_service_characterization.py`로 적혀 있었다 — `scripts/run-tests.ps1`이 `backend/`로 Push-Location하므로 이 경로는 실패한다. 올바른 경로 `-Path tests/test_note_service_characterization.py`로 두 줄을 정정했다(실행 결과 40 passed). 코드 변경 0.

### 7.4 사용자 확인 대기 (비차단)

- **사후 확인 2건** — §2 C(StrictMode 방어 = 세션 종료 한 틱 지연 + 재마운트 시 취소) · §2 D(이탈 전송 주인 = 페이지 1곳 · 자식 언마운트 전송 제거): 사용자 **미확인** 그대로 — 이견 시 해당 규약만 교체.
- **DoD 9 실사용**(플래시카드 판정 뒤 하단 탭·뒤로가기로 떠남 → 마지막 카드 판정 반영): **미실시** — 발행 뒤 확인 · 이상 시 FB 등재.

### 7.5 범위 밖 발견

- 없음(테스트 경로 오기는 7.3에서 이 문서 정정으로 처리).

### 7.6 완료 절차 이행

- CHANGELOG `v2.09.2(발행 대기)` 1항목 · `stage-index.md` 73행 완료 · `backlog.md` FB-40 → §4 종결 · FB-60·FB-58 = `미편성` 복귀(잔여 ⓓⓔⓕ · ⓐⓒⓓⓔ) · 별지 §13 FB-40·FB-58·FB-60 `← 완료(2026-12-10)` 추기 · `v3.plan.md` §6 FB-40ⓕ `← 완료` · 설계 Design v1.95(D-1) · 매뉴얼 10장 1구(D-2).
- 발행(§6 ② — `VERSION` 2.09.2 · tag · `CLAUDE.md` 버전 줄 · 이 문서 archive 이동)은 release PR에서.
