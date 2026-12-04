# Stage 61 — 셸·내비: 모바일 탭 라벨 · 드로어 정리(14 → 9)·Esc · 사이드바 그룹 · 제목 위계 · 오버레이 포커스·모달 스택 · scrim 토큰 · 개수 배지 색 + 뒤집기 카드 가려진 면 비활성 (FB-45 · FB-43 동승) (v2.0.x · 사소)

> 상태: **착수 전** · 편성 2026-12-05 · 번호 61 · **사용자 확정 대기 0** — 사용자 확정 2건(모바일 하단 탭 = 아이콘 + 라벨 · 드로어의 탭 중복 5항목 제거 = D-V4 ⓑ · 2026-12-04 회신)은 그대로 싣고, 그 밖의 착수 전 결정(§2 A~I)은 위임 판정 = **권고안 확정 · 이견 시 해당 규약만 변경**(stage-57·59·60 전례 · 이견이 나올 만한 갈림 3건은 §2 B "안내 문구" · §2 C "그룹 이름" · §2 F "배지 색"에 대안 병기).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기"): 내비 **구성 정리**(항목·라우트 추가 0 · 드로어는 탭과 겹치는 5항목만 뺀다)와 **접근성 보강**(포커스 이동·Esc·이름·터치 타깃)이다. 새 기능 표면 0 · DDL 0 · 신규 엔드포인트 0 · 응답 변경 0 · settings 키 0 · 신규 의존 0 · 새 라우트 0 · 기능 퇴역 0 · 백엔드 변경 0. → 산출 버전 = 규약 ② PP+1 = **v2.06.2 예정**(stage-60 v2.06.1이 발행 대기 중 — "선점 없음" 규약대로 완료·발행 순서로 확정 · stage-60과 한 발행 단위로 합류할지는 발행 시점 판정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0(스키마 무변 — 관련 감시 = R37 엔트리 청크 Δ 기록).
> 생성 경위: `backlog.md` §1 **FB-45 전체**(stage-60 범위 밖 발견 2건 포함 — 탭 `NavLink` 이름 없음 · 개수 배지 `bg-wrong`) + §2 **FB-43 동승**(별지 `editor-v2.plan.md` §13 558·549행). `v3.plan.md` V3-11 잔여 중 **Modal 포커스 이동·트랩·복귀·모달 스택 · 오버레이 수렴 · 헤더 터치 타깃 44px · scrim 토큰 · D-V4**를 흡수한다(`Explore.tsx` 태그 필터 고착 · `Study.tsx` 탐색 이동 시 분류 미전달은 FB-46 몫으로 남긴다). 사용자 확정 순서(2026-12-04) = 기반(stage-60 완료) → **셸(이 stage)** → 화면별(FB-46).
> 정본 포인터: 셸 계약 = screens **§5 공통 레이아웃 `[S61]`** · §5.7 `← S61` · §6 `[S61]`(**Design v1.81**) · API 0 · DDL 0 · 불변 규칙 5(색 = `styles/tokens.css` 토큰만)·9·10 · D10/R40(신규 의존 0) · R37(엔트리 청크 Δ 기록 — 기준선 1,543,585 B) · stage-60 산출(`components/ui/` · 토큰 `--surface-overlay`·`shadow-overlay`·`--focus-ring`) 사용 · 발행 절차 = CHANGELOG 머리 규약 ⑤.

## 1. 범위 (프론트 전용 · 백엔드 0 · 코드 실측 2026-12-05)

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep·Read 근거) |
|---|---|---|---|
| **FB-45 탭 라벨**(backlog §1 · 별지 §13 558행) | 결함(식별·접근성) | 모바일 하단 탭 = 아이콘 + 라벨 · 접근 가능한 이름 | `components/Layout.tsx:96` — `{!compact && !collapsed && <span>{item.label}</span>}`(compact = 탭이면 라벨 미렌더) · `:95` `<Icon>`은 `aria-hidden` → 탭 `NavLink`에 이름 0 · 탭 클래스 `:88`(`min-h-[48px] … text-xs`) · 탭바 `:240~244`(`NAV_ITEMS` 5) · 본문 하단 여백 `:235` `pb-[calc(4rem+env(safe-area-inset-bottom))]` |
| **FB-45 드로어**(D-V4 ⓑ) | 구성 정리 + 결함(키보드) | 탭과 겹치는 5항목 제거(14 → 9) · Esc 닫기 · 포커스 이동·트랩·복귀 · 배경 스크롤 잠금 | `Layout.tsx:252~305` — 항목 = `[...NAV_ITEMS, ...DESKTOP_EXTRA_ITEMS, NOTES_NAV_ITEM]` 9 `:276` + 제안함 `:279` + 하단 4(`:282~301`) = 14 · scrim `bg-black/40 :254` · `role="dialog" aria-modal :261~263`은 있으나 **키 처리·포커스 이동 0**(Grep `Escape` — `Layout.tsx` 0건) · 표면 `bg-surface :259`(overlay 단 아님) · 닫기 버튼 `p-1 :271`(28px) |
| **FB-45 사이드바 그룹** | 다듬기 | 상단 10항목을 그룹으로 구분(항목·순서·라우트 무변) | `Layout.tsx:162~172` — `NAV_ITEMS` 5 + `DESKTOP_EXTRA_ITEMS` 3 + 노트 + 제안함 = 10이 `gap-1` 한 줄 나열 · 하단 그룹 `:173~194`(`mt-auto` — 휴지통·설정·LLM 작업·도움말) · 접힘 레일 `w-16 :130` |
| **FB-45 제목 위계** | 결함(접근성) | "Study Hub"를 제목 요소에서 내린다 — 페이지 제목이 유일한 `h1` | `Layout.tsx:134`(사이드바 `h1`) · `:220`(모바일 헤더 `h1`) — 페이지 `h1`과 합쳐 보이는 `h1` 2개. 페이지 `h1` 실측(Grep `<h1` · `*.tsx`): 있음 = 홈·커리큘럼·커리큘럼 상세·문서 상세·모의고사·모의고사 실행·인쇄·퀴즈 설정·오답노트·검색·설정·제안함·휴지통·반입·노트 목록·노트 편집 / **없음 또는 일부 상태만** = 탐색(`pages/Explore.tsx` 0건) · 퀴즈 풀이 중(`QuizRun.tsx:420` 결과 화면만) · 복습 진행 중(`Review.tsx:541` 완료 화면만) · 플래시카드 진행 중(`Flashcards.tsx:218` 완료 화면만) · 학습(`Study.tsx:811·887` 일부 화면) · `DocEditor.tsx:570`은 모달로 뜰 때 페이지 `h1`과 중복 |
| **FB-45 오버레이 포커스**(V3-11 흡수) | 결함(접근성) | 열 때 포커스 안으로 · Tab 트랩 · Esc 1회 = 최상단 1개 · 닫을 때 복귀 | `components/Modal.tsx:16~25` — `window` `keydown` 리스너를 **모달마다** 건다(겹친 모달에서 Esc 1회에 전부 닫힘) · 포커스 이동 코드 0(실측 `focusInside=false` — 별지 558행) · `ConfirmDialog.tsx`(48줄 — `Modal` 래퍼). 자체 오버레이 4곳: `Layout.tsx:252`(드로어) · `JobCenterPanel.tsx:243~254`(Esc 0 · 닫기 `p-1 :261`) · `BackupManager.tsx:138~146` `ForceReloadModal`(닫기 없음 — 의도) · `pages/Explore.tsx:192~195`(모바일 분류 드로어 — `role` 0 · Esc 0). `Modal` 사용처 = 약 30파일(Grep `<Modal\b|<ConfirmDialog\b` — `editor2/**` 4파일 포함)이라 **`Modal` 1곳 수정으로 전부 적용**. 단축키 가드 5곳은 `document.querySelector('[role="dialog"]')` 존재로 판정(`SearchBar.tsx:35` · `Flashcards.tsx:196` · `QuizRun.tsx:171` · `Review.tsx:187` · `Study.tsx:73`) |
| **FB-45 scrim 토큰**(V3-11 흡수 · 불변 5 경계) | 정비 | `bg-black/40` → 토큰 | Grep `bg-black/` = 6파일 9곳: `Modal.tsx:43` · `Layout.tsx:254` · `JobCenterPanel.tsx:244` · `BackupManager.tsx:141` · `pages/Explore.tsx:194` · `editor2/blocknote/toolbar/ImageCropDialog.tsx:198·202·211·215`(자르기 영역 밖 가림막 4면). `styles/tokens.css`에 `--scrim` 없음 · `tailwind.config.js:25~48` `colors`에 `scrim` 없음. 동기 테스트 `backend/tests/test_theme_custom_tokens_sync.py:25` `_VAR_RE` = `--이름: #hex6`만 수집(`rgb()` 선언은 안 잡힘 `:64` 주석) → **테스트 영향 0** |
| **FB-45 개수 배지 색**(stage-60 범위 밖 발견) | 결함(색 의미) | `--wrong`은 채점·오류 전용 — 개수 배지는 다른 색 | `SuggestionsNavBadge.tsx:25`(헤더·레일 숫자 배지) · `:46`(펼침 숫자 배지) · `JobCenterButton.tsx:27`(레일 점) · `:41`(펼침 숫자 배지) — 전부 `bg-wrong text-on-accent`. 설계 §6 `[S60]` "`--wrong`은 채점·오류 전용" |
| **FB-45 헤더 터치 타깃**(V3-11 흡수) | 결함(터치) | 모바일 헤더 아이콘 버튼 44px | `Layout.tsx:216`(☰ `p-1.5` + 아이콘 20px = 32px) · `:227`(설정) · `SearchBar.tsx:59`(검색 열기) · `:85`(검색 닫기) · `SuggestionsNavBadge.tsx:21`(제안함 compact — **접힘 레일과 같은 분기** `Layout.tsx:171·224`) · 헤더 `py-3 :208` |
| **FB-43**(backlog §2 · 별지 §13 549행) | 결함(접근성 — 추정을 구조로 확정) | 뒤집기 카드의 가려진 면을 보조 기술·포커스에서 뺀다 | `components/FlipCard.tsx:113~123` — 앞·뒷면 둘 다 항상 마운트 · `[backface-visibility:hidden]`으로만 가림 · `inert`·`aria-hidden` 0(Grep `inert` 0건). **사용처 2곳이 같은 컴포넌트**: `pages/Flashcards.tsx:325` · `pages/Review.tsx:466`(등재 시 "복습 카드 구조 미확인" → **동일 구조로 확정** — `FlipCard.tsx` 1파일 수정으로 둘 다 해결). 뒷면 안 `ExplanationExtraPanel`의 확인 모달은 `document.body` 포털(`ExplanationExtraPanel.tsx:60~63`) · React `^19.2.7`(`package.json:26` — `inert` 불리언 prop 지원) |

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · **사용자 확정 대기 0**)

### A. 모바일 하단 탭 — 아이콘 + 라벨 (**사용자 확정**)

- 탭 5개·순서·라우트 **무변**(홈·커리큘럼·퀴즈·복습·오답노트 — F39 "탭 추가 금지" 관례 유지).
- 탭 1칸 = 세로 배치 **아이콘 22px + 라벨 12px**(`text-xs` — stage-60 글자 하한) · 간격 2px · 최소 높이 **56px** · 가로는 5등분(`flex-1`). 라벨은 `whitespace-nowrap` · 말줄임 없음(가장 긴 "커리큘럼"·"오답노트" 4자 = 약 48px — 320px 폭에서도 1칸 64px 안).
- 활성 표시 = 색 하나에만 기대지 않는다: 기존 `text-accent bg-accent-soft` 유지 + 라벨 **`font-semibold`** · `aria-current="page"`(`NavLink` 기본 동작 — 제거 금지).
- 접근 가능한 이름 = **보이는 라벨 글자 그대로**(아이콘은 `aria-hidden` 유지 · `aria-label` 덧붙이지 않는다 — 보이는 이름과 같아야 한다). 탭바 `<nav aria-label="하단 탭">` · 사이드바 `<nav aria-label="주 메뉴">`.
- safe-area: 탭바 `pb-[env(safe-area-inset-bottom)]` 현행 유지. 본문 하단 여백 `4rem`(64px) ≥ 탭 56px + 테두리 1px이므로 **`Layout.tsx:235` 무변**. 탭 높이를 56px보다 키우면 이 여백도 같이 바꾼다(구현 실측).
- 접힘 레일·펼침 사이드바·드로어의 `NavButton` 표시는 이 규약의 영향 없음(`compact` 분기만 바뀐다).

### B. 모바일 드로어 — 9항목 (**D-V4 ⓑ 사용자 확정** · S49 "중복 노출은 의도" 판정 번복)

- **번복 기록**(원칙 3): 설계 §5 공통 레이아웃 S49·S55는 "하단 탭바 5개와의 중복 노출은 의도 — 드로어 = 전체 메뉴"였다(FB-8 사용자 원문 "메뉴에 홈·커리큘럼이 빠져 있다"). 그때는 탭이 라벨 없는 이모지라 탭에 무엇이 있는지 읽을 수 없었다 — 이 stage가 탭에 라벨을 붙이므로 중복의 근거가 사라진다. 번복 = 사용자 회신(2026-12-04 · D-V4 ⓑ). 새 원칙 = **"탭 + 드로어 = 전체 메뉴"**.
- **구성·순서(9)**:

| 묶음 | 항목(순서대로) | 머리 |
|---|---|---|
| 상단 | 탐색 · 반입 · 인쇄 · 노트 · 제안함(배지 포함) | 작은 그룹 머리 **"자료"**(§2 C와 같은 이름·모양) |
| 하단(`mt-auto` · 위 구분선) | 휴지통 · 설정 · LLM 작업(배지 포함) · 도움말(새 탭) | 머리 없음(구분선만) |

- 항목 데이터는 사이드바와 **같은 배열**을 쓴다(리터럴 복제 0 — S49 단일 출처 유지). 사이드바 "학습" 묶음(= 탭 5개)만 드로어에서 빠진다.
- 헤더의 제안함·설정 아이콘은 **병존 유지**(S55 판정 그대로).
- **안내 문구는 넣지 않는다**(권고안): "홈·커리큘럼 등은 아래 탭에 있습니다" 같은 1줄은 탭 라벨이 보이는 이상 군더더기다. **대안(이견 시)**: 드로어 머리 아래 `text-xs text-muted` 1줄 추가 — DoD 8 폰 실기기 회신에서 "메뉴에 홈이 없어 헷갈린다"가 나오면 그때 넣는다.
- **동작**(§2 E 공용 훅): 열면 포커스가 드로어 패널로 이동 · Tab은 드로어 안에서 순환 · **Esc로 닫힘** · 닫히면 ☰ 버튼으로 포커스 복귀 · 열려 있는 동안 배경 스크롤 잠금 · 항목 탭 = 라우트 이동 + 닫힘(현행) · 배경(scrim) 탭 = 닫힘(현행). 화면 폭이 768px 이상으로 넓어지면 닫는다(드로어는 `md:hidden`인데 잠금·트랩이 남지 않게).
- **표면**: 패널 `bg-surface-overlay shadow-overlay`(stage-60이 모달·작업 센터에 적용한 overlay 단을 드로어에도) · scrim = `bg-scrim`(§2 F) · 닫기 버튼 = `Button variant="ghost" size="sm" iconOnly icon="close"`(터치에서 44px 히트 영역 — `ui.css` 기존 규칙). 폭(`w-64 max-w-[80vw]`)·safe-area 상단 패딩·`overflow-y-auto`는 무변.

### C. PC 사이드바 그룹 — 항목·순서·라우트 변경 0

- 상단 10항목을 **현행 순서 그대로** 두 묶음으로 나눈다:

| 묶음 | 항목 | 비고 |
|---|---|---|
| **학습** | 홈 · 커리큘럼 · 퀴즈 · 복습 · 오답노트 | = 모바일 탭 5개(같은 배열) |
| **자료** | 탐색 · 반입 · 인쇄 · 노트 · 제안함 | 제안함 = 분류 연결·반입 개선 수신함이라 자료 관리 쪽 |
| (하단 · 머리 없음) | 휴지통 · 설정 · LLM 작업 · 도움말 | 현행 `mt-auto` 묶음 그대로 · 위에 구분선 1줄 추가 |

- **펼침**: 묶음마다 작은 그룹 머리 — `text-xs font-semibold text-muted` · 좌측 정렬(`px-3`) · 위 여백 8px. 머리는 제목 요소가 아니다(`h2` 금지 — 페이지 제목 위계에 끼지 않게). 묶음 = `role="group"` + `aria-labelledby`(머리 `id`).
- **접힘 레일**: 머리 글자는 숨기고 묶음 사이에 **구분선 1줄**(`border-t border-border` · 위아래 4px)만. `role="group"`의 이름은 `aria-label`로 유지.
- 묶음 이름은 권고안이다. **대안(이견 시)**: 머리 글자 없이 구분선만(펼침에서도) — 이름이 어색하다는 회신이면 이쪽으로.
- 항목 추가·삭제·이름 변경·라우트 변경 **0** · 접힘 토글(« / ») · 검색창 · localStorage `sidebar` 계약 무변.
- **stage-54(캡처 · 편성 보류) 영향**: 그 지시서는 "`NAV_ITEMS` 상단 그룹에 '캡처' 1개"로 적혀 있다 — 이 stage 뒤에는 **"자료" 묶음**(사이드바 + 드로어 · 탭 무접촉)에 넣는 것으로 읽는다. stage-54 지시서 문구는 그 stage 착수 문서화 때 고친다(지금은 무접촉 — §6 ⑧).

### D. 제목 위계 — 셸에는 `h1`이 없다

- `Layout.tsx`의 "Study Hub" 2곳(`:134` 사이드바 · `:220` 모바일 헤더)을 **제목이 아닌 브랜드 글자**(`<span>` — 클래스는 현행 그대로)로 바꾼다. 링크로 만들지 않는다(홈 진입은 탭·사이드바에 이미 있다 — 동작 추가 0).
- 결과: 페이지가 `h1`을 가진 화면에서는 보이는 `h1`이 정확히 1개.
- **이 stage에서 페이지에 `h1`을 새로 넣거나 고치지 않는다.** §1 실측의 "없음·일부 상태만" 화면(탐색 · 퀴즈 풀이 중 · 복습·플래시카드 진행 중 · 학습 일부)과 `DocEditor` 모달 안 `h1` 중복은 **FB-46(화면별)로 이월**한다(등록부·별지 FB-46 행에 추기). 그 화면들은 이 stage 뒤 `h1` 0개 상태가 된다(전에는 "Study Hub" 1개 — 페이지 제목 역할은 못 하던 것이라 후퇴 아님).

### E. 오버레이 공용 훅 `useOverlay` — 포커스 이동·트랩·복귀 · 모달 스택 · 스크롤 잠금 (신규 의존 0)

- **신설 1파일**: `frontend/src/hooks/useOverlay.ts`. 시각 부품(Drawer 컴포넌트)은 만들지 않는다 — 드로어 3곳(좌측 내비 · 우측/하단 작업 센터 · 좌측 분류 트리)은 모양이 달라 **동작만 수렴**한다(V3-11 "Drawer 프리미티브" 항목의 이행 형태 = 이 훅).
- **계약**(이름은 구현 재량 · 동작은 고정):

```ts
useOverlay({
  open,            // 기본 true(조건부 마운트 컴포넌트용)
  onClose,
  containerRef,    // role="dialog" 패널 요소
  closeOnEsc,      // 기본 true
  restoreFocus,    // 기본 true
  lockScroll,      // 기본 true
})
```

| # | 동작 | 규칙 |
|---|---|---|
| ① | **스택** | 모듈 수준 스택 1개. 열릴 때 push · 닫힐 때(언마운트 포함) 제거. `window` `keydown` 리스너는 **스택 전체에 1개**(오버레이마다 걸지 않는다) |
| ② | **Esc** | **최상단 1개만** `onClose`. 무시 조건: `ctrl`/`meta`/`alt` 동반(현행 `Modal.tsx:21` 10-1ⓑ 유지) · `event.isComposing`(한글 조합 취소용 Esc) · `event.defaultPrevented`(안쪽 위젯이 먼저 소비) · 최상단의 `closeOnEsc === false` |
| ③ | **열 때 첫 포커스** | 순서대로: (1) 패널 안에 이미 포커스가 있으면 그대로(`autoFocus` 입력 존중) → (2) 패널 안 `[data-autofocus]` 요소 → (3) **패널 자체**(`tabIndex={-1}` · `outline-none` — 패널에 포커스 링을 그리지 않는다). 첫 포커스 가능 요소(대개 닫기 버튼)로 보내지 않는 이유: 긴 내용에서 스크롤이 튀고, 이름(`aria-label`) 낭독 뒤 Tab 1회로 첫 조작에 닿는 편이 예측 가능하다 |
| ④ | **Tab 트랩** | `Tab`/`Shift+Tab` 때 최상단 패널 기준: 포커스가 패널 안 마지막(처음) 요소면 처음(마지막)으로 순환 · 포커스가 패널 자체면 처음(마지막)으로 · 포커스가 `body`면 패널 안 처음으로. **포커스가 패널 밖 다른 요소(예: 편집기 팝오버가 `body`에 띄운 메뉴)에 있으면 개입하지 않는다** — `focusin` 강제 회수는 하지 않는다(편집 표면이 든 모달의 포털 메뉴를 깨지 않기 위해). 포커스 가능 판정 = 링크·버튼·입력·`[tabindex]:not([tabindex="-1"])`·`[contenteditable="true"]` 중 비활성·숨김·`[inert]` 하위 제외 |
| ⑤ | **닫을 때 복귀** | 열릴 때의 `document.activeElement`를 기억했다가 닫힐 때 그 요소가 문서에 남아 있으면 포커스. 겹친 오버레이는 각자 자기 복귀 대상을 가진다(위 것이 닫히면 아래 오버레이 안 트리거로 복귀) |
| ⑥ | **스크롤 잠금** | 참조 계수로 1개 이상 열려 있는 동안 배경 스크롤 컨테이너를 잠근다(이전 값 복원). 잠글 대상은 **착수 시 실측**(문서 스크롤인지 `<main>`인지 — `Layout.tsx:204·235`) · PC에서 스크롤바가 사라지며 본문이 옆으로 밀리면 그 폭만큼 보정 |

- **적용 범위 = `editor2/**` 밖 전면 오버레이 전부(5곳)** — 셸 3곳만 하면 같은 앱에서 Esc가 되는 창과 안 되는 창이 섞인다:

| # | 대상 | 적용 | 비고 |
|---|---|---|---|
| 1 | `Modal.tsx`(→ `ConfirmDialog` + 사용처 전부) | 전 동작 | 자체 `keydown` 리스너(`:16~25`) 제거 → 훅 · 오버레이 mousedown/mouseup 닫기(`:27~39`)는 **무변** · `editor2/**` 안 사용처 4파일은 `Modal` 수정으로 자동 적용(그 파일들 무접촉) |
| 2 | `Layout.tsx` 모바일 드로어 | 전 동작 | §2 B |
| 3 | `JobCenterPanel.tsx` | 전 동작 | Esc 닫기 신설 · 안에서 뜨는 취소 확인(`ConfirmDialog`)이 최상단일 때 Esc = 확인 창만 닫힘 |
| 4 | `BackupManager.tsx` `ForceReloadModal` | `closeOnEsc: false` | 닫기 없는 강제 모달(설계 §4.12) — 포커스 이동·트랩·잠금만 · `[data-autofocus]` = [앱 다시 불러오기] |
| 5 | `pages/Explore.tsx` 모바일 분류 드로어(`:192~195`) | 전 동작 | `role="dialog" aria-modal="true" aria-label="분류"` 부여(단축키 가드 5곳이 이 드로어도 인식) · **패널 표면·그림자(`bg-surface shadow-xl`)는 무접촉**(FB-46 행에 이미 등재) |

- **`ConfirmDialog` 첫 포커스**: `danger`면 **[취소]** · 아니면 [확인](`data-autofocus`) — 삭제 확인에서 Enter 한 번으로 지워지지 않게.
- **범위 밖(§4)**: `DocCard.tsx:76`·`Tree.tsx:109`의 메뉴 바깥 클릭 받이(`fixed inset-0 z-10` — 모달 아님) · `Study.tsx` 집중 모드(오버레이 아님 — 자체 Esc `:74` 유지) · `editor2/**` 자체 패널(`AnchoredPanel`·`FindReplacePanel` — 자체 Esc 유지).
- **기존 단축키 가드와의 관계**: 5곳 모두 `[role="dialog"]` 존재만 본다 → Esc 처리 시점에 오버레이가 아직 DOM에 있으므로 `Study.tsx:73~74`(집중 모드 해제)는 같이 반응하지 않는다(현행과 동일 · V-3에서 확인).

### F. 색 — `--scrim` 토큰 신설 · 개수 배지 색

**`--scrim`**(오버레이 뒤 가림막 — 불변 규칙 5 경계 해소)

| 블록 | 값 | 근거 |
|---|---|---|
| `:root, [data-theme='paper']`("비색 토큰" 옆이 아니라 색 구역에 선언) | `rgb(0 0 0 / 0.4)` | 현행 `bg-black/40`과 같은 값 — 라이트 2벌 시각 무변 |
| `[data-theme='reading']` | 선언 없음 | 시험지 블록 값 사용(공통 의미색과 같은 방식) |
| `.dark` | `rgb(0 0 0 / 0.6)` | 다크는 배경이 이미 어두워 40%로는 뒤 화면과 분리가 약하다(Material 다크 가이드의 scrim 강화 관례) |
| `@media print` | `transparent` | 인쇄물에 검은 막이 찍히지 않게(오버레이 대부분 `print:hidden` — 방어값) |

- Tailwind `colors.scrim = 'var(--scrim)'` → 유틸 **`bg-scrim`**. 불투명도 수식(`bg-scrim/50`)은 쓰지 않는다(토큰에 알파가 들어 있다).
- 값은 **`rgb()` 표기**로 쓴다 — 동기 테스트의 수집 정규식은 `#hex6`만 잡으므로 단언에 끼지 않는다(테스트 파일 무접촉 · 실행으로 확인만). 테마 커스텀(F53 ①)의 축이 아니다(`themeCustomInject.ts` 무접촉).
- 치환 = `bg-black/40` **9곳 전부** → `bg-scrim`(§1 scrim 행). `editor2/blocknote/toolbar/ImageCropDialog.tsx` 4곳은 **클래스 치환만**(구조·동작·크기 무접촉) — stage-60의 "편집 표면 외형 무접촉"은 재설계를 하지 않는다는 뜻이고, 여기 남기면 불변 5 경계의 색 리터럴이 앱에 1파일만 남는다. 다크에서 자르기 가림막이 40% → 60%로 짙어진다(의도 — 자를 영역이 더 또렷). 완료 뒤 Grep `bg-black/` = **0건**.

**개수 배지**(`--wrong` 오용 해소)

- 대상 4지점: `SuggestionsNavBadge.tsx:25·46` · `JobCenterButton.tsx:27`(점)·`:41`.
- **확정: `bg-accent text-on-accent`**(점은 `bg-accent`). 근거: 배지는 "확인할 것이 N건"이라는 **알림**이지 오류가 아니다 · 강조색은 테마마다 `--on-accent`와 쌍으로 대비가 맞춰져 있다 · 새 토큰 0.
- 대비(편성 계산값 — V-2에서 재계산): 숫자 글자 = 시험지 `#ffffff`/`#1f3a8a` **약 10.3:1** · 독서실 `#ffffff`/`#1f4d43` **약 9.5:1** · 다크 `#101626`/`#9cb0ec` **약 8.4:1**(기준 4.5:1). 레일 점(비텍스트 3:1) = 다크 `#9cb0ec`/`#1a1e27` 약 7.8:1 · 라이트 2벌 9:1 이상.
- 활성 내비 항목(`bg-accent-soft text-accent`) 위에서도 배지는 채움 강조색이라 구분된다.
- **대안(이견 시)**: 독서실에서 노랑 `bg-cta text-on-cta`(주 행동색) — 배지가 버튼처럼 읽혀 채택하지 않았다.
- 모양·크기·위치·`99+` 규칙 무변(헤더 44px 상자 안에서의 위치 보정만 — §2 G).
- **범위 밖**: `components/ImproveInbox.tsx:38`의 탭 안 개수 배지도 `bg-wrong`이지만 활성 탭이 `bg-accent`라 같은 색을 쓸 수 없다(반전 처리 필요 · 셸 아님) → FB-46 행에 추기. 그 밖의 `bg-wrong`(실패 건수·오류 상태·위험 버튼·채점)은 의미가 맞으므로 무접촉.

### G. 모바일 헤더 버튼 터치 타깃 44px

- 대상 5개: ☰ 메뉴(`Layout.tsx:216`) · 검색 열기·검색 닫기(`SearchBar.tsx:59·85` — `variant === 'mobile'` 분기만) · 제안함(`SuggestionsNavBadge` compact) · 설정(`Layout.tsx:227`).
- **실제 상자 44×44px**(`h-11 w-11` + 가운데 정렬 · 아이콘 20px 유지) — 히트 영역만 넓히는 `::after` 방식이 아니라 상자 자체를 키운다(헤더는 터치 전용 표면이고 버튼이 붙어 있어 히트 영역끼리 겹친다).
- 헤더 높이 유지: 상하 패딩 `py-3` → `py-1.5`(safe-area 식의 `0.75rem`도 `0.375rem`으로) → 44 + 12 = 56px(현행 32 + 24 = 56px과 같다). 버튼 간격 `gap-1` 유지 — 390px에서 좌(44 + 브랜드) + 우(44 × 3 + 간격)가 한 줄에 들어간다(320px 여유 약 18px — V-3 실측).
- `SuggestionsNavBadge`의 compact 분기는 **접힘 레일과 공유**된다(레일 안쪽 폭 40px — 44px 상자가 넘친다) → 헤더 전용 크기는 **선택 prop 1개**로 받고(이름 구현 재량) 레일 표시는 1px도 바꾸지 않는다. 헤더에서는 숫자 배지 위치를 44px 상자에 맞게 보정.
- 검색 입력이 열린 상태의 입력 높이는 무변(닫기 버튼만 44px).

### H. FB-43 — 뒤집기 카드의 가려진 면 = `inert` + `aria-hidden`

- **수정 1파일**: `components/FlipCard.tsx`. 앞면 상자(`:113`)에 `inert={flipped}` `aria-hidden={flipped}` · 뒷면 상자(`:118`)에 `inert={!flipped}` `aria-hidden={!flipped}`. `Flashcards.tsx`·`Review.tsx`는 무접촉(같은 컴포넌트 — §1).
- **전환 시점 = `flipped`가 바뀌는 즉시**(500ms 회전이 끝나기를 기다리지 않는다) — `inert`는 그리기에 영향이 없어 회전 애니메이션은 그대로다.
- **미마운트를 택하지 않은 이유**: ① 회전 도중 뒷면 내용이 갑자기 나타난다 ② 뒷면 `ExplanationExtraPanel`의 생성 중 표시·접힘 상태가 뒤집을 때마다 초기화된다(stage-59) ③ 카드 높이가 앞면 기준으로 줄었다 늘어난다.
- **간섭 없음 근거(구현자는 V-3 ⓗ로 확인)**:
  - 탭 뒤집기·스와이프 = 바깥 래퍼(`:81~89`)의 포인터 핸들러 — `inert` 면 위의 포인터도 래퍼로 전달된다.
  - 단축키 = 각 페이지의 `window` 리스너 — 포커스 위치와 무관. 포커스가 있던 면이 `inert`가 되면 포커스가 문서로 빠지지만 단축키는 계속 동작한다.
  - 추가 해설 확인 모달 = `body` 포털이라 `inert` 조상 밖(뒷면이 보이는 상태에서만 열 수 있고, 모달이 열려 있는 동안은 `[role="dialog"]` 가드로 뒤집히지 않는다).
  - 추가 해설 패널의 제스처 가드(stage-59 규약 L) 무접촉.
- 래퍼의 `role="button" tabIndex={-1} aria-label`(앞면/뒷면)은 무변. 뒤집기 버튼화·키보드 포커스 진입 개선은 범위 밖(§4).
- **확인 방식**: 스크린리더 실기 대신 **접근성 트리 스냅숏**(임시 서버 · 브라우저 도구) — 앞면 상태에서 정답·해설·추가 해설 글자가 트리에 없고, 뒤집으면 나타나며 앞면 내용이 사라진다. 등재의 "추정 — 미확인"은 이 실측으로 닫는다.

### I. 검증 환경 규약

- 서버 구동 금지 규칙 준수: 브라우저 실측은 **임시 포트 8765 + 사본 DB**(실 `study.db` 무접촉 · 워크트리 격리)로 짧게 띄우고 **종료 + 리스너 부재 확인**을 기록한다. 포트 8000 금지.
- LLM 실호출 0 · 백엔드 코드 변경 0(전체 테스트는 회귀 확인용).

## 3. 체크리스트

실행 순서: **F-A ∥ F-C**(병렬 — 파일 범위 배타) → **F-B**(F-A의 훅·토큰에 의존 · 직렬 후행) → V → D. 묶음 B(백엔드) = **없음**.

### 묶음 F-A — 오버레이 기반(frontend-dev 1 · 선행)

파일 범위: `hooks/useOverlay.ts`(신설) · `styles/tokens.css` · `tailwind.config.js` · `components/Modal.tsx` · `components/ConfirmDialog.tsx` · `components/JobCenterPanel.tsx` · `components/BackupManager.tsx` · `pages/Explore.tsx`(`:192~206` 모바일 분류 드로어 블록만) · `editor2/blocknote/toolbar/ImageCropDialog.tsx`(`bg-black/40` 4곳 클래스만).

- [x] F-A1 `tokens.css` — `--scrim` 3블록 선언(§2 F 표 값 그대로 · `rgb()` 표기 · 독서실 블록 선언 없음) + `tailwind.config.js` `colors.scrim`.
- [x] F-A2 `hooks/useOverlay.ts` — §2 E 계약 ①~⑥(스택 · Esc 최상단 1개와 무시 조건 4 · 첫 포커스 3단 · Tab 순환과 "패널 밖 포커스 무개입" · 복귀 · 스크롤 잠금 참조 계수). 스크롤 컨테이너 실측 결과를 주석 1줄로 남긴다. 신규 의존 0.
- [x] F-A3 `Modal.tsx` — 자체 `keydown` 리스너 제거 → `useOverlay` · 패널에 `ref`·`tabIndex={-1}`·`outline-none` · scrim `bg-scrim` · 오버레이 mousedown/mouseup 닫기 로직 무변 · props 시그니처 무변(사용처 무접촉).
- [x] F-A4 `ConfirmDialog.tsx` — `data-autofocus`: `danger`면 [취소] · 아니면 [확인].
- [x] F-A5 `JobCenterPanel.tsx` — `useOverlay`(`open` prop 연동) · scrim `bg-scrim` · 닫기 버튼(`:257~264`) → `Button ghost sm iconOnly`. 패널 내용·잡 동작 무접촉.
- [x] F-A6 `BackupManager.tsx` `ForceReloadModal` — `useOverlay({ closeOnEsc: false })` · [앱 다시 불러오기]에 `data-autofocus` · scrim `bg-scrim`. 닫기 수단을 만들지 않는다.
- [x] F-A7 `pages/Explore.tsx` 모바일 분류 드로어 — `useOverlay` · `role="dialog" aria-modal="true" aria-label="분류"` · scrim `bg-scrim` · 닫기 버튼 → `Button ghost sm iconOnly`. **패널 표면·그림자·트리 내용·그 밖의 `Explore.tsx` 무접촉**.
- [x] F-A8 `ImageCropDialog.tsx` — `bg-black/40` 4곳 → `bg-scrim`(다른 줄 무접촉).
- [x] F-A9 Grep `bg-black/`(`frontend/src` — `Layout.tsx` 1곳은 F-B 몫) 확인 · `npx tsc --noEmit` 0 → F-B에 인계(훅 import 경로·옵션 이름 확정 통지).

### 묶음 F-B — 셸(frontend-dev 2 · F-A 뒤)

파일 범위: `components/Layout.tsx` · `components/SuggestionsNavBadge.tsx` · `components/JobCenterButton.tsx` · `components/SearchBar.tsx`(`variant === 'mobile'` 분기의 버튼 2개만).

- [x] F-B1 내비 데이터 — 묶음 구조로 정리(§2 C 표: 학습 5 · 자료 4 + 제안함 · 하단 4). 항목·순서·라벨·아이콘·라우트 무변 · 사이드바·탭·드로어가 같은 배열을 쓴다(리터럴 복제 0). 낡은 주석(`:21~48`·`:247~251` "중복 노출은 의도")을 새 규약으로 고친다.
- [x] F-B2 하단 탭 — §2 A(아이콘 22px + 라벨 `text-xs` · 최소 높이 56px · 활성 `font-semibold` · `<nav aria-label="하단 탭">`). 탭 `NavLink`의 접근 가능한 이름 = 보이는 라벨.
- [x] F-B3 사이드바 — §2 C(펼침 = 그룹 머리 2 + 하단 구분선 · 접힘 = 구분선 · `role="group"` 이름 · `<nav aria-label="주 메뉴">`). 접힘 토글·검색·하단 4항목 동작 무변.
- [x] F-B4 드로어 — §2 B(9항목 · "자료" 머리 · 하단 구분선 · `useOverlay` · 표면 `bg-surface-overlay shadow-overlay` · scrim `bg-scrim` · 닫기 = `Button ghost sm iconOnly` · 768px 이상으로 넓어지면 닫힘).
- [x] F-B5 제목 위계 — "Study Hub" `h1` 2곳 → `<span>`(§2 D · 클래스 유지 · 링크화 금지).
- [x] F-B6 헤더 터치 타깃 — §2 G(5개 버튼 44×44px · 헤더 패딩 보정으로 높이 56px 유지 · `SuggestionsNavBadge` 헤더 전용 크기 prop · 레일 표시 무변 · `SearchBar` 모바일 버튼 2개).
- [x] F-B7 개수 배지 — `SuggestionsNavBadge.tsx:25·46` · `JobCenterButton.tsx:27·41`의 `bg-wrong` → `bg-accent`(§2 F). 이 두 파일에 `bg-wrong` 0건.
- [ ] F-B8 `npx tsc --noEmit` 0 · `npm run build` 성공 · Grep `bg-black/`(`frontend/src`) **0건**.

### 묶음 F-C — 뒤집기 카드(frontend-dev 3 · F-A와 병렬)

파일 범위: `components/FlipCard.tsx`.

- [x] F-C1 §2 H — 앞·뒷면 상자에 `inert`·`aria-hidden`(뒤집힘 상태와 반대로) · 그 밖의 줄 무접촉(포인터 핸들러·클래스·props 무변).
- [x] F-C2 `npx tsc --noEmit` 0(React 19 `inert` 불리언 prop — 타입 오류가 나면 보고 후 중단 · 우회 캐스팅 금지).

### 묶음 V — 검증

- [ ] V-1 자동: `npx tsc --noEmit` 0 · `npm run build` 성공(성공/실패 + 엔트리 청크 바이트 — 기준선 **1,543,585 B** 대비 Δ 기록 · R37 · 신규 의존 0) · `scripts/invariant-scan.ps1` PASS(기준선 갱신 0 예상 — 갱신이 필요하면 사유 보고) · `scripts/run-tests.ps1 -Full` 실패 0(`test_theme_custom_tokens_sync.py` 포함 — `--scrim`이 단언에 끼지 않음을 확인) · 편집기 헤드리스 검증 스크립트 묶음(stage-60 V-1과 같은 16개) 전후 동일.
- [ ] V-2 대비 계측(임시 서버 · 3테마 `getComputedStyle`): 개수 배지 글자/배경(`--on-accent`/`--accent`) · 레일 점/표면(`--accent`/`--surface`) · 활성 탭 라벨/배경(`--accent`/`--accent-soft`) · 비활성 탭 라벨/표면(`--text-muted`/`--surface`)을 재계산 → §2 F 값과 대조(본문 4.5:1 · 비텍스트 3:1 미달 0 · 미달이면 보고 후 중단).
- [ ] V-3 브라우저 실측(§2 I 환경 · **PC 1280 / 모바일 390 × 시험지 / 독서실 / 다크 = 6조합** · 가로 넘침 0 · 콘솔 오류 0):
  - ⓐ **탭 라벨**(모바일): 5탭 아이콘 + 라벨이 한 줄로 보이고 잘림 0(390px + **320px** 1회) · 활성 탭 굵기·배경 · 접근성 트리에서 탭 이름 = 라벨 · 본문 마지막 줄이 탭에 가리지 않음.
  - ⓑ **드로어**(모바일): 항목 9개·순서(§2 B) · 탭 5항목 부재 · 제안함·LLM 작업 배지 · 항목 탭 = 이동 + 닫힘 · 844px 세로 무스크롤.
  - ⓒ **키보드만으로 드로어 왕복**: ☰에 포커스 → Enter로 열림 → 포커스가 드로어 안 → Tab 순환이 드로어를 벗어나지 않음 → Esc로 닫힘 → 포커스가 ☰로 복귀 · 열려 있는 동안 배경 스크롤 안 됨.
  - ⓓ **키보드만으로 모달 왕복**: 임의 `Modal`(예: 분류 추가) 열기 → 포커스 안으로(`autoFocus` 입력이 있으면 그 입력) → Tab 순환 → Esc 닫힘 → 트리거로 복귀. 삭제 확인(`ConfirmDialog danger`) = 첫 포커스 [취소].
  - ⓔ **모달 스택**: 작업 센터 패널 → 취소 확인 창 → Esc 1회 = 확인 창만 닫힘(패널 유지) → Esc 1회 더 = 패널 닫힘 → 포커스가 "LLM 작업" 버튼으로. 모달 안 모달 1조합 더(예: 추가 해설 확인 창 안 [변경]이 여는 창이 있으면 그것).
  - ⓕ **편집 표면이 든 모달 회귀**: 문서 편집 모달(`DocEditor`)에서 서식 메뉴·참조 선택 패널 등 `body`에 뜨는 메뉴가 열리고 조작됨(Tab 트랩이 포커스를 빼앗지 않음) · 그 메뉴에서 Esc를 눌렀을 때의 동작을 stage 전과 비교 기록(달라졌으면 보고).
  - ⓖ **그 밖의 오버레이**: 복원 완료 강제 모달은 Esc로 안 닫힘(`closeOnEsc: false` — 실 복원 없이 컴포넌트 수준 확인 가능하면 그것으로 · 불가하면 코드 검토 갈음 기록) · 탐색 모바일 분류 드로어 Esc·포커스 왕복 · 집중 모드(`/study`)에서 모달이 열려 있을 때 Esc가 모달만 닫음.
  - ⓗ **뒤집기 카드**(플래시카드 + 복습 둘 다): 앞면 상태 접근성 트리에 정답·해설·추가 해설 글자 부재 → 뒤집으면 나타나고 앞면 내용 부재 · 탭 뒤집기 · 좌우 스와이프 판정 · 단축키(스페이스·방향키 등 현행 전부) · 회전 애니메이션 · 뒷면 [추가 해설] 버튼 클릭 → 확인 모달 → Esc 닫힘 · 패널 접기/펼치기가 카드를 뒤집지 않음.
  - ⓘ **사이드바**(PC): 펼침 = 그룹 머리 2 + 하단 구분선 · 접힘 = 머리 없음·구분선 · 항목 10 + 4·순서 무변 · 접힘 레일 제안함 배지·LLM 작업 점 위치 무변.
  - ⓙ **제목**: 주요 화면에서 `document.querySelectorAll('h1')` 수 기록 — 페이지 `h1`이 있는 화면 = 1 · §1 "없음" 화면 = 0(이월 확인용).
  - ⓚ **헤더 버튼**(모바일): 5개 버튼 `getBoundingClientRect` 44×44 이상 · 헤더 높이 56px(±1) · 검색 열고 닫기 · 320px에서 한 줄.
  - ⓛ **scrim·배지**: 3테마에서 모달·드로어·작업 센터 뒤 가림막(다크가 더 짙음) · 이미지 자르기 가림막 표시 · 개수 배지가 강조색(빨강 아님) · 인쇄 미리보기에 검은 막 0.
  - 종료 후 리스너 부재 확인 기록.
- [ ] V-4 stage-reviewer(Opus) 검토 — 특히 `useOverlay` 스택·복귀의 언마운트 순서(겹친 오버레이가 동시에 닫힐 때) · 스크롤 잠금 누수(예외·경로 이동 시 잠금 해제) · `Modal` 사용처 회귀(자동 포커스 입력) · `Layout.tsx` 항목 데이터 단일 출처 · `FlipCard` 제스처 무변 · §4 경계 준수.

### 묶음 D — 문서

- [ ] D-1 `docs/manual/user-manual.html` — 모바일 화면 설명: 하단 탭 라벨 · ☰ 메뉴 구성(9항목 — 홈 등 5개는 하단 탭) · Esc로 창·메뉴 닫기(키보드 안내가 있는 절에 1줄) · 사이드바 그룹. 옛 "메뉴에 전체 항목" 서술 정정.
- [ ] D-2 설계 screens §5 공통 레이아웃 `[S61]` · §5.7 `← S61` · §6 `[S61]`을 "편성 · 착수 전" → "구현 실측 확정"으로(편차 기록) · 색인 판번.
- [ ] D-3 이 문서 체크박스 `[x]` · §7 완료 기록(엔트리 청크 Δ · 대비 실측 표 · 스크롤 컨테이너 실측 · ⓕ Esc 비교 기록 · 편차).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **FB-46(화면별 — 다음 stage)**: 페이지에 `h1` 신설·정리(탐색 · 퀴즈 풀이 중 · 복습·플래시카드 진행 중 · 학습 일부 · `DocEditor` 모달 안 `h1` 중복) · `Explore.tsx` 슬라이드 패널 표면(`bg-surface shadow-xl`)·태그 필터 고착(`:79`) · `Study.tsx:186` 탐색 이동 시 분류 미전달 · `ImproveInbox.tsx:38` 탭 안 개수 배지 색 · 탐색 카드·퀴즈 [다음]·문서 스타일 패널·검색 스니펫·커리큘럼·설정 길이 · 나머지 버튼·로딩·페이지 폭 부품 치환.
- **내비 항목·라우트 변경**: 탭 추가·교체(F39) · 사이드바 항목 추가·삭제·이름 변경 · 플래시카드 내비 진입점·복습 3표면 재론(FB-30 잔여) · 캡처 항목(stage-54) · 헤더의 제안함·설정 아이콘 제거.
- **Drawer·BottomSheet 시각 부품**(컴포넌트 신설) · 드로어 스와이프 닫기 · 열림·닫힘 애니메이션 · 포커스 강제 회수(`focusin` 트랩) · `<dialog>` 요소 전환 · 포털 구조 변경.
- **모달이 아닌 팝오버·메뉴**의 Esc·포커스(`DocCard.tsx:76` · `Tree.tsx:109` 등) · 건너뛰기 링크(skip link) · 라우트 이동 시 포커스 관리 · 랜드마크 전면 정리.
- **`editor2/**`**: `ImageCropDialog.tsx`의 scrim 클래스 4곳 외 전부 무접촉(`AnchoredPanel`·`FindReplacePanel`의 자체 Esc·포커스 · `notes.css` · 툴바).
- **뒤집기 카드**: 뒷면 미마운트 · 뒤집기의 버튼 요소화·키보드 포커스 진입 · 제스처·단축키·애니메이션 변경 · `Flashcards.tsx`·`Review.tsx` 수정.
- **색**: `--scrim` 외 토큰 신설·값 변경 0 · scrim을 테마 커스텀 축으로 올리기 · 셸 밖 `bg-wrong` 사용처 정리.
- **터치 타깃 전수 보정**: 모바일 헤더 5개와 이 stage가 손대는 오버레이 닫기 버튼만 — 설정·커리큘럼 상세 등 화면 안 작은 버튼은 FB-46.
- **DDL · API · settings 키 · 신규 의존 · 새 라우트 · 백엔드 코드**: 전부 0. `invariant-scan.ps1` 규칙 추가(`bg-black` 금지 검사 등)는 V3-02(CI·품질 게이트)에서.
- stage-54 캡처 지시서 · V3 계획 단계(V3-P1 이하) 문서와 무접촉(§6 ⑧의 1구 추기 제외).

## 5. DoD

**실행 검증**

1. `tsc` 0 · `npm run build` 성공(엔트리 청크 Δ 기록) · `invariant-scan` PASS · 전체 테스트 실패 0 · 편집기 검증 스크립트 전후 동일 · 신규 의존 0.
2. **탭**: 모바일 5탭이 아이콘 + 12px 이상 라벨 · 접근 가능한 이름 = 라벨 · 320~390px 잘림 0(V-3 ⓐ).
3. **드로어**: 9항목(§2 B 순서) · 키보드만으로 열기 → 순환 → Esc 닫기 → ☰ 복귀 · 배경 스크롤 잠금(ⓑⓒ).
4. **오버레이**: `Modal`·작업 센터·탐색 분류 드로어가 열 때 포커스 안으로 · Tab 순환 · **Esc 1회 = 최상단 1개** · 닫을 때 트리거 복귀 · 삭제 확인 첫 포커스 [취소] · 강제 모달은 Esc 무반응 · 편집 표면 메뉴 회귀 0(ⓓ~ⓖ).
5. **색**: Grep `bg-black/`(`frontend/src`) 0건 · `SuggestionsNavBadge`·`JobCenterButton`에 `bg-wrong` 0건 · V-2 대비 미달 0 · 3테마 scrim 표시 · 인쇄 검은 막 0(ⓛ).
6. **셸 구조**: 사이드바 그룹 2 + 하단(항목 14·순서 무변) · `Layout.tsx`에 `h1` 0 · 페이지 `h1` 있는 화면에서 `h1` = 1 · 헤더 버튼 5개 44px · 헤더 높이 무변(ⓘⓙⓚ).
7. **뒤집기 카드**: 플래시카드·복습 양쪽에서 가려진 면이 접근성 트리·Tab 순서에 없음 · 뒤집기·스와이프·단축키·추가 해설 패널 회귀 0(ⓗ).

**사용자 확인(발행 게이트 — 발행은 회신 후 별도 PR · 저장소 관례)**

8. **폰 실기기**(`http://<PC-IP>:8000`): 하단 탭 라벨이 읽히고 손가락에 걸리지 않음(제스처 바 기종 포함) · ☰ 메뉴 9항목이 헷갈리지 않음("홈이 메뉴에 없다"가 불편하면 회신 — §2 B 대안) · 헤더 버튼 터치 · 메뉴가 열린 채 뒤 화면이 따라 움직이지 않음 · 치명 0.
9. **PC 사용감**: 사이드바 묶음 이름("학습"·"자료")이 자연스러운지(§2 C 대안) · 창이 뜰 때 포커스가 안으로 들어가는 것이 입력 흐름을 방해하지 않는지 · 개수 배지 색(§2 F 대안).

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.06.2(발행 대기)**(완료 시점에 stage-60 v2.06.1 발행 여부로 번호 확정 · stage-60과의 발행 단위 합류 판정을 항목 머리에 명기).
2. `VERSION`은 발행 시(사용자 회신 뒤 release PR)에만 갱신 · tag 동일.
3. `docs/01-plan/stage-index.md` 61행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **FB-45 행(§1)·FB-43 행(§2)을 §4 종결로 이동** · FB-46 행의 "선행 = FB-44(충족)·45"에 FB-45 충족 표기 · V3-P3 행 비고에 "V3-11 일부 stage-61 이행" 1구 · 기준일 줄 추기 · `scripts/backlog-scan.ps1` PASS 확인.
5. 출처 추기 — 별지 `editor-v2.plan.md` §13 FB-45·FB-43 행 `← 완료(날짜): stage-61`.
6. 설계 색인 판번 + screens `[S61]` 실측 확정(D-2). 마스터 계획은 **무접촉**(사소 — M·F 행 없음).
7. 매뉴얼 = **갱신 필요**(D-1).
8. `v3.plan.md` V3-11에 `← stage-61에서 이행` 1구(Modal 포커스·모달 스택 · 오버레이 수렴 · 헤더 터치 타깃 · scrim · D-V4 — 잔여 = Explore 태그 필터 · Study 분류 미전달). stage-54 지시서의 "`NAV_ITEMS` 상단 그룹" 문구는 그 stage 착수 문서화 때 "자료 묶음"으로 고친다(이 stage에서는 고치지 않는다 — 완료 기록에 인계 1줄).
9. 사용감·실기기 회신에서 나온 새 요구(드로어 안내 문구·그룹 이름·배지 색 외의 것)는 별지 §13 FB 등재 + backlog 행(이 문서에 구현 추가 금지).

## 7. 완료 기록

