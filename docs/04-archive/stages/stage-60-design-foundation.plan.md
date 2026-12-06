# Stage 60 — 디자인 기반 + 새 비주얼: 토큰 체계 · 공용 부품 · 자체 SVG 아이콘 · 테마 목록(시험지·독서실·다크) + 홈 이어하기 막다른 길 (FB-44 · FB-46ⓐ · F65 · M42) (v2.0.x · 핵심)

> 상태: **발행 완료 — v2.07.2(2026-12-06 · stage-57~64 한 발행 단위 · v2.06.1 합류 · 사용자 위임 발행(2026-12-06 "알아서 발행") — DoD의 사용자 확인 항목은 미회신 그대로 · 발행 후 실사용 이견은 FB 등재로 처리)** · 이하 = 발행 전 기록 그대로 — **완료**(구현·검토 2026-12-04 · PR #123 · **발행 대기 v2.06.1** — DoD 8 사용감 회신 · DoD 9 폰 실기기 회신 뒤 release PR · `VERSION` 무변 · 경위·실측 = §7) · 편성 2026-12-04 · 번호 60 · **사용자 확정 대기 0** — 테마 모델은 사용자 확정(2026-12-04 · 오케스트레이터 전달): **ⓑ 단일 테마 목록**(시험지 · 독서실 · 다크 1벌 + 시스템 따름 — §2 B). 그 밖의 착수 전 결정(§2 A·C~N)은 위임 판정으로 확정 + 대안 표 — **사용자 이견 시 해당 규약만 교체**(stage-57·59 전례 · 이견이 나올 만한 갈림 2건은 §2 D ① · §2 E "다크 주 행동"에 대안 병기).
> **버전 영향: 핵심**(CHANGELOG 머리 규약 ③ — "새 기능 표면 … 사용자 체감이 큰 stage"): **전 화면 외형 변경**(색·모서리·포커스 링·아이콘) + **설정의 테마 선택 표면 재정의**(라이트/다크/시스템 3버튼 → 테마 목록 4항목 · F65). DDL 0 · 신규 엔드포인트 0 · 응답 변경 0 · settings 키 0 · 신규 의존 0 · 새 라우트 0 · 기능 퇴역 0. 백엔드는 **상수 동기 1파일**뿐(§2 F). → 산출 버전 = 규약 ② MM+1·PP=1 = **v2.06.1 예정**(stage-59 v2.05.1이 발행 대기 중 — "선점 없음" 규약대로 완료·발행 순서로 확정 · 발행 시점에 미발행 사소 stage-57·58은 합류 판정 · stage-54 캡처는 그 뒤 번호). 마스터 §14 **M42** · §5 **F65** 추가 · R 신설 0(스키마 무변 — 관련 감시 = R37·R33·R27).
> 생성 경위: `backlog.md` §1 **FB-44 전체** + **FB-46ⓐ 동승**(별지 `editor-v2.plan.md` §13 "2026-12-04 UI/UX 전수 검사" 블록 557·559행). 사용자 확정 결정(2026-12-04): ① 순서 = 기반(이 stage) → 셸(FB-45) → 화면별(FB-46) · V3-P1보다 먼저 ② 아이콘 = 자체 인라인 SVG 라인 아이콘(24 viewBox · stroke currentColor · 의존 0) ③ 비주얼 재설계 — 시안 A "시험지" 색 = 기본 · 시안 C "독서실" 색 = 선택 테마 · 모서리 = 시안 B(카드 14px · 컨트롤 10px) · 색은 시안 hex 그대로가 아니라 통상적인 색 패턴으로 다듬은 확정 토큰 표 ④ 모바일 탭 라벨·드로어 정리(D-V4 ⓑ)는 FB-45 ⑤ 다크 색조합은 검증된 다크 테마 원칙으로 조정 ⑥ **테마 모델 = 단일 목록(다크 1벌) · 시스템 따름 = OS 라이트면 마지막으로 고른 라이트 테마 · OS 다크면 다크**. 시안 = `docs/02-design/mockups/uiux-visual-2026-12-04.html`(`.A`/`.B`/`.C` 변수 블록 78~124행 — `.C.dark`는 채택하지 않는다).
> 정본 포인터: 토큰 계약 = screens **§6 `[S60]`** · 설정 화면 = screens **§5.11 `[S60]`** · §5.1·§5.5 `← S60`(**Design v1.79**) · API 0 · DDL 0 · 불변 규칙 5(색 = `styles/tokens.css` 토큰만)·9·10 · D10/R40(신규 의존 0) · R37(엔트리 청크 Δ 기록) · R33(BlockNote CSS 오버라이드 3곳 재검) · R27(테마 커스텀 대비 게이트 · `?safe_theme=1` 복구 경로) · 발행 절차 = CHANGELOG 머리 규약 ⑤.

## 1. 범위 (프론트 중심 · 백엔드 상수 동기 1파일 · 코드 실측 2026-12-04)

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep 근거) |
|---|---|---|---|
| **FB-44 토큰**(backlog §1 · 별지 §13 557행) | 색 토큰 값 전면 교체 + 비색 토큰 신설 | 시험지·독서실·다크 3세트 + 반경·그림자·포커스·간격 토큰 + Tailwind 매핑 | `frontend/src/styles/tokens.css`(188줄) — `:root :7~68` · `.dark :70~125` · `@media print :128~167` 3세트 **색뿐**(+`--font-base :61`·hex 보정 2). `frontend/tailwind.config.js:7~54` — `colors`만 var() 매핑(`borderRadius`·`boxShadow`·`fontSize` 확장 0). 색 리터럴은 tsx에 0(`text-white` 0건 · hex는 `tokens.css` 102 · `utils/themeCustomPresets.ts` 22 · `themeCustomInject.ts` 4 · `color.ts` 3 · `print.css` 1뿐) → **토큰 값 교체만으로 전 화면 색이 바뀐다**. `rounded*` 유틸 925곳/123파일 · `shadow*` 약 15곳 · `outline-none` 50곳+(`focus:outline-none` 계열) · `focus-visible` 0건 |
| **FB-44 테마 구조**(F65) | 테마 선택 모델 교체 | 테마 목록(시험지·독서실·다크·시스템 따름) · `<html class="dark">` + `data-theme` · 기기별 저장 · 기존 값 이행 · FOUC 방지 | `stores/theme.ts`(54줄) — `ThemeMode = system\|light\|dark :3` · localStorage 키 `theme :5` · `<html class="dark">` 토글 `:17` · 모듈 로드 시 적용 `:42` · 시스템 구독 `:45~53`. `frontend/index.html`(17줄) — **인라인 스크립트 0**(테마는 번들 실행 뒤 적용) · `lang="en" :2` · `theme-color #7e14ff :8`. Tailwind `dark:` 변형 유틸 실사용 **0**(Grep 8건 = `notes.css` 1 · `themeCustomInject.ts` 1 · `themeCustomPresets.ts` 6 — 전부 주석·객체 키) → 다크는 100% 토큰 재정의로 동작 · `.dark` 소비처 = `tokens.css`·`themeCustomInject.ts:98~99`·`notes.css`뿐. 명암 판정 소비처 4곳(`useIsDark` 훅은 **없다** — 각자 `mode`를 읽어 계산): `editor2/blocknote/schema.ts:262~270`(`useEditorTheme`) · `editor2/poc/PocPage.tsx:161~164` · `hooks/useChartColors.ts:39~54` · `pages/Settings.tsx:44~45·400~417`(모드 버튼 3) |
| **FB-44 기존 기능 정합** | 무변 확인 + 기준값 동기 | 테마 커스텀 F53 ① · 문서 스타일 · 인쇄 · 에디터 · 차트 | `utils/themeCustomInject.ts:98~99` — 주입 선택자 `html:not(.dark)`·`html.dark`(특정도 0,1,1) · 색은 `@media screen` 안 `:116~120`. `utils/themeCustomPresets.ts:87~90` `DEFAULT_TOKEN_VALUES`(기본 토큰 사본) · `components/settings/ThemeCustomSection.tsx:62·66`. **백엔드 사본** `backend/services/settings_service.py:64~67`(`_DEFAULT_BG/SURFACE/TEXT/MUTED_HEX`) — `backend/tests/test_theme_custom_tokens_sync.py:91~102·142~145`가 `tokens.css`·프론트 사본과 **값 일치를 단언**. 에디터 `editor2/blocknote/notes.css`(646줄) 참조 토큰 = `--text`·`--surface`·`--surface-raised`·`--text-muted`·`--accent`·`--accent-soft`·`--on-accent`·`--border`·`--bg`·`--warning`·`--correct`·`--mark-yellow`·`--font-base`(전부 유지 이름). 차트 = `hooks/useChartColors.ts:17~34`(`getComputedStyle` — `--accent`·`--accent-soft`·`--correct`·`--wrong`·`--warning`·`--border`·`--text-muted`·`--text`·`--surface`·`--heat-1~5` · 재계산 트리거 = `mode`뿐 `:44~46`) |
| **FB-44 부품** | `components/ui/` 신설 | Button · Card · Input/Select/Textarea · Badge · Skeleton · Icon · PageContainer | `frontend/src/components/ui/` **없음**(Glob). 버튼 클래스 조합 8종 110곳 · `max-w` 9종 · "불러오는 중…" 55곳(등재 실측 — 별지 557행) |
| **FB-44 아이콘** | 자체 SVG 세트 + 아이콘 역할 이모지 교체 | 셸·공용·화면의 아이콘 역할 이모지 → `<Icon>` | 이모지·기호 Grep(`*.tsx`): `components/Layout.tsx:22~46`(내비 배열 10) · `:152·189·216·228·248·271·297` · `JobCenterButton.tsx:25·37` · `SuggestionsNavBadge.tsx:22·42` · `SearchBar.tsx:60·86·94` · `Modal.tsx:63` · `Stepper.tsx:55` · `TagChip.tsx:30` · `BookmarkButton.tsx:30` · `ReportErrorButton.tsx:55` · `JobCenterPanel.tsx:262` · `MiniHistoryChart.tsx:21` · `home/BookmarksWidget.tsx:11` · `home/DDayWidget.tsx:35` · `home/HomeEditor.tsx:442·568` · `settings/LlmEngineSection.tsx:372·692·737` · `settings/QnetKeySection.tsx:56` · `pages/Settings.tsx:27~29` · `Curriculum.tsx:70·112·126` · `CurriculumDetail.tsx:161·373·387` · `DocumentDetail.tsx:540` · `Explore.tsx:202·228·239·291·304` · `Flashcards.tsx:314` · `Home.tsx:111` · `Print.tsx:139` · `QuizRun.tsx:284` · `Review.tsx:221` · `Study.tsx:225·243` · `import/PreviewStep.tsx:468·493`. **제외 대상**(§2 I): `editor2/**` · `components/markdown/DirectiveBlocks.tsx:94~95` · 축하 문구 🎉(`Review.tsx:535` · `Study.tsx:648·748`) |
| **FB-44 글자 하한** | `text-[9~11px]` → 12px | 임의값 작은 글자 치환 | 136곳/53파일(Grep `text-\[(9\|10\|11)px\]`) — 이 중 `editor2/**` 6파일 23곳은 제외(§2 J) → **대상 113곳/47파일** |
| **FB-44 동승** | 1줄 | `<html lang="ko">` | `frontend/index.html:2` |
| **FB-46ⓐ**(backlog §1 · 별지 §13 559행) | 흐름 결함 수정 | 홈 [이어하기]·[오늘 공부 시작] → 기출만 있는 분류에서 막다른 화면 | `components/home/ContinueWidget.tsx:26` · `components/home/DailyStartWidget.tsx:29` → `/study/{category_id}`. `pages/Study.tsx:30` `CONCEPT_TRACK_TYPES = ['concept','question']` · `:55` 트랙 조회(기출 제외) → `:179~194` `items.length === 0`이면 "연결된 문서가 없습니다". 기출 단계는 `ChapterJourney :516~`의 `stage === 'past' :623~641`(`QuizStage types=['past_question']`)에만 있고 **개념 트랙 완료(`finished :201`) 뒤에만 도달**. 단계 유무 판정 = `useCategoryTreePipeline` `stage_progress.question/past_question.total :555~561`. 서버 `ContinueCard`(`backend/schemas/study.py:31~38`)는 `document_type`을 싣지만 프론트 타입(`api/types.ts:376~382`)에는 없음 — 이 수정에 불필요 |

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · **사용자 확정 대기 0**)

### A. 색 설계 원칙과 참조 체계

- **참조한 알려진 체계(출처 성격 1줄)**: 공개 디자인 시스템 가이드의 **원칙**만 차용했다 — Material Design 다크 테마 가이드(순수 검정 회피 · 높이를 그림자 대신 표면 명도 단계로 · 본문 87%/보조 60% 수준 · 강조색은 저채도·고명도 200~300 톤)와 Radix Colors·Tailwind 식 톤 스케일의 **역할 배치 관례**(배경 → 표면 → 테두리 → 채움 → 글자 순으로 명도 단계 사용 · 중립색에 강조색 색상을 약하게 섞는 tinted neutral) · WCAG 2.1 AA(본문 4.5:1 · 큰 글자·비텍스트 3:1). hex 값은 그 체계의 팔레트를 복사한 것이 아니라 시안 A·C의 기준색에서 이 문서가 정했다.
- **톤 스케일 대신 역할 토큰**으로 확정한다(50~900 단계 스케일 미도입) — 현행 코드가 역할 이름(`bg-accent`·`text-muted` …)만 쓰고, 단계 스케일을 열면 화면마다 단계를 고르는 재량이 생긴다(불변 5 취지와 반대). 강조색의 변형은 `hover`·`soft` 2역할로 충분.
- **라이트 2벌(시험지·독서실)**: 종이 톤 배경(순백 회피) + 표면이 배경보다 밝은 2단 · 잉크색 본문 · 강조 1색 · 의미색(정답·오답·경고)은 강조색과 분리. 시안 A의 `#cf2e2e`·`#1f7a4d`는 배경 위 대비가 4.7~4.8:1로 여유가 없어 한 단계 어둡게 조정했다. 독서실의 노랑은 강조색(`--accent`)이 아니라 **주 행동 전용 역할 `--cta`**로 분리한다(시험지에서는 `--cta = --accent`).
- **다크 1벌**(시안 다크 hex 폐기 · 독서실 다크 쌍은 만들지 않는다): ① 배경은 순수 검정이 아닌 **남색 기가 약하게 도는 짙은 중성**(시험지 계열 — 기본 테마와 같은 색상 축) ② 높이 = **표면 명도 4단**(`--bg` → `--surface` → `--surface-raised` → `--surface-overlay`) · 다크에서 그림자 토큰은 카드 `none` ③ 강조색 = 시험지 남색의 **저채도·고명도 톤 `#9cb0ec`** + 그 위 글자는 짙은 색(`--on-accent`) ④ 본문 = 순백 대신 **약 87% 수준 `#e1e4ea`** · 보조 = **약 60% 수준 `#a1a7b3`** ⑤ 의미색 = 다크용 저채도 쌍(`#6fcf97`·`#f28b82`·`#e8b563`) ⑥ **주 행동 강조 = 강조색과 같은 밝은 남색**(`--cta = --accent`) — **독서실 노랑은 다크에 쓰지 않는다**(다크는 독서실의 밤 버전이 아니라 중립 1벌이고, 어두운 배경 위 고채도 노랑 채움은 눈부심이 커서 다크 원칙과 어긋난다).

### B. 테마 모델 — **확정: ⓑ 단일 테마 목록**(사용자 확정 2026-12-04)

- **목록 = 시험지 · 독서실 · 다크 + "시스템 따름"**. 색 세트 3벌 + 인쇄(항상 라이트 · 테마 무관).
- **시스템 따름**: OS가 라이트면 **마지막으로 고른 라이트 테마**(시험지/독서실 · 한 번도 고른 적 없으면 시험지), OS가 다크면 다크. OS 설정이 바뀌면 즉시 따라간다(현행 구독 유지).
- 비교표(기록용 — 채택 경위):

| 비교 축 | ⓐ 직교형(밝기 × 색 테마 · 4벌) | ⓑ 단일 목록형 — **채택** |
|---|---|---|
| 유지할 색 세트 수 | 4벌(독서실 다크 포함) | **3벌** — 다크를 한 벌만 공들여 다듬는다 |
| 저장값 | `theme` 무변 + 새 키 1 | `theme` 값 체계 확장 + 마지막 라이트 키 1 · **`light` → `paper` 이행 1건**(§2 C) |
| `.dark` 클래스 · `dark:` 유틸 | 무변 | **무변**(다크 테마 = `.dark` 부여 — `dark:` 변형 유틸 실사용 0건 · `.dark` 소비처 3파일 실측) |
| 명암 판정 4곳 | `useIsDark()` 수렴 권장 | `useIsDark()` 수렴 **필수**(`mode` 의미가 바뀜 — §2 D ⑥) |
| 테마 커스텀 F53 ① | 1:1 | 라이트 커스텀이 라이트 2벌에 공통으로 얹힘(§2 D ①) |
| 시스템 연동 | 1탭 | 1탭(마지막 라이트 테마를 기억해 하위 선택 없이 해결 — 사용자 명시) |
| 설정 UX | 2축 | **선택 1회** |

### C. 저장 구조·이행·적용 방식·FOUC (DDL 0 · API 0 · settings 키 0)

- **저장 = 기기별 localStorage 2키**(서버 저장 없음 — 첫 페인트 전에 읽어야 하고, 기존 `theme` 키가 같은 관례다. 폰·PC가 각자 고른다):
  - `theme` = `paper` | `reading` | `dark` | `system`(키 이름 유지 · 값 체계만 확장). 없음·알 수 없는 값 = `system`(현행 기본과 동일).
  - `theme_light` = `paper` | `reading` — **마지막으로 고른 라이트 테마**. 사용자가 시험지 또는 독서실을 고를 때마다 갱신. 없음·알 수 없는 값 = `paper`. "시스템 따름"·"다크"를 골라도 이 값은 바뀌지 않는다.
- **이행 규칙(기존 값)**: `light` → `paper` · `dark` → `dark`(동일) · `system` → `system`(동일). 실제로 바뀌는 값은 `light` 하나뿐 — 읽을 때 정규화하고 **1회 되써서** 저장값을 새 체계로 맞춘다(`theme_light`가 없으면 `paper`로 함께 기록). 옛 번들이 새 값 `paper`·`reading`을 읽으면 `system`으로 떨어진다(무해 — 새 빌드 자동 새로고침으로 해소).
- **적용(DOM 계약)**: `resolved` = `theme`이 `system`이면 (OS 다크 ? `dark` : `theme_light`), 아니면 `theme` 그대로.
  - `<html class="dark">` = `resolved === 'dark'`일 때만(기존 계약 그대로 — 에디터 테마·테마 커스텀 선택자·`notes.css` 무파손).
  - `<html data-theme="paper|reading|dark">` = `resolved` 값을 **항상** 붙인다.
- **`tokens.css` 블록 순서와 선택자(계약)**:
  1. `:root, [data-theme='paper']` — 시험지 전체 + 라이트 공통 의미색 + 비색 토큰 + 파생 토큰
  2. `.dark` — 다크 전체
  3. `[data-theme='reading']` — 독서실(고유 값만 — §2 E "프리셋 고유" 행 전부)
  4. `@media print { :root, .dark, [data-theme] { … } }` — 항상 마지막
  - 1~3은 전부 특정도 (0,1,0). `<html>`에서 `.dark`와 `data-theme='reading'`이 **동시에 붙는 일은 없다**(위 DOM 계약)므로 2·3은 충돌하지 않는다. 테마 커스텀 주입 선택자 `html:not(.dark)`·`html.dark`는 (0,1,1)이라 **항상 테마를 이긴다** = 우선순위 **커스텀 > 테마 > 기본**이 선택자만으로 성립(`themeCustomInject.ts` 선택자 무변). 테마 블록 선택자의 특정도를 (0,1,0)보다 올리지 않는다(`html[data-theme=…]`·`.dark[data-theme=…]` 금지 — 커스텀이 진다).
  - 속성 선택자가 `html`에 묶여 있지 않으므로 설정 화면 견본은 `<div data-theme="paper">`·`<div data-theme="reading">`·`<div class="dark" data-theme="dark">`로 그 테마의 **기본 토큰**(bg·surface·border·text·text-muted·accent·cta)을 그대로 쓴다(TS에 hex 0). 파생 토큰(§2 E "파생")은 루트에서 계산돼 상속되므로 견본에서 쓰지 않는다.
- **FOUC**: `index.html` `<head>`에 인라인 스크립트 1개(외부 파일 아님 · 15줄 이내 · 색 리터럴 0) — `theme`·`theme_light`를 읽어 위 이행·`resolved` 판정을 그대로 수행하고 `<html>`에 `dark` 클래스와 `data-theme`을 붙인다(`try/catch` · 저장 실패 무시). 판정식은 `stores/theme.ts`와 **같은 규칙**이어야 한다(스크립트 주석에 "stores/theme.ts와 동기" 명기). 현행은 번들 실행 뒤에야 `dark`가 붙어 다크 사용자가 라이트 배경을 잠깐 본다(실측: 인라인 스크립트 0). `?safe_theme=1`은 커스텀 주입만 건너뛴다(테마는 적용 — 검증된 세트라 복구 경로 대상 아님).
- `index.html:8` `theme-color` = `#1f3a8a`(시험지 강조)로 교체 · `public/manifest.webmanifest`에 같은 키가 있으면 같이(착수 시 확인 · 없으면 무접촉). 정적 메타는 테마를 따라가지 않는다(수용).

### D. 기존 기능과의 정합 (①~⑥)

| # | 대상 | 확정 |
|---|---|---|
| ① | 전역 테마 커스텀 F53 ①(`ui.theme_custom` = `{light, dark}`) | **서버 계약·저장 구조 무변.** `light` 커스텀 = **라이트 계열 공통**(시험지·독서실 어느 쪽에도 얹힌다) · `dark` 커스텀 = 다크. 우선순위 **커스텀 > 테마 > 기본**(§2 C 선택자 계약). **독서실 위에 기존 라이트 커스텀이 얹힐 때**: 커스텀이 지정한 항목(배경·서피스·글자색·강조색·폰트·크기)만 덮이고 지정하지 않은 항목은 독서실 값이 남는다 — 예: 세피아(배경·서피스·강조 지정) + 독서실 → 세피아 배경에 독서실의 본문색·테두리·**노랑 주 행동**이 남는다(`--cta`는 커스텀 축이 아니다). 시험지에서는 `--cta = var(--accent)`라 커스텀 강조색을 따라간다. 파생 토큰(`--accent-hover`·`--focus-ring`)은 식이라 어느 테마에서든 커스텀 강조색을 자동 추종. 화면 문구: 커스텀 카드 탭 이름을 "라이트(시험지·독서실 공통)"·"다크"로, 머리에 "고른 테마 위에 덧씌워집니다" 1줄. 기존 커스텀 "프리셋"(세피아·고대비·소프트 그레이 — `themeCustomPresets.ts:54~73`)은 무변 · 화면 용어 구분: 새 표면 = **"테마"** · 기존 = "커스텀 프리셋". **대안(이견 시)**: 테마별 커스텀(시험지용·독서실용 분리 저장) — `ui.theme_custom` 키 구조와 서버 검증이 바뀌어 이 stage 범위를 넘는다 → 사용감 회신에서 수요가 나오면 FB 등재 |
| ② | 문서 스타일 `--doc-bg-*` · F52 팔레트 `--ink-*`·`--mark-*` · hex 보정 2토큰 | **값 불변 · 테마 무관**(라이트 값 = 시험지·독서실 공통 · 다크 값 = 다크 — 독서실 블록에 선언하지 않는다). 근거: 사용자가 문서에 지정한 색의 의미가 테마에 따라 바뀌면 안 되고, 서버 `_INK_HEX`·프론트 `INK_HEX` 사본과 대비 검증이 이 값에 묶여 있다. V-2에서 새 표면 위 가독만 확인(§3) |
| ③ | 인쇄 토큰 | **항상 라이트 · 테마 무관 · 기존 인쇄 값 불변**(인쇄물 회귀 0). `@media print` 블록 선택자에 `[data-theme]` 추가 + 이 stage가 신설하는 색 토큰(`--surface-overlay`·`--border-strong`·`--cta`·`--on-cta`·`--cta-border`)의 인쇄 값을 추가(§2 E 인쇄 열) · 그림자 토큰 = `none` |
| ④ | 에디터 `notes.css` | 참조 토큰 이름 전부 유지 → 파일 **무접촉**. 모서리·그림자는 BlockNote/Mantine 자체 값 유지(이 stage에서 편집 표면 외형 재설계 0). R33 CSS 오버라이드 3곳은 V-3에서 육안 재검 |
| ⑤ | 차트 색 | 출처 = `useChartColors`(토큰 계산값) 그대로. **재계산 트리거를 `resolved` 테마 id로 교체**(현행 `mode`만 구독 → 시험지↔독서실 전환 시 차트가 옛 색으로 남는다) |
| ⑥ | 명암 판정 4곳 | `stores/theme.ts`가 `resolved`(테마 id)와 그 파생 `useIsDark()` 훅을 단일 출처로 제공(시스템 구독 포함) → `useEditorTheme`(`schema.ts:262`) · `PocPage.tsx:161` · `useChartColors.ts`를 이 훅으로 교체(각자 `matchMedia`를 다시 계산하던 중복 제거 — V3-11 해당 항목 흡수). `Settings.tsx`는 `theme`·`setTheme`·`resolved`·`lastLight` 사용. 스토어 필드 이름: `mode`/`setMode`/`ThemeMode` → **`theme`/`setTheme`/`ThemeChoice`**(값 의미가 바뀌므로 이름도 바꿔 옛 가정의 잔존을 컴파일 오류로 드러낸다) |

### E. 최종 토큰 표 (확정값 — 구현자는 값을 바꾸지 않는다)

**색 — 테마 고유(3벌)**

| 토큰 | 시험지(기본) | 독서실 | 다크 | 인쇄 |
|---|---|---|---|---|
| `--bg` | `#f3f4f1` | `#eef0ec` | `#12151c` | (기존) |
| `--surface` | `#fdfdfb` | `#fafbf8` | `#1a1e27` | (기존) |
| `--surface-raised` | `#ffffff` | `#ffffff` | `#222733` | (기존) |
| `--surface-overlay` **신규** | `#ffffff` | `#ffffff` | `#2b3140` | `#ffffff` |
| `--border` | `#dcdfd8` | `#d5dad2` | `#303747` | (기존) |
| `--border-strong` **신규** | `#7f8799` | `#7c8a84` | `#6f7889` | `#6b7280` |
| `--text` | `#17223b` | `#1d2a26` | `#e1e4ea` | (기존) |
| `--text-muted` | `#5d6678` | `#566660` | `#a1a7b3` | (기존) |
| `--accent` | `#1f3a8a` | `#1f4d43` | `#9cb0ec` | (기존) |
| `--accent-soft` | `#e4e9f7` | `#dfeae5` | `#232b45` | (기존) |
| `--on-accent` | `#ffffff` | `#ffffff` | `#101626` | (기존) |
| `--cta` **신규**(주 행동) | `var(--accent)` | `#f2c14e` | `var(--accent)` | `var(--accent)` |
| `--on-cta` **신규** | `var(--on-accent)` | `#2a2205` | `var(--on-accent)` | `var(--on-accent)` |
| `--cta-border` **신규** | `var(--accent)` | `#8f6a00` | `var(--accent)` | `var(--accent)` |
| `--heat-1`~`--heat-5` | `#e3e6df` `#c3cdea` `#98a9dc` `#5f78c4` `#1f3a8a` | `#dfe4dc` `#bcd6c8` `#8fbaa5` `#4f8a74` `#1f4d43` | `#222733` `#2b3a66` `#3f5496` `#6a84cf` `#9cb0ec` | (선언 없음 — 현행 유지) |

- **다크 주 행동 확정**: `--cta = --accent`(`#9cb0ec` — 시험지 남색의 밝은 톤) · 독서실 노랑 미사용(§2 A ⑥). **대안(이견 시)**: 다크 `--cta`만 저채도 호박색 `#e9c46a`(글자 `#2a2205` · 대비 약 9.5 · 다크 표면 대비 약 9.8)로 — 이 표 3칸만 바꾸면 된다.
- 독서실 블록(`[data-theme='reading']`)은 위 표의 **독서실 열 전부**(`--bg`~`--heat-5`)를 선언한다. 아래 "공통" 토큰은 선언하지 않는다(시험지 블록 값을 그대로 쓴다).

**색 — 밝기별 공통(라이트 = 시험지·독서실 공용 · `:root`/`.dark`에만 선언)**

| 토큰 | 라이트 | 다크 | 비고 |
|---|---|---|---|
| `--correct` | `#1a7048` | `#6fcf97` | 채점 정답 전용 |
| `--wrong` | `#c62828` | `#f28b82` | **채점 오답·오류에만**(강조·장식 금지 — 사용자 결정) |
| `--warning` | `#9a5b00` | `#e8b563` | 현행 라이트 `#d97706`은 글자색으로 쓰면 AA 미달이라 교체 |
| `--ink-*`·`--mark-*`·`--doc-bg-*`·`--hex-*-adjust`·`--font-base` | 현행 값 그대로 | 현행 값 그대로 | §2 D ② |

**색 — 파생(`:root` 1곳에만 식으로 선언 · 테마·커스텀을 자동 추종)**

| 토큰 | 값 | 용도 |
|---|---|---|
| `--accent-hover` | `color-mix(in oklab, var(--accent) 88%, var(--text))` | 채움 버튼 hover — 라이트는 어두워지고 다크는 밝아져 두 경우 모두 `--on-accent` 대비가 커진다. `@supports not` 폴백 = `var(--accent)` |
| `--focus-ring` | `var(--accent)` | 전역 포커스 링 색 |

**비색 토큰(전 테마 공통 — `:root`에 1회)**

| 토큰 | 값 | Tailwind 매핑(`tailwind.config.js` `theme.extend`) |
|---|---|---|
| `--radius-sm` | `6px` | `borderRadius.sm` |
| `--radius-control` | `10px` | `borderRadius.DEFAULT`(`rounded`) · `md` |
| `--radius-card` | `14px` | `borderRadius.lg` · `xl` · `2xl` |
| `--border-width` | `1px` | (유틸 매핑 없음 — 부품 내부 참조. 시안 B의 1.5px는 미채택: 시험지 톤과 안 맞고 1.5px는 저배율 화면에서 번진다) |
| `--shadow-card` | 라이트 `0 1px 2px rgb(23 34 59 / 0.06)` · 다크 `none` | `boxShadow.sm` · `DEFAULT` · `card` |
| `--shadow-overlay` | 라이트 `0 12px 32px -12px rgb(23 34 59 / 0.28)` · 다크 `0 12px 32px -12px rgb(0 0 0 / 0.6)` | `boxShadow.md` · `lg` · `xl` · `overlay` |
| `--focus-ring-width` · `--focus-ring-offset` | `2px` · `2px` | (전역 규칙이 참조) |
| `--space-page` · `--space-card` | `1rem`(md 이상 `1.5rem`은 PageContainer가 유틸로) · `1rem` | (PageContainer·Card 내부) |
| `--control-h-sm` · `-md` · `-lg` | `2rem` · `2.5rem` · `2.75rem` | (Button·Input 내부 — lg = 44px) |

- 그림자의 `rgb()` 값은 `tokens.css` 안에만 둔다(불변 5 스캔 제외 파일). 다크 값은 `.dark`에 선언.
- **타이포 스케일 = Tailwind 기본 단계 그대로**(`text-xs` 12 · `sm` 14 · `base` 16 · `lg` 18 · `xl` 20 · `2xl` 24px) — 토큰 신설 0. 규약: **12px 미만 금지 · `text-[Npx]` 임의값 금지**(신규 코드). 간격 = Tailwind 4px 단계 그대로(의미 토큰은 위 2개만).
- **글꼴 번들 0**: `--font-base` 시스템 스택 무변(시안 A의 문제 본문 명조는 번들 없이 재현 불가 — §4 후속 후보).

**대비 근거(WCAG 2.1 상대 휘도 공식 · 편성 시 수기 계산 — V-2에서 `utils/color.ts` `contrastRatio`로 재계산해 대조)**

| 조합 | 시험지 | 독서실 | 다크 | 기준 |
|---|---|---|---|---|
| `--text` / `--bg` | 14.3 | 13.0 | 14.3 | 4.5 |
| `--text` / `--surface` | 15.5 | 14.3 | 13.1 | 4.5 |
| `--text` / `--surface-raised` | (흰색 — 16 이상) | (흰색 — 15 이상) | 11.7 | 4.5 |
| `--text` / `--surface-overlay` | (흰색) | (흰색) | 10.2 | 4.5 |
| `--text-muted` / `--bg` | 5.2 | 5.3 | 7.6 | 4.5 |
| `--text-muted` / `--surface` | 5.7 | 5.8 | 6.9 | 4.5 |
| `--text-muted` / `--surface-overlay` | (흰색 — 5.7 이상) | (흰색 — 5.8 이상) | 5.4 | 4.5 |
| `--text-muted` / `--accent-soft` | 4.8 | 4.9 | 5.8 | 4.5 |
| `--accent` / `--bg` | 9.4 | 8.3 | 8.6 | 4.5 |
| `--accent` / `--surface` | 10.2 | 9.2 | 7.8 | 4.5 |
| `--accent` / `--accent-soft` | 8.5 | 7.7 | 6.5 | 4.5 |
| `--on-accent` / `--accent` | 10.3 | 9.5 | 8.4 | 4.5 |
| `--on-cta` / `--cta` | (= 위 행) | 9.4 | (= 위 행) | 4.5 |
| `--cta-border` / `--surface` (버튼 경계) | (= `--accent`) | 4.8 | (= `--accent`) | 3.0 |
| `--cta-border` / `--bg` | (= `--accent`) | 4.3 | (= `--accent`) | 3.0 |
| `--cta-border` / `--accent-soft` | (= `--accent`) | 4.0 | (= `--accent`) | 3.0 |
| `--border-strong` / `--surface` (입력 경계) | 3.5 | 3.5 | 3.8 | 3.0 |
| `--border-strong` / `--bg` | 3.3 | 3.1 | 4.1 | 3.0 |
| `--correct` / `--surface` | 6.0 | 5.9 | 8.8 | 4.5 |
| `--correct` / `--bg` | 5.5 | 5.3 | (9 이상) | 4.5 |
| `--wrong` / `--surface` | 5.5 | 5.4 | 7.0 | 4.5 |
| `--wrong` / `--bg` | 5.1 | 4.9 | (7 이상) | 4.5 |
| `--warning` / `--surface` | 5.3 | 5.2 | 8.9 | 4.5 |
| `--warning` / `--bg` | 4.9 | 4.7 | (9 이상) | 4.5 |
| `--focus-ring` / `--bg` | 9.4 | 8.3 | 8.6 | 3.0 |

- 참고(의도적 미달 · 장식): `--border`는 구분선 전용(대비 요구 없음) — **입력·선택 컨트롤의 경계는 `--border-strong`**. 독서실의 노랑 `--cta`는 배경과 약 1.5:1이라 **반드시 `--cta-border` 테두리를 동반**(부품이 강제).
- 가장 여유가 적은 칸: 독서실 `--border-strong`/`--bg` 3.1 · `--warning`/`--bg` 4.7 · 시험지 `--text-muted`/`--accent-soft` 4.8. **V-2 재계산에서 기준 미달 또는 표와 0.2 이상 차이가 나오면 구현을 멈추고 보고**한다(값 수정 = 이 표 개정 — 구현자 재량 금지).

### F. 백엔드 = 상수 동기만 (DDL 0 · API 0)

- `backend/services/settings_service.py:64~67` 기본 토큰 사본 4개를 **시험지(라이트)·다크 값**으로 교체: BG `#f3f4f1`/`#12151c` · SURFACE `#fdfdfb`/`#1a1e27` · TEXT `#17223b`/`#e1e4ea` · MUTED `#5d6678`/`#a1a7b3`. `_INK_HEX :54~59`·임계값 `:71·75` 무변.
- `backend/tests/test_theme_custom_tokens_sync.py`는 `tokens.css` `:root`/`.dark`와 프론트 `DEFAULT_TOKEN_VALUES`를 파싱해 일치를 단언한다 — `:root` 선택자가 `:root, [data-theme='paper']`로 바뀌고 일부 토큰이 `var()`·`color-mix()` 식이 되므로 **파서가 깨지면 테스트 쪽 파서만 고친다**(단언 내용 불변).
- 서버 대비 게이트의 라이트 기준 = **시험지 1벌**(서버는 기기의 테마를 모른다). 독서실은 본문색이 약간 밝아 같은 커스텀 배경에서 대비가 최대 약 6% 낮다 → **프론트 즉시 검증은 라이트 탭에서 시험지·독서실 두 기준값 모두 충족해야 [저장] 활성**(라이트 커스텀이 두 테마 공통이기 때문 — §2 D ①). 서버만 통과하는 경계선 값은 화면에서 저장이 막힌다(복구 경로 = `?safe_theme=1` · R27 무변).

### G. Tailwind 재결선 — "토큰 값 교체만으로 전 화면이 바뀐다"의 구현

- `tailwind.config.js` `theme.extend`에 `borderRadius`(§2 E 매핑 — `full`·`none`은 Tailwind 기본 유지) · `boxShadow` · `colors`에 `'surface-overlay'`·`'border-strong'`·`'accent-hover'`·`cta`·`'on-cta'`·`'cta-border'` 추가. 기존 `rounded`·`rounded-lg`·`shadow-*` 유틸 925+곳은 **클래스 무접촉으로 새 반경·그림자를 따른다**.
- 부작용 보정 규칙: 높이 20px 미만 요소(작은 배지·체크 표시·진행 막대)에 `rounded`(10px)가 걸려 알약 모양이 되는 것은 **허용**. 의도와 다른 곳(사각 썸네일·표 셀·코드 블록 등)이 V-3에서 발견되면 그 지점만 `rounded-sm`으로 바꾼다(자기 묶음 파일 범위 안에서 · 목록을 §7에 기록).

### H. 전역 포커스 링

- `index.css`의 `@tailwind utilities` **뒤**에 비계층 규칙: `:root :focus-visible { outline: var(--focus-ring-width) solid var(--focus-ring); outline-offset: var(--focus-ring-offset); }` — 특정도 (0,2,0)·후순위라 기존 `focus:outline-none`(0,2,0 · 50곳+)을 **클래스 수정 없이** 이긴다.
- 예외: `:root [contenteditable]:focus-visible { outline: none; }`(편집 표면 본문 — 캐럿이 포커스 표시) · 색 입력 등 브라우저 고유 컨트롤은 기본 규칙 그대로.
- 텍스트 입력은 마우스 클릭에도 `:focus-visible`이 맞는다(브라우저 표준) — 기존 `focus:border-accent`와 겹쳐 보이는 것은 수용.

### I. 아이콘 — 자체 인라인 SVG 세트

- 위치: `components/ui/icons.ts`(이름 → path 데이터) + `components/ui/Icon.tsx`. 규격: `viewBox="0 0 24 24"` · `fill="none"` · `stroke="currentColor"` · `stroke-width 1.75` · `stroke-linecap/linejoin round` · 크기 prop `size`(기본 20 · 16/20/24) · 기본 `aria-hidden="true"`, `label` prop을 주면 `role="img"` + `aria-label`. 색은 항상 `currentColor`(불변 5). **외부 아이콘 세트의 path 복사 금지**(D10·저작권 — 단순 기하 도형으로 직접 그린다) · 의존 0.
- **아이콘 목록(38개 — 이름 · 대체 대상)**: `home`(🏠) · `book`(📚 커리큘럼) · `quiz`(📝) · `repeat`(🔁 복습) · `pin`(📌 오답노트) · `folders`(🗂 탐색) · `download-tray`(📥 반입) · `printer`(🖨) · `notebook`(📓 노트) · `trash`(🗑) · `settings`(⚙) · `search`(🔍) · `help`(❓) · `menu`(☰) · `inbox`(📮 제안함) · `close`(✕) · `cpu`(🧠 LLM 작업) · `star`·`star-filled`(☆★) · `pencil`(✎✏) · `alert`(⚠) · `check`(✓) · `eye`·`eye-off`(👁) · `sun`·`moon`·`monitor`(☀🌙🖥) · `maximize`(⛶ 집중 모드) · `chevron-left`·`chevron-right`·`chevron-down`·`chevron-up` · `arrow-left` · `play` · `plus` · `link` · `info` · `more`. (뒤 9개는 이번 치환 대상 이모지는 아니지만 부품·후속 stage가 바로 쓰는 기본형 — 지금 그려 둔다. 그 밖의 아이콘은 필요해질 때 추가.)
- **이 stage의 교체 범위 = "아이콘 역할" 이모지 전부**(§1 아이콘 행의 지점 — 내비·닫기·편집·삭제·별·경고·체크·검색 등). 화면마다 이모지와 SVG가 섞인 중간 상태로 발행하지 않기 위함.
- **교체하지 않는 것**: ① `editor2/**`(편집 표면 — 헤드리스 검증 스크립트·IME 실기기 DoD가 걸린 표면이라 외형 변경은 별도) ② `components/markdown/DirectiveBlocks.tsx` 콜아웃 ⚠·💡(문서 내용 표현 — `editor2/blocknote/specs/blocks.tsx`와 한 쌍) ③ 문구 속 축하 🎉 ④ 글자 기호(`«` `»` `▶` `←` `→` — 문장부호 성격 · 셸의 것은 FB-45가 구조와 함께 정리).
- **`Layout.tsx` 경계(사용자 결정 ④)**: 허용 = `NavItem.icon` 타입을 `string` → 아이콘 이름으로 바꾸고 `<span aria-hidden>{item.icon}</span>` 렌더를 `<Icon>`으로 교체 · 헤더·드로어의 낱개 이모지 교체 · `text-[11px]` 2곳 → `text-xs`. **금지 = 그 외 전부**(탭 라벨 표시 · 항목 수·순서·그룹 · 드로어 구성·Esc · `h1` 위계 · 사이드바 폭·접힘 동작 — 전부 FB-45).

### J. 치환 범위의 경계 (판단 기준 = 반쯤 바뀐 화면으로 발행하지 않는다)

| 항목 | 이 stage | 뒤로 넘김 |
|---|---|---|
| 색·모서리·그림자·포커스 링 | **전 화면**(§2 G·H — 클래스 무접촉 자동 반영) | — |
| 아이콘 역할 이모지 | **전 화면**(§2 I 제외 4종 빼고) | 편집 표면·콜아웃 |
| `text-[9~11px]` | **113곳 전부 → `text-xs`**(기계 치환 · `editor2/**` 23곳 제외) — 넘침·줄바꿈이 생긴 지점만 자기 묶음에서 보정 | `editor2/**`(툴바 밀도 — 폰 실기기 확인이 필요한 표면) |
| 공용 `Button` 도입 | 부품 완성 + **대표 화면만**: 홈(위젯 포함) · 설정 "화면" 그룹 · `Modal`/`ConfirmDialog` 버튼 · FB-46ⓐ로 손대는 학습 화면 지점 | 나머지 버튼 클래스 조합(약 100곳) — FB-45(셸)·FB-46(화면별)에서 화면 단위로 |
| `Skeleton` 도입 | 부품 완성 + 홈(페이지·위젯 로딩) · FB-46ⓐ 분기 로딩 | 나머지 "불러오는 중…" — FB-46 |
| `PageContainer` 도입 | 부품 완성 + 홈 · 설정 | 나머지 페이지 폭 수렴 — FB-46(화면 레이아웃이 움직이므로 화면 단위 검토) |
| `Input`/`Select`/`Textarea`·`Badge`·`Card` 도입 | 부품 완성 + 설정 "화면" 그룹 · 홈 카드 | 나머지 — FB-46 |
| 32px 미만 터치 타깃 | `Button` 부품 규칙(§2 K)만 | 개별 지점 — FB-45(터치 타깃 흡수 명시) |

- 근거: 기존 유틸 버튼(`rounded bg-accent px-3 py-1.5 …`)은 §2 G 재결선으로 새 `Button`과 **같은 색·같은 반경**이 되므로 미치환 화면이 어색해 보이지 않는다(크기 편차 8종은 현행 그대로). 110곳 일괄 치환은 리뷰 가능한 크기를 넘고 화면별 동작 회귀를 한 번에 검증할 수 없다.

### K. 공용 부품 규격 (`frontend/src/components/ui/` · 배럴 `index.ts`)

| 부품 | 규격 |
|---|---|
| `Button` | `variant` = `primary`(`bg-accent text-on-accent hover:bg-accent-hover`) · `secondary`(`bg-surface border border-border-strong text-primary hover:bg-bg`) · `ghost`(배경 없음 · `text-muted hover:bg-bg hover:text-primary`) · `danger`(`bg-wrong` + 글자 `--surface` — 오류·삭제 확정에만) · `cta`(`bg-cta text-on-cta border border-cta-border` — **화면당 1개 이하**의 주 행동. 시험지·다크에서는 `primary`와 같은 모양 · 독서실에서만 노랑). `size` = `sm`(높이 32) · `md`(40 · 기본) · `lg`(44). `iconLeft`/`iconRight`(아이콘 이름) · `loading`(스피너 + `aria-busy` + 비활성) · `fullWidth` · `as`로 `Link` 렌더(내비 버튼). `disabled` = `opacity-50` + `cursor-not-allowed`. 반경 = `rounded`(컨트롤 10px). 기본 `type="button"` |
| 터치 44px 기준 | `@media (pointer: coarse)`에서 `md` → 최소 높이 44px · `sm` → 시각 높이는 유지하되 `::after` 확장으로 **히트 영역 44px**(밀집 행·툴바 레이아웃을 깨지 않기 위함). `lg`는 항상 44px. 아이콘 전용 버튼(`iconOnly`)은 `aria-label` 필수(타입으로 강제) |
| `Card` | `bg-surface border border-border rounded-lg shadow-card` · `padding` = `none`/`sm`(12)/`md`(16 · 기본) · `as`(section·article·div) · `interactive`(hover 시 `border-border-strong`) |
| `Input`·`Select`·`Textarea` | 높이 `md` 40/`lg` 44(Textarea 제외) · `border border-border-strong rounded bg-surface text-primary placeholder:text-muted` · `invalid` → `border-wrong` + `aria-invalid` · `Select`는 `appearance-none` + `chevron-down` 아이콘 |
| `Badge` | `tone` = `neutral`·`accent`·`correct`·`wrong`·`warning` · `text-xs` · `rounded-full` · 톤 배경 = 해당 색을 `--surface`와 섞은 `color-mix`(부품 CSS는 토큰만) — 글자색은 톤 원색 |
| `Skeleton` | `variant` = `text`(줄 수 `lines`)·`block`(높이 지정)·`card` · `bg-border` 위 `animate-pulse` · `prefers-reduced-motion`이면 정지 · 컨테이너에 `aria-busy="true"` + 시각 숨김 "불러오는 중" 1개 |
| `Icon` | §2 I |
| `PageContainer` | `width` = `narrow`(`max-w-xl` — 풀이·단일 열 폼) · `default`(`max-w-3xl` — 읽기·목록) · `wide`(`max-w-5xl` — 대시보드·설정·그리드) · `mx-auto` + 패딩 `p-4 md:p-6`. **수렴 규칙(후속 stage가 따른다)**: 현행 `max-w-md`·`lg`·`xl` → `narrow` · `2xl`·`3xl` → `default` · `4xl`·`5xl`·`6xl` → `wide` |

- 부품 구현 제약: 색 리터럴 0 · 신규 의존 0(클래스 병합은 문자열 결합으로 — `clsx` 등 추가 금지) · `React.forwardRef` + 네이티브 속성 전달 · 부품 전용 CSS가 필요하면 `styles/ui.css` 1파일(`index.css`에서 import).

### L. FB-46ⓐ — 올바른 목적지 = **같은 `/study/{id}`에서 문제·기출 단계로 직행**

- 링크는 그대로 두고 **`Study.tsx`의 빈 트랙 분기를 고친다**(홈 2곳뿐 아니라 커리큘럼에서 들어오는 같은 막다른 길도 함께 해소 · 백엔드 0 · 새 라우트 0).
- 규칙: 개념 트랙 `items.length === 0`일 때 `useCategoryTreePipeline`의 해당 분류 `stage_progress`를 본다.
  - 조회 중 → 로딩(`Skeleton`).
  - `question.total > 0` 또는 `past_question.total > 0` → `ChapterJourney`를 **직행 모드**로 렌더: 새 prop `entry: 'after_concept' | 'direct'`(기본 `after_concept` = 현행). `direct`면 초기 단계 = 문제가 있으면 `practice`, 없으면 `past` · 첫 단계의 `onExit` = `/curriculum`으로 이동("개념 학습 완료" 요약 화면으로 돌아가지 않는다) · 최종 완료 화면에서 개념 정답률 줄과 [개념 다시 보기] 계열 버튼을 숨긴다.
  - 둘 다 0(또는 노드 없음·조회 실패) → 기존 "연결된 문서가 없습니다" 화면 유지.
- 기각한 대안: ⓑ 홈에서 `document_type`으로 분기해 `/quiz`로 보냄 — 퀴즈 설정 화면을 한 번 더 거치고, 커리큘럼 경로의 같은 결함이 남는다 · ⓒ 서버가 개념 트랙에 기출 포함 — F37 "개념 트랙 = 개념+문제" 계약 변경.
- 홈 위젯 문구·진행 수치는 무변. `types.ts` `ContinueCard` 타입 보강 불필요.

### M. 설정 화면 "테마" 카드

- 위치: 설정 그룹 ⑥ **화면**의 기존 "테마" 카드(`Settings.tsx:394~419`)를 교체. F38 6그룹 수 불변 · 카드 수 불변. 컴포넌트 `components/settings/ThemePickerSection.tsx` 신설.
- **선택 1회** — 라디오 그룹(`role="radiogroup"` · 화살표 키 이동) 4항목: **시험지 · 독서실 · 다크 · 시스템 따름**. 선택 즉시 적용·저장(별도 [저장] 없음 — 현행 버튼과 같은 관례). PC = 4열 · 390px = 2열 2행.
- **미리보기 견본 포함**(확정): 항목마다 견본 1개 — 그 테마의 배경·표면 카드·본문 1줄·보조 1줄·강조 점·주 행동 점(§2 C의 `data-theme` 견본 — hex 0). "시스템 따름" 견본 = 좌우 반반(왼쪽 = 마지막 라이트 테마 · 오른쪽 = 다크). 항목 아래 한 줄 설명: "시험지 — 잉크 남색 · 종이 톤" / "독서실 — 짙은 녹색 · 스탠드 노랑 주 행동" / "다크 — 어두운 남색 톤 · 눈부심 적음" / "시스템 따름 — 기기 설정에 맞춤".
- **시스템 따름 안내 문구**(선택돼 있을 때 카드 하단 1~2줄 · `aria-live="polite"`): "**지금은 ○○ 테마가 적용 중입니다.** 기기가 밝은 모드면 마지막으로 고른 밝은 테마(○○), 어두운 모드면 다크를 씁니다." — 앞의 ○○ = `resolved` 이름, 뒤의 ○○ = `theme_light` 이름. 마지막 라이트 테마를 바꾸려면 시험지/독서실을 한 번 고른 뒤 다시 시스템 따름을 고르면 된다는 안내는 매뉴얼에(화면에는 넣지 않는다 — 문구 과밀).
- `ThemeCustomSection`: 탭 이름·안내 1줄(§2 D ①) + 라이트 탭 즉시 검증을 두 라이트 테마 기준값 모두로(§2 F) — `themeCustomPresets.ts`에 `LIGHT_THEME_TOKEN_VALUES`(`paper` = 기존 `DEFAULT_TOKEN_VALUES.light` · `reading` = §2 E 독서실 값) 추가. `DEFAULT_TOKEN_VALUES`는 **이름·형태 유지**(값만 §2 F로 갱신 — 백엔드 동기 테스트가 파싱). hex 리터럴 증가분(독서실 4개)은 `invariant-scan` 기준선 갱신 대상(대비 계산용 사본 — 기존 22건과 같은 성격 · 승인 = PR 머지 갈음).

### N. 검증 환경 규약

- 서버 구동 금지 규칙 준수: 브라우저 실측은 **임시 포트 8765 + 사본 DB**(실 `study.db` 무접촉 · 워크트리 격리)로 짧게 띄우고 **종료 + 리스너 부재 확인**을 기록한다. 포트 8000 금지.
- LLM 실호출 0(이 stage에 LLM 경로 없음).

## 3. 체크리스트

실행 순서: **B · F-A(직렬 선행)** → **F-B ∥ F-C ∥ F-T(병렬 — 파일 범위 배타)** → V → D.

### 묶음 B — 백엔드(상수 동기만 · backend-dev)

- [x] B-1 `backend/services/settings_service.py:64~67` 기본 토큰 사본 4개를 §2 F 값으로 교체(다른 줄 무접촉).
- [x] B-2 `scripts/run-tests.ps1 -Path tests/test_theme_custom_tokens_sync.py` 통과(F-A의 `tokens.css`·F-T의 `DEFAULT_TOKEN_VALUES` 반영 뒤 실행 · 파서가 새 선택자·식 선언을 못 읽으면 테스트의 파서만 수정 — 단언 불변).

### 묶음 F-A — 기반(frontend-dev 1 · 직렬 선행)

파일 범위: `styles/tokens.css` · `styles/ui.css`(신설) · `tailwind.config.js` · `index.css` · `index.html` · `components/ui/**`(신설) · `stores/theme.ts` · `hooks/useChartColors.ts` · `editor2/blocknote/schema.ts`(`useEditorTheme`만) · `editor2/poc/PocPage.tsx`(명암 판정만) · `pages/Settings.tsx`(스토어 필드 이름 변경에 따른 컴파일 유지 최소 수정만 — 화면 교체는 F-T).

- [x] F-A1 `tokens.css` — §2 C 블록 순서·선택자대로 재작성: §2 E 색 표(시험지·다크 전체 · 독서실 고유) · 공통 의미색 · 파생 2개(+`@supports not` 폴백) · 비색 토큰 · 인쇄 블록(선택자에 `[data-theme]` 추가 · 기존 인쇄 값 불변 · 신규 5토큰 인쇄 값 · 그림자 `none`). `--ink-*`·`--mark-*`·`--doc-bg-*`·`--hex-*`·`--font-base`·`.u-ink`/`.u-mark` 규칙은 **글자 그대로 유지**.
- [x] F-A2 `tailwind.config.js` — §2 G 매핑(`borderRadius`·`boxShadow`·`colors` 6개 추가).
- [x] F-A3 `index.css` — §2 H 전역 포커스 링 2규칙(`@tailwind utilities` 뒤) · `styles/ui.css` import.
- [x] F-A4 `stores/theme.ts` — §2 C·D ⑥: `ThemeChoice`(`paper|reading|dark|system`) · `theme`/`setTheme` · `lastLight` · `resolved` · `useIsDark()` · 읽기 시 이행(`light` → `paper` 되쓰기 · `theme_light` 기본 기록) · `setTheme`이 시험지/독서실일 때 `theme_light` 갱신 · DOM 적용(`dark` 클래스 + `data-theme`) · 시스템 변경 구독(현행 유지). `useEditorTheme`·`PocPage`·`useChartColors`를 `useIsDark()`/`resolved`로 교체(차트 재계산 트리거 = `resolved`).
- [x] F-A5 `index.html` — `lang="ko"` · `theme-color` · FOUC 인라인 스크립트(§2 C — 스토어와 같은 판정·이행 · 색 리터럴 0 · `try/catch`).
- [x] F-A6 `components/ui/` — `icons.ts`(§2 I 38개) · `Icon.tsx` · `Button.tsx` · `Card.tsx` · `Input.tsx` · `Select.tsx` · `Textarea.tsx` · `Badge.tsx` · `Skeleton.tsx` · `PageContainer.tsx` · `index.ts`(§2 K 규격 · 색 리터럴 0 · 의존 0).
- [x] F-A7 `npx tsc --noEmit` 0 · `npm run build` 성공 확인 후 F-B·F-C·F-T에 인계(부품 import 경로 `components/ui` 고정 · 스토어 API 확정).

### 묶음 F-B — 셸·공용 컴포넌트(frontend-dev 2 · F-A 뒤 병렬)

파일 범위: `components/*.tsx`(직속 전부) · `components/settings/LlmEngineSection.tsx` · `components/settings/QnetKeySection.tsx` · `components/settings/SettingsSection.tsx` · `components/improve/**` · `components/markdown/EmbedCard.tsx`. (**제외**: `components/ui/**` · `components/home/**` · `components/settings/ThemeCustomSection.tsx` · `components/markdown/DirectiveBlocks.tsx`)

- [x] F-B1 `Layout.tsx` — §2 I 경계대로만: `NavItem.icon` 타입·내비 배열 10항목 아이콘 이름 · `NavButton` 렌더 `<Icon>` · 헤더·드로어 낱개 이모지(`:152·189·216·228·248·271·297`) · `text-[11px]` 2곳. 구조·항목·라벨 표시 조건 **무변**(diff에 JSX 구조 변경이 없어야 한다).
- [x] F-B2 범위 내 아이콘 역할 이모지 교체: `JobCenterButton`·`JobCenterPanel`·`SuggestionsNavBadge`·`SearchBar`·`Modal`·`Stepper`·`TagChip`·`BookmarkButton`·`ReportErrorButton`·`MiniHistoryChart`·`settings/LlmEngineSection`·`settings/QnetKeySection`(§1 아이콘 행 지점). 아이콘만 있는 버튼은 `aria-label` 유지·보강.
- [x] F-B3 범위 내 `text-[9~11px]` → `text-xs` 전부(Grep 0건 확인) · 넘침·줄바꿈 생긴 지점 보정.
- [x] F-B4 `Modal.tsx`·`ConfirmDialog.tsx`의 버튼을 `Button`으로 · 패널 표면을 `bg-surface-overlay shadow-overlay`로(다크에서 모달이 한 단 밝게 뜬다). 포커스 이동·Esc 동작은 무변(FB-45).
- [x] F-B5 팝오버·드롭다운·슬라이드 패널(`JobCenterPanel`·`Tree.tsx:109`·`BackupManager.tsx:146` 등 `shadow-lg/xl` 사용처) 배경을 `bg-surface-overlay`로 통일(범위 내 파일만).

### 묶음 F-C — 화면 + FB-46ⓐ(frontend-dev 3 · F-A 뒤 병렬)

파일 범위: `pages/**`(**`pages/Settings.tsx` 제외**) · `components/home/**`.

- [x] F-C1 FB-46ⓐ — `pages/Study.tsx` §2 L 구현(`ChapterJourney` `entry` prop · 빈 트랙 분기 3갈래 · 직행 모드의 `onExit`·최종 화면 정리).
- [x] F-C2 홈 대표 적용 — `pages/Home.tsx` + `components/home/**`: `PageContainer`(wide) · 위젯 카드 → `Card` · 버튼 → `Button`(`DailyStartWidget`의 [오늘 공부 시작] = `variant="cta" size="lg"` · `ContinueWidget` [이어하기] = `primary` `as` Link) · 로딩 → `Skeleton`. 위젯 구성·순서·데이터 무변.
- [x] F-C3 범위 내 아이콘 역할 이모지 교체(§1 아이콘 행의 `pages/**`·`home/**` 지점 · 🎉 문구 제외).
- [x] F-C4 범위 내 `text-[9~11px]` → `text-xs` 전부(Grep 0건) · 넘침 보정.
- [x] F-C5 FB-46ⓐ로 손댄 학습 화면 지점(빈 트랙 화면 · 직행 모드 버튼)만 `Button`·`Card`로. 그 밖의 `Study.tsx` 버튼은 무접촉.

### 묶음 F-T — 테마 선택 화면(frontend-dev · F-A 뒤 · F-B/F-C와 병렬)

파일 범위: `components/settings/ThemePickerSection.tsx`(신설) · `components/settings/ThemeCustomSection.tsx` · `utils/themeCustomPresets.ts` · `pages/Settings.tsx`.

- [x] F-T1 `ThemePickerSection` — §2 M(라디오 4항목 · 견본 · 한 줄 설명 · 시스템 따름 안내 문구 · 키보드 조작).
- [x] F-T2 `Settings.tsx` — "테마" 카드를 `ThemePickerSection`으로 교체(옛 `OPTIONS` 3버튼·이모지 `:27~29` 제거) · 페이지 래퍼 `PageContainer`(wide) · "화면" 그룹만 `Card`·`Button`으로(다른 그룹 무접촉).
- [x] F-T3 `themeCustomPresets.ts` — `DEFAULT_TOKEN_VALUES` 값 갱신(§2 F) + `LIGHT_THEME_TOKEN_VALUES` · `ThemeCustomSection` 탭 이름·안내 1줄·라이트 탭 두 기준값 검증(§2 D ① · §2 F · §2 M).

### 묶음 V — 검증

- [x] V-1 자동: `npx tsc --noEmit` 0 · `npm run build` 성공(성공/실패 + 엔트리 청크 바이트 — 기준선 1,538,273 B 대비 Δ 기록 · R37 · 신규 의존 0) · `scripts/invariant-scan.ps1` PASS(`hardcoded-color` 신규 = `themeCustomPresets.ts` 증가분만 정당 → `-UpdateBaseline` 1회 · 그 외 0) · `scripts/run-tests.ps1 -Full`(B-2 포함 · 실패 0) · 기존 편집기 검증 스크립트 묶음(stage-58 V와 같은 11개) 전후 동일.
- [x] V-2 대비 계측: 임시 서버 화면에서 3테마 각각 `getComputedStyle(documentElement)`로 §2 E 대비 표의 전 조합을 `contrastRatio`로 재계산 → 표와 대조(기준 미달 0 · 0.2 이상 차이 0 — 있으면 보고 후 중단). 추가 확인: `--ink-*` 7색을 새 `--surface`(3테마) 위에서 계산해 4.5 미달 색을 기록(값은 바꾸지 않는다 — §2 D ②).
- [x] V-3 브라우저 실측(§2 N 환경 · **PC 1280 / 모바일 390 × 시험지 / 독서실 / 다크 = 6조합**): ⓐ 주요 화면 순회(홈 · 커리큘럼·상세 · 학습 · 퀴즈 실행 · 복습 · 오답노트 · 탐색 · 문서 상세 · 반입 · 설정 · 노트 편집 · 휴지통) — 색 누락(옛 파랑 잔존)·모서리 이상·가로 스크롤(390px) 0 ⓑ Tab 순회로 포커스 링이 버튼·링크·입력에 보이고 편집 본문에는 안 보임 ⓒ 모달·작업 센터 패널이 다크에서 `--surface-overlay`로 뜸 ⓓ 차트·히트맵이 테마 전환(시험지↔독서실 포함) 즉시 새 색 ⓔ 새로고침 시 깜빡임 없음(다크 저장 · 독서실 저장 각각) ⓕ **이행**: localStorage `theme`을 `light`/`dark`/`system`/없음으로 각각 심고 새로고침 → 시험지/다크/시스템 따름/시스템 따름으로 뜨고 저장값이 새 체계로 바뀜 ⓖ **시스템 따름**: 독서실 → 시스템 따름 선택 → OS 라이트 에뮬레이션에서 독서실 · OS 다크 에뮬레이션에서 다크 · 안내 문구의 두 이름이 맞음 · `theme_light` 없는 새 기기는 시험지 ⓗ 테마 커스텀 "세피아" 적용 → 시험지·독서실 양쪽에서 세피아 배경 유지(독서실은 노랑 주 행동 잔존) → 커스텀 해제 시 테마 색 복귀 · 다크 커스텀은 다크에서만 · `?safe_theme=1` 동작 ⓘ 인쇄 미리보기(다크·독서실에서) = 기존과 같은 라이트 인쇄물 ⓙ FB-46ⓐ: 기출만 있는 분류의 홈 [이어하기]·[오늘 공부 시작] → 기출 단계가 바로 열림 · 개념이 있는 분류는 현행 동작 · 빈 분류는 기존 안내 ⓚ 내비 아이콘이 PC 사이드바(펼침·접힘)·모바일 탭·드로어에 표시 · 탭/드로어 **구조는 stage 전과 동일** ⓛ 노트·문서 편집 표면이 다크에서 다크 계열로 뜸(에디터 테마 구독 무파손). 종료 후 리스너 부재 확인 기록. **(완료 주기: ⓔ 새로고침 깜빡임 · R33 CSS 오버라이드 3곳 육안은 미실측 → 사용자 확인 몫(DoD 8·9) — §7 "미실측")**
- [x] V-4 stage-reviewer(Opus) 검토 — 특히 §2 C 선택자·DOM 계약과 이행 · FOUC 스크립트와 스토어의 판정 일치 · `Layout.tsx` 경계 준수 · `Study.tsx` 직행 모드 회귀 · 부품 접근성(`aria-label`·`aria-busy`·라디오 그룹).

### 묶음 D — 문서

- [x] D-1 `docs/manual/user-manual.html` — 설정 › 화면: 테마 4항목 고르는 법 · **시스템 따름의 동작**(밝은 모드 = 마지막으로 고른 밝은 테마 · 바꾸는 법) · 기기별 저장(폰·PC 각각) · "전역 테마 커스텀은 고른 테마 위에 덧씌워지고 라이트 커스텀은 시험지·독서실 공통" · 옛 "라이트/다크/시스템" 서술·색 설명 정정.
- [x] D-2 설계 screens §6 `[S60]`·§5.11 `[S60]`·§5.1·§5.5 `← S60`을 "편성 · 착수 전" → "구현 실측 확정"으로(편차 기록) · 색인 판번.
- [x] D-3 이 문서 체크박스 `[x]` · §7 완료 기록(실측 대비 표 · 엔트리 청크 Δ · `rounded-sm` 보정 목록 · 넘침 보정 목록 · 편차).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **FB-45(셸·내비 — 다음 stage)**: 모바일 탭 라벨 표시 · 드로어 중복 제거(D-V4 ⓑ)·Esc · Modal 포커스 이동 · 사이드바 그룹 · 제목(`h1`) 위계 · scrim 토큰 · 개별 터치 타깃 보정 · FB-43(플래시카드 뒷면 `inert`). 이 stage의 `Layout.tsx` 변경은 §2 I 경계(아이콘·글자 크기)뿐.
- **FB-46 나머지(화면별 — 그다음 stage)**: 탐색 카드 잘림 · 퀴즈 [다음] 위치 · 문서 스타일 패널 · 검색 스니펫 · 커리큘럼 집계·반복 · 설정 화면 길이 · 나머지 버튼·로딩·페이지 폭의 부품 치환(§2 J "뒤로 넘김" 열).
- **독서실 다크 쌍**(시안 `.C.dark`) · 다크 2벌 · 테마 4번째 이상(시안 B "형광" 포함) · 사용자 정의 테마 저장 · 테마의 서버 동기 · "시스템 따름"의 다크 쪽 테마 지정(다크는 1벌).
- **테마별 커스텀 분리 저장**(`ui.theme_custom` 구조·서버 검증 변경) — 라이트 커스텀은 두 라이트 테마 공통(§2 D ①).
- **편집 표면(`editor2/**`)의 외형**: 이모지·작은 글자·툴바·모서리 — 토큰 값이 바뀌어 색만 따라온다. `notes.css` 수정 0.
- **글꼴 번들**: 문제 본문 명조 등 웹폰트 추가 0(시스템 스택 유지) — 후속 후보로만 기록(라이선스 D10 · 용량 R37 선검토 필요).
- **문서 스타일·F52 팔레트·hex 보정 토큰 값 변경** · 인쇄 색 변경.
- **톤 스케일(50~900) 토큰** · 간격·타이포 토큰의 전면 재정의(Tailwind 기본 단계 유지).
- **DDL · API · settings 키 · 신규 의존 · 새 라우트**: 전부 0. 백엔드는 §2 F 상수 4개와 그 테스트뿐.
- **`invariant-scan.ps1` 규칙 추가**(임의값 글자 크기 금지 검사 등) — 규약만 문서화하고 스캔 확장은 V3-02(CI·품질 게이트)에서.
- stage-54 캡처 · V3 계획 단계(V3-P1 이하)와 무접촉.

## 5. DoD

**실행 검증**

1. `tsc` 0 · `npm run build` 성공 · `invariant-scan` PASS(기준선 갱신은 `themeCustomPresets.ts` 증가분만) · 전체 테스트 실패 0(동기 테스트 포함) · 편집기 검증 스크립트 전후 동일.
2. **토큰 값만으로 전 화면 전환**: `tokens.css` 외 파일에서 색 리터럴 추가 0(위 기준선 증가분 제외) · V-3 ⓐ의 6조합에서 옛 색 잔존 0 · 기존 `rounded*`·`shadow*` 유틸이 새 반경·그림자를 따른다(클래스 일괄 치환 없이).
3. §2 E 대비 표 전 조합이 V-2 재계산에서 기준 충족(미달 0).
4. 테마 4항목 선택이 즉시 적용·기기별 유지 · **기존 저장값 이행**(V-3 ⓕ) · **시스템 따름 = OS 라이트면 마지막 라이트 테마 · OS 다크면 다크**(ⓖ) · 새로고침 깜빡임 0(ⓔ).
5. 우선순위 **커스텀 > 테마 > 기본** · 라이트 커스텀이 시험지·독서실 공통으로 얹힘(ⓗ) · 인쇄물 불변(ⓘ) · 다크에서 에디터·차트 정상(ⓓ·ⓛ).
6. `components/ui/` 부품 9종 + 아이콘 38개 존재 · 홈·설정 "화면" 그룹·`Modal`/`ConfirmDialog`가 부품을 쓴다 · `text-[9~11px]`가 `editor2/**` 밖에서 0건 · 아이콘 역할 이모지가 §2 I 제외 대상 밖에서 0건.
7. `Layout.tsx` 구조 무변(탭 5 · 드로어 항목·순서 그대로 — V-3 ⓚ) · FB-46ⓐ 3갈래 동작(ⓙ) · `<html lang="ko">`.

**사용자 확인(발행 게이트 — 발행은 회신 후 별도 PR · 저장소 관례)**

8. **사용감 회신**: 시험지·독서실·다크를 실제로 써 보고 — 색 조합(특히 다크의 가독·눈 피로) · 모서리 · 아이콘 인지 · 포커스 링 · 독서실 노랑 주 행동이 과하거나 약하지 않은지 · 다크 주 행동이 밝은 남색인 것(§2 E 대안) · 라이트 커스텀이 두 테마 공통인 것(§2 D ① 대안) · 시스템 따름 동작 · 치명 0. 색 값 이견은 §2 E 표의 해당 칸만 개정.
9. **폰 실기기**(`http://<PC-IP>:8000`): 하단 탭 아이콘 식별 · 버튼 터치 · 테마 선택·유지(폰은 PC와 따로 저장됨) · 홈 [오늘 공부 시작] → 기출만 있는 분류에서 바로 문제가 열림.

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.06.1(발행 대기)**(완료 시점에 stage-59 v2.05.1 발행 여부로 번호 확정 · 미발행 57·58·59 합류 판정을 항목 머리에 명기).
2. `VERSION`은 발행 시(사용자 회신 뒤 release PR)에만 갱신 · tag 동일.
3. `docs/01-plan/stage-index.md` 60행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **FB-44 행을 §4 종결로 이동** · FB-46 행 비고에 `ⓐ 완료(stage-60)` 추기(행은 §1 잔류 — ⓑ~ⓖ 잔여) · FB-45 행 "선행 = FB-44" 충족 표기 · 기준일 줄 추기 · `scripts/backlog-scan.ps1` PASS 확인.
5. 출처 추기 — 별지 `editor-v2.plan.md` §13 FB-44 행 `← 완료(날짜): stage-60` · FB-46 행 `← ⓐ 완료(날짜): stage-60`.
6. 마스터 계획 §14 M42 ✅ · §5 F65 "구현 완료" · 헤더 Draft 판번. 설계 색인 판번 + screens `[S60]` 실측 확정(D-2).
7. 매뉴얼 = **갱신 필요**(D-1).
8. `v3.plan.md` V3-11의 "명암 판정 수렴" 항목에 `← stage-60에서 이행` 1구(해당 단계 편성 시 중복 방지).
9. 글꼴 번들·테마별 커스텀·추가 테마 등 사용감 회신에서 나온 새 요구는 별지 §13 FB 등재 + backlog 행(이 문서에 구현 추가 금지).

## 7. 완료 기록

**완료 2026-12-04**(구현·실측·Opus 검토 · PR #123 · **v2.06.1 발행 대기** — DoD 8·9 사용자 회신 뒤 release PR · `VERSION`·tag 무변).

### 7.1 커밋

| 커밋 | 내용 |
|---|---|
| `293c8d1` | 편성(문서) |
| `6b61bde` | 디자인 기반 — 토큰 · Tailwind 결선 · 테마 스토어 · 부품 9종 · 아이콘 |
| `c2c8b0d` | 셸·화면 아이콘 교체 · 홈 부품 적용 · FB-46ⓐ · 테마 선택 UI · invariant 기준선 |
| `d46dd7e` | 실측 반영(§7.5) |
| `17b7d2a` | Opus 검토 반영(§7.6) |

### 7.2 자동 검증(V-1)

- `tsc` 0 · `npm run build` 성공 · 엔트리 청크 **1,543,585 B**(기준선 1,538,273 B 대비 **+5,312 B** · 신규 의존 0 · R37).
- 전체 테스트 **778 passed**.
- `invariant-scan` PASS — `-UpdateBaseline` 1회(`themeCustomPresets.ts` hardcoded-color 22 → 23 · 독서실 기준값 사본뿐).
- 편집기 헤드리스 검증 스크립트 **16개**(s30 · s32×3 · s33 · s34×2 · s35×2 · s36 · s37 · s40 · s41×2 · s47 · roundtrip-corpus) 전부 종료 코드 0 · 실패 0(`s35-batch-convert`는 사용자 수동 도구라 제외 — V-1 문구의 "11개"보다 넓게 돌렸다).

### 7.3 대비 실측(V-2)

Playwright · 임시 포트 8765 · 사본 DB · `getComputedStyle` 계산값으로 재계산 · 다크는 `?safe_theme=1`로 커스텀 제외.

| 조합 | 시험지 | 독서실 | 다크 |
|---|---|---|---|
| text / bg | 14.3 | 13.0 | 14.3 |
| text / surface | 15.5 | 14.3 | 13.1 |
| text / overlay | — | — | 10.2 |
| muted / bg | 5.2 | 5.3 | 7.6 |
| muted / surface | 5.7 | 5.8 | 6.9 |
| muted / overlay | — | — | 5.4 |
| muted / accent-soft | 4.8 | 4.9 | 5.8 |
| accent / surface | 10.2 | 9.2 | 7.8 |
| on-accent / accent | 10.3 | 9.5 | 8.4 |
| on-cta / cta | — | 9.4 | — |
| cta-border / surface | — | 4.8 | — |
| cta-border / bg | — | 4.3 | — |
| border-strong / surface | 3.5 | 3.5 | 3.8 |
| correct / surface | 6.0 | 5.9 | 8.8 |
| wrong / surface | 5.5 | 5.4 | 7.0 |
| warning / surface | 5.3 | 5.2 | 8.9 |

`--ink-*` 7색 on `--surface`(값 불변 — §2 D ② · 기록만):

| 테마 | red | orange | yellow | green | blue | purple | gray |
|---|---|---|---|---|---|---|---|
| 시험지 | 6.4 | 5.1 | 4.8 | 4.9 | 6.6 | 6.9 | 7.4 |
| 독서실 | 6.2 | 5.0 | 4.7 | 4.8 | 6.5 | 6.7 | 7.3 |
| 다크(커스텀 적용 상태 측정) | 6.2 | 7.5 | 10.2 | 9.8 | 6.7 | 6.5 | 6.7 |

**판정**: §2 E 표와 차이 0.2 미만 · 기준 미달 0(`--ink-*` 4.5 미달 색 0).

### 7.4 브라우저 실측(V-3)

6조합(PC 1280 / 모바일 390 × 시험지·독서실·다크) 화면 순회:

- 가로 넘침 0 · 콘솔 오류 0.
- 포커스 링 = 2px solid(offset 2px).
- 다크 모달 배경 = `--surface-overlay`.
- 저장값 이행: `light` → `paper` · `dark` → `dark` · `system` → `system` · 없음 → 적용 `paper`(`theme` 미기록 · `theme_light=paper`).
- 시스템 따름: 독서실 선택 후 → OS 라이트 = `reading` · OS 다크 = `dark` · 라디오 화살표 이동 동작.
- 인쇄 에뮬레이션(독서실·다크) = 기존 인쇄 값 유지.
- 세피아 커스텀이 시험지·독서실 양쪽에 얹히고 독서실 `--cta` 유지 · `?safe_theme=1` 정상.
- FB-46ⓐ: `/study/9`(기출만 있는 분류) → 기출 1/100 직행.
- `Layout.tsx` 구조 무변 · 노트 편집기 다크 정상.

**미실측(사용자 확인 몫 — DoD 8·9)**: 새로고침 깜빡임 0(V-3 ⓔ — 코드 근거만) · R33 CSS 오버라이드 3곳 육안 · 폰 실기기 · 사용감.

### 7.5 실측 보정(`d46dd7e`)

- **넘침 보정 1건**: 히트맵 요일 라벨이 12px가 되며 1px 넘침(스크롤바) → 라벨 `overflow-hidden`. 그 외 넘침 보정 0건.
- **아이콘 3개 추가**: `clock`(모의고사 타이머 ⏱) · `undo`(판정 되돌리기 ↩ 5곳) · `swap`(커리큘럼 ⇄ 이동 2곳) → **아이콘 총 41개**.
- 테마 견본 글자 줄바꿈 → `truncate`.
- **`rounded-sm` 보정 0건**.

### 7.6 Opus 검토(stage-reviewer · V-4)

판정 **조건부 통과** — 치명 0 · 중요 1 · 경미 5 → 반영(`17b7d2a`). 재검토는 생략(수정이 지적 수정안 그대로이고 `tsc`·build·778 통과로 확인).

- **중요-1**: 라이트 커스텀 즉시 대비 검증이 독서실 배경을 쓰지 않음(글자색만 green 지정 시 독서실 배경 위 4.37인데 [저장] 활성) → 기준별 배경·표면으로 계산(`ThemeCustomSection.tsx`). **잔여**: 서버 검증은 여전히 시험지 기준 1벌(§2 F 계약 그대로) — API 직접 호출로는 우회 가능 → FB-46 흡수(§7.9 ④).
- 경미-1: 비활성 버튼 hover 표현 제거(`Button.tsx`).
- 경미-2: `DocumentDetail` 삭제 확인의 ⚠를 footer의 `Icon alert` 문구로 이동(아이콘 역할 이모지 잔존 0).
- 경미-3: 터치 히트 영역 가운데 정렬(`ui.css`).
- 경미-4: `utils/homeLayout.ts` 미사용 `containerMaxWidthClass` 삭제.
- 경미-5(**미수정 — 편차로 기록**): ⓐ `Badge` neutral·accent 톤 배경이 `color-mix`가 아니라 `--accent-soft`(사용처 0) ⓑ `ThemeCustomSection`의 프리셋·탭·저장 버튼은 공용 `Button`으로 미전환(설정 화면 재구성은 FB-46).

### 7.7 지시서 대비 편차(전부 검토자 타당 판정)

- ⓐ `--accent-hover`를 `@supports not` 폴백이 아니라 `@supports (color-mix)` 긍정 블록으로 선언.
- ⓑ `.dark`에도 `--cta*` 선언(테마 견본 `div`가 루트 값을 상속하지 않게).
- ⓒ 홈 폭 = `PageContainer wide` + `!max-w-*`로 열 수별 현행 폭 유지(`components/home/homeContainer.ts` — 설계 §5.1 v1.6: 1열 672 · 2열 896 · 3열 1152).
- ⓓ `DailyStartWidget`의 accent-soft 강조 배경 소실(표준 `Card`) — 시험지·다크에서는 주 행동 버튼이 일반 primary와 같은 색이라 강조가 줄어든다 → **사용감 회신 항목(DoD 8)**.
- ⓔ 아이콘 38 → 41개(§7.5).
- ⓕ `Icon`이 모듈 상수 path를 `dangerouslySetInnerHTML`로 주입(키 = `IconName` 타입 · 사용자 입력 경로 없음).
- 위임 확정 갈림 2건은 편성 그대로: 라이트 커스텀 = 시험지·독서실 공통(§2 D ①) · 다크 주 행동 = 밝은 남색(§2 E).

### 7.8 사용자 안내

사용자 DB에 **다크 커스텀(bg·surface·accent = blue)이 저장돼 있어** 다크에서는 새 팔레트가 아니라 그 커스텀 색이 보인다 — 커스텀 > 테마 계약대로(결함 아님 · 임의 삭제하지 않음). 새 다크 색을 보려면 설정 › 화면 › 전역 테마 편집 › 다크 탭에서 해제(매뉴얼 기재).

### 7.9 범위 밖 발견(새 FB 번호 없이 기존 행에 흡수 — backlog · 별지 §13)

- ① 모바일 하단 탭 `NavLink`에 접근 가능한 이름 없음(아이콘 `aria-hidden` · 라벨 없음 — 기존 문제) → **FB-45**.
- ② 개수 배지가 `bg-wrong` 사용(`SuggestionsNavBadge.tsx:25,46` · `JobCenterButton.tsx`) — "`--wrong`은 채점·오류에만"과 어긋남 → **FB-45**.
- ③ `pages/Explore.tsx:195` 슬라이드 패널이 `bg-surface shadow-xl`(다크에서 overlay 높이 단계 아님) → **FB-46**.
- ④ 테마 커스텀 서버 검증이 독서실 기준 미포함 → **FB-46**(설정 화면 묶음).

### 7.10 완료 절차 이행

CHANGELOG `v2.06.1`(발행 대기) 1항목 · stage-index 60행 · backlog(FB-44 → §4 종결 · FB-45·46 추기) · 별지 §13 FB-44·45·46 추기 · 마스터 M42 ✅·F65 구현 완료(Draft v0.69) · 설계 `[S60]` 실측 확정(Design v1.80) · 매뉴얼(설정 › 화면 · 홈 이어하기) · `v3.plan.md` V3-11 1구. `VERSION`·`CLAUDE.md` 무접촉(발행 시).
