# Stage 59 — 추가 해설 요청: 해설이 보이는 전 화면 [추가 해설] → AI 심화 해설 생성·영속 표시 (FB-41 · F64 · M41 · R50) (v2.0.x · 핵심)

> 상태: **발행 완료 — v2.07.2(2026-12-06 · stage-57~64 한 발행 단위 · v2.05.1 합류 · 사용자 위임 발행(2026-12-06 "알아서 발행") — DoD의 사용자 확인 항목은 미회신 그대로 · 발행 후 실사용 이견은 FB 등재로 처리)** · 이하 = 발행 전 기록 그대로 — **구현·검토 완료 — 발행 대기(DoD 6·7 사용자 회신 → VERSION 2.05.1)**(2026-12-04 · 커밋 = 등재 `a8a0f29` · 편성 `c17dc9a` · 백엔드 `f07ec82` · 프론트 `b83da62` · 프롬프트 개정 `14ae142` · 검토 반영 커밋 = `7955516` · **Opus 검토 조건부 통과 — 치명 0 · 중요 0 · 경미 4 전건 반영** · 자동 검증 V-1(전체 739 passed · invariant PASS · 빌드 성공 · Alembic `e8b3c5d1f402` 왕복) · **API 스모크 V-2 ⓐ~ⓔ 통과(서버 미기동 TestClient 갈음)** · **브라우저 실측 V-3 ⓐ~ⓖ 통과 · ⓗ 부분 확인**(임시 포트 8765 · 격리 워크트리 · 종료 확인) · 지시서 대비 편차 ①~⑧(전부 검토 타당 판정) · **규약 E 개정**(사용자 피드백 — 굵은 라벨 4부 → 이어지는 서술형) · LLM 실호출 1회(규약 M 예외 — 사용자 지시 이행 확인) · 범위 밖 발견 = FB-42·FB-43 등재 — §7). 편성 2026-12-04 · 번호 59 · **사용자 확정 대기 0** — 착수 전 결정 ⓐ~ⓖ(§2 A~G)와 UX 세부(§2 H~L)는 권고안으로 확정 + 대안 표 · **사용자 이견 시 변경**(해당 규약만 교체 — stage-57 규약 C~G 전례). 사용자 지시 = 2026-12-04 FB-41 원문 + 편성 요청. stage-54(캡처 · 편성 보류)·V3 계획(`v3.plan.md`)과 무접촉·독립 — V3-03(LLM 호출 단일화) **전**이므로 신규 LLM 호출 경로를 만들지 않고 explain 잡의 엔진 호출부를 공용화해 쓴다(§2 I).
> **버전 영향: 핵심**(CHANGELOG 머리 규약 ③ — "새 기능 표면·저장 계약(DDL/API) 변경"): **DDL 1**(`documents.explanation_extra` 컬럼 가산 · §6.2 · Alembic 1 · R50) · **신규 엔드포인트 3** · **기존 응답 순수 가산 5**(`DocumentDetail` · `attempts` 결과 · 실전/응용 모의고사 결과 항목 2 · srs 큐 항목) · **잡 kind +1**(`explain_extra`) · 새 UI 표면(공용 해설 블록 — 해설 표시 6화면 9지점) · 신규 의존 0 · 기능 퇴역 0 · settings 키 0 · 새 라우트 0. → 산출 버전 = 규약 ② MM+1·PP=1 = **v2.05.1 예정**(현행 `VERSION` 2.04.1 · 발행 대기 v2.04.2(stage-57)·v2.04.3(stage-58)은 사소 — 이 stage 발행 시점까지 미발행이면 **한 발행 단위로 합류**(48~51 전례 · 번호 재부여 없음) · stage-54 캡처의 "v2.05.1 예정"은 **선점 없음 규약**(stage-56 전례)대로 완료 순서로 확정 — 이 stage가 먼저 완료되면 stage-54는 v2.06.1). 마스터 §14 **M41** · §5 **F64** · §15 **R50** 추가.
> 생성 경위: `backlog.md` §1 **FB-41**(별지 `editor-v2.plan.md` §13 "2026-12-04" 블록 547행 — 사용자 원문 "어디서든 해설을 볼 때 추가해설 요청기능 … 한번 추가 해설을 추가하면 추후 해당 해설에는 계속 그 해설이 표시"). **FB-35 ⓑ의 "[더 자세히] 온디맨드 생성" 축을 승계**(ⓑ에는 "난이도 × 오답 이력 자동 등급"만 잔류 — §4). **편성 실측으로 정정한 등재 표기 4건**: ① 노트 임베드 카드(`DocEmbedReadCard.tsx`)는 해설을 **표시하지 않는다**(`resolve-embeds` 응답은 answer·explanation 스키마 부재 봉인 — R20) → **대상 표면에서 제외**(§4) ② `Review.tsx:430`은 개념 카드면 `content`, 플래시카드면 `explanation ?? content` — 해설이 표시될 때만 대상 ③ srs 큐 항목의 `explanation`은 **flashcard 타입에만** 채워진다(문제 타입은 null — attempts 경로) ④ 모의고사 결과는 스키마가 2개(`ExamResultItem` + `AppliedExamResultItem`) — 한 화면(`ExamRun.tsx`)이 둘 다 렌더.
> 정본 포인터: API 계약 = api **§4.35 `[S59]`**(신설) · §4.5·§4.7·§4.20·§4.24 `[S59]` 포인터 · 화면 계약 = screens **§5.3 `[S59]` 공용 해설 블록** + §5.5·§5.6·§5.7·§5.12·§5.14 `← S59` 1구(**Design v1.77**) · DDL = 마스터 §6.2 `documents.explanation_extra` · 불변 규칙 1(채점 전 응답에 정답·해설·추가 해설 0)·2·5(토큰만)·6(§6.2 + Alembic)·8(§3 에러)·9 · R7·R21(LLM 해설 오개념)·**R50**(무검토 즉시 저장)·R43(이미지 참조원 컬럼 동반 갱신)·R37(엔트리 청크 Δ 기록)·R20(임베드 유출면) · 발행 절차 = CHANGELOG 머리 규약 ⑤.

## 1. 범위 (백엔드 + 프론트 · 코드 실측 2026-12-04)

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep 근거) |
|---|---|---|---|
| **FB-41 저장**(backlog §1 · 별지 §13 547행) | DDL 1 + Alembic 1 | `documents.explanation_extra TEXT NULL` — 문서당 추가 해설 1개(Markdown · 서두 마커 1줄) | `backend/models.py` `Document :43~86` — `explanation :55` · `explanation_blocks :69`(추가 해설 자리 0). Alembic head = `d4e7a2b91c56`(`alembic/versions/d4e7a2b91c56_s56_import_runs.py:20` · down `9b1e0f7c4a2d`) — 컬럼 가산 전례 = `9b1e0f7c4a2d_s35_documents_blocks.py` · `a1c9f3d8e421_s28_document_style.py`. FTS 트리거는 `title·content·explanation`만 참조(`70c7e667765f_s9_fts_trigram_rebuild.py:66~133`) — 컬럼 가산에 무영향 |
| **FB-41 생성 잡** | 잡 kind +1 + 엔드포인트 3 | `POST /api/documents/{id}/explanation-extra` → 잡 `explain_extra` → **완료 시 잡 안에서 저장** · 상태 조회 · `DELETE` | `backend/services/convert_service.py` — `_process_job :1346~1410`(kind 분기 · 마지막 `else` = explain `:1376~1378`) · `_job_ref :1665~1687`(`regenerate`·`explain` → `document_id :1674`) · `_resolve_engine_and_model :2419~2440` · `_new_job_base :2443~` · `_explanation_spec_lines :3159~3179` · `_build_explain_prompt :3182~3214` · `_normalize_explain_draft :3217~3225` · `_do_explain_job :3228~3264`(엔진 호출 루프 `:3232~3259`) · `start_explain_job :3267~3321`(대상 제한 `:3279~3287` · 라벨 `:3314`) · `get_explain_job :3324~3342` · 마커 `_build_explain_marker :3349~3357` · `apply_explain_job :3360~3401` · 워커 세션 관례 `SessionLocal() :1057·1989·2342`(잡 안 저장 전례 = `_do_applied_exam_job :3521~`) · 취소 `_raise_if_cancelled :109` · 오류 안내 kind 분기 `:1102~1125`. 라우터 `backend/routers/documents.py` explain 3종 `:223~262` · 스키마 `backend/schemas/explain.py`(38줄) |
| **FB-41 응답 가산**(유출 경계 — 규약 D) | 기존 응답 순수 가산 5 | 해설이 **이미 실리는** 응답에만 `explanation_extra` 가산 | 해설을 싣는 직렬화 지점 전수(`backend/` Grep `explanation=`): ① `services/document_service.py:527`(`DocumentDetail` — 스키마 `schemas/document.py:156~186` · `/batch`도 같은 함수 `routers/documents.py:62~82`) ② `services/attempt_service.py:174`(`AttemptResult` — `schemas/attempt.py:21~28` · 퀴즈·복습·학습 공용) ③ `services/exam_service.py:225`(`ExamResultItem` — `schemas/exam.py:87~96`) ④ `services/applied_exam_service.py:704`(`AppliedExamResultItem` — `schemas/applied_exam.py:124`) ⑤ `services/srs_service.py:180`(`SrsCardOut` — `schemas/srs.py:50~75` · `explanation=doc.explanation if is_flashcard else None`). **해설이 없는 응답(가산 금지)**: `schemas/quiz.py`(세션 문항) · `schemas/embed.py`(`resolve-embeds` — 스키마 부재 봉인) · `schemas/search.py` · 목록 |
| **FB-41 연쇄**(규약 G·H) | 기존 경로 2곳 동반 | 고아 이미지 참조원 컬럼 +1(R43 의무) · 재생성 [교체] 시 추가 해설 무효화 | `services/trash_service.py` `collect_referenced_filenames :65~80`(documents 5컬럼 select `:70~76`) · `convert_service.apply_regenerate_job :2871~2912`(`document.explanation = … :2899` · `demote_blocks :2901`) |
| **FB-41 화면**(공용 해설 블록) | 공용 컴포넌트 신설 + 6화면 9지점 수렴 | 해설 본문 + 추가 해설 영역 + [추가 해설] 버튼·진행 상태를 1개 컴포넌트로 | 해설 렌더 지점 전수(`frontend/src` Grep — 전부 `MarkdownView` 개별 호출 · 공용 컴포넌트 0): `pages/DocumentDetail.tsx:321~326`(+`ExplainJobPanel :326`) · `pages/QuizRun.tsx:332~335` · `pages/Review.tsx:353~356`(문제 채점 결과) · `:429~432`(뒤집기 뒷면 — 개념 = `content` · 플래시카드 = `explanation ?? content`) · `pages/Study.tsx:394~399`(완료 문제 재방문 — `doc.explanation`) · `:428~431` · `:978~981`(채점 결과) · `pages/ExamRun.tsx:492~495`(결과 행 펼침 — 실전·응용 공용) · `pages/Flashcards.tsx:278`(`explanation ?? content` · 큐 경로 `:52~63` · 범위 경로 `:146~149`). **무접촉**: `components/print/QuizPrintView.tsx:114~116`(인쇄) · `components/DocEditor.tsx:497`(편집 미리보기) · `components/ExplainJobPanel.tsx:270`·`RegenerateJobPanel.tsx:186`(초안 미리보기) · `editor2/blocknote/specs/DocEmbedReadCard.tsx`(해설 미표시 — 머리 주석 `:5~6`). 재사용 자산: `components/ExplainJobPanel.tsx`(확인 모달 `:108~`·`useJobRecovery :57~67`) · `components/EngineSelectCollapsible.tsx:9`(stage-55) · `LlmJobProgress`·`LlmErrorInfo`·`ConfirmDialog`·`Modal` · `hooks/useJobRecovery.ts`(`includeDone` 옵션 `:81`) · `utils/jobRoutes.ts:10~26` · 타입 `api/types.ts` `DocumentDetail.explanation :140` · `AttemptResponse :431~437` · `ExamResultItem :508~515` · `SrsQueueItem :657~671` · `LlmJobKind :1600 부근` · 자동 다음 `QuizRun.tsx:103·197~217` · 단축키 가드 `isTypingTarget :27·160` |

## 2. 확정 규약 (착수 전 결정 — 위임 판정 · 이 문서가 정본 · **사용자 확정 대기 0** · A~L 전부 권고안 확정 + 대안 표 — **사용자 이견 시 변경**)

### A. 저장 = `documents.explanation_extra` 컬럼 1개 (결정 ⓐ)

- `explanation_extra TEXT NULL` — **문서당 1개** · Markdown 문자열 · NULL(또는 빈 문자열) = 없음 · 기존 행 소급 0.
- **메타 컬럼 0**(생성 시각·엔진·모델 컬럼 없음) — 생성분 표기는 **본문 서두 마커 1줄**(§4.20 결정 ③ "생성분 표기 = 본문 내 고정 마커 라인 — DDL 0" 관례 상속 · 규약 B).
- **블록 컬럼 0**(`explanation_extra_blocks` 없음) — 편집 표면에 싣지 않으므로(§4) 에디터 v2 전환 규약(§4.29 ④ `demote_blocks`)과 **무관** · R42 드리프트 경로 아님.
- Alembic 1개: `op.add_column('documents', sa.Column('explanation_extra', sa.Text(), nullable=True))` · `down_revision = 'd4e7a2b91c56'`(착수 시 `alembic heads`로 재확인) · downgrade = `batch_alter_table` `drop_column`(S35 `9b1e0f7c4a2d` 전례) · 인덱스 0 · FTS 트리거 무접촉. **← 정정(구현 실측 2026-12-04 · 편차 ①)**: downgrade = **네이티브 `op.drop_column`**(SQLite 3.49.1) — `batch_alter_table`의 테이블 재생성이 documents FTS 트리거 3개(`documents_fts_ad/ai/au`)를 지우는 것을 실측(리뷰어 재현) · "S35 전례"가 바로 그 결함을 가진 경로였다(→ FB-42 등재) · 리비전 `e8b3c5d1f402`.
- 불변 규칙 6 절차: 마스터 §6.2 갱신(편성 완료) + Alembic + **R50**(마스터 §15 — 편성 완료).

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ 별도 테이블 `document_explanations(document_id, body, engine, created_at)` | 다회·이력 보존 | 수요 0(원문 "한번 추가하면 계속 표시" = 1개) · 조인 5지점 추가 · YAGNI — 이력 수요 실측 시 마이그레이션 가능(컬럼 → 테이블 이관은 단순) |
| ⓒ `explanation` 본문 끝에 구분선으로 덧붙임(DDL 0) | 저장 자리 재사용 | 원 해설 보존·삭제·재생성 불가 · 블록 전환 문서 드리프트(R42) · FTS·인쇄에 강제 유입 · 답지/재생성 경로와 충돌 |
| ⓓ 메타 컬럼 2개(`_at`·`_engine`) 가산 | 구조화 메타 | 화면 요구 0(마커 1줄로 충분) · DDL 최소 원칙 |

### B. 생성 흐름 = 성공 즉시 저장 (결정 ⓑ · R50)

- [추가 해설] → 확인(규약 J) → 잡 등록 → **잡 완료 시 워커가 그 자리에서 `explanation_extra`에 저장**(별도 apply 승인 단계 없음). 사용자가 다음 문제로 넘어가거나 화면을 떠나도 저장된다 — 재방문 시 응답에 실려 표시.
- 저장 값 = `마커 1줄 + 빈 줄 + LLM 산출`. **마커(서버 부착 · 프론트 부착 금지 · 고정 접두 `[AI 추가 해설]`)**:
  `> [AI 추가 해설] 2026-12-04 · Claude CLI — 원 해설을 풀어 쓴 LLM 생성 설명입니다(검토 없이 저장됨). 틀린 내용이 보이면 [다시 생성]하거나 [삭제]하세요.`
  날짜 = `dt.date.today().isoformat()` · 엔진 label = `llm_engine_service.ENGINE_REGISTRY[engine]["label"]`(`_build_explain_marker` 전례 — 폴백으로 엔진이 바뀌었으면 **실제 실행 엔진**).
- **기존 입장과의 관계(원칙 3 — 번복 아님 · 예외 등재)**: §4.20 원칙 "미리보기 승인 없는 자동 병합 금지(R7·R8)"는 **`answer`·`explanation`(채점·정본 필드) 병합**에 대한 것이다. 추가 해설은 ① 별도 컬럼(정답·원 해설 **무접촉** — 채점·SM-2·FTS·인쇄 무영향) ② 문서 1건마다 사용자 명시 클릭 + 확인 ③ 마커로 "무검토 LLM 생성" 상시 표기 ④ [삭제]·[다시 생성] 1동작 — 이 4조건으로 승인 단계를 생략한다. 승인 없는 잡 내 저장 전례 = 응용 모의고사(§4.21 결정 ⑤). §4.20의 apply 2경로·R7 게이트는 **무변**. 사유·대응은 **R50**.

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ 초안 → [적용](F44 전례) | 초안 모달에서 검토 후 저장 | 응시·복습 흐름 중 모달 2회(확인 + 적용)는 과함 · 원문 "추가하면 계속 표시" · 잡 완료 시 사용자가 다른 문제에 있으면 초안이 TTL 1h로 소실 |
| ⓒ 즉시 저장 + "검토 필요" 플래그(DDL +1) | 미검토 표시 영속 | 마커 1줄이 같은 역할 · DDL 최소 |

### C. 재요청 = [다시 생성] 덮어쓰기 + [삭제] (결정 ⓒ)

- 추가 해설이 **이미 있으면** [추가 해설] 버튼 대신 영역 하단에 **[다시 생성]**·**[삭제]** 텍스트 버튼.
- [다시 생성] = 확인 모달(규약 J — 문구 "기존 추가 해설을 새로 생성한 내용으로 바꿉니다") → `POST … {overwrite: true}`. **생성 중에는 기존 추가 해설을 그대로 표시**(완료 시 교체 · 실패·취소 시 기존 유지).
- [삭제] = `ConfirmDialog`("추가 해설을 삭제합니다 — 원 해설은 그대로입니다") → `DELETE …` → 영역 사라지고 [추가 해설] 버튼 복귀. 물리 컬럼 NULL(문서 소프트 삭제 규칙 3과 무관 — 필드 값 비우기).
- `overwrite` 없이 이미 있는 문서에 POST = **409 `extra_exists`**. 저장 시점 재검사: 잡 시작 뒤 다른 경로로 채워졌는데 `overwrite=false`였으면 **저장하지 않고 잡 error**("이미 추가 해설이 저장돼 있습니다 — [다시 생성]으로 요청하세요").

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ 누적(여러 개 쌓기) | 요청마다 추가 | 규약 A(1개)와 충돌 · 해설 영역 비대 · 수요 0 |
| ⓒ 삭제 없음(덮어쓰기만) | 버튼 1개 | 오개념 생성 시 즉시 제거 수단 필요(R50 ④) |

### D. 유출 경계 = 해설과 동일 (결정 ⓓ · 불변 규칙 1)

**가산하는 응답(순수 가산 · `explanation_extra: Optional[str] = None` · 해설이 이미 실리는 곳만)**

| # | 응답 | 조건 | 닿는 화면 |
|---|---|---|---|
| 1 | `DocumentDetail`(`GET/PATCH /api/documents/{id}` 등 상세 반환 전부 · `GET /batch` 포함) | 항상(값 또는 null) | 문서 상세 · 학습 완료 문제 재방문 · 플래시카드 범위 경로 |
| 2 | `POST /api/attempts` 결과 `AttemptResult` | 제출 이후 | 퀴즈 · 복습(문제) · 학습(문제 2지점) |
| 3 | `POST /api/exam/submit` `results[]` `ExamResultItem` | 제출 이후 | 실전 모의고사 결과 |
| 4 | 응용 모의고사 제출 `results[]` `AppliedExamResultItem` | 제출 이후 | AI 응용 결과(같은 `ExamRun.tsx`) |
| 5 | `GET /api/srs/today` 항목 `SrsCardOut` | **`explanation`과 같은 조건 — flashcard 타입만**(그 외 null) | 복습 뒤집기 · 플래시카드 큐 경로 |

**가산하지 않는 응답(스키마 부재 유지 — 테스트로 단언)**: `POST /api/quiz/session`(문항) · 모의고사 세션 문항 · `POST /api/documents/resolve-embeds`(R20) · 검색·목록·`study-track` · `GET /api/llm/jobs`(잡 목록 — 산출 원문 0 유지 · §4.24) · 오답노트 목록.
**신규 엔드포인트의 경계**: 상태 조회 응답은 완료 시 `explanation_extra` 본문을 싣는다 — 문서 상세와 같은 **관리 경로 응답**(§4.20 초안 응답 전례). 채점 전 우회는 **진입점 배치로 막는다**(§4.20 "진입점" 규정 상속): [추가 해설] 버튼은 **해설이 화면에 드러난 뒤에만**(채점 결과·뒤집은 뒷면·[정답·해설 보기] 펼침) 렌더 — 문제 풀이 중·시험 응시 중 화면에 진입점 0(구현·검토 확인 항목).
`DocumentUpdate`·`DocumentCreate`(요청 스키마)에는 **가산 0** — PATCH로 쓸 수 없다(쓰기 = 잡 저장 · DELETE 2경로뿐).

### E. 프롬프트 = "왜 → 원리 → 적용"을 **이어지는 서술형**으로 (결정 ⓔ · R7·R21 · **2026-12-04 개정 — 사용자 피드백**)

- 코드 내 조립(`_build_explain_extra_prompt(document, choices)` 신설 — `_build_explain_prompt` 전례 · `prompts/` 파일 무접촉). 입력 = 문서의 `title`·`content`·`choices`·`answer`·**`explanation`(원 해설)**. `source_note`·원본 파일 대조 지시는 **넣지 않는다**(과업 = 기존 해설 풀어 쓰기 — 원본 재독 불요 · 입력 수 KB).
- 원 해설을 프롬프트에 넣을 때 **서두의 마커 인용구 줄(`> [AI 생성 해설` 접두)은 제거**하고 넣는다(헬퍼 `_strip_explain_marker(text)` — 첫 줄이 `> [AI 생성 해설`로 시작하면 그 줄과 뒤따르는 빈 줄 제거).
- **프롬프트 정본(문구 임의 수정 금지 — `_explanation_spec_lines` 전례 · 줄 단위 그대로)**:

```
너는 Study Hub의 학습 도우미다. 아래 문제의 기존 해설을 읽고도 아직 이해하지 못한 학습자를 위해 '추가 해설'을 작성하라.
기존 해설을 되풀이하거나 요약하지 말고, 기존 해설이 건너뛴 '왜'를 채워라. 지어낸 사실을 넣지 않는다.

## 문제
- id: {id}, doc_no: {doc_no}, type: {type}
- title: {title}
- content:
{content 또는 (없음)}
- choices: {JSON 배열 또는 (없음)}
- answer: {answer 또는 (없음)}

## 기존 해설(학습자가 이미 읽은 것 — 반복 금지)
{마커 줄을 제거한 explanation}

## 추가 해설 작성 규격(explanation_extra 필드 — Markdown · 엄수)
옆자리에서 과외 선생님이 말로 풀어 주듯, 처음부터 끝까지 자연스럽게 이어지는 글로 쓴다. 소제목·굵은 라벨·번호 목록·글머리표·"항목 — 설명" 꼴의 메모식 나열로 토막 내지 않는다.
문단은 2~4개로 나누고, 앞 문단의 결론이 다음 문단의 출발점이 되도록 "그래서", "그런데", "이 말은 곧", "그러면"처럼 이어 주는 말로 문장과 문단을 연결한다. 문장은 "~합니다" 체의 설명하는 말투로 통일하고, 명사나 "~함", "~이다"로 끊어지는 요약체를 쓰지 않는다.
글은 다음 흐름을 따른다. 순서만 지키고, 아래 흐름의 이름이나 번호를 글에 드러내지 않는다.
먼저 풀이(또는 정답 판단)를 처음부터 따라가며 단계마다 "무엇을 했는가"가 아니라 "왜 그렇게 해도 되는가"를 설명한다. 기존 해설이 한 줄로 넘어간 조작(이항·약분·공식 대입·용어 적용 등)을 하나도 건너뛰지 않는다. 예: "x+5=7에서 5를 넘기면 -5가 된다"로 끝내지 않고 "등식은 양쪽 무게가 같은 저울과 같아서, 양쪽에서 똑같이 5를 덜어내도 균형이 그대로 유지됩니다. 그래서 x+5-5=7-5라고 쓸 수 있고, 왼쪽에는 x만 남아 x=2가 됩니다. 우리가 흔히 '+5를 넘기면 -5가 된다'고 말하는 것은 사실 이 과정을 줄여 부르는 말입니다."처럼 쓴다.
이어서 방금 따라간 풀이에 쓰인 공식·정의·규칙의 이름을 밝히고, 그것이 왜 성립하는지(어디서 나오는지)를 그 풀이와 연결해 쉬운 말로 풀어 준다. 외울 문장만 던지지 않는다.
그다음 이 원리를 언제 꺼내 쓰는지로 자연스럽게 넘어간다. 문제에 어떤 조건·표현이 보이면 쓰는지와 적용 순서를 말하고, 같은 원리가 통하는 비슷한 상황을 1~2개 덧붙인다. 헷갈려서 잘못 쓰기 쉬운 경우가 있으면 하나 짚어 준다.
마지막 문장은 다음에 비슷한 문제를 만났을 때 떠올릴 한마디로 맺는다.
수준: 이 과목을 처음 배우는 사람이 읽는다고 가정한다. 전문 용어는 처음 나올 때 한 구절로 풀어 쓴다. 수식은 문장 사이에 한 줄에 한 단계씩 넣고, 수식 앞뒤 문장으로 그 단계의 이유를 이어 준다.
분량: 전체 600~1,200자. 채우려고 같은 말을 반복하지 않는다. 계산·절차가 없는 암기형 문제는 풀이 대신 "정답이 그렇게 정해지는 이유"부터 풀어 가도 되고 전체 400~800자로 한다.
창작 금지: 교과서·표준 정의 수준의 사실만 쓴다. 확신할 수 없는 내용은 추측하지 말고 "근거 부족 — 원본 확인 필요"라고만 적는다. 문제·기존 해설에 없는 수치·출처·실제 사례(사건·통계·법 조문 번호 등)를 만들어 넣지 않는다. 비슷한 상황의 예는 원리를 보여 주는 단순한 가상 예로만 든다.
기존 해설·정답이 틀렸다고 판단되면 고쳐 쓰지 말고 첫 줄에 "기존 해설 확인 필요 — (이유 한 줄)"만 적은 뒤 기존 정답 기준으로 설명한다.
형식 제한: 이미지·임베드(![[ ]])·링크를 새로 넣지 않는다. 기존 해설의 "> [AI 생성 해설" 인용구 줄은 옮겨 적지 않는다.

## 출력 형식(엄수)
코드펜스·설명 문장 없이, 아래 필드를 가진 JSON 객체 하나만 출력하라:
{"explanation_extra": "..."}
```

- 정규화 `_normalize_explain_extra(payload) -> str`: dict 아님 = `ValidationAppError` · `explanation_extra`가 비어 있지 않은 문자열이 아니면 `InvalidLlmOutputError(truncated=False)`(`_normalize_explain_draft` 전례) · `strip()`만(길이 검증·잘라내기 0 — stage-57 규약 D 관례) · 파싱 = 기존 `_parse_json_payload`.
- 객관식 "오답 보기별 설명"은 **요구하지 않는다**(원 해설 규격 `_explanation_spec_lines`의 몫 — 추가 해설은 원리·적용 축). `_explanation_spec_lines`·`_build_explain_prompt`·`_build_regenerate_prompt` diff 0.

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ 사용자가 "어디가 이해 안 되는지" 자유 입력 | 질문 기반 맞춤 | 입력 UI·프롬프트 인젝션면 추가 · 원문 요구는 1탭 요청 — 실수요 회신 시 후속 FB |
| ⓒ 깊이 3단 선택 | 쉬움/보통/깊게 | FB-35 ⓑ(자동 등급) 영역 — 잔류분 |
| ⓓ 굵은 라벨 4부(종전 확정안 — `**단계별로 왜 그런가**` 등 라벨로 시작하는 4토막) | 표본 검증 기준이 명확 | **기각(2026-12-04 사용자 피드백 "자연스럽게 문장으로 연결되어야지")** — 라벨·줄표 메모식 나열은 읽는 글이 아니라 요약 메모가 된다 |

### F. 대상 = `explanation`이 비어 있지 않은 문서(타입 무관) (결정 ⓔ 후단 · ⓕ)

- **단일 규칙**: `document.explanation`이 공백 제거 후 비어 있지 않으면 대상(타입 `question`·`past_question`·`flashcard`·`concept` 무관). 비어 있으면 **422 `explanation_required`**("해설이 없는 문서입니다 — 문서 상세에서 [AI 풀이 생성]을 먼저 이용하세요") · 프론트는 버튼 자체를 렌더하지 않는다.
- 원 해설이 빈 **문제 문서** = 기존 [AI 풀이 생성](F44 · `ExplainJobPanel` — 문서 상세)이 그대로 담당(공용 블록이 `ExplainJobPanel`을 흡수하지 않는다 — 문서 상세에서 나란히 유지).
- **개념 카드의 본문(`content`)은 대상 아님**: 복습 뒤집기(`Review.tsx:429~432`)의 개념 카드·플래시카드에서 `explanation`이 없어 `content`를 보여 주는 경우 = 종전 `MarkdownView` 그대로(버튼 0). 개념 문서에 `explanation`이 실제로 있고 그것이 표시되는 화면(문서 상세)에서는 대상. **← 정정(구현 실측 2026-12-04 · 편차 ⑧ — 편성 실측 오류)**: 문서 상세의 [정답·해설 보기] 구역(`hasAnswerSection`)은 문제·플래시카드 타입에만 열린다 → **개념 문서의 해설은 어느 화면에도 표시되지 않으므로 개념 문서의 [추가 해설] 진입점은 없다**(도달 불가). 백엔드는 위 단일 규칙대로 타입 무관 허용(계약 무변) · 개념 해설 표시 표면 신설은 "진입점은 해설이 드러난 뒤에만" 규칙상 범위 밖(§4).
- 비활성(`is_active=0`) 문서 = `document_service.get_document_or_404` 그대로(explain 전례 — 별도 차단 0).

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ 해설 없는 문제도 허용(문제·정답만으로 생성) | 진입 단순 | [AI 풀이 생성]과 기능 중복 · "원 해설 없이 추가 해설만 있는" 상태가 화면 규칙을 흐림 |
| ⓒ 개념 문서 `content`에도 [더 쉽게 설명] | 범위 확대 | 원문은 "해설을 볼 때" · 본문은 길이·구조가 달라 프롬프트 별도 — 실수요 시 후속 FB |

### G. 포함 범위 (결정 ⓖ)

| 영역 | 판정 | 근거 |
|---|---|---|
| 백업(F27) | **자동 포함**(코드 0) | 컬럼 — `VACUUM INTO`(R41 ③ 전례) |
| 휴지통(문서 소프트 삭제·복원) | **자동 유지**(코드 0) | 같은 행 — 복원 시 그대로 |
| 고아 이미지 참조원(R43) | **포함 — `trash_service.collect_referenced_filenames` select에 컬럼 1개 추가**(documents 5 → 6컬럼) | R43 감시 조건 "새 이미지 참조 지점(컬럼)이 생기면 참조원 목록 동반 갱신" · 프롬프트가 이미지 삽입을 금지하지만 LLM이 원 해설의 이미지 문법을 옮길 수 있다 — 보수적 포함 |
| FTS 검색(F12) | **제외**(§4) | 가상 테이블·트리거 재생성 = DDL 확대 · 수요 0 · V3-16(검색 recall)에서 재론 |
| 인쇄(`QuizPrintView` 등) | **제외**(§4) | 분량 2~3배 · 옵션 UI 필요 · 수요 0 |
| 노트 임베드 카드 | **제외**(§4) | 해설 자체를 표시하지 않는 봉인 스키마(R20) — 새 유출면 금지 |
| 편집기(DocEditor·블록 표면) | **제외**(§4) | 수동 편집 수요 0 · 블록 전환 규약 확대 회피 — 고치려면 [다시 생성]/[삭제] |
| 반입 JSON·미리보기·답지 반입 | **제외** | 반입 규격(§8.2) 무변 |
| 문서 분기(`forked_from`)·노트 복제 | **미승계**(코드 0) | 분기는 클라이언트가 `DocumentCreate`로 생성 — 요청 스키마에 필드 없음 |

### H. 원 해설이 바뀔 때

- **F30 재생성 [교체](`apply_regenerate_job`) = 같은 트랜잭션에서 `explanation_extra = None`**(문서가 "오류"로 신고돼 정답·해설이 교체되는 경로 — 옛 추가 해설은 틀린 전제를 설명했을 수 있다). `RegenerateJobPanel` 초안 화면에 문서에 추가 해설이 있을 때만 1줄 "교체하면 추가 해설은 삭제됩니다(다시 요청할 수 있습니다)".
- **수동 편집(PATCH)·답지 반입(빈 필드만 채움)·AI 풀이 적용(빈 해설만) = 무접촉**(사용자가 통제하는 경로 · 추가 해설은 문서 상세에서 [다시 생성]/[삭제]).
- 원 해설이 수동으로 비워졌는데 추가 해설이 남은 경우: **표시는 한다**(데이터 은닉 0) · [다시 생성]만 422로 막힌다(프론트는 그 경우 [삭제]만 노출).

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ `explanation`이 바뀌는 모든 쓰기에서 삭제 | 정합 최대 | 오탈자 수정 1번에 사용자가 받은 추가 해설이 조용히 사라짐(과금형 엔진이면 비용 손실) |
| ⓒ 어디서도 삭제 안 함 | 단순 | 재생성 = "틀렸다"는 신고 경로 — 옛 설명 잔존이 R21 직격 |

### I. 잡 = 기존 큐·작업 센터 재사용 · kind `explain_extra` · 신규 LLM 호출 경로 0

- **엔진 호출부 공용화**: `_do_explain_job`의 엔진 호출 루프(`:3230~3259` — `preparing`/`llm_running` 단계 · 폴백 · `record_engine_result`)를 **`_run_text_prompt(job_id, job) -> str`**로 추출해 `_do_explain_job`과 `_do_explain_extra_job`이 **같은 함수**를 호출한다(동작 무변 리팩터 · `_run_claude_cli_streaming`·`_run_codex_streaming`·`_run_api_streaming` 호출 지점 수 **불증**). 다른 kind의 유사 루프는 건드리지 않는다(V3-03 몫).
- `start_explain_extra_job(db, document_id, *, engine="auto", model=None, overwrite=False, timeout_seconds=DEFAULT_TIMEOUT_SECONDS) -> str`:
  1. `_purge_expired_jobs()` → `get_document_or_404` → 규약 F 검사(422) → 규약 C 검사(409 `extra_exists`)
  2. **같은 문서의 `explain_extra` 잡이 대기·실행 중이면 409 `job_active`**(`detail = {reason, job_id}` — 프론트가 그 잡을 이어받는다 · `_JOBS_LOCK` 안에서 `status == "running"`인 같은 kind·`document_id` 검색 — 내부 literal `running`이 대기·실행 둘 다)
  3. `_resolve_engine_and_model(db, engine, model)`(공통 헬퍼 — 11번째 진입점 · §4.24 ⓒ `model?` 규칙 (a)~(d) 그대로) → 프롬프트 조립 → `job_id = f"exx_{uuid.uuid4().hex[:8]}"` → `_new_job_base("explain_extra", …)` + `document_id`·`_prompt`·`_timeout`·`_input_size`·`_overwrite`·`_label = f"『{doc_no} {title}』 추가 해설"`(pre_fallback 처리 = explain 전례)
- `_do_explain_extra_job(job_id, job) -> dict`: `_run_text_prompt` → `parsing` 단계 → 정규화 → **`_raise_if_cancelled(job)`** → `db = SessionLocal()`(워커 세션 관례 · `try/finally close`) → 문서 재조회(없으면 `NotFoundError`) → 규약 C 저장 시점 재검사 → `document.explanation_extra = f"{marker}\n\n{text}"` → `commit` → `return {"explanation_extra": 저장한 전체 문자열}`. **`demote_blocks` 호출 금지**(content/explanation 무접촉).
- `_process_job`: `explain_extra` 분기를 **`else`(explain) 앞에 `elif`로** 추가. `_job_ref`: `("regenerate", "explain", "explain_extra")` → `{document_id}`. 오류 안내 분기(`:1102~`)에 `explain_extra` 1개 추가("추가 해설을 한 번 더 요청해 보세요. 반복되면 다른 엔진으로 시도해 보세요.").
- `get_explain_extra_job(document_id, job_id) -> dict`: `get_explain_job` 전례(kind·document_id 불일치·만료 = 404) → `{job_id, status, explanation_extra(done일 때 result에서), error, error_info, progress}`.
- `delete_explanation_extra(db, document_id) -> None`: 문서 404 검사 → 값이 있으면 `None` + commit(없으면 무동작 — **멱등 204**). 진행 중 잡은 건드리지 않는다(완료 시 다시 저장될 수 있음 — [다시 생성] 중 [삭제]는 프론트가 버튼을 비활성).
- **취소-저장 레이스**: 취소가 저장 `commit` 뒤에 확정되면 잡은 `cancelled`인데 추가 해설은 저장돼 있을 수 있다(창 = 수 ms). 수용 — 다음 조회에 표시되고 [삭제]로 제거 가능(잡 목록에 산출물 0 · 과금은 이미 발생). §7에 관찰 시 기록.
- 잡 TTL·동시 1개·일시정지·취소·`progress`/`error_info` 계약 **무변**. 잡 목록 항목에 산출 원문 0(§4.24 — `result`는 목록 직렬화에 없음 · `test_job_center.py:632` 금지 키 단언 유지).
- 프론트 `utils/jobRoutes.ts`: `explain_extra: (ref) => (ref.document_id != null ? \`/docs/${ref.document_id}\` : null)` · `api/types.ts` `LlmJobKind`에 `'explain_extra'`.

### J. 실행 전 확인(사용량 안내 — F35 원칙 · §4.20 결정 ④ 관례)

- [추가 해설]·[다시 생성] 클릭 = **확인 모달 1개**(매번): 설명 1줄("문제·보기·정답과 지금 해설을 근거로 AI가 더 쉽고 자세한 설명을 만듭니다 — LLM 1회 호출") + **`EngineSelectCollapsible`**("사용 엔진: 자동 → Claude CLI" 1줄 + [변경] · 모델 선택 포함 — stage-55 자산) + 과금형 1줄(`BILLING_LABEL` — `ExplainJobPanel` 전례) + 경고 1줄("AI가 생성한 설명은 검토 없이 저장됩니다 — 오개념이 섞일 수 있으니 틀리면 [다시 생성]하거나 [삭제]하세요") + [취소]·[생성]. 별도 estimate API 0(문서 1건 = 수 KB).
- 모달이 열려 있는 동안 **페이지 단축키·자동 다음을 건드리지 않는다**(규약 L).

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ 확인 없이 즉시 생성 | 1탭 | 종량 과금 엔진에서 무고지 호출(F35 원칙 위반) · 오탭 비용 |
| ⓒ "이 브라우저에서 다시 묻지 않기" 체크 | 2회째부터 1탭 | localStorage 키·엔진 변경 시 재동의 규칙 필요 — **DoD 7 회신 시 채택 후보** |

### K. 공용 해설 블록 — 컴포넌트 계약

- **`components/ExplanationBlock.tsx`(신설 · 얇은 조립)**: props `{ documentId: number; explanation: string | null | undefined; explanationExtra: string | null | undefined; scale?: FontScale; fontClassName?: string; docNo?: string; showLabel?: boolean /* 기본 true — "해설" 라벨 */ }`. 렌더 = (라벨) + `MarkdownView content={explanation}`(scale·docNo 전달 — 종전 호출과 동일 출력) + `<ExplanationExtraPanel …/>`. **원 해설 렌더 출력은 종전과 픽셀 동일**(래퍼 클래스는 호출부가 그대로 감싼다).
- **`components/ExplanationExtraPanel.tsx`(신설 · 상태·동작)**: props `{ documentId; hasExplanation: boolean; initialExtra: string | null | undefined; scale? }`.
  - **표시값** = 클라이언트 캐시 `['explanation-extra', documentId]`(TanStack Query `setQueryData` — `string | null`) **있으면 그것**, 없으면(`undefined`) `initialExtra`. 생성 완료·삭제 시 캐시에 기록(채점 결과처럼 페이지 state에 박제된 응답이 낡는 문제 해소 — 같은 세션에서 이전 문제로 돌아가도 표시) + `['documents', documentId]` invalidate. **← 정정(구현 실측 · 편차 ⑤)**: 실제 문서 상세 쿼리 키 = **`documentKeys.detail(id)`**(위 `['documents', id]` 표기는 지시서 문구 오류 — 구현은 실제 키로 무효화).
  - **없음 + `hasExplanation`**: 해설 아래 좌측 텍스트 버튼 **[추가 해설]**(`text-sm text-accent` · 최소 터치 높이 36px). `hasExplanation=false`이고 값도 없으면 `null` 렌더.
  - **있음**: 해설 아래 구분선(`border-t border-border`) + 헤더 "추가 해설"(`text-xs font-semibold text-muted`) + 접기 토글(`aria-expanded` · **기본 펼침** · 로컬 상태 · 저장 0) + `MarkdownView`(같은 `scale`) + 하단 [다시 생성]·[삭제](`text-xs text-muted` · `hasExplanation=false`면 [삭제]만).
  - **진행 중**: 버튼 자리에 `LlmJobProgress`(기존 컴포넌트) + "생성 중 — 다른 문제로 넘어가도 완료되면 저장됩니다" 1줄(`text-xs text-muted`). 대기(`queued`)·취소(`cancelled` → "작업이 취소되었습니다" + 버튼 복귀)·오류(`LlmErrorInfoView` + [다시 시도] = 확인 모달 재오픈) = 기존 패널 관례.
  - **잡 추적** = 시작 응답 `job_id`(컴포넌트 state) + 재진입 시 `useJobRecovery({ kind: 'explain_extra', enabled: jobId == null, matchRef: (ref) => ref.document_id === documentId, resetKey: documentId })` · 409 `job_active` 응답의 `detail.job_id`도 같은 state로 이어받는다. **localStorage 키 신설 0**(훅 계약이 맞지 않으면 `utils/explainJobs.ts` 전례로 폴백하고 §7에 기록). 상태 폴링 = `useExplanationExtraJob`(진행 중만 · `useExplainJob` 간격 그대로) · 404(만료) = state 초기화.
  - 색 = `tokens.css` 토큰·기존 유틸 클래스만(`text-accent`·`text-muted`·`border-border`·`bg-surface`·`text-wrong`·`border-warning`·`bg-accent-soft`) — **새 토큰·색 리터럴 0**(불변 규칙 5).
- **`api/explanationExtra.ts`(신설)**: `useStartExplanationExtra()`(POST · `{documentId, engine, model, overwrite}`) · `useExplanationExtraJob(documentId, jobId)`(GET 폴링) · `useDeleteExplanationExtra()`(DELETE).

**표면별 배치(1줄씩 — 전부 "해설이 드러난 뒤" 지점)**

| 화면·지점 | 배치 |
|---|---|
| 문서 상세 `DocumentDetail.tsx:321~326` | [정답·해설 보기] 펼침 안 — 해설 → 추가 해설 영역 → (해설 없는 문제면 기존 `ExplainJobPanel` 그대로). `explanation`·`explanationExtra` = `doc.*` · `scale=docScale`·`docNo` 유지 |
| 퀴즈 `QuizRun.tsx:332~335` | 채점 결과 카드의 해설 자리 교체 — 추가 해설 영역은 해설 바로 아래, `RelatedConceptLinks` 위. 데이터 = `answered.result.*` · `documentId = question.document_id` |
| 복습(문제) `Review.tsx:353~356` | 채점 결과 카드의 해설 자리 교체 · [다음] 버튼 위 |
| 복습 뒤집기 `Review.tsx:429~432` | 뒷면 — **플래시카드이고 `item.explanation`이 비어 있지 않을 때만** `ExplanationBlock`(`showLabel={false}` · `explanationExtra = item.explanation_extra`) · 그 외(개념·해설 없음) = 종전 `MarkdownView` 그대로. 영역 안 클릭·탭은 `stopPropagation`(카드 뒤집힘·스와이프 판정 방지) · 뒷면 `overflow-y-auto` 유지 |
| 학습 재방문 `Study.tsx:394~399` | "이전 풀이" 카드의 해설 자리 교체 — `doc.explanation`·`doc.explanation_extra` · [다시 풀기] 위 |
| 학습 채점 `Study.tsx:428~431` · `:978~981` | 채점 결과 카드의 해설 자리 교체(2지점 동일) — `answered.result.*` |
| 모의고사 결과 `ExamRun.tsx:492~495` | 결과 행 **펼침 안** 해설 자리 교체(실전·응용 공용) — 행이 접혀 있으면 패널 미마운트(요청·훅 0) · "근거 문서" 블록 위. 응시 중 화면 진입점 0 |
| 플래시카드 `Flashcards.tsx:278` | 뒷면 — `explanation`이 비어 있지 않을 때만 `ExplanationBlock`(`showLabel={false}` · 큐 경로 = `card.explanation_extra` · 범위 경로 = `docQuery.data?.explanation_extra`) · 없으면 종전 `content` 폴백 그대로 · `stopPropagation` 동일 |
| 작업 센터 | 변경 0 — 잡 1행(라벨 서버 값) · [화면으로 이동] = `/docs/{id}`(규약 I) |

- **390px**: 버튼·[다시 생성]·[삭제]는 한 줄(넘치면 줄바꿈 허용) · 가로 스크롤 0 · 확인 모달은 기존 `Modal` 폭 규칙 · 하단 탭바 5 무변.

### L. 응시 흐름 간섭 방지

- **자동 다음(F36-⑥ · `QuizRun.tsx:197~217`)**: 정답 후 카운트다운 중 [추가 해설]을 누르면 **카운트다운을 취소하고 모달을 연다**(다음 문제로 넘어가지 않는다). 모달을 닫아도 자동 다음은 재개하지 않는다(사용자가 [다음]). 구현 = 패널에 `onInteract?: () => void` 콜백 1개 → `QuizRun`이 기존 카운트다운 해제 경로에 연결(다른 화면은 미전달).
- **키보드 단축키**: 모달이 열려 있는 동안 페이지 단축키(퀴즈 1~4·Enter·B · 플래시카드/복습 스페이스·←·→ · 학습 화면 단축키)가 **동작하지 않아야 한다**. 각 페이지의 기존 가드(`isTypingTarget` 등)가 모달 버튼 포커스를 걸러내지 못하면, 그 페이지 핸들러에 "열린 `role="dialog"`가 있으면 무시" 가드 1줄을 추가한다(기존 `ReportErrorButton` 모달이 같은 화면에 있으므로 그 동작과 동일 수준이면 충분 — 실측 V-3 ⓔ).
- **스와이프·뒤집기**: 뒷면 추가 해설 영역의 클릭·터치는 카드 제스처로 전파하지 않는다.
- 생성 중 다음 문제로 이동 = 패널 언마운트(폴링 중단) — 잡은 서버에서 계속 · 완료 시 저장(규약 B) · 작업 센터 배지가 진행을 보여 준다.

### M. 모델 운용 · 검증 방식

- 구현: 백엔드 = `backend-dev`(sonnet — 프롬프트 문구는 규약 E 정본을 옮기기만 하므로 승격 불요) · 프론트 = `frontend-dev`(sonnet) 단, **F-5(학습·퀴즈·복습·플래시카드 결선 + 규약 L 간섭 방지)는 opus 승격**(CLAUDE.md 모델 정책 "학습모드 UX") · 검토 = `stage-reviewer`(Opus 고정).
- **에이전트 LLM 실호출 0**(stage-57 규약 E 전례): 검증 = 프롬프트 조립 단위 테스트 + 엔진 호출을 monkeypatch한 잡 테스트 + API 스모크(큐 일시정지 기법) + 브라우저 실측(DB에 추가 해설을 직접 심어 표시 확인). **실제 생성 품질 = 사용자 실사용 표본(DoD 6)이 발행 게이트.**

## 3. 체크리스트

**B. 백엔드 (`backend/`)**
- [x] B-1 (규약 A) `models.py` `Document`에 `explanation_extra: Mapped[str | None] = mapped_column(Text)`(`explanation_blocks` 줄 군 아래 · 주석 = "추가 해설(stage-59 — FB-41 · R50). 문서당 1개 Markdown · 서두 마커 1줄 · NULL = 없음 · 블록 미동반 · PATCH 미노출") + `alembic/versions/<rev>_s59_explanation_extra.py`(up = `add_column` · down = `batch_alter_table` `drop_column` · `down_revision` = `alembic heads` 실측값(편성 실측 `d4e7a2b91c56`)). 빈 DB `upgrade head → downgrade -1 → upgrade head` 왕복 성공 확인.
- [x] B-2 (규약 D) 응답 스키마 5곳에 `explanation_extra: Optional[str] = None` — `schemas/document.py` `DocumentDetail`(`explanation` 다음) · `schemas/attempt.py` `AttemptResult` · `schemas/exam.py` `ExamResultItem` · `schemas/applied_exam.py` 결과 항목(`:124` 부근) · `schemas/srs.py` `SrsCardOut`(`explanation` 다음 · 주석 "flashcard 타입에서만 채움"). **`DocumentCreate`·`DocumentUpdate`·`schemas/quiz.py`·`schemas/embed.py`·`schemas/search.py` diff 0.**
- [x] B-3 (규약 D) 직렬화 5곳 — `services/document_service.py:527` 부근(`get_document_detail`) · `services/attempt_service.py:174` · `services/exam_service.py:225` · `services/applied_exam_service.py:704` · `services/srs_service.py:180`(`doc.explanation_extra if is_flashcard else None`). 빈 문자열은 `None`으로 정규화하지 않아도 된다(저장 경로가 비어 있지 않은 값만 쓴다).
- [x] B-4 (규약 I) `services/convert_service.py` — `_run_text_prompt(job_id, job) -> str` 추출(`_do_explain_job :3230~3259` 루프 그대로 이동 · `_do_explain_job`은 그 함수 호출로 교체 — 동작 무변).
- [x] B-5 (규약 E) `services/convert_service.py` — `_strip_explain_marker(text)` · `_build_explain_extra_prompt(document, choices) -> str`(§2 E 정본 줄 단위 그대로) · `_normalize_explain_extra(payload) -> str` · `_build_explain_extra_marker(*, engine) -> str`(§2 B 문구 · 접두 상수 `_EXPLAIN_EXTRA_MARKER_PREFIX = "[AI 추가 해설]"`).
- [x] B-6 (규약 I·C·F) `services/convert_service.py` — `start_explain_extra_job` · `_do_explain_extra_job` · `get_explain_extra_job` · `delete_explanation_extra` · `_process_job`에 `elif job["kind"] == "explain_extra"`(explain `else` 앞) · `_job_ref` 튜플에 `"explain_extra"` · 오류 안내 분기 1개. 에러 = `ValidationAppError(detail={"reason": "explanation_required"})` · `ConflictError(detail={"reason": "extra_exists"})` · `ConflictError(detail={"reason": "job_active", "job_id": …})`.
- [x] B-7 (규약 I) `schemas/explain.py`에 `ExplanationExtraRequest{engine: EngineChoice = "auto", model: Optional[str] = None, overwrite: bool = False}` · `ExplanationExtraJobStatus{job_id, status: Literal["running","done","error","cancelled"], explanation_extra: Optional[str] = None, error, error_info, progress}`(시작 응답은 기존 `ExplainJobStart` 재사용) + `routers/documents.py` explain 블록 아래 3라우트: `POST /{document_id}/explanation-extra`(202) · `GET /{document_id}/explanation-extra/{job_id}` · `DELETE /{document_id}/explanation-extra`(204). 잡 kind가 Literal로 선언된 곳(`schemas/llm.py` 등)이 있으면 `'explain_extra'` 추가.
- [x] B-8 (규약 G·H) `services/trash_service.py` `collect_referenced_filenames`의 documents select에 `models.Document.explanation_extra` 추가 · `convert_service.apply_regenerate_job`에서 `document.explanation = …` 다음 줄에 `document.explanation_extra = None`.
- [x] B-9 테스트(LLM 0) — `tests/test_explanation_extra.py` 신설: ⓐ 프롬프트에 서술형 규격 문구("자연스럽게 이어지는 글로 쓴다"·"소제목·굵은 라벨·번호 목록·글머리표" 금지·"이어 주는 말로 문장과 문단을 연결한다"·흐름 4구)·"600~1,200자"(2026-12-04 규약 E 개정 반영)·"창작 금지"·"기존 해설 확인 필요"·출력 형식 줄 `{"explanation_extra": "..."}` 포함 ⓑ 원 해설의 `> [AI 생성 해설` 마커 줄이 프롬프트에 없음 ⓒ 정규화 — 비 dict·빈 값 = 예외 ⓓ start: 해설 없음 = 422 `explanation_required` · 이미 있음 + overwrite 없음 = 409 `extra_exists` · 같은 문서 진행 중 잡 = 409 `job_active`(+`job_id`) · concept 타입 + 해설 있음 = 통과 ⓔ `_run_text_prompt`를 monkeypatch한 `_do_explain_extra_job` → DB에 `> [AI 추가 해설] ` 접두 + 본문 저장 · `explanation`·`answer`·블록 3컬럼 무변 ⓕ overwrite=True = 교체 · 저장 시점에 값이 생겼고 overwrite=False = 저장 안 함 + 예외 ⓖ 취소 플래그가 선 잡 = 저장 0 ⓗ DELETE 멱등(없어도 통과) ⓘ 응답 가산: `AttemptResult`·`DocumentDetail`·`ExamResultItem`·응용 결과 항목에 값 · `SrsCardOut`은 flashcard만(문제 타입 null) ⓙ **유출 단언**: 퀴즈 세션 문항 스키마·`EmbedResolveItem.model_fields`·잡 목록 항목에 `explanation_extra` 키 없음 ⓚ `apply_regenerate_job` 후 `explanation_extra is None` ⓛ `collect_referenced_filenames`가 `explanation_extra` 안의 `/images/<name>`을 참조로 잡음. 기존 `tests/test_answer_key_explain.py`·`test_job_center.py`·`test_explanation_spec.py`·`test_engine_controls.py` 무회귀(B-4 리팩터 검증) — 시작 진입점 전수 테스트(`test_job_center.py:521~527`·`test_engine_controls.py:451~457` 표)에 `explain_extra` 1행 추가.

**F. 프론트 (`frontend/src/`)**
- [x] F-1 `api/types.ts` — `DocumentDetail`·`AttemptResponse`·`ExamResultItem`·`SrsQueueItem`에 `explanation_extra?: string | null` · `LlmJobKind`에 `'explain_extra'` · `ExplanationExtraJobResponse` 타입. `utils/jobRoutes.ts`에 `explain_extra` 1행(규약 I). `LlmJobKind`를 키로 쓰는 전수 `Record`가 있으면 `tsc`가 알려 주는 곳에 라벨 추가("추가 해설").
- [x] F-2 `api/explanationExtra.ts` 신설(규약 K — 훅 3개 · `api/explain.ts` 전례).
- [x] F-3 `components/ExplanationExtraPanel.tsx` 신설(규약 K·J·C — 표시값 캐시 · [추가 해설] · 확인 모달 · 진행·오류·취소 · [다시 생성]·[삭제] · `useJobRecovery` · `onInteract`).
- [x] F-4 `components/ExplanationBlock.tsx` 신설(규약 K) + **비학습 표면 2곳 결선**: `pages/DocumentDetail.tsx:321~324`(`ExplainJobPanel` 줄 유지) · `pages/ExamRun.tsx:492~495`(응용 결과 포함 — 결과 타입에 `explanation_extra` 전달).
- [x] F-5 (**opus 승격** · 규약 K 표 · 규약 L) 학습 표면 7지점 결선 — `pages/QuizRun.tsx:332~335`(+`onInteract` → 자동 다음 취소) · `pages/Review.tsx:353~356`·`:429~432` · `pages/Study.tsx:394~399`·`:428~431`·`:978~981` · `pages/Flashcards.tsx:278`(+ 큐 카드 매핑 `:52~63`에 `explanation_extra` · 범위 경로 `docQuery.data`) · 뒤집기 카드 2곳 `stopPropagation` · 단축키 가드 실측 후 필요한 페이지만 1줄.
- [x] F-6 (규약 H) `components/RegenerateJobPanel.tsx` — 문서에 추가 해설이 있을 때만 초안 화면 1줄 고지.
- [x] F-7 색·간격 = 토큰·기존 유틸 클래스만(`tokens.css` 무변 · 새 색 리터럴 0) · `npx tsc --noEmit` 0 · `npm run build` 성공 · 엔트리 청크 Δ 기록(R37 — 직전 커밋 dist 대비 · 공용 블록은 해설 화면들과 같은 청크).

**V. 검증 (서버 구동 금지 — `2_StartServer.bat` 주인은 사용자 · 자체 검증만 임시 포트 8765(8000 금지) · 종료 + 리스너 부재 확인 · 실 데이터 무접촉 — 빈 DB(`alembic upgrade head`)·격리 워크트리 · **LLM 실호출 0**(규약 M))**
- [x] V-1 `scripts/run-tests.ps1 -Path tests/test_explanation_extra.py`·`-Path tests/test_answer_key_explain.py`·`-Path tests/test_job_center.py`·`-Path tests/test_trash.py` 통과 + `-Full` 1회(회귀 0 — `applied_exam` 2건의 claude CLI PATH 의존 실패는 코드 회귀 아님) · `scripts/invariant-scan.ps1` PASS(신규 위반 0) · `npm run build` 성공(성공/실패만) · Alembic 왕복(B-1). ← 실측(2026-12-04): `test_explanation_extra.py` 20 passed(검토 반영 후 23 — 동시 시작·오류 안내·응용 결과 3건 추가) · 관련 4파일 통과 · 전체 **739 passed**(사용자의 미커밋 `tests/test_security_guards.py` 문법 오류 파일만 제외 — 이 stage와 무관 · 검토 반영 후 **742 passed**) · invariant PASS · `tsc` 0 · 빌드 성공 · Alembic `e8b3c5d1f402` 왕복 성공.
- [x] V-2 (← 실측 2026-12-04: **ⓐ~ⓔ 통과 — 임시 포트 서버 대신 서버 미기동 TestClient로 갈음**(백엔드 에이전트 + 리뷰어 각 1회 · LLM 0)) API 스모크(임시 포트 · 빈 DB · LLM 0): ⓐ 해설 있는 문제 문서 1건 생성 → `POST /api/llm/queue/pause` → `POST /api/documents/{id}/explanation-extra` = 202 `{job_id}` → `GET …/{job_id}` = `running`·`explanation_extra` null → 같은 문서 재POST = 409 `job_active`(+같은 `job_id`) → `GET /api/llm/jobs` 항목 `kind: explain_extra`·`ref.document_id`·라벨 "…추가 해설"·산출 키 0 → `POST /api/llm/jobs/{job_id}/cancel` → `POST /api/llm/queue/resume`(뒷정리) ⓑ 해설 없는 문서 POST = 422 `explanation_required` ⓒ 임시 DB에 `explanation_extra`를 SQL로 직접 심은 뒤: `GET /api/documents/{id}`에 값 · `POST /api/attempts` 결과에 값 · `POST /api/quiz/session` 응답 전체에 `explanation_extra` 문자열 **없음** · `POST /api/documents/resolve-embeds`에 없음 · overwrite 없는 POST = 409 `extra_exists` ⓓ `DELETE` = 204 → 상세 null → 재DELETE 204 ⓔ flashcard 문서 + srs 카드로 `GET /api/srs/today` 항목에 값(문제 타입 항목은 null).
- [x] V-3 (← 실측 2026-12-04: 임시 서버 8765 · 격리 워크트리 · 시드 4건 · 데스크톱 + 390px iframe — **ⓐ~ⓖ 통과 · ⓗ 부분 확인**(다크 색 값·포털 모달 다크 토큰 정상 · OS 다크라 라이트 비교와 전 과정 콘솔 0은 부분 확인) · ⓖ 수치 = 가로 스크롤 0 · 버튼 높이 36 · 플래시카드 뒷면 외곽 254/254 넘침 0 · 안쪽 스크롤 158/323([다시 생성]·[삭제]는 스크롤 뒤 도달) · 버튼 폭 24px → 검토 반영에서 ≥44px · ⓔ 자동 다음·단축키·뒤집기 간섭 방지 통과 — 상세 §7) 브라우저 실측(사용자가 띄운 `localhost:8000` 또는 임시 포트 + 빈 DB · 데스크톱 폭 + 390px 에뮬 · 콘솔 `pattern` 필터 · **[생성]은 큐 일시정지 상태에서만 누른다**): ⓐ 추가 해설을 심은 문서 — 문서 상세 [정답·해설 보기] 안에 "추가 해설" 영역(마커 인용구 + 본문 · 기본 펼침 · 접기 토글) + [다시 생성]·[삭제] ⓑ 같은 문서를 퀴즈로 풀어 채점 → 결과 카드 해설 아래 표시 · 풀기 전 화면에 버튼·본문 0 · 모의고사 결과 행 펼침 · 학습 재방문 · 플래시카드/복습 뒷면(플래시카드 타입)에서 표시 ⓒ 추가 해설 없는 문서 — [추가 해설] 버튼 → 확인 모달(엔진 1줄 · 과금형 · 경고) → [취소] 무변 · (일시정지 후) [생성] → "생성 중 …" + 대기 표시 → 다른 문제로 이동 후 복귀 = 진행 표시 복원 → 작업 센터에서 취소 → "작업이 취소되었습니다" + 버튼 복귀 → [재개] ⓓ [삭제] → 확인 → 영역 소멸·버튼 복귀 · 이전 문제로 돌아가도 소멸 유지(캐시) ⓔ 규약 L — 퀴즈 정답 후 자동 다음 카운트다운 중 [추가 해설] = 넘어가지 않고 모달 · 모달 열린 채 1~4·Enter·스페이스·←·→ 무반응 · 뒤집기 카드에서 영역 탭이 카드를 뒤집지 않음 ⓕ 해설 없는 문제 문서 = [추가 해설] 0 · 문서 상세에 기존 [AI 풀이 생성] 그대로 ⓖ 390px — 가로 스크롤 0 · 버튼 터치 영역 · 모달 폭 · 하단 탭바 5 무변 ⓗ 다크 테마(설정 토글) 대비 정상 · 콘솔 에러 0.

**D. 문서**
- [x] D-1 매뉴얼 `docs/manual/user-manual.html` — "추가 해설" 단락(어디서 누르나 · 저장·[다시 생성]·[삭제] · AI 생성 무검토 고지 · 재생성 [교체] 시 삭제) + 작업 센터 kind 1구.
- [x] D-2 설계 — api §4.35 `[S59]` + §4.5·§4.7·§4.20·§4.24 포인터 · screens §5.3 `[S59]` + §5.5·§5.6·§5.7·§5.12·§5.14 `← S59`의 "편성 · 착수 전" → "구현 실측 확정" 표기(편차 있으면 1구) · 색인 상태 줄 다음 판번(밀리는 판은 `docs/04-archive/design-changelog.md` 맨 위로 이동만). ← 이행(2026-12-04): Design **v1.78** · **archive 이동은 보류**(밀리는 판 v1.73·v1.74 — 수 KB 줄의 원문 훼손 위험 · 기계적 잘라 붙이기로 후속).
- [x] D-3 `docs/03-release/CHANGELOG.md` 항목(§6 ①) · `stage-index.md` 59행 · 이 문서 §7 완료 기록 · 체크박스 `[x]`.
- [x] D-4 마스터 계획 — §5 F64 "구현 완료" 추기 · §14 M41 ✅ · §15 R50 `← 실측` 추기 · 상태 줄 판번.
- [x] D-5 `backlog.md` — FB-41 §1 → §4 종결 이동 · R50 §3 상태 `감시(구현 완료 날짜)` · 기준일 줄 · `scripts/backlog-scan.ps1` PASS · 별지 §13 FB-41 배정 셀 끝 `← 완료(stage-59 · 날짜 · …)` · `CLAUDE.md` 머리 버전 줄·`VERSION`은 **발행 시**(사용자 회신 후 별도 release PR). ← 이행(2026-12-04): 문서분 이행 · `VERSION`(2.04.1 유지)·`CLAUDE.md` 버전 줄·tag 무접촉 · `backlog-scan.ps1` PASS 확인은 메인이 실행.

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **FB-35 ⓑ 잔류분 0** — 난이도 × 오답 이력 **자동 등급**·오답 시 자동 생성·상세 등급 3단·`difficulty` 산출 규칙 전부 미편성(이 stage가 승계한 것은 "사용자 요청 시 온디맨드 생성" 축뿐). **자동·일괄 생성 0**(문서 1건 = 사용자 클릭 1회 · 범위 일괄 [추가 해설] 버튼 없음).
- **노트 임베드 카드·`resolve-embeds`·노트 표면 0** — `DocEmbedReadCard.tsx`·`schemas/embed.py`·`embed_service.py`·`editor2/` 전부 diff 0(해설을 표시하지 않는 봉인 스키마 — R20 · 임베드에 해설을 여는 것은 D11·R20 재론 사안).
- **FTS 색인 0**(`documents_fts`·트리거·`search_service.py` 무접촉) · **인쇄 0**(`components/print/*` diff 0) · **편집 0**(`DocEditor`·`DocBlockEditor`·`DocumentUpdate`에 필드 없음 — 수동 수정 불가) · 반입 규격(§8.2)·미리보기·답지 반입 무접촉 · 문서 분기·복제 사본 미승계.
- **개념 문서 본문(`content`)에 대한 "더 쉽게 설명" 0** · 사용자 질문 입력·깊이 선택·대화형 후속 질문 0 · 추가 해설 다회·이력·버전 0(문서당 1개) · 메타 컬럼·별도 테이블 0.
- **원 해설·정답 무접촉** — 잡은 `answer`·`explanation`·`*_blocks`·`blocks_version`을 쓰지 않는다(`demote_blocks` 호출 금지) · `_explanation_spec_lines`·`_build_explain_prompt`·`_build_regenerate_prompt` 문구 diff 0 · F44 [AI 풀이 생성]의 대상 제한(409)·초안 → 적용 2단·마커 무변 · `ExplainJobPanel` 동작 무변.
- **신규 LLM 호출 경로 0** — 엔진 스트리밍 함수 호출 지점 수 불증(`_run_text_prompt` 추출만) · 다른 kind의 호출 루프 정리·프롬프트 파일화·잡 영속화는 V3-03~06 몫 · 잡 TTL·동시 1개·일시정지·취소 계약 무변 · 잡 목록에 산출 원문 0.
- 길이 서버 검증·잘라내기 0 · estimate API 0 · "다시 묻지 않기" 저장 0(규약 J 대안 ⓒ — 회신 후) · settings 키 0 · localStorage 키 0(규약 K 폴백 발동 시만 1 — §7 기록) · 새 라우트·내비 항목 0 · 하단 탭바 5 무변 · `tokens.css` 무변 · 신규 의존 0.
- **FB-39(퀴즈 실행 화면의 문서 상세 선조회 유출) 0** — 별도 설계 결정 사안(이 stage는 그 경로에 필드 1개가 따라 실릴 뿐 새 조회를 만들지 않는다 — R50 ⑤에 기록). **FB-34(`runs/adopt` 퇴역) 0** — "다음 핵심 stage 동승" 조건이지만 이관 완료 확인(사용자 기기 전부 `/import` 1회 접속)이 미회신 → 이월(backlog FB-34 행 유지). stage-54 캡처·V3 계획 무접촉.

## 5. DoD (완료 정의)

**자동 검증(에이전트 수행):**
1. `run-tests.ps1` 대상 4파일 + `-Full` 통과(회귀 0) · `invariant-scan.ps1` PASS · `npm run build` 성공 · Alembic 빈 DB 왕복 성공.
2. 백엔드 diff = `models.py` · `alembic/versions/<rev>_s59_explanation_extra.py`(신규) · `schemas/{document,attempt,exam,applied_exam,srs,explain}.py`(+kind Literal 선언 파일) · `services/{convert_service,document_service,attempt_service,exam_service,applied_exam_service,srs_service,trash_service}.py` · `routers/documents.py` · `tests/test_explanation_extra.py`(신규) + 진입점 표 테스트 2파일 **안** · `prompts/`·`schemas/quiz.py`·`schemas/embed.py`·`search_service.py`·`import_service.py` 무접촉.
3. 프론트 diff = `api/types.ts` · `api/explanationExtra.ts`(신규) · `components/ExplanationBlock.tsx`·`ExplanationExtraPanel.tsx`(신규) · `components/RegenerateJobPanel.tsx` · `utils/jobRoutes.ts` · `pages/{DocumentDetail,QuizRun,Review,Study,ExamRun,Flashcards}.tsx`(+kind 라벨 Record 파일이 있으면 그것) **안** · `components/print/*`·`editor2/*`·`DocEditor.tsx`·`ExplainJobPanel.tsx`·`MarkdownView.tsx` 무접촉 · 새 색 리터럴 0 · 엔트리 청크 Δ 기록(R37).
4. 유출 단언(B-9 ⓙ · V-2 ⓒ) 통과 — 채점 전 응답·임베드·잡 목록에 `explanation_extra` 0 · 풀이 중 화면에 진입점 0(V-3 ⓑ).
5. API 스모크 V-2 ⓐ~ⓔ + 브라우저 V-3 ⓐ~ⓗ 통과(LLM 실호출 0 · 임시 서버 종료 + 리스너 부재 확인) · 문서 묶음 D-1~D-5.

**사용자 확인(게이트 본체):**
6. **추가 해설 표본 5문항 실생성**(계산·절차형 2문항 이상 포함) — 기준 4: ⓐ 원 해설이 건너뛴 "왜"를 실제로 설명한다(원 해설 되풀이 아님) ⓑ 쓰인 공식·개념의 원리와 적용 상황이 들어 있다 ⓒ 창작 의심(없는 수치·출처·틀린 원리) 0 ⓓ 분량·난이도가 읽을 만하다. **부적합 1건 이하 회신 = 통과** · 2건 이상 = 규약 E 문구 보정 후 재표본(발행 보류). ⓔ **끊기지 않고 자연스럽게 이어지는 설명 글**이다(라벨·목록 토막 0 — 2026-12-04 규약 E 개정 기준).
7. **실사용** — ⓐ 퀴즈·복습 중 [추가 해설] 요청 → 다음 문제로 넘어갔다 돌아오거나 다음 날 다시 풀었을 때 그 해설에 추가 해설이 계속 보인다 ⓑ 매번 뜨는 확인 모달이 번거로운지(**규약 J 대안 ⓒ 채택 여부 회신**) ⓒ 기본 펼침이 화면을 과하게 차지하는지(접힘 기본으로 바꿀지 회신) ⓓ [다시 생성]·[삭제]·재생성 [교체] 시 삭제가 기대대로 ⓔ 노트 임베드 카드 제외가 불편한지(요구 원문 "노트" — §4 · 해설을 표시하지 않는 표면이라 제외했음) ⓕ **폰 실기기** — 버튼 터치·모달·뒤집기 카드 뒷면 스크롤·오조작 0 · **치명 결함 0 회신** = 발행 게이트.

**게이트**: 1~5 전건 + 6 통과 + 7 치명 0 → 발행(§6 ①). **착수 게이트: 없음**(사용자 확정 대기 0 — 권고안 확정 · 이견 시 해당 규약만 교체).

## 6. 완료 시 절차 (CHANGELOG 머리 규약 ⑤)

1. `docs/03-release/CHANGELOG.md` — **v2.05.1 항목 1개**(핵심 · 규약 ② MM+1·PP=1). **발행 단위**: 완료 시점에 stage-57(v2.04.2)·stage-58(v2.04.3)이 미발행이면 **한 발행 단위로 합류**(`VERSION` 2.05.1 한 번 · tag 1개 — 48~51·55+56 전례 · 번호 재부여 없음 · 57·58의 DoD 사용자 회신은 각자 유지) · 이미 발행됐으면 단독. stage-54가 이 stage보다 먼저 완료·발행되면 그쪽이 v2.05.1이고 이 stage는 v2.06.1(선점 없음 — 완료 시 재판정). 불릿 = 해설이 보이는 모든 화면 [추가 해설] · 성공 즉시 저장·계속 표시 · [다시 생성]·[삭제] · 무검토 생성 고지 · DDL 1 · 신규 엔드포인트 3 · 응답 가산 5.
2. 루트 `VERSION` 2.05.1 — 사용자 회신(DoD 6·7) 후(release PR 별도).
3. `stage-index.md` 59행 갱신(완료·일자·산출 버전) · stage-54 행 산출 버전 문구 재판정.
4. `backlog.md` — **FB-41** §1 → §4 종결 이동(`종결(stage-59 · 날짜)`) · **R50** §3 `감시(구현 완료 날짜)` · FB-35 행은 §1 잔류(ⓑ 자동 등급) · 기준일 줄 · `scripts/backlog-scan.ps1` PASS.
5. 출처 추기 — 별지 §13 FB-41 배정 셀 끝 `← 완료(stage-59 · 날짜 · …)` · 마스터 §5 F64·§14 M41 ✅·§15 R50 `← 실측`.
6. 설계 — api §4.35·포인터 4곳 + screens §5.3·포인터 5곳 확정 표기 · 색인 상태 줄 다음 판번(밀리는 판 archive 이동만).
7. 매뉴얼(D-1) · `CLAUDE.md` 머리 버전 줄 1곳(발행 시) · git tag(release PR 별도).
8. **후속 등재 의무**: DoD 7 회신에서 나온 규약 교체(확인 모달 생략 · 접힘 기본 · 임베드 표시 · 자유 질문)는 별지 §13 새 FB로 등재만(이 stage에서 구현 확장 금지).

## 7. 완료 기록 (구현·검증·문서 경위 정본 — 착수 후 추기)

- **편성**(2026-12-04): 지시서 확정 — FB-41 단독 · 버전 영향 핵심(v2.05.1 예정 · 57·58 미발행 시 합류) · 위임 판정 규약 A~M(착수 전 결정 ⓐ~ⓖ = A~G · 권고안 확정 + 대안 표 — 사용자 이견 시 변경) · **사용자 확정 대기 0** · 등재 실측 정정 4(노트 임베드 = 해설 미표시라 제외 · `Review.tsx:430` 조건부 · srs 큐 해설 = flashcard만 · 모의고사 결과 스키마 2개) · api §4.35 신설 + §4.5·§4.7·§4.20·§4.24 포인터 · screens §5.3 `[S59]` + 포인터 5(Design v1.77) · 마스터 §6.2 `explanation_extra` · F64 · M41 · R50(Draft v0.66) · stage-index 59행 · backlog FB-41·FB-35·R50·기준일 · 별지 §13 FB-41 편성 추기.
- **구현**(2026-12-04 · 커밋 백엔드 `f07ec82` · 프론트 `b83da62`): **백엔드** — `models.py` 1컬럼 + Alembic **`e8b3c5d1f402`**(down `d4e7a2b91c56` · 빈 DB 왕복 성공) · 응답 스키마·직렬화 5곳 가산 · `_run_text_prompt` 추출 + `explain_extra` 잡(시작·실행·상태·삭제) · 라우트 3 · `trash_service` 참조원 컬럼 +1 · `apply_regenerate_job` 무효화 · `tests/test_explanation_extra.py` 20건 · `schemas/llm.py`의 kind는 plain `str`이라 무변(B-7 조건부 항목 해당 없음). **프론트** — 신규 `api/explanationExtra.ts`·`components/ExplanationBlock.tsx`·`components/ExplanationExtraPanel.tsx` · 6화면 9지점 결선 · `tsc` 0 · 빌드 성공 · **엔트리 청크(R37) 1,528,915 → 1,537,639 B(Δ +8,724 B · +0.57%)**(검토 반영 후 최종 1,538,273 B · Δ +9,358 B).
- **지시서 대비 편차 ①~⑧(전부 Opus 검토 타당 판정)**: ① **Alembic downgrade = 네이티브 `op.drop_column`**(지시서 `batch_alter_table` 대신 — batch 재생성이 documents FTS 트리거 3개 `documents_fts_ad/ai/au`를 지우는 것을 실측 · 리뷰어 재현 · SQLite 3.49.1 → §2 A 정정 · 기존 마이그레이션 2건의 같은 결함 = FB-42) ② `stores/flashcardSession.ts` 1필드 가산(DoD 3 목록 밖 — 큐 카드 매핑에 필요) ③ 확인·삭제 모달 = `createPortal(document.body)`(뒤집기 카드의 `transform` 조상에 `fixed`가 갇힘) ④ 잡 추적 보조 = **세션 메모리 Map**(문서 → job_id · localStorage 0 유지 — `useJobRecovery`는 running만 재탐색해 화면 이동 중 완료된 잡을 놓침 · 규약 K "폴백 시 §7 기록" 이행) ⑤ 무효화 키 = `documentKeys.detail(id)`(지시서 `['documents', id]`는 실제 키와 불일치 — 지시서 문구 오류 → §2 K 정정) ⑥ 학습 재방문 "이전 풀이" 카드 표시 조건 확대(원 해설이 비고 추가 해설만 남은 경우도 표시 — 규약 H "표시는 한다" 이행) ⑦ 단축키 가드 "열린 `[role="dialog"]`가 있으면 무시" 1줄 = `QuizRun`·`Review`·`Flashcards`·`Study` 4페이지(기존 `ReportErrorButton` 모달의 같은 문제도 함께 해소) ⑧ **지시서 결함(편성 실측 오류)** — `DocumentDetail`의 `hasAnswerSection`이 문제·플래시카드에만 참 → 개념 문서의 해설은 어느 화면에도 표시되지 않아 규약 F "개념 문서는 문서 상세에서 대상"이 도달 불가(백엔드는 계약대로 허용 · 표시 표면 신설은 범위 밖 → §2 F 정정 · 설계 §4.35·§5.3 1구).
- **규약 E 개정**(2026-12-04 · 커밋 `14ae142` — 지시서 §2 E 정본·대안 표·B-9 ⓐ·DoD 6 ⓔ · 설계 api §4.35·색인 상태 줄 · 마스터 F64 · 별지 FB-41 편성 추기에 반영 완료): 계기 = 브라우저 실측용으로 임시 DB에 심은 **라벨 4부 더미 문장**을 사용자가 보고 "이게 뭐야.. 자연스럽게 문장으로 연결되어야지... 품질 개선 진행해" 지적 → **굵은 라벨 4부 폐기 → 이어지는 서술형**(과외 선생님이 말로 풀어 주듯 · 소제목·굵은 라벨·목록·"항목 — 설명" 메모식 금지 · 2~4문단을 접속 표현으로 연결 · "~합니다" 체 · 흐름 = 단계마다 왜 → 공식·개념의 원리 → 언제·어떻게 적용 → 맺는 한마디).
- **LLM 실호출 1회(규약 M "에이전트 LLM 실호출 0"의 예외 — 사용자 "품질 개선 진행해" 지시 이행 확인용)**: 개정 프롬프트로 임시 서버(8765 · 격리 워크트리 빈 DB)에서 "2x = 10" 문제 1건 생성 → 라벨·목록 0 · 3문단 + 수식 2줄 · "~합니다" 체 · 저울 비유로 양변 나누기 이유 → 등식의 성질·역연산 원리 → `3x=12`·`x+3=8`·`x÷4=2` 적용과 "10-2=8" 오답 경계 → 맺는 한마디. 결과를 사용자에게 제시. **DoD 6(표본 5문항)은 여전히 사용자 회신 게이트.**
- **검증**(2026-12-04): V-1 — 관련 4파일 통과 · 전체 739 passed(사용자의 미커밋 `tests/test_security_guards.py` 문법 오류 파일만 제외 — 이 stage와 무관) · invariant PASS. V-2 ⓐ~ⓔ — **서버 미기동 TestClient 갈음**으로 통과(백엔드 에이전트 + 리뷰어 각 1회). V-3(임시 서버 8765 · 격리 워크트리 · 시드 4건 · 데스크톱 + 390px iframe) — ⓐ~ⓕ 통과 · ⓖ 통과(가로 스크롤 0 · 버튼 높이 36 · 플래시카드 뒷면 외곽 254/254 넘침 0 · 안쪽 스크롤 158/323 — [다시 생성]·[삭제]는 스크롤 뒤 도달 · 버튼 폭 24px → 검토 반영에서 ≥44px로 확대) · **ⓗ 부분 확인**(다크 색 값 정상 · 포털 모달 다크 토큰 · OS 다크라 라이트 비교와 전 과정 콘솔 0은 부분 확인). ⓒ의 [생성]은 큐 일시정지 상태에서만 · 규약 L 실측 통과(카운트다운 중 클릭 → 미진행 + 모달 · 모달 중 1~4·Enter 무반응 · 뒷면 영역 클릭이 카드 미뒤집음). 임시 서버 종료·리스너 부재 확인.
- **검토**(Opus · 2026-12-04): **조건부 통과 — 치명 0 · 중요 0 · 경미 4 → 전건 반영**(반영 커밋 = `7955516`): ① `start_explain_extra_job`의 중복 잡 검사와 등록을 **한 락 구간**으로(동시 시작 경합 — 스레드 2개로 재현) ② 409 `extra_exists`·잡 error·만료 404 시 패널이 문서 상세를 재조회해 캐시에 반영 + 서버 `error_info.action` 분기 ③ 응용 모의고사 결과 값 테스트 1건 추가 ④ 체크리스트·§7 기록 불일치(이 완료 문서 묶음으로 해소). 편차 ①~⑧ 전부 타당 판정. 검토 반영 후 최종 수치 = `test_explanation_extra.py` 23 · 전체 742 passed · 엔트리 1,538,273 B(Δ +9,358 B) · 반영분 재실측(임시 서버 8765): 서술형 렌더·버튼 44×36 이상·Space/Enter 전파 차단 통과 · `extra_exists` 재조회 경로는 브라우저 재현 수단이 없어 미실측(tsc·빌드만).
- **범위 밖 발견 → 등재만(코드 0)**: **FB-42**(결함·잠재 — 기존 Alembic downgrade 2건 `9b1e0f7c4a2d_s35_documents_blocks.py:41`·`a1c9f3d8e421_s28_document_style.py:36`이 `batch_alter_table(recreate='always')`로 documents FTS 트리거 3개를 잃는다) · **FB-43**(관찰·접근성 — 플래시카드 앞면 상태에서도 뒷면 DOM이 `backface-visibility`로만 가려져 존재 · `aria-hidden`/`inert` 0) — 별지 §13 "2026-12-04" 블록 + backlog §2.
- **문서 묶음**(2026-12-04): D-1 매뉴얼(해설 보완 장 "추가 해설" 단락 + 작업 센터 1구) · D-2 설계 확정 표기(api §4.35 + 포인터 4 · screens §5.3 + 포인터 5 · Design **v1.78** — 밀리는 판 archive 이동은 보류) · D-3 CHANGELOG v2.05.1(발행 대기) · stage-index 59행 · D-4 마스터 F64·M41 ✅·R50 `← 실측`(Draft **v0.67**) · D-5 backlog FB-41 §4 종결 · R50 `감시(구현 완료)` · FB-42·43 행 · 별지 §13 FB-41 `← 완료`. **발행 미실시** — `VERSION` 2.04.1 유지 · `CLAUDE.md` 버전 줄·tag 무접촉 · 발행 게이트 = DoD 6(표본 5문항)·DoD 7(실사용·폰 실기기) 사용자 회신.
