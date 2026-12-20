# Stage 79 — 프론트 결함 묶음: 편집 이탈 저장 손실 · 문서 상세 화면 소실 · 홈 카드 순서 · 오답노트 인쇄 본문 (v2.0.x · 사소)

> 상태: **착수 전** — 편성 2026-12-20 · 번호 79(stage-index 마지막 = 78) · 기준 = main(v2.10.2 발행 뒤) · 선행 = 없음(stage-77·78 발행 완료) · 진행 중 stage 0(stage-54 캡처는 보류 그대로 — 무접촉) · **사용자 확정 대기 0** — §2는 전부 위임 판정을 근거와 함께 확정(이견이 오면 해당 규약만 교체).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기"): 결함 4건 + 프론트 정리 3건. 새 기능 표면 0 · DDL 0 · 엔드포인트 0 · 요청·응답 스키마 0 · 백엔드 diff 0 · settings 키 0 · 새 저장소 키 0 · 새 색 토큰 0 · 신규 의존 0. → 산출 버전 = 규약 ② PP+1 = **v2.10.3 예정**(완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 · §15 R 행 **추가 없음**.
> 생성 경위: `backlog.md` §2 **FB-65 · FB-66**(결함 — 우선순위 1순위) + **FB-63 ⓐⓑ**(결함) + **FB-67 (e)(f)(g)**(프론트 사소 동승분). 정본 = 별지 `editor-v2.plan.md` §13 각 행. 편성 순서 근거 = backlog 우선순위 신호 "결함 우선". 같은 순번 후보였던 V3-10은 핵심·단독 편성 대상이라 다음 순번(§4).
> 정본 포인터: 설계 `[S79]` — api §4.10(홈 레이아웃 전방 호환) · screens §5.1·§5.3·§5.10·§5.16·§5.19 · 이탈 저장 보관 경로 = screens §5.19·§7 `[S78]` + `stage-78-v3-feedback-error-surface.plan.md` §2 G(`docs/04-archive/stages/`) · 인쇄 문서 스타일 = api §4.26 ④ · 불변 규칙 1·5·7·9·10 · 서버 구동 규약 = §2 H.

## 1. 범위 (코드 실측 2026-12-20 — main `f4f7ba2`)

| ID | 성격 | 요지 | 현행 코드 실측 |
|---|---|---|---|
| FB-63 ⓐ | 결함(데이터 손실) | 자동 저장이 진행 중일 때 노트·문서 편집을 떠나고 그 저장이 실패하면 편집분이 안내 없이 사라짐 | 노트 `editor2/pages/NoteEditPage.tsx:406-451`(보낼 때 `dirtyRef=false`·`inFlight=true` · `updateNote.mutate` 호출별 콜백) · 정리 `:505-542`(`dirtyRef`만 봄) / 문서 `editor2/documents/DocBlockEditor.tsx:467-532` · 정리 `:598-634`. 호출별 콜백은 구독자가 없으면 불리지 않음(`@tanstack/query-core` `mutationObserver.ts:164` `hasListeners()`). 두 저장 훅 = `errorSurface: 'local'`(`editor2/api/notes.ts:105` · `editor2/api/documents.ts:119`) → 전역 토스트 0 |
| FB-63 ⓐ′ | 결함(같은 원인) | 진행 중 저장 **뒤에 더 고치고** 떠나면 마지막 저장이 앞 저장과 동시에 나감 — 앞 저장이 늦게 도착하면 옛 내용이 새 내용을 덮을 수 있음 | 화면 안에서는 `inFlight`로 줄을 세우지만(`NoteEditPage.tsx:399` · `DocBlockEditor.tsx:454`) 정리 경로(`:514-529` · `:614-629`)는 `inFlight`를 보지 않음 |
| FB-63 ⓑ | 결함(화면 소실) | 백그라운드 재조회가 실패하면 이미 받은 문서 화면 전체가 오류 1줄로 바뀜 | `pages/DocumentDetail.tsx:184` `if (docQuery.isError \|\| !doc)` |
| FB-65 | 결함(홈) | 예전에 저장한 홈 배치에서 새로 생긴 카드(오늘 공부 시작·스트릭)가 맨 아래로 감 | `utils/homeLayout.ts:109-112`(누락 id = 마지막에 `push` · `col: 0`) · 주석 `:31-33`·`:71` · 유일한 호출 = `pages/Home.tsx:31` |
| FB-66 | 결함(인쇄) | 오답노트 인쇄물에 문항 본문이 항상 "내용 없음" | `components/print/WrongNotePrintView.tsx:64-65` `content={null}` · 응답 계약에 본문 없음(`backend/schemas/review_note.py:9-14` · `services/review_note_service.py:61-67`) · "내용 없음" = `components/MarkdownView.tsx:385` |
| FB-67 (e) | 정리 | null이 될 수 없는 필드의 null 방어 | 생성 타입 `api/schema.gen.ts` 전부 non-null 확인: `accuracy_7d: number`(`:1166`) · `DocumentStats.accuracy`(`:490`) · `DocumentSrs.ease_factor`·`interval_days`(`:485-486`) · `CategoryStatsItem.accuracy`(`:301`) · `BackupOut.size_bytes`(`:211`) — 제외 대상 0. 소비처 = `components/home/Recent7dWidget.tsx:19` · `pages/DocumentDetail.tsx:548`·`:576`·`:582` · `components/CategoryAccuracyBar.tsx:29`·`:31` · `components/BackupManager.tsx:10-11`·`:90` |
| FB-67 (f) | 정리 | 개선 사례 출처 `split_analyze_job`이 영문 id 그대로 보임 | `components/improve/labels.ts:6-12` · 소비 3곳(`ImproveCaseDetailModal.tsx:22` · `ImproveCaseList.tsx:125` · `ImproveRegressionWizard.tsx:186`) · 서버가 실제로 만드는 값(`backend/services/improve_service.py:341`) |
| FB-67 (g) | 정리 | 과락 기준 기본값 40이 두 곳에 있음 | `pages/ExamRun.tsx:472` `cut.subject_min ?? 40` ↔ `stores/examSession.ts:30` `DEFAULT_CUT`(export 안 됨 · 타입 `ExamCut` = 두 필드 선택) |

바뀌는 파일(예상): 위 프론트 소스 + `editor2/lib/unsavedEdits.ts` + `api/documents.ts` + `frontend/scripts/s79-defect-bundle.mjs`(신설) + `frontend/scripts/verify.mjs` + `frontend/dist`(빌드). 백엔드 0.

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · 사용자 확정 대기 0)

### A. FB-63 ⓐ — 떠날 때 진행 중 저장을 이어받는다(위임 판정)

1. **진행 중 저장의 기록**: 두 편집 표면의 `inFlight` ref를 불리언 대신 `{ payload, promise, clearOnSuccess } | null`로 바꾼다. `payload` = 보존본과 같은 모양(노트 = `{ title, content_blocks, content }` · 문서 = `patchBody(patch)`) · `clearOnSuccess` = 보낼 때 캡처한 `clearsUnsaved`. 저장은 `mutate` 대신 **`mutateAsync(vars, { onSuccess, onError })`** — 같은 observer 메서드라 호출별 콜백 동작은 같고(`useMutation.ts:56·68`), 약속에 `.catch(() => {})`를 달아 처리 안 된 거절 경고를 막는다. 콜백 첫 줄에서 ref를 `null`로.
2. **떠날 때 경우 4가지**(`unsavedEdits.ts`에 순수 함수 1개 `settleLeaveSaves(surface, id, inFlight, last, notify)` 신설 — 두 표면 공용 · `import 0` 유지 · 실패 처리는 기존 `sendUnmountSave` 재사용):

| 진행 중 저장 | 남은 편집(dirty) | 동작 |
|---|---|---|
| 없음 | 없음 | 아무것도 안 함(종전) |
| 없음 | 있음 | 마지막 저장을 **바로** 보냄 — 실패하면 보관 + 토스트(종전 그대로) |
| 있음 | 없음 | **새 요청 0** — 진행 중 저장의 약속을 이어받아 실패하면 **그 저장이 보낸 내용**을 보관 + 토스트 1 · 성공하면 조용히 끝 |
| 있음 | 있음 | 마지막 내용은 떠나는 순간 **즉시 만들어 두고**(편집기가 사라지므로) **진행 중 저장이 끝난 뒤** 보냄(성공·실패 무관) — 마지막 저장의 결과만 판정(앞 저장이 실패해도 마지막 저장이 전체 내용을 담으므로 보관·토스트 0). 토스트는 많아야 1 |

3. **순서 근거**: 화면 안 저장이 이미 "앞 저장이 끝난 뒤 다음 저장"이고 마지막 저장이 이긴다는 계약(`editor2/api/notes.ts:107`)이라, 떠날 때도 같은 줄을 서야 옛 내용이 새 내용을 덮지 않는다. 알고 쓰는 손해 = 앞 저장을 기다리는 동안 탭을 닫으면 마지막 저장이 나가지 못함(종전에도 진행 중 요청은 탭 닫기로 끊김).
4. **보존본 지우기**(설계 §7 `[S78]` 규칙 무변): 되살린 뒤 보낸 저장의 성공만 지운다. 진행 중 저장의 성공 = `clearOnSuccess`일 때 삭제 · 마지막 저장은 그 뒤에 판정하므로 **마지막 저장 실패 보관이 항상 나중에 쓰인다**(방금 보관한 것을 앞 저장의 성공이 지우는 순서 0).
5. **크래시 스냅샷**: 떠날 때 지우는 시점·조건 무변(복구 결정 전이면 남김). 스냅샷은 "편집 시작 시점"이지 편집분이 아니므로 남겨도 손실을 막지 못하고, 다음 진입에 거짓 복구 창만 뜬다 — 편집분 보호는 보존본이 맡는다.
6. **떠난 뒤 늦은 콜백 차단**: 문서 표면은 `useLayoutEffect` 정리와 구독 해제(passive) 사이에 응답이 도착하면 `onError`가 죽은 편집기에 재시도 타이머를 걸 수 있다. `leftRef`를 두어 정리에서 `true`, **effect 본문에서 `false`**(StrictMode 합성 언마운트 뒤 재마운트 대비)로 하고, 두 콜백은 `leftRef`면 바로 끝낸다. 노트 표면도 같은 모양.
7. **문서 표면의 예외 2**: 정리에서 마지막 저장을 건너뛰는 두 경우(`saveBlocked` · `content_blocks` 없음 — `DocBlockEditor.tsx:614`·`:620`)에도 진행 중 저장은 "남은 편집 없음" 행으로 이어받는다(그 저장은 이미 올바른 문서로 나간 것).
8. **노트 삭제**: `onDelete` 성공 콜백(`NoteEditPage.tsx:552`)에서 `dirtyRef=false`와 함께 진행 중 기록도 `null` — 지운 노트의 저장 실패를 "보관했습니다"로 알리지 않는다.
9. 토스트 문구·보관 형식·상한·[되살리기] 흐름은 stage-78 그대로(새 문구·새 키 0).

### B. FB-63 ⓑ — 받은 문서가 있으면 화면을 유지한다(위임 판정)

1. 전체 대체 조건 = `!doc` **또는** 재조회 오류가 404. 그 밖의 재조회 실패(연결 끊김·5xx)는 화면·편집 표면을 그대로 두고 [뒤로] 버튼 아래에 오류 1줄(`role="status"` · `text-sm text-wrong`): `{errMsg(error, '문서를 불러오지 못했습니다.')} 마지막으로 불러온 내용을 보여 주고 있습니다.` 재조회가 성공하면 사라진다. 버튼·자동 재시도 추가 0.
2. **404 실측**: `GET /api/documents/{id}`는 **휴지통 문서에도 200**을 준다(`document_service.py:159-165` — `is_active` 검사 없음). 404는 문서 행 자체가 없을 때(백업 복원·DB 교체)뿐이므로 옛 내용을 계속 보여 주면 오안내다 → 종전대로 "문서를 찾을 수 없습니다" 전체 대체. 편집 중이었다면 A의 이탈 저장·보관이 편집분을 맡는다.
3. 조회 실패 토스트 0(설계 §5.19 규칙 무변) · 북마크 실패 토스트(뮤테이션) 무변.

### C. FB-65 — 빠진 카드는 기본 순서상 제자리에 넣는다(위임 판정)

1. **자리**: 레지스트리 순서대로 돌며 빠진 위젯을, 앞선 레지스트리 위젯 중 이미 들어 있는 가장 가까운 것 **바로 뒤**에 넣는다 · 앞선 것이 없으면 **맨 앞**. `visible: true`. (순서대로 채우므로 여러 개가 빠져도 기본 순서가 유지된다.)
2. **열(`col`)**: 저장된 **보이는** 위젯들의 `col`이 전부 같으면(보이는 것이 없으면 0) 그 값 — `distributeColumns`(`:152-162`)의 자동 분배가 깨지지 않는다. 서로 다르면(사용자가 열을 지정) 바로 앞 위젯의 `col` · 맨 앞이면 0(첫 열).
3. 저장값을 자동으로 다시 쓰지 않는다 — 화면에서만 보정되고 사용자가 편집 [완료]를 누를 때 저장된다(종전 흐름). 숨긴 위젯(`visible: false`)은 저장돼 있어 무영향. **이미 맨 아래로 저장된 경우**(새 카드가 생긴 뒤 편집 [완료]를 누른 적 있음)는 사용자가 정한 순서와 구별할 수 없어 바꾸지 않는다([기본값 복원] 또는 편집으로 이동).
4. `llm.priority` 누락 보충(api §4.17 — 목록 끝)은 **다른 규칙**이다: 시도 순서에서는 새 엔진이 뒤로 가는 것이 맞다. 설계의 "`home.layout`과 같은 원칙" 문구만 "보충한다는 원칙은 같고 자리는 다름"으로 정리(api §4.17 1곳 · §4.23의 문구는 `home.layout`을 언급하지 않아 무변).

### D. FB-66 — 인쇄 뷰가 다건 조회로 본문을 잇는다: ⓑ(위임 판정)

1. **ⓑ 채택**(계약 무변). 근거: 같은 인쇄 화면의 개념 정리본·문제집이 이미 `useDocumentsBatch`를 쓴다(`ConceptPrintView.tsx:29` · `QuizPrintView.tsx:36`) · 설계 §5.10의 API 줄이 이미 "`documents/batch` 조합" · ⓐ는 오답노트 목록 화면까지 모든 항목에 본문을 실어 응답이 커지고 계약·생성 타입을 바꾼다.
2. **상한 실측**: `GET /api/documents/batch?ids=`에 개수 상한 없음(`routers/documents.py:78-98`) · 서비스는 문서마다 상세 조회를 따로 한다(`document_service.py:680`) · ids는 URL에 실린다. 오답노트는 문서당 1건(`models.py:153` unique)이지만 전 페이지 수집(`reviewNotes.ts:40-59`)이라 수백~수천 건이 가능 → **200건씩 나눠 차례로 조회**해 합친다(오답노트 쪽 페이지 크기 `MAX_PAGE_SIZE`와 같은 값 · 동시 요청 1 · URL 약 1.4KB 이하).
3. **자리**: `api/documents.ts`에 `fetchDocumentsBatch(ids)`(중복 제거 · 오름차순 · 200 청크 · 순차 합침)를 만들고 `useDocumentsBatch`의 `queryFn`이 쓴다 — 쿼리 키·반환 타입 무변, 200건 이하면 요청도 종전과 같다. 문제집·개념 정리본의 긴 URL도 함께 닫힌다.
4. **조회 대상** = 기간 필터를 거친 항목만(`filtered`). 훅은 이른 반환보다 위에서 부른다.
5. **표시**:

| 상태 | 인쇄 본문 자리 |
|---|---|
| 본문 조회 중 | 뷰 전체 "인쇄 내용을 준비하는 중…"(문제집 뷰와 같은 문구 — 본문 없이 반쯤 찬 인쇄물 방지) |
| 조회 실패(받은 데이터 없음) | 제목·메모는 그대로 · 목록 위 1줄 `text-wrong` "문항 본문을 불러오지 못했습니다 — 제목과 메모만 표시합니다."(**인쇄물에도 찍힘**) · 항목별 본문 자리는 비움("내용 없음" 금지 — 사실이 아님) |
| 성공했으나 그 문서가 응답에 없음 | 본문 자리에 `text-xs text-muted` "휴지통에 있는 문서라 본문을 표시하지 않습니다." — 다건 조회는 비활성 문서를 건너뛰고(`document_service.py:670-676`) 오답노트 목록은 비활성 문서도 포함한다(`review_note_service.py:106-108`). 항목·건수는 종전대로 유지 |
| 본문이 실제로 빈 문서 | `MarkdownView` 기본 "내용 없음"(종전) |

6. 문서 스타일(폰트·글자 크기) = 문제집 뷰와 같은 `resolveDocStyle`·`useFontScale` 적용(api §4.26 ④ "인쇄 유지").
7. **정답·해설을 찍지 않는다** — 본문(`content`)만 읽는다. 보기도 찍지 않는다(설계 §5.10에 규정이 없고 현행도 없음 — 이 stage에서 새로 정하지 않음 · §4). 다건 조회 응답에 정답이 실리는 것은 D-V1 ⓐ′ 통로 ⓒ(서재·작성 맥락 — 인쇄 포함)로 이미 허용된 경로.

### E. FB-67 (e)(f)(g) — 화면 결과 무변

- (e) null 방어 제거만. 풀이 0회의 `accuracy`는 서버가 0.0을 주므로 지금도 "-"가 아니라 "0%"다 — 표시 무변. `BackupManager` `formatSize` 인자 = `number` · null 줄 삭제 · `:90` 조건 제거.
- (f) `split_analyze_job: '분할 분석 실패'`(기존 "변환 실패"·"수집 실패"와 같은 형식) · 타입을 `Record<ImproveCaseOrigin, string>`로 올려 다음 누락을 tsc가 잡게 한다 · 주석 정리 · 소비처 `?? c.origin`은 유지(서버가 더 새로운 값일 때).
- (g) `DEFAULT_CUT`을 `Required<ExamCut>`로 타입을 좁혀 export · `ExamRun.tsx:472`·`:494`가 같은 값(`cut.subject_min ?? DEFAULT_CUT.subject_min`)을 쓴다.

### F. 순서·묶음(위임 판정)

한 PR · 커밋 순서 F-1(A) → F-2(B) → F-3(C) → F-4(D) → F-5(E). 근거: 파일 겹침은 `DocumentDetail.tsx`(B·E)뿐이고 모두 프론트 소형 수정 — 나눌 이득이 없다. A는 편집 저장 경로라 검토에서 먼저 본다.

### G. 검증 원칙

프론트 테스트 러너가 없으므로 `frontend/scripts/s*.mjs` + `npm run verify` 관례(현재 15종)를 따른다 — **s79 1종 신설 → 16/16**. 화면에서만 보이는 것(B·D·홈 실제 배치)은 브라우저 실측.

### H. 서버 구동 규약

사용자 서버(8000)·`2_StartServer.bat` 무접촉. 실측 서버 = **임시 포트 8765 · 사본 DB**(실 `study.db`·`sources/` 무접촉) · 띄운 PID만 종료 + **8765 리스너 부재 확인**(§7 기록) · `taskkill /IM` 류 일괄 종료 금지(서브에이전트에도 명시).

## 3. 체크리스트

### 묶음 B — 백엔드

- [ ] B-0 백엔드 변경 0 확인(`git diff --stat -- backend` 비어 있음)

### 묶음 F — 프론트(frontend-dev)

- [ ] F-0 착수 실측(코드 0): 사본 DB에서 ① `/print?type=wrong` 본문이 "내용 없음"으로 나오는 것 재현 1회(FB-66) ② 홈 `home.layout`에서 `daily_start`·`streak`를 뺀 저장값으로 맨 아래 배치 재현(FB-65) ③ 노트 PATCH를 지연 후 실패시키고 그 사이 목록으로 이동 → 안내 0·보존본 0 재현(FB-63 ⓐ) — §7에 기록
- [ ] F-1 `editor2/lib/unsavedEdits.ts` `settleLeaveSaves` + `NoteEditPage.tsx`·`DocBlockEditor.tsx` 적용(§2 A 1~9 · 관련 주석의 "`mutate`" 서술 갱신)
- [ ] F-2 `pages/DocumentDetail.tsx` 오류 분기(§2 B)
- [ ] F-3 `utils/homeLayout.ts` 보충 규칙 + 주석 `:31-33`·`:71`·`:109`(§2 C)
- [ ] F-4 `api/documents.ts` `fetchDocumentsBatch` + `WrongNotePrintView.tsx`(§2 D) — `:64` 낡은 주석 삭제
- [ ] F-5 FB-67 (e) 5파일 · (f) `labels.ts` · (g) `examSession.ts`·`ExamRun.tsx`(§2 E)

### 묶음 V — 검증

- [ ] V-1 `frontend/scripts/s79-defect-bundle.mjs` 신설(jiti 로드 · jsdom — s78 관례) + `verify.mjs` 목록·머리 주석 개수 갱신:
  - ⓐ 홈 순서: `daily_start`만 누락 → 맨 앞 · `streak`만 누락 → `dday` 바로 뒤(사용자가 `dday`를 옮긴 배치에서도) · 둘 다 누락(FB-65 실제 저장 모양 9개) · 빈 배열 → 기본 순서 · 누락 0 → 순서·`col` 무변 · 숨긴 위젯 유지 · 파싱 실패 → 기본
  - ⓑ 홈 열: 전부 `col 0` → 자동 분배 유지 · 전부 같은 1 → 삽입분도 1 · 섞인 열 → 앞 위젯의 열 · 맨 앞 → 0
  - ⓒ 이탈 저장 4경우(§2 A 표): 진행 중만 + 실패 → 보존본 = 보낸 내용 · 토스트 1 / 진행 중만 + 성공 → 보존 0·토스트 0·**새 요청 0** / 둘 다 → 앞 저장이 끝나기 전 마지막 요청 0 · 끝난 뒤 1 / 앞 실패 + 마지막 성공 → 보존 0·토스트 0 / 앞 성공(되살리기 뒤) + 마지막 실패 → 보존본 = 마지막 내용 · 토스트 1 / 마지막만 → 동기 전송(종전)
  - ⓓ 실제 TanStack 훅 하네스: `mutateAsync` + 호출별 콜백 진행 중에 언마운트 → 거절 → 호출별 콜백 0 · 보존 1 · 토스트 1 · `unhandledRejection` 0 · StrictMode 합성 언마운트 뒤 저장 콜백이 살아 있음(`leftRef` 복귀)
  - ⓔ `fetchDocumentsBatch`: 0건 = 요청 0 · 200건 = 1회 · 201건 = 2회 순차 · 중복 제거 · 중간 청크 실패 = 전체 실패
- [ ] V-2 `npm run verify` **16/16** · `npm run typecheck` · `npm run lint:ci` · `npm run build` 성공 · dist 커밋(CI 신선도)
- [ ] V-3 `scripts/invariant-scan.ps1` PASS · `scripts/run-tests.ps1 -Full` 통과(백엔드 무변 — 회귀 확인)
- [ ] V-4 브라우저 실측(§2 H · PC 1280 + 390 · Playwright 요청 지연/실패 주입): ① 노트·문서 각각 저장 진행 중 이탈 + 실패 → 토스트 1 · 재진입 안내 띠 · [되살리기] 뒤 서버 반영 ② 진행 중 + 추가 편집 후 이탈 → PATCH 순서대로 2회 · 최종 서버 내용 = 마지막 편집 ③ 정상 이탈 → 토스트 0 · 거짓 복구 창 0 ④ 저장 진행 중 노트 삭제 → 토스트 0 ⑤ 문서 상세 열어 두고 조회만 실패 → 화면 유지 + 1줄 · 복구 후 사라짐 · 편집 중이면 편집 표면 유지 ⑥ 첫 조회 실패·없는 id → 종전 전체 대체 ⑦ 홈: F-0 ②의 배치에서 [오늘 공부 시작] 맨 위(1·2·3열) ⑧ 오답노트 인쇄: 본문 표시 · 정답·해설 0 · 휴지통 문서 문구 · 조회 실패 문구 · 인쇄 미리보기 · 문제집·개념 정리본 무변
- [ ] V-5 `stage-reviewer`(Opus) 검토 — 특히 ① 이탈 4경우의 보관·삭제 순서 ② 문서 표면 레이아웃 정리 시점과 `leftRef` ③ [취소] 닫기·명시 저장·재시도 경로 무변(`mutateAsync` 전환) ④ 인쇄물에 정답·해설 0
- [ ] V-6 서버 정리: PID 종료 · 8765 리스너 0 · 실 `study.db` 크기·수정 시각 무변

### 묶음 D — 문서

- [x] D-1 설계 `[S79]` — api §4.10·§4.17 · screens §5.1·§5.3·§5.10·§5.16·§5.19 + 머리말 Design v2.04(**편성 시 완료 2026-12-20** — v2.01 줄 archive 이동)
- [ ] D-2 설계 `[S79]` "착수 전" → "구현 실측 확정(날짜)" + 편차 + 머리말 다음 판번(회전 의무)
- [ ] D-3 §7 완료 기록 · 체크박스 `[x]`(불변 규칙 10)

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **V3-10(풀이 러너 수렴 · 단축키 · D-V1 ⓐ′ 정답 통로)** — 핵심·단독 편성. `QuizRun`·`Study`·`Review`의 문서 전체 조회, `useRevealOnAnswer` 공용화, 좁은 조회·공개 조회 신설 0. `ExamRun.tsx`는 (g)의 두 줄만.
- **FB-67 (a)~(d)** — 백엔드 계약(`Literal` 승격 · 공용 스키마 · `categories/tree` 응답 모델 · settings 모델화). 백엔드 diff 0.
- **FB-46 ⑩**(탐색 트리 숫자 = 하위 포함 전환) — 사용자에게 보이는 동작 선택. FB-46 그 밖 잔여도 무접촉(`BackupManager`는 (e)만 — 부품 치환 0).
- 오답노트 인쇄에 **보기·정답·해설 추가** · 인쇄 옵션 추가 · 조회 중 [인쇄] 버튼 잠금.
- **노트 화면의 같은 조회 실패 패턴**(`NoteEditPage.tsx:122` `isError \|\| !data` — 재조회 실패 시 편집 화면이 오류로 바뀜): FB-63 ⓑ의 등재 범위는 문서 상세뿐 → 고치지 않고 `/backlog` 등재(편집분은 §2 A가 보관).
- 탭 닫기·새로고침 때 진행 중 저장 경고(`beforeunload`는 종전대로 남은 편집만 봄) · 저장 자동 재시도 횟수·간격 · 보존본 슬롯 수·만료·문구 변경 · 여러 탭 동시 편집.
- 홈 저장값 자동 재기록 · `cta` 색 구분(FB-65 선택 후속) · 위젯 추가·기본 순서 변경.
- `GET /api/documents/batch`의 서버 상한·성능(문서마다 상세 조회) · 휴지통 문서의 상세 화면 표시 방식.
- 범위 밖 발견은 구현하지 않고 `/backlog`로 새 FB 등재.

## 5. DoD

**실행 검증**

1. FB-63 ⓐ: V-1 ⓒⓓ 통과 · V-4 ①②③④ — 진행 중 저장이 실패해도 편집분이 보관되고 안내가 1번 뜬다 · 마지막 편집이 앞 저장에 덮이지 않는다.
2. FB-63 ⓑ: V-4 ⑤⑥ — 받은 문서는 재조회 실패에도 보이고, 첫 조회 실패·404는 종전 화면.
3. FB-65: V-1 ⓐⓑ · V-4 ⑦.
4. FB-66: V-1 ⓔ · V-4 ⑧ — 본문이 찍히고 정답·해설은 찍히지 않는다.
5. FB-67: (e) 대상 6필드의 null 방어 0(Grep) · (f) 라벨 1 + `Record` 타입 · (g) `?? 40` 0.
6. V-2·V-3 전부 통과 · CI 2잡(`backend`·`frontend`) 통과 · 백엔드·`schema.gen.ts`·`openapi.json` diff 0 · `package.json` 의존 무변.

**사용자 확인**(발행 뒤 — 발행을 막지 않음)

7. 폰에서 홈을 열어 [오늘 공부 시작]이 맨 위에 보이는지 · 오답노트 인쇄(PDF 저장) 1회.

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.10.3**(완료 순서로 확정) · 사용자 말로: "저장 중에 화면을 떠났다가 저장이 실패해도 편집 내용이 보관됩니다 · 서버 연결이 잠깐 끊겨도 보던 문서가 사라지지 않습니다 · 홈의 [오늘 공부 시작] 카드가 제자리에 보입니다 · 오답노트 인쇄에 문제 본문이 찍힙니다 + 내부 정리 3건".
2. 발행(release PR): `VERSION` = `2.10.3` · tag · `CLAUDE.md` 머리 버전 줄 1곳 · 이 문서를 `docs/04-archive/stages/`로 `git mv`.
3. `stage-index.md` 79행 상태·완료일·산출 버전.
4. `backlog.md` — FB-63·FB-65·FB-66 행을 §4로 종결 이동 · FB-67 행은 `미편성` 유지, 비고를 "(e)(f)(g) 완료(stage-79 · 날짜) · (a)~(d) 잔여"로 · §4 다섯째 항목(노트 화면 조회 실패)을 새 FB로 등재 · `scripts/backlog-scan.ps1` PASS.
5. 별지 `editor-v2.plan.md` §13 FB-63·65·66·67 행 배정 셀 끝에 `← 완료(날짜): stage-79`(67은 (e)(f)(g)만).
6. 설계 = §3 D-2 · 마스터 계획 = 무접촉(사소 — M·R 없음).
7. 매뉴얼 = 무접촉(새 기능·새 조작 0 — 되살리기 안내는 기존 "알림·오류 화면" 절 그대로 유효).
8. 다음 = `backlog.md`에서 고른다(V3-10이 다음 순번 후보).

## 7. 완료 기록
