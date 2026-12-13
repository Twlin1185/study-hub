# Stage 63 — 문서 제목 규칙 통일 + 반입 중복 판정 개편: 시험 식별 `exam_ref` · 제목 서버 조립 · 제목 제외 3단계 판정 · 기존 기출 일괄 정리 (FB-47 · F66 · M43 · R51) (v2.0.x · 핵심)

> 상태: **발행 완료 — v2.07.2(2026-12-06 · stage-57~64 한 발행 단위 · v2.07.1 합류 · 사용자 위임 발행(2026-12-06 "알아서 발행") — DoD의 사용자 확인 항목은 미회신 그대로 · 발행 후 실사용 이견은 FB 등재로 처리)** · 이하 = 발행 전 기록 그대로 — **완료 (발행 대기 — DoD 7·8·9 사용자 회신)** — 구현·검토 2026-12-06(커밋 `fed8094`·`96236f1` + 검토·실측 반영 `84a1b13` · Opus 검토 **조건부 통과** — 치명 0 · 중요 0 · 경미 5 전건 반영 · 전체 테스트 805 → 913 → **915**(검토 뒤 보강 +2) · invariant PASS(기준선 갱신 0) · `tsc` 0 · 빌드 성공 · Alembic `f3a7c9e2b815` 빈 DB 왕복 · V-1·V-2 통과 · **V-3 브라우저 실측 완료**(Chrome 확장 미연결 → Playwright · 사본 DB 임시 서버 — 실결함 1건 발견·수정·재실측 통과 · §7.6) · DoD 1~6 충족(4의 화면 확인은 문서 상세 — 퀴즈 풀이 화면에는 제목 표시 자리 없음 · §7.6) · 잔여 = 별지 §13 FB-47 행(미종결 — §7.9) · 경위·편차 정본 = §7 · `VERSION` 무변(2.04.1) — 발행은 사용자 회신 뒤 별도 PR. (편성 2026-12-06 · 번호 63.) **사용자 확정 대기 0(편성 보류 아님)** — 사용자 확정분(제목 3형식 · 기출 제목에 주제 없음)은 불변 · 착수 전 결정 ⓐ~ⓘ(§2 D-표)는 FB-47 행의 권고안으로 확정 + 대안 병기 · **사용자 이견 시 해당 규약만 교체**(stage-59~62 전례). **실제 값이 필요한 3종(종목 이름 · 날짜 → 회차 · 과목 번호 구간)은 코드·문서에 박지 않고 화면에서 사용자가 입력·확인해 설정에 저장**한다(§2 D) — 그래서 값 미확정이 구현을 막지 않는다. 사용자가 실제 DB에 대해 직접 해야 하는 일(일괄 정리 적용)은 DoD 7로 분리. **← 사용자 확인 항목 종결(2026-12-14 — 사용자 위임 대리 검증 · 사본 DB): DoD 7·8·9 통과(실 DB 적용은 테스트 데이터 초기화 예정이라 불요) — 결과 정본 = `backlog.md` FB-47 행 · 발견 오탐 = FB-59 흡수**
> **버전 영향: 핵심**(CHANGELOG 머리 규약 ③ — "새 기능 표면·저장 계약(DDL/API) 변경"): **DDL 1**(`documents.exam_ref` 컬럼 + 비유일 인덱스 1 · §6.2 · Alembic 1 · R51) · **신규 엔드포인트 3**(미리보기 시험 정보 1 · 일괄 정리 미리보기·적용 2) · **기존 응답·요청 순수 가산**(반입 미리보기 항목·요약·봉투 · 커밋 결정·결과 · `DocumentDetail`) · **반입 JSON 선택 필드 3**(`exam`·`topic`·`ask` — `format_version` 1 유지) · **settings 키 1**(`exam.profiles`) · 관계 종류 1(`reissue_of` — 자유 텍스트 · DDL 0) · AI 응용 생성 출력 `topic` 가산 · 신규 의존 0 · 기능 퇴역 0 · 새 라우트 0 · 잡 kind 0. → 산출 버전 = 규약 ② MM+1·PP=1 = **v2.07.1 예정**(현행 `VERSION` 2.04.1 · 번호 선점 없음 — 완료 순서로 확정 · 미발행 stage-57(v2.04.2)·58(v2.04.3)·59(v2.05.1)·60(v2.06.1)·61(v2.06.2)·62(v2.06.3)와의 발행 단위는 발행 시점 판정). 마스터 §14 **M43** · §5 **F66** · §15 **R51** 추가.
> 생성 경위: `backlog.md` §1 **FB-47**(별지 `editor-v2.plan.md` §13 "2026-12-06" 블록 567행 — 사용자 원문 "문서 제목이 매번 달라지고 있어 … 기출문제는 어떤 기출문제인지 알려주면 될것 같고, 일반 문제들은 어떤 내용을 학습하기 위한건지" · "반입 중복을 판단하는 다른 기준을 고민해보자" + 같은 날 반입 시뮬레이션 실측 ⓐ~ⓗ). **이 stage는 FB-47의 수직 슬라이스**(식별 저장 → 제목 조립 → 중복 3단계 → 기존 기출 정리)이고 **FB-47 행은 완료 뒤에도 잔여로 남는다**(§4 — 기존 AI 생성 10건의 주제 재부여 LLM 잡 · 실기 기출 실측 · 식별 정정 UI · FB-46 전례). **FB-48(변환본 지문 재서술 관찰)은 대상이 아니다**(재현 확인 선행 — §4).
> 정본 포인터: API 계약 = api **§4.36 `[S63]`**(신설) · §4.3·§4.21·§4.10 `[S63]` 포인터 · 화면 계약 = screens **§5.9 `[S63]`** · §5.11 `[S63]`(**Design v1.85**) · DDL = 마스터 §6.2 `documents.exam_ref` · 반입 규격 = `prompts/convert.md` §2(구현 시 개정 — B-7) · 불변 규칙 1(기출 제목에 주제·단서 0)·3(소프트 삭제 — 중복이어도 삭제 0)·4(`sources/` 무접촉)·5·6(§6.2 + Alembic)·8·9 · R7(식별·주제는 LLM이 원본에 있는 것만 — 창작 금지)·**R51** · 발행 절차 = CHANGELOG 머리 규약 ⑤.

## 1. 범위 (백엔드 + 프론트 · 코드 실측 2026-12-06)

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep 근거) |
|---|---|---|---|
| **FB-47 식별 저장**(backlog §1 · 별지 §13 567행 결정 ⓐ) | DDL 1 + Alembic 1 | `documents.exam_ref TEXT NULL` + 인덱스 — 기출 1문항의 시험 식별(`종목\|연도-회차\|필기·실기\|번호`) | `backend/models.py` `Document :43~` — `source_detail :79`(자유 서술 1칸뿐 · 식별 자리 0). Alembic head = `e8b3c5d1f402`(`alembic/versions/e8b3c5d1f402_s59_explanation_extra.py` — 컬럼 가산 + 네이티브 `drop_column` 전례) |
| **FB-47 제목 조립**(결정 ⓑⓒⓓ) | 순수 모듈 신설 + 생성 경로 3곳 결선 | 종류별 3형식을 서버 조립 1곳(`services/doc_identity.py`)으로 | 경로 ① 변환 — `prompts/convert.md:52`(title 행 = 예시 1줄 · 형식 강제 0) · 예시 `:191`·`:199` · 로더 `convert_service.py:66` `CONVERT_PROMPT_PATH` ② 외부 JSON — `import_service.py:370~372`(적힌 제목 그대로 · 빈 값만 오류) · 정규화 dict `:459~476`(`exam`·`topic` 자리 0) ③ AI 응용 — `applied_exam_service.py:425~433` `_derive_title`(지문 첫 줄 40자) · 저장 `:500~512`(`type="question"` · `title=_derive_title(…)` `:503`) · 통과 항목 dict `:395~407`(`tags`만 가산 — S24 전례) ④ 재생성 — `convert_service.py:2904~2905`(초안 제목이 있으면 덮어씀) |
| **FB-47 중복 판정**(결정 ⓖⓗⓘ) | 판정 교체 + 응답 순수 가산 | 제목+본문 해시 1종 → 제목 제외 3단계(식별 · 지문+보기 지문(指紋) · 유사) + 재출제 관계 | `import_service.py` — `_normalize_hash :98~102`(제목+본문 · 공백 정규화 + casefold · NFKC 0) · `_existing_hash_map :483~496`(활성 문서 전수) · 판정 `create_preview :659~660` · 상태 `:689` · `duplicate_of :711~713` · 캐시 `:725~734` · 요약 `:736~743` · 커밋 `commit_import :1100~`(`merge_into :1201`) · `_merge_document :1002~1028`(태그·`source_detail`·source만) · `_create_relation :1071~1097`(`explains` 고정). 스키마 `schemas/import_schema.py` — `PreviewItem :58~78` · `PreviewSummary :86~92` · `PreviewResponse :95~105` · `ImportDecision :127~138` · `CommitResult :155~164`. 관계 `models.py:279~294`(`relation` = Text · **CHECK 없음**) · 수동 생성 화이트리스트 `schemas/document.py:9` `RELATION_TYPES`(3종 — 무변) |
| **FB-47 미리보기 화면**(결정 ⓔⓘ) | 화면 가산 | 단계 표시 · 후보 비교 · 시험 정보 입력 · 제목 변경 표기 · 재출제 연결 체크 | `frontend/src/pages/import/PreviewStep.tsx` — 요약 `:82` · 배지 표 `:143` · 중복 비교 `:383~396` · `importShared.ts:68`(중복 의심·제외 경고 = 기본 `skip`) · `ImportPage.tsx:412~413`(`merge_into` 조립) · 타입 `api/types.ts:222·233·280·318` |
| **FB-47 기존 기출 정리**(결정 ⓕ — 기출분만) | 엔드포인트 2 + 설정 화면 1구역 | `exam_ref`가 없는 기존 기출의 식별 백필 + 제목 재조립(LLM 0 · 전/후 미리보기 → 적용) | 일괄 문서 변경 전례 = `POST /api/documents/bulk`(설계 §4.31 · `routers/documents.py` — `/{document_id}` 앞 선언) · 설정 저장 `routers/settings.py:15·20`(GET·PUT) · `settings_service.py` `DEFAULTS :14~39` · `_KEY_VALIDATORS` · `update_settings :275~288` |
| **FB-47 표시 동반** | 라벨·필터 2곳 | `reissue_of` 관계의 화면 표기 | `frontend/src/utils/relations.ts:13~20`(`embeds`만 제외 → 새 관계 값은 목록에 그대로 나온다) · `pages/DocumentDetail.tsx:49` `RELATION_LABEL` · `pages/QuizRun.tsx:56~60·65~87`("관련 개념" — 답 공개 뒤) · 제목 표시 `QuizRun.tsx:536~537` · `ExamRun.tsx:481` |

**문서-코드 불일치(편성 실측 — 임의 수정 없음 · 보고만)**: ① 설계 §4.3 `preview` 응답 예시(`study-app.design.api.md:78`)의 제목 `"2023-2회 17번: 정규화"`와 `prompts/convert.md:52·199` 예시는 **주제를 넣은 기출 제목** — 이 stage가 폐기하는 형식(B-7·D-1에서 개정) ② FB-47 행·편성 요청의 "DB 224건 = 114 + 100 + 10"은 등재 시점 실측값 — 편성에서 DB를 다시 세지 않았다(일괄 정리 미리보기가 실제 수를 보여 준다 · §7에 기록) ③ `pickManualRelations`가 `derived_from`도 걸러내지 않는다(`relations.ts:13~15`) — AI 생성 문항의 근거 관계가 관계 목록에 원문 값으로 표시될 수 있음(기존 동작 · 이 stage 범위 밖 — §4).

## 2. 확정 규약 (착수 전 결정 — 위임 판정 · 이 문서가 정본 · **사용자 확정 대기 0** · 권고안 확정 + 대안 — **사용자 이견 시 변경**)

### 착수 전 결정 D-표 (FB-47 ⓐ~ⓘ)

| 결정 | 채택안 | 대안(기각·보류 사유) | 근거 실측(별지 §13 FB-47) | 규약 |
|---|---|---|---|---|
| **사용자 확정(불변)** | 제목 3형식 — 기출 `{연도}-{회차}회 {필기\|실기} {번호}번 [{과목}]` · 모의고사 `[{과목}] {주제}` · 확인 문제 `{주제}: {묻는 것}` · **기출 제목에 주제 없음** | — | 사용자 원문 2026-12-06 | B |
| ⓐ 식별 저장 | `documents.exam_ref` 1컬럼(+ 인덱스) | 제목·`source_detail` 재파싱(DDL 0) — 사용자가 제목을 고치면 깨지고 "2020년 4회 61번"/"기출문제 38번" 혼재로 파싱 불가 | 1단계 판정 100/100(3경우) · 식별 없이는 누락 29/100 | A |
| ⓑ 날짜 → 회차 | 종목별 표(`settings` `exam.profiles`) + 표에 없으면 화면에서 1회 입력 → 표에 저장 · **코드에 값 0** | 코드 상수 표 — 시험 일정은 매년 바뀌고 종목마다 다름 · 편성에서 값을 실측할 수 없음 | 사이트는 날짜만 제공 | D |
| ⓒ 과목 | 종목별 필기 번호 구간 표(같은 설정 키) · 표에 없으면 `[과목]` 생략 · 일괄 정리 화면이 기존 제목의 `[과목]`에서 구간을 **제안**하고 사용자가 확인 | LLM 산출 — 비용·불안정 | 번호 구간 → 과목이 기존 날짜형 100건과 100/100 일치 | D |
| ⓓ 주제 | LLM 출력 가산 — 변환 `topic`·`ask` · AI 응용 `topic` · 서버가 조립 · 누락 시 폴백(문항 폐기 0) | LLM이 제목을 규칙대로 직접 쓰게 함 — 형식 강제 0이 현행 문제의 원인 | accumulate `tags` 가산 전례(S24) | B·H·J |
| ⓔ 외부 JSON | 미리보기 경고 + 교정안(식별이 풀리면 조립 제목으로 교체 · 원 제목 병기 · 규칙 밖·지문 그대로 제목은 경고 배지) — **차단 0** | 규칙 밖 제목 = 오류 — 기존 반입 파일이 전부 막힘 | 외부 JSON 100건이 `2022-04-24 필기 88번 [품질경영]` 형식 | C·E·L |
| ⓕ 일괄 정리 | **기출분만 이 stage**(LLM 0 · 전/후 미리보기 → 사용자 적용 · 항목별 제외 · 변경 내역 내려받기) · **AI 생성 10건의 주제 재부여 LLM 잡 = FB-47 잔여** | 한 stage에 LLM 잡까지 — 잡 kind·프롬프트·표본 게이트가 붙어 범위 과대(분할 판정 = 아래 "범위 분할") | 기출 제목은 LLM 없이 조립 가능(ⓗ 100/100) | K |
| ⓖ 유사도 | 글자 5-gram 자카드 ≥ 0.6 | `source_match` 12자 조각 커버리지 재사용 — 같은 표본에서 재출제 쌍 일부가 0.5~0.6(분리도 열세) | 0.6에서 12쌍 전부 재출제 · 오탐 0·누락 0(표본) | E |
| ⓗ 재출제 | 반입 허용 + `document_relations` `reissue_of`(새 값 · 자유 텍스트 → **DDL 0·CHECK 0 실측** `models.py:290`) · 지문 일치 = 기본 연결 · 유사 = 표시 + 사용자가 체크하면 연결 | 기존 `related` 재사용 — 수동 관계와 섞여 재출제만 골라 볼 수 없음 | 2019-4회 9건이 전부 2022-2회 재출제 | E·G |
| ⓘ 미리보기·재생성 | 기존 `status`(`duplicate_suspect`)·`merge_into` 흐름 유지 + 단계·후보 필드 순수 가산 · **재생성 [교체]는 문제 타입의 제목을 바꾸지 않는다** | 새 `status` 값 추가 — 기존 프론트 분기(`importShared.ts:68`)·요약 계약이 깨짐 / 재생성 제목 변경을 `exam_ref` 문서에만 금지 — 확인 문제 제목이 다시 제각각 | 재생성도 LLM이 제목을 바꿀 수 있음(`:2904`) | E·I·L |

**범위 분할 판정(이 stage = 응집된 수직 슬라이스)**: 식별 저장 없이는 1단계 판정이 없고, 기존 문서에 식별을 백필하지 않으면 1단계가 **기존 DB를 상대로 0건 일치**한다(식별이 새 문서에만 있음). 그래서 "DDL + 조립 + 3단계 판정 + 기출 백필"은 한 stage로 묶어야 사용자가 체감하는 결과(같은 시험을 다른 경로로 받아도 중복으로 잡힘)가 나온다. 반대로 **LLM을 부르는 정리(AI 생성 10건 주제)** · **실기 기출** · **식별 정정 UI**는 이 슬라이스 없이도 따로 설 수 있어 잔여로 뗐다(§4).

### A. 시험 식별 = `documents.exam_ref` (결정 ⓐ · R51)

- `exam_ref TEXT NULL` · 인덱스 `ix_documents_exam_ref`(**비유일** — 사용자가 식별이 같은 항목을 일부러 [새로 추가]할 수 있다 · 기존 DB에 이미 겹침이 있을 수 있다).
- **형식(정본)**: `{종목}|{연도}-{회차}|{구분}|{번호}` — 예 `품질경영기사|2022-2|필기|88`.
  - 종목 = 앞뒤·내부 공백 제거 · `|` 포함 금지 · 1~40자 / 연도 = 4자리 정수(1990~2099) / 회차 = 1 이상 정수 / 구분 ∈ {`필기`, `실기`} / 번호 = 1 이상 정수(0 채움 없음).
  - **전부 있어야 저장한다**(한 칸이라도 비면 NULL — 반쪽 식별 저장 0).
- 대상 타입 = **`past_question`만**. 그 밖 타입은 항상 NULL.
- NULL = 식별 없음(기존 행 소급 0 — 백필은 규약 K의 사용자 적용으로만).
- **쓰기 경로 3곳뿐**: 반입 커밋 [새로 추가](규약 G) · 반입 커밋 [병합](대상이 NULL일 때만 채움) · 일괄 정리 적용(규약 K). `PATCH /api/documents/{id}` 요청 스키마에는 **필드 없음**(§4 — 정정 UI는 잔여).
- 읽기: `DocumentDetail.exam_ref`(순수 가산 · 문서 상세 메타 1줄 표시) · 그 밖 응답(목록·검색·`quiz/session`·임베드)에는 싣지 않는다.
- Alembic 1개: `add_column('documents', Column('exam_ref', Text, nullable=True))` + `create_index('ix_documents_exam_ref', 'documents', ['exam_ref'])` · `down_revision = 'e8b3c5d1f402'`(착수 시 `alembic heads` 재확인) · **downgrade = `drop_index` → 네이티브 `op.drop_column`**(`batch_alter_table` 금지 — 재생성이 documents FTS 트리거 3개를 지운다 · stage-59 실측 · FB-42).
- FTS 미색인(트리거 무접촉) · 블록 무관(`demote_blocks` 호출 0) · 백업 자동 포함(VACUUM INTO).

### B. 제목 조립 = 순수 모듈 1곳 `services/doc_identity.py` (결정 ⓑⓒⓓ · 사용자 확정 형식)

- **신설 · DB·파일·네트워크 접근 0 · 표준 라이브러리만**(`re`·`unicodedata`·`hashlib`) — 표(회차·과목)는 인자로 받는다.

| 함수 | 계약 |
|---|---|
| `format_exam_ref(cert, year, round, kind, number) -> str` · `parse_exam_ref(ref) -> ExamRef \| None` | 규약 A 형식 · 왕복 동일 · 형식 위반 = `ValueError` / `None` |
| `subject_for(profile, kind, number) -> str \| None` | 과목 표(규약 D) 구간 조회 · 없으면 `None` |
| `build_past_title(ref, subject) -> str` | `2022-2회 필기 88번 [품질경영]` · 과목 `None`이면 `2022-2회 필기 88번` · **종목·주제·태그를 넣지 않는다** |
| `build_applied_title(subject, topic) -> str \| None` | `[품질경영] 관리도 해석` · 과목 `None`이면 `관리도 해석` · 주제 없으면 `None`(호출부 폴백) |
| `build_check_title(topic, ask) -> str \| None` | `정규화: 제3정규형의 조건` · 둘 중 하나라도 없으면 `None` |
| `infer_exam(title, source_detail) -> dict` | 제목·`source_detail`에서 식별 조각 추정(아래 패턴 3종 · 못 찾은 칸은 키 없음 · 종목은 추정하지 않는다) |
| `clean_label(text, max_len=30) -> str \| None` | 주제·묻는 것 정리 — 개행·연속 공백 → 공백 1개 · 앞뒤 공백·끝 구두점 제거 · 30자 초과분 절단 · 빈 값 `None` |
| `normalize_text(text) -> str` · `fingerprint(content, choices) -> str \| None` · `shingles(text, n=5) -> frozenset` · `jaccard(a, b) -> float` | 규약 E |

- **추정 패턴(`infer_exam` — 기존 DB의 실제 제목·`source_detail` 형태 3종)**: ⓐ `(\d{4})-(\d{1,2})회\s*(필기|실기)?\s*(\d{1,3})번` ⓑ `(\d{4})-(\d{2})-(\d{2})\s*(필기|실기)?\s*(\d{1,3})번`(날짜형 — 회차는 표 조회) ⓒ `(\d{4})년\s*(\d{1,2})회\s*(\d{1,3})번`. 제목 → `source_detail` 순으로 첫 일치만. "기출문제 38번"처럼 연도·회차가 없으면 번호만 얻는다.
- **기출 제목은 `exam_ref`가 있을 때만 조립한다.** 식별이 불완전하면 들어온 제목을 그대로 두고 경고(규약 C).
- **주제 길이·내용**: `topic`·`ask` 각 30자 이하(서버는 `clean_label`만 — 내용 검증 0). **정답·보기 문구를 넣지 말라**는 지시는 프롬프트 몫(규약 H·J).
- 제목은 **유일 값이 아니다**(같은 주제의 문항 2건이 같은 제목일 수 있다 — `doc_no`가 식별자).
- 개념·플래시카드 제목은 규칙 없음(들어온 그대로 — §4).

### C. 반입 항목의 식별·주제 필드 (반입 JSON — `format_version` 1 유지 · 선택 필드 3 가산)

- `exam`(객체 · `past_question`에만 의미): `{"cert": "품질경영기사", "year": 2022, "round": 2, "date": "2022-04-24", "kind": "필기", "number": 88}` — **전 키 선택**(모르는 칸은 생략 또는 `null`). `round`와 `date`는 둘 중 하나만 있어도 된다.
- `topic`·`ask`(문자열 · `question` 타입에 의미): 확인 문제 제목 조립 재료.
- 검증: **형식이 어긋나도 항목을 오류로 만들지 않는다**(§4.17 ⑤ 부분 반입 정신 · `suggest_categories` 전례) — 타입 불일치·범위 밖 값은 그 칸만 버리고 항목 경고 `exam_malformed`. `strict`(변환 산출물)에서도 필수 아님.
- **식별 해석 순서(기출 항목마다)**: ① 항목 `exam`의 칸 ② 빈 칸 = `infer_exam(제목, source_detail)`(이 경로로 채운 칸이 있으면 `exam_inferred: true`) ③ 빈 칸 = 미리보기 시험 정보(규약 F — 종목·연도·회차·구분만 · 번호는 채우지 않는다) ④ `round`가 비고 `date`가 있으면 설정의 회차 표 조회(규약 D) ⑤ 전부 차면 `exam_ref` 확정 → 제목 = `build_past_title` · 한 칸이라도 비면 `exam_ref = null` + 경고 `exam_unidentified`(제목은 들어온 그대로 · 2·3단계 판정은 한다).
- **제목 결정(항목 타입별)**: `past_question` = 위 ⑤ / `question` = `build_check_title(topic, ask)`가 값을 주면 그것, 아니면 들어온 제목 + 경고 `title_rule_miss` / 그 밖 타입 = 들어온 제목.
- 조립으로 제목이 바뀌면 원 제목을 `title_original`로 함께 싣는다(화면 병기 — 규약 L).
- 경고 `title_is_content`: 정규화한 제목이 정규화한 지문의 머리(제목 길이 10자 이상)와 같으면 — 문제 타입에만. 표시만(기본 반입 제외 아님).

### D. 회차 표·과목 표 = 설정 키 `exam.profiles` (결정 ⓑⓒ · DDL 0 · **코드에 실제 값 0**)

```json
{
  "품질경영기사": {
    "rounds":   { "2022-04-24": "2022-2" },
    "subjects": { "필기": [ { "from": 1, "to": 20, "name": "…" }, { "from": 21, "to": 40, "name": "…" } ] }
  }
}
```

- 기본값 `{}`(`settings_service.DEFAULTS`) · 키 = 규약 A의 종목 정규형.
- 검증기 1개(`_KEY_VALIDATORS`): 최상위 객체 · `rounds` 값 = `^\d{4}-\d{1,2}$` · 키 = `YYYY-MM-DD` · `subjects` 키 ∈ {`필기`,`실기`} · 구간 `1 ≤ from ≤ to` · 같은 구분 안 구간 겹침 금지 · `name` 1~20자 — 위반 422(§3 규약).
- **값이 들어오는 길 3개(전부 사용자 입력·확인)**: ⓐ 반입 미리보기의 시험 정보 입력(규약 F — 날짜 → 회차 1건 저장) ⓑ 일괄 정리 적용(규약 K — 그 자리에서 입력한 회차 + 확인한 과목 구간 저장) ⓒ 기존 `PUT /api/settings`(직접 — 화면은 ⓑ의 과목 표 편집을 재사용).
- **편성은 실제 값(종목 이름 · 2022-04-24가 몇 회인지 · 과목 5개의 이름)을 확정하지 않는다.** 일괄 정리 미리보기가 기존 제목의 `[과목]` 표기에서 구간을 **제안**하고(규약 K), 사용자가 확인·수정해 저장한다.
- 표에 종목·구간이 없으면 과목 생략(실기·타 종목은 표를 만들기 전까지 `[과목]` 없는 제목).

### E. 중복 판정 = 제목 제외 3단계 (결정 ⓖⓗⓘ)

**정규화·지문(指紋)·유사도**
- `normalize_text` = NFKC(아래첨자 `₂₇` → `27`) → casefold → 마크다운 이미지 `![…](…)` 를 고정 토큰 `[img]`로 → 모든 공백 제거.
- `fingerprint(content, choices)` = SHA-256( `normalize(content)` + `\x1f` + 보기별 `normalize` 를 `\x1f`로 이음 ). **`[img]` 토큰을 뺀 길이가 15자 미만이면 `None`**(판정 불가 — 짧은 지문 + 이미지 보기 문항이 서로 같아 보이는 것을 막는다).
- 유사도 = `normalize(content + 보기 전부)`의 글자 5-gram 집합 자카드. 기준 **0.6**(모듈 상수 `SIMILAR_THRESHOLD`).

**판정(항목마다 — 비교 대상 = 활성 문서 `is_active = 1`)**

| 단계 | 조건 | 결과 |
|---|---|---|
| **1 식별 일치** | 항목 `exam_ref` 확정 **그리고** 같은 `exam_ref`의 활성 문서 존재 | `status: duplicate_suspect` · `dup_stage: 1` · `duplicate_of` = 그 문서(여럿이면 `id` 최소) · 기본 결정 = 건너뛰기(현행 흐름 그대로) |
| **1 불일치 경고** | 1단계 일치인데 자카드 < 0.1 **그리고** 지문(指紋) 불일치 | 위 결과 + 경고 `exam_ref_mismatch`("식별은 같은데 본문이 다릅니다 — 회차·번호 표기를 확인하세요") |
| **2 지문 일치** | 1단계 아님 · `fingerprint` 일치하는 활성 문서 존재 · **양쪽 다 `exam_ref`가 있고 서로 다른 경우는 제외**(= 재출제) | `status: duplicate_suspect` · `dup_stage: 2` · `duplicate_of` |
| **2 폴백** | `fingerprint`가 `None`(판정 불가) | 종전 `_normalize_hash(제목, 본문)` 일치를 2단계로 취급(플래시카드처럼 본문이 없는 타입의 현행 동작 보존) |
| **재출제** | 양쪽 다 `exam_ref` 확정 · 서로 다름 · 지문 일치 **또는** 자카드 ≥ 0.6 | `status: ok` · `dup_candidates`에 `kind: "reissue"`(지문 일치 = `exact: true`) — 반입은 그대로 · 관계 연결 제안(규약 G) |
| **3 유사** | 위 어디에도 안 걸림 · 문제 타입 · 자카드 ≥ 0.6 | `status: ok` · `dup_stage: 3` · `dup_candidates`에 `kind: "similar"` — **표시만**(기본 결정 = 새로 추가) |

- `dup_candidates` = 점수 내림차순 **최대 3건** — `{id, doc_no, title, exam_ref, kind: "duplicate"|"reissue"|"similar", exact: bool, score: float}`(score는 소수 둘째 자리).
- 3단계·재출제 비교는 **문제 타입끼리만**(`question`·`past_question`) · 1·2단계는 전 타입.
- **미리보기 1회에 기존 문서의 정규화·5-gram을 1번만 계산**(항목마다 다시 계산하지 않는다). 소요는 V-1에서 계측해 §7에 기록(사용자 DB 규모에서 100항목 3초 초과면 보고 — R51 ④).
- **같은 미리보기 안 항목끼리의 중복은 판정하지 않는다**(현행과 같음 — §4).
- 복구된 미리보기(`recovered`)는 현행대로 **복구 시점 DB 기준으로 재판정**.
- 원문 대조 게이트(§4.17 ⑥ `fabrication_suspect` 등)·`answer_source` 경고는 **무변** — 새 경고는 그 위에 얹는다.
- **새 경고 5종은 전부 "표시만"**(프론트 기본 반입 제외 목록에 넣지 않는다): `exam_unidentified` · `exam_malformed` · `exam_ref_mismatch` · `title_rule_miss` · `title_is_content`.

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ 1단계 일치 = 자동 건너뛰기(선택지 0) | 확정 처리 | 식별 오기(회차를 잘못 적은 파일)가 있으면 다른 문제가 조용히 빠진다 — 기본값만 건너뛰기로 두고 사용자가 바꿀 수 있어야 한다(R51 ①) |
| ⓒ 유사(3단계)도 기본 건너뛰기 | 보수적 | 0.6 미만 2쌍이 "같은 지문 · 묻는 것 다름"인 다른 문제였다 — 경계에서 누락 위험이 반입 누락으로 직결 |
| ⓓ 새 `status` 값(`duplicate`·`similar`·`reissue`) | 상태로 구분 | 기존 프론트 분기·요약·`import_runs` 요약 계약이 깨짐 — 필드 가산이 무해 |

### F. 미리보기 시험 정보 입력 — `POST /api/import/preview/{preview_id}/exam-context`

- 요청 `{cert?: str, year?: int, round?: int, kind?: "필기"|"실기", remember_round?: bool = true}` → 캐시 상태에 저장 → **식별·제목·중복 판정을 다시 계산**한 `PreviewResponse` 반환(같은 `preview_id` · 항목 `index` 불변 · 원문 대조 경고는 재계산하지 않고 유지).
- 적용 = **칸이 빈 기출 항목에만**(항목 자체 `exam`·추정으로 찬 칸은 덮지 않는다) · 번호는 채우지 않는다.
- `remember_round`가 참이고 항목들의 `date`가 **한 날짜로 모이면** `exam.profiles[cert].rounds[date] = "{year}-{round}"`를 저장한다(다음 반입부터 자동). 날짜가 여럿이면 저장하지 않는다(응답 `exam_context.remembered: false`).
- 응답 봉투 `exam_context`(순수 가산): `{cert, year, round, kind, needs: ["cert"|"round"|"kind"|"year"…], dates: ["2022-04-24"], remembered: bool}` — `needs` = 기출 항목 중 하나라도 비어 있는 칸(번호 제외). 기출 항목이 없으면 `null`.
- 종목 기본 제안: 첫 기출 항목의 `suggest_categories` 첫 경로 첫 마디(있으면) — **제안일 뿐 저장하지 않는다**(사용자가 [적용]해야 반영).
- 404 = 미리보기 없음(복구 1회 시도 뒤) · 409 = 이미 커밋된 미리보기(`_ensure_not_committed`) · 422 = 값 형식.
- 복구(서버 재시작·TTL)로 다시 만든 미리보기는 **시험 정보가 비어 있다** — 회차 표에 저장된 것은 자동 재적용되고 나머지는 다시 입력(수용 — 보존 JSON·사이드카 형식 무변).

### G. 커밋 — 식별 저장 · 재출제 연결 (같은 트랜잭션)

- [새로 추가]: `_create_document`가 `title` = 규약 C의 결정 제목 · `exam_ref` 저장. **검토 단계에서 사용자가 제목을 고쳤으면(`override.title`) 그 값이 이긴다** — `exam_ref`는 제목과 독립이라 그대로 저장된다(식별을 컬럼에 둔 이유).
- [병합]: `_merge_document`에 1줄 — 대상 `exam_ref`가 NULL이고 항목 식별이 확정이면 채운다. **대상 제목·본문은 건드리지 않는다**(현행 계약).
- 결정 `approve_reissue: int[]`(순수 가산 · 기본 `[]`) — [새로 추가]일 때만 유효. 각 id에 대해 `document_relations(from = 새 문서, to = 기존 문서, relation = 'reissue_of', created_by = 'import')` 생성(이미 있으면 무시 · 없는 문서 id는 조용히 무시 — `_create_relation` 전례). 방향은 "나중에 들어온 문서 → 먼저 있던 문서"이고 **의미는 대칭**(같은 문제의 다른 회차) — 조회는 양방향(`_relations_for_document`가 이미 양방향).
- `CommitResult.reissue_linked: int = 0`(순수 가산).
- `reissue_of`는 **수동 생성 불가**(`RELATION_TYPES` 무변 — `derived_from` 전례) · 삭제는 기존 관계 삭제 경로 그대로.

### H. 변환 프롬프트 `prompts/convert.md` 개정 (결정 ⓓ)

- §2 필드 표: `title` 행 = "기출은 `"2023-2회 17번"`처럼 **회차·번호만(주제를 넣지 않는다 — 앱이 제목을 다시 만든다)** · 확인 문제는 임시 제목" / 신규 행 `exam`(기출 권장 — 규약 C 키 · **원본에 적힌 것만 · 모르는 칸은 생략 · 추측 금지**) · `topic`(확인 문제 권장 — 다루는 개념 한 마디 · 30자 이하) · `ask`(확인 문제 권장 — 무엇을 묻는지 · 30자 이하 · **정답·보기 문구 금지**).
- 예시 2곳(`:191`·`:199` 부근)과 자가 점검 목록(`:172~`)에 반영 · `source_detail` 행은 무변(원본 대조용 위치 — 식별과 별개로 계속 남긴다).
- `convert.md`는 자기 개선 루프(F46 · `improve_service.py:52`)의 승인 반영 대상이기도 하다 — 이 개정은 stage 편성에 따른 **수동 개정**(과거 §2-3·§2-4 전례)이며 사례집 `convert.cases.md`는 건드리지 않는다.

### I. 재생성 [교체]는 제목을 바꾸지 않는다 (결정 ⓘ)

- `apply_regenerate_job`(`convert_service.py:2904~2905`): **문서 타입이 `question`·`past_question`이면 초안 제목을 적용하지 않는다**(본문·보기·정답·해설·난이도·태그 교체는 현행 그대로). 그 밖 타입은 현행 유지.
- 초안 화면(`RegenerateJobPanel`)에 제목이 표시되고 있으면 문제 타입에서는 "제목은 바뀌지 않습니다" 1줄(표시가 없으면 화면 무변 — 착수 시 실측).

### J. AI 응용 생성 — `topic` 가산 + 제목 조립 (결정 ⓓ)

- 생성 프롬프트(두 모드 공통)에 출력 키 `topic` 1개 추가 지시: "이 문항이 다루는 개념을 한 마디로(30자 이하) — **정답·보기 문구를 넣지 않는다**".
- `validate_items`: 통과 항목 dict에 `"topic": clean_label(raw.get("topic"))`(문자열이 아니거나 비면 `None` — **문항은 그대로 통과** · `tags` 전례 `:402~405`).
- `_save_generated`(`:503`): `title = build_applied_title(subject, topic) or _derive_title(content, idx)`.
- **과목 산출(서버 · LLM 0)**: ① 그 문항 `basis` 문서들의 `exam_ref`에서 `subject_for`로 얻은 과목이 **하나로 모이면** 그 과목 ② 아니면 `None`(제목 = `{주제}`만). `basis` 문서에 식별이 없으면(개념 문서 등) 과목 없음.
- 마커·`source_detail`("AI 응용 생성 날짜" — "N번" 금지 규약)·격리 분류·`derived_from` 관계는 **무변**.

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ 과목 = 생성 범위 분류 이름 | 항상 값이 있음 | 범위가 "품질경영기사 > 필기"처럼 과목보다 넓으면 `[필기] …`가 된다 — 틀린 과목보다 생략이 낫다(이견 시 ①이 비면 ⓑ로 폴백하도록 변경 가능) |
| ⓒ LLM이 과목도 출력 | 유연 | 과목 이름이 문항마다 흔들림 — 표가 단일 출처 |

### K. 기존 기출 일괄 정리 — 식별 백필 + 제목 재조립 (결정 ⓕ · LLM 0)

- **대상 = 활성 `past_question` 중 `exam_ref IS NULL`**(비활성·다른 타입 제외 — AI 생성 문항은 `question` 타입이라 자동으로 빠진다).
- `POST /api/documents/title-cleanup/preview` — 요청 `{groups?: [{key, cert?, year?, round?, kind?}], subjects?: {cert: {"필기": [...], "실기": [...]}}, exclude_ids?: int[]}` → 변경 0(순수 조회):
  - 서버가 대상마다 `infer_exam(title, source_detail)` → **묶음(group)** = 추정된 `(연도-회차)` 또는 `(날짜)` 또는 `"unknown"`(연도·회차를 못 얻음). `key` 예 `"2020-4"` · `"2022-04-24"` · `"unknown"`.
  - 묶음별 빈 칸은 요청 `groups`의 값 → 없으면 설정 표(날짜 → 회차) 순으로 채운다. 종목 제안 = 그 묶음 문서들이 연결된 분류의 최상위 이름 중 최다(제안일 뿐).
  - 응답 `{groups: [{key, count, year, round, date, kind, cert, cert_suggestion, needs: [...]}], subject_proposal: {cert: {"필기": [{from, to, name, support}]}}, items: [{id, doc_no, old_title, new_title, exam_ref, group, reason}], conflicts: [{exam_ref, document_ids}], summary: {target, ready, unresolved, conflict}}`.
  - `subject_proposal` = 기존 제목 끝의 `[과목]` 표기와 번호에서 **연속 구간을 모아 만든 제안**(`support` = 근거 문서 수). 요청 `subjects`가 있으면 그것으로 조립하고, 없으면 설정 표 → 그것도 없으면 제안값으로 미리 조립해 보여 준다.
  - `reason` ∈ `ok` · `no_number` · `needs_input`(묶음 빈 칸) · `unchanged`(이미 같은 제목) · `excluded`. `new_title`·`exam_ref`는 `ok`·`unchanged`에만.
  - `conflicts` = 적용하면 같은 `exam_ref`가 되는 문서 2건 이상(이미 DB에 같은 시험이 두 경로로 들어온 경우) — **표시만**. 정리(병합·삭제)는 사용자가 탐색에서 한다(자동 삭제 0 — 불변 규칙 3).
- `POST /api/documents/title-cleanup/apply` — 같은 요청 + `expected_ready: int` → 서버가 **다시 계산**해 `ready` 수가 다르면 409(`detail.reason: "stale_preview"`) · 같으면 **한 트랜잭션**으로 `ok` 항목의 `exam_ref`·`title` 갱신 + 요청의 `groups`(날짜 → 회차)·`subjects`를 `exam.profiles`에 병합 저장 → `{updated, unchanged, skipped, changes: [{id, doc_no, old_title, new_title, exam_ref}]}`.
  - `needs_input`·`no_number` 항목은 건너뛴다(부분 적용 허용 — 남은 것은 다음에 다시).
  - `unchanged`(제목은 이미 같고 식별만 비어 있음)는 `exam_ref`만 채운다.
  - 본문·보기·정답·해설·태그·분류·블록 **무접촉** · FTS는 기존 `au` 트리거가 제목을 갱신 · `demote_blocks` 호출 0.
- **되돌리기 수단**: 제목 이력 테이블은 없다(R4). 대신 ⓐ 적용 전 화면이 백업을 권한다(체크박스 기본 켜짐 → 기존 백업 API를 먼저 호출 · 실패하면 적용하지 않고 알림) ⓑ 적용 응답의 `changes`를 화면이 JSON 파일로 내려받게 한다 ⓒ 항목별 제외(`exclude_ids`).
- 라우트는 `/{document_id}` 계열보다 **앞에 선언**(`/bulk` 전례).
- 같은 화면에서 과목 표를 고칠 수 있다(행 = 시작 번호·끝 번호·과목 이름 · 구분 탭 필기/실기) — 설정 키 직접 편집의 유일한 화면.

| 대안 | 내용 | 기각 사유 |
|---|---|---|
| ⓑ 마이그레이션에서 자동 백필 | 사용자 조작 0 | 종목·회차·구분은 사용자만 안다 · 미리보기 없는 제목 214건 교체는 되돌리기 비쌈 |
| ⓒ 제목만 바꾸고 식별은 안 채움 | 단순 | 1단계 판정이 기존 DB를 상대로 0건 일치(슬라이스의 목적 상실) |

### L. 화면

**반입 미리보기 ②(`PreviewStep.tsx`)**
- **시험 정보 패널**(기출 항목이 있고 `exam_context.needs`가 비어 있지 않을 때만 · 요약 줄 아래): 안내 1줄("기출 N건의 시험 정보가 비어 있습니다 — 채우면 제목을 규칙대로 만들고 같은 시험 중복을 잡습니다") + 필요한 칸만 입력(종목 · 연도 · 회차 · 필기/실기) + 날짜가 하나면 "2022-04-24 = □회" 형태 + [적용]. 적용 뒤 목록이 새 응답으로 교체(진행 중 결정은 `index` 기준으로 유지 · 상태가 바뀐 항목만 기본 결정 재계산).
- **상태 배지 옆 단계 표기**: 1 = "같은 시험 문항" · 2 = "본문 일치" · 3 = "유사 문항"(상태는 정상 — 보조 배지) · 재출제 = "재출제". 색 = 기존 토큰(`bg-warning`·`text-warning`·`text-muted`·`bg-accent-soft`)만.
- **후보 비교**: 현행 "기존 문서" 칸에 `dup_candidates` 최대 3건(문서 번호·제목·유사도 % — 일치는 "일치"). 재출제 후보에는 체크박스 "재출제로 연결"(지문 일치 = 기본 체크 · 유사 = 기본 해제) → `approve_reissue`.
- **제목 변경 병기**: `title_original`이 있으면 제목 아래 작은 글씨 "원래 제목: …". [편집]으로 제목을 고치면 종전대로 `override.title`.
- **경고 배지 5종**(표시만 · 기본 결정 불변): 시험 정보 없음 · 시험 정보 형식 오류 · 식별·본문 불일치 · 제목 규칙 밖 · 제목이 지문 그대로.
- 요약 줄: 기존 "중복 의심 N" 유지 + "유사 N · 재출제 N"(0이면 숨김).

**설정(`/settings` — 반입·백업이 속한 그룹 · 착수 시 그룹 배열 실측)** — "기출 제목 정리" 구역
- [정리 대상 확인] → 묶음 표(묶음 · 문서 수 · 종목 · 연도 · 회차 · 구분 — 빈 칸 입력) + 과목 표 편집(제안값 채워짐) + [미리보기 갱신].
- 전/후 표(문서 번호 · 지금 제목 → 바뀔 제목 · 사유 · 제외 체크) — 20건 초과는 접고 [전체 보기].
- 식별 겹침(`conflicts`)이 있으면 경고 상자(문서 번호 링크).
- [적용] = 확인 모달("N건의 제목과 시험 정보를 바꿉니다 — 본문·정답은 그대로입니다" + "적용 전에 백업 만들기" 체크 기본 켜짐) → 결과 요약 + [변경 내역 내려받기].
- 대상 0건이면 "정리할 기출이 없습니다" 1줄.

**그 밖**
- 문서 상세: 메타 영역에 `exam_ref`가 있으면 "시험: 품질경영기사 2022-2회 필기 88번" 1줄(읽기 전용).
- 관계 라벨: `DocumentDetail.tsx` `RELATION_LABEL`에 `reissue_of: '재출제'`(타입 `RelationType`은 수동 생성용이라 무변 — 표시 맵만) · **`QuizRun`의 "관련 개념" 목록에서는 `reissue_of`를 뺀다**(개념 바로가기 자리 — 같은 문제의 다른 회차는 문서 상세에서만).
- 390px: 시험 정보 패널·묶음 표는 세로 쌓기 · 전/후 표는 2줄 카드 · 가로 스크롤 0.

### M. 모델 운용 · 검증 방식

- 백엔드: `doc_identity.py`·`import_service.py` 개편(B-2~B-5)은 **opus 승격**(CLAUDE.md 모델 정책 — `import_service`) · 나머지 = `backend-dev` sonnet. 프론트 = `frontend-dev` sonnet. 검토 = `stage-reviewer`(Opus 고정).
- **에이전트 LLM 실호출 0** — 변환·응용 생성 프롬프트 변경의 검증은 프롬프트 조립 단위 테스트 + 손으로 만든 JSON으로. 실제 LLM이 `exam`·`topic`을 규칙대로 내는지는 **사용자 실사용(DoD 8)이 발행 게이트**.
- `doc_identity`는 순수 함수 — **pytest 권고 범위를 이 모듈 전 함수로 둔다**(불변 규칙 7의 필수는 sm2뿐 · 여기는 판정 정확도가 기능의 전부라 지시서가 요구).
- **사용자 `study.db` 무접촉** — 검증은 사본 DB(임시 포트·종료·리스너 부재 확인). 실제 DB의 일괄 정리 적용은 사용자 몫(DoD 7).

## 3. 체크리스트

**B. 백엔드 (`backend/`)**
- [x] B-1 (규약 A) `models.py` `Document`에 `exam_ref: Mapped[str | None] = mapped_column(Text, index=True)`(`source_detail` 줄 아래 · 주석 = "시험 식별(stage-63 — FB-47 · R51). `종목|연도-회차|구분|번호` · past_question만 · NULL = 없음 · PATCH 미노출") + `alembic/versions/<rev>_s63_exam_ref.py`(up = `add_column` + `create_index('ix_documents_exam_ref', …)` · down = `drop_index` → 네이티브 `op.drop_column` · `down_revision` = `alembic heads` 실측값(편성 실측 `e8b3c5d1f402`)). 모델 `index=True`가 만드는 인덱스 이름이 마이그레이션과 같은지 확인. 빈 DB `upgrade head → downgrade -1 → upgrade head` 왕복 + **왕복 뒤 documents FTS 트리거 3개 존재 확인**.
- [x] B-2 (규약 B·E) `services/doc_identity.py` 신설 — §2 B 표의 함수 전부 + 상수 `SIMILAR_THRESHOLD = 0.6` · `MISMATCH_THRESHOLD = 0.1` · `MIN_FINGERPRINT_CHARS = 15` · `LABEL_MAX = 30`. import는 표준 라이브러리만(모델·세션 import 0).
- [x] B-3 (규약 D) `services/settings_service.py` — `DEFAULTS["exam.profiles"] = {}` + 검증기 `_validate_exam_profiles` → `_KEY_VALIDATORS` 등록 + 조회·병합 헬퍼 2개(`get_exam_profiles(db)` · `merge_exam_profiles(db, patch)` — **커밋하지 않는 변형**을 둬 호출자 트랜잭션에 합류할 수 있게: `applied_exam_service._set_root_pointer :468~474` 전례).
- [x] B-4 (규약 C·E·F) `services/import_service.py` 미리보기 — ⓐ `_validate_item`: `exam`·`topic`·`ask` 관대 파싱(형식 위반 = 그 칸 버림 + `_identity_warnings`에 `exam_malformed` · errors에 담지 않는다) → 정규화 dict에 `exam`·`topic`·`ask` ⓑ 식별 해석·제목 결정 함수 `_resolve_identity(norm, context, profiles) -> dict`(규약 C 순서 그대로) ⓒ `_existing_hash_map`을 `_existing_index(db)`로 교체 — 활성 문서의 `{exam_ref → 문서}` · `{fingerprint → 문서들}` · 문제 타입의 5-gram 집합 목록 · 레거시 해시 맵을 **1회 계산** ⓓ `create_preview`의 중복 판정부(`:657~660`·`:689`)를 규약 E 표로 교체 + 항목·요약·봉투 가산 필드 채움 + 캐시 항목에 `exam_ref`·`dup_candidates` 저장 ⓔ `apply_exam_context(db, preview_id, ctx) -> PreviewResponse`(규약 F — 캐시의 정규화 dict에서 다시 계산 · 원문 대조 경고 유지 · 회차 저장) ⓕ `merge_previews :917~`가 가산 필드를 잃지 않는지 확인(재판정 경로면 그대로 통과).
- [x] B-5 (규약 G) `services/import_service.py` 커밋 — `_create_document`에 `exam_ref` · `_merge_document`에 NULL 채움 1줄 · `_create_reissue_relation(db, new_id, existing_id) -> bool` · `commit_import` 루프에서 `decision.approve_reissue` 처리([새로 추가]일 때만) · `CommitResult.reissue_linked`. 전부 기존 트랜잭션 안.
- [x] B-6 (규약 C·F·G) `schemas/import_schema.py` 순수 가산 — `PreviewItem`: `exam_ref: Optional[str] = None` · `exam_inferred: bool = False` · `title_original: Optional[str] = None` · `dup_stage: Optional[int] = None` · `dup_candidates: List[DupCandidate] = []` / `PreviewSummary`: `similar: int = 0` · `reissue: int = 0` · `exam_unidentified: int = 0` / `PreviewResponse`: `exam_context: Optional[ExamContext] = None` / `ImportDecision`: `approve_reissue: List[int] = []` / `CommitResult`: `reissue_linked: int = 0` / 신규 `DupCandidate` · `ExamContext` · `ExamContextRequest`. + `routers/imports.py`에 `POST /preview/{preview_id}/exam-context`.
- [x] B-7 (규약 H) `prompts/convert.md` 개정 — §2 필드 표 `title` 행 + `exam`·`topic`·`ask` 행 · 예시 2곳 · 자가 점검 목록. `convert.cases.md` 무접촉. 변환 프롬프트를 조립하는 테스트가 문구를 단언하고 있으면 함께 갱신.
- [x] B-8 (규약 I) `services/convert_service.py` `apply_regenerate_job :2904~2905` — 문서 타입이 문제 타입이면 제목 미적용.
- [x] B-9 (규약 J) `services/applied_exam_service.py` — 생성 프롬프트 조립부(두 모드)에 `topic` 지시 1줄 · `validate_items` 통과 dict에 `topic` · `_save_generated`에서 과목 산출(`basis` 문서 `exam_ref` → `subject_for`) + `build_applied_title(…) or _derive_title(…)`. `_basis_docs`에 `exam_ref`가 실려 오지 않으면 그 dict에 1키 추가.
- [x] B-10 (규약 K) `services/title_cleanup_service.py` 신설 — `preview(db, req)` · `apply(db, req)`(한 트랜잭션 · `stale_preview` 409) + `schemas/title_cleanup.py` + `routers/documents.py`에 `POST /title-cleanup/preview` · `POST /title-cleanup/apply`(`/{document_id}` 앞 선언).
- [x] B-11 (규약 A) `schemas/document.py` `DocumentDetail`에 `exam_ref: Optional[str] = None` + `document_service` 상세 직렬화 1줄. **`DocumentCreate`·`DocumentUpdate`·`schemas/quiz.py`·`schemas/embed.py`·`schemas/search.py` diff 0.**
- [x] B-12 테스트(LLM 0) — `tests/test_doc_identity.py`(순수): ⓐ `format`/`parse` 왕복 · 위반 형식 거부 ⓑ `build_past_title` 과목 유·무 · **출력에 주제·종목 없음** ⓒ `build_check_title`·`build_applied_title` 폴백 `None` ⓓ `infer_exam` 패턴 3종 + "기출문제 38번"(번호만) + 무관 문자열 ⓔ `normalize_text` — NFKC(`₂₇`=`27`) · 공백 · 이미지 토큰 ⓕ `fingerprint` — 보기가 다르면 다름 · 15자 미만 = `None` · 이미지뿐인 보기 ⓖ `jaccard` 경계(동일 1.0 · 무관 ≈ 0 · 0.6 전후 표본 쌍) ⓗ `subject_for` 구간 경계·표 없음. / `tests/test_import_dedupe.py`: ⓘ 같은 `exam_ref` = 1단계(제목·본문이 달라도) ⓙ 1단계 + 본문 전혀 다름 = `exam_ref_mismatch` ⓚ 식별 없음 + 지문 일치 = 2단계 ⓛ 양쪽 식별이 다르고 지문 일치 = `status ok` + `reissue`(`exact`) ⓜ 유사 0.6 이상 = 3단계 표시만(`status ok`) ⓝ **제목만 같고 본문이 다르면 중복 아님** · **제목이 달라도 본문이 같으면 2단계**(제목 제외의 증명) ⓞ 본문 없는 플래시카드 = 레거시 해시 폴백 ⓟ `exam` 형식 위반 = 항목 정상 + `exam_malformed` ⓠ `exam-context` 적용 → 식별 확정·제목 교체·`title_original`·1단계 재판정 · 회차 저장 · 날짜 여럿이면 미저장 ⓡ 커밋: `exam_ref` 저장 · `override.title`이 이김 · [병합]이 NULL만 채움 · `approve_reissue` → 관계 1행(중복 호출 무해) · [건너뛰기]는 관계 0 ⓢ 기존 반입 테스트 무회귀(가산 필드 기본값). / `tests/test_title_cleanup.py`: ⓣ 미리보기 변경 0 · 묶음·`needs`·`conflicts`·`subject_proposal` ⓤ 적용 = 제목·`exam_ref`만 변경(본문·정답·해설·블록 3컬럼·태그 무변 단언) · 설정 표 병합 · `stale_preview` 409 · `exclude_ids` · 비활성·다른 타입 무접촉 ⓥ 적용 뒤 FTS가 새 제목으로 검색됨. / 기존 파일 보강: ⓦ 재생성 [교체] 뒤 문제 타입 제목 불변(`test_answer_key_explain.py` 또는 재생성 테스트 파일) ⓧ 응용 생성 — `topic` 있음 = `[과목] 주제` · `topic` 없음 = 종전 폴백 · `basis` 과목이 갈리면 `[과목]` 생략(`test_applied_exam.py`) ⓨ `exam.profiles` 검증기 422 표본 ⓩ **유출 단언**: 퀴즈 세션 문항·`resolve-embeds`·검색·목록 응답에 `exam_ref` 키 없음.

**F. 프론트 (`frontend/src/`)**
- [x] F-1 `api/types.ts` — 반입 미리보기·커밋 타입 가산(B-6 대응) · `DocumentDetail.exam_ref` · 일괄 정리 타입 · 새 경고 값 5종. `api/` 훅: `useApplyExamContext()` · `useTitleCleanupPreview()` · `useTitleCleanupApply()`(적용 성공 시 문서 목록·상세·검색 쿼리 무효화).
- [x] F-2 (규약 L) `pages/import/PreviewStep.tsx` — 시험 정보 패널 · 단계 보조 배지 · 후보 최대 3건 · 재출제 체크 · `title_original` 병기 · 경고 배지 5종 · 요약 가산. `importShared.ts` — 항목 상태에 `approveReissue: number[]`(초기값 = `exact` 재출제 후보 id) · **새 경고 5종이 기본 제외 목록(`hasExclusionWarning`)에 들어가지 않음** 확인. `ImportPage.tsx:412` 부근 — 결정 조립에 `approve_reissue`([새로 추가]일 때만).
- [x] F-3 (규약 L) 결과 요약(③) — `reissue_linked > 0`이면 "재출제 연결 N" 1구.
- [x] F-4 (규약 K·L) 설정 "기출 제목 정리" 구역 — `components/settings/TitleCleanupSection.tsx`(신설 · 이름은 기존 설정 구역 파일 관례에 맞춤): 묶음 표 · 과목 표 편집 · 전/후 표 · 겹침 경고 · 확인 모달(백업 체크 → 기존 백업 훅 호출 → 적용) · 결과 + [변경 내역 내려받기](Blob JSON · 서버 요청 0). 공용 부품(`components/ui/` Button·Input·Card·Badge)·`Modal`·`useOverlay` 사용 · 색 = 토큰만.
- [x] F-5 (규약 L) 문서 상세 메타 1줄(`exam_ref` → 사람 말 변환은 프론트 유틸 `utils/examRef.ts` 1개 — `|` 분해) · `DocumentDetail.tsx` `RELATION_LABEL`에 `reissue_of` · `QuizRun.tsx` "관련 개념"에서 `reissue_of` 제외(필터 1줄 — `utils/relations.ts`에 `pickConceptRelations` 추가 또는 호출부 필터).
- [x] F-6 (규약 I) `RegenerateJobPanel` 초안에 제목이 표시되면 문제 타입에서 "제목은 바뀌지 않습니다" 1줄(표시가 없으면 무변 — §7에 실측 기록).
- [x] F-7 `tsc` 0 · `npm run build` 성공(엔트리 청크 Δ 기록 — R37) · dist 커밋 관례.

**V. 검증**
- [x] V-1 자동 — `scripts/run-tests.ps1 -Full` 전체 통과(직전 805 + 신규) · `scripts/invariant-scan.ps1` PASS(기준선 갱신 0 — 갱신이 필요하면 사유 기록) · 빌드 성공 · Alembic 왕복(B-1) · **3단계 비교 소요 계측**(사본 DB · 100항목 미리보기 1회 · 초 단위 §7 기록).
- [x] V-2 API 스모크(TestClient 또는 임시 포트 8765 · **사본 DB** · 종료 + 리스너 부재 확인) — ⓐ 식별 있는 JSON 반입 → 제목 조립·`exam_ref` 저장 ⓑ 같은 JSON 재반입 = 전건 1단계 ⓒ 제목만 바꾼 같은 본문 = 2단계 ⓓ 날짜형 제목 JSON(식별 객체 없음) → `needs`에 종목·회차 → `exam-context` 적용 → 조립·1단계 ⓔ 다른 회차 + 같은 본문 = 재출제 후보 → 커밋 → 관계 1행 ⓕ 일괄 정리 미리보기 → 적용 → 재미리보기 대상 감소 · `stale_preview` 409 ⓖ `PUT /api/settings` `exam.profiles` 형식 위반 422.
- [x] V-3 브라우저 실측(사용자가 띄운 서버가 아니라 **사본 DB 임시 서버** — 실제 DB의 제목을 바꾸지 않는다) — ⓐ 미리보기: 시험 정보 패널 입력 → 목록 갱신 · 단계 배지 3종 · 후보 비교 · 재출제 체크 · 원래 제목 병기 ⓑ 커밋 결과 요약 ⓒ 설정 "기출 제목 정리": 묶음 입력 → 전/후 표 → 적용(백업 체크) → 결과·내려받기 ⓓ 문서 상세 시험 1줄 · 관계 "재출제" ⓔ 퀴즈 풀이 화면 제목이 `2022-2회 필기 88번 [과목]` 형태(주제 없음) · "관련 개념"에 재출제 없음 ⓕ 모바일 390 가로 넘침 0 · 3테마 중 다크 1회 ⓖ 콘솔 오류 0.

**D. 문서**
- [x] D-1 설계 api §4.36 `[S63]`·§4.3·§4.21·§4.10 포인터 + screens §5.9·§5.11 `[S63]`의 "편성 · 착수 전" → "구현 실측 확정" 표기 + 편차 기록 · §4.3 응답 예시의 제목(`"2023-2회 17번: 정규화"`)을 새 형식으로 정정 · 설계 머리 판번 +1.
- [x] D-2 `docs/manual/user-manual.html` — 반입(미리보기 단계 표기·시험 정보 입력·재출제) · 설정(기출 제목 정리) · 제목 규칙 3형식 안내.
- [x] D-3 §6 완료 절차 전건.

## 4. 이 단계에서 하지 않는 것

- **FB-48(PDF 변환본 지문 재서술)** — 재현 확인이 먼저다(동승 금지). 기존 문서의 **본문**은 어떤 경로로도 바꾸지 않는다.
- **기존 AI 생성 문항(10건)·기존 확인 문제의 제목 재부여** — 주제를 LLM이 뽑아야 한다(잡 kind·프롬프트·표본 게이트) → **FB-47 잔여**. 이 stage 이후 **새로 생성·반입되는 것만** 새 형식.
- **실기 기출의 판정 기준 조정** — 표본 미실측. 실기도 같은 3단계를 타지만 기준값(0.6·0.1·15자)은 필기 표본에서 온 것(R51 ③) → FB-47 잔여.
- **식별(`exam_ref`) 정정 UI · `PATCH` 노출** — 잘못 저장된 식별을 고치는 화면 없음(실수요 시 — FB-47 잔여).
- **개념·플래시카드 제목 규칙**(DB 0건) · **수동 작성 문서(`POST /api/documents`)의 제목 검사** — 사용자가 직접 쓴 제목은 건드리지 않는다.
- **같은 미리보기 안 항목끼리의 중복 판정** · **기존 DB 안의 중복 자동 병합·삭제**(겹침은 표시만 — 불변 규칙 3).
- **중복 판정 결과에 따른 자동 건너뛰기 강제**(1단계도 기본값일 뿐 — 사용자가 바꿀 수 있다) · **유사 문항의 기본 제외**.
- 제목 이력 테이블 · 되돌리기 엔드포인트(R4 유지 — 백업 + 변경 내역 파일이 수단).
- `source_detail` 형식 정리·재작성(원본 대조용 위치 — 무변) · 답지 매칭 키(F44) 변경.
- 원문 대조 게이트(§4.17 ⑥)·`answer_source`·`fabrication_suspect` 계약 변경 · 변환 사례집(`convert.cases.md`) 수정.
- 새 `status` 값 · `format_version` 2 · 반입 JSON 필수 필드 추가(기존 파일은 전부 그대로 통과).
- `quiz/session`·임베드·검색·목록 응답에 `exam_ref` 가산(불변 규칙 1과는 무관하나 필요 0).
- 잡 kind 추가 · LLM 호출 경로 추가 · 신규 의존(유사도 라이브러리 포함 — 표준 라이브러리로 충분).
- FB-34(`adopt` 퇴역) 동승 — 조건(1 릴리스 경과 + 전 기기 접속)이 미확인.
- `pickManualRelations`의 `derived_from` 표시 정리(§1 불일치 ③ — 기존 동작).
- 서버 구동(uvicorn·vite 직접 기동) — 부득이한 자체 검증만 임시 포트(8000 금지) 짧게 + 종료·리스너 부재 확인. 프로세스 일괄 종료 명령(`taskkill /IM` 류) 금지.

## 5. DoD

**실행 검증(에이전트)**
1. Alembic 왕복 성공 + 왕복 뒤 FTS 트리거 3개 존재 · `documents.exam_ref` + `ix_documents_exam_ref` 실재.
2. `test_doc_identity.py`·`test_import_dedupe.py`·`test_title_cleanup.py` 전건 통과 + 전체 테스트 무회귀 + invariant PASS + `tsc` 0 + 빌드 성공.
3. **제목 제외 증명**: 제목만 같고 본문이 다른 항목 = 중복 아님 · 제목이 달라도 본문이 같은 항목 = 2단계 · 식별이 같은 항목 = 1단계(V-2 ⓑⓒ + 테스트 ⓝ).
4. **기출 제목에 주제 0**: `build_past_title` 출력이 `^\d{4}-\d+회 (필기|실기) \d+번( \[.+\])?$`에 전건 일치(테스트) + 풀이 화면 실측(V-3 ⓔ).
5. 기존 반입 JSON(식별·주제 필드 없음)이 오류 없이 미리보기·커밋된다(가산 필드 기본값 · 무회귀).
6. 일괄 정리 적용이 제목·`exam_ref` 외 컬럼을 바꾸지 않는다(단언 테스트) · 미리보기는 변경 0.

**사용자 확인(발행 게이트)**
7. **실제 DB 일괄 정리** — 설정 › 기출 제목 정리에서 묶음별 종목·회차·구분과 과목 표를 확인·입력 → 전/후 표가 맞는지 → (백업 체크 켠 채) 적용 → 탐색·풀이 화면에서 제목이 한 형식인지 · 틀린 제목 0 회신. **과목 표 제안값이 실제 과목과 다르면 그 자리에서 고친다**(값은 사용자 확인분만 저장된다).
8. **실제 반입 1회차** — 이미 있는 회차를 다른 경로(웹 ↔ PDF)로 다시 받아 전건 "같은 시험 문항"으로 잡히는지 · 없는 회차는 새 문항으로 들어오고 제목이 규칙대로인지 · 재출제 표시가 맞는지 + AI 응용 생성 1회에서 제목이 `[과목] 주제` 꼴이고 **주제가 정답을 흘리지 않는지** · 변환(LLM)이 `exam`·`topic`을 채우는지. 이견(유사 기준 0.6 · 재출제 기본 체크 · 응용 과목 산출 · 재생성 제목 유지 범위)은 §2의 해당 규약만 교체.
9. 폰 실기기 — 미리보기 시험 정보 입력·후보 비교가 한 손으로 되는지 · 가로 넘침 0.

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.07.1 (발행 대기)** · 핵심 · 번호는 완료 순서로 확정(선점 없음) · 미발행 57·58·59·60·61·62와의 발행 단위는 발행 시점 판정(이 절 ①). 발행은 사용자 회신(DoD 7~9) 뒤 별도 PR에서 `VERSION` + tag.
2. `docs/01-plan/stage-index.md` 63행 상태·완료일·산출 버전 갱신.
3. `docs/01-plan/backlog.md` — **FB-47 행은 종결하지 않는다**: 요지를 잔여(§4의 FB-47 잔여 3건 + 구현 중 발견분)만 남긴 새 문장으로 바꾸고 상태 `미편성` 복귀(FB-46 전례) · 기준일 문단에 완료 1구 · §3 R51 상태 `감시(구현 완료)`.
4. 출처 추기 — 별지 §13 FB-47 행 배정 셀 끝에 `← 완료(날짜): stage-63(슬라이스 — 잔여 = …)` · 마스터 §14 M43 ✅ + 완료 요약 · §5 F66 "구현 완료" 1구 · §15 R51 `← 실측` · 마스터 머리 Draft 판번 +1.
5. 설계 D-1(실측 확정 표기 · 판번 +1) · 매뉴얼 D-2(**필요** — 반입·설정 화면이 바뀐다).
6. `CLAUDE.md`는 발행 때 버전 줄 1곳만(완료 시점에는 "발행 대기" 목록에 v2.07.1 1구).
7. 이 문서 체크박스 `[x]` + §7 기록 + 머리 "상태" 줄 갱신.

## 7. 완료 기록

> 2026-12-06 구현·검토 완료 — **발행 대기**(DoD 7·8·9 사용자 회신) · V-3 브라우저 실측 완료(Playwright — §7.6). 이 절이 경위·편차·잔여의 정본이다(§1~§6 원문은 고치지 않는다 — 어긋나는 곳은 §7.7 편차).

### 7.1 구현 분담·커밋

- 백엔드 코어 B-1~B-6·B-11(`doc_identity.py` · `import_service.py` 개편 — **opus 승격** · 규약 M) · 주변부 B-7~B-10(sonnet) · 프론트 F-1~F-7(sonnet) · 검토 = `stage-reviewer`(Opus).
- 커밋: `fed8094`(B-1~6·11 · F-1~7) · `96236f1`(B-7~10·12 + 과목 표 종목 키 수정) · 검토·브라우저 실측 반영 `84a1b13` · 문서 `a28d561` · **PR #128**(머지 대기).
- 신설 파일: `backend/services/doc_identity.py` · `backend/services/title_cleanup_service.py` · `backend/schemas/title_cleanup.py` · `backend/alembic/versions/f3a7c9e2b815_s63_exam_ref.py` · `frontend/src/components/settings/TitleCleanupSection.tsx` · `frontend/src/utils/examRef.ts` · 테스트 3파일(§7.3).

### 7.2 스키마(B-1 · DoD 1)

- Alembic revision **`f3a7c9e2b815`**(`down_revision = e8b3c5d1f402`) — up = `add_column` + `create_index('ix_documents_exam_ref')` · down = `drop_index` → 네이티브 `drop_column`.
- 빈 DB `upgrade head → downgrade -1 → upgrade head` **왕복 성공** · 왕복 각 단계에서 documents FTS 트리거 3개(`documents_fts_ai`·`documents_fts_ad`·`documents_fts_au`) 존재 확인 · 모델 `index=True`가 만드는 인덱스 이름 = 마이그레이션 이름(`ix_documents_exam_ref`).
- 마스터 §6.2는 편성 때 등재된 내용 그대로(구현 확정 표기만 추기).

### 7.3 자동 검증(V-1 · DoD 2·3·4·5·6)

- 전체 테스트 **805 → 913 passed**(+108): `test_doc_identity.py` 45 · `test_import_dedupe.py` 53 · `test_title_cleanup.py` 7 · 기존 파일 보강(ⓦ 재생성 [교체] 뒤 문제 타입 제목 불변 = `test_explanation_extra.py` · ⓧ 응용 생성 `topic` = `test_applied_exam.py`) + **검토 뒤 공백 보강 +2 → 최종 915 passed**(DoD 4 정규식 단언 · 적용 무변 스냅샷에 태그·분류 · 검색 실제 응답 본문의 `exam_ref` 부재).
- 기존 테스트 조정 3파일 — `test_convert_trust_gate.py`·`test_import_categories_lenient.py` 픽스처에 `exam` 추가 · `test_preview_merge.py` 단언 1곳이 `exam_unidentified` 경고를 무시하도록 — 검토 판정 "**무회귀 약화 아님**"(새 경고가 얹힌 것일 뿐 기존 단언의 뜻은 그대로).
- `scripts/invariant-scan.ps1` **PASS**(기준선 갱신 0) · `tsc` 0 · `npm run build` 성공 — 엔트리 청크 1,545.96 → **1,565.73 kB**(Δ +19.8 kB · +1.3% · gzip 449.30 → 454.72 kB · 신규 의존 0 · R37) · **검토·실측 반영 뒤 최종 1,567.31 kB**(gzip 455.38 kB · 누적 Δ +21.4 kB · +1.4%).
- **3단계 비교 소요 계측(R51 ④)**: 사본 DB(활성 약 233건) 100항목 미리보기 **0.03초** · 일괄 정리 미리보기(214건) **0.01초** · 합성 2,000건 상대 **0.259초**(역색인 — 5-gram을 공유하는 문서에만 자카드 계산). 보고 기준(100항목 3초) 대비 여유 — 후보 사전 필터 재론 불필요.

### 7.4 API 스모크(V-2 — 사본 DB · TestClient · 서버 기동 0)

- ⓐ 식별 있는 JSON 반입 → 제목 조립·`exam_ref` 저장 ⓑ 같은 JSON 재반입 = 전건 1단계 ⓒ 제목만 바꾼 같은 본문 = 2단계 ⓓ 날짜형 제목 JSON → `needs` → `exam-context` 적용 → 조립·1단계 ⓔ 다른 회차 + 같은 본문 = 재출제 후보 → 커밋 → 관계 1행 ⓕ 일괄 정리 미리보기 → 적용 → 재미리보기 대상 감소 · `stale_preview` 409 ⓖ `exam.profiles` 형식 위반 422 — **전 항목 PASS**.
- 추가 실측: ⓗ 기존 형식 JSON(식별·주제 필드 없음) 무회귀 ⓘ 유출 0(퀴즈 세션·`resolve-embeds`·검색·목록 응답에 `exam_ref` 키 없음) ⓙ FTS 트리거 유지 + 적용 뒤 새 제목으로 검색됨 — **PASS**.
- 메모: TestClient는 Host 가드(stage-58) 때문에 `base_url="http://localhost:8000"`이 필요하다.

### 7.5 실데이터 관찰(사본 DB — §1 불일치 ②의 실제 수 · **DoD 7에서 사용자가 확인할 값**)

- 정리 대상 = 활성 기출 **214건**(전부 식별 없음) · 활성 `question` 10건(대상 아님). 편성 §1 ②의 "224건 = 114 + 100 + 10"은 등재 시점 값 — 실제 기출 묶음은 아래 3개.

| 묶음(`key`) | 문서 수 | 서버가 못 채운 칸(`needs`) | 비고 |
|---|---|---|---|
| `2020-4` | 100 | 종목 · 구분 | |
| `2022-04-24` | 100 | 종목 · 회차 | 구분 = 필기(제목에서 추정) |
| `2023-1` | 14 | 종목 · 구분 | |

- `unknown` 0 · `no_number` 0 · `conflicts` 0 · 종목 제안 = `품질경영기사`.
- 과목 제안(필기 · 각 `support` 20): 1~20 실험계획법 · 21~40 통계적품질관리 · 41~60 생산시스템 · 61~80 신뢰성관리 · 81~100 품질경영. **`[과목]` 표기는 `2022-04-24` 묶음 제목에만 있어 거기서 모은 값**이고 다른 두 묶음에도 같은 구간이 적용된다 — 실제 과목과 맞는지는 **사용자가 DoD 7에서 확인**(값은 사용자 확인분만 저장).
- 검증은 임시값으로 적용한 뒤 사본을 원상복구 — **사용자 실제 `study.db` 무접촉**.

### 7.6 브라우저 실측(V-3) — **완료**(Playwright · 사본 DB 임시 서버 8765 · 종료 + 리스너 부재 확인)

- Chrome 확장 미연결 → **Playwright MCP(자체 브라우저)** 로 대체 실측. 사용자 서버(8000)·실제 `study.db` 무접촉(사본은 읽기 전용 복제 → 실측 뒤 삭제).
- **1차(13항목)**: ⓒ 설정 › 데이터 › 기출 제목 정리 — 묶음 3개·종목 제안·과목 제안 5구간 · 첫 응답 뒤 자동 재미리보기(요청 2회) · 구분·회차 입력 → 214건 변경 가능 · 전/후 표(`2020-4회 1번: 교락법의 특징` → `2020-4회 필기 1번 [실험계획법]`) · 20건 접힘/[전체 보기] · 제외 체크([적용] 잠금 → 갱신 뒤 해제) · 과목 행 전부 삭제 = `[과목]` 없는 제목(요청 `subjects` 빈 배열) · 확인 모달·백업 체크 → 적용 214건 · [변경 내역 내려받기] · 재확인 "정리할 기출이 없습니다" ⓓ 문서 상세 제목 `2020-4회 필기 1번 [실험계획법]` + "시험: 품질경영기사 2020-4회 필기 1번" · 관계 "재출제" ⓐ 반입 미리보기 5항목 — "같은 시험 문항"(1단계 · 기본 건너뛰기) · "본문 일치"(2단계) · "재출제" + "재출제로 연결" 기본 체크 · 시험 정보 패널 입력 → 제목 교체 + "원래 제목" 병기 + 다른 항목 결정 유지 · "시험 정보 없음"·"제목 규칙 밖" 배지(표시만) ⓑ 커밋 결과 "재출제 연결 1" ⓕ 390×844 가로 넘침 0(설정·반입) · 다크 1회(배지 대비 이상 없음) ⓖ 콘솔 error 0 — **통과**.
- **실측 발견 1건(수정 · `84a1b13`)**: 정리 화면에서 종목 제안값으로 자동 재미리보기가 돌면 서버가 그 칸을 채워 돌려주고 화면은 응답 `needs`에 남은 칸만 입력칸으로 그려, **종목(및 한 번 반영한 회차·구분)을 다시 고칠 수 없었다** → 묶음별 입력칸 집합 = 받은 응답들의 `needs` 합집합으로 유지(서버 추정값 칸만 읽기 전용).
- **2차 재실측(R1~R9 — 새 사본)**: 종목·회차·구분 칸이 반영 뒤에도 입력칸 · 회차 2 → 3 → 2 재편집 반영 · 종목 이름 변경 시 과목 표가 새 이름으로 이동(요청 `subjects` 키에 `""`·옛 이름 없음) · 칸을 비우면 "입력 필요" 복귀 · 390 넘침 0 · 콘솔 error 0 · 적용 뒤 `exam.profiles` = `품질경영기사` 키 1개(`rounds` 1건 · `subjects.필기` 5구간 — 임시 이름·빈 키 저장 0) — **전 항목 통과**.
- **미확인(통과 아님)**: ⓔ 퀴즈 풀이 화면에는 현재 문서의 **제목 표시 자리가 없다**(DOC 번호·본문·보기만 — 답 공개 전·후 모두) → DoD 4의 화면 확인은 문서 상세로 갈음 · "관련 개념"에 재출제가 빠지는지는 화면으로 못 봄(코드·필터로만) · 유사 문항(3단계) 후보의 유사도 % 표시(표본 없음 — 테스트로만) · 3테마 중 다크 외 테마.
- F-6 착수 실측(코드): `RegenerateJobPanel`에 제목 비교 칸이 **있었다** → 문제 타입에서는 그 칸을 숨기고 "제목은 바뀌지 않습니다." 1줄로 대체.

### 7.7 지시서 대비 편차(검토 확정 — 설계 §4.36·§5.9·§5.11 `[S63]` 실측 확정 블록에 반영 · Design v1.86)

**지시서 문구와 다른 곳(원문 미수정)**
- **§1 불일치 ②**: 실제 수 = §7.5(기출 214 = 100 + 100 + 14 · `question` 10).
- **B-7**: `convert.md` 예시는 past_question **1곳**만 정정(+ `exam` 객체) — `topic`·`ask`를 보여 주는 question 예시는 원래 없었다(추가 0) · 자가 점검 **8-1** 추가.
- **B-9**: `topic` 지시 위치 = `applied_exam_service.py`가 아니라 **`convert_service._build_applied_exam_prompt`**(생성 프롬프트 조립부가 거기 있다) + `_normalize_applied_exam_items`가 `topic`을 통과시킨다.
- **B-12**: ⓦ는 `test_explanation_extra.py`에 뒀다(재생성 [교체] 테스트가 거기 있음) · ⓧ는 지시서대로 `test_applied_exam.py`.

**규약 B·C·E(식별·판정)**
- `infer_exam` 패턴 ⓒ에 선택 필기/실기 그룹 추가 · 패턴이 구분을 못 잡으면 문자열에 필기/실기 중 **하나만** 있을 때 채택 · 날짜형(ⓑ)은 연도를 날짜에서 얻는다.
- 지문(指紋) 15자 기준 = **지문 + 보기 합산**(`[img]` 제외).
- 재출제·3단계는 1·2단계에 걸리지 않은 항목만 판정 · 유사 후보는 재출제 후보가 없을 때만 싣는다.
- `dup_candidates` = 점수 내림차순(동점은 id) · `duplicate_of` 문서는 항상 포함.
- 레거시 해시 폴백 일치 = `exact: true, score: 1.0` · 폴백 해시의 제목 = 결정(조립) 제목.

**규약 F(exam-context)**
- `cert` 미입력이면 응답에 **제안값을 싣고** `needs`에는 `cert`를 그대로 둔다(제안/적용 구분) · `dates`·회차 기억은 **항목 자체로 회차가 정해지지 않은** 기출의 날짜만 · 기억할 종목 = 요청 종목 → 없으면 항목들의 단일 종목 · 연도 = 요청 → 없으면 날짜의 연도.
- 422 = `cert` 1~40자 · `year` 1990~2099 · `round` ≥ 1 · 종목 정규화 실패 · 응답 `run_id`는 null.

**규약 K(일괄 정리)**
- 채움 순서 = 추정 → 요청 → 설정 표(요청이 추정값을 덮지 않는다) · **종목은 요청에서만**(제안 자동 채택 0).
- `subject_proposal` 키 = 요청 종목 → `cert_suggestion` → `""` · 과목 우선순위 = 요청(구분 키가 있으면 빈 목록도 권위) → 설정 표 → 제안 · 제안값으로 조립만 한 과목은 저장하지 않는다(요청 `subjects`만 저장 — 화면이 제안을 표 행으로 보내므로 실사용에서는 저장됨).
- `conflicts`에 이미 같은 `exam_ref`를 가진 활성 문서도 포함 · `summary.ready` = ok + unchanged · `unresolved` = needs_input + no_number · `target`은 제외분 포함 · apply `skipped` = 대상 − ready.
- `groups[].kind` ∈ 필기·실기(그 밖 422) · 과목 구간 스키마 필드 = `from_` + alias `from`.

**규약 D(설정)**
- `merge_exam_profiles` — `rounds`는 날짜 키 단위 덮어쓰기 · `subjects`는 구분 단위 **배열 통째 교체** · 검증기는 객체 아님(null 포함)·모르는 키·구간 키가 정확히 `{from, to, name}`이 아닌 것을 422로 막는다.

**규약 G·C(커밋·경고)**
- 재계산 경고 4종(`exam_unidentified`·`exam_ref_mismatch`·`title_rule_miss`·`title_is_content`)은 사이드카·`warnings_override` 승계 대상에서 제외(`exam_malformed`만 승계).
- [병합]의 `exam_ref` 채움은 대상이 `past_question`일 때만 · `_create_reissue_relation`은 양방향 기존 관계를 확인 · `approve_reissue`는 후보 목록과 대조하지 않는다(`_create_relation` 전례).

**규약 L(화면)**
- F-3 = "생성된 관계" 칸 안 "· 재출제 연결 N" · F-6 = 제목 비교 칸 숨김 + 1줄.
- 배지 색: 1·2단계 = `border-warning text-warning` · 3단계·재출제 = `bg-accent-soft text-accent`.
- 설정 구역 위치 = **"데이터" 그룹 `QnetKeySection` 다음**.
- 정리 화면: 종목 미입력이면 과목 표 숨김 + 안내 · 첫 응답 뒤 제안값으로 **자동 1회 재미리보기**(검토 경미 ①) · 입력을 바꾸면 [적용] 잠금(갱신 뒤 해제).
- 미리보기 시험 정보 패널의 종목 칸은 서버 제안으로 미리 채운다(저장은 [적용]).

**한계(명기 — 결함 아님 · 잔여 §7.9 ⓔ)**
- 병합 미리보기·복구(TTL·재시작)는 **입력한 시험 정보를 잃는다** — 커밋 시점 복구면 들어온 제목 + `exam_ref` NULL로 저장된다(알림은 `recovered` 표기뿐).
- 이름 충돌: fetch 계열의 `exam_ref`(사이트 게시물 키 `artlSeq`)는 `documents.exam_ref`(시험 식별)와 **다른 값**이다 — 개명·주석은 FB-49로 등재(§7.9).

### 7.8 검토(stage-reviewer · Opus)

- **조건부 통과 — 치명 0 · 중요 0 · 경미 5** → **5건 전부 같은 사이클에서 반영**:

| # | 지적 | 반영 |
|---|---|---|
| ① | 정리 화면 첫 응답 뒤 "미리보기 갱신" 안내 부재 | 제안값으로 자동 1회 재미리보기 |
| ② | 과목 행을 전부 지우면 "과목 없음"을 표현할 수 없음 | 빈 배열 전송(구분 키가 있으면 빈 목록도 권위) |
| ③ | 연도 검사 범위 프론트 1900~2200 ≠ 서버 1990~2099 | 프론트를 서버 범위로 일치 |
| ④ | 주석-코드 불일치 | 주석 정정 |
| ⑤ | 테스트 공백 3곳 | 단언 보강(수 = §7.3 추기) |

- 구현자 판단 11건(§7.7) **전부 수용** · DoD 1~6 충족(4의 화면 실측은 V-3).
- **프론트 통합 대조에서 발견·수정 1건**: 과목 표가 제안 키(`cert_suggestion`/`""`)에 묶여, 종목을 다른 이름으로 입력하면 **옛 키로 설정에 저장**될 수 있었다 → 종목 변경 시 표 이동 · 입력된 종목만 전송 · `""` 키 미전송(커밋 `96236f1`).

### 7.9 잔여(별지 §13 FB-47 행 — 미종결 · 등록부 상태 `미편성` 복귀)

- ⓐ 기존 AI 생성 10건·기존 확인 문제의 주제 재부여(LLM 잡 — §4) ⓑ 실기 기출 판정 기준 실측(§4) ⓒ 식별 `exam_ref` 정정 UI·PATCH 노출(§4)
- **구현 중 발견분**: ⓓ 지문(指紋)의 이미지 고정 토큰 `[img]` — 일반 지문 + 이미지뿐인 보기를 가진 **서로 다른 문항**이 2단계로 오탐될 수 있다(표본 미확인 · R51) ⓔ 복구(TTL·재시작)·조각 병합 미리보기는 입력한 시험 정보를 잃는다 — 사이드카 보존 여부 검토 ⓕ 일괄 정리에서 제목 추정이 틀린 문서는 "제외" 외 정정 수단이 없다.
- **새 등재**: **FB-49**(fetch 계열 `exam_ref` ↔ `documents.exam_ref` 이름 충돌 — 개명 또는 주석 · 미편성).
- §1 불일치 ③(`pickManualRelations`의 `derived_from` 표시)은 범위 밖 그대로(§4).

### 7.10 사용자 확인 대기(발행 게이트)

- **DoD 7** 실제 DB 일괄 정리(§7.5의 묶음 3개 · 과목 제안값 확인) · **DoD 8** 실제 반입 1회차 + AI 응용 생성 1회 + 변환 LLM이 `exam`·`topic`을 채우는지 · **DoD 9** 폰 실기기.
- 회신 뒤 별도 PR에서 `VERSION` 2.07.1 + tag(미발행 57~62와의 발행 단위는 그 시점 판정 — §6 ①).

### 7.11 완료 절차 이행(§6)

- ① CHANGELOG `v2.07.1 (발행 대기)` 1항목 ② stage-index 63행 ③ backlog — FB-47 잔여 요지로 교체(상태 `미편성`) · 기준일 문단 1구 · R51 `감시(구현 완료)` · FB-49 §2 등재 ④ 별지 §13 FB-47 `← 완료` 추기 + FB-49 행 · 마스터 M43 ✅ · F66 "구현 완료" · R51 `← 실측` · §6.2 구현 확정 표기 · Draft v0.71 ⑤ 설계 `[S63]` 실측 확정(Design v1.86) · 매뉴얼 갱신(4장 제목 규칙 · 5장 미리보기·결과 요약 · 8장 AI 응용 · 16장 재생성 · 19장 설정) ⑥ CLAUDE.md 버전 줄 "발행 대기"에 v2.07.1 1구 ⑦ 체크박스(V-3 제외)·머리 상태 줄.
- `VERSION` 파일 **무변**(2.04.1).
