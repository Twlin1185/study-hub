# Study Hub — 상세 설계 §4 API 명세

> `study-app.design.md`(색인 · §1~3 공통 규약)에서 2026-07-31 분할된 **§4 전체**다(내용 이동만 — § 번호·[S#] 단계 태그는 분할 전과 동일, 판번은 색인 문서를 따른다).
> 부분 읽기: 원하는 절은 `### 4.` 패턴을 Grep해 위치를 찾은 뒤 그 구간만 읽는다(예: §4.18 → `### 4.18`). 단계별로는 `[S<n>]` 태그 Grep.

## 4. API 명세

구현 단계 표기: [S1]~[S35] = stage 1~35에서 구현(태그 번호 = stage 번호). (S7은 순수 프론트 단계 — 새 엔드포인트 없음, 기존 settings API의 키 추가만. S26·S27은 프론트 전용 — §4 무변경. S28은 신규 엔드포인트 0개 — documents PATCH `style` 필드 + settings 키 추가, §4.26. **S29는 신규 엔드포인트 1개** — 이미지 업로드, §4.27. **S30~S32는 §4 무변경** — S30(WYSIWYG)은 프론트 전용이라 screens §5.3 S30 절이 단독 계약 정본, S31(BlockNote 집중 분석)·S32(에디터 v2 변환 계층)는 API·DDL 0건. **S33은 신규 엔드포인트 5개** — 노트(베타) CRUD, §4.28. **S34는 §4 무변경**(노트 방언 이식 — 프론트 전용, 이미지·검색·임베드 해석은 §4.27·§4.2·§4.19 재사용). **S35는 신규 엔드포인트 0개** — documents 상세·PATCH에 블록 저장 필드 확장(에디터 v2 M34 저장 전환·지연 마이그레이션), §4.29. **S36은 신규 엔드포인트 0개** — documents POST에 블록 필드 확장(에디터 v2 M35 전반부·표면 통합), §4.29 ⑦. **S37은 신규 엔드포인트 1개** — 웹 임베드 메타 조회(M35 후반부·R39), §4.30. **S48은 신규 엔드포인트 1개** — 노트 복제, §4.28 ⑦. **S50은 신규 엔드포인트 0개** — `DELETE /api/categories/{id}`에 선택 쿼리 2개(`on_documents`·`recursive`) + 응답 204→200 통계, §4.1 `[S50]`. **S51은 신규 엔드포인트 1개** — 문서 일괄 작업 `POST /api/documents/bulk`(연결·이동·해제·소프트 삭제 · 한 트랜잭션), §4.31.)

### 4.1 분류 Categories

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/categories/tree` | 전체 트리. 노드별 `{id, name, level_hint, exam_date, children[], doc_count, progress}` — progress는 S3부터 채움 | S1 |
| `POST /api/categories` | `{parent_id, name, level_hint?, exam_date?}` | S1 |
| `PATCH /api/categories/{id}` | 이름·힌트·시험일 수정 | S1 |
| `POST /api/categories/{id}/move` | `{parent_id, sort_order}` — 자기 자신/자손 밑으로 이동 시 409 | S1 |
| `DELETE /api/categories/{id}` | ~~하위 노드나 연결 문서가 있으면 409 (강제 삭제 없음 — 먼저 비우도록 유도)~~ → **S50 개정(2026-09-13 편성 · 구현 실측 확정)**: 선택 쿼리 `?on_documents=unlink\|reparent&recursive=1` — **미지정 = 종전 409 그대로**(하위 있음 · **활성** 문서 연결 있음 — 소프트 삭제 문서의 잔존 연결은 세지 않음 = FB-24 결함 ①) · 지정 시 링크 행만 해제/부모로 이관(문서 행 무접촉) + 하위 트리 물리 삭제(분류 행만) · 한 트랜잭션 · **200 + 통계**. 세부 = 아래 `[S50]` 절 | S1 · **S50** |
| `GET /api/categories/{id}/stats` | 직계 자식별 `{progress, accuracy, attempt_count}` — 대시보드 드릴다운용 | S4 |
| `GET /api/categories/{id}/study-track` | 학습 트랙: `sort_order`순 문서 배열 `{document_id, type, title, status}` + 이어하기 위치 | S3 |

**분류 삭제 — 선택형 `DELETE /api/categories/{id}` [S50] — 구현 실측 확정(2026-09-13 · Design v1.62) — 계약 그대로 구현 + 실측 확정 2건(ⓐ 409 `detail.documents` = 활성 문서 수 distinct · ⓑ `skipped_duplicates` = 트리 내 dedup 합산 항등식 — 아래 표 해당 행) · 구현 커밋 0883cbd + bdcb17d · `tests/test_category_delete.py` 13건 · pytest 637 · invariant PASS(physical-delete 기준선 1→9 = 규약 D·E 정당분 · `documents` 무접촉) · Opus 검토 통과(경미 6 — 3 반영·3 기록) · 규약 정본 = `stage-50-category-delete.plan.md` §2 · DDL 0 · Alembic 0 · 신규 엔드포인트 0 · 신규 의존 0**

| 항목 | 계약 |
|---|---|
| 쿼리 | `on_documents`: `unlink` \| `reparent` \| (미지정) · `recursive`: `1`/`true`(기본 false). **본문 없음**(프론트 `api.delete`는 본문 미지원 — 쿼리만). 잘못된 값 = 422 `VALIDATION_ERROR` |
| 기본 동작(미지정) | 종전 그대로 후방 호환 — 하위 분류 있음 → 409 `CONFLICT`(`detail.children=n`) · **활성(`is_active=1`) 문서** 연결 있음 → 409(`detail.documents=n`). 소프트 삭제 문서의 잔존 `category_documents` 행은 **판정에 세지 않고** 실행 시 `unlink`로 정리(결함 ① 수정). **실측 확정 ⓐ**: `detail.documents`는 **활성 문서 수(distinct)** — 모달 "연결 n건"·`unlinked` 통계는 링크 행 수라 재귀 시 한 문서가 여러 하위에 걸리면 둘이 다를 수 있음(프론트는 링크>0이면 항상 `on_documents`를 보내므로 실노출은 트리 stale 시뿐) |
| `recursive=1` | 하위 트리(재귀 CTE) 전체를 **분류 행만 물리 삭제**(깊은 노드 먼저) · 하위의 문서 링크·참조에도 같은 `on_documents` 정책 적용 |
| `on_documents=unlink` | 대상 트리의 `category_documents` 행 삭제 · 문서 행 무접촉(탐색 `orphan=1` "단일 문서"로 노출 · 다른 분류 연결은 그대로) — 불변 규칙 3 |
| `on_documents=reparent` | 대상 트리의 링크 행을 **최상위 삭제 대상의 `parent_id`**로 `category_id` UPDATE(`sort_order`·`local_note`·`linked_at`·`linked_by`·`linked_rule_id` 보존). **문서당 1행**: 부모에 이미 같은 문서가 있으면 부모 행 유지·대상 행 삭제(`skipped_duplicates`+1) · 트리 안 다중 연결은 삭제 대상 자신 행 우선 → `(category_id, sort_order, document_id)` 첫 행 이관·나머지 삭제. **최상위 대상이 루트(`parent_id IS NULL`)면 422**(폴백 없음 — 프론트는 루트에서 옵션 미노출) |
| FK 참조 정리(같은 트랜잭션 · `PRAGMA foreign_keys=ON`) | `study_progress`: unlink = 삭제 / reparent = 부모에 없는 문서만 이관(있으면 부모 행 유지) · `resume_points`: 삭제 · `attempts.category_id`: unlink = NULL / reparent = 부모 id(행 삭제 0 — SM-2·오답노트 무접촉) · `suggestions`(대상 분류 행): 삭제 · **`tag_rules`(대상 트리를 가리키는 규칙): 409 사전 차단**(`detail.tag_rule_ids=[…]` — 사용자 설정은 묵시 삭제 금지 · 설정 › 태그 규칙에서 먼저 정리) |
| 검사 순서 | 404 → 422(루트+reparent) → 409 태그 규칙 → 409 하위(비재귀) → 409 활성 문서(미지정) → 실행 → `commit` 1회(예외 = 전체 롤백) |
| 응답 | **200** `{ "deleted_categories": n, "unlinked": n, "reparented": n, "skipped_duplicates": n }`(종전 204 → 200 · `unlinked`/`reparented` = 링크 행 수 — 활성·비활성 합산). **실측 확정 ⓑ**: `skipped_duplicates`는 부모 중복 폐기(+1)뿐 아니라 **트리 내 다중 연결 dedup으로 폐기된 행도 합산** → 항등 `unlinked + reparented + skipped_duplicates = 대상 트리 링크 행 수` · `study_progress` dedup은 카운터 미반영(통계 = 링크 행 전용). 에러 = §3 포맷 · 코드 4종 안(`CONFLICT`·`VALIDATION_ERROR`·`NOT_FOUND`) · `message` = 한국어 + 다음 행동 |
| 하지 않는 것 | `on_documents=delete`(문서 동반 소프트 삭제) — **D8 휴지통 이후**(값 2종으로 봉인) · 태그 규칙 자동 삭제·재대상화 0 · 트리 응답 필드 추가 0(모달 수치 = 클라이언트가 `doc_count`·`children` 합산 — `doc_count`는 **직계 활성 링크 행 수**) |

### 4.2 문서 Documents

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/documents` | 필터: `category_id`(하위 포함 `deep=1`), `type`, `tag`, `bookmarked=1`, `orphan=1`(고아 문서), 페이지네이션 | S1 |
| `POST /api/documents` | 생성. `doc_no`는 서버가 채번 | S1 |
| `GET /api/documents/{id}` | 상세 + `tags[]`, `usages[]`(연결 분류 경로+local_note), `relations[]`, `bookmarked`, `stats{attempts, accuracy}` | S1 |
| `PATCH /api/documents/{id}` | 본문·보기·정답·해설 등 수정 | S1 |
| `DELETE /api/documents/{id}` | 소프트 삭제 | S1 |
| `POST /api/documents/{id}/restore` | **소프트 삭제 복원**(`is_active=1` UPDATE만 · 멱등 · 404 · 링크·태그·북마크·학습 기록 무접촉) — 계약 = **§4.32 [S52]**(편성 추기 2026-09-14 · 구현 실측 확정 2026-09-15 · 휴지통 목록은 `GET /api/trash/documents`) | **S52** |
| `PUT /api/documents/{id}/tags` | `{tags: ["정규화", ...]}` 전체 교체. 없는 태그는 자동 생성 | S1 |
| `POST /api/documents/{id}/links` | `{category_id, local_note?, sort_order?}` 분류 연결. **이미 연결된 분류면 upsert** — 요청에 포함된 필드만 갱신 (§5.3 local_note 인라인 편집 경로) | S1 |
| `DELETE /api/documents/{id}/links/{category_id}` | 연결 해제 | S1 |
| `POST /api/documents/{id}/relations` | `{to_document_id, relation}` 문서 간 관계 (F24) | S4 |
| `DELETE /api/documents/{id}/relations/{to_id}` | 관계 해제 | S4 |
| `PUT /api/documents/{id}/bookmark` · `DELETE 동일 경로` | 북마크 토글 (F29) | S4 |
| `GET /api/documents/batch?ids=1,2,3` | 인쇄 뷰 등 다건 조회 | S4 |
| `POST /api/documents/bulk` | **S51 신설(2026-09-13 편성 → 구현 실측 확정 2026-09-13)**: 문서 n건(≤200) × `action` 1개(`link`·`unlink`·`move`·`delete`) 일괄 처리 — 한 트랜잭션(부분 성공 0) · 200 + 카운터 7필드 · 삭제 = `is_active=0`만 · 조회용 `GET /batch`와 별개. 세부 = **§4.31 `[S51]`** | **S51** |

> **S35(에디터 v2 M34)**: `GET /api/documents/{id}`·`PATCH /api/documents/{id}`에 블록 저장 필드(`content_blocks`·`explanation_blocks`·`blocks_version`)가 확장된다 — **계약 정본 = §4.29**(신규 엔드포인트 0 · 미전환 문서의 기존 계약은 무변경).

### 4.3 반입 Import (S2 · S6 — convert 연결 · **S13 — F40-① 변환 결과 보존·복구**)

> **[S63] 포인터(편성 2026-12-06 · Design v1.85 → 구현 실측 확정(2026-12-06) · Design v1.86 — 정본 = §4.36)**: 미리보기의 **중복 판정이 "제목+본문 해시 1종" → 제목 제외 3단계**(1 시험 식별 `exam_ref` 일치 · 2 지문+보기 지문(指紋) 일치 · 3 유사 표시만 + 재출제 후보)로 바뀌었다. 이 절의 `status` 값(`ok`·`duplicate_suspect`·`error`)·`duplicate_of`·`merge_into`·기본 결정·복구 재계산 원칙은 **무변** — 단계·후보는 항목 가산 필드(`dup_stage`·`dup_candidates`·`exam_ref`·`title_original` 등 §4.36 ⑦)로 실린다. 반입 항목 선택 필드 `exam`·`topic`·`ask`(§4.36 ③) · 신규 `POST /api/import/preview/{preview_id}/exam-context`(§4.36 ④) · `commit` 결정 `approve_reissue` + 결과 `reissue_linked`(§4.36 ⑦). 아래 `preview` 응답 예시의 제목은 S63 형식(기출 제목에 주제 없음)으로 정정했다 — 구 예시 `"2023-2회 17번: 정규화"` → `"2023-2회 필기 17번"`(과목 표가 없는 종목이라 `[과목]` 생략 · stage-63 D-1 · 2026-12-06). **한계(실측 확정)**: `preview/merge`로 합친 미리보기와 복구(TTL·재시작)로 다시 만든 미리보기는 **입력한 시험 정보(§4.36 ④ `exam-context`)를 잃는다** — 회차 표에 저장된 것만 자동 재적용되고, 커밋 시점에 복구가 일어나면 들어온 제목 + `exam_ref` NULL로 저장된다(알림은 기존 `recovered` 표기뿐 — 잔여 = 별지 §13 FB-47).

> **[S58](구현·검토 2026-11-10 · 실측 확정 · stage-58 §2 D)**: 파일 업로드 상한 **50MB** — `POST /api/import/preview`(JSON·`source_file`)·`POST /api/import/answer-key` 초과 = **422 `VALIDATION_ERROR`** · `detail.reason:"upload_too_large"`. 계약 그 외 무변 · DDL 0.

> **[S74](편성 2026-12-10 · Design v1.96 → 구현 실측 확정 2026-12-10 · Design v1.97 — 편차 1: python-multipart 구문 오류 `FormParserError`도 같은 `bad_body` 422(변환·분할 · starlette 미포장) · 정본 = `stage-74-v3-search-recall-ops.plan.md` §2 F · stage-58 검토 경미 4·5)**: ① **깨진 본문 = 422 `VALIDATION_ERROR` · `detail.reason:"bad_body"`** · 문구 "요청 본문을 해석할 수 없습니다(전송 형식 오류) — 다시 시도해 주세요" — 이 절의 `POST /api/import/preview`·`POST /api/import/answer-key`(종전 프레임워크 400 영어 문구 → 색인 §3 `[S74]`) + §4.10 `POST /api/convert`·§4.25 `POST /api/import/split`(종전 422 + 이미지 업로드 문구). §4.27 이미지 업로드 문구는 무변. ② `POST /api/convert`·`POST /api/import/split`의 **`application/x-www-form-urlencoded` 본문 상한 64KB**(스트리밍 중 조기 차단 · 초과 = 422 · `detail.reason:"body_too_large"`) — multipart 파일 상한 50MB(`upload_too_large`)·JSON 본문(상한 없음 — stage-58 결정 유지)은 무변. 엔드포인트·응답 스키마 무변 · DDL 0.

> **[S76](편성 2026-12-11 · Design v1.98 → 구현 실측 확정 2026-12-12 · Design v1.99 · 정본 = `stage-76-backend-input-robustness.plan.md` §2 C · FB-61 ⓓ)**: §4.10 `POST /api/convert`·§4.25 `POST /api/import/split`의 **`application/json` 분기에서 본문을 JSON으로 해석하지 못하면**(깨진 JSON · 빈 본문 · UTF-8이 아닌 바이트) = **422 `VALIDATION_ERROR` · `detail.reason:"bad_body"`** · `[S74]` ①과 같은 문구(종전 = 500 `INTERNAL` + 파서 원문이 `detail`에 노출). 해석은 됐지만 객체가 아닌 JSON(배열·숫자 등)은 종전 그대로 422 "요청 본문은 JSON 객체여야 합니다"(`detail` null) · JSON 본문 상한 없음(stage-58 결정 유지) · multipart·urlencoded 분기 무변. 엔드포인트·요청·응답 스키마 무변 · DDL 0.

> **[S56] 포인터(편성 2026-11-08 · Design v1.72 → 구현 실측 확정 2026-11-08 · Design v1.73 — 시작 API 5곳 `run_id` 가산 실측 · run 선생성 후 잡 등록 · 답지 경로 표기 `/api/import/answer-key`로 정정 ⓚ · 편차 = §4.34 말미 ⓐ~ⓛ)**: 이 절의 시작 API(`POST /api/import/preview` — 사용자 JSON 업로드)와 §4.10 `POST /api/convert` · §4.13 `POST /api/fetch/import` · §4.25 `POST /api/import/split` · §4.20 `POST /api/import/answer-key`(구 표기 `/api/imports/` 정정) 응답에 **`run_id`(int)가 순수 가산**되고, `commit`·`preview/merge`·preview 복구는 **서버 내부 훅**이 반입 건(run) 상태를 전이시킨다(클라이언트 요청 계약 무변 · `commit`은 같은 트랜잭션). 반입 건 계약 전체 = **§4.34**. 이 절의 preview TTL·`import/auto/` 보존(R18)·복구 규칙은 무변.

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `POST /api/import/preview` | multipart로 JSON 파일 업로드 → 서버가 파싱·검증 후 미리보기 리포트. 원본 파일(`source_file`)을 같이 올리면 sources/에 보관 | S2 |
| `POST /api/import/commit` | preview_id + 항목별 결정 → 실제 반입. 결과 요약 반환 | S2 |
| `GET /api/import/preview/{preview_id}` | 캐시된 미리보기 재조회 — convert 잡 완료 시 `result_preview_id`로 반입 위저드에 연결하는 용도. **S13(F40-①): 캐시 미스(TTL 1h 만료·서버 재시작)면 `import/auto/`의 보존 JSON으로 preview를 재생성해 복구**(같은 preview_id 유지) — 보존 파일도 없을 때만 404 | S6·S13 |
| `GET /api/import/preview/{preview_id}/json` | **S13(F40-①)**: 보존된 반입 JSON 원본을 `Content-Disposition: attachment`로 반환(`application/json`). 최악의 경우에도 사용자가 파일을 손에 쥐고 "반입 JSON 파일 선택" 경로로 이어갈 수 있게 하는 **탈출구**. 보존 파일이 없으면 404 — **보존은 convert·fetch 잡이 만든 preview에만 생긴다**(사용자가 직접 올린 JSON의 preview는 보존 대상이 아니다: 파일이 이미 사용자 손에 있다). 따라서 프론트는 **보존본이 있는 경로에서만 [변환 JSON 내려받기]를 노출**한다(§5.9 — 항상 노출하면 직접 업로드 preview에서 404를 누르게 된다) | S13 |

`preview` 응답:
```json
{
  "preview_id": "imp_a3f9",
  "source": { "filename": "2023_2회_기출.pdf", "duplicate_source": false },
  "summary": { "total": 120, "ok": 112, "duplicate_suspect": 6, "error": 2 },
  "items": [
    {
      "index": 0, "title": "2023-2회 필기 17번", "type": "past_question",
      "status": "duplicate_suspect",
      "duplicate_of": { "id": 211, "doc_no": "DOC-0211", "title": "..." },
      "suggest_categories": [ { "path": "정보처리기사/필기/DB", "category_id": 5, "exists": true } ],
      "suggest_relations":  [ { "doc_no": "DOC-0012", "document_id": 12, "found": true } ],
      "errors": []
    }
  ]
}
```
`commit` 요청:
```json
{
  "preview_id": "imp_a3f9",
  "decisions": [
    { "index": 0, "action": "merge", "merge_into": 211,
      "approve_categories": [5], "approve_relations": [12] },
    { "index": 1, "action": "new", "approve_categories": [5], "approve_relations": [] },
    { "index": 2, "action": "skip" }
  ]
}
```
- preview 상태는 서버 메모리(TTL 1시간)에 보관. 만료 시 409 → 다시 preview. **S13(F40-①)부터는 만료 전에 디스크 복구를 시도하므로 409는 "복구도 실패"일 때만 도달한다.**
- **S15 예정(§4.17 ⑤·⑥ — 변환 신뢰 게이트, 순수 추가)**: 항목에 `warnings: string[]`(기본 `[]` — `'solved_answer'|'fabrication_suspect'|'match_unavailable'`) + summary에 `warning`(경고 항목 수, 기본 0). 앞 두 값은 프론트 기본 반입 제외, 셋째는 표시만 — 규칙·판정 알고리즘은 §4.17이 단일 출처.

**변환 결과 보존·복구 (S13 — F40-①, 계획서 §14 F40. "LLM 비용이 증발하지 않게")**
- **왜**: 변환 산출 JSON이 프로세스 메모리 preview 캐시(TTL 1시간)에만 존재해, 시간 초과·서버 재시작 시 LLM 비용을 치른 결과가 복구 수단 없이 사라진다(원본은 sources/에 남지만 재변환 = 재과금).
- **보존**: convert·fetch 잡이 preview 생성에 성공하면 그 반입 JSON을 **`import/auto/{preview_id}__{source_hash12|nosrc}__{원본파일명}.json`** 으로 저장(UTF-8, `ensure_ascii=False`). **파일명 규칙이 곧 복구 계약** — `source_hash12` = 원본 바이트 SHA-256 앞 12자(= `sources/` 저장 파일명 접두어와 같은 규칙), 원본이 없으면 `nosrc`. 별도 인덱스·DB 레코드를 두지 않는다(**DDL 0건**).
- **복구 절차**: 캐시 미스 → `import/auto/`에서 preview_id로 파일 탐색 → 해시로 `sources/`의 원본 바이트를 되읽어 → 기존 `create_preview`를 그대로 재실행(**같은 preview_id 재사용**). 결과적으로 원본 연결·`duplicate_source` 판정까지 최초와 동일하게 재구성된다.
- **재계산 원칙**: 항목 `index`는 같은 JSON·같은 순서에서 나오므로 **안정**(commit 결정과 어긋나지 않는다). 반면 `duplicate_of`·`suggest_*`는 **복구 시점의 DB 기준으로 재계산**된다 — 그 사이 DB가 바뀌면 배지가 달라질 수 있어 화면에 "복구됨 — 판정은 현재 DB 기준" 소표기(F26 `goal_met` "현재 기준 재평가" 전례와 같은 원칙).
- `POST /api/import/commit`도 만료 시 **같은 복구를 1회 시도**한 뒤 진행한다(프론트 재조회 불요).
- **복구 표시 필드**: `PreviewResponse.recovered` · `CommitResult.recovered` (bool, 기본 `false` — 순수 추가라 기존 클라이언트에 무해). 위 소표기의 근거값이다.
- **재커밋 차단**(S13 구현 중 발견 — 보존이 만든 새 위험): 종전에는 "커밋 성공 = 캐시 소거"가 곧 재커밋 방지였는데, 디스크 보존이 그 방어를 무력화한다(같은 preview로 두 번 반입되는 사고). 커밋 완료된 preview_id는 **복구 대상에서 제외**하고 409("이미 반입이 완료된 미리보기입니다")를 반환한다. 보존 파일 자체는 지우지 않아 **내려받기 탈출구는 유지**된다. 이 차단은 프로세스 메모리 기록이므로 재시작 후 같은 id로 의도적 재커밋을 보내면 복구되지만, 그때는 전 항목이 중복으로 표시되어 사용자가 알아챌 수 있다.
- **보존 정책**: `import/auto/`는 **최근 50건**만 유지(초과 시 오래된 것부터 삭제). git 제외 · **백업(F27) 대상 아님**(백업 = study.db + sources/) — 손실 시 대가는 "재변환 비용"뿐이다(원본은 백업된다). → 계획서 R18.
- `import/` 최상위(사용자가 직접 넣는 반입 JSON)와 **하위 폴더로 분리**해 사람이 넣은 파일과 앱 산출물이 섞이지 않게 한다.
- `action: "merge"` = 기존 문서에 태그·출처만 병합, 본문은 유지.
- `approve_categories` 원소: **int = 기존 분류의 category_id** (`exists:true` 제안 승인) / **str = 생성 승인할 경로 문자열** (`exists:false` 제안 — commit이 누락 노드 생성 후 연결).
- `commit` 응답: `{ "created": N, "merged": N, "skipped": N, "new_documents": [{id, doc_no, title}], "categories_created": ["경로", ...], "relations_created": N }`.


**S42 추기 (2026-08-28 — `stage-42-import-bugfix.plan.md` B3·B2-2·B4. 순수 추가 — 기존 필드·동작 불변)**

- `PreviewItem` += `content?`·`choices?`·`answer?`·`explanation?`(정규화 본문 그대로 — 검토 단계 **열람용**, 기본 `null`. 서버 preview 캐시의 `doc`을 응답에 투영한 것뿐 — 재계산 없음). 검토 화면 ②는 항목별 [본문 보기]로 이를 렌더한다(공용 MarkdownView).
- `ImportDecision` += `override?: {title?, content?, answer?, explanation?}` — 검토 단계 **편집분**. commit이 해당 항목의 정규화 문서에 **얕은 덮어쓰기** 후 기존 new/merge 경로를 그대로 진행한다. `title`·`content`가 빈 문자열이면 422. **`action:'merge'` 항목은 본문 불변(기존 문서에 병합)이므로 `override`가 반영되지 않는다 — 프론트는 merge 선택 시 [편집]을 숨긴다.** `choices` 구조 편집은 계약에 없다(반입 후 문서 편집기에서).
- **`POST /api/import/preview/merge`** body `{preview_ids: [str, …]}`(**2개 이상**, 각각 캐시 존재 또는 보존본 복구 가능) → 새 `preview_id`의 `PreviewResponse`. 문서 = 주어진 순서로 연결·**재인덱스**, 항목 `warnings`는 원 preview의 판정을 **승계**(재판정 없음 — S15 원칙), 보존(F40-①) O, 원 preview는 **불변**(TTL 자연 만료). 누락·만료 id = 404(detail에 id). 오류 항목은 정규화 문서가 없어 병합 결과에서 **제외**된다(그 오류는 원 조각 preview에서 이미 표면화됐다). 유효 문서가 0건이면 **422**, 이미 커밋된 `preview_id`가 섞이면 **409**. 병합 preview는 원본 바이트가 없어 `sources/` 연결 없이 커밋된다(조각 잡이 애초에 `skip_source_save` — §4.25 stage-23 (C) 공백 그대로). 용도: 분할 반입(§4.25) 조각 미리보기를 한 번에 검토·반입(ImportQueue [합쳐서 검토]).
- 항목 `warnings` 값 += `'no_category'`(LLM이 분류 제안을 내지 않음) · `'category_malformed'`(`suggest_categories` 형식 오류 — 회수 가능한 문자열만 채택). 둘 다 **배지·안내만**(반입 제외 아님). 종전 "형식 오류 = 항목 error"는 폐지 — 선택 필드의 오류가 문서를 누락시키지 않는다.
- 분류 제안 경로의 정규화는 §4.11 S42 추기 참조.

### 4.4 학습 Study (진도·이어하기)

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/study/continue` | 홈 "이어하기" 카드: 최근 `resume_points` 상위 3개 `{category_path, document, progress}` | S3 |
| `POST /api/study/events` | `{category_id, document_id, action}` — `complete`(개념 "다음"=done 처리) / `position`(현재 위치 갱신) | S3 |

- **[S76](편성 2026-12-11 · Design v1.98 → 구현 실측 확정 2026-12-12 · Design v1.99 · 정본 = `stage-76-backend-input-robustness.plan.md` §2 E · FB-61 ⓔ = 사용자 결정 2026-12-11)**: `POST /api/study/events`에 **삭제된 문서(`is_active=0`)** = **404 `NOT_FOUND`**("문서를 찾을 수 없습니다" · `detail.document_id` — 없는 문서와 같은 응답 · §4.5 `[S74]` 답안 제출과 같은 규칙). `complete`·`position` 공통 · 거부 = 쓰기 0(`study_progress`·`resume_points` 무변). 검사 순서 = 분류(404) → 문서(404) 종전 그대로 · 요청·응답 스키마 무변(성공 204). 프론트 영향 0 — `position` 전송은 실패를 삼키고(`Study.tsx`) `complete`는 낙관적 갱신을 되돌린 뒤 트랙을 다시 읽는다(트랙은 이미 비활성 문서를 싣지 않는다).

### 4.5 퀴즈·풀이 Quiz / Attempts

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `POST /api/quiz/session` | `{category_id?, mode, count?, document_ids?}` → 문제 목록(**정답·해설 제외**). mode: `sequential`·`random`·`wrong_only`(오답 재도전)·`bookmarked`(S4). `document_ids` 지정 시 해당 문서만 대상(모드 필터와 교집합, 요청 순서 유지) — 오답노트 개별 재도전용 | S3 |
| `POST /api/attempts` | 채점은 **서버가** 수행. 요청 `{document_id, category_id?, my_answer, time_spent, mode}` | S3 |

`attempts` 응답 — 채점 결과와 함께 해설 공개:
```json
{
  "is_correct": false, "answer": "1", "explanation": "3NF는 ...",
  "review_note_id": 88,          // 오답이면 자동 생성/기존 반환 (F06)
  "srs": { "due_date": "2026-07-23" }   // S5부터. 그 전엔 null
}
```
- **[S59](편성 2026-12-04 · Design v1.77 → 구현 실측 확정 2026-12-04 · Design v1.78 — 계약 그대로 · 편차 0)**: 응답에 **`explanation_extra: string | null` 순수 가산**(추가 해설 — 제출 이후 응답이라 해설과 같은 경계 · `quiz/session` 문항에는 여전히 부재). 계약 정본 = §4.35 ②.
- **[S74](편성 2026-12-10 · Design v1.96 → 구현 실측 확정 2026-12-10 · Design v1.97 · 정본 = `stage-74-v3-search-recall-ops.plan.md` §2 C)**: **삭제된 문서(`is_active=0`)로 제출 = 404 `NOT_FOUND`**("문서를 찾을 수 없습니다" · `detail.document_id` — 없는 문서와 같은 응답 · §4.7 `srs/answer` 선례와 같은 모양). 거부는 채점 전 — attempts·오답노트·SM-2 쓰기 0(불변 규칙 2의 한 트랜잭션은 성립한 제출에만). 배치 제출(§4.14·§4.21 — 비활성 = 422)은 무변 · 요청·응답 스키마 무변.

### 4.6 오답노트 Review Notes

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/review-notes` | 필터: `resolved`, `wrong_reason`, `category_id`(**하위 트리 포함**). 문서 요약에 분류 경로(`category_path`) 포함 — §5.8 계층 그룹핑의 근거 | S3 기본 / S4 하위 포함·경로 |
| `PATCH /api/review-notes/{id}` | `{note?, wrong_reason?, is_resolved?}` | S3 |

### 4.7 복습 SRS

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/srs/today` | 오늘의 복습 큐 (상한 `settings:srs.daily_limit`, 우선순위: 오답노트 미해결 > 기한초과 오래된 순). 응답 = 배열(페이지네이션 없음 — 상한으로 이미 절단). 항목: `{document_id, doc_no, type, title, content, choices, difficulty, due_date, ease_factor, interval_days, repetitions, has_review_note, answer, explanation}` — **정답·해설은 flashcard 타입에만 채움**(자가판정용, 서버 채점 없음), 문제 타입은 null(불변 규칙 1 — attempts 경로로 채점) | S5 |
| `POST /api/srs/answer` | `{document_id, q}` (q: 0~5, 계획서 §10 매핑) → `{ease_factor, interval_days, due_date}` | S5 |

퀴즈·플래시카드에서 풀면 `attempts` 저장 시 서버가 내부적으로 SM-2 갱신 — 클라이언트가 `srs/answer`를 따로 부를 필요 없음. `srs/answer`는 플래시카드(풀이 기록이 없는 판정)용.

**[S59](편성 2026-12-04 · Design v1.77 → 구현 실측 확정 2026-12-04 · Design v1.78 — 계약 그대로 · 편차 0)**: `GET /api/srs/today` 항목에 **`explanation_extra: string | null` 순수 가산** — **`explanation`과 같은 조건(flashcard 타입에만 채움 · 문제 타입은 null)**. 문제 타입의 추가 해설은 `attempts` 결과(§4.5)로만 도달한다(불변 규칙 1). 계약 정본 = §4.35 ②.

### 4.8 대시보드·통계 Stats

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/dashboard` | 홈 요약 (아래 예시) | S3 최소 / S4 완성 |
| `GET /api/stats/heatmap?from&to` | `[{date, count}]` — attempts + 개념 완료 합산 | S4 |
| `GET /api/stats/weakness?category_id&limit=10` | 누적 정답률 낮은 문서/단원 Top N | S4 |
| `GET /api/stats/accuracy-trend?days=30` | `[{date, attempts, correct, accuracy}]` — 일자별 정답률 시계열(풀이 있는 날만). 홈 "최근 정답률 추이 라인"용 | S4 |
| `GET /api/stats/export?format=csv` | 학습 기록 내보내기 (F17) | S6 |

`dashboard` 응답:
```json
{
  "today_review": 12,
  "continue": [ { "category_id": 42, "path": "정보처리기사/필기/2과목/Ch.3",
                  "document_id": 317, "done": 7, "total": 12 } ],
  "ddays": [ { "kind": "category", "category_id": 3, "name": "정보처리기사 필기", "exam_date": "2026-08-30", "d_day": 39 },
             { "kind": "custom", "id": "dd_1", "category_id": null, "name": "실기 접수 마감", "exam_date": "2026-08-05", "d_day": 13 } ],
  "recent": { "attempts_7d": 143, "accuracy_7d": 0.78 }
}
```
- `ddays`(S4 완성): 분류의 `exam_date` + `settings:ddays.custom`(임의 D-Day — 접수 마감·발표일 등 분류와 무관한 날짜)을 서버가 **병합**해 `d_day` 계산, 날짜순 정렬. 지난 날짜는 제외. 날짜 필드명은 두 종류 모두 `exam_date`로 통일(S3 응답과 호환 — DDL 변경 없음).

### 4.9 검색·태그·제안함

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/search?q=&type=&page=&size=` | FTS5 (title/content/explanation — **answer 미인덱싱**). 응답은 §3 페이지 봉투, item = `{document_id, doc_no, type, title, snippet}` (`snippet`은 `<mark>` 하이라이트) | S6 |
| `GET /api/tags` | 태그 목록 + 사용 수 | S1 |
| `POST /api/tags/merge` | `{from_id, to_id}` 오타 태그 병합 | S6 |
| `GET /api/tag-rules` · `POST` · `PATCH /{id}` · `DELETE /{id}` | 태그 규칙 CRUD (F21). 응답 필드: `{id, category_id, category_path, tag_query, mode, created_at}` | S6 |
| `POST /api/tag-rules/{id}/scan` | 기존 문서 일괄 스캔 → 제안 생성. `{created: n}` 반환 | S6 |
| `POST /api/tag-rules/{id}/unlink` | **이 규칙이 연결한**(`category_documents.linked_rule_id={id}`) 링크 일괄 해제. `{unlinked: n}` 반환 | S6 |
| `GET /api/suggestions` | 대기 중(`status='pending'`) 연결 제안 목록. item = `{id, document_id, doc_no, title, category_id, category_path, tag_rule_id, tag_rule_query, created_at}` (`tag_rule_query`는 발생 규칙의 tag_query — 규칙 삭제 시 null) | S6 |
| `POST /api/suggestions/apply` | `{approve: [id...], reject: [id...]}` — 승인 시 연결 생성(`linked_by='rule'`) + status 갱신 | S6 |

- **제안 수명주기(F21)**: 트리거 3곳(반입 커밋/태그 변경/규칙 scan)에서 tag_query 매칭 시 —
  `mode='suggest'` 규칙 → `suggestions`에 `pending` 행 생성. `mode='auto'` 규칙 → 즉시 `category_documents` 연결(`linked_by='rule'`, `linked_rule_id`) — 제안함을 거치지 않음.
  - **중복 방지**: 이미 연결된 문서-분류 쌍, 또는 `suggestions`에 같은 쌍의 행이 있으면(상태 무관) 새 제안을 만들지 않음 — **rejected가 거절 기억으로 작동**(같은 제안 반복 금지).
  - 승인 = 연결 생성 + `approved`/`decided_at`. 거절 = `rejected`/`decided_at`. 이미 연결돼 있으면 승인은 no-op(멱등).
  - tag_query 문법: **단일 태그 또는 `OR` 결합만**(R13 — AND/괄호/NOT 없음). 태그명은 `tags.name` 정확 일치.
  - 규칙 삭제 시 해당 `suggestions.tag_rule_id`·`category_documents.linked_rule_id`는 SET NULL(연결·이력은 유지).

**검색 `snippet` 값 규약 [S62] — 편성 2026-12-05 · Design v1.83 → 구현 실측 확정(2026-12-05) · Design v1.84(FB-46 ⓔ · 규약 정본 = `stage-62-screens.plan.md` §2 E · 실측·검토 정본 = 같은 문서 §7 · 응답 스키마 무변 · DDL 0 · 신규 엔드포인트 0 · `test_search_snippet.py` 19건 · 실측: "교락법" `<mark>` 유지 · "실험" 37건 마크다운 기호 0 · **규칙 ⑤ 보강(Opus 검토 중요 1)**: 스니펫이 URL 한가운데서 잘려 시작하면 조각이 남던 것(`…ng) <mark>교락법</mark>…`) → **문자열 머리부터 첫 `)`까지 공백·`(` 없이 이어지고 URL 꼬리로 보이면 제거**(테스트: 재현 2 · 오탐 방지 2 · 끝 꼬리 1 · 보강분 화면 재실측 없음) · **잔여 위험**: `…ok) 설명`처럼 정상 영문 2~4자 조각도 지워진다(FB-46 잔여))**: `GET /api/search`의 `snippet`은 **마크다운 기호를 걷어낸 평문 + `<mark>` 하이라이트**다(FTS 경로·LIKE 폴백 공통 · 응답 직전 1개 함수). 처리 순서 — ① `<mark>` 보호 ② 백슬래시 이스케이프 해제 ③ 이미지 `![대체글](주소)` → 대체글(없으면 `[이미지]`) ④ 링크 `[글자](주소)` → 글자 ⑤ 스니펫 경계에서 끊긴 문법 조각(`![…` · `](주소` · `](주소)` · **머리에서 잘린 URL 꼬리 `…주소)`** — 머리부터 첫 `)`까지 공백·`(` 없음 + URL 꼬리 모양) 제거 ⑥ 줄머리 제목 `#`·인용 `>`·지시문 울타리 `:::` 기호 제거 ⑦ 강조 `**`·`__`·`~~`·백틱 제거(낱개 `*`·`_`·`$`는 무접촉) ⑧ 공백 정리 ⑨ `<mark>` 복원 — **여닫음 수·순서가 어긋나면 표식 전부 제거**(깨진 태그 미출력). 주소 안 하이라이트는 주소와 함께 사라진다 · 정리 결과가 비면 빈 문자열(프론트가 줄을 숨김). **무변**: FTS 색인·토크나이저·정렬·`SNIPPET_TOKENS` · 프론트 XSS 방어(`utils/snippet.ts` — 전체 이스케이프 후 `<mark>`만 복원) · 앱 고유 문법(참조·임베드·표현 — §4.19)은 원문 그대로. 소비처 2곳(검색 화면 · 편집기 문서 참조 선택 패널)이 같이 적용된다. 테스트 `backend/tests/test_search_snippet.py`(신설).

**검색 recall 규칙 [S74] — 편성 2026-12-10 · Design v1.96 → 구현 실측 확정 2026-12-10 · Design v1.97(V3-16 · 마스터 §14 후보 주석 ① 흡수 · 규약 정본 = `stage-74-v3-search-recall-ops.plan.md` §2 A · 요청·응답 스키마 무변 · DDL 0 · 쿼리 수 무변(COUNT 1 + 행 1))**: `q`를 공백으로 나눈 **모든 토큰이 문서의 `title`·`content`·`explanation` 중 어딘가에 있어야 한다(토큰 간 AND)** — 검사 열은 FTS 색인 열과 같은 3개뿐(`answer`·`explanation_extra` 미검사 — 불변 규칙 1). ① 3자 이상 토큰이 있으면 그 토큰들로 FTS MATCH(종전) + **2자 이하 토큰마다 3열 `LIKE` 후필터**(같은 SQL의 WHERE — `total`과 `items`가 같은 집합 · 종전 = 조용히 버림: "DB 정규화"가 "정규화"만으로 매칭) · 정렬 `bm25`·스니펫 무변(하이라이트는 MATCH 토큰에만). ② 전 토큰 2자 이하면 LIKE 폴백 = **토큰별 AND · 3열**(종전 = 질의 전체 한 덩어리 · `title`/`content`만) · 최신순 무변 · 스니펫 원천 = 본문 → 해설 → 제목 중 토큰이 처음 나오는 필드의 단순 발췌. ③ LIKE 패턴의 `%`·`_`·`\`는 글자 그대로(이스케이프 — 종전 그대로). ④ 공백뿐인 `q` = 빈 결과(종전 = 전 문서). §4.12 M6 이월 ①의 "전 토큰이 2자 이하면 `title/content LIKE` 폴백" 문장은 이 규칙으로 대체된다.

**검색 질의 토큰 상한 [S76] — 편성 2026-12-11 · Design v1.98 → 구현 실측 확정 2026-12-12 · Design v1.99(FB-61 ⓐ · 규약 정본 = `stage-76-backend-input-robustness.plan.md` §2 A · 요청·응답 스키마 무변 · DDL 0 · 쿼리 수 무변)**: 위 `[S74]` 규칙에 들어가는 토큰 목록은 **① 공백 분할 → ② 같은 글자열 토큰 중복 제거(처음 나온 순서 유지) → ③ 앞 64개만**(`MAX_QUERY_TOKENS = 64`) — 65번째부터는 **조용히 무시**한다(422 아님 · 응답에 표시 0). 무시는 AND 조건을 덜 거는 쪽이라 결과는 "전부 적용"의 상위 집합(누락 0 · 거짓 일치만 늘 수 있음). 근거: 토큰마다 AND 절이 붙어 SQLite 식 깊이 상한(1000)을 넘으면 500(실측 경계 700~1000 토큰) — 64는 그 1/10 이하이고, 문항 한 문장을 통째로 붙여 넣는 실사용(수십 토큰)을 넉넉히 덮는다. 상한은 MATCH(3자 이상)·LIKE(2자 이하) 토큰을 **합친 목록**에 건다(두 경로 모두 유계). `q` **전체 길이 상한은 두지 않는다**(토큰 1개의 길이는 식 깊이와 무관 · 관측 실패 0 · 실수요 시 재론). 대소문자만 다른 토큰은 중복으로 보지 않는다(검사가 대소문자 무시라 결과 동일 — 상한이 개수를 묶는다). 스니펫·정렬·하이라이트 규칙 무변.

### 4.10 설정·변환·백업

> **[S63] 포인터(편성 2026-12-06 · Design v1.85 → 구현 실측 확정(2026-12-06) · Design v1.86 — 정본 = §4.36 ⑤)**: settings 키 **`exam.profiles`** 1개 가산(기본 `{}` · 종목별 날짜 → 회차 표 + 필기·실기 번호 구간 → 과목 표 · 키별 검증 422 · 실제 값은 사용자 입력·확인분만 — 코드 기본값에 값 0). `GET`·`PUT /api/settings` 계약 그 외 무변 · DDL 0. 실측 확정: 검증기는 객체가 아닌 값(null 포함)·모르는 키·구간 키가 정확히 `{from, to, name}`이 아닌 것도 422 · 서버 내부 병합(`merge_exam_profiles`)은 `rounds` = 날짜 키 단위 덮어쓰기 · `subjects` = 구분 단위 배열 통째 교체(§4.36 ⑤).

> **[S58](구현·검토 2026-11-10 · 실측 확정 · stage-58 §2 A·B·D·J)**: ⓐ `POST /api/convert` 파일 50MB 초과 = **422 `VALIDATION_ERROR`**(`detail.reason:"upload_too_large"` — 변환 잡 `error_kind:"too_large"`와 별개) ⓑ `POST /api/backups/{id}/restore` — `id`가 `^[A-Za-z0-9_-]{1,64}$` 불일치·`backups/` 밖 = **404 `NOT_FOUND`** · 대기·실행 중 LLM 잡 존재 = **409 `CONFLICT`** · WAL 체크포인트 busy = **409 `CONFLICT`**(덮어쓰기 미실행) ⓒ Claude CLI 엔진은 Read 도구만 허용해 실행(권한 우회 플래그 제거 — 응답 계약 무변). DDL 0.

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/settings` · `PUT /api/settings` | 키-값 일괄 조회/저장. 키: `srs.daily_limit`, `quiz.default_count`, `backup.auto`, `ddays.custom`(S4 — 임의 D-Day JSON 배열 `[{id, label, date}]`), `home.layout`(S7 — 홈 위젯 레이아웃 JSON, 아래 규격) | S3 |
| `POST /api/convert` | `{source_path or upload}` → claude CLI headless 변환 잡 시작 (F23). `{job_id}` 반환 | S6 |
| `GET /api/convert/{job_id}` | `{status: running/done/error, result_preview_id?}` — 완료 시 곧장 반입 preview로 연결. (S8: `progress`·`error_info` §4.11) **S14: `notes: string[]`(기본 `[]`) 추가** — 성공했지만 사용자가 알아야 할 **소표기**(예: "도면·과제 묶음(ZIP)도 함께 저장했습니다"). **문구는 서버가 완성해 내려주고 프론트는 그대로 나열한다**(포맷·분기 로직을 프론트에 두지 않는다 — 어댑터가 늘어도 렌더 코드 불변). 비어 있으면 아무것도 렌더하지 않는다 | S6·S14 |
| `POST /api/documents/{id}/regenerate` | `{reason}` — 문제 오류 신고 → claude CLI로 해당 문서만 재생성 잡 시작 (F30). convert 잡 큐 재사용(동시 1개). `{job_id}` 반환 | S6 |
| `GET /api/documents/{id}/regenerate/{job_id}` | `{status: running/done/error, draft?}` — 완료 시 재생성 초안(기존/신규 나란히 비교용 문서 필드 전체) | S6 |
| `POST /api/documents/{id}/regenerate/{job_id}/apply` | 초안 승인 → 기존 문서를 PATCH 방식으로 교체. **같은 문서 id·doc_no 유지** — attempts·오답노트·SRS 이력 보존. 미승인 초안은 폐기 가능(잡 TTL 만료 시 자동 폐기). 자동 덮어쓰기 금지(R7) | S6 |
| `POST /api/backups` · `GET /api/backups` · `POST /api/backups/{id}/restore` | 백업 스냅샷 (F27). `id`는 타임스탬프 문자열. restore는 확인 문구 필수 — body `{confirm: "RESTORE"}` 고정 문자열, 복원 전 자동 스냅샷 1개 생성 | S6 |

- 재생성(F30) 프롬프트 구성: **현재 문서 내용 + 신고 사유(reason) + (source_detail 있으면) 원본 출처 정보** — 원본 대조가 가능하도록(R7). 엔진은 R9 결정 그대로 claude CLI 서브프로세스(F23 인프라). S8부터는 §4.11의 이중 엔진 정책을 따른다.
- (**S22 예정**: 잡 상태 값에 `'cancelled'`(취소)가 **전 kind 상태 응답 공통으로 순수 추가**된다 — §4.24 ②. 이 절 본문은 S6~S14 시점 기준으로 보존.)

### 4.11 LLM 엔진 관리 (S8 — F34 + F35 1단계 · **S13 — F40-③ `category_path?` · F40-④ `invalid_output`**)

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/llm/status` | 엔진 진단: `{cli: {installed, logged_in, last_success_at, last_error_kind}, api: {key_registered, key_suffix, last_success_at}, limit: {kind, resets_at} \| null, priority, fallback_policy}` | S8 |
| `POST /api/llm/api-key` | `{key}` — **즉석 연결 테스트**(초경량 호출) 성공 시에만 저장. 저장처는 루트 `secrets.json`(**DB/settings 금지** — 백업(F27)·git 제외 대상). 응답은 `{key_suffix}`(마지막 4자리)만 — 원문 키는 어떤 응답에도 미포함(write-only) | S8 |
| `DELETE /api/llm/api-key` | 키 삭제 | S8 |
| `POST /api/convert` 확장 | `{file 업로드}` **또는 `{url}`** (F35-1): url이면 서버가 다운로드(공개 자료, 크기 상한·content-type 화이트리스트·**사설/로컬 IP 차단(SSRF 방지)**) 후 동일 파이프라인. `engine` 선택 파라미터(`'auto'\|'cli'\|'api'`, 기본 auto=우선순위) — 폴백 "물어보기" 시 프론트가 `engine:'api'`로 재요청하는 계약 | S8 |
| `POST /api/convert` 확장 2 | **S13(F40-③)**: 선택 파라미터 **`category_path`**(예 `"품질경영기사/필기/2022년 2회"`) — 지정 시 서버가 프롬프트에 "모든 문항의 `suggest_categories`는 정확히 이 경로 하나로 고정" 지시를 넣는다. **사이트 반입(§4.13)의 지시 문자열 생성기를 공유**(중복 구현 금지 — 경로·라벨만 받는 형태로 일반화). 검증: 최대 5단계·단계당 60자·빈 단계 금지(위반 시 422). **자동 반입이 아니다** — preview의 제안을 고정할 뿐 확정은 사용자 승인(R7), 없는 노드 생성은 기존 commit `approve_categories` 계약 그대로 | S13 |

- **엔진 설정은 settings 재사용**: `llm.priority`(`'cli'\|'api'`, 기본 cli) · `llm.fallback`(`'auto'\|'ask'\|'off'`, 기본 **ask** — auto는 과금 동의 UI 통과 시에만 설정 가능) · `llm.api_model`(기본 `claude-sonnet-5` — 과금 부담 고려, 변경 가능). (**S15 예정**: 이 절의 `cli|api` 이항 계약은 §4.17이 엔진 레지스트리로 일반화한다 — `llm.priority`는 엔진 id 배열, status는 엔진 배열, legacy 값은 읽기 시 별칭 매핑. 이 절 서술은 S8~S14 시점 기준으로 보존.) (**S21 예정**: `llm.api_model`은 §4.23이 엔진별 `llm.models`로 일반화한다 — 읽기 별칭 유지·쓰기 수렴. 명시 지정 엔진이 비가용·비활성이면 잡 시작 전 422 — §4.23 결정 ⑥.)
- **API 엔진**: anthropic Python SDK 직접 호출(키는 설정 화면에서 사용자가 등록한 secrets.json **단일 출처** — 환경변수·외부 프로필 자동 탐색 없음). convert/regenerate 프롬프트는 CLI 경로와 동일 템플릿.
- **오류 구조화**: convert/regenerate 잡 상태 응답에 `error_info` 추가 — `{kind: 'rate_limit'\|'auth'\|'not_installed'\|'timeout'\|'other', limit_kind?: 'session'\|'daily'\|'weekly'\|'model'\|'overall', resets_at?, message(사람이 읽는 한국어), action(다음 행동 안내), fallback_available: bool}`. (S10: kind에 `'parse_failed'` 추가 — 사이트 어댑터 파싱 실패, §4.13. **S13: `'invalid_output'` 추가 — 아래. S14: `'unsupported_format'` 추가 — qnet의 PDF 없는 게시물(ZIP·HWP), §4.13. S16: `'too_large'` 추가 — 추출·디코드 텍스트 길이 상한 초과(LLM 호출 전 차단·분할 권고), §4.18 ⑤.**) **CLI/API 원문 JSON은 사용자에게 노출 금지.**
  - **`alternatives`(프론트 대안 버튼 힌트, S10 신설)**: 값은 **`'url_import'` · `'file_import'`(S14 추가) · `'other_adapter'`(사문화 — 단일 어댑터라 서버가 더 내려보내지 않지만 값 자체는 남겨 둔다)**. `unsupported_format`·상류 실패 계열은 기본이 `['file_import','url_import']`(원본이 이미 `sources/`에 있으므로 **파일 반입이 첫 번째 행동**), `parse_failed`는 `['url_import']`가 기본. (**S16**: 이 기본값 서술은 **fetch 잡 기준** — **convert 잡(파일·URL 반입)에서 발생한 `unsupported_format`·`parse_failed`는 빈 배열**, 실패한 경로 자신을 대안으로 제시하지 않는다 — §4.18 ⑥.) 프론트는 **아는 값만 버튼으로 렌더하고 모르는 값은 무시**한다(전방 호환). CLI 429의 `result` 문자열에서 한도 종류·리셋 시각을 파싱한다.
- **`invalid_output`(S13 — F40-④, 잘못된 안내의 교정)**: LLM 출력이 완결된 JSON이 아닐 때(대개 문항이 많아 출력 상한에서 **잘림**) 지금은 `kind:'other'` + "잠시 후 다시 시도하세요"로 안내되는데, **같은 파일로 재시도하면 같은 실패**라 LLM 비용만 반복 소모된다. → 전용 kind로 분류하고 message "LLM 응답이 완결된 JSON이 아닙니다 — 출력이 중간에 잘렸을 수 있습니다"(비잘림이면 "올바른 JSON이 아닙니다"), action은 **잡 종류별**로 — 반입(convert·fetch)은 "원본을 과목·회차 단위로 나눠 올려 다시 변환해 보세요", 재생성(F30)은 "재생성 요청(사유)을 더 짧고 구체적으로 적어 다시 시도해 보세요". **엔진 교체는 권하지 않는다(S13 구현 확정)** — `API_MAX_OUTPUT_TOKENS`가 CLI·API 공통 상한이라 엔진을 바꿔도 잘림은 그대로이고, `fallback_available=false`라 [API로 재시도] 버튼도 뜨지 않는다(문구가 없는 버튼을 가리키지 않게 한다). **원문(잘린 출력·raw)은 응답에 싣지 않는다**(§4.11 원칙 — 로그에만). **서버측 PDF 분할은 하지 않는다**(라이브러리 의존 금지 — §4.13 비지원 포맷 정책과 같은 원칙).
- **한도 기억**: 최근 429의 `{kind, resets_at}`을 settings `llm.last_limit`에 기록 — status 응답에 포함하고, 리셋 전 변환 시도 시 실행 전에 경고(폴백 정책 적용). 리셋 시각 경과 시 자동 무효화.
- CLI 로그인은 앱이 대행 불가(대화형) — status의 `logged_in:false`일 때 프론트가 "터미널에서 `claude` 실행해 로그인" 안내 + [다시 확인] 재진단.
- **잡 진행 가시화(S8 — "마냥 기다리다 새로고침" 방지)**: convert/regenerate 잡 상태 응답에 `progress` 추가 —
  `{phase: 'downloading'|'preparing'|'llm_running'|'parsing'|'preview_building', detail?, elapsed_ms, last_activity_at, usage?: {input_tokens, output_tokens, cost_usd?}, eta_ms?}`.
  - CLI는 `--output-format stream-json`으로 실행해 스트림 이벤트에서 **활동 신호와 누적 usage를 실시간 파싱** → 잡 상태에 반영(API 엔진은 SDK 스트리밍 동일). `last_activity_at`이 진짜 심장박동 — "살아있음"을 보증한다.
  - `eta_ms`는 **대략치**: 과거 완료 잡들의 (파일 크기→소요 시간) 이동 평균으로 추정, 표본 없으면 생략. 정확성보다 "감"이 목적.
  - 프론트: 단계 스텝 표시 + 경과 시간 + 토큰/예상 비용 라이브 카운터 + 대략 ETA + **"새로고침해도 작업은 서버에서 계속됩니다"** 안내(폴링은 새로고침 후 job_id로 재개 — 기존 계약 그대로).
- `home.layout`(S7, F31) 규격 — **새 API·DDL 없음**, settings GET/PUT 재사용:
  ```json
  { "columns": "auto",
    "widgets": [ { "id": "continue", "visible": true, "order": 0, "col": 0 } ] }
  ```
  - `columns`: `'auto' | 1 | 2 | 3`. `widgets[].id`: §5.1 위젯 레지스트리 9종. `col`: 다열일 때 열 배정(0부터, 생략 시 0).
  - 전방 호환: 서버는 값을 검증 없이 문자열로 저장(키-값 원칙 유지). 프론트가 파싱 시 **알 수 없는 id 무시, 누락 id는 표시 상태로 기본 순서상 제자리에 보충**, 키 부재 = 기본 레이아웃. **← `[S79]`(FB-65 — 편성 2026-12-20 · Design v2.04 · 착수 전 · 종전 "마지막 순서" 번복: 새 카드가 홈 맨 아래로 밀림)**: 자리 = 앞선 레지스트리 위젯 중 이미 들어 있는 가장 가까운 것 바로 뒤 · 없으면 맨 앞. `col` = 저장된 보이는 위젯의 `col`이 전부 같으면 그 값(없으면 0 — 자동 분배 유지) · 섞여 있으면 바로 앞 위젯의 `col` · 맨 앞이면 0. 저장값 자동 재기록 0(편집 [완료] 때만). DDL 0 · API 0.
  - 서버 저장이므로 홈 레이아웃은 **전 기기 공통**. (기기별 선호인 사이드바 접힘·테마는 localStorage — §5 도입부·§6.)


**S42 추기 (2026-08-28 — 분류 제안 정합성. `stage-42-import-bugfix.plan.md` B4)**

- `category_path` 고정 지시는 `prompts/taxonomy.md`의 "기출 = 회차·과목 2경로" 규칙보다 **우선**한다고 프롬프트에 명기한다(종전에는 두 지시가 충돌해 항목별로 비결정적으로 따랐다). `prompts/taxonomy.md`는 convert·fetch 프롬프트에 **"부속 분류 정책" 절로 첨부**된다(종전 "단일 출처" 선언만 있고 미첨부).
- LLM이 낸 `suggest_categories` 경로는 사용자 `category_path`와 **같은 규칙(5단·60자·빈 세그먼트 금지)** 으로 검증하되 **관대 정규화**를 먼저 적용한다: `>`·`＞`·`»`·`≫`·`\`·`::` → `/`, 세그먼트 strip·NFC. 규칙 위반 경로는 **그 경로만 버린다**(항목 error 아님). commit의 `approve_categories` 문자열(사용자 승인·직접 입력 경로)도 같은 관대 정규화를 거치며 위반분은 **메시지 없이 버려진다**(프론트 `categoryPathError` 선검증이 1차 방어). 기존 분류와의 매칭은 NFC·strip·대소문자 무시(생성 시 저장 이름은 정규화·strip 원문).

### 4.12 일상 다듬기 (S9 — F36 · F37 · F38 + M6 이월 2건)

**신규·확장 엔드포인트**

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/srs/summary` | `{today_due, tomorrow_due}` — today_due = 오늘 큐 잔여 수, tomorrow_due = 내일까지 due인 카드 수(오늘 미소화 이월 포함). 둘 다 `srs.daily_limit` 상한 규칙 동일 적용. 용처: 복습 완료 화면 "내일 N개 예정"(F36-③), 홈 daily_start 위젯(F36-①) | S9 |
| `GET /api/dashboard` 확장 | 응답에 `today_review_minutes` 추가 — **대략치**: 큐 잔여 수 × 최근 30일 문항 풀이 시간 중앙값(표본 없으면 60초/문항). 분 환산은 **올림**, 큐>0이면 최소 1분(0분 표기 방지 — S9 검토 반영). daily_start 분량 예고용("복습 12 + Ch.3 이어하기 · 예상 25분") | S9 확장 |
| `GET /api/categories/tree?pipeline=1` | F37: 노드별 `stage_progress {concept:{done,total}, question:{done,total}, past_question:{done,total}}` 추가 — **노드+하위 트리 전체** 집계(§4.6 deep 원칙, 임의 깊이). 파라미터 없으면 기존 응답 그대로(불변). 커리큘럼 3단 진도·개수 칩의 데이터 원천 — **단일 패스 집계**(노드별 재귀 쿼리 금지) | S9 확장 |
| `GET /api/categories/{id}/study-track` 확장 | `deep=1`(하위 트리 문서 포함 — 정렬: 트리 순회(분류 sort_order) → 링크 sort_order) · `types=concept,question`(타입 필터). F37 개념 트랙 = `deep=1&types=concept,question`(인터리브 유지, 기출 제외) | S9 확장 |
| `POST /api/quiz/session` 확장 | `types` 파라미터(예: `["question"]`, `["past_question"]`) — 기존 mode·범위(하위 포함)와 교집합. F37 단계 ②③의 출제 경로. **채점·트랜잭션 불변 규칙 그대로**(정답·해설 미포함) | S9 확장 |
| `GET /api/tags` 확장 | item에 `rule_count` 추가 — 이 태그를 tag_query에서 참조하는 규칙 수(태그 관리자 "규칙 사용" 배지) | S9 확장 |
| `PATCH /api/tags/{id}` | `{name}` 이름 변경 — `document_tags`가 tag_id 참조이므로 UPDATE 한 번으로 전 문서 일괄 반영. 정규화(공백 제거·소문자) 후 기존 태그와 중복이면 409 + "병합을 사용하세요" 안내 | S9 |
| `DELETE /api/tags/{id}` | **미사용 태그만**(doc_count=0 · 규칙 미참조). 사용 중이면 409 — 정리는 병합으로 유도 | S9 |
| `GET /api/tags/similar` | 유사(오타 의심) 태그 쌍: `[{a:{id,name,doc_count}, b:{id,name,doc_count}, reason:'space'\|'case'\|'edit1'}]` — 정규화(공백 제거·소문자) 동일 또는 편집거리 1 이내. 개인 규모(태그 수백 개)이므로 O(n²) 전수 비교로 충분 — 인덱스·캐시 없음(YAGNI) | S9 |

**F37 stage_progress 판정 규칙 (DDL 없음 — 전부 파생값)**
- 집계 모수는 하위 트리 내 **고유 문서 기준(distinct document)** — 한 문서가 같은 서브트리의 여러 분류에 연결돼도 1개로 센다(이중 계산 금지).
- `concept` done = `study_progress.status='done'`(문서가 연결된 분류 기준 — 서브트리 내 어느 링크에서든 done이면 done, 하위 트리 합산).
- `question`·`past_question` done = **해당 문서에 활성 attempt 1회 이상**(정오 무관 — "풀었다"가 완료. 어느 화면에서 풀었든 인정).
- `flashcard`는 집계 제외. 단계 재개는 저장하지 않는다 — **next_stage = 첫 미완료 단계**를 프론트가 stage_progress에서 파생(개념 미완→개념, 개념 완료·문제 미완→문제, …, 전부 완료→done).

**F36 중 API가 필요 없는 것 (명시)**
- ⑤ 틀린이유 원탭: attempts 응답의 `review_note_id`로 기존 `PATCH /api/review-notes/{id}` 재사용.
- ⑧ 플래시카드 undo 1회: **판정 전송 지연** 방식 — 판정을 다음 카드 진입 시(마지막 카드는 세션 종료 시) 확정 전송, undo = 미전송 취소. 새 API·서버 롤백 없음(SM-2 오염 원천 차단).
- ⑥⑨는 settings 키 추가만: `quiz.auto_advance`(`'on'|'off'`, 기본 off — 정답 시 1.5초 자동 다음, 오답은 항상 정지) · `study.font_scale`(`'small'|'default'|'large'`, 기본 default — 문서 상세·학습 모드 본문 공통).
- F37 커리큘럼 내 문서 작성·수정: **새 API 없음** — documents POST/PATCH + links(§4.2) 재사용.

**M6 이월 ① — 검색 한국어 recall (trigram)**
- `GET /api/search` **요청·응답 계약 불변** — 내부 개선만. `documents_fts`를 `tokenize='trigram'`으로 재구축(Alembic: DROP → CREATE + 동기화 트리거 재생성 + 백필) → "제3정규형" 본문이 "정규형" 질의에 매칭(부분어 recall).
- 제약: trigram은 3자 미만 토큰 매칭 불가 — 질의 토큰 중 **3자 이상만 MATCH에 사용**, 전 토큰이 2자 이하면 `title/content LIKE` 폴백(최신순 정렬, 스니펫은 단순 발췌). answer 미인덱싱 원칙(불변 규칙 1) 유지.
- **→ [S74] 개정(편성 2026-12-10 → 구현 실측 확정 2026-12-10)**: 2자 이하 토큰은 버리지 않고 LIKE 후필터(토큰 간 AND) · LIKE 폴백 = 토큰별 AND + `explanation` 포함 — 정본 = §4.9 "검색 recall 규칙 [S74]".

**M6 이월 ② — 백업 복원 후 재시작 UX**
- API 계약 불변. `POST /api/backups/{id}/restore` 성공 직후 서버가 **SQLAlchemy `engine.dispose()`로 커넥션 풀 폐기**(이후 요청은 복원본으로 새 커넥션) + 복원본 대상 검증 쿼리 1회.
- 프론트: 복원 성공 시 **강제 리로드 모달**("복원 완료 — 앱을 다시 불러옵니다") → 확인 시 쿼리 캐시 폐기 + `location.reload()`. 모달에 "이상 동작 시 서버를 재시작하세요" 안내 유지(닫기 없이 리로드만 — stale 화면 조작 차단).

### 4.13 콘텐츠·동기 (S10 — F35 2단계 + F26 · S12 — 어댑터 3호 cbtbank·날짜 키 병합 · **S13** — 사설 어댑터(comcbt·cbtbank) 제거로 단일 어댑터화 · **S14** — qnet 공식 오픈API 실가동)

> **단계 구분(계획서 v0.17 재편)**: **S13 = 제거·단순화만**(제거 후 등록 어댑터 = qnet **스텁 1개**, `available:false` — 사이트 반입 탭은 "준비 중"). **S14 = qnet 오픈API 실가동**(서비스키·목록·상세·첨부). 아래 표·규칙에서 `S14` 태그가 붙은 항목은 **S13에서 구현하지 않는다** — 계약은 확정돼 있고 착수 시점만 뒤로 미뤘다(실측상 필기·필답형 미수록 → 후순위, 계획서 §14 F35-3 "실측 확정 사항").

**원칙(강제)**: 신규는 **수집기(어댑터)뿐** — LLM 정리·진행 가시화·미리보기·중복 감지·분류 자동 생성·승인 반입은 전부 기존 convert 잡 큐(§4.10·§4.11)와 import preview/commit(§4.3)을 재사용한다. **새 테이블·컬럼 없음**(근거는 계획서 §14 F35·F26 명세).

**S13 어댑터 구성 원칙(강제)**: 수집 대상은 **공식 오픈API 등 공개 배포가 허용된 경로만**이다 — 사설 사이트의 DOM을 겨냥한 어댑터는 두지 않는다(comcbt·cbtbank 제거, 근거·트레이드오프·기각 대안은 계획서 §14 F35-2 "제거 이력"이 단일 출처). **S13 이후 등록 어댑터는 `qnet` 하나** — 따라서 **어댑터 간 병합·우선순위 채택·대안 어댑터 재시도는 존재하지 않는다.** 단, **API 계약(응답 형태)은 유지한다**(아래 표의 "계약 안정성" 주석) — 프론트 변경 최소화 + 향후 공식 API 어댑터 추가 여지.

**신규·확장 엔드포인트**

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/fetch/adapters` | 등록 어댑터 목록 `[{id, name, priority, available, notice}]` — **S13: 원소 1개(`id:'qnet'`, `priority:1`) 고정**. **계약 안정성 결정(2026-07-27): 배열 구조를 유지한다** — ① 프론트는 이미 목록을 일반 렌더(어댑터별 분기 없음)라 단일 객체로 바꾸면 오히려 프론트 수정이 필요하고, ② 공식 오픈API를 제공하는 다른 기관 어댑터가 추가될 여지를 열어두며, ③ registry·라우터 구조를 그대로 둘 수 있다(제거 범위를 최소화). `priority` 필드도 유지(값 1 고정 — 정렬 의미만 남고 채택 경쟁은 없음). `notice` = 이용 고지 문구(개인 학습 전용·재배포 금지 + **커버리지 한계**: 실기 공개문제 위주, 필기 기출은 URL·파일 반입 안내). `available:false` = 서비스키 미등록·접속 불가 진단 시(**S13 종료 시점 = 스텁이라 항상 false + "준비 중" 안내**). **S14(구현 확정 — 예고대로)**: qnet 항목에 `key_registered`(bool)·`key_suffix?`(마지막 4자리) 추가 — `available` = **서비스키 등록 여부 반영**(미등록 시 false + notice "공공데이터포털 서비스키 등록 필요 — 설정 > 데이터". 기존 스텁 응답의 상위 호환 — 프론트 분기 불요). notice의 **커버리지 한계 문구는 S14에서 실측 기준으로 확정**("실기 작업형·도면 위주 — 필기·필답형은 파일·URL 반입") | S10·S13·S14 |
| `GET /api/fetch/certs?q=` | 자격증 검색 — 등록 어댑터 전체에 질의 후 **정규화 이름(공백 제거)으로 병합**: `[{name, sources: [{adapter, cert_ref}]}]`(S13: 어댑터가 하나이므로 `sources`는 항상 1건 — **응답 형태 유지**, 이름 정규화·중복 제거 로직은 남는다). 결과는 서버 메모리 캐시(TTL 24h — 반복 호출·쿼터 절약) | S10 |
| `POST /api/fetch/exams` | `{sources: [{adapter, cert_ref}], include_notices?: bool}` → **회차 목록**: `[{exam_key, label, adapter, exam_ref, also_on: [], refs, question_count?, imported, estimate, is_notice}]`. **S14 안내문 토글**: `include_notices`(기본 **false**)면 **안내문 게시물을 목록에서 뺀다**(조용한 삭제 아님 — 하단 "안내문 N건 보기" 토글이 `true`로 같은 요청을 다시 보낸다). 응답 항목의 **`is_notice`(bool, 기본 false)** 로 어느 항목이 안내문인지 표시 — `false`일 때는 항상 `is_notice:false`만 온다. **판정은 제목 텍스트만 사용하고 목록·판정 모두 같은 24h 캐시에서 파생되므로 토글에 드는 추가 API 호출은 0건**(상세 조회로 판별하지 않는다 — 쿼터 소모). **`exam_ref` = 어댑터 기준 회차 참조 — `fetch/import`에 `{adapter, cert_ref, exam_ref}`로 그대로 전달하는 계약**(certs의 `cert_ref`와 대응). **S13 단순화**: 어댑터가 하나이므로 **어댑터 간 병합·priority 채택 경쟁이 없다** — `also_on`은 **항상 빈 배열**, `refs`는 `{qnet: exam_ref}` 단일 항목(둘 다 **필드는 유지** — 프론트 렌더 코드 불변). `exam_key` = 어댑터가 산출한 회차 키. **S14에서 3형태로 확정**(실측 분포 date 1 / year 32 / unknown 271 — 목록 304건 기준): ① `'YYYY-N'`(회차 번호 확인 — 원칙) 또는 `'YYYY-MM-DD'`(제목에 날짜) → **폴더명 파생 가능** ② **`'YYYY'`(연도만 확인 — 예 "(2026년도)")** → **폴더명을 파생하지 않는다. 회차를 창작하지 않기 위함**(정렬에만 연도 사용) ③ `'qnet-{artlSeq}'`(연도조차 못 읽음) → 라벨 그대로 단독 항목. **②③은 `imported`가 항상 false이고 분류 경로를 만들지 않는다** — 반입 후 사용자가 직접 분류한다(추측 금지). `imported` = 해당 회차 분류 경로 존재 여부(파생 — 저장 안 함, 키→폴더명 파생 함수는 convert 분류 경로와 단일 공유. **파생 불가 키는 경로를 만들 수 없으므로 판정 자체가 false**). `estimate` = 예상 LLM 사용량(아래) | S10·S13·S14 |
| `POST /api/fetch/import` | `{adapter, cert_ref, exam_ref, exam_key?}` — **한 번에 1회차**(배치 없음). **`exam_key?`** = `fetch/exams`가 반환한 키를 그대로 되돌려 보내는 파라미터 — 서버가 수집 결과(FetchedExam/FetchedFile)의 exam_key를 이 값으로 덮어써 목록 표기·분류 경로·imported 판정을 일치시킨다. **S13: 단일 어댑터에서는 목록 키와 수집 키가 같아 사실상 항등 전달이지만, 계약·프론트 호출 형태를 유지하기 위해 파라미터를 남긴다**(미지정 시 어댑터 자체 키 — 동작 동일). **convert 잡 큐 재사용**(kind=`'fetch'`, 동시 1개, engine 파라미터·폴백 정책 §4.11 그대로) → `{job_id}`. 진행·결과 조회는 기존 `GET /api/convert/{job_id}` — `progress.phase`에 `'fetching'`(사이트 수집·이미지 다운로드) 신설, 완료 시 `result_preview_id`로 기존 반입 위저드 미리보기에 합류 | S10·S12 |
| `POST /api/fetch/qnet-key` | `{key}` — 큐넷 오픈API **서비스키 등록**(F34 `llm/api-key` 계약 미러): **즉석 검증**(getOpenQstList `numOfRows=1` 호출 — 에러 30/31이면 실패 사유 반환) 성공 시에만 저장. 저장처는 루트 `secrets.json`의 `qnet_service_key`(**DB/settings 금지** — 백업(F27)·git 제외, anthropic 키와 파일 공유 — 병합 저장으로 상호 훼손 금지). 응답 `{key_suffix}`만 — **원문 키는 어떤 응답·로그에도 미포함**(write-only, 요청 URL 로깅 시 serviceKey 마스킹) | S14 |
| `DELETE /api/fetch/qnet-key` | 서비스키 삭제 — 이후 qnet은 `available:false` 스텁 동작으로 복귀 | S14 |
| `GET /api/stats/streak` | F26: `{current_streak, best_streak, today: {questions, minutes, goal: {questions?, minutes?}, goal_met}}` — 전부 파생값(아래 규칙). 용처: 홈 스트릭 위젯(§5.1)·복습 완료 화면(§5.7) | S10 |
| `GET /api/stats/heatmap` 확장 | 항목에 `goal_met`(bool) 추가 — **목표가 하나라도 설정된 경우에만** 채움(미설정 시 필드 생략). 기존 필드·파라미터 불변(하위 호환). 판정은 `stats/streak`와 동일 함수 공유 | S10 확장 |

**어댑터 모듈 구조 (소스별 분리 — 외부 구조 변경 시 해당 모듈만 수정)**

```
backend/services/fetchers/
├─ base.py       # 공통 인터페이스: search_certs(q) / list_exams(cert_ref)
│                #   / fetch_exam(exam_ref, on_activity) → FetchedExam(구조 추출형) 또는 FetchedFile(원본 파일형)
├─ registry.py   # 어댑터 등록·HTTP 클라이언트(SSRF 검증·리다이렉트 제한·매직 바이트)·스로틀(2초)·robots 확인·목록 캐시(TTL 24h, 프로세스 메모리)
└─ qnet.py       # 큐넷 — S10~S13은 목록 스텁(available:false). S14: 공공데이터포털 오픈API(국가자격
                 #   공개문제 조회) 목록·상세 + 첨부 다운로드(FetchedFile — 아래 S14 노트)
                 #   ※ S13에서 comcbt.py·cbtbank.py 삭제(사설 어댑터 제거 — 계획서 §14 F35-2 제거 이력)
```

- 수집 결과 2형은 **인터페이스로 유지**: **`FetchedFile`**(원본 파일 — PDF 등) = F35-1과 동일하게 convert 투입(LLM이 구조 추출) — **S14 qnet이 사용하는 경로**. **`FetchedExam`**(구조 추출형) = `{cert_name, exam_key, exam_label, questions: [{no, stem, choices, answer?, explanation?, subject?, images: []}], note?(수집 URL·어댑터 id — FetchedFile과 출처 추적 계약 동일)}` — 구조화 텍스트로 프롬프트에 투입. **S13 시점에 FetchedExam을 쓰는 어댑터는 없다**(유일한 사용자였던 cbtbank 제거) — 인터페이스·이미지 저장 분기·프롬프트 직렬화는 **삭제하지 않고 유지**한다(공식 API가 구조화 문항을 주는 경우를 위한 계약이며, 제거해도 얻는 게 없고 되살리기 비용만 크다).
- **자료구조 필드(파이썬 dataclass — DDL 아님, 기본값 None)**: `ExamEntry.exam_date?`(`YYYY-MM-DD` — S13에서 **병합 자연 키 용도는 소멸**, 라벨·정렬 보조 정보로만 남음) · `FetchedQuestion.subject?`(과목 구분 — 구조화 텍스트에 "과목:" 줄로 직렬화, LLM 지시로 **태그 제안 소재**로만 사용. 분류 경로는 회차까지 — 기존 계약 불변).
- 두 경로 모두 최종적으로 **반입 JSON 규격(계획서 §8.2)으로 LLM 정리**(해설 보강·태그·검수) 후 preview 생성. `suggest_categories`는 어댑터가 확정한 경로를 프롬프트에 **강제 지시** — 분류 자동 생성은 기존 commit의 경로 생성 재사용. **경로 3단계는 exam_key + level_hint에서 파생**: `YYYY-N` → `"자격증명/{level_hint}/YYYY년 N회"`, 날짜형 `YYYY-MM-DD` → `"자격증명/{level_hint}/YYYY년 M월 D일"`(앞자리 0 제거 — S14 qnet 공개문제는 `level_hint='실기'`가 기본). **S14 확정: `YYYY`(연도만)·`qnet-{artlSeq}`(식별 불가)는 폴더명을 파생하지 않는다** — 파생 함수가 `None`을 돌려주고, 그러면 **분류 경로 강제 지시 없이 반입**된다(회차 창작 금지 > 자동 분류 편의). **S13(F40-③)부터 이 경로 규칙은 파일·URL 반입의 `category_path`(§4.11)와도 같은 형태를 쓴다** — 수동 지정 경로는 사용자가 직접 적으므로 키→폴더명 파생을 거치지 않는다. **키→폴더명 파생 함수는 imported 판정(fetch_service)과 convert 분류 경로가 단일 공유**(불일치 금지).
- **이미지(그림 문제)**: FetchedExam 경로에서 어댑터가 다운로드(스로틀 동일 적용)해 `sources/images/`에 저장(R2 관례), content에 Markdown 링크 삽입 — 링크는 **절대 경로 `/images/{fname}`**(상대 경로는 SPA 라우트에서 깨짐 — S12 검토 실측). 서빙은 `GET /images/{filename}` — `sources/images/`를 **읽기 전용** FileResponse(파일명 정규식 검증으로 경로 탈출 차단, 부재 시 404, SPA 폴백보다 먼저 — main.py, `/manual` 전례). **원본 불변 규칙 그대로.** (S14 qnet은 PDF 첨부 경로라 이미지가 PDF에 내장 — 이 분기는 현재 사용 어댑터가 없지만 **이미 반입된 이미지의 서빙(`GET /images/{filename}`)은 계속 필요**하므로 삭제 금지: 과거 수집 이미지는 전량 보존한다.)
- **출처 추적**: `documents.source_detail` = "YYYY년 N회 M번", `sources.note`에 수집 URL·어댑터 id 기록.
- **DOM 셀렉터·페이지 구조는 이 문서에서 확정하지 않는다** — 구현 시 실측 확인(stage-10 체크리스트 명시). 설계가 확정하는 것은 인터페이스·오류 처리·예의 규칙뿐.

**구현 실측 노트 (2026-07-25 · S12 추가 2026-07-26 · **S13 정리 + S14 오픈API 실측 2026-07-27** — 추측 셀렉터 배제 원칙에 따른 확정 사항)**
- **[제거됨 — S13] comcbt(M10)·cbtbank(M12) 실측 노트**: 두 사설 어댑터는 **S13에서 코드와 함께 삭제**됐다(사설 사이트 DOM 겨냥 수집 코드의 공개 배포 중단 — 근거·트레이드오프·기각 대안은 계획서 §14 F35-2 "제거 이력"이 단일 출처). 사이트별 DOM·URL 규칙 세부는 이 문서에서 **삭제**한다(재도입 시 그대로 되살아나는 것을 막기 위함). 남길 교훈만 요약: ① 정적 HTML에 본문이 없는 사이트는 첨부 PDF 우회가 유일한 길이었고(FetchedFile), ② 구조화 HTML 사이트는 FetchedExam 경로를 처음 실사용했으며, ③ 어댑터 격리 덕에 두 어댑터의 도입·제거 모두 **fetch API 계약을 바꾸지 않았다**(R14 설계의 검증). 이미 반입된 문서·`sources/` 원본·수집 이미지는 **전량 보존**한다.
- **qnet**: robots.txt가 표준 응답이 아닌 점검 안내 HTML이며, 공개문제 카탈로그가 JS 포털이라 정적 목록을 실측할 수 없음 → `search_certs`/`list_exams`는 **빈 목록 + `available:false` 안내**로 구현(추측 셀렉터 금지). `fetch_exam`은 공개 파일 **직접 URL 한정**으로 F35-1 다운로드 경로 재사용 — **포털 구조가 확정되면 qnet.py 목록 부분만 채우면 자동 작동**(모듈 격리 원칙, R14. S13에서 오픈API로 실현).
- **qnet(S14 — 오픈API 스펙 실사본 확보 + **실호출 실측** 2026-07-27, 위 스텁의 해소 경로. **S13에서는 스텁 유지**)**: ※ **실측 확정 사항(numOfRows 50 상한/930 · 목록 304건 중 메타 전 필드 빈값 43건 · 첨부 PDF14·ZIP4·HWP0 · 필기·필답형 미수록(품질경영기사 `totalCount 0`) · 제목 형식 불규칙 + 안내문 게시물 혼입)은 **계획서 §14 F35-3 "실측 확정 사항"이 단일 출처**이며, 구현 규칙은 `stage-14-qnet-openapi.plan.md` 체크리스트에 있다. 아래 계약은 그 전제 위에서 읽는다. 공공데이터포털 **"국가자격 공개문제 조회 서비스"** `http://apis.data.go.kr/B490007/openQst`(REST GET, `serviceKey` 쿼리 인증, `dataFormat` XML/JSON) — 포털 역설계 없이 공식 계약으로 목록·상세를 채운다(계획서 §14 F35-3). `getOpenQstList`(필수 serviceKey·**`numOfRows` — 실측 상한 50 고정**(초과 시 `resultCode 930`)·pageNo(전체 순회 7페이지 내외)·dataFormat·`qualgbCd` — **T(국가기술자격)만 사용**, 선택 `jmNm` 종목명 검색) → items: `artlSeq`(게시물 ID)·title·regDttm·seriesCd/Nm·jmCd/jmNm + totalCount. `getOpenQst`(상세 — qualgbCd·artlSeq) → title·contents(HTML clob — **사용하지 않음**, 첨부가 정본)·`fileList[]{fileNm, fileSn, fileUrl}`. **cert_ref = jmCd, exam_ref = artlSeq**(어댑터 내부 의미 — 계약상 불투명 값, S10의 직접 URL exam_ref는 목록 스텁이라 발급 이력 없음 → 하위 호환 부담 없음). exam_key는 게시물 제목에서 연도·회차 파싱(**실측 표본 5종이 계획서 §14 F35-3에 고정돼 있다 — 접두어 `[공개문제]`/`[문제공개]`/없음, 괄호 안 `YYYYMMDD`/`YYYY년도`/없음. 표본 밖 형식을 추측하지 말 것**, 식별 불가 게시물은 **라벨 그대로 단독 항목**으로 노출하고 분류 경로는 회차 폴더를 만들 수 없으므로 사용자 확인에 맡긴다), 실기 공개문제는 `level_hint='실기'`. **`fileUrl`은 JWT 토큰 URL·유효 1시간(에러 941)** — 상세 조회와 다운로드를 같은 잡에서 즉시 연속 수행(목록·캐시에 fileUrl 저장 금지). 파일 호스트 `openapi.hrdkorea.or.kr`·API 호스트 `apis.data.go.kr` SSRF 허용 목록 추가(사설/루프백 차단·50MB 상한·2초 스로틀 유지 — 30 TPS 대비 과잉 여유지만 일관성 유지). **HWP 정책·커버리지 한계(실기 위주 — 필기 CBT 기출 비공개)·쿼터(일 1,000건, 24h 캐시로 절약)는 계획서 §14 F35-3이 단일 출처.** 오픈API 에러코드(22 쿼터 초과·30/31 키 오류·941 토큰 만료)는 사람 말 매핑(원문 XML/JSON 노출 금지).
- **qnet(S14 — 구현 완료 확정 사항, 2026-07-27. 위 계약이 실제로 어떻게 굳었는지)**:
  1. **전 목록 실측 재확인**: `numOfRows=50` × **7페이지 = 304건**, **930 에러 0건**. 종목 버킷 **241개**. 메타 전 필드 빈값 **42건**(지시서 실측 시점 43건 — 데이터 갱신분) — **가짜 종목 0건**이고 **제목 검색으로 노출되며 반입까지 가능**하다. 이 경로의 `cert_ref`는 `title:…` 형태이고 **분류 경로 자동 생성은 하지 않는다**(종목명을 모르므로 폴더 최상단을 지어낼 수 없다). 안내문 게시물 **15건**은 기본 숨김(`include_notices=true`로만 노출).
  2. **"검색 결과 0건"은 오류가 아니다**: "품질경영기사" 검색 = **HTTP 200 + 빈 배열**(실측). 커버리지 한계 문구는 어댑터 `notice`에 **고정 노출**하고, 0건 화면은 그 notice와 같은 취지로 안내한다. **이 정상 0건과 상류 실패(쿼터·키 오류)를 구분하기 위해 후자는 502로 나간다** — §3 상류 실패 규약.
  3. **성공 소표기 = `notes`**: pdf+zip 동시 보유 게시물은 PDF를 대표로 삼고 ZIP도 `sources/`에 저장한 뒤 `notes`에 완성된 한국어 문장 1건을 담는다(§4.10). 프론트는 나열만 한다.
  4. **검증 상태(정직하게 기록)**: ① **첨부 다운로드 이후 convert→미리보기 구간은 S14 검토(2026-07-27) 라이브 반입으로 완결 확인 — 해소.** 봉제기능사(artlSeq 5253924) 반입 잡이 `fetching→…→preview_building`을 거쳐 done, 미리보기·`suggest_categories` 생성(상세 조회·첨부 다운로드가 같은 잡에서 LLM 이전 연속 수행됨도 확인). ② **941(fileUrl 토큰 만료) 재시도 경로는 실제 발생을 재현하지 못했다**(코드 경로·단위 테스트만 — 상세 재조회 1회 재시도. 다음 실사용에서 확인).
  5. **알려진 한계**: 안내문 판정은 **접두어 없는 게시물 한정**이라 `[공개문제] …관련 안내`처럼 **접두어가 붙은 안내성 게시물은 목록에 남는다**. 실측상 이런 게시물은 전부 ZIP 전용이라 반입 시 `unsupported_format` 안내로 귀결된다(원본은 저장됨) — 제목 규칙을 더 공격적으로 넓히면 진짜 공개문제를 숨길 위험이 커서 **현 판정 범위를 유지**한다.

**수집 예의 — 강제 조항 (위반 구현 금지)**
0. **대상 제한(S13 신설)**: 어댑터는 **공식 오픈API 등 공개 배포가 허용된 경로만** 대상으로 한다 — 사설 사이트 DOM을 겨냥한 수집기는 추가하지 않는다(계획서 §14 F35-2 제거 이력). 대상 은닉(도메인 난독화 등)은 **금지** — 은닉은 정당성을 만들지 못한다(기각된 대안).
1. **robots.txt 존중**: 수집 전 확인(캐시 24h), 비허용 경로는 `available:false`·수집 거부 + URL 반입(F35-1) 대안 안내.
2. **요청 간격**: 사이트별 **최소 2초**(전역 스로틀 — 목록·문항·이미지 요청 전부 포함), 오류 시 지수 백오프. 병렬 요청 금지(잡 큐 동시 1개와 일관).
3. **User-Agent 명시**: `StudyHub-Personal/1.0` (F35-1 관례 유지).
4. **개인 학습 전용·재배포 금지**: 실행 전 확인 스텝(§5.9)에 고지 문구 고정 노출. 내보내기·공유 기능에 수집물 예외 취급 없음(재배포 기능 자체를 만들지 않음).
5. **로그인/CAPTCHA 필요 사이트는 범위 외** — 우회 코드 금지.
6. **실행 전 예상 LLM 사용량 안내 필수**: `estimate = {questions_assumed(문항 수 — 목록에서 미상이면 60 가정 표기), approx_input_tokens(최근 완료 convert 잡의 문항당 평균 토큰 이동 평균 — 표본 없으면 문항당 600토큰 가정), assumed(bool — 가정치 여부)}`. §4.11 한도 기억 경고와 함께 확인 스텝에서 표시.

**회차 목록 구성 (S13 재작성 — 단일 어댑터. M10~M12의 다중 어댑터 병합 규칙은 폐지)**
- **어댑터 간 병합·우선순위 채택·대안 어댑터 재시도 없음.** `fetch/exams`는 qnet이 돌려준 회차 목록을 그대로 항목화한다 — `adapter:'qnet'`, `also_on: []`(항상 빈 배열), `refs: {qnet: exam_ref}`. 우선순위(priority) 필드는 형태 유지용이며 채택 경쟁에 쓰이지 않는다.
  - *폐지된 규칙(참고 — 되살리지 말 것)*: 시험 날짜(`exam_date`) 자연 키 병합 · 대표 exam_key 선정(회차 번호 보유 키 우선) · priority 최소 채택(qnet>cbtbank>comcbt) · `level_hint` 동일 항목끼리만 병합. 전부 **어댑터가 둘 이상일 때만 의미**가 있었고, 사설 어댑터 제거(계획서 §14 F35-2)로 근거가 사라졌다.
- **exam_key 형식과 폴더명 파생은 유지**: `YYYY-N` → "YYYY년 N회", 날짜형 `YYYY-MM-DD` → "YYYY년 M월 D일"(회차 번호 미상 폴백). **S14 추가 2형태(`YYYY`·`qnet-{artlSeq}`)는 폴더명 미파생**(위 §4.13 exams 행) — 정렬은 연도 튜플, 식별 불가는 목록 맨 아래(안정 정렬로 원래 순서 유지). **키→폴더명 파생 함수는 `imported` 판정(fetch_service)과 convert 분류 경로가 단일 공유**(불일치 금지 — 이 규칙은 변경 없음).
- **정렬**: 최신 회차 우선 — 문자열 정렬이 아니라 (연도, 월, 일/회차) **수치 튜플**로 비교한다(`YYYY-N`·`YYYY-MM-DD` 혼재 대응 — S12 검토 지적, 단일 어댑터에서도 유효하므로 유지).
- 회차 식별 불가 항목(제목에서 연도·회차를 못 읽는 게시물)은 **라벨 그대로 단독 항목**으로 노출(추측 금지 — 병합이 없으므로 "병합 불참" 개념 자체가 사라졌다).
- **S14 실측 대응 2건(계약 수준)**: ① **메타 빈값 방어** — `jmCd`/`jmNm`이 빈 문자열인 게시물(실측 304건 중 43건 — **S14 구현 시 재실측 42건**, 데이터 갱신으로 증감함)은 **종목 목록에 버킷을 만들지 않는다**(가짜 자격증 생성 금지). 대신 질의 문자열이 title에 포함되면 노출한다 — 조용히 사라지지도, 목록을 오염시키지도 않게. 빈 문자열과 `None`은 **정규화 함수 1개로 동일 취급**. ② **안내문 게시물 필터** — 공개문제가 아닌 안내·집행 공지가 섞여 있으므로 **제목 텍스트만으로** 판정해 기본 숨김 + "안내문 N건 보기" 토글로 노출(상세 조회로 판별하지 않는다 — 쿼터 소모).
- 문서 단위 중복은 별도 처리 불필요 — 기존 preview 중복 감지(제목+내용 해시, §4.3)가 그대로 작동한다.

**파싱 실패 처리 (F30 연동)**
- 회차 단위 실패(목록·응답 구조 해석 불가): 잡 실패 + `error_info {kind:'parse_failed', message:"공개문제 응답 구조가 변경되었을 수 있습니다", action: **URL 반입(F35-1)·파일 반입** 안내, fallback_available}` — 원문 HTML/XML/JSON 노출 금지(§4.11 원칙 동일). **S13: 대안 어댑터 재시도 안내는 삭제**(단일 어댑터 — 폴백은 URL·파일 반입뿐).
- **비지원 포맷(S14 — qnet 비지원 포맷 정책, 계획서 §14 F35-3)**: 첨부에 LLM 투입 가능한 PDF가 없으면 원본을 sources/에 저장한 뒤 잡을 `error_info {kind:'unsupported_format', …}`으로 종료 — **포맷별 문구 분기(실측: 실제 대상은 HWP가 아니라 ZIP)**: **ZIP** = "도면·과제 파일 묶음입니다 — 압축을 풀어 PDF/이미지를 파일 반입하세요", **HWP** = "한글에서 PDF로 변환 후 파일 반입", 그 외 = 일반 문구. PDF와 ZIP을 함께 가진 게시물은 PDF를 대표로 삼고 ZIP도 저장한다 — **조용한 스킵 금지**(목록 시점엔 포맷 미상 — fileList는 상세 전용·쿼터 소모). 쿼터·키·토큰 오류(22·30/31·941)는 각각 사람 말 메시지로 분류(941은 상세 재조회 1회 내부 재시도 후).
- 문항 단위 경미 결함(보기 누락 등): preview 오류 항목으로 표기(기존 규칙 — 커밋에서 자동 제외).
- 반입 후 발견된 내용 오류: 기존 **F30 오류 신고·재생성** 경로(§4.10) — 신고 사유 + source_detail(수집 출처)로 재생성.

**F26 목표·스트릭 파생 규칙 (DDL 없음 — 근거는 계획서 §14 F26 명세)**
- **목표 = settings 키 2개**: `goal.daily_questions` · `goal.daily_minutes`(양의 정수, 미설정·0 = 목표 없음. settings GET/PUT 재사용 — 새 API 없음).
- **활동일** = 히트맵과 동일 모수(attempts + 개념 완료(`study_progress.completed_at`)). `current_streak` = 오늘 활동 있으면 오늘 포함 연속 일수, 오늘 없으면 **어제까지의** 연속 일수(하루가 끝나기 전에 스트릭을 끊지 않는다). `best_streak` = 전체 이력 최장(전수 스캔 — 개인 규모 충분).
- **today**: `questions` = 오늘 attempts 수(정오 무관), `minutes` = 오늘 `attempts.time_spent` 합 ÷ 60 올림 — **문제 풀이 시간 기준**(개념 열람 시간은 미측정, 한계 명문화). `goal_met` = 설정된 목표 항목 **각각 모두** 충족(AND).
- **스트릭은 목표와 무관**(활동 기준) — 목표 변경이 과거 스트릭을 재해석하지 않는다. 반면 heatmap `goal_met`은 **현재 목표로 과거를 재평가**하는 파생값(목표 이력 저장 안 함 — YAGNI).

### 4.14 시험 직전 도구 (S11 — F25 실전 모의고사 + F16 D-Day 복습 강도 조절)

> **[S58](구현·검토 2026-11-10 · 실측 확정 · stage-58 §2 G)**: `POST /api/exam/session` — 한 문서가 여러 선택 과목에 속하면 **첫 과목에만 출제**(과목 간 `document_id` 중복 0 · 뒤 과목은 남은 문항으로 `count` 충원) · `POST /api/exam/submit` — `answers[]`에 같은 `document_id` 중복 = **422 `VALIDATION_ERROR`**(`detail.document_id` · 채점·기록 0). DDL 0.

**원칙(강제)**: **새 테이블·컬럼 없음** — 모의고사 리포트·이력은 전부 **attempts 파생**(mode=`'exam'` + 배치 공통 `answered_at` = 런 키), D-Day 강도 조절은 SRS **큐 구성 계층**만 손댄다(`services/sm2.py` 알고리즘·`srs_cards` 저장값(EF·interval·due_date)은 불변). 근거는 계획서 §14 F25·F16 명세.

**신규·확장 엔드포인트**

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `POST /api/exam/session` | 모의고사 구성. 요청 `{subjects: [{category_id, count?}], types?, order?: 'random'(기본)\|'sequential', time_limit_minutes?, cut?: {subject_min, pass_avg}}` — 과목 = 요청된 분류 노드(각각 **하위 트리 전체**에서 출제, §4.6 deep 원칙 — 어느 노드를 과목으로 삼을지는 화면 §5.12가 시험 노드의 직계 자식 체크리스트로 위임). 출제 자격 판정·타입 필터는 quiz_service 재사용(활성 문서·question/past_question, `types` 미지정 시 둘 다). `count` 미지정 = 해당 범위 전체(과목당 상한 200). 응답에 **정답·해설 절대 미포함**(불변 규칙 1 — quiz/session과 동일). **서버는 세션을 저장하지 않는다**(무상태 — 제출 요청이 전부 갖고 온다) | S11 |
| `POST /api/exam/submit` | **일괄 제출 채점** — 시간 종료·[제출] 시 1회 호출. 요청 `{answers: [{document_id, subject_category_id, my_answer(미응답=null), time_spent?}], cut?, elapsed_seconds?}`. 서버가 전 문항 채점(단건 attempts와 **같은 채점 코어** 공유 — 아래) 후 문항마다 attempts INSERT(mode=`'exam'`, category_id=과목 노드, **배치 공통 answered_at**) + 오답 시 오답노트 생성/재사용 + SM-2 갱신 + study_progress — **배치 전체가 한 트랜잭션**(불변 규칙 2 — 중간 실패 시 전무). 응답 = 리포트(아래 — **제출 후이므로 정답·해설 공개 허용**, attempts 단건 응답과 동일 원칙) | S11 |
| `GET /api/exam/history?limit=20` | 응시 이력 — **파생값**(attempts mode='exam'을 answered_at으로 그룹, 저장 없음). 배열 반환(페이지네이션 없음 — limit 절단, srs/today 전례). 합격 재평가는 **기본 컷(40/60) 고정**(당시 컷 미저장 — 한계는 계획서 R15) | S11 |
| `GET /api/srs/today` 확장 | F16 — D-Day 부스트 반영 큐(아래 규칙). item에 `ahead`(bool — 선행 복습 카드, D≤7에서만 등장, 기본 false) 추가. 미발동 시 기존 응답·순서 완전 불변 | S11 확장 |
| `GET /api/srs/summary` 확장 | 발동 시에만 `dday_boost` 객체 추가: `{category_id, name, exam_date, d_day, multiplier, effective_limit}` — 미발동 시 필드 생략(하위 호환, S10 `goal_met` 전례). `today_due`·`tomorrow_due`는 유효 상한 기준으로 산출 | S11 확장 |

**F25 모의고사 규칙 (전부 파생 — DDL 없음)**

- **과목 출처 = categories 트리**: 별도 "과목" 개념을 만들지 않는다. 화면(§5.12)이 시험 노드(예: "정보처리기사/필기")의 **직계 자식 체크리스트**로 과목을 고르게 하고, API는 분류 id 목록만 받는다 — 직계 자식에 과목·회차 노드가 혼재해도(F35 반입이 회차를 필기 밑에 만듦) 사용자 선택으로 해소. **회차 모의** = 회차 노드 1개만 선택(단일 과목·전체 문항·`sequential`이 화면 기본값).
- **채점 코어 공유**: attempt_service의 단건 채점(정규화 비교·평균시간/직전오답 기반 q 매핑·오답노트·진도·SM-2)을 **커밋 없는 공용 함수로 분리**해 단건(quiz)·배치(exam)가 같은 규칙을 쓴다(srs_service.apply_sm2 전례). 채점 규칙 이원화 금지. 기존 `POST /api/attempts` 동작·응답은 불변.
- **미응답(null) = 오답**: attempts 기록(is_correct=0) + 오답노트 생성(몰라서 비운 것도 복습 대상) + SM-2 q=1. 기존 정규화 채점이 빈 답을 자연히 오답 처리.
- **점수·합격 판정**: 과목 점수 = `round(100 × 정답 / 문항수)`. 과락 = 점수 < `subject_min`(기본 **40**). 총점 = 과목 점수 **단순 평균**(문항 수 가중 없음 — 국가기술자격 관례, 반올림). 합격 = 전 과목 비과락 **AND** 총점 ≥ `pass_avg`(기본 **60**).
- **합격선(cut)의 출처 = 요청 파라미터**: 기본 40/60(국가기술자격 표준)을 화면이 채워 보내고 실행 시 조정 가능 — settings 저장 없음(전 국가기술자격 공통 표준이라 기본값으로 충분, YAGNI. 시험별 컷 프리셋은 실수요 확인 후 — R15).
- **타이머 = 프론트 주도**: 개인용 로컬 앱 — 서버 검증은 과설계(방어 대상이 자기 자신). `time_limit_minutes` 미지정 시 서버가 `ceil(총 문항 × 1.5분)`(필기 관례) 계산해 응답에 에코, 카운트다운·시간 초과 자동 제출은 프론트 책임(§5.12). `elapsed_seconds`는 리포트에 기록용 에코만.
- **검증**: `subject_category_id`는 해당 문서가 그 과목 서브트리에 연결된 경우만 허용(아니면 422 VALIDATION_ERROR). 존재하지 않는 문서·비활성 문서 포함 시 422. 전 과목 출제 문항 0이면 세션 생성 422. 0문항 과목은 세션 응답에서 제외 + `warnings`.
- **attempts 기록 맥락**: `category_id` = **과목 노드**(가장 구체적 맥락 — "문서+맥락 이중 기록" 원칙 그대로). 덕분에 과목별 점수는 조회 시 category_id 그룹만으로 재계산되고, 기존 약점 분석·시험별 통계에도 그대로 합류한다. history의 시험 라벨 = 과목 노드들의 공통 부모 경로 파생(분류가 나중에 삭제되면 "(삭제된 분류)" 표기).

`exam/session` 응답 예 (items 원소 = quiz/session의 `QuizQuestionOut` 재사용 — 정답·해설 없음):
```json
{
  "time_limit_minutes": 90,
  "cut": { "subject_min": 40, "pass_avg": 60 },
  "order": "random",
  "total_count": 60,
  "warnings": [],
  "subjects": [
    { "category_id": 12, "name": "소프트웨어 설계", "requested": 20, "count": 20,
      "items": [ { "document_id": 317, "doc_no": "DOC-0317", "type": "past_question",
                   "title": "…", "content": "…", "choices": ["…","…","…","…"], "difficulty": 3 } ] }
  ]
}
```

`exam/submit` 응답(리포트) 예:
```json
{
  "taken_at": "2026-07-26T14:02:11",
  "passed": false,
  "cut": { "subject_min": 40, "pass_avg": 60 },
  "total": { "score": 58, "correct": 35, "count": 60 },
  "elapsed_seconds": 4310,
  "subjects": [
    { "category_id": 12, "name": "소프트웨어 설계", "score": 35, "correct": 7, "count": 20, "failed": true }
  ],
  "results": [
    { "document_id": 317, "subject_category_id": 12, "is_correct": false, "my_answer": "1",
      "answer": "2", "explanation": "…", "review_note_id": 88 }
  ]
}
```
- `taken_at` = 런 키(배치 공통 answered_at, ISO) — history의 그룹 키와 동일 값.
- `exam/history` item = `{taken_at, label(공통 부모 경로), passed(기본 컷 재평가), total{score, correct, count}, subjects[{category_id, name, score, failed}]}`.

**F16 D-Day 복습 강도 조절 규칙 (큐 구성 계층 — sm2.py·srs_cards 저장값 불변)**

- **발동 조건**: `settings:srs.dday_boost`(`'on'|'off'`, 기본 **on**) AND `categories.exam_date` 중 **0 ≤ d_day ≤ 14**가 존재(지난 날짜 제외). **임의 D-Day(`ddays.custom`)는 대상 아님** — 분류 서브트리가 없어 범위 우선·선행 복습이 정의되지 않는다(명문화).
- **① 유효 상한 확대**: 가장 임박한 시험의 d_day ≤ 7 → `ceil(srs.daily_limit × 2)`, 8~14 → `ceil(× 1.5)`. **큐 구성·개수 산출(dashboard `today_review`)·`srs/summary`가 같은 유효 상한 함수를 공유**(수치 불일치 금지).
- **② 임박 범위 우선**: 큐 정렬 우선순위 확장 — **미해결 오답노트(기존 1순위 유지)** > **임박 시험 서브트리 소속 카드**(문서가 해당 서브트리 분류에 연결) > 기한 초과 오래된 순. 여러 시험이 임박이면 서브트리 **합집합**이 우선 대상, 배율(①)은 최소 d_day 기준.
- **③ 선행 복습(D≤7만)**: due 도래 카드로 유효 상한이 안 차면, 임박 시험 서브트리의 `due_date > 오늘` 카드를 due 오름차순으로 남는 자리에 채운다(item `ahead:true`) — **시험 이후로 잡힌 카드를 시험 전에 한 번은 보게** 하는 장치. 저장된 due_date는 건드리지 않고, 풀이 시점에 정상 SM-2 갱신만 일어난다(Anki "review ahead"와 동일 원리).
- 시험이 지나면 발동 조건이 저절로 해제(전부 날짜 파생 — 원복 코드 불요). 미발동·토글 off 시 기존 큐와 완전 동일.

### 4.15 도움말 (S12 — F39 사용자 매뉴얼 통합)

**원칙(강제)**: `docs/manual/user-manual.html` **원본 파일이 단일 출처** — 빌드 복사·프론트 번들 포함 없음(문서 갱신 = 서버 재시작 없이 새로고침만으로 반영). **읽기 전용 서빙** — `docs/manual/`을 쓰거나 수정하는 코드는 금지(`sources/` 원본 불변 규칙과 동일 정신). DDL·저장·상태 없음.

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /manual` | `docs/manual/user-manual.html`을 `FileResponse`(`text/html; charset=utf-8`)로 서빙 — **`/api` 밖의 HTML 문서 경로**(JSON API 아님). 파일 없으면 404 — 본문은 전역 예외 처리의 §3 포맷 JSON을 따른다(별도 텍스트 포맷을 만들지 않음, 2026-07-26 검토 반영). **main.py 정적 서빙 블록에 직접 등록**(전용 라우터 과설계 — 엔드포인트 1개)하되 **SPA 폴백(catch-all)보다 먼저 매칭**되어야 한다 | S12 |

- 매뉴얼은 자기완결 HTML(인라인 CSS, 토큰 팔레트·`prefers-color-scheme` 다크 지원 내장) — **새 탭 열람이 정본 경로**(§5 공통 레이아웃·§5.11 진입점). in-app 렌더러·iframe 임베드·검색은 만들지 않는다(YAGNI — 자체 목차 보유).
- **한계 명문화**: 새 탭은 앱의 수동 테마 선택(localStorage `theme`)과 동기화하지 않는다 — 시스템 테마(`prefers-color-scheme`)만 추종(매뉴얼이 자체 지원, 허용된 한계).

### 4.16 앱 버전 확인 (배포 후 열려 있는 탭 갱신)

**문제(2026-07-26 실사용)**: 서버를 재시작하고 프론트를 새로 빌드해도 **이미 열려 있는 탭은 옛 JS를 계속 실행**한다 — 사용자가 직접 새로고침하기 전까지 화면만 구버전이고 API 호출만 새 서버로 나간다("새로고침 이후에 되고 있어"). 배포 빌드를 FastAPI가 그대로 서빙하는 구조(§1)의 필연적 결과다.

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/app-version` | `{asset}` — 서버가 지금 서빙하는 메인 번들 파일명(`dist/index.html`에서 파싱, 예 `index-BvyMTJdl.js`). dist가 없으면 `null` | S12 후속 |

- **판별 근거 = 번들 파일명 해시**: 빌드마다 파일명이 바뀌므로 별도 버전 파일·빌드 스탬프·SW 버전 관리가 필요 없다. 탭은 자기 `<script src>`에서 실행 중인 파일명을 읽어 서버 값과 비교한다.
- **동작**: 불일치 시 ① 이 서버 빌드로 아직 새로고침한 적 없으면 **자동 1회 새로고침**(sessionStorage 가드) ② 이미 새로고침했는데도 불일치가 남으면(비정상) 무한 새로고침 대신 **배너 + [새로고침] 버튼**. 점검 시점은 앱 마운트 · 창 포커스 · 60초 주기, 서버 응답 실패는 조용히 무시(다음 주기 재시도).
- **범위 밖**: 서비스 워커 버전 관리·프리캐시 목록 갱신은 건드리지 않는다(현행 network-first 유지 — 서버가 살아 있으면 항상 최신을 받고, 꺼져 있을 때만 캐시 폴백).

### 4.17 멀티 벤더 LLM 엔진 — 레지스트리·변환 신뢰 게이트 (S15 — F41. **계약 확정 2026-07-28, 착수 게이트 G3 해소분**)

> 근거: Codex CLI 격리 PoC 실측(2026-07-27, `codex_engine_test\results\SUMMARY.md` v2 — 조건부 GO)과 그 §5 요구사항 7건. **이 절은 계약 확정본이고 구현은 stage-15 잔여 게이트(G2 품질 재실험) 통과 후** — 구현 중 이 계약과 어긋나는 필요(특히 DDL)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-15 DoD 5).
> 원칙 재확인: 미리보기 승인 없는 자동 반입 금지(R7 — 아래 신뢰 게이트는 그 기계적 보강) · 오류 원문 노출 금지(`error_info` 구조화, §4.11) · 자격증명은 secrets.json/전역 홈 단일 출처(DB·settings 금지).
> (**S21 예정 — §4.23이 이 절을 개정한다**: 후보 자격 `available()`은 **`available() && enabled`**(사용자 활성 토글 — settings `llm.disabled`)로, 레지스트리 항목에는 **모델 소목록·기본값**이, status `engines[]`에는 `enabled`·모델 필드가 추가된다. 이 절 서술은 S15~S20 시점 기준으로 보존 — §4.11의 "S15 예정" 병기 관례.)

**① 엔진 레지스트리 (F34 `cli|api` 이항 가정 해체)**

- **엔진 id**: `'claude-cli' | 'claude-api' | 'codex-cli'`. 표시명: `Claude CLI` · `Claude API` · `Codex CLI`.
- **엔진 항목 인터페이스**(`llm_engine_service` 내부 레지스트리 — 코드 계약): 항목마다
  `id` · `label`(표시명) · `billing`(`'subscription'`(구독 — claude-cli·codex-cli) `| 'metered'`(종량 과금 — claude-api)) · `installable`(bool — 앱이 [설치]를 제공하는지, codex-cli만 true) ·
  `diagnose()`(설치·로그인/키 진단 — TTL 60초 캐시 관례 유지) · `invoke()`(변환 호출 — 프롬프트는 `prompts/convert.md` **벤더 중립 단일본** 공유, `_fetch_directives` 등 지시 생성기 재사용) · `classify()`(실패 원문 → `error_info` 조각 — 원문은 로그 전용) · `available()`(폴백 후보 자격 — CLI형: 설치+로그인, API형: 키 등록).
- **상태 저장 키의 일반화**: 헬스(`_ENGINE_HEALTH`)·진단 캐시·한도 기억(`llm.last_limit.engine`)은 전부 **엔진 id를 키**로 쓴다.
- **legacy 별칭 매핑(마이그레이션 없는 하위 호환)**: `'cli'→'claude-cli'` · `'api'→'claude-api'`. **읽기 시에만** 적용 — 대상은 settings `llm.priority`·`llm.last_limit.engine`, 그리고 요청 파라미터 `engine`(아래 ③). **쓰기는 항상 신 id**(설정 화면 저장·한도 기억 갱신 시 자연스럽게 신 형식으로 수렴 — 일괄 변환 스크립트·Alembic 불요).
- **`llm.priority` 규격 개정**: 신 규격 = **엔진 id 배열**(순서 = 시도 순서, 예 `["claude-cli","codex-cli","claude-api"]`). legacy 스칼라는 읽기 시 매핑 — `'cli'→["claude-cli","claude-api"]` · `'api'→["claude-api","claude-cli"]`(현행 이항 폴백 동작과 동치). 배열에 없는 등록 엔진은 **레지스트리 등록 순서대로 목록 끝에 보충**(`home.layout`처럼 누락 id를 보충하는 전방 호환 원칙 · **자리는 다르다** — 여기는 목록 끝, `home.layout`은 기본 순서상 제자리(§4.10 `[S79]`) — codex-cli가 나중에 추가돼도 기존 설정이 깨지지 않는다). 알 수 없는 id는 무시.

**② `GET /api/llm/status` 응답 확장 — 엔진 배열로 교체**

```json
{
  "engines": [
    { "id": "claude-cli", "label": "Claude CLI", "billing": "subscription", "installable": false,
      "available": true, "installed": true, "logged_in": true,
      "key_registered": null, "key_suffix": null,
      "last_success_at": "2026-07-28T09:00:00", "last_error_kind": null },
    { "id": "claude-api", "label": "Claude API", "billing": "metered", "installable": false,
      "available": false, "installed": null, "logged_in": null,
      "key_registered": false, "key_suffix": null,
      "last_success_at": null, "last_error_kind": null },
    { "id": "codex-cli", "label": "Codex CLI", "billing": "subscription", "installable": true,
      "available": false, "installed": false, "logged_in": false,
      "key_registered": null, "key_suffix": null,
      "last_success_at": null, "last_error_kind": null }
  ],
  "limit": null,
  "priority": ["claude-cli", "claude-api", "codex-cli"],
  "fallback_policy": "ask"
}
```
- 엔진별 필드는 **CLI형 = `installed`/`logged_in`, API형 = `key_registered`/`key_suffix`** 만 의미가 있고 해당 없는 쪽은 `null`(프론트는 null 필드를 렌더하지 않는다). `priority`는 위 ①의 정규화(별칭 매핑+누락 보충)를 거친 **유효 배열**을 내려준다.
- **기존 톱레벨 `cli`/`api` 필드는 제거 확정(호환 유지 안 함)** — 판단 근거(2026-07-28 소비처 전수 확인): 소비처는 `LlmEngineSection`(S15에서 레지스트리 목록 렌더로 **같은 단계에 재작성**)과 `LlmLimitBanner`(**`limit` 필드만** 사용 — 이 필드는 불변) 둘뿐이고, 프론트·백엔드는 같은 배포 단위(FastAPI가 dist 서빙)라 버전 어긋남은 열린 구탭뿐인데 그건 §4.16 자동 새로고침이 해소한다. legacy 필드를 병존시키면 그 자체가 이항 잔재(stage-15 DoD 4 "이항 분기 0건" 위반)로 남는다.
- `limit`(한도 기억 `{kind, resets_at}`)·`fallback_policy`는 계약 불변. `llm.fallback`(`auto|ask|off`)·auto의 과금 동의 UI(후보 목록에 metered 엔진이 포함되는 한 유지)도 불변.

**③ 폴백 = 우선순위 목록 (이항 분기 전수 제거)**

- **다음 후보 규칙**: 실패(또는 한도 기억 적중)한 엔진의 **priority 배열상 다음 위치부터 순서대로 첫 `available()` 엔진**. 없으면 후보 없음. `other = "api" if engine == "cli" else "cli"` 류 분기는 전수 제거 대상(`build_error_info`·`apply_remembered_limit`·`_handle_engine_failure` — DoD 4).
- `error_info.fallback_available` = **다음 후보 존재 && `llm.fallback != 'off'`** (의미 일반화, 필드명·타입 불변). **`fallback_engine?: string`(다음 후보 엔진 id) 신설** — ask 정책의 [다시 시도] 버튼이 이 id로 재요청하고, 버튼 라벨은 status `engines[].label`에서 찾는다(서버 `action` 문구도 특정 엔진명 하드코딩 대신 다음 후보 label로 완성해 내려준다).
- **요청 파라미터 `engine` 확장**(`POST /api/convert`·regenerate — §4.11): `'auto' | 엔진id`. legacy `'cli'|'api'` 값은 별칭 매핑으로 계속 수용(422 아님). `auto` = priority 배열 첫 available 엔진.

**④ codex-cli 어댑터·설치 계약**

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `POST /api/llm/engines/{id}/install` | **`installable:true` 엔진만**(현재 codex-cli — 그 외는 422). GitHub 릴리스에서 Windows x64 **단일 바이너리** 다운로드(PoC `setup_codex.py` 로직 이식) → 루트 `tools/codex/`에 격리 설치(**PATH 불변**, git·백업 제외). PATH 등 기존 설치본이 감지되면 다운로드 없이 그것을 채택. **동기 처리**(PoC 실측 4.4초 — 잡 큐 불사용, 프론트는 버튼 스피너). 응답 `{installed: true, version}`, 실패는 §3 포맷(다운로드 실패 = 502) | S15 |

- **호출**: `codex exec --json --skip-git-repo-check -C <작업디렉터리> -o <최종메시지파일>` — 최종 메시지는 **`-o` 파일이 1차**(JSONL 이벤트 스캔은 폴백 — PoC 검증에서 두 경로 산출 동일 확인, `-o`가 구현 단순).
- **진단**: `codex --version`(설치) + `codex login status` **텍스트 파싱**(`--json` 없음 — rc=0 && "logged in" 포함, PoC `check_login_status()` 이식). 자격증명은 **전역 `~/.codex` 공유**(격리 설치본도 재로그인 불필요 — PoC T1) — secrets.json에 codex 항목을 만들지 않는다.
- **오류 분류기(`classify_codex_failure`)**: 미설치/미로그인/타임아웃/기타 구조화. **429·한도 메시지 형식은 미실측**(PoC 미조우) — 실측 전에는 `kind:'other'` + "Codex 사용량 한도일 수 있습니다" 보수 안내, 실측 후 `rate_limit` 분류·한도 기억을 채운다(구현 단계 과제로 이월 — 계약은 이 문장으로 고정).

**④-2 claude-cli 설치 계약 (S42-B5 추기 — 2026-08-29. `installable` = **codex-cli·claude-cli 둘 다 true**로 개정; ② 예시의 claude-cli `installable:false`는 이 추기가 개정)**

| 메서드/경로 | 설명 |
|---|---|
| `POST /api/llm/engines/claude-cli/install` | 공식 배포 채널(`https://downloads.claude.ai/claude-code-releases` — `claude.ai/install.ps1`의 로직과 동일)에서 **`latest` → 버전 문자열 → `{version}/manifest.json`의 `platforms["win32-x64"].checksum`(sha256) → `{version}/win32-x64/claude.exe`(약 220MB)** 를 내려받아 sha256 검증 후 루트 `tools/claude/claude.exe`에 격리 설치(**PATH 불변**, git·백업 제외 — codex 관례 대칭). PATH 등 기존 설치본이 감지되면 다운로드 없이 채택. **동기 처리**(코덱스보다 큰 파일 — 이 회선 실측 4~6초(2026-08-29, 216MB)·회선에 따라 수십 초, 프론트는 스피너 + 용량 안내). 응답 `{installed: true, version}`, 실패(다운로드·체크섬 불일치) = 502 |

- **실행**: 공식 설치기의 후속 단계(`claude.exe install` — `~/.local/bin` 복사·PATH 편집·버전 디렉터리)는 **수행하지 않는다** — 단일 바이너리를 직접 실행해도 동작함을 실측(`--version` = `2.1.250 (Claude Code)` · `-p … --output-format json` 정상). Node·Git for Windows 불필요(Git 없으면 CLI가 PowerShell 폴백 — 변환 경로는 셸 도구를 쓰지 않아 무관).
- **탐색 순서**: 격리본(`tools/claude/claude.exe`) → PATH(`claude`/`claude.exe`/`claude.cmd`). 진단(`llm_engine_service`)·변환 호출(`llm_runner` — `[S71]` 포인터 정정 2026-12-09: 종전 표기 `convert_service` · stage-71에서 소멸)이 **같은 finder 1개**를 쓴다(불일치 금지).
- **로그인**: 자격증명은 전역 `~/.claude`(`.credentials.json`) 공유 — 다른 곳에서 로그인했으면 격리본도 즉시 통과(실측). 미로그인이면 **④-3(S42-B6)이 개정** — 앱이 [로그인]으로 `claude auth login` 창을 서버 PC에 띄운다(자격증명은 여전히 CLI가 관리 — 앱은 만지지 않는다). 종전 문장 "앱이 로그인을 대행하지 않는다"는 ④-3으로 대체.
- **프라이버시 고지**: 변환 원문이 `~/.claude` 세션 기록에 남는다 — 카드에 고정 노출(codex `~/.codex` 고지와 대칭).

**④-3 CLI 원클릭 온보딩 — 설치 인식·로그인 실행 (S42-B6 추기 — 2026-08-29)**

| 메서드/경로 | 설명 |
|---|---|
| `POST /api/llm/engines/{id}/login` | CLI형·installable 엔진만(그 외 422). 실행 파일 미발견 = 422(`detail.reason:'not_installed'` — 프론트는 설치 단계로 복귀). 강제 진단으로 이미 로그인 = `{status:'already_logged_in'}` · 같은 엔진의 로그인 프로세스가 살아 있음 = `{status:'in_progress'}` · 아니면 **서버 PC에 새 콘솔 창**으로 `claude auth login` / `codex login`을 띄운다(CLI가 브라우저 로그인 페이지를 스스로 연다 · 앱은 자격증명을 만지지 않는다) → `{status:'started'}`. 창을 못 열면 502. 프로세스 종료 시 서버가 진단 캐시를 무효화 |
| `GET /api/llm/status` | `engines[]` += `login_pending: bool|null`(CLI형만 — 로그인 프로세스 생존 여부. 순수 추가) |

- **탐색 순서 개정(②·④ 공통)**: 격리본(`tools/…`) → 프로세스 PATH → **레지스트리 현재 PATH(HKCU·HKLM)** → **잘 알려진 설치 폴더**(claude: `~/.local/bin`·npm 전역 bin, codex: npm 전역 bin). 근거: 실행 중인 서버의 PATH는 시작 시점에 고정돼 외부 설치기가 넣은 CLI를 못 봤고 사용자가 서버를 재시작해야 했다(실사용 보고). 공용 `services/exe_locate.py`, 캐시 없음(진단 TTL 60초가 상한).
- **화면 계약(§5.11)**: 카드 = 3단계 스테퍼 "① 설치 → ② 로그인 → ③ 완료". [설치] 성공 → `?refresh=1` 재진단 → 미로그인이면 **자동으로 login 호출** → "이 PC에 로그인 창이 열렸습니다 …" + 4초 폴링(`?refresh=1`, 최대 5분) → 로그인 확인 시 "✓ 설정 완료". 폴링은 로그인 단계에서만(평시 강제 진단 금지 원칙 유지). 한계 명시: 로그인 창·브라우저는 **서버가 실행 중인 PC**에 열린다(OAuth 콜백이 그 PC의 localhost로 오므로 폰에서는 완료 불가 — 카드에 1줄 고지).

**⑤ 변환 신뢰 게이트 — 계획서 §8.2 v1.1 개정 연동 (전 엔진 공통, R7 보강)**

> 규격 원문은 계획서 §8.2(단일 출처 — v1.1로 개정). 여기는 파이프라인 계약만 확정한다. **경로 구분이 핵심**: 아래 강제 규칙은 **LLM 변환 파이프라인(convert·fetch 잡) 산출물에만** 적용하고, **사용자가 직접 올린 반입 JSON은 기존 파일 호환을 유지**한다(사람이 만든 파일 — 검증 책임은 R7 미리보기 승인).

- **`answer_source: "original" | "solved"`** — 문제 타입(question·past_question) **필수**(변환 파이프라인 산출물 기준 — 누락 = 해당 항목 검증 오류). `prompts/convert.md`에 지시 추가("정답이 원본에 명시돼 있으면 original, 네가 풀어 채웠으면 solved"). **직접 업로드 JSON은 누락 허용 → `original` 간주**(기존 파일 무변경 통과). `solved` 항목은 preview **경고 배지 + 기본 반입 제외**(사용자가 항목별 명시 승인 시에만 포함). **DB에는 저장하지 않는다** — 반입 게이트 신호일 뿐, 승인 반입 후에는 일반 문서(DDL 0건 유지. 이력 필요가 실측되면 계획서에 먼저 확정).
- **순수 JSON 위반 = 오류**: LLM 출력에 코드펜스·전후 잡문이 섞이면 관대한 벗겨내기 없이 **`error_info.kind:'invalid_output'`**(기존 kind 재사용 — "올바른 JSON이 아닙니다" 분기, §4.11)로 실패 처리한다(PoC I1 — 규율 이완 금지). 직접 업로드 파일의 JSON 파싱 실패는 기존 오류 처리 그대로.
- **`content` 필수**: 개념·문제 타입(concept·question·past_question) 공통 — 변환 파이프라인 산출물에서 누락 = 항목 오류(PoC E4).
- **객관식 `answer` = 보기 번호만**: `choices`가 있는 문항의 `answer`는 **1-base 보기 번호 문자열**(`"1"`~`"n"`)만 허용(변환 파이프라인 — 위반 = 항목 오류). 해석 규칙: `"1"`~`"n"` 범위의 숫자 문자열은 **항상 번호로 해석**(수치형 보기의 번호/텍스트 이중 해석 제거 — PoC I2). **직접 업로드 호환**: 번호가 아닌 텍스트 answer는 choices와 **전체 문자열 일치(트림 후)** 시 해당 번호로 **서버가 정규화**해 수용, 불일치면 항목 오류(조용한 추측 매칭 금지).
- **preview 계약 추가(§4.3 연동, 순수 추가)**: 항목에 `warnings: string[]`(기본 `[]`) — 값 `'solved_answer' | 'fabrication_suspect' | 'match_unavailable'`. summary에 `warning`(경고 1개 이상 항목 수, 기본 0) 추가. 프론트는 `solved_answer`·`fabrication_suspect` 항목을 **기본 체크 해제(반입 제외)** 상태로 렌더하고, `match_unavailable`은 **배지·안내만**(기본 포함 유지 — 아래 ⑥). 모르는 warning 값은 무시(전방 호환, `alternatives` 관례).

**⑥ 원문 대조 검사 (서버측 — LLM 아님. 지문·보기 창작 검출)**

> 근거: PoC 최상위 발견 — 추출 불가 글리프를 모델이 침묵 창작으로 메운다(10문항 중 6건, 보기 전체 창작 3건). 프롬프트 규칙만으로 통제 불가가 실측 결론. 목적은 **통째 창작을 확실히 잡는 것**이지 경계 정확도가 아니다 — 개인용 규모에 맞는 단순 알고리즘으로 고정(과설계 금지).

- **적용 범위**: **변환 파이프라인(convert·fetch) preview 생성 시, 문제 타입 문항의 `content`(지문)와 `choices` 각각**. 개념 문서는 제외(요약·재구성이 본질이라 부분 일치가 성립하지 않음). 직접 업로드 JSON은 원본이 서버에 없으므로 비적용(⑤의 경로 구분과 동일 — 배지 없음).
- **원본 텍스트 소스**: 텍스트 계열 파일 = 원문 그대로 · PDF = **pypdf 추출**(+`cryptography` 의존 동봉 — 암호화 PDF, PoC 실측. requirements 반영은 구현 단계) · 이미지·추출 실패 = 아래 "대조 불가". (M16 F42의 B군 추출기가 들어오면 대조 가능 포맷이 넓어진다 — 계획서 §14 순서 관계.)
- **정규화(원본·후보 동일 적용)**: 유니코드 문자(letter)·숫자만 남기고 **공백·구두점·기호 전부 제거** + 소문자화. 원본은 잡당 1회 정규화.
- **판정 알고리즘(문자열 1건당)**: ⓐ 정규화 후 길이 <10 → **판정 생략(통과 취급)**("다음 중 옳은 것은" 류 상투구 오탐 방지) ⓑ 정규화 후보가 원본 정규화 텍스트에 **부분 문자열로 존재 → 통과** ⓒ 아니면 후보를 **길이 12의 비겹침 문자 조각**으로 분할(마지막 조각은 끝에서 12자)해 각 조각의 원본 내 존재 여부를 보고, **커버리지(존재 조각 비율) ≥ 0.6 → 통과, 미만 → 불일치**. 임계 0.6 근거: 추출 시 줄바꿈·하이픈·일부 글리프 소실은 흡수하면서 통째 창작(커버리지 ~0)은 확실히 잡는다.
- **문항 판정**: 지문·보기 중 **1건이라도 불일치 → `fabrication_suspect`**(경고 배지 + 기본 반입 제외 — ⑤).
- **"대조 불가" 판정**: 원본이 없거나, 추출 실패, 또는 **원본 정규화 텍스트가 200자 미만**(이미지 PDF·추출 붕괴) → 해당 잡의 전 문항에 `match_unavailable`. **조용한 통과 금지** — 배지 + preview 상단 안내 1줄("원본에서 텍스트를 추출하지 못해 원문 대조를 수행하지 못했습니다 — 반입 전 원본과 직접 대조하세요"). 단 **기본 반입은 유지**한다(제외하면 이미지 PDF 경로 전체가 막힌다 — 최종 방어선은 기존 그대로 R7 사람 검토).
- **단위 테스트 필수 대상**(불변 규칙 7의 예외 — sm2와 같은 급): 창작 검출(원본에 없는 보기) · `solved` 기본 제외 · 대조 불가 표시 · answer 번호 정합(stage-15 체크리스트 3·5절).

**⑦ S8 화면 변경 (§5.11 그룹 ④ — 카드 목록·온보딩)**

- **엔진 카드**: 고정 2장 → **`status.engines` 배열 렌더**(엔진 추가·제거에 프론트 코드 변경이 없어야 정상 — §4.13 어댑터 격리 원칙과 동일). 카드 내용은 필드 유무로 결정(CLI형 = 설치/로그인, API형 = 키 등록 — null 필드 미렌더).
- **우선순위 UI**: 카드의 **▲▼ 순서 버튼**으로 확정(엔진 3개에 드래그는 과설계 — stage-15 계획의 "드래그 또는 순서 선택" 중 후자 채택. S7 홈 위젯 드래그 재사용도 하지 않는다) → `llm.priority`에 **엔진 id 배열로 저장**(①).
- **(S42-B6 개정 — 2026-08-29)**: 아래 ⓑ "앱이 대화형 로그인을 대행하지 않는다"는 **④-3으로 개정** — [로그인] 버튼이 서버 PC에 `codex login` 창을 띄우고 카드가 완료를 자동 인식한다. ⓒ의 "버전" 표시는 스테퍼 개편으로 **삭제**(status에 version 필드 없음 — 설치 응답의 version만 존재) → ⓒ = 설치·로그인 상태 표시로 축약.
- **Codex 온보딩(카드 내 3단계 — 별도 라우트 없음)**: ⓐ **[설치]** = `POST /api/llm/engines/codex-cli/install`(④ — 기존 설치본 감지 시 "설치됨" 표시로 건너뜀) → ⓑ **로그인** = 진단이 `logged_in:true`면(전역 `~/.codex` 자격증명 감지) **건너뛰기**, 아니면 "터미널에서 `codex login`을 실행해 브라우저로 로그인하세요" 안내 + **[다시 확인]**(F34 CLI 카드 패턴 그대로 — 앱이 대화형 로그인을 대행하지 않는다) → ⓒ **진단 표시**(버전·로그인 상태).
- **프라이버시 고지(1줄, 온보딩 말미 고정)**: "Codex 실행 시 변환 원문이 이 PC의 `~/.codex` 로그·세션 기록에 남습니다."(PoC E2 — 비활성 설정이 공식 지원되면 적용 재검토). 색상은 토큰만(불변 규칙 5).

**DDL 변경 0건·Alembic 0건 — 재확인 근거 (2026-07-28, G3)**

- 이 절의 저장 지점 전수: **settings 키 값 형식 확장**(`llm.priority` 배열화·`llm.last_limit.engine` id화 — settings는 키-값 자유 텍스트라 DDL 무관) · **인메모리**(헬스·진단 캐시·잡 큐) · **secrets.json**(codex는 항목 자체가 없음 — 전역 홈 공유) · **preview JSON 필드**(`warnings` — 메모리 + `import/auto/` 파일) · **디스크 폴더**(`tools/codex/` 바이너리). `answer_source`·대조 결과는 **DB 미저장**(반입 게이트 신호 — 승인 반입 후에는 일반 문서). **새 테이블·컬럼·인덱스 0, Alembic 0.** 계획서 §6.2 무변경 — 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지).

### 4.18 다양한 문서 포맷 반입 — 판별·추출 계층 (S16 — F42. **계약 확정 2026-07-29, stage-16 선행 절차 D1·D2·D3 해소분**)

> 근거: 계획서 §14 F42 "실측 현황"(단일 출처) — 파일 반입에 확장자·매직 바이트 검사가 없고, API 엔진의 무조건 utf-8 디코드 폴백(`convert_service._api_content_blocks_for_file`)이 docx/xlsx 바이너리를 **mojibake로 조용히 LLM에 투입**한다. 이 절은 그 결함의 수정 계약이며, 구현 중 이 계약과 어긋나는 필요(특히 DDL)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-16 DoD 6).
> 원칙 재확인: `sources/` 원본 불변(추출 텍스트는 저장하지 않는 파생물 — R18 정신) · 미리보기 승인 없는 자동 반입 금지(R7) · 오류 원문 노출 금지 + 안내는 **서버 완성 문장**(`error_info`·`notes` — §4.10·§4.11 관례, 프론트 포맷 분기 금지) · **서버측 자동 분할 금지**(F40-④ 결정 유지). (**S23 개정 예고**: "재제안 시 근거 필요" 단서가 2026-08-04 실사례(98.9만 자 URL 반입 `too_large`)로 충족 — **F49(대용량 원본 LLM 분할 반입, 계획서 §14 F49)가 이 금지 문면을 개정**한다. 금지의 실질 3건(부분 잘림 투입 금지·서버측 PDF 파일 분할 금지(§4.11 불변)·무승인 자동 반입 금지)은 전부 계승 — 계약 정본 = **§4.25(2026-08-04 확정)**. 이 문장은 S16 시점 기준으로 보존.)

**① 지원 포맷 매트릭스 (포맷 × 경로(파일/URL) × 엔진)**

| 군 | 포맷(확장자) | 파일 반입 | URL 반입 | claude-cli | codex-cli | claude-api |
|---|---|---|---|---|---|---|
| 기존 | pdf | O | O(기존) | 파일 경로 전달(Read) | pypdf 추출 텍스트(§4.17) | base64 document 블록 |
| 기존 | 이미지 png·jpg·jpeg·gif·webp | O | O(기존) | 파일 경로 전달(Read) | 비지원(§4.17 — OCR 없음) | image 블록 |
| **A군** | md(markdown)·txt·html(htm·xhtml)·xml·**csv**(D2-④ 포함 확정) | O | O(⑦ MIME) | 판별 인코딩으로 디코드 후 **utf-8 tmp 경로 전달**(③) | 디코드 텍스트 프롬프트 삽입 | 디코드 텍스트 본문 삽입 |
| **B군** | docx·xlsx | O | O(⑦ MIME) | **추출 텍스트 프롬프트 삽입 — 3엔진 공통**(Claude Code Read도 docx/xlsx는 못 읽는다 — 경로 전달 무의미) | 좌동 | 좌동 |
| **C군** | hwp·hwpx·zip·doc·xls·판별 불가 바이너리 | **구조화 거부**(⑥) | MIME 미허용(⑦) + 다운로드 후 ② 판별에서도 거부 | — | — | — |

- A군의 html·xml은 **원문 그대로 투입**(서버측 태그 제거 파서를 추가하지 않는다 — LLM이 처리, 기존 URL 반입 경로와 동일). csv는 A군 텍스트로 직투입(xlsx 파서와 무관 — 라이브러리 0. 채택 근거는 D2-④: 파서 불요·xlsx 인접 수요·"암호 xlsx는 csv로 저장 후 반입" 폴백 경로 확보. tsv는 별도 등재하지 않고 txt로 취급).
- 반입 JSON 직접 업로드(§4.3)는 이 절의 대상이 아니다(convert 파이프라인이 아님 — 기존 계약 그대로).

**② 판별 규칙 (`phase='preparing'` — LLM 호출 전, 비용 0)**

판별 우선순위: **매직 바이트 > 내용(텍스트성·인코딩) > 확장자**. content-type은 URL 수신 허용 게이트(⑦)일 뿐 판별 근거가 아니다(사칭 방어 — S12 매직 바이트 교훈·qnet `_magic_ok` 전례).

1. **매직 바이트**: `%PDF`→pdf · PNG/JPEG/GIF/WEBP 시그니처→이미지 · **`PK\x03\x04`(zip 계열)→내부 판별** — zip 목록에 `word/document.xml` 있으면 docx, `xl/workbook.xml` 있으면 xlsx, 그 외는 C군 zip/hwpx(표준 라이브러리 `zipfile`만 사용 — 신규 의존 아님. **hwpx 판정은 내부 `mimetype == application/hwp+zip` 또는 최상위 `Contents/` 존재** — S16 구현 확정. **알려진 한계**: `Contents/` 휴리스틱만 맞은 일반 zip은 hwp 문구로 오안내될 수 있다 — C군 거부라는 결과 자체는 동일하고, 판정 강화 여부는 후속 결정(실수요 확인 시 계획서 먼저)) · **OLE CFB `D0 CF 11 E0 A1 B1 1A E1`→기본 C군**(doc·xls·hwp 구버전 계열 — 확장자로 ⑥ 문구만 분기, 확장자 미상이면 통합 문구). **예외 세칙(S16 구현·재검토 확정 2026-07-29)**: **OLE 매직 + 확장자 `.docx`/`.xlsx` = ECMA-376 암호화 OOXML로 판정**(암호 걸린 docx/xlsx는 OOXML zip이 아니라 OLE 컨테이너에 담긴다) → C군 `unsupported_format`이 아니라 **`parse_failed`**(④의 암호 파일 확정을 판별 단계에서 실현) — message "워드(docx)/엑셀(xlsx) 문서를 열 수 없습니다(암호가 걸려 있는 것으로 보입니다)" · action "원본은 sources/에 저장했습니다. 암호를 해제하거나 PDF로 저장한 뒤 다시 반입하세요."(원본 저장은 ④ 대칭 규칙 그대로).
2. **텍스트성 검사**: 선두 표본(8KB)에 널 바이트(0x00) 존재 → 바이너리 → C군 판별 불가. UTF-16(BOM 포함)은 널 바이트로 여기서 걸러진다 — **지원하지 않음**(⑥ 판별 불가 문구의 "UTF-8 텍스트로 저장" 안내로 해결).
3. **인코딩 판별(③) 성공 → A군.** **내용 판별이 정본, 확장자는 보조**(`file_type` 기록·프롬프트 라벨용) — `.docx` 이름의 실제 텍스트 파일은 텍스트로 투입되고, `.txt` 이름의 zip은 C군으로 거부된다. 확장자 미상 텍스트는 txt 취급.
4. 전부 실패 → `unsupported_format`(⑥). **판별 결과는 잡 상태에 기록**하고, 판별을 거치지 않은 바이트가 `_api_content_blocks_for_file`류 텍스트 폴백에 닿는 경로는 0이어야 한다(stage-16 DoD 2 — utf-8 강제 디코드 폴백은 판별 통과분 전용으로 격하).

**③ 인코딩 판별 (D2-② 확정)**

- 순서: **utf-8 BOM(utf-8-sig) → utf-8(strict) → cp949(strict)**. 전부 실패 = 판별 불가(C군 — ⑥ 문구). **chardet류 추론 라이브러리는 도입하지 않는다**(잠정 반대 → 확정. 3단 폴백으로 국내 실사용(utf-8·cp949)을 덮고, 확률 추측 판별은 mojibake를 다시 조용히 들여오는 경로다 — F42 라이브러리 원칙 "포맷당 1개"에도 반함).
- **CLI 엔진 경로 보정(실측 결함 예방)**: cp949로 판별된 파일은 tmp를 **utf-8로 재인코딩해 경로 전달**한다 — Claude Code Read는 utf-8 전제라 "기존대로 경로 전달"만으로는 DoD 3(cp949 무깨짐)이 성립하지 않는다. utf-8(BOM 포함) 파일은 기존대로 원본 tmp 그대로 전달(변경 최소화). `sources/` 원본은 어느 경우든 **원 바이트 그대로 불변**(재인코딩은 tmp 파생물뿐).

**④ B군 추출 계약 (D1 확정 — 파서 채택·직렬화·분리)**

- **파서 채택**: docx = **python-docx**, xlsx = **openpyxl** — 포맷당 1개(F42 원칙), requirements에 **`==` 정확 핀**(pypdf 전례 — 구체 버전은 구현 시 설치 검증 후 기록). python-docx의 lxml C 확장 의존은 **수용**한다(Windows 포함 주요 플랫폼 wheel 배포로 설치 무해 — F42 "wheel 배포 C 확장은 개별 판단" 조항 적용). **docx2txt 기각**: 표 텍스트 추출 불완전(stage-16 체크리스트 요구사항 미달)·유지보수 정체.
- **docx 직렬화**: 문단 텍스트를 문서 순서대로 + 표는 **Markdown 표**로. 수식(OMML)·이미지·텍스트박스는 소실 — **소실 요소 감지 시 잡 `notes`에 서버 완성 문장 1건**을 담는다("수식·그림은 텍스트 추출에서 제외되었습니다 — 미리보기에서 원본과 대조하세요", §4.10 notes 계약 재사용 — 새 API 0건. 소실 표시 여부는 이 문안으로 확정).
- **xlsx 직렬화(D2-③ 확정)**: **시트별 Markdown 표**(`## 시트: {이름}` 헤더 + 표 — 1행을 헤더 행으로). TSV 기각 근거: 산출물이 LLM 투입용인데 탭 구분은 셀 내 공백·탭과 구분되지 않고 열 경계 정보가 약하다 — Markdown 표는 열 구조를 명시적으로 보존하고 content·프롬프트 관례(Markdown)와 일치. 셀 내 `|`는 `\|` 이스케이프, 셀 내 줄바꿈은 공백 치환, 수식 셀은 **계산값**(openpyxl `data_only=True` — 캐시 없으면 빈 값).
- **상한(D2-③ 확정)**: 시트 **10개** · 시트당 **500행** · 행당 **50열**. 초과 시 **자르지 않고 실행 전 `too_large`로 중단**(⑤) — message에 초과 지점을 명시한다(예: "시트 'Sheet3'의 501행에서 행 상한(500)을 초과했습니다"). 부분 잘림 투입은 하지 않는다 — "일부만 변환된 회차"는 조용한 손실이고, 진짜 대용량 시트는 출력 상한 잘림(`invalid_output`)으로 비용만 태우게 된다.
- **추출 함수는 convert 전용이 아니다(M15 접점)**: 신규 **`services/doc_extract.py`**에 `extract_docx_text`·`extract_xlsx_text`(바이트 → 직렬화 텍스트, 실패는 사유를 가진 typed 예외)로 두고, convert 파이프라인과 **`source_match.extract_source_text`(원문 대조 §4.17 ⑥)가 같은 함수를 재사용**한다 — F42의 부수 효과(M15 대조 가능 포맷 확대)가 이 분리로 실현된다(source_match 쪽은 예외를 None="대조 불가"로 흡수). **분리만 한다** — 대조 로직 변경·추출 텍스트 저장·색인은 없음(과설계 금지).
- **파서 예외 = `parse_failed` 재사용 확정**(신규 kind 없음 — S10 신설 의미 "원본 구조 해석 불가"와 일치). 경계 규칙: **② 판별이 지원 포맷(docx/xlsx)으로 확정한 뒤의 추출 실패 = `parse_failed`**(암호 보호·손상·구조 위장 — message에 추정 사유, action "암호를 해제하거나 PDF로 저장한 뒤 다시 반입하세요"), **판별 자체가 미지원 = `unsupported_format`**(⑥). 파서 예외가 잡 크래시·조용한 실패가 되는 경로 0(stage-16 3절). **원본 저장은 `unsupported_format`과 대칭(2026-07-29 확정 — S16 검토 적발 해소)**: `parse_failed`로 종료할 때도 **원본을 `sources/`에 저장한 뒤 종료**한다 — 손상·암호 파일도 사용자의 원본 자료이고, 잡 tmp는 정리되므로 저장하지 않으면 서버에 남지 않는다(stage-16 DoD 2 "손상 파일은 원본 저장 + 구조화 오류" 문면과 정합). action 앞머리 "원본은 sources/에 저장했습니다." 고정도 ⑥과 동일하게 적용한다.

**⑤ 추출·디코드 텍스트 길이 상한 — `error_info.kind:'too_large'` 신설 (D2-⑥ 확정)**

- 상한: A군 디코드·B군 추출 텍스트 공통 **200,000자**(원문 문자 수 기준). 근거: 회차 단위 기출(60문항 ≈ 3~6만 자)의 3배 이상 여유 — "명백한 과대 입력"만 차단하는 보수 상한이다(실질 병목은 출력 상한 잘림 = `invalid_output`이고, 이 상한은 그 전에 **입력 쪽에서 비용 0으로** 멈추는 안전판). settings 키로 만들지 않는다(YAGNI — 값 변경은 계획서 확정 절차).
- 판정 시점: `phase='preparing'`(판별·추출·디코드 직후) — **LLM 호출 전**. xlsx 시트·행·열 상한 초과(④)도 같은 kind로 종료.
- 문구(서버 완성 문장): message "추출된 텍스트가 너무 깁니다(약 N자 — 상한 200,000자)" / action "원본을 과목·회차 단위로 나눠 개별 파일로 반입해 주세요"(F40-④ `invalid_output`의 분할 권고와 같은 계열 — **서버측 자동 분할은 하지 않는다**). `fallback_available=false`(엔진을 바꿔도 같음 — `invalid_output` 전례), `alternatives` 없음. §4.11 kind 목록에 등재 완료. (**S23 개정 예고**: F49(계획서 §14 — 2026-08-04 등재)가 too_large 초과 원본에 **다단계 사용자 개입형 분할 반입 경로**를 추가 예정 — 20만 자 상한 자체와 LLM 호출 전 비용 0 차단은 불변, 개정 확정분은 안내 문구·convert 잡 발생분 `alternatives`(신규 값 `'split_import'`)·원본 sources/ 저장뿐. 계약 정본 = **§4.25(2026-08-04 확정 — 개정 지점 전수 표)** — 이 문장은 S16 시점 기준으로 보존.)

**⑥ `unsupported_format` 포맷별 폴백 안내 — 확정 문안 (서버 완성 문장, qnet `_unsupported_message` 전례)**

거부 시에도 **원본은 `sources/`에 저장한 뒤 종료**한다(조용한 스킵 금지 — qnet과 동일 정책, stage-16 1절). action 앞머리에 "원본은 sources/에 저장했습니다." 고정, 이후 포맷별 문장:

| 판별 결과 | message | action(뒷부분) |
|---|---|---|
| hwp·hwpx | "한글(HWP) 문서는 자동 변환할 수 없습니다" | "한글에서 PDF로 저장한 뒤 다시 반입하세요." |
| zip(내부에 docx/xlsx 마커 없음) | "압축 파일(ZIP)은 자동 변환할 수 없습니다" | "압축을 풀어 PDF·이미지·문서 파일을 하나씩 반입하세요." |
| doc(OLE + 확장자 doc) | "구버전 워드(doc) 문서는 지원하지 않습니다" | "워드에서 docx로 저장한 뒤 다시 반입하세요." |
| xls(OLE + 확장자 xls) | "구버전 엑셀(xls) 문서는 지원하지 않습니다" | "엑셀에서 xlsx로 저장한 뒤 다시 반입하세요." |
| OLE(확장자 미상) | "구버전 오피스·한글 계열 문서로 보입니다" | "PDF 또는 docx/xlsx로 저장한 뒤 다시 반입하세요." |
| 판별 불가(널 바이트·인코딩 실패) | "파일 형식을 판별할 수 없습니다(지원하지 않는 바이너리 또는 인코딩)" | "PDF·이미지 또는 UTF-8 텍스트로 저장한 뒤 다시 반입하세요." |

※ **암호화 OOXML(OLE 매직 + 확장자 `.docx`/`.xlsx`)은 이 표의 대상이 아니다** — ②-1 예외 세칙에 따라 **`parse_failed`**로 종료한다(문구·원본 저장은 ②-1·④).

**`alternatives`(2026-07-29 확정 — S16 검토 적발 해소)**: **convert 잡(파일·URL 반입)에서 발생한 `unsupported_format`·`parse_failed`는 빈 배열 `[]`** — 실패한 반입 경로 자신([파일로 반입] 버튼 → 같은 화면 회귀)이나 같은 판별·파서에 다시 걸릴 경로는 대안이 아니다. 해결책은 경로 전환이 아니라 **원본 변환 후 재반입**(위 action 문구가 안내)이며, 빈 배열이면 프론트가 아무 버튼도 렌더하지 않는 기존 계약 그대로다. **fetch 잡 발생분은 기존 기본값 유지**(`['file_import','url_import']` 등 — §4.11·S14 계약 불변: 사이트 반입에는 다른 경로가 실제 대안이다). 프론트는 문구를 그대로 나열한다(포맷 분기 금지 — 렌더 코드 불변).

**⑦ URL 반입 content-type 화이트리스트 확장 (D2-⑤ 확정)**

- **추가 5종**: `application/xml`·`text/xml` → xml · `text/csv` → csv · `application/vnd.openxmlformats-officedocument.wordprocessingml.document` → docx · `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` → xlsx. (기존: pdf·html/xhtml·markdown·text/plain·이미지 4종 — 불변.)
- **`application/octet-stream`은 계속 미허용**: 내용 미상 다운로드를 전부 여는 폭 대비 실수요 미확인(YAGNI) — 필요가 실측되면 계획서에 먼저 확정. 파일 반입 폴백이 항상 살아 있다. doc/xls/hwp MIME(`application/msword`·`application/vnd.ms-excel`·`application/x-hwp` 등)도 목록에 넣지 않는다 — C군은 내려받아도 거부될 파일이므로 전송 자체를 받지 않는다(거부 문구가 지원 포맷을 안내).
- 거부 message의 "(pdf/html/이미지/md만 허용)" 문구는 지원 포맷 나열로 갱신한다(구현 시 — 서버 완성 문장 원칙 유지).
- **다운로드 성공 후에도 ② 판별 계층을 동일하게 통과**한다 — content-type은 수신 허용 게이트일 뿐 판별 근거가 아니다(매직 바이트 우선 — 사칭 방어). 50MB 상한·SSRF 검증·리다이렉트 제한은 불변.

**DDL 변경 0건·Alembic 0건 — 재확인 근거 (2026-07-29, D3)**

- 이 절의 저장 지점 전수: **tmp 파일**(판별·추출·재인코딩 파생물 — 기존 잡 정리 규칙 그대로) · **인메모리 잡 상태**(판별 결과·notes) · **`sources/` 원본 바이트**(불변 — 추출 텍스트는 저장하지 않는 파생물, R18 정신) · **requirements 의존 2건**(python-docx·openpyxl — 계획서 F42 등재). `documents.file_type`은 자유 텍스트(CHECK 없음)라 `'docx'|'xlsx'|'xml'|'csv'` 등 값 확장은 **계획서 §6.2 주석 갱신만**이다. **새 테이블·컬럼·인덱스 0, Alembic 0, 신규 엔드포인트 0**(기존 `POST /api/convert`의 수용 포맷 확장 — 계약 신설은 `error_info.kind:'too_large'` 값 1종뿐). 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지).

### 4.19 문서 상호참조·표현 UX — 임베드 해석·참조 인덱스 (S17 — F43. **계약 확정 2026-08-02, stage-17 선행 절차 D1~D3 해소분**)

> 근거: 계획서 §14 F43(단일 출처 — 결정 사항·채택하지 않은 후보). 이 절은 착수 전 결정 ①~⑦의 확정 계약이며, 구현 중 이 계약과 어긋나는 필요(특히 DDL)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-17 DoD 7).
> 원칙 재확인: **채점은 서버에서만 — 임베드 해석 응답에 answer·explanation 필드 자체가 없다**(필터링이 아니라 스키마 부재 — 불변 규칙 1) · 소프트 삭제(참조가 삭제를 막지 않는다 — 자리표시자) · 색상 하드코딩 금지(임베드 카드·접기 효과 전부 토큰) · 에러 규약 §3.

**① 레퍼런스 문법 (D1 확정 — 계획서 F43 결정 ①)**

| 문법 | 의미 | 정규식(구현 기준) |
|---|---|---|
| `![[DOC-0012]]` · `![[DOC-0012\|별칭]]` | **임베드** — 그 자리에 대상 문서 본문을 임베드 카드로 펼침(별칭은 카드 출처 배지의 표시명 대체) | `!\[\[(DOC-\d{4,})(?:\|([^\]\|]+))?\]\]` |
| `[[DOC-0012]]` · `[[DOC-0012\|별칭]]` | **링크 칩** — 문서 상세로 이동하는 버튼(임베드 안 함) | `(?<!!)\[\[(DOC-\d{4,})(?:\|([^\]\|]+))?\]\]` |
| `[[#절 제목]]` · `[[#절 제목\|별칭]]` | **같은 문서 헤딩 앵커** — 클릭 시 해당 헤딩으로 스크롤 | `\[\[#([^\]\|]+)(?:\|([^\]\|]+))?\]\]` |

- **표시명 별칭 지원 확정**(`\|` 구분 — 파서 비용이 낮고, "산술평균" 같은 자연어 표기가 실사용 핵심). 별칭은 표시 전용 — 참조 키는 항상 `doc_no`.
- **doc_no 패턴 = `DOC-\d{4,}`** — 생성 규칙 실측: `document_service._generate_doc_no()`가 `DOC-{연번:04d}`(4자리 제로 패딩, 10000 이상은 자연히 5자리+). 매칭은 문자열 정확 일치(대소문자 구분 — 소문자 `doc-` 불인정).
- 렌더(프론트)는 remark AST 기반 — 코드 블록·인라인 코드 안의 참조는 자연히 렌더되지 않는다. **서버 인덱스 파서는 본문 전체 정규식 스캔**(코드 블록 제외 없음 — 알려진 한계: 코드 블록 안 참조가 인덱스에 잡혀 사용처 집계에 +1 될 수 있으나 파생 인덱스의 과포함은 무해. 단순성 우선).
- **§8.2 반입 규격 영향 없음 확인**: 참조는 `content` 본문 문자열일 뿐 — 반입 JSON 스키마·변환 프롬프트 불변. LLM에게 참조 문법 생성을 요구하지 않는다(수동 편집·삽입 도우미 중심).

**② 가리기·접기 문법 (D2 확정 — 계획서 F43 결정 ②)**

- **remark-directive 채택**(컨테이너 directive — 프론트 신규 의존 1개). **rehype-raw(원시 HTML `<details>`)는 기각 확정** — XSS 표면 확대(stage-17 "하지 않는 것" 유지).
- 문법: `:::fold[제목]` … `:::` = **접기**(제목 줄만 표시, 클릭 펼침 — 기본 접힘) / `:::hide[제목]` … `:::` = **가리기**(내용 가림, 탭/클릭 공개 — 암기·자가 테스트용).
- **제목 생략 허용**: `:::fold` → 기본 라벨 "접힌 구간", `:::hide` → "가려진 내용"(프론트 상수 — i18n 없음).
- **중첩**: remark-directive 표준 규칙(바깥 컨테이너의 콜론 수 증가 — `::::fold` 안에 `:::hide`)을 그대로 따르고 렌더는 재귀 처리. 중첩 깊이 상한은 두지 않는다(임베드 깊이와 무관 — 같은 문서 안 마크업일 뿐).
- 알 수 없는 directive 이름(`:::foo`)은 스타일 없이 내용만 렌더(무해 통과 — 크래시 금지).

**③ 임베드 해석 엔드포인트 (D3-⑥ 확정 — 신규 1개)**

`POST /api/documents/resolve-embeds` — 본문 전용 배치 조회(읽기 전용).

- **POST인 이유**: doc_no 배열이 URL 길이 제한과 무관해야 하고 배치 의미론(§4.8 `quiz/session` 등 조회성 POST 전례). **문서별 개별 GET은 기각** — 한 문서 열람에 임베드 수만큼 요청이 나가는 N+1 경로.
- 요청: `{ "doc_nos": ["DOC-0012", "DOC-0034", ...] }` — **상한 50개**(중복 제거 후 기준). 초과·빈 배열·형식 위반 = `VALIDATION_ERROR`(422, §3).
- 응답: `200` + `{ "items": [ ... ] }` — 항목 스키마(**이 필드가 전부다**):

```json
{
  "doc_no": "DOC-0012",
  "found": true,
  "id": 12,
  "title": "산술평균",
  "type": "concept",
  "content": "…Markdown 본문…",
  "is_active": true
}
```

- **answer·explanation 필드는 응답 스키마에 존재하지 않는다** — 필터링(값 비우기)이 아니라 **부재**. QuizCard가 같은 MarkdownView를 쓰므로 임베드 해석이 퀴즈 화면의 정답 유출 경로가 되지 않게 계약 수준에서 봉인(불변 규칙 1). 기존 `GET /api/documents/batch`(DocumentDetail 반환)를 임베드 해석에 재사용하지 않는 이유가 이것이다 — 해석 전용 스키마로 분리한다.
- **`id`(내부 PK) 포함 — 2026-08-02 구현 중 보완 확정**: [원문 열기]·링크 칩이 기존 `/docs/{id}` 라우트로 직행하기 위한 내비게이션 키(`found: true`일 때 제공, 삭제 문서 포함). doc_no만으로는 상세 라우트 진입이 불가(검색 폴백은 반쪽 동작)하여 추가 — 정답 유출과 무관한 식별자 1필드로, "answer·explanation 부재" 봉인과 충돌하지 않는다.
- **부재 doc_no = 배치 부분 성공**(404 아님): 해당 항목 `{ "doc_no": "DOC-9999", "found": false }` (나머지 필드 생략/null). 요청 전체가 실패하는 경우는 §3 규약 위반 입력뿐.
- **소프트 삭제(is_active=0) 문서**: `found: true, is_active: false, title·id` 제공 + **`content`는 `null`**(내용 미노출 — 복원하면 다시 내려간다). 자리표시자 렌더용 최소 정보만.
- **읽기 전용 보증(학습 의미론 불변)**: 이 엔드포인트는 SELECT만 수행 — study_progress·SRS(`srs_cards`)·attempts 등 **어떤 테이블에도 쓰기 0**. 임베드로 "산술평균"을 읽어도 그 문서의 진도·복습 카드는 갱신되지 않는다(열람한 것은 상위 문서 — 이중 진도 방지. stage-17 DoD 5).
- **프론트 캐시**: 문서 열람 컴포넌트 수명 동안의 **메모리 캐시**(`Map<doc_no, item>` 수준) — 같은 열람 세션 내 동일 doc_no 재요청 0. 전역 영속 캐시·무효화 체계는 만들지 않는다(YAGNI — 개인 규모).
- **호출 형태**: MarkdownView가 본문에서 참조를 수집해 **1회 배치 호출**(임베드 `![[…]]` + 링크 칩 `[[…]]`의 제목 조회를 같은 배치에 합침). 중첩 임베드는 깊이당 최대 1회 추가 배치(아래 ④ 상한으로 유계).

**④ 임베드 렌더 규칙 — 깊이·순환·자리표시자 (D3-③ 확정)**

- **깊이 상한 = 2** (잠정 2~3에서 확정). 근거: 핵심 사용례는 "상위 문서 → 개념 모듈" 1단이고, 2단은 개념 모듈이 하위 개념을 참조하는 여유분 — 3단 이상은 문서를 더 쪼개라는 신호이지 렌더가 감당할 일이 아니다. 상위 문서 본문 = 깊이 0, 그 안의 임베드 = 깊이 1, 임베드 안의 임베드 = 깊이 2까지 펼침. **깊이 3부터는 펼치지 않고 자리표시자**.
- **순환 검출**: 렌더 경로의 **방문 집합**(루트 문서 doc_no 포함) — 조상 체인에 이미 있는 doc_no를 다시 임베드하면 순환 자리표시자(무한 재귀·무한 fetch 0). 자기 자신 임베드(`![[자기 doc_no]]`)도 순환의 최소 사례로 같은 처리.
- **자리표시자 4종 확정 문구**(프론트 상수 — 토큰 스타일, 링크 칩 부재·삭제 시에도 같은 문구를 툴팁/비활성 칩으로 재사용):

| 상황 | 문구 | 부가 |
|---|---|---|
| 순환 참조 | `순환 참조 — DOC-xxxx는 이미 펼쳐져 있습니다` | [원문 열기] 버튼은 제공 |
| 삭제된 문서(is_active=0) | `삭제된 문서 (DOC-xxxx · 제목) — 내용은 표시되지 않습니다. 복원하면 다시 보입니다` | 내용 미노출 |
| 존재하지 않는 참조(found=false) | `존재하지 않는 참조 (DOC-xxxx)` | — |
| 깊이 초과(3단+) | `깊이 제한(2단)으로 펼치지 않은 문서 (DOC-xxxx · 제목)` | [원문 열기] 버튼은 제공 |

- 자리표시자 4종(의미론적 상태) 외에, 해석 **요청 실패**(네트워크·5xx)는 프론트 전용 실행 상태로 오류 문구 + [다시 시도] 버튼을 표시한다(2026-08-02 구현 중 확정 — 재시도로 회복 가능한 상태라 자리표시자와 구분).

**⑤ 헤딩 앵커 슬러그 (D3-⑤ 확정)**

- **github-slugger 계열 채택** — 프론트 헤딩 id 부여는 **rehype-slug**(내부 github-slugger, 프론트 신규 의존 — remark-directive와 합쳐 2개), `[[#절 제목]]` 매칭은 앵커 텍스트를 **같은 github-slugger로 슬러그화**해 헤딩 id와 비교(부여와 매칭이 같은 함수 — 규칙 이원화 금지).
- 규칙(github-slugger 표준): **유니코드(한국어) 보존** · 소문자화 · 공백 → 하이픈 · 구두점류 제거 · 같은 문서 내 중복 헤딩은 `-1`, `-2` 접미. 예: `## 산포의 측도 (범위·분산)` → `#산포의-측도-범위분산`.
- 매칭 실패(해당 헤딩 없음) = 스크롤 무동작 + 칩에 비활성 표시(크래시·이동 오류 금지). 임베드된 문서 내부 헤딩으로의 앵커는 지원하지 않는다(블록 단위 트랜스클루전 배제와 같은 선 — stage-17 "하지 않는 것").

**⑥ embeds 인덱스 동기화 (파생 인덱스 — 본문이 단일 출처)**

- 행 형태: `document_relations(from_document_id=상위(임베드하는) 문서, to_document_id=대상 문서, relation='embeds', created_by='embed')`. relation이 PK 일부이므로 같은 문서 쌍에 `'explains'`(F21 제안 경로)와 `'embeds'`가 공존 가능 — 충돌 없음.
- **동기화 시점(전수)**: ① `POST /api/documents`(생성) ② `PATCH /api/documents/{id}`(content 변경 시) ③ 반입 `commit`(`import_service.commit_import` — 커밋으로 생성·갱신된 문서 전부). 각 지점에서 본문을 ①의 임베드 정규식으로 스캔 → `relation='embeds' AND created_by='embed' AND from_document_id=해당 문서` 행 집합을 **스캔 결과로 치환**(사라진 참조 행 삭제·새 참조 행 추가 — upsert+prune). 문서 저장과 **같은 트랜잭션**.
- **인덱스 대상은 임베드(`![[…]]`)만** — 링크 칩 `[[…]]`은 인덱스하지 않는다(사용처 표시·삭제 경고의 의미는 "내용이 그 자리에 보이는" 임베드다. 링크까지 넣으면 경고가 과다 발화).
- 대상 doc_no가 **존재하지 않으면 행을 만들지 않는다**(FK 대상 없음 — 렌더는 어차피 부재 자리표시자). 알려진 한계: 나중에 그 doc_no가 생겨도 상위 문서를 재저장하거나 전량 재계산을 돌리기 전에는 인덱스에 잡히지 않는다(단, doc_no는 연번 생성이라 "미래 번호를 미리 참조"하는 경우 자체가 비정상 사용). 자기 자신 임베드도 행을 만들지 않는다(자기 참조 행 무의미).
- **전량 재계산 관리 함수 1개**(R20): 전 문서(is_active 무관)의 content를 재파싱해 `created_by='embed'` 행 전체를 재구축 — **멱등**(두 번 돌려도 같은 결과). 도입 시 1회 백필 겸용. 수동 실행 경로만(관리 스크립트/함수 — 신규 API로 노출하지 않는다). `created_by='manual'` 등 다른 행은 건드리지 않는다.

**⑦ 삭제 경고·사용처 표시 (실측 기반 확정 — 신규 API 0)**

- 실측: documents 라우터에 별도 사용처 엔드포인트는 없고, **`DocumentDetail`이 `usages`(분류 연결)와 `relations: List[DocumentRelationOut]`(direction `from|to`)을 이미 내려준다**(`schemas/document.py`). embeds 행은 대상 문서의 detail에서 `direction='to', relation='embeds'`로 자연 노출된다.
- **확정: 기존 `DocumentDetail.relations` 재사용 — 필드 추가·별도 API 없음.** ① 문서 상세의 사용처 영역: `relation='embeds' AND direction='to'` 항목을 **"이 문서를 임베드한 문서 N개"** 역참조 목록으로 분리 렌더(기존 관계 목록에 섞어 표시하지 않는다) ② 삭제 확인 다이얼로그: 이미 로드된 detail에서 같은 집계로 **"N개 문서에 임베드됨"** 경고 표시. **삭제 차단은 하지 않는다**(§6.3 원칙 — 자리표시자로 해결).

**⑧ 인쇄 뷰(F22) 처리 (D3-④ 확정)**

- **임베드 = 펼침 포함**(잠정안 유지 확정 — A4 정리본의 자기완결성). 깊이·순환 규칙은 화면과 동일. `break-inside` 회피 규칙을 임베드 카드에도 적용.
- **fold(접기) = 펼침 · hide(가리기) = 공개** — **인쇄는 전부 공개** 확정. 근거: 인쇄 뷰의 정체성은 "정리본"(F22)이고, 종이는 탭 공개가 불가능해 가린 채 인쇄하면 내용이 영구 소실된 출력물이 된다. "가린 채 인쇄"(암기용 시험지)는 실수요 확인 시 v1.x 후보로 계획서에 먼저 등재(지금 만들지 않는다).

**⑨ DocEditor 참조 삽입 도우미 (D3-⑦ 확정 — 최소안)**

- 툴바 버튼 1개 → **문서 검색 팝업**(기존 검색 API 재사용) → 선택 시 **커서 위치에 `![[DOC-xxxx]]` 삽입**(팝업에서 임베드/링크 칩 중 택1 — 기본 임베드) + 편집 폼에 **문법 힌트 1줄**(`![[DOC-번호|별칭]]` · `:::fold[제목]` 요약). WYSIWYG·실시간 미리보기는 만들지 않는다(stage-17 "하지 않는 것").

**DDL 변경 0건·Alembic 0건 — 재확인 근거 (2026-08-02, D4)**

- 이 절의 저장 지점 전수: **`documents.content`**(참조·directive는 본문 Markdown 문자열 — 컬럼 그대로) · **`document_relations` 값 확장**(`relation='embeds'`·`created_by='embed'` — 두 컬럼 모두 자유 텍스트(CHECK 없음), 계획서 §6.2 주석 갱신만) · **프론트 상태**(펼침/가림 여부는 화면 상태 — 저장 안 함) · **프론트 의존 2건**(remark-directive · rehype-slug). **새 테이블·컬럼·인덱스 0, Alembic 0. 신규 엔드포인트는 `POST /api/documents/resolve-embeds` 1개뿐.** 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지 — stage-17 DoD 7).

**구현 앵커 (2026-08-02 실측 — 구현 에이전트 재탐색 방지용)**

- `backend/services/document_service.py` — `DOC_NO_PREFIX`·`_generate_doc_no()`(29·41행 부근, `DOC-{n:04d}`) · 문서 생성/수정 저장 지점(동기화 ⑥ 호출 위치) · DocumentDetail 조립(relations 목록 — 363~374행 부근)
- `backend/routers/documents.py` — `POST ""`(72행)·`PATCH "/{document_id}"`(85행)·`DELETE`(93행). **신규 `POST /resolve-embeds`는 `/{document_id}` 경로보다 앞에 등록**(FastAPI 경로 매칭 순서 — 기존 `GET /batch`(58행) 전례)
- `backend/services/import_service.py` — `commit_import()`(922행 부근, 동기화 ⑥ 지점) · `_create_relation()`(893행 — relation 행 생성 전례, embeds upsert 참고)
- `backend/models.py` — `DocumentRelation`(255행 — relation·created_by = Text·CHECK 없음, relation은 PK 일부)
- `backend/schemas/document.py` — `DocumentRelationOut`(88행, direction `from|to`)·`DocumentDetail.relations`(115행)
- 신설 제안: `backend/services/embed_service.py`(참조 파서·인덱스 동기화·전량 재계산·해석 조회를 한 파일에) + `backend/schemas/embed.py`(요청/응답 — answer·explanation 부재 스키마)
- `frontend/src/components/MarkdownView.tsx` — 공용 렌더러(현재 remark-gfm + rehype-highlight — 여기 1곳에 remark-directive·rehype-slug·참조 처리 추가, 화면별 분기 금지)
- `frontend/src/components/DocEditor.tsx` — 참조 삽입 도우미(⑨)

### 4.20 해설·정답 보완 플로우 — 답지 반입·LLM 풀이 생성 (S18 — F44. **계약 확정 2026-08-02, stage-18 착수 전 결정 ①~④ 해소분**)

> 근거: 계획서 §14 F44(단일 출처 — 배경·2경로·R21). 이 절은 착수 전 결정 ①~④의 확정 계약이며, 구현 중 이 계약과 어긋나는 필요(특히 DDL)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-18 DoD).
> 원칙 재확인: **채점은 서버에서만(불변 규칙 1) — 이 기능은 documents의 answer·explanation 데이터를 채우는 것이지 응답 계약을 바꾸지 않는다**(quiz/session·exam 응시 응답에 정답·해설 미포함 계약 불변. 답지 미리보기·풀이 초안 응답에 정답·해설이 담기는 것은 반입 preview(§4.3)와 동일한 관리 경로 응답이다) · **미리보기 승인 없는 자동 병합 금지**(R7·R8 — DB 병합 쓰기는 아래 apply 2개 엔드포인트뿐) · 실행 전 LLM 사용량 안내(F35 원칙) · 오류 원문 노출 금지(§4.11 `error_info`) · 에러 규약 §3.

**착수 전 결정 ①~④ 확정 (2026-08-02)**

- **① 선택 시점·단위 = 반입 후 경로만(미리보기 단계 확장 없음)**. ①-답지 반입은 **분류 범위 단위 일괄**, ②-풀이 생성은 **문항(문서) 단위**. 근거: F44 배경의 실사용 문제는 **이미 반입된** 기존 문서의 해설 누락이고, 반입 preview 단계에 보완 흐름을 끼우면 §4.3 승인 UI가 복잡해지는 데 비해 "반입 완료 → 곧바로 답지 반입"으로 같은 결과를 얻는다(경로 중복 — YAGNI). 반입 중 발견한 누락도 반입 후 이 경로로 보완한다.
- **② 답지↔문항 매칭 키 = 사용자 지정 분류 범위 + `source_detail` 말미 문항 번호(서버 결정론 매칭)**. 실측: `source_detail`은 자유 텍스트(TEXT)이고 변환 지시 단일 생성기가 `"{원본 라벨} M번"` 형식을 강제(`services/jobs/_prompting.py` `_category_directive_lines` — `[S71]` 포인터 정정 2026-12-09: 종전 표기 `convert_service.…` — 예 `"2023년 2회 17번"`), 문서 병합 시 `"; "` 연결(`import_service`). **LLM에게 문항↔문서 매칭 판단을 시키지 않는다** — LLM은 답지→{번호, 정답, 해설} 구조화만 하고, 대응은 서버가 결정론으로 수행한다. 번호 부재·중복·모호는 미리보기에서 **"매칭 안 됨"으로 표시·제외**(조용한 오병합 0). 세칙은 아래 ①-3.
- **③ 생성분의 반입 후 표기 = 해설 본문 내 고정 마커 라인(무-DDL 확정)**. explanation 서두에 Markdown 인용구 1줄(아래 ② — 고정 접두 `[AI 생성 해설`). `explanation_source`·`answer_source`는 §4.17 관례 그대로 **응답 전용·DB 미저장**. **이 관례("생성분 표기 = 본문/해설 내 고정 마커 라인 — DDL 0")는 F45 착수 전 결정 ③이 그대로 상속한다**(계획서 §14 F45 — 논점 공유 명시분).
- **④ 비용 규약 = 기존 사용량 안내 관례 재사용**. ①-답지: 업로드(LLM 0) 응답의 `estimate`(fetch `estimate_usage` 관례 필드 — `approx_input_tokens`·`assumed`)를 확인 스텝으로 표시한 뒤에만 가공 시작(FetchImportWizard "예상 사용량 확인" 스텝·고정 고지 전례). ②-풀이: 실행 전 확인 다이얼로그(입력 = 문서 1건 본문 · 엔진과 과금형 표시 — `GET /api/llm/status`의 `billing` 재사용). 별도 estimate API는 만들지 않는다(문항 단위 입력은 수 KB — 과대 입력이 성립하지 않음).

**① 답지·해설지 반입 (정본 경로 — 신규 엔드포인트 4개)**

| 메서드/경로 | 설명 |
|---|---|
| `POST /api/import/answer-key` | multipart(`file` + `category_id`) — **판별·추출만 수행(LLM 호출 0 · 비용 0)**. §4.18 판별 계층(`_detect_import_format`)·`doc_extract` 재사용. 응답은 아래 1 |
| `POST /api/import/answer-key/{key_id}/process` | body `{engine?: 'auto'\|엔진id}` → `202 {job_id}` — LLM 가공 잡 시작(convert 잡 큐 재사용 — kind `'answer_key'`, 동시 1개 · §4.11 progress 계약 그대로) |
| `GET /api/import/answer-key/{key_id}` | 상태·미리보기 조회(아래 3) |
| `POST /api/import/answer-key/{key_id}/apply` | body `{document_ids: [...]}` — **선택 문항만 병합(유일한 병합 쓰기 경로)**. 아래 4 |

1. **업로드·추출**: 원본 답지는 `sources/`에 저장(중복 해시 검사 — §4.3 관례. 판별 거부·추출 실패 시에도 저장 후 종료 — §4.18 대칭 규칙). C군·판별 불가는 §3 에러(422)로 즉시 반환하되 message·action은 §4.18 ⑥ 확정 문구 재사용(잡이 아니므로 `error_info` 채널이 아니라 동기 에러 — 문구만 공유). 응답: `{key_id, filename, file_type, extract_available, extracted_chars, target: {question_total, missing_answer, missing_explanation}, estimate: {approx_input_tokens, assumed}}`. 텍스트 추출 실패(스캔 PDF·이미지)면 `extract_available:false`·`estimate.assumed:true` — 진행은 가능하되(엔진별 파일 직접 투입 — §4.18 매트릭스 그대로, codex-cli는 이미지 비지원) 원문 대조 불가가 예고된다(아래 3의 `match_unavailable`).
2. **LLM 가공 잡(kind `'answer_key'`)**: 프롬프트는 코드 내 조립(regenerate 전례 — `prompts/convert.md` 불변·반입 JSON 규격(§8.2)과 무관). 과업 = 답지에서 **문항 번호별** `{"items": [{"no": 17, "answer": "3"|null, "explanation": "…"|null}]}` 구조화(순수 JSON — 위반 = `invalid_output`, §4.17 ⑤ 규율 그대로). 창작 금지 지시(답지에 없는 번호·내용 생성 금지 — 원문 대조가 있다).
3. **미리보기(서버 결정론 매칭 + 기계 검증)**: 대상 = `category_id` 하위 포함 범위의 문제 타입(question·past_question)·`is_active=1` 문서 전수. 번호 추출 = `source_detail`을 `';'` 분할 → 각 조각에서 `(\d+)\s*번` **최말단 매치** → 번호 후보 집합. 회차 모호성은 범위 선택이 해소한다(source_detail의 회차 문자열 파싱은 하지 않는다 — 자유 텍스트라 신뢰 불가. 여러 회차 통합 답지는 번호 충돌로 unmatched가 다발한다 — 화면에 "회차 단위로 범위를 지정하세요" 안내 1줄). 응답:
   - `matched[]`: `{document_id, doc_no, title, no, current: {has_answer, has_explanation}, proposed: {answer?, explanation?}, conflicts: ['answer_exists'|'explanation_exists'], warnings: ['fabrication_suspect'|'match_unavailable']}`
   - `unmatched`: `{numbers: [{no, reason: 'no_document'|'ambiguous'}], documents: [{document_id, doc_no, title, reason: 'no_number'|'ambiguous'|'no_item'}]}` — **"매칭 안 됨" 그룹은 병합 대상이 아니다**(표시·제외 — 결정 ②).
   - **기계 검증**: 산출 explanation은 **답지 추출 텍스트 기준 원문 대조**(`SourceMatcher` — §4.17 ⑥ 알고리즘·임계 그대로. 불일치 = `fabrication_suspect`, **기본 반입 제외**) · answer는 짧아 대조 생략(⑥-ⓐ 규칙)하되 대상 문서에 choices가 있으면 **1-base 번호 문자열(`"1"`~`"n"`) 강제**(위반 = **answer 필드만 병합 후보에서 제거, explanation은 유지** — 2026-08-02 구현 확정 해석: 항목 전체 제거보다 정보 손실이 적다. F45가 이 해석을 상속, §4.17 ⑤ 관례) · 추출 불가 답지 = 전 항목 `match_unavailable`(배지 + 안내 1줄·기본 포함 유지 — §4.17 ⑥ 관례. 최종 방어선은 R7 사람 검토) · 같은 no 중복 산출 = 해당 no 전체 무효(`ambiguous`).
   - 프론트 기본 체크 규칙: `fabrication_suspect` 항목은 기본 제외 · conflict 필드는 "이미 있음" 표시(병합에서 자동 건너뜀 — 아래 4).
4. **apply(병합)**: 선택 `document_ids`의 proposed를 **빈 필드만 채움**(기존 answer·explanation이 있는 필드는 건너뜀 — **덮어쓰기 경로 없음**. 교정·재작성은 F30 재생성·수동 편집 담당) + `source_detail`에 `정답/해설: {답지 파일명}` 병기(`"; "` merge 관례 재사용 — `import_service` 전례). **마커 라인 없음**(원본 유래 — 답지는 실물 원본이라 창작 금지(R7) 위반이 아니다). 응답 `{updated, skipped: [{document_id, reason}]}`. **멱등**(빈 필드만 채우므로 재적용 무해). 잡 완료는 DB 무변경 — apply 호출 전에는 아무것도 병합되지 않는다(R7·R8).
5. **상태 보존**: key 상태(추출 텍스트·잡 결과·미리보기)는 **인메모리 TTL 1시간**(preview 캐시 관례). 서버 재시작 시 소실 = 재업로드(원본은 `sources/`에 있다 — 자료 무손실). `import/auto/` 디스크 보존은 하지 않는다(반입 JSON이 아니다 — R18 범위 밖. 재가공 비용이 실사용에서 아프면 계획서에 먼저 확정).

**② LLM 풀이 생성 (보조 경로 — 신규 엔드포인트 3개, F30 재생성 잡 인프라 재사용)**

| 메서드/경로 | 설명 |
|---|---|
| `POST /api/documents/{id}/explain` | body `{engine?}` → `202 {job_id}` — 잡 큐 재사용(kind `'explain'`). **대상 제한**: 문제 타입 + `explanation` 비어 있음(이미 있으면 409 Conflict — 교정·재작성은 F30 경로) |
| `GET /api/documents/{id}/explain/{job_id}` | `{status, draft: {explanation, answer?, answer_included}, explanation_source: "generated", error_info, progress}` — `explanation_source`는 **응답 전용·DB 미저장**(§4.17 `answer_source` 관례) |
| `POST /api/documents/{id}/explain/{job_id}/apply` | **승인 병합(유일한 쓰기)** — 서버가 마커 라인을 부착해 explanation 저장, answer는 **비어 있을 때만** 병합(기존 정답 불변) → `DocumentDetail` |

- **프롬프트(코드 내 조립 — `_build_regenerate_prompt` 전례)**: 문서의 content·choices·(있으면) answer를 근거로 풀이 작성. answer가 비어 있으면 **정답도 함께 산출**(`answer_source:'solved'` 의미 — G2 재실험 정답 10/10이 근거이나 해설 품질은 미실측 → stage-18 표본 검증, R21). 원본 `source_note`가 있으면 대조 지시 재사용(regenerate 전례). 출력 = 순수 JSON `{"explanation": "…", "answer": "…"|null}`(위반 = `invalid_output`).
- **[S57] 해설 규격(편성 2026-11-09 · Design v1.74 → 구현 실측 확정 2026-11-09 · Design v1.75 — 계약 그대로 구현 · 편차 0 · 코드의 규격 문구 = 지시서 §2 D 정본과 줄 단위 일치(검토 스크립트 대조) · `tests/test_explanation_spec.py` 5건 · 잔여 = 사용자 표본 10문항(DoD 6 — 발행 게이트) · FB-35 ⓐ · 지시서 `stage-57-import-minor-bundle.plan.md` §2 D·E 정본 — 규격 문구 원문은 지시서)**: 위 프롬프트에 **구성·분량 규격 블록**을 `"## 출력 형식(엄수)"` 앞에 추가한다(코드 내 조립 — 공용 헬퍼 `_explanation_spec_lines(choices)` 1개). **객관식(보기 2개 이상)** = 굵은 라벨 3부 `**정답 근거**`(개념 정의 + 문제 조건 대응 2~4문장) → `**오답 보기**`(정답이 아닌 보기를 **전부** 번호 순 목록으로 · 보기마다 1~2문장 — 무엇을 가리키는 개념인지 + 왜 답이 아닌지) → `**핵심 개념**`(암기 포인트 1줄) · 분량 400~700자(보기 5개 이상 900자까지) / **단답·서술형** = `**정답 근거**`(3~5문장 · 계산은 단계별 식) → `**핵심 개념**` · 200~400자. **창작 금지 유지(R7·R21)** — 교과서·표준 정의 수준만 · 확신 없는 보기는 "근거 부족 — 원본 확인 필요" · 원본 해설이 있으면 그것을 우선해 배열만 · 문제에 없는 수치·출처·사례 금지. **출력 JSON 무변**(`{"explanation", "answer"}` — 규격은 `explanation` Markdown 안의 구성) · 정규화·길이 검증 추가 0(프롬프트 지시만) · 마커 라인·대상 제한(409)·사용량 확인 무변. **같은 블록을 F30 재생성 프롬프트(`_build_regenerate_prompt` — §4.10)에도 적용**하되 문제 타입(`QUESTION_TYPES`)에 한하고 조건 1줄을 앞세운다 — "explanation을 새로 쓰거나 고쳐 쓰는 경우에만 규격을 따른다 · 신고 사유가 해설과 무관하면 기존 explanation 유지"(전면 재작성 금지 원칙과 충돌 0 · 재생성 출력 7필드 무변). 기존 짧은 AI 해설의 보강 = 사용자 [오류 신고] → 재생성(일괄 재생성 0). 검증 = 프롬프트 조립 단위 테스트(LLM 0) + **사용자 실사용 표본 10문항이 발행 게이트**(에이전트 LLM 실호출 0 — 지시서 §2 E). **ⓑ 적응형 깊이(난이도 × 오답 이력)는 이 계약 밖**(별지 §13 FB-35 ⓑ — 미편성). DDL 0 · 엔드포인트 0.
- **마커 라인(결정 ③ 확정 형식 — apply 시 서버가 부착, 프론트 부착 금지)**:
  `> [AI 생성 해설] 2026-08-02 · Claude CLI — 원본 자료에 없는 LLM 생성 풀이입니다. 오류가 보이면 오류 신고로 재생성하세요.`
  정답을 함께 채운 경우 접두를 `[AI 생성 해설·정답]`으로. **고정 접두 `[AI 생성 해설`**(기계 파싱 가능 — 프론트 배지화는 선택, 최소안은 인용구 그대로 렌더). 날짜·엔진 label은 서버가 채운다. 대상 제한(explanation 부재만 허용)이 마커 중복 부착을 자연 차단한다.
- **진입점**: 문서 상세(필수) + 오답노트(채점 후 화면 — 같은 패널 재사용 가능 시). **퀴즈 진행(채점 전)·시험 응시 화면에는 진입점을 두지 않는다** — draft에 정답이 담기므로 풀이 중 정답 획득 우회로가 된다(불변 규칙 1의 정신 — 응답 계약이 아니라 진입점 배치로 막는 항목이니 구현·검토에서 확인).
- 해설은 채점에 쓰이지 않아 정답보다 리스크 한 단계 낮다(R21은 오개념 리스크 — 경고 배지·항목별 수동 승인·F30 사후 교정으로 대응, §15 R21).
- **[S59] 추가 해설과의 경계(편성 2026-12-04 · Design v1.77 → 구현 실측 확정 2026-12-04 · Design v1.78 — 이 절 ② diff 0 실측 · `_run_text_prompt` 공유 · FB-41)**: 이 절 ②(해설이 **비어 있을 때만** · 초안 → apply 승인)는 **무변**이다. 해설이 **이미 있는** 문서에 "더 쉽고 자세한 설명"을 덧붙이는 기능은 별도 컬럼 `documents.explanation_extra` + 별도 잡 kind `explain_extra`로 **§4.35**가 맡는다 — 이 절의 원칙 "미리보기 승인 없는 자동 병합 금지"는 `answer`·`explanation` 병합에 대한 것이고, 추가 해설의 즉시 저장은 그 두 필드를 건드리지 않는 예외다(사유·대응 = 마스터 §15 R50). 엔진 호출부는 두 잡이 같은 함수(`_run_text_prompt`)를 공유하고, 해설 규격 헬퍼 `_explanation_spec_lines`·프롬프트·마커·대상 제한(409)은 diff 0. FB-35 ⓑ의 "[더 자세히] 온디맨드" 축은 §4.35로 승계(ⓑ 잔류 = 난이도 × 오답 이력 자동 등급).

**DDL 변경 0건·Alembic 0건 — 재확인 근거 (2026-08-02, 결정 ③)**

- 이 절의 저장 지점 전수: **`documents.answer`·`documents.explanation` UPDATE**(기존 컬럼 — 병합 자체가 목적) · **`documents.source_detail` 병기**(기존 컬럼·`"; "` merge 관례) · **마커 라인**(explanation 본문 문자열 — 결정 ③) · **인메모리**(answer-key 상태·explain 잡 — convert 잡 저장소·TTL 관례 재사용) · **`sources/` 원본**(답지 파일 — 불변 규칙 4). `explanation_source`·`answer_source`·`warnings`는 응답 전용·DB 미저장(§4.17 관례 그대로). **새 테이블·컬럼·인덱스 0, Alembic 0. 신규 엔드포인트 7개**(answer-key 4 + explain 3). 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지).

**구현 앵커 (2026-08-02 실측 — 구현 에이전트 재탐색 방지용)**

- `backend/services/convert_service.py` — 판별 계층 `_detect_import_format`(422행)·`ImportDetection`(304행) · 잡 큐(1061행~ — convert·regenerate 공용, kind 분기 `_worker` 1097행 부근) · explain 잡 전례 = `_build_regenerate_prompt`(1876)·`_normalize_regenerate_draft`(1920)·`_do_regenerate`(1962)·`start_regenerate_job`(2000 — source_note 조립 2013~2020행)·`apply_regenerate_job`(2068) · source_detail 형식 단일 생성기 `_category_directive_lines`(1390행 — `"{라벨} M번"`) — **`[S71]` 포인터(2026-12-09)**: 이 줄의 파일·행 번호는 S18 편성 시점 값이다 — `convert_service.py`는 stage-71에서 소멸. 현행 위치 = 판별 `services/format_detect.py` · 잡 큐·워커 `services/job_runner.py` · regenerate 계열 5함수 `services/jobs/regenerate.py` · `_category_directive_lines` `services/jobs/_prompting.py`(전체 대응 = §4.37 구현 앵커의 `[S71]` 추기 · 이 절을 "§4.20 앵커 그대로"로 가리키는 §4.21·§4.22의 `convert_service` 표기도 같은 뜻)
- `backend/services/doc_extract.py` — `extract_docx_text`(105행)·`extract_xlsx_text`(164행)·`enforce_max_chars`(51행)
- `backend/services/source_match.py` — `SourceMatcher`(155행 — `matches`·`available`)·`extract_source_text`(108행)·`normalize`(55행)
- `backend/services/import_service.py` — `create_preview`(472행 — sources 저장·해시 전례 530~554행)·`_item_warnings`(445행 — warnings 계산 전례)·source_detail `"; "` 병합(847~852행)·`commit_import`(922행)
- `backend/routers/imports.py` — preview/commit 라우트(answer-key 4종 추가 지점) · `backend/routers/documents.py` — regenerate 3종(160~184행 — explain 3종의 등록 전례)
- `backend/services/fetch_service.py` — `estimate_usage`(52행 — `approx_input_tokens`·`assumed` 필드 관례)
- 신설 제안: `backend/services/answer_key_service.py`(업로드·판별 연계·번호 매칭·미리보기·apply를 한 파일에) + `backend/schemas/answer_key.py`·`backend/schemas/explain.py`
- 프론트: `pages/Import.tsx`(답지 반입 진입) · `components/FetchImportWizard.tsx`(509·520행 부근 — 사용량 확인 스텝·고정 고지 전례) · `components/RegenerateJobPanel.tsx`·`ReportErrorButton.tsx`(F30 초안 패널·진입 전례) · `components/LlmJobProgress.tsx`·`LlmErrorInfo.tsx`(진행·오류 렌더 재사용) · `pages/DocumentDetail.tsx`(explain 진입점) · `pages/ReviewNotes.tsx`(선택 진입점)

### 4.21 응용 모의고사 — 범위 기반 LLM 응용 문항 생성·응시 (S19 — F45. **계약 확정 2026-08-02, stage-19 착수 전 결정 ①~⑦ 해소분**)

> **[S63] 포인터(편성 2026-12-06 · Design v1.85 → 구현 실측 확정(2026-12-06) · Design v1.86 — 정본 = §4.36 ②·⑧ · 지시서 stage-63 §2 J · `topic` 지시 위치 = `convert_service._build_applied_exam_prompt`(+ `_normalize_applied_exam_items`가 `topic` 통과) — 지시서 B-9가 적은 `applied_exam_service.py`가 아니다 · `[S71]` 포인터 정정 2026-12-09: 두 함수의 현행 위치 = `services/jobs/applied_exam.py`)**: 생성 출력에 **`topic` 1키 가산**(두 모드 공통 · 30자 이하 · 정답·보기 문구 금지 지시) → 저장 제목 = `[{과목}] {주제}`(과목 = 그 문항 `basis` 문서들의 `exam_ref`에서 과목 표로 얻은 값이 하나로 모일 때만 · 아니면 주제만). `topic` 누락·형식 위반 = **종전 "지문 첫 줄 40자" 폴백**(문항 폐기 0 — S24 `tags` 전례). 생성 규약 2의 "title 필드 없음"은 그대로(서버 합성) · 마커·`source_detail`·격리 분류·`derived_from`·검증·폐기 사유 계약 무변.

> **[S58](구현·검토 2026-11-10 · 실측 확정 · stage-58 §2 G)**: 응용 모의고사 제출도 `answers[]` `document_id` 중복 = **422 `VALIDATION_ERROR`**(§4.14 `[S58]`과 같은 검사 함수 · 채점·기록 0). DDL 0.

> 근거: 계획서 §14 F45(단일 출처 — 배경·①②③·R22). 이 절은 착수 전 결정 ①~⑦의 확정 계약이며, 구현 중 이 계약과 어긋나는 필요(특히 DDL)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-19 DoD).
> 원칙 재확인: **채점은 서버에서만(불변 규칙 1)** — 응시 구성은 기존 `POST /api/exam/session` 재사용이라 응시 응답에 정답·해설이 **스키마 수준으로 부재**하다(QuizQuestionOut — 필터링이 아니라 부재, 계약 불변). **이 기능은 사전 미리보기 승인이 원리상 불가능하다**(시험 문제를 미리 보면 무의미 — R7 최종 방어선 사용 불가) → **방어선은 사후 검토로 이동**(제출 후 리포트의 문항별 근거 문서 링크 + F30 오류 신고·재생성 — R22 ②)하고, 생성물은 **격리 분류에만 저장**해 문서고 본류·일반 퀴즈·SRS를 오염시키지 않는다(R22 ③). 실행 전 LLM 사용량 안내(F35 원칙) · 오류 원문 노출 금지(§4.11 `error_info`) · 에러 규약 §3.

**착수 전 결정 ①~⑦ 확정 (2026-08-02)**

- **① 생성 문항 저장 방식 = 격리 저장(격리 분류 문서) 확정** — 일회용 기각. 생성 문항은 `documents` 정식 행(type=`'question'` — 기출이 아니므로 past_question 금지)으로 저장하되, **예약 루트 분류 "AI 응용 모의고사"**(settings `applied_exam.root_category_id` 포인터로 추적 — 부재·삭제 시 재생성 후 포인터 갱신, 이름 변경에 무관) 아래 **런(run) 단위 자식 분류**에만 연결한다(`category_documents.linked_by='applied_exam'`). 근거 = 불변 규칙 2: 오답 시 attempts + 오답노트 + SM-2가 **참조할 실문서**가 있어야 오답이 복습 루프에 들어간다(일회용이면 루프 단절, 무표기 정식 저장이면 문서고 오염 — §14 F45 ③의 중간항 그대로). 실전 분류 트리에는 연결하지 않는다(격리의 구조적 실현 — 아래 격리 규약).
- **② `attempts.mode` = `'applied_exam'` 신설** — 기존 `'exam'` 재사용 기각. 근거 = 이력 간섭: `GET /api/exam/history`의 런 키가 **mode='exam' 배치 그룹**이라 재사용 시 응용 응시가 실전 모의고사 이력에 혼입되고(라벨·R15 기본 컷 재평가 오염), 분리하면 파생 로직 재사용만으로 `applied-exam/history`가 성립한다. 자유 텍스트 컬럼(CHECK 없음)이라 **DDL 0** — §6.2 주석 갱신만.
- **③ 생성분 표기 = F44 결정 ③ 확정 관례 상속(무-DDL)** — `content` **서두 고정 마커 라인**(Markdown 인용구 1줄, 저장 시 **서버가 부착**). 문항용 접두 = **`[AI 생성 문항]`**: `> [AI 생성 문항] {YYYY-MM-DD} · {엔진 label} — 기출 원본이 아닌 LLM 응용 생성 문항입니다. 오류가 보이면 오류 신고로 재생성하세요.` 마커는 content에 살므로 응시·문서 상세·오답노트·SRS 카드 어디서든 상시 표시된다(생성 표시 상시 — R22 ①·③). `answer_source:'solved'` 의미는 §4.17 관례 그대로 **응답·게이트 신호 전용, DB 미저장**(별도 explanation 마커는 두지 않는다 — 문서 전체가 생성물이라 content 마커 1개가 정본).
- **④ 근거 문서 연결 = `document_relations` 값 확장(F43 'embeds' 전례)** — 생성 문항(from) → 근거 기출/개념 문서(to)에 `relation='derived_from'`, `created_by='applied_exam'` 행 저장. 자유 텍스트라 **DDL 0**(§6.2 주석 갱신만). 리포트의 근거 링크·DocumentDetail의 관계 표시(F24)가 이 행에서 파생되고, 전량 재계산이 아닌 생성 시 1회 기록(본문 파싱 파생인 'embeds'와 달리 **생성 사실의 기록**이라 원본이 따로 없다).
- **⑤ 생성 실패·부분 실패 = 부분 성공 저장·부분 응시 허용(보수 확정)** — 검증 게이트(아래 3) 통과 문항만 잡 말미 **한 트랜잭션**으로 저장(문서+마커+격리 연결+근거 relations), 통과 0건 = 잡 실패(저장 0·런 분류 미생성). 요청 N 미달은 상태 응답에 `requested`/`generated`/`discarded[]`로 정직하게 표시(조용한 축소 금지). **응시는 잡 성공(=저장 완료) 후에만 시작 가능**(§14 F45 ① "생성 완료·서버 저장 후에만 응시" — 응시 무결성). 부족분 보충은 새 생성 실행(비용 안내 재경유 — 전량 자동 재시도는 비용 재청구라 기각).
- **⑥ 비용 규약 = F35 사용량 안내 + F44 비용 규약 관례 재사용** — `prepare`(LLM 0)가 범위 문서를 수집해 `estimate`(`approx_input_tokens`·`assumed` — `fetch_service.estimate_usage` 필드 관례, 한국어 보정 chars/1.5 전례)를 반환하고, 프론트는 **확인 스텝 표시 후에만** `generate`를 호출한다(FetchImportWizard 전례 + 엔진·과금형 `billing` 표시). 신규 estimate 전용 API 없음(prepare에 내장). 컨텍스트 **200,000자 상한**(§4.18 `too_large` 관례 — 초과 시 prepare가 422로 즉시 중단 + "범위를 좁혀 주세요" 안내, LLM 호출 전 비용 0 차단).
- **⑦ 품질 게이트 = 기계 검증 확정(원문 대조의 역방향 포함) + 자기 검증 불채택** — 상세는 아래 3. §4.17 검증 재사용(순수 JSON 위반=`invalid_output` · content 필수 · 객관식 answer 1-base 번호 강제) + **근거 doc_no 서버 결정론 검증**(F44 결정 ② 관례 — LLM 판단 불신, 서버가 범위 대조) + **복제 검출**(`SourceMatcher` 역적용 — 생성이 목적이므로 "원본에 있으면 실패"). **자기 검증(2차 LLM 패스)은 하지 않는다** — 비용 2배에 프롬프트는 약한 레버(R7 실측)이며, R22의 확정 대응은 사후 검토 이동·근거 링크·F30 경로다. 정답 품질은 stage-19에서 **표본 검증 10건(R22 — 사용자 이행)**으로 실측한다(추측 확정 금지).

**신규 엔드포인트 5개 (전부 [S19])**

| 메서드/경로 | 설명 |
|---|---|
| `POST /api/applied-exam/prepare` | body `{category_ids: [...], count}` — **범위 수집·견적만(LLM 0 · 비용 0)**. 범위(하위 포함)의 기출·개념 문서 수집 + `estimate` 산출 + gen 상태 인메모리 TTL 1시간. 아래 1 |
| `POST /api/applied-exam/{gen_id}/generate` | body `{engine?: 'auto'\|엔진id}` → `202 {job_id}` — 생성 잡 시작(convert 잡 큐 재사용 — kind `'applied_exam'`, 동시 1개 · §4.11 progress 계약 그대로) |
| `GET /api/applied-exam/{gen_id}` | 상태·결과 조회. 아래 4 |
| `POST /api/applied-exam/submit` | **일괄 제출 채점** — 요청·채점 규칙은 `exam/submit`(§4.14)과 동일(**같은 채점 코어 공유** — 채점 규칙 이원화 금지), 차이 = `mode='applied_exam'` 기록 + 과목 분류가 **applied 루트 서브트리인지 검증**(아니면 422 — 실전/응용 이력 상호 오염 차단) + 리포트 `results[]`에 `basis[]`(근거 문서) 추가. 아래 5 |
| `GET /api/applied-exam/history?limit=20` | 응시 이력 — **파생값**(attempts mode=`'applied_exam'` 그룹, exam/history 파생 로직 재사용·저장 없음). 라벨 = 런 분류 이름 |

**생성 규약**

1. **prepare(LLM 0)**: 범위 = `category_ids` 각각의 하위 트리 전체(§4.6 deep 원칙). 수집 대상 = `is_active=1`의 question·past_question(응용의 원형)·concept(개념 근거). 문제·개념 문서 합계 0건 = 422("생성 근거가 될 문서가 없습니다"). `count` = 1~**20**(1회 실행 상한 — 초과 요청 422, 더 필요하면 분할 실행). 컨텍스트 합계 200,000자 초과 = 422(결정 ⑥). 응답: `{gen_id, scope_label, source_counts: {past_question, question, concept}, requested_count, estimate: {approx_input_tokens, assumed}}`. gen 상태(수집 문서 id·정규화 텍스트)는 인메모리 TTL 1시간 — 서버 재시작 시 소실 = prepare 재실행(LLM 0이라 무비용).
2. **생성 잡(kind `'applied_exam'`)**: 프롬프트는 코드 내 조립(regenerate 전례 — `prompts/convert.md` 불변·반입 규격 §8.2와 무관). 지시 = 범위 문서(doc_no 라벨 포함)를 근거로 **기출에 없던 표현의 응용 문항** N개 생성, **전 문항 객관식(4지선다) 고정**(단답·서술 생성 금지 — 생성 단답의 정규화 채점은 표현 변형에 취약해 채점 오염(R22)을 키운다), 문항마다 `basis`(근거 doc_no 배열) 명시 필수. 출력 = 순수 JSON `{"items":[{"content","choices":[4],"answer":"1"~"4","explanation","basis":["DOC-0012",…]}]}`(위반 = `invalid_output` — §4.17 ⑤ 규율 그대로).
3. **검증 게이트(문항 단위 — 서버 기계 검증, 결정 ⑦)**: 각 문항에 대해 ⓐ `content`·`choices`(4개)·`explanation` 필수(explanation은 사후 검토 방어선의 재료 — 누락 = 폐기) ⓑ `answer` = 1-base 번호 문자열 강제 — 위반 = **문항 전체 폐기**(F44의 "answer 필드만 제거" 해석은 여기 부적용: 정답 없는 생성 문항은 채점 불가라 응시에 쓸 수 없다) ⓒ **basis 서버 결정론 검증** — basis의 각 doc_no가 prepare 수집 집합에 실재해야 함(부재·범위 밖 = 문항 폐기, LLM의 매칭 판단을 신뢰하지 않는다 — F44 결정 ② 관례) ⓓ **복제 검출** — 생성 `content`를 근거 문서 정규화 텍스트에 `SourceMatcher`(§4.17 ⑥ 알고리즘·임계 그대로)로 대조해 **일치(커버리지 ≥0.6) = 복제 판정·문항 폐기**(응용 훈련이 목적 — 기출 통째 재출제는 실패. §4.17 ⑥의 역적용: 반입은 "원본에 없으면 의심", 생성은 "원본에 있으면 실패"). 폐기 사유는 `discarded[]`에 구조화(`invalid_item|invalid_answer|missing_explanation|bad_basis|duplicate_of_source`).
4. **저장(잡 말미 한 트랜잭션 — 결정 ⑤)**: 통과 문항만 — ⓐ 예약 루트 확인·생성(settings 포인터) ⓑ 런 분류 생성(이름 = `{scope_label} — {YYYY-MM-DD HH:MM}`) ⓒ documents INSERT(type='question', content 서두 마커 서버 부착, answer·explanation·choices 저장, `source_id=null`, `source_detail="AI 응용 생성 {YYYY-MM-DD}"` — **"N번" 패턴 금지**(F44 답지 매칭 키 오염 방지), **태그 미부여**(태그 규칙 자동 연결로 본류 유입되는 뒷문 차단 — **S24 개정**: F50이 mode별로 분기, 아래 "S24 개정 블록" 참조. 이 문장은 S19 시점 기준으로 보존)) ⓓ `category_documents` 연결(linked_by='applied_exam', sort_order=생성 순번) ⓔ `document_relations('derived_from','applied_exam')` 기록. 통과 0건 = 잡 실패(§4.11 error_info — DB 무변경). **미리보기 승인 단계가 없는 대신, 쓰기 목적지가 격리 분류로 한정**되는 것이 이 기능의 방어선이다(R7 관례의 명시적 예외 — 근거·대응은 R22).
5. **상태 조회(GET)**: `{status, progress, error_info, result?: {run_category_id, requested, generated, discarded: [{reason, count}], document_ids}}`. 잡 성공 = 저장 완료 — 이후 gen 상태가 TTL로 소실돼도 응시는 런 분류만으로 가능(exam/session — 아래).

**응시·제출·리포트 (F25 §4.14 재사용 — 차이 전수)**

- **응시 구성 = 기존 `POST /api/exam/session` 재사용(신규 세션 API 없음)**: subjects = `[{category_id: run_category_id}]` 1과목(회차 모의 패턴과 동일 — 전체 문항·`sequential`이 화면 기본값). 응답 = QuizQuestionOut 배열 — **정답·해설·basis 전부 부재**(basis 링크도 응시 전엔 힌트가 되므로 리포트에만 — 계약 수준 봉인, 불변 규칙 1). 재응시도 같은 경로(런 분류가 남아 있는 한 가능).
- **제출 = `POST /api/applied-exam/submit`**: 채점 코어·트랜잭션 규칙은 §4.14 그대로 — 전 문항 attempts INSERT(**mode='applied_exam'**, category_id=런 분류, 배치 공통 answered_at) + 오답 시 오답노트 생성 + SM-2 갱신 + study_progress = **배치 전체가 한 트랜잭션**(불변 규칙 2). 미응답 null = 오답. 검증 차이: `subject_category_id`가 **applied 루트(settings 포인터) 서브트리**에 속해야 한다(아니면 422 — 실전 문서를 applied로, 생성 문항을 실전으로 제출하는 교차 경로 차단).
- **리포트(제출 응답 — 제출 후이므로 정답·해설 공개)**: §4.14 리포트 + `results[]`에 **`basis: [{document_id, doc_no, title, type}]`**(document_relations 'derived_from'에서 파생 — R22 ② 사후 검토의 핵심) 추가. 이상 문항은 기존 **F30 오류 신고·재생성** 경로(생성 문항도 일반 문서라 그대로 동작).
- **이력 = `GET /api/applied-exam/history`**: mode='applied_exam' 그룹 파생(로직 재사용). `exam/history`(mode='exam')와 상호 불간섭 — 결정 ②의 목적.

**격리 규약 (본류 제외 지점 전수 — 구조적 격리, 필터 코드 아님)**

- **일반 퀴즈·실전 모의고사(F25)**: quiz/session·exam/session은 분류 범위로 출제한다 — 생성 문항은 실전 트리에 연결되지 않으므로 **자연 제외**(제외 필터 코드가 없어도 성립. 사용자가 런 분류를 명시 선택하면 출제됨 — "기본 제외"의 옵트인 예외로 수용).
- **SRS**: 생성 문항이 SRS에 들어가는 경로는 **응용 응시의 오답(불변 규칙 2 트랜잭션)뿐** — 그 카드는 srs/today에 정상 등장한다(**격리의 예외가 아니라 격리 저장을 택한 이유 그 자체** — 오답 복습 루프, §14 F45 ③). 그 외 유입 경로 0: flashcard 타입 아님·study 학습 트랙은 사용자가 런 분류를 열지 않는 한 무관·태그 미부여(규칙 자동 연결 차단 — 위 4-ⓒ. **S24 개정**: accumulate 모드는 태그를 부여하되 규칙 연계를 **제안 강제**로 묶어 "승인 없는 자동 연결 경로 0"은 그대로 유지 — 아래 S24 개정 블록).
- **탐색·검색·통계**: 문서 목록·검색에는 나타난다(숨기지 않는다 — 조용한 은닉보다 **격리 분류 경로 + content 마커 상시 표기**가 원칙). 분류 서브트리 기준 파생 뷰(시험별 통계·약점 분석·D-Day 부스트)는 실전 트리 기준이라 자연 제외, 전역 집계(히트맵·스트릭)에는 포함(실제 학습 활동이므로 — 명문화).
- **정리**: 런 분류·생성 문항의 삭제는 기존 분류 관리·소프트 삭제 경로 그대로(자동 만료·정리 없음 — YAGNI).

**DDL 변경 0건·Alembic 0건 — 재확인 근거 (2026-08-02, 결정 ①~⑦ 전건)**

- 이 절의 저장 지점 전수: **documents INSERT**(기존 컬럼 전부 — content 마커 포함) · **categories INSERT**(예약 루트·런 분류 — 기존 테이블 행 추가) · **category_documents**(`linked_by='applied_exam'` — 자유 텍스트 값 확장) · **document_relations**(`relation='derived_from'`·`created_by='applied_exam'` — 자유 텍스트 값 확장) · **attempts·review_notes·srs_cards·study_progress**(제출 채점 — 기존 트랜잭션 규칙, `mode='applied_exam'` 값 확장) · **settings 키 1개**(`applied_exam.root_category_id`) · **인메모리**(gen 상태 TTL 1시간·생성 잡). `answer_source`·게이트 판정·estimate는 응답 전용·DB 미저장(§4.17 관례). **새 테이블·컬럼·인덱스 0, Alembic 0. 신규 엔드포인트 5개**(prepare·generate·상태·submit·history — 응시 구성은 exam/session 재사용). §6.2는 mode·linked_by·relation·created_by **주석 갱신만**. 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지).

**구현 앵커 (2026-08-02 — 재탐색 방지용. 공유 앵커의 행 번호는 §4.20 말미 실측 참조)**

- 잡 큐·프롬프트 코드 내 조립·estimate 필드·`SourceMatcher` = **§4.20 구현 앵커 절의 실측 그대로**(`convert_service` 잡 큐·`_build_regenerate_prompt` 전례 · `fetch_service.estimate_usage` · `source_match.SourceMatcher`).
- 채점 코어 = `backend/services/exam_service.py`(§4.14 — 커밋 없는 공용 채점 함수·배치 트랜잭션·history 파생 로직. submit·history 재사용 지점) · 출제 자격 판정 = quiz_service(§4.14 관례).
- 신설 제안: `backend/services/applied_exam_service.py`(prepare·격리 분류 관리·검증 게이트·저장 트랜잭션) + `backend/routers/applied_exam.py` + `backend/schemas/applied_exam.py`.
- 프론트: 퀴즈 설정(§5.6)·모의고사 구성(§5.12) 확장 + `ExamRun`·결과 리포트 재사용(제출 엔드포인트 분기·basis 렌더) · `FetchImportWizard`(사용량 확인 스텝 전례) · `LlmJobProgress`·`LlmErrorInfo`(진행·오류) · zustand `examSession` 확장(applied 컨텍스트 — §7).

**S24 개정 블록 — F50 누적·1회성 모드 (계약 확정 2026-08-04, stage-24 착수 전 결정 ①~④ 해소분. 본문 보존 + 병기 방식 — §4.23 ⓑ 관례, 신설 절 없음)**

> 근거: 계획서 §14 F50(단일 출처 — 사용자 요청 원문·실측·결정 ①~④). 개정 대상은 위 결정 ①·저장 4-ⓒ·격리 규약의 **"태그 미부여"** 서술뿐 — 격리 저장·마커·기본 제외·채점 계약은 전부 불변. 개정 근거: "태그 미부여"의 실질은 **출처(검증 안 된 생성물)와 승인(자동 연결) 문제**였는데, 실측상 태그는 생성 호출의 출력 확장(추가 LLM 호출 0)으로 얻을 수 있고 규칙 연계를 제안 강제로 묶으면 "승인 없는 본류 유입" 뒷문은 여전히 0이다 — 사용자 요청(2026-08-04)으로 부분 개정(번복 절차: 계획서 §14 F50 등재 → 확정 → 본 블록).

- **① `mode` 파라미터**: `POST /api/applied-exam/{gen_id}/generate` body에 `mode?: 'accumulate' | 'oneshot'` 추가 — **미지정 = `accumulate` 기본**(사용자 확정 "누적이 default". 종전 동작(항상 태그 없음)과 다른 기본값임을 명시 — oneshot이 종전과 동일). 두 값 외 = 422(§3). AI 응용 탭 스텝 ①에 선택 UI(기본 누적 + 1줄 설명 "1회성은 태그를 만들지 않아 생성 출력이 조금 절약됩니다").
- **② accumulate = 태그 부여**: 생성 프롬프트 출력 스키마에 `items[].tags`(문자열 배열) 추가 — **같은 LLM 호출**(§14 F50 실측: 별도 호출 0·출력 토큰 소폭). 검증 = 반입 규격 tags 정규화 관례(§8.2) 재사용, **tags 필드 위반 = 태그만 무시·문항 유지**(태그는 채점 무관 부속 메타 — 검증 게이트 3의 폐기 사유에 추가하지 않는다). 저장 4-ⓒ 분기: accumulate = DocumentTag 저장 + 저장 후 `scan_document` 실행하되 **auto 규칙도 suggested 강제**(응용 생성물 한정 — 규칙 mode를 무시하고 제안함 승인 경유만. 자동 연결(linked) 경로 0 = 격리 원칙 유지) / oneshot = 종전 그대로(태그 미부여·스캔 없음). **"응용 생성물 한정"은 문서 대상 기준이다(2026-08-04 검토 반영 확정)** — 생성 직후 스캔뿐 아니라 규칙 일괄 적용(scan)·태그 수동 편집 재스캔 등 **모든 트리거에서** 대상 문서가 응용 생성물이면 suggested 강제(판정 지점 1곳 수렴 — 호출부 플래그 방식 기각: 생성 이후 경로가 새는 것이 검토에서 실증됨). 일반 문서의 auto 즉시 연결 의미론은 무변경.
- **③ oneshot = 태그 생략만**: 문서 저장·격리 분류·content 마커·SRS/일반 퀴즈 기본 제외·`derived_from` 근거 연결(비용 0 — 양 모드 공통)은 전부 종전 그대로(F45 결정 ① "일회용 기각"은 번복하지 않는다 — 불변 규칙 2). `suggest_relations`류 신규 개념연결 제안은 양 모드 모두 도입하지 않음(사전 미리보기 부재로 승인 지점이 없다 — 기존 `derived_from`으로 충족, YAGNI).
- **④ 소급 없음**: 기존 생성물 태그 자동 소급 없음(별도 LLM 호출 필요 — YAGNI, 수동 태그 편집(§5.3)로 갈음. 실수요 확인 시 계획서 먼저).
- **DDL 0건·Alembic 0건·신규 엔드포인트 0개 (2026-08-04 재확인)**: mode = 요청 파라미터·잡 레코드 값(인메모리), 태그 = 기존 tags/document_tags, 규칙 제안 = 기존 suggestions 수명주기(§4.9 계약 불변). 상태 응답 `result`에 `mode` 필드 순수 추가(표시용). 구현 중 어긋나면 착수 중단 후 보고(임의 확정 금지).
- 구현 앵커: `applied_exam_service`(프롬프트 출력 스키마·검증·저장 분기·scan 호출) · `tag_rule_service.scan_document`(suggested 강제 옵션 — 호출부 플래그, 규칙 의미론 자체는 무변경) · `AppliedExamPanel`(모드 선택 UI) · 작업 지시서 = `stage-24-applied-exam-mode.plan.md`.

### 4.22 반입 자기 개선 루프 — 실패 사례·개선 제안·회귀 재검증 (S20 — F46. **계약 확정 2026-08-02, stage-20 착수 전 결정 ①~⑦ 해소분**)

> **[S58](구현·검토 2026-11-10 · 실측 확정 · stage-58 §2 B)**: 경로 파라미터 `case_id`·`proposal_id`가 `^[A-Za-z0-9_-]{1,64}$` 불일치이거나 `improve/cases`·`improve/proposals` 밖으로 풀리면 **404 `NOT_FOUND`**(파일 접근 0 · R16 규약 적용). DDL 0.

> 근거: 계획서 §14 F46(단일 출처 — 배경·수집·채널 3계층·제안함·회귀·R23). 이 절은 착수 전 결정 ①~⑦의 확정 계약이며, 구현 중 이 계약과 어긋나는 필요(특히 DDL)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-20 DoD).
> 원칙 재확인: **완전 자동 수정 배제·자동 반영 금지**(모든 반영은 제안함 승인 경유 — R8 제안-승인 철학. 파일 쓰기는 아래 apply 1개 엔드포인트뿐) · **코드 자기 수정 금지**(자기 개선 상한 = 데이터(사례집)·프롬프트 층 — 코드 결함은 재현 패키지 인계) · 실행 전 LLM 사용량 안내(F35 원칙 — 수집은 비용 0이라 자동, **개선·회귀는 전부 수동 + estimate 확인 스텝**) · 오류 원문 API 미노출(§4.11 — 파일 저장은 로그 전용 관례) · 에러 규약 §3. **이 기능은 DB에 아무것도 쓰지 않는다**(저장은 전부 파일·인메모리 — 말미 재확인).

**착수 전 결정 ①~⑦ 확정 (2026-08-02)**

- **① `suggestions` 확장 방식 = 테이블 재사용 기각 — 파일 기반 별도 저장(`improve/proposals/`) + 제안함 "화면" 일반화**. 근거: 현행 `suggestions`는 `document_id`·`category_id` NOT NULL + `UNIQUE(document_id, category_id)`의 문서→분류 연결 전용 구조라, 개선 제안(문서·분류 무관·payload = 사례집 엔트리/프롬프트 수정안)을 넣으려면 컬럼 완화 + 타입·payload 컬럼 신설 = DDL이다. F21 확장("LLM 제안 일반 수신함")의 의미는 **UI 계층**에서 실현한다 — 제안함 페이지(`/suggestions`)가 두 수신함(분류 연결 = 기존 API 그대로 + 반입 개선 = 신규 API)을 함께 렌더하고 nav 배지는 pending 합산. **기존 suggestions API·테이블·제안 수명주기(§4.9)는 무변경**(계약 불변).
- **② 실패 사례 보존 = `improve/` 폴더 JSON 레코드 — cases·proposals 각 최근 50건(R18 상수 관례), git·백업(F27) 제외**. 손실 시 대가는 "사례 재수집"뿐(원본은 `sources/`에 있고 백업된다 — R18과 동일 논리, 자료 자체는 안전). DB 테이블화하지 않는 이유도 R18 그대로 — 사례는 본질적으로 소모성 작업 자산이고 테이블화하면 정리·마이그레이션 부담이 영구화된다. 중복 방지 = 같은 (kind, 원본 hash12) — report 사례는 (kind, document_id) — 기존 레코드가 있으면 신규 생성 대신 `count`·`last_seen_at` 갱신(§4.9 제안 중복 방지 관례의 파일판).
- **③ 사례집과 본문의 경계 = 부속 사례집 `prompts/convert.cases.md` 신설(본문과 분리 — git 관리)**. 사례집 = **실패 유형별 처리 예시(few-shot)·형식 지침만**, 본문(`prompts/convert.md`) = 정책 문장(창작 금지·대조 범위·answer_source·순수 JSON 규격)과 일반 규칙. 경계 규칙: 개별 사례의 처리 예시 = 사례집(기본 채널·저위험), 일반 규칙 문구의 교정 = 본문 수정 제안(중위험 — 아래 승인 규약), **정책 문장 = 어느 채널로도 수정 불가**(결정 ⑦ 잠금). 본문에 **본문 우선 조항 1줄**을 추가한다("부속 사례집은 예시일 뿐이며 본문 규칙과 충돌하면 본문이 우선한다" — 잠금 구간에 포함, R23 ① 드리프트 방어).
- **④ 제안 생성 트리거 = 수동 버튼만(실패 누적 임계치 자동 호출 기각)**. 근거: 자동 호출은 "실행 전 사용량 안내 없는 LLM 호출 금지"(F35)와 정면 충돌하고, 실패 직후 자동 생성은 마지막 실패에 과적합된 땜질 규칙을 유도한다(R23 ②). **수집(비용 0)은 자동, 개선(비용)은 수동** — 이것이 이 기능의 비용 경계다.
- **⑤ 회귀 재검증 범위·시점 = 수동 트리거 + 선택 사례만(1회 상한 10건), estimate 확인 스텝 필수**. 전체 일괄 재검증 기각 — 회귀는 사례당 완전한 재변환 비용이라 전량 실행은 비용 폭증이고, 개선 제안의 근거 사례 + 같은 유형 사례만 재검증해도 "개선이 측정 가능"이라는 목적(R23 ③)은 달성된다. 시점 = 승인 반영 후 사용자가 실행 — apply에 자동 후속 잡을 걸지 않는다(비용 동의 없는 LLM 호출 금지).
- **⑥ F30 신고 연결 = 신고 시점 자동 사례 수집(레코드 생성 — LLM 0·비용 0), F30 계약 불변**. `POST /api/documents/{id}/regenerate`(§4.10) 시작 시점에 `origin='report'` 사례 레코드를 부수 기록한다(신고 reason·문서 참조·source_detail 스냅샷). regenerate 요청·응답·플로우는 무변경이고 실패해도 신고를 막지 않는다(수집은 best-effort 부수 기록).
- **⑦ 프롬프트 수정 반영의 안전장치 = 정책 잠금 구간 확정**. `prompts/convert.md`의 정책 문장을 `<!-- policy-lock:start -->` ~ `<!-- policy-lock:end -->` 마커 구간으로 감싸고(stage-20에서 마커 삽입만 — 정책 문구 무변경), **서버가 적용 결과에서 잠금 구간의 개수·순서·내용 바이트 불변을 결정론 검증**한다(위반 = 422 거부). 앵커 문장을 서버 상수로 복제하는 방식은 기각 — convert.md 수동 수정 시 상수와 어긋나는 이중 출처가 된다(본문 자체가 단일 출처여야 한다). 생성 프롬프트의 "잠금 구간 수정 금지" 지시는 보조일 뿐 — 방어는 서버 검증이다(프롬프트는 약한 레버, R7 실측 그대로).

**① 실패 사례 수집 (자동 — LLM 0·비용 0)**

- **수집 지점 전수(3곳)**:
  1. **convert·fetch 잡 실패** — `error_info.kind ∈ {parse_failed, unsupported_format, invalid_output}`일 때(`origin='convert_job'|'fetch_job'`). **수집 제외 kind**: `too_large`(정책 상한 — 분할 안내가 대응, 개선 채널이 고칠 수 없음)·`rate_limit`·미설치/미로그인/타임아웃 등 환경 실패(개선 루프 대상 아님).
  2. **게이트 탈락** — convert·fetch preview 생성 시 `fabrication_suspect` 항목이 1개 이상이면 **잡 단위 1건**(`origin='gate'` — 항목 인덱스·건수를 detail에 기록, 50건 창 낭비 방지). `solved_answer`·`match_unavailable`은 수집하지 않는다(실패가 아니라 신호·원본 한계).
  3. **F30 신고** — 결정 ⑥(`origin='report'`, `kind='user_report'`).
- **레코드 형식**(`improve/cases/{case_id}.json` — 1파일 1사례, UTF-8 `ensure_ascii=False`, `case_id` = `fc_` + hex 6자):
  `{case_id, created_at, origin, kind, count, last_seen_at, engine?, source?: {path, hash12, filename}, document?: {id, doc_no, title}, preview_ref?, detail, llm_output_path?, regressions: []}`
  - `detail` = origin별 구조화 정보(error_info 사본 — **원문 제외**·게이트 항목 인덱스·신고 reason). `preview_ref` = `import/auto/` 보존 파일명(있으면 — 게이트 사례의 재현 재료).
  - **LLM 산출물 원문**(`invalid_output` 시): `improve/cases/{case_id}.output.txt`로 저장 — **로그 전용**(§4.11 관례. cases API 응답에는 `has_llm_output` bool만, 원문은 제안 생성 LLM 입력·재현 패키지 재료로만 쓴다).
- **보존·정리(결정 ②)**: cases 최근 **50건**(초과 시 오래된 것부터 삭제 — 부속 output 파일 동반 삭제). proposals도 50건 — 단 삭제 순서는 **결정 완료(applied/rejected/acknowledged) 먼저, pending은 최후**(대기 중 제안이 조용히 사라지지 않게). git·백업(F27) 제외.
- 수집은 전부 **best-effort 부수 기록** — 수집 실패(디스크 오류 등)가 원 플로우(잡·preview·신고)를 실패시키지 않는다(로그만).

**신규 엔드포인트 13개 (전부 [S20])**

| 메서드/경로 | 설명 |
|---|---|
| `GET /api/improve/cases?page=&size=&kind=` | 실패 사례 목록(§3 페이지 봉투 — 최신순). item = **상세와 동일한 전체 레코드 필드**(`detail`·`preview_ref`·`regressions` 포함 + `has_llm_output` bool — output 원문만 미포함. **구현 확정 2026-08-02**: 프론트가 목록·상세 공용 타입(`ImproveCaseItem`)으로 소비해 별도 요약형을 두지 않는다 — 총량 50건 상한이라 과대 응답 미성립) |
| `GET /api/improve/cases/{case_id}` | 사례 상세(재현 정보 — detail·source·preview_ref·regressions. 원문 미포함) |
| `DELETE /api/improve/cases/{case_id}` | 사례 제거(파일 삭제 — 노이즈 정리. 부속 output 동반 삭제) |
| `POST /api/improve/gen/prepare` | body `{case_ids: [...]}` — **입력 조립·견적만(LLM 0 · 비용 0)**. 아래 1 |
| `POST /api/improve/gen/{gen_id}/generate` | body `{engine?: 'auto'\|엔진id}` → `202 {job_id}` — 제안 생성 잡(convert 잡 큐 재사용 — kind `'improve_proposal'`, 동시 1개 · §4.11 progress 계약 그대로) |
| `GET /api/improve/gen/{gen_id}` | `{status, progress, error_info, result?: {proposal_ids, discarded: [{reason, count}]}}` |
| `GET /api/improve/proposals?status=` | 제안 목록(기본 pending — 제안함 화면이 소비). 응답 = **평면 배열(§3 페이지 봉투 아님 — 구현 확정 2026-08-02**: 총량 50건 상한이라 페이지네이션 무의미, 페이지 봉투는 cases만). item = `{proposal_id, kind, title, rationale, case_ids, status, created_at, decided_at}` |
| `GET /api/improve/proposals/{proposal_id}` | 상세 — **평면 필드(구현 확정 2026-08-02 — 중첩 `preview{}` 객체 없음)**: prompt_edit은 `preview_after`(적용 후 전문)·`policy_check`가 **최상위 필드**, casebook·code_issue는 `payload`가 이미 전문(엔트리/재현 패키지)을 보유해 추가 미리보기 필드 없음(아래 3) |
| `POST /api/improve/proposals/{proposal_id}/apply` | **승인 반영 — 이 기능의 유일한 파일 쓰기 경로**. 아래 4. pending 아니면 409, 정책 잠금 위반 422, 헝크 불일치 409 |
| `POST /api/improve/proposals/{proposal_id}/reject` | 거절 — `status='rejected'`·decided_at (pending 아니면 409) |
| `POST /api/improve/regression/prepare` | body `{case_ids: [...]}` — **회귀 견적만(LLM 0)**. 1~10건·`user_report` 포함 시 422("신고 사례는 자동 회귀 판정 대상이 아닙니다"). 응답 `{reg_id, case_count, estimate}` |
| `POST /api/improve/regression/{reg_id}/run` | body `{engine?}` → `202 {job_id}` — 회귀 재변환 잡(kind `'improve_regression'` — 사례별 순차) |
| `GET /api/improve/regression/{reg_id}` | `{status, progress, error_info, results: [{case_id, outcome, detail?}]}` — `detail` = **한국어 사람 말 문자열(구조화 객체 아님 — 구현 확정 2026-08-02**, 프론트가 그대로 렌더 · §4.11 원문 미노출 원칙 준수) |

**② 제안 생성 규약**

1. **prepare(LLM 0)**: `case_ids` 1~**20**건·실재 검증(부재 = 422). 입력 조립 = 선택 사례 레코드 + 원본 추출 텍스트 발췌(§4.17 ⑥ `extract_source_text` 재사용) + LLM 산출물 원문(있으면) + **현행 `convert.md`·`convert.cases.md` 전문**(수정 대상 문맥). 합계 **200,000자 상한**(§4.18 `too_large` 관례 — 초과 시 422 "사례 수를 줄여 주세요", LLM 호출 전 비용 0 차단). 응답 `{gen_id, case_count, estimate: {approx_input_tokens, assumed}}`(`fetch_service.estimate_usage` 필드 관례·chars/1.5 보정). gen 상태 인메모리 TTL 1시간 — 소실 = prepare 재실행(LLM 0이라 무비용). 프론트는 **확인 스텝 표시 후에만** generate 호출(F35·FetchImportWizard 전례 + 엔진·과금형 `billing` 표시).
2. **생성 잡(kind `'improve_proposal'`)**: 프롬프트 코드 내 조립(regenerate 전례 — `prompts/convert.md` 불변). 과업 = 사례 분석 → 제안 산출, **잠금 구간 수정 금지·정책 완화 금지 지시 포함**(보조 — 방어는 아래 서버 검증). 출력 = 순수 JSON `{"proposals":[{"kind":"casebook"|"prompt_edit"|"code_issue","title","rationale","case_ids":[...],"payload":{...}}]}`(위반 = `invalid_output` — §4.17 ⑤ 규율 그대로).
   - **kind별 payload**: `casebook` = `{entry_markdown}`(사례집 추가 엔트리) · `prompt_edit` = `{hunks: [{before, after}]}`(**치환 헝크 — unified diff 파서 불도입**: 각 `before`는 현행 본문에 **정확히 1회** 등장해야 하고 적용 = 문자열 치환. 결정론·검증 용이가 채택 근거) · `code_issue` = `{repro_markdown}`(재현 패키지 — 원본 참조 + 실패 기록 + 기대 동작 서술).
3. **서버 검증(제안 단위 — 결정론)**: ⓐ kind 화이트리스트 외 = 폐기(`invalid_kind`) ⓑ `case_ids` ⊆ 요청 사례 집합(부재·범위 밖 = 폐기 `bad_case_ref` — LLM의 대응 판단 불신, F44 결정 ② 관례) ⓒ `prompt_edit`는 즉시 적용 시뮬레이션 — before 0회/2회+ 일치 = 폐기(`hunk_unappliable`), **잠금 구간 접촉 = 폐기(`policy_locked`)** ⓓ payload 빈 내용 = 폐기(`empty_payload`). 통과 0건 = 잡 실패(§4.11 error_info). 폐기 사유는 `discarded[]` 구조화.
4. **저장**: 통과 제안을 `improve/proposals/{proposal_id}.json`(`pr_` + hex 6자, `status='pending'`)으로 저장 — LLM 비용 산출물의 디스크 보존(R18 논리). **저장 = 제안함 카드 등록이지 반영이 아니다** — 반영은 apply뿐.

**③ 제안함 일반화·승인 규약 (F21 확장 — UI 계층, 결정 ①)**

- 제안함 페이지(`/suggestions` — `pages/Suggestions.tsx`)에 수신함 2탭: **[분류 연결]**(기존 §4.9 — 무변경) + **[반입 개선]**(신규 — 실패 사례 목록·제안 생성 위저드·제안 카드·회귀 패널). nav 배지(`SuggestionsNavBadge`) = 두 pending 합산.
- 제안 카드 = kind 배지(사례집 추가 / 프롬프트 수정 / **코드 수정 필요**) + title + rationale + 근거 사례 링크. 상세 = 적용 미리보기 — prompt_edit은 헝크 before-after(`payload.hunks`) + **최상위 필드** `preview_after`·`policy_check: 'ok'|'violation'`(**평면 구조 — 구현 확정 2026-08-02**), casebook·code_issue는 `payload` 전문 그대로가 미리보기 재료 — **승인 전에 반영 결과 전문을 본다**(diff/미리보기 — R8·미리보기 승인 관례).
- **apply(kind별 반영 — 유일한 파일 쓰기)**:
  - `casebook`: `prompts/convert.cases.md` **말미 append**(엔트리 헤더 `## 사례 {case_id 목록}: {title}` — 서버가 부착). append 결과 사례집 총량 **20,000자 초과 = 422**("사례집이 상한을 넘습니다 — git에서 직접 정리하세요") — 땜질 규칙 무한 누적의 기계 상한(R23 ②).
  - `prompt_edit`: 헝크 순차 치환 적용 — 사전 검증 ① before 정확·유일 일치(불일치 = **409** "프롬프트 본문이 변경되었습니다 — 제안을 다시 생성하세요") ② 적용 결과의 **잠금 구간 개수·순서·내용 바이트 불변**(위반 = **422** — 결정 ⑦). 앱은 파일만 수정한다 — git 커밋·롤백은 저장소 워크플로 몫(자동 git 실행 없음. 이력·롤백 공짜는 git 관리 파일이라는 사실에서 온다 — R23 ④).
  - `code_issue`: **파일 쓰기 0** — 상태만 `'acknowledged'`(인계 완료)로 전환. 재현 패키지는 상세 화면에서 복사해 개발 세션에 전달한다(자동 이슈 등록·외부 전송 없음 — 자기 개선 상한).
  - 응답 `{applied: true, kind, result}` + `status='applied'`·decided_at. 결정 완료 제안의 재-apply/reject = 409(멱등 아님 — 이중 append 방지).
- **사례집 주입**: convert 변환 프롬프트 조립 시 `convert.cases.md`가 존재하고 비어 있지 않으면 본문 뒤 별도 섹션("부속 사례집")으로 첨부. 사례집의 삭제·정리 UI는 만들지 않는다 — append만, 정리는 git에서 직접 편집(YAGNI).

**④ 회귀 재검증 규약 (실패 사례 = 회귀 테스트 자산)**

1. **prepare(LLM 0 — 결정 ⑤)**: 1~**10**건(사례당 완전한 재변환 비용 — 보수 상한). estimate는 전 사례 입력 합계로 보수 계상(판별·파서 단계에서 끝나 LLM에 도달하지 않을 사례도 포함 — `assumed:true`). reg 상태 인메모리 TTL 1시간. 프론트 기본 선택 = 반영한 제안의 근거 사례 + 같은 kind 사례(사용자 조정 가능).
2. **회귀 잡(kind `'improve_regression'`)**: 사례별 순차 — `sources/` 원본을 hash12로 되읽어(불일치·부재 = 해당 사례 `outcome:'unavailable'`) 현행 변환 파이프라인(판별·추출·LLM 변환·검증·게이트 — 사례집 주입 포함) 재실행. **preview 미등록·`import/auto/` 미보존·DB 무기록** — 검증 전용, 반입 경로·대기열과 절연(재검증 통과분을 반입하려면 정규 반입 경로로 다시 — R7 우회 없음).
3. **판정(outcome)**: `'passed'`(원 실패 유형 미재발 — 구조화 오류 없이 변환 완료, gate 사례는 재변환 산출의 `fabrication_suspect` 미재발) · `'still_failing'`(같은 kind 재발) · `'failed_differently'`(다른 kind — detail에 병기) · `'unavailable'`(원본 접근 불가). 결과는 reg 상태 응답 `results[]` + **각 사례 레코드의 `regressions[]`에 append**(개선·퇴행이 수치로 남는다 — R23 ③).

**안전장치 전수 (재확인)**

1. **자동 반영 금지** — 이 기능의 파일 쓰기는 apply 1곳뿐(R8). 수집·생성·저장은 어떤 파일도 반영하지 않는다.
2. **코드 자기 수정 금지** — improve 계열이 쓰는 경로는 `improve/`·`prompts/` **한정**(backend/·frontend/·sources/·study.db 쓰기 0 — sources/는 읽기만, 규칙 4).
3. **정책 잠금**(결정 ⑦) — 서버 결정론 검증. 생성 지시·사람 승인은 보조 방어선.
4. **본문 우선 조항** — 사례집이 정책을 이길 수 없다(R23 ① — 사례집 엔트리의 정책 완화 시도는 기계 검사 불가하므로, 본문 우선 조항 + 승인 게이트가 방어).
5. **사례집 20,000자 상한** — R23 ② 과적합 누적의 기계 상한.
6. **수집 자동·개선 수동** — LLM 호출은 전부 prepare estimate 확인 스텝 뒤(F35).
7. **회귀는 반입 경로와 절연** — 검증 전용·DB 무기록.

**DDL 변경 0건·Alembic 0건 — 재확인 근거 (2026-08-02, 결정 ①~⑦ 전건)**

- 이 절의 저장 지점 전수: **`improve/cases/`·`improve/proposals/` JSON 파일**(각 최근 50건 — git·백업(F27) 제외, 결정 ②) · **`prompts/convert.cases.md`**(신설 — git 관리) · **`prompts/convert.md`**(apply 승인 반영·잠금 마커 삽입 — git 관리) · **인메모리**(gen·reg 상태 TTL 1시간 · 잡 kind 2종). **DB 쓰기 0**(suggestions 테이블·settings 포함 전부 무변경 — DB에 아무것도 쓰지 않는 첫 기능. **예외 명문화(구현 확정 2026-08-02, 검토 경미 ⑧)**: improve 잡이 엔진 `rate_limit`로 실패하면 **공용** 엔진 한도 기억(`remember_limit` → settings)이 동작한다 — 이 기능 고유 데이터가 아니라 전 LLM 잡 공통의 기존 경로라 "이 기능의 저장은 DB 밖" 원칙과 충돌하지 않음). `sources/`·`import/auto/`는 **읽기 전용 참조**. **새 테이블·컬럼·인덱스 0, Alembic 0. 신규 엔드포인트 13개**(cases 3 + gen 3 + proposals 4 + regression 3). 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지).

**구현 앵커 (2026-08-02 — 재탐색 방지용. 공유 앵커의 행 번호는 §4.20 말미 실측 참조)**

- 수집 훅 지점: `convert_service` 잡 실패 처리(`_worker` — error_info 확정 직후)·fetch 잡 동일 지점 · `import_service._item_warnings`(fabrication 판정 집계 후 — preview 생성 경로) · `start_regenerate_job`(F30 — §4.20 앵커 2000행 부근).
- 잡 큐·프롬프트 코드 내 조립·estimate 필드·원본 추출 = §4.20 앵커 그대로(`convert_service` 잡 큐 · `_build_regenerate_prompt` 전례 · `fetch_service.estimate_usage` · `source_match.extract_source_text`·`SourceMatcher`).
- 신설 제안: `backend/services/improve_service.py`(사례 저장소·수집 API·프루닝·prepare·제안 검증·apply·정책 잠금 검증·회귀) + `backend/routers/improve.py` + `backend/schemas/improve.py`.
- 프론트: `pages/Suggestions.tsx`(2탭 일반화) · `components/SuggestionsNavBadge.tsx`(합산) · `FetchImportWizard`(확인 스텝 전례) · `LlmJobProgress`·`LlmErrorInfo`(진행·오류 재사용) · 신설 `components/ImproveInbox.tsx`(사례 목록·제안 카드·회귀 패널 — 이름은 구현 재량).

### 4.23 엔진 운용 제어 — 활성 토글·모델 선택·선택 UI 게이팅 (S21 — F47. **계약 확정 2026-08-03, stage-21 착수 전 결정 ①~⑥ 해소분**)

> 근거: 계획서 §14 F47(단일 출처 — 배경·ⓐⓑⓒ·근거·순서 관계). 이 절은 착수 전 결정 ①~⑥의 확정 계약이며, 구현 중 이 계약과 어긋나는 필요(특히 DDL)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-21 DoD).
> 원칙 재확인: **엔진 레지스트리의 정본은 §4.17** — 이 절은 §4.17 ①②③과 `engine` 파라미터 수용 절(§4.11·§4.13·§4.20·§4.21·§4.22)의 **개정 지점을 전수 명시**하는 방식을 취한다(§4.17 본문은 S15~S20 시점 기준으로 보존 + 개정 예고 1줄 병기 — §4.11이 §4.17을 예고한 관례 그대로). 설정 저장은 settings 재사용(자격증명 secrets.json 원칙과 무관 — 이 절은 자격증명을 다루지 않는다) · 오류 원문 노출 금지·서버 완성 문장(§4.11) · 에러 규약 §3 · **이 절의 계층은 전부 LLM 호출 0**(설정·상태·시작 전 검증 — 비용 0).

**착수 전 결정 ①~⑥ 확정 (2026-08-03)**

- **① 활성 토글 저장 = settings 키 1개 `llm.disabled`(비활성 엔진 id 배열 — 부정 목록) 확정**. 예 `["claude-api"]`, 키 부재·빈 배열 = 전 엔진 활성. **부정 목록 채택 근거**: 새 엔진이 레지스트리에 추가돼도 기존 설정에서 **기본 활성**으로 합류한다(`llm.priority` 누락 id 보충과 같은 전방 호환 원칙 — 긍정 목록(`llm.enabled`)이면 신 엔진이 조용히 꺼진 채 시작). 엔진별 boolean 키(`llm.enabled.{id}`) 분산은 기각 — 배열 1키가 `llm.priority` 관례와 일치하고 일괄 조회·저장이 단순하다. **알 수 없는 id는 읽기 시 무시**(전방 호환), 쓰기는 항상 레지스트리 등재 id만. legacy 별칭(`'cli'|'api'`)은 §4.17 ① 관례대로 읽기 시 매핑.
- **② 후보 자격 일관 개정 = "`available()` && enabled"**. `enabled` = `llm.disabled`에 미포함. `available()`의 의미(설치·로그인·키)는 불변 — enabled는 **직교하는 사용자 의사 축**이다(꺼진 엔진도 진단·카드 표시는 정상 동작, 켜면 즉시 복귀). 개정 지점 전수는 아래 ⓐ. **신규 오류 kind 0** — 후보 0의 처리는 **원인별 이원화(2026-08-03 검토 반영 개정 — 종전 "기존 경로 일괄 유지" 문장은 resolve의 최종 폴백(priority[0])이 꺼진 엔진을 반환·실행할 수 있어 DoD 1과 모순임이 검토에서 실증돼 개정)**: ⓐ **비가용-전멸**(enabled 엔진은 있으나 전부 미설치·미로그인·키 미등록 — 환경 문제) = 기존 경로 그대로 — resolve 최종 폴백은 **priority 중 첫 enabled 엔진**(available 무시)으로 좁히고, 그 호출 실패가 기존 미설치·미로그인·키 error_info로 안내한다(신규 kind 0). ⓑ **꺼짐-포함 전멸**(enabled 엔진 0 — 사용자가 전부 껐다) = **auto 포함 잡 시작 전 422**(결정 ⑥의 명시 예외 1건 — "모든 엔진이 꺼져 있습니다" 서버 완성 문장). 근거: enabled는 **사용자 의사의 하드 게이트**다 — 비가용은 환경이 막은 것이라 실행 시도→구조화 실패 안내가 맞지만, 전부 껐는데 실행을 시도하는 것은 F47의 존재 이유(꺼진 엔진 호출 경로 0 — DoD 1) 위반이다. 422는 LLM 0·비용 0·잡 0이라 결정 ⑥의 동기 에러 논리와 정합. 프론트 안내는 §5.11 카드 1줄 그대로.
- **③ 모델 선택 = 엔진 레지스트리 수준 확장 확정**(응용 모의고사 전용 옵션 기각 — 계획서 §14 F47 ⓑ). 레지스트리 항목에 `models`(선택 가능 모델 소목록 — **하드코딩**)·`default_model`을 두고, settings 키 1개 **`llm.models`**(JSON 오브젝트 `{엔진id: 모델id}`)에 선택을 저장, **`invoke()` 공통 경로에서 적용**한다(claude-cli `--model` · claude-api SDK model 인자 · codex-cli `-m`). 공통 경로 1곳이므로 **전 잡 kind에 일관 반영**(convert·fetch·regenerate·answer_key·explain·applied_exam·improve_proposal·improve_regression — kind별 분기 금지). **자유 텍스트 모델 입력은 하지 않는다(기각 확정 — 재제안 시 근거 필요)**: 개인용 규모에서 소목록+기본값으로 충분하고(YAGNI), 자유 입력 오타는 LLM 호출 후 런타임 실패로만 드러나 "원문 노출 금지 + 서버 완성 문장" 원칙 아래 새 오류 분류 표면만 늘린다 — 소목록은 검증·표시명·과금 특성이 결정론적이다. **legacy `llm.api_model`은 읽기 별칭**: `llm.models['claude-api']` 부재 시 `llm.api_model` 값을 읽고(§4.17 ① legacy 관례), 쓰기는 항상 `llm.models`.
- **④ 모델 소목록 구체 값 = 구현 단계 실측·확정 과제로 이월(계약 문장으로 고정)**: 각 엔진의 `models` 소목록(엔진당 2~4개)·`default_model`은 stage-21 구현 시 **실측**(CLI `--model`/`-m` 수용값 확인 · API 모델 id 즉석 검증 호출)으로 확정해 **레지스트리 상수에 하드코딩**하고 stage-21 완료 기록과 이 절에 기입한다. 실측 전 불변 조건: **무설정 시 동작 불변** — CLI형의 `default_model`은 `null`(모델 인자 미전달 = 사용자 CLI 구성 기본, 현행 동작), claude-api는 현행 `llm.api_model` 기본(`claude-sonnet-5` — §4.11)을 승계. `llm.models`의 값이 소목록에 없으면(소목록 개정 뒤 구 설정 잔존) **무시하고 기본값 폴백**(조용한 오호출 방지 — 전방 호환).
  - **실측 확정 결과(2026-08-03, stage-21 구현)**: `claude --help`(무과금)가 `--model` 플래그의 수용 형태로 별칭(`sonnet`|`opus`|`fable` 등)·전체 id를 명시 → **claude-cli = `[{"sonnet","Sonnet"},{"opus","Opus"}]`, `default_model=null`**. `codex exec --help`(무과금)는 `-m, --model <MODEL>` 플래그 존재만 확인되고 수용 가능한 모델 id 목록은 문서화돼 있지 않음 → **codex-cli = `[]`(빈 배열), `default_model=null`**(추측 하드코딩 금지 — 소목록이 채워지기 전까지 `-m` 플래그는 실질적으로 전달되지 않는다). **claude-api = `[{"claude-sonnet-5","Sonnet 5"},{"claude-opus-5","Opus 5"},{"claude-haiku-4-5-20251001","Haiku 4.5"}]`, `default_model="claude-sonnet-5"`**(§4.11 현행 승계, 유료 API 호출로 모델 id를 개별 검증하지는 않음 — 무설정 시 동작 불변이 안전망).
- **⑤ `GET /api/llm/status` 확장 = `engines[]`에 필드 4종 순수 추가**: `enabled: bool` · `models: [{id, label}]` · `default_model: string|null` · `selected_model: string|null`(**유효 적용값** — 소목록 검증·legacy 별칭·기본값 폴백을 거친 실제 invoke 적용 모델. null = 모델 인자 미전달(CLI형 기본). **2026-08-03 검토 반영 문장 정정**: `default_model`이 있는 엔진(claude-api)은 selected가 null이 될 수 없으므로 S8 select는 그 엔진에서 "엔진 기본" 빈 옵션을 렌더하지 않는다 — API는 항상 구체 모델로 호출되며 '기본' = `default_model` 그 자체다. CLI형(기본 null)만 "엔진 기본(미전달)" 옵션을 가진다). **톱레벨·기존 필드 전부 불변**(§4.17 ② 계약 유지 — S15 배열 교체 같은 파괴 변경 아님, 프론트는 모르는 필드 무시 관례). 저장은 기존 `PUT /api/settings` 재사용 — **신규 엔드포인트 0개**.
- **⑥ 서버 방어 = 명시 지정 엔진이 비가용·비활성이면 잡 시작 전 422 동기 거부**. `engine` 파라미터에 **auto가 아닌 엔진 id를 명시**했는데 그 엔진이 `available():false` 또는 `enabled:false`면 **HTTP 422(`VALIDATION_ERROR`) + 서버 완성 문장**(예: "Claude API 엔진이 '사용 안 함' 상태입니다 — 설정에서 켜거나 다른 엔진을 선택하세요" / 비가용은 사유별: 설치·로그인·키 안내)으로 잡을 시작하지 않는다. **`error_info` 채널이 아닌 근거**: error_info는 잡 실행 중 실패의 구조화 채널이고, 이 검증은 **잡 생성 전(LLM 0·비용 0)** 동기 검증이라 §3 에러가 관례다(§4.20 ①-1 "잡이 아니므로 동기 에러"·F45 prepare 422 전례). **auto는 검증하지 않는다** — auto의 후보 산출 자체가 ②를 반영하므로 비활성 엔진은 애초에 후보가 아니다. **명시 예외 1건(2026-08-03 검토 반영)**: enabled 엔진이 0(전 엔진 꺼짐)이면 auto도 잡 시작 전 422 — 결정 ② ⓑ 참조. 적용 지점 전수·공통 헬퍼는 아래 ⓒ.

**ⓐ 활성 토글 — 기존 절 개정 지점 전수 (후보 자격 "`available()` && enabled")**

| 개정 대상 | 개정 내용 |
|---|---|
| §4.17 ① `available()`(폴백 후보 자격) | 후보 자격 = **`available()` && enabled**. `available()` 정의 불변 — 후보 산출 함수 1곳에서 enabled를 함께 판정(호출처별 분기 금지 — stage-21 DoD) |
| §4.17 ③ auto 해석 | `auto` = priority 배열 첫 **available && enabled** 엔진 |
| §4.17 ③ 다음 후보 규칙 | 실패 엔진의 priority 다음 위치부터 첫 **available && enabled** 엔진. `error_info.fallback_available`·`fallback_engine`도 같은 후보 함수에서 파생(의미 일반화 — 필드명·타입 불변) |
| §4.17 ③ 요청 파라미터 `engine` | 명시 지정 + 비가용·비활성 = **422**(결정 ⑥ — 종전 "legacy 값 수용" 계약은 불변, 422는 값 형식이 아니라 상태 검증) |
| §4.17 ② status | `engines[]` 필드 4종 추가(결정 ⑤ — 순수 추가) |

- 한도 기억(`llm.last_limit`)·헬스·진단 캐시는 **불변**(엔진 id 키 그대로 — 꺼진 엔진의 기록도 유지, 켜면 그대로 복원). auto 과금 동의 UI(§4.17 ②)도 불변 — metered 엔진(claude-api)을 끄면 후보에 없으므로 자연히 뜨지 않는다(조건부 서술 그대로).
- 폴백 ask 정책의 [다시 시도] 버튼(§4.17 ③)은 `fallback_engine`(이미 available && enabled로 산출된 다음 후보)로 재요청하므로 **별도 게이팅 불요** — 422가 나는 경로가 원리상 없다(사이 시점에 사용자가 끈 미세 레이스는 422 문구 렌더로 수용 — 개인용).

**ⓑ 모델 선택 — 레지스트리 확장·invoke 공통 적용**

- **레지스트리 항목 인터페이스 확장**(§4.17 ① 개정): `models: [{id, label}]`(하드코딩 소목록) · `default_model: string|null` 추가. `invoke()`는 **유효 선택 모델**(= `llm.models[엔진id]`가 소목록에 있으면 그 값, 아니면 `default_model`)을 엔진별 전달 방식으로 적용 — claude-cli `--model {id}`(null이면 플래그 미전달) · claude-api SDK `model={id}` · codex-cli `-m {id}`(null이면 플래그 미전달).
- **요청 단위 모델 오버라이드 파라미터는 만들지 않는다**(엔진별 저장 설정만 — 과설계 금지. 필요가 실측되면 계획서 먼저). (**S22 개정 예고**: 필요가 사용자 요청으로 실측돼(2026-08-03 — 계획서 §14 F48 ⓒ) **§4.24 ④가 이 결정을 개정**한다 — 잡 시작 8곳 `model?` 파라미터. 이 문장은 S21 시점 기준으로 보존.)
- estimate·사용량 안내(F35 관례)는 **불변** — 모델별 단가 세분화는 하지 않는다(`assumed` 대략치 관례 그대로).

**ⓒ 엔진 선택 UI 게이팅 — 노출 지점 전수·서버 방어 적용 지점 전수**

- **공용 EngineSelect(프론트 신설 1개 — 이름은 구현 재량)**: `status.engines`에서 파생 렌더. `available:false` 또는 `enabled:false` 엔진은 **선택 불가(비활성 표시) + 사유 1줄**. 사유 라벨 4종(프론트 파생 — null 필드 미렌더 관례 연장): `enabled:false` → **"사용 안 함"**(사용자 의사 — 비가용과 중복 시 이것이 우선) · `installed:false` → **"설치 필요"** · `logged_in:false` → **"로그인 필요"**(주: 현행 `available()` 구현이 CLI형에서 로그인 여부를 available에 반영하지 않는 한 이 라벨은 도달하지 않을 수 있다 — 게이팅 정본은 available이며 라벨은 전방 호환으로 유지, 2026-08-03 검토 기록) · `key_registered:false` → **"키 미등록"**. **[다시 확인] 연계**: 진단 캐시 TTL 60초로 상태가 뒤늦을 수 있으므로 게이팅 UI에 [다시 확인] 버튼을 함께 두고 **기존 F34 CLI 카드의 재진단 경로를 그대로 재사용**한다(신규 API 0 — 재진단 트리거의 구체 형태는 기존 구현 실측 재사용, 신설 금지).
- **노출 지점 전수(프론트)**: ① 반입 변환의 engine 선택(§5.9 — 파일·URL 시작 화면) ② FetchImportWizard 사용량 확인 스텝(§5.9 ③ — 사용 엔진 표시·선택) ③ 응용 모의고사 AI 응용 탭 엔진 선택(§5.12) ④ F44 답지 process·explain / F46 개선·회귀 위저드의 엔진 선택(§5.11·§5.13 — 같은 공용 컴포넌트로 수렴). 지점별 개별 구현 금지 — 컴포넌트 1개 교체로 전 지점 일관.
- **서버 방어 적용 지점 전수(백엔드 — 결정 ⑥의 422, 공통 헬퍼 1개·이원화 금지)**: `engine` 파라미터를 받는 잡 시작 엔드포인트 **8곳** — `POST /api/convert`(§4.11) · `POST /api/documents/{id}/regenerate`(§4.10·§4.17 ③) · `POST /api/fetch/import`(§4.13) · `POST /api/import/answer-key/{key_id}/process`(§4.20) · `POST /api/documents/{id}/explain`(§4.20) · `POST /api/applied-exam/{gen_id}/generate`(§4.21) · `POST /api/improve/gen/{gen_id}/generate`(§4.22) · `POST /api/improve/regression/{reg_id}/run`(§4.22). 프론트만 믿지 않는다(게이팅은 UX, 방어는 서버).

**DDL 변경 0건·Alembic 0건 — 재확인 근거 (2026-08-03, 결정 ①~⑥ 전건)**

- 이 절의 저장 지점 전수: **settings 키 2개**(`llm.disabled` 배열 · `llm.models` 오브젝트 — settings는 키-값 자유 텍스트라 DDL 무관, `home.layout`·`llm.priority` 전례) · **레지스트리 상수**(models 소목록·default_model — 코드) · **status 응답 필드**(파생값 — DB 미저장). legacy `llm.api_model`은 읽기 별칭만(삭제·마이그레이션 없음 — §4.17 legacy 관례). **새 테이블·컬럼·인덱스 0, Alembic 0, 신규 엔드포인트 0**(status 필드 추가 + settings PUT 재사용 + 기존 시작 엔드포인트 8곳의 422 검증 추가뿐). 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지).

**구현 앵커 (2026-08-03 — 파일 수준. 행 번호는 구현 시 실측)**

- 백엔드: `backend/services/llm_engine_service.py`(S15 레지스트리 — 항목 인터페이스·`available()`·진단 캐시·후보 산출 함수가 이 파일에 수렴돼 있어야 정상. 후보 함수 1곳 개정 + `models`/`default_model` 추가 + enabled 판정) · `backend/services/convert_service.py`(잡 시작 시 engine 해석·invoke 호출 지점 — 422 공통 헬퍼 삽입) · 각 시작 라우터 8곳(위 ⓒ — 헬퍼 호출만) · settings 라우터(§4.10 — 키 2개는 자유 키-값이라 코드 변경 없음이 정상).
- 프론트: `components/settings/LlmEngineSection.tsx`(S15 카드 목록 — 토글·모델 select 추가) · 신설 공용 EngineSelect + 교체 지점 4곳(ⓒ — `pages/Import.tsx`·`FetchImportWizard`·응용 탭(§5.12)·answer-key/improve 위저드) · `api/types.ts`(LlmStatus engines 필드 4종 추가).

### 4.24 LLM 작업 센터 — 전역 잡 목록·취소·대기열 일시정지·요청 단위 모델 (S22 — F48. **계약 확정 2026-08-03, stage-22 착수 전 결정 ①~⑥ 해소분**)

> **[S58](구현·검토 2026-11-10 · 실측 확정 · stage-58 §2 F)**: 잡 TTL(1h — 값 무변) 삭제 대상 = **종료 잡(`done`·`error`·`cancelled`)만**, 기준 시각 = 종료 시각(없으면 생성 시각). 대기·실행 중 잡은 TTL로 사라지지 않는다. 응답 계약 무변 · DDL 0.

> 근거: 계획서 §14 F48(단일 출처 — 배경(2026-08-03 사용자 요청 4건)·ⓐⓑⓒⓓ·순서 관계). 구현 중 이 계약과 어긋나는 필요(특히 DDL·잡 영속화)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-22 DoD).
> 원칙 재확인: **잡 큐의 정본은 §4.10·§4.11** — 인메모리 잡 레코드(`job_runner.JOBS`·TTL — **[S70] 포인터 정정(2026-12-08 · FB-56ⓒ)**: S22 작성 시점 표기는 `convert_service._JOBS` · stage-69에서 `services/job_runner.py`로 추출 · `convert_service._JOBS`는 같은 객체의 재수출 ← **`[S71]` 정정(2026-12-09)**: stage-71에서 `convert_service.py` 소멸 · 재수출 제거 — 정본 `job_runner.JOBS`뿐)·convert 잡 큐 **동시 1개**(← `[S70]` 구현 확정 2026-12-08: 레인 2개 × 레인당 1 — §4.37)는 불변이고, 이 절은 그 위에 **조회·제어 계층**을 얹는다(잡 실행·진행 계약(§4.11 `progress`·`error_info`) 무변경). 전 잡 kind 8종(convert(파일·URL)·fetch·regenerate·answer_key·explain·applied_exam·improve_proposal·improve_regression — **[S70] 정정(FB-56ⓒ)**: S22 시점 수 · **현행 코드 실측 10종** = + `split_analyze`(§4.25) · `explain_extra`(§4.35) · 등록 = `convert_service.py`의 `job_runner.register_handler` 10건 ← **`[S71]` 정정**: 등록 10건의 현행 위치 = `services/jobs/__init__.py` · 핸들러 = `services/jobs/<kind>.py` 10파일)이 **같은 잡 큐·레코드를 공유**하므로 목록 1개가 전 kind를 덮는다(현행 실측). 서버 완성 문장·원문 노출 금지(§4.11) · 에러 규약 §3 · **이 절의 신규 엔드포인트는 전부 LLM 호출 0·DB 쓰기 0**(인메모리 조회·플래그 — 비용 0).

> **[S54] 추기(편성 2026-09-27 · Design v1.69 — 후보안 · 사용자 확정 대기)**: 캡처 정제 잡 kind **`capture_refine`**(§4.33)이 같은 큐·레코드에 합류한다(kind 9 → **10**종 · 순수 추가). `ref = { capture_id }` · `label` = 서버 완성("캡처 정제 — 사진 09-27 14:03") · ⓒ 요청 단위 `model?` 적용 지점 8 → **9곳**(`POST /api/capture/{id}/refine`) · 취소·일시정지·목록 계약 무변 · 프론트 `jobRoutes.ts` → `/capture/{capture_id}`. 정본 = `stage-54-capture-slice-1.plan.md` §2 G.

> **[S56] 추기(편성 2026-11-08 · Design v1.72 → 구현 실측 확정 2026-11-08 · Design v1.73 — 계약 그대로 · `_job_list_item` `run_id` · `jobRoutes.ts` `?run=` 실측 · 편차 0)**: 잡 목록 항목에 **`run_id?: int | null` 순수 가산** — 반입 계열 잡(convert·fetch·split_analyze·answer_key)이 반입 건(§4.34)에 속하면 시작 시 잡 레코드에 심은 `_run_id`를 그대로 옮긴다(**DB 조회 0 유지** — ① "인메모리 파생·DB 쓰기 0" 불변 · 다른 kind·레거시 잡 = null). `ref` 표(ⓓ) 무변. 프론트 `jobRoutes.ts`: `run_id`가 있으면 위 4 kind 전부 → **`/import?run=<run_id>`**(카드 강조) · 없으면 현행 라우트(레거시 잡 호환). 잡 목록은 여전히 TTL 1h·재시작 소실 — **영속 이력은 run(§4.34)이 맡는다**(이 절 ①의 "이력 테이블 없음" 입장은 잡 레코드에 한해 유지). 정본 = `stage-56-import-runs.plan.md` §2 D-I4·D-I6.

> **[S57] 추기(편성 2026-11-09 · Design v1.74 → 구현 실측 확정 2026-11-09 · Design v1.75 — 계약 그대로 구현 · 편차 0 · API 실측 = 큐 일시정지 상태에서 `POST /api/convert`로 만든 `queued` 잡 항목의 `run_label` = run `label`(지시서 V-2 ⓒ의 비지원 포맷 실패 경로 대신 순서 변경 실측 — LLM 도달 0 보장 · 계약 무관) · 검토 미확인 의심 1 = `start_with_run`에서 잡 라벨이 None이면 `run_label`도 null(아래 "run 라벨 = 잡 라벨" 문언 그대로 · 프론트 폴백 존재 · 실경로 미확인) · FB-36 · 지시서 `stage-57-import-minor-bundle.plan.md` §2 F·G 정본)**: 잡 목록 항목에 **`run_label?: string | null` 순수 가산** — 그 잡이 속한 **반입 건(run)의 라벨**(시작 시점 스냅숏 · 서버 완성 문구 · 파일명·URL·회차 수준 — 정답·해설·LLM 산출 원문 0). 잡 `label`(잡별 문구 — 분할 조각은 조각별)과 **별개 필드**이고 `label`·`ref`·`run_id` 계약은 무변. 심는 방법 = 잡 레코드 `_run_label`을 **run과 잡이 만나는 4지점**에서 인메모리로 설정(`start_with_run`(파일·URL·사이트 — run 라벨 = 잡 라벨) · `note_split_enqueued`(분할 조각 잡 전부) · `note_job_assigned`(답지) · `split/{id}/analyze` 잡 시작 직후) → `_job_list_item`은 값을 그대로 옮긴다(**목록 조회 DB 0 유지** — ① 불변 · 심는 쪽은 요청 흐름에서 run 라벨 읽기 1회 · 쓰기 0 · best-effort). 비반입 kind·레거시 잡·심기 전 찰나 = `null`(프론트 폴백 = 그룹 첫 잡의 `label`). 용도 = 작업 센터 **run 그룹 헤더**(§5.14 S57 — 같은 `run_id` 잡 2개 이상을 한 묶음으로 · [모두 취소]·[목록에서 지우기]는 **기존 `cancel`·`DELETE` 엔드포인트의 클라이언트 순차 호출** — 서버 일괄 API 0). **DDL 0 · 신규 엔드포인트 0 · 잡 kind 0.** 구현 앵커: `services/convert_service.py` `_new_job_base`·`_job_list_item`·`set_job_run_label`(신설) · `services/import_run_service.py` `plant_run_label`(신설) · `routers/split.py` `start_analyze` · `schemas/llm.py` `JobListItem`.

> **[S59] 추기(편성 2026-12-04 · Design v1.77 → 구현 실측 확정 2026-12-04 · Design v1.78 — 계약 그대로 · `_job_ref`·`jobRoutes.ts` 실측 · kind는 스키마상 plain `str`이라 `schemas/llm.py` 무변 · FB-41 · 지시서 `stage-59-extra-explanation.plan.md` §2 I 정본)**: 추가 해설 잡 kind **`explain_extra`**(§4.35)가 같은 큐·레코드에 합류한다(순수 추가 — 코드 실측 kind 9종 → 10종 · `[S54]`의 `capture_refine`은 미구현 후보라 별개 집계). `ref = { document_id }`(`regenerate`·`explain`과 같은 행) · `label` = 서버 완성("『DOC-0001 제목』 추가 해설") · ⓒ 요청 단위 `model?` 적용 지점 +1(`POST /api/documents/{id}/explanation-extra` — 공통 헬퍼 `_resolve_engine_and_model` 그대로) · ⓓ 복원 화면 = `/docs/:id`(공용 해설 블록 — screens §5.3 `[S59]` · 다른 해설 표면에서도 같은 훅으로 복원) · 취소·일시정지·TTL·목록 계약 무변 · **목록 항목에 산출 원문 0 유지**(추가 해설 본문은 §4.35 상태 조회·문서 응답으로만).

> **[S70] 추기(편성 2026-12-08 · Design v1.89 → 구현 실측 확정 2026-12-08 · Design v1.90 — 계약 그대로 · 편차 = `lane`은 서비스 목록 dict가 아니라 응답 스키마 `JobListItem`이 kind로 파생(HTTP 응답에는 항상 존재) · 보존 정리 DELETE가 목록 폴링에 24시간 1회 이하 편승(ⓛ의 "DB 접근 0"은 조회에 한함) · 세부 = §4.37 "구현 실측" · V3-06 잡 영속화 · 정본 = §4.37 + 지시서 `stage-70-v3-job-persistence.plan.md` §2)**: 이 절이 전제한 **"저장 지점 = 인메모리뿐 · 재시작 시 목록 전체 소실 · 동시 1개"가 바뀐다**(① · ③ · 말미 "잡 이력 영속화는 하지 않는다"의 개정 — 아래 문단들은 S22 확정 당시 원문으로 두고 이 추기가 우선한다). ⓘ 잡 메타가 **`jobs` 테이블**(마스터 §6.2)에 기록되고, 재시작 뒤 대기 잡은 재투입 · 실행 중이던 잡은 `interrupted`로 닫힌다 ⓙ 목록 항목 `status`에 **`'interrupted'` 값 1종 가산**(목록 전용 · 종료 묶음에 정렬 · `error_info` 채움) · 항목 **`lane: 'bulk'|'interactive'` 가산** ⓚ 큐 = **레인 2개 × 레인당 동시 1**(`queue.concurrency` 값 1 유지 — 의미 = 레인당) · 일시정지 = 두 레인 공통 · 취소·지우기의 상태 코드·문구 무변(`interrupted` 잡의 취소 = 409 · 지우기 = 가능) ⓛ 목록 노출 창 = **종전 TTL 1시간 그대로**(조회는 여전히 메모리 파생 — 폴링의 DB **조회** 0 · 취소·지우기·등록은 DB 쓰기 1회가 붙는다 · 보존 정리 = 폴링 편승 24시간 1회 이하 DELETE — §4.37 ⑥) ⓜ 일시정지 플래그는 여전히 재시작 시 해제 ⓝ ⓑ "재시작 버튼을 두지 않는다"는 `interrupted`에도 그대로 적용. **신규 엔드포인트 0 · 잡 kind 0.**

**착수 전 결정 ①~⑥ 확정 (2026-08-03)**

- **① 전역 잡 목록 = 신규 `GET /api/llm/jobs` 1개 확정** — 인메모리 잡 레코드에서 **파생**(별도 저장·이력 테이블 없음). 항목 `label`은 **서버가 완성한 한국어 문구**(예: "『2023_2회_기출.pdf』 변환" — §4.10 `notes` 관례: 프론트 포맷 분기 금지), `ref`는 kind별 참조 id(아래 ⓓ 표 — 화면 이동·복원의 키). 종료(done·error·cancelled) 잡은 **기존 잡 TTL(1시간) 내 레코드만** 노출 — 신규 보존 없음, **서버 재시작 시 목록 전체 소실을 수용**(정직 명시 — 변환 결과 자체는 F40-① 디스크 보존이 방어, §4.3).
- **② 취소 계약 = queued/running 이원 확정 + 상태 값 `'cancelled'` 순수 확장**. **queued 취소** = 큐에서 제거(LLM 0·비용 0). **running 취소** = 실행 중단 — CLI 엔진은 서브프로세스(트리) 종료, API 엔진은 스트림 중단. **부분 과금은 발생한다**(이미 처리된 입력·출력 토큰은 청구됨 — 취소 응답에 마지막 `usage`를 실어 정직 표기, UI 확인 다이얼로그 문구는 §5.14). 취소된 잡 = `status:'cancelled'`(**오류 아님** — `error_info` 없음), 부분 LLM 산출물은 폐기(preview 미생성), 이미 저장된 `sources/` 원본은 유지(불변 규칙 4). **`'cancelled'`는 전 kind 상태 응답(§4.10 convert/regenerate·§4.20·§4.21·§4.22)에 공통 순수 추가** — 프론트 폴링 컴포넌트는 종료 상태로 렌더("작업이 취소되었습니다").
- **③ 일시정지 = 대기열 수준만 확정 — LLM 호출 중간 일시정지·재개는 하지 않는다(기각 확정 — 재제안 시 근거 필요)**. 근거: 엔진 호출은 스트리밍 1회 실행(§4.11)이라 중간 상태에서 멈췄다 잇는 재개가 없다 — "재개" = 처음부터 재호출 = **과금 중복**. 따라서 일시정지의 정직한 의미는 **"다음 잡 시작 보류"**(동시 1개 큐라 이것으로 완결)이며, **running 잡은 완료까지 진행**한다. `POST /api/llm/queue/pause`·`resume`(멱등 — 반복 호출 무해), paused 중에도 잡 등록(시작 API 호출)은 허용(대기로 적재). paused 플래그는 **인메모리 — 서버 재시작 시 해제**(settings 저장 안 함 — YAGNI, 정직 명시).
- **④ 요청 단위 모델 선택 = §4.23 ⓑ "요청 단위 오버라이드 없음" 결정 개정 확정**(개정 근거: "필요가 실측되면 계획서 먼저" 단서가 2026-08-03 사용자 요청으로 이행됨 — 계획서 §14 F48 ⓒ 등재 후 개정, R 번복 절차 준수). 잡 시작 8곳(§4.23 ⓒ와 동일 지점)에 **`model?: string` 선택 파라미터** 추가 — 규칙 4개: (a) **명시 엔진 전제** — `engine`이 auto(또는 미지정)인데 `model`이 오면 **422**("모델을 지정하려면 엔진을 먼저 선택하세요" — auto는 어느 엔진의 소목록인지 결정 불가) (b) **소목록 밖 값 = 422**(무시·폴백 아님 — 명시 요청을 조용히 다른 모델로 돌리는 것이 진짜 "조용한 오호출"이다. §4.23 결정 ⑥의 명시 지정 동기 검증 관례·서버 완성 문장. ※ §4.23 결정 ④의 "무시·기본값 폴백"은 **저장된 settings 잔존값**에 대한 전방 호환 규칙 — 요청 파라미터와 구분) (c) **1회성** — settings `llm.models` 무변경(저장 선택은 S8 카드 §5.11 ④가 담당), 미지정 시 기존 동작 불변(설정값 폴백 — §4.23 ⓑ) (d) **폴백 시 소멸** — 폴백으로 엔진이 바뀌면 요청 model은 버리고 **다음 엔진의 설정값으로 재산출**(§4.23 [중요①] `_handle_engine_failure` 모델 재산출 관례 그대로 — 다른 엔진에 남의 모델 id를 전달하는 사고 경로 차단).
- **⑤ 재진입 진행 복원 = 잡 목록 단일 출처 일반화 확정**(화면별 localStorage 신설 기각). 재진입 가능 화면은 진입 시 **공용 복원 훅 1개**가 `GET /api/llm/jobs`에서 자기 kind(+ref 일치) 잡을 재발견 → 해당 kind의 **기존 상태 엔드포인트** 폴링을 재개하고 "진행 중 작업을 복원했습니다" 소표기(F40-① `recovered` 전례). 기각 근거: 잡 레코드가 서버에 이미 있는데 localStorage 사본을 화면마다 만들면 이원화(§5.9 ImportQueue의 기존 localStorage 큐는 **예외적으로 불변** — 잡 만료 후에도 필요한 검토 단계 1차 키 `preview_id`를 담는 별개 목적). done 잡의 결과 복원은 kind별 화면 재량(상태 API가 TTL 내 결과 보존 — 기존 계약).
- **⑥ UI 배치 확정** — PC/태블릿 = **사이드바 하단 고정 버튼**(도움말 항목 위 — F39 배치 관례, 진행 중(running+queued) 건수 배지, 접힘 레일은 아이콘+`title`+배지 점) · 모바일 = **좌측 드로어 항목**(하단 탭바 5개 불변 — F39 "탭 추가 금지" 관례. 드로어 내 구체 위치는 기존 드로어 구성에 맞춰 구현 실측). 패널 = **라우트가 아닌 전역 슬라이드 오버**(어느 화면에서든 현재 세션 상태를 떠나지 않고 열람 — §5.14). 폴링은 전역 1곳(배지·패널 공유 쿼리 키 — 인메모리 조회라 서버 비용 0).

**ⓐ 신규 엔드포인트 4개 (전부 LLM 0·DB 0)**

| 메서드/경로 | 설명 |
|---|---|
| `GET /api/llm/jobs` | 전역 잡 목록 — `{queue: {paused, concurrency: 1}, items: [...]}`(아래 형식). 정렬: running → queued(등록순) → 종료(최신순). 페이지네이션 없음(잡 TTL 1시간 내 레코드뿐 — 상한 자연 형성) |
| `POST /api/llm/jobs/{job_id}/cancel` | 취소 — queued = 큐 제거(비용 0) / running = 실행 중단(부분 과금 — 응답에 마지막 `usage?`). 응답 `{status:'cancelled', usage?}`. **이미 종료(done·error·cancelled) = 409 CONFLICT**("이미 완료된 작업입니다 — 결과가 보존돼 있습니다") · 미존재·TTL 만료 = 404 |
| `POST /api/llm/queue/pause` | 대기열 일시정지 — 다음 잡 시작 보류(running 잡은 계속). 응답 `{paused: true}`. 멱등 |
| `POST /api/llm/queue/resume` | 재개 — 보류 해제·대기 순서대로 실행. 응답 `{paused: false}`. 멱등 |

`items[]` 항목 형식:
```json
{ "job_id": "j_a3f9", "kind": "applied_exam",
  "status": "running",
  "label": "AI 응용 문항 생성 — 통계적 품질관리 (16문항)",
  "engine": "claude-cli", "model": null,
  "created_at": "...", "started_at": "...", "finished_at": null,
  "progress": { "...": "§4.11 계약 그대로 — running만" },
  "error_info": null,
  "ref": { "gen_id": "gen_x1" } }
```
- `model` = **유효 적용값**(§4.23 ⑤ `selected_model` 산출 + 이번 요청의 ④ 오버라이드 반영 — null = 모델 인자 미전달). `error_info`는 error 상태만(§4.11 그대로). 정답·해설·LLM 산출 원문은 **어떤 필드에도 싣지 않는다**(label은 파일명·제목·범위 수준 — 불변 규칙 1·§4.11 원칙).

**ⓑ 취소 상태 전이·레이스 규약**

- 상태 전이 전수: `queued → cancelled`(큐 제거) · `running → cancelled`(중단) — 그 외 출발 상태(done·error·cancelled)에서의 취소는 **409**(전이 없음). `cancelled → *` 전이 없음(재시작 = 원 시작 API로 **새 잡** — 작업 센터에 재시작 버튼을 두지 않는다: 시작 컨텍스트는 각 화면에 있다, [화면으로 이동]으로 유도).
- **취소-완료 레이스 = 완료 승리**: 취소 요청과 잡 완료 처리가 경합하면 **잡 레코드 상태 갱신을 직렬화**(단일 워커·레코드 잠금 — 구현 재량)해 먼저 도달한 종료 상태가 확정된다. 완료가 먼저면 409 + 결과 보존(preview 등 그대로 — **취소가 완료 결과를 지우는 경로 0**), 취소가 먼저면 이후 도착하는 완료 산출물은 폐기.
- CLI 서브프로세스 종료는 **Windows 프로세스 트리 기준 실측**(자식 잔존 = 토큰 계속 소모 — R24). 종료 실패가 감지돼도 잡은 cancelled로 확정하되 서버 로그에 경고(사용자 응답에는 내부 상태 미노출 — §4.11).

**ⓒ 요청 단위 `model?` — 적용 지점 전수 (§4.23 ⓒ의 8곳과 동일·공통 헬퍼 확장)**

- `POST /api/convert`(파일·URL — §4.11) · `POST /api/documents/{id}/regenerate`(§4.10) · `POST /api/fetch/import`(§4.13) · `POST /api/import/answer-key/{key_id}/process`(§4.20) · `POST /api/documents/{id}/explain`(§4.20) · `POST /api/applied-exam/{gen_id}/generate`(§4.21) · `POST /api/improve/gen/{gen_id}/generate`(§4.22) · `POST /api/improve/regression/{reg_id}/run`(§4.22) — **8개 엔드포인트(9개 진입점 — §4.23 ⓒ 실측 그대로)**.
- 검증은 §4.23의 공통 헬퍼(`assert_engine_selectable`) **확장 1곳**에 통합(엔진 상태 검증 + model 규칙 (a)(b) — 검증 로직 이원화 금지). 통과한 model은 잡 레코드의 모델 필드(§4.23 [중요①]의 `job["_model"]`) 초기값을 대체 — invoke 공통 경로(§4.23 ⓑ)는 무변경.

**ⓓ 재진입 복원 — kind→참조·화면 매핑 전수**

| kind | `ref` | 복원 화면(라우트·컴포넌트) | 비고 |
|---|---|---|---|
| convert(파일·URL) · fetch | `preview_id?`(완료 후) | `/import` — ImportQueue·FetchImportWizard | **기존 localStorage 복원 유지·불변**(§5.9 — 결정 ⑤ 예외). S22 추가분은 처리 중 1건 [취소] 노출뿐(§5.9 개정) |
| regenerate | `document_id` | `/docs/:id` — RegenerateJobPanel | 기존 "진행 중 배지"와 중복 렌더 금지 — 훅으로 수렴(실측) |
| answer_key | `key_id` | 답지 반입 위저드(AnswerKeyImportWizard) | 신규 복원 |
| explain | `document_id` | `/docs/:id` — ExplainJobPanel | 신규 복원 |
| applied_exam | `gen_id` | `/exam` AI 응용 탭(AppliedExamPanel — §5.12) | **신규 복원 — 원 결함 지점**(계획서 §14 F48 배경 ④) |
| improve_proposal | `gen_id` | `/suggestions` 반입 개선 탭(ImproveGenWizard — §5.13) | 신규 복원 |
| improve_regression | `reg_id` | `/suggestions`(ImproveRegressionWizard — §5.13) | 신규 복원 |

- kind→라우트 매핑은 프론트 **상수 1곳**(작업 센터 [화면으로 이동]과 복원 훅이 공유). 매핑에 없는(미래) kind는 링크 미렌더(전방 호환 — 아는 값만 렌더 관례, §4.11 `alternatives`).

**기존 결정·서술 개정 지점 전수 (S22)**

| 개정 대상 | 개정 내용 |
|---|---|
| §4.23 ⓑ "요청 단위 모델 오버라이드 파라미터는 만들지 않는다" | **결정 ④가 개정** — "필요 실측 시 계획서 먼저" 단서 이행(2026-08-03 사용자 요청 → §14 F48 등재 → 본 절). §4.23 본문 보존 + 예고 1줄 병기(관례) |
| 설계 v1.15 ④ "서버에 잡 취소 API 없음 — 신설하지 않음(YAGNI)" · §5.9 S13 "처리 중 1건 취소·건너뛰기 불가 = 알려진 한계" | **결정 ②가 개정·해소** — 당시 기각 근거는 "단건 대기열 관리에 과설계"였고, 전역 작업 센터·사용자 요청으로 필요가 실측됨. §5.9 한계 문구에 해소 예고 병기, 매뉴얼의 한계 서술도 stage-22에서 제거 |
| §4.10 `GET /api/convert/{job_id}` 등 전 kind 상태 응답 | `status` 값 `'cancelled'` 순수 추가(결정 ② — 기존 값·필드 불변) |
| stage-21 "이 단계에서 하지 않는 것 — 요청 단위 모델 오버라이드 없음" | F48이 개정(stage-21 문서는 당시 기록으로 원문 보존 — 진척 정본은 stage-22 문서) |

**DDL 변경 0건·Alembic 0건 — 재확인 근거 (2026-08-03, 결정 ①~⑥ 전건)**

- 이 절의 저장 지점 전수: **인메모리뿐** — 잡 레코드(기존 `_JOBS` 그대로 — 취소 상태·모델 필드는 기존 레코드의 값 확장)·큐 paused 플래그(재시작 시 해제). **settings 키 0·DB 쓰기 0·새 테이블·컬럼·인덱스 0·Alembic 0.** 신규 엔드포인트 **4개**(잡 목록 1·취소 1·pause/resume 2 — `model?`는 기존 8곳 파라미터 추가라 엔드포인트 증감 0). **잡 이력 영속화는 하지 않는다**(인메모리·TTL 유지 — 이력 보존 실수요가 확인되면 계획서 먼저, R18 판단 관례). 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지).

**구현 앵커 (2026-08-03 — 파일 수준. 행 번호는 구현 시 실측)**

- 백엔드: `backend/services/convert_service.py`(잡 레코드·큐·워커가 수렴된 파일 — 목록 파생·취소 전이·paused 플래그·label 합성이 여기 얹힌다. `_JOBS` 구조는 구현 실측 — **[S70] 포인터 정정(2026-12-08 · FB-56ⓒ)**: stage-69 이후 잡 레지스트리·큐·워커·취소·지우기·일시정지·목록 파생 = **`backend/services/job_runner.py`** · `convert_service.py`에는 잡 레코드 모양(`_new_job_base`)·label 합성·kind별 핸들러와 같은 이름의 재수출·어댑터가 남는다(제거 = V3-07) ← **`[S71]` 포인터 정정(2026-12-09)**: stage-71(V3-07)에서 `convert_service.py` **소멸** · 재수출·어댑터 제거 — 잡 레코드 모양(`_new_job_base`) = `services/jobs/_base.py` · label 조회·run 라벨 심기(`job_label`·`set_job_run_label`) = `job_runner.py` · kind별 핸들러·`start_*`/`get_*`/`apply_*` = `services/jobs/<kind>.py` · 등록 = `services/jobs/__init__.py` · 영속 = `job_store.py`·복구 = `job_recovery.py`(§4.37 — stage-70 신설 · 구현 실측 확정 2026-12-08)) · `backend/services/llm_engine_service.py`(`assert_engine_selectable` 확장 — model 규칙 (a)(b)) · `backend/routers/llm.py`(신규 4 엔드포인트) · 각 시작 라우터 8곳(`model?` 파라미터 통과만 — 개별 검증 금지).
- 프론트: 신설 `components/JobCenterPanel.tsx`(이름 구현 재량 — 전역 패널·배지 버튼) · 공용 복원 훅 1개(`api/` 훅 — 이름 구현 재량) + 적용 화면 6곳(ⓓ 표) · `components/EngineSelect.tsx`(모델 소목록 select 확장 — 사용처 7곳 자동 반영) · `api/types.ts`(잡 목록 타입·`'cancelled'` 상태 값).


**S42 추기 (2026-08-28 — 종료 잡 삭제. `stage-42-import-bugfix.plan.md` B2-1)**

| 엔드포인트 | 설명 |
|---|---|
| `DELETE /api/llm/jobs/{job_id}` | **종료(done·error·cancelled) 잡을 목록에서 제거** — 응답 `{status:'dismissed'}`. running·queued = 409 CONFLICT("진행 중인 작업은 취소 후 지울 수 있습니다") · 미존재·TTL 만료 = 404. 인메모리 레코드 pop뿐(영속 없음 — ① 계약 그대로) |

- 호출 지점: 작업 센터 종료 잡 카드 [목록에서 지우기] · **§5.9 [분할 반입] 시작 성공 직후 원 `too_large` convert 잡**(프론트가 자동 호출 — 같은 원본이 "실패"와 "분할 조각"으로 두 번 보이는 혼란 제거. 실패 시 무시).
- ⓓ 표 `convert` ref += `split_id?`(조각 잡이면 출발 split — 순수 추가).

### 4.25 대용량 원본 LLM 분할 반입 — 구조 분석·분할안 확인·조각 투입 (S23 — F49. **계약 확정 2026-08-04, 착수 전 결정 전건(컨셉 + ㉮~㉳) 해소분**)

> **[S58](구현·검토 2026-11-10 · 실측 확정 · stage-58 §2 B·D)**: `split_id`가 `^[A-Za-z0-9_-]{1,64}$` 불일치·분할 상태 폴더 밖 = **404 `NOT_FOUND`**(디스크 복구 경로 포함) · `POST /api/import/split` 파일 50MB 초과 = **422 `VALIDATION_ERROR`**(`detail.reason:"upload_too_large"`). DDL 0.

> 근거: 계획서 §14 F49(단일 출처 — 배경 실사례(98.9만 자 URL `too_large`)·확정 컨셉 5단계·결정 ㉮~㉳·R25). 구현 중 이 계약과 어긋나는 필요(특히 DDL)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-23 DoD).
> 원칙 재확인: **다단계 + 사용자 개입형이 컨셉의 정체성**(2026-08-04 사용자 확정 — "링크만 주면 전자동" 명시 배제): 분할안 확인(2단계)과 조각별 미리보기 승인(4단계 — R7)은 생략 불가. 실행 전 사용량 안내(F35 — 휴리스틱은 무비용, LLM 개입 지점은 전부 확인 스텝 뒤) · `sources/` 원본 불변(조각은 파생물) · 오류 원문 노출 금지·서버 완성 문장(§4.11) · 에러 규약 §3 · **조각 = 원문 연속 부분 문자열(서버 결정론 절단 — LLM은 경계 오프셋·라벨만 산출, 본문 재작성 경로 0)**. 판별·추출은 §4.18 계층 그대로(이 절은 그 뒤에 얹는 분기 — 20만 자 이하 원본의 계약은 완전 불변).

**착수 전 결정 확정 (2026-08-04 — 컨셉(사용자 정정 반영) + 잔여 ㉮~㉳ 전건)**

- **플로우 5단계(컨셉 확정)**: 0단계 추출(LLM 0 — 초과 시에만 진입) → 1단계 구조 분석(**휴리스틱 우선·무비용**, 불확실 시에만 LLM 정밀 분석 — 확인 스텝) → 2단계 **분할안 제시 + 사용자 확인**(체크박스 선택 + 인접 [합치기] — **경계 문자 단위 편집은 과설계 기각 확정**) → 3단계 선택 조각의 기존 convert 잡 N개 투입 → 4단계 조각별 미리보기 승인. **적용 범위 = URL + 파일 업로드 공통**(`too_large` 판정 지점이 단일 — `phase='preparing'`).
- **㉮ 크기 = 확정**: 조각 목표 3~6만 자(휴리스틱·정밀 분석의 목표 지시값 — 강제 아님) · **조각당 상한 200,000자**(기존 `MAX_TEXT_CHARS` 재사용 — convert 계약 불변. [합치기] 결과 초과 = 합치기 거부, 서버 완성 문장).
- **㉯ 원본 총 상한 = 2,000,000자 확정**(초과 = 분할 시작 전 422 정직 거부 — "원본이 너무 큽니다(약 N자 — 분할 반입 상한 2,000,000자)" + 수동 분할 안내). settings 화 안 함(D2-⑥ 관례).
- **㉰ 조각 수 상한 = 40개 확정**(분할안 산출 결과가 초과 = 422 거부·수동 분할 안내 — 자동 재병합으로 눙치지 않는다).
- **㉱ 잡 형태 = 확정**: 휴리스틱 스캔 = **동기**(LLM 0·잡 불요) · **LLM 정밀 분석만 신규 잡 kind `'split_analyze'`**(공유 잡 큐 — §4.10·§4.11 계약 그대로, F48 §4.24에 값 확장 합류: kind 8→9종, label 예 `『{원본명}』 분할 정밀 분석`, ref = `{split_id}`, 복원 화면 = 분할 위저드) · 조각 변환 = **기존 convert 잡**(신규 kind 아님 — 잡·preview 1:1 계약 불변).
- **㉲ 보존 = 확정**: 분할 상태(경계 오프셋·라벨·선택 이력)를 **`import/split/` JSON 최근 20건**(R18 상수 관례 — 초과 시 오래된 것부터 삭제, git·백업(F27) 제외) + 인메모리 TTL 1시간. 조각 텍스트는 저장하지 않는다(원본 `sources/` + 오프셋으로 결정론 재절단 — R18 파생물 정신, 서버 재시작 후에도 분석 비용 재지불 없음). **`too_large` 종료 시에도 원본 `sources/` 저장을 계약으로 확정**(§4.18 ④·⑥ 대칭 — 현행이 미저장이면 stage-23에서 저장 추가, action 앞머리 "원본은 sources/에 저장했습니다." 동일 적용).
- **㉳ 진입·중복·F46 = 확정**: convert 잡 발생 `too_large`의 `error_info.alternatives` = `['split_import']`(신규 값 — 아는 값만 렌더 전방 호환, §4.11. fetch 잡 발생분은 기존 정책 그대로) → [분할 반입] 버튼. 상시 별도 메뉴 없음(YAGNI). **같은 원본(내용 hash12 — F46 관례) 재분할 요청 = 기존 분할 레코드 감지 → "기존 분할안 재사용(비용 0) / 새로 분석" 선택 안내**. `split_analyze` 잡 실패(kind `invalid_output` 등)는 **F46 실패 사례 수집에 포함**(§4.22 수집 지점 확장 — F46 "확장은 계획서 먼저" 단서의 이행. `too_large`·환경 실패 제외 규칙은 동일).

**ⓐ 신규 엔드포인트 4개**

| 메서드/경로 | 설명 |
|---|---|
| `POST /api/import/split` | 분할 시작 — multipart `file` 또는 `{url}`(convert와 동일 수신 게이트 — §4.18 판별·추출·SSRF·MIME 재사용). **동기·LLM 0**: 다운로드→판별→추출→원본 `sources/` 저장→총 상한(㉯) 검증→**휴리스틱 경계 스캔**→분할안 반환. 응답 `{split_id, source_chars, confidence: 'ok'\|'uncertain', chunks: [...], analyze_estimate: {approx_input_tokens, assumed}, reuse: {split_id: string}\|null, fallback: 'even_split'\|null}`. 20만 자 이하 원본 = 422("분할이 필요 없는 크기입니다 — 일반 반입을 이용하세요"). `reuse`는 같은 원본(hash12) 기존 분할 레코드 감지 시 그 `split_id`(㉳ 재사용 안내 — 최소형). `fallback`(구현 확정, 2026-08-04 stage-reviewer 재수정 — 경미-5)은 휴리스틱 후보가 0건이라 균등 분할 폴백을 썼을 때만 `'even_split'`("조용한" 폴백 금지 — 조각 라벨도 `"구조 미탐지 — 임시 균등 i/n"`으로 명시, confidence는 `'uncertain'` 유지) |
| `POST /api/import/split/{split_id}/analyze` | **LLM 정밀 분석 잡 시작**(kind `'split_analyze'`) — body `{engine?, model?}`(§4.23 ⓒ·§4.24 ⓒ 검증 계약 그대로 — `assert_engine_selectable` 경유·적용 지점 전수 표에 추가†). 확인 스텝 뒤에만 호출(F35 — estimate는 split 응답에 동봉). → `202 {job_id}` |
| `GET /api/import/split/{split_id}` | 상태·분할안 조회 — `{status: 'ready'\|'analyzing'\|'analyzed'\|'error'\|'cancelled', progress?, error_info?, chunks: [{chunk_id, label, start, end, chars, head(앞부분 발췌 200자), estimate: {approx_input_tokens, assumed}}], analyze_estimate: {approx_input_tokens, assumed}, reuse: {split_id: string}\|null, fallback: 'even_split'\|null}`(구현 확정, 2026-08-04). `status='ready'`는 정밀 분석 미실행·미완료(AppliedExam `'prepared'` 전례) — `'analyzing'/'analyzed'`는 정밀 분석 잡의 진행·완료, `'error'/'cancelled'`는 그 잡의 실패·취소. `analyze_estimate`는 POST뿐 아니라 GET에도 **항상 동봉**(재진입 세션에서도 비용 확인 가능). 정밀 분석 완료 시 chunks가 갱신본으로 대체(휴리스틱안은 보존 이력). LLM 산출 원문·정답 미포함(발췌는 원문 부분 문자열 — 추출 텍스트 수준, preview 아님) |
| `POST /api/import/split/{split_id}/enqueue` | **선택 조각 투입** — body `{selections: [[chunk_id,…],…], category_paths?: {chunk_id: path}}`. selections의 각 그룹 = 조각 1개 또는 **인접 chunk_id 연속 구간**([합치기] — 비인접·중복·미존재 = 422, 병합 결과가 조각당 상한(㉮) 초과 = 422). `category_paths`의 키는 **병합 그룹 내 최소 start의 chunk_id**(대표 키, 구현 확정 — 단일 조각 그룹은 그 조각 자신). 서버가 오프셋 결정론 재절단→조각을 A군 텍스트로 **기존 convert 잡 N개 등록**(ImportQueue 계약 그대로 — `category_path` 전달은 F40-③ 재사용, 조각별 독립 실패). 응답 `{jobs: [{job_id, chunk_ids, label}]}` |

† **실측 정정(2026-08-04, stage-reviewer 재수정)**: 착수 시점 코드베이스(F48 stage-22 완료분)에 `assert_engine_selectable` 경유 지점이 이미 9곳 존재해(§4.23 ⓒ·§4.24 ⓒ 표의 "8곳" 서술은 그보다 이전 스냅샷) `split_analyze` 추가로 **10곳**이 됐다. 기능 요구(공통 헬퍼 경유)에는 영향 없음.

- **조각 무결성 결정론 검증(투입 전 서버 검증 — LLM 불신)**: 전체 chunks는 `start` 오름차순·중첩 0·합집합 = 원본 전체(경계 누락 시 자동으로 "무라벨 구간" 조각 생성 — 조용한 탈락 금지). 정밀 분석 산출 오프셋은 **휴리스틱 후보 집합 ∪ 발췌 구간 내 위치**만 수용(범위 밖 창작 오프셋 = `invalid_output`). 재절단 결과는 항상 `원문[start:end]`(바이트 수준 일치 — 재작성 검출 불요, 원리상 불가).
- **정밀 분석 입력 규약**: 원문 전문이 아니라 **경계 후보 오프셋 + 후보 주변 발췌(각 ~200자) + 문서 서두/말미 표본**만 투입(입력이 원본의 수 % 수준 — 98.9만 자급 전문은 컨텍스트 초과로 원리상 불가). 출력 = 순수 JSON(경계 확정 목록·조각 라벨) — 위반 = `invalid_output`(§4.17 ⑤ 규율).
- **조각 convert 투입 세칙**: 조각 잡은 원본을 재저장하지 않는다(원본은 split 시작 시 1회 저장 — 중복 저장 금지, 잡 레코드가 split_id·chunk_ids 참조 보유). 조각 라벨은 `category_path` 초안으로만 쓰이고(2단계에서 사용자 편집 가능 — F40-③ 검증 규칙 동일), 분류 확정은 기존 preview 승인 경로(`suggest_categories`·commit `approve_categories`) 그대로.

**기존 결정·서술 개정 지점 전수 (S23)**

| 개정 대상 | 개정 내용 |
|---|---|
| §4.18 원칙 재확인 "서버측 자동 분할 금지(F40-④ 결정 유지)" | **본 절이 개정**(문면 개정 — 실질 3건(부분 잘림 투입 금지·PDF 파일 분할 금지·무승인 자동 반입 금지)은 전부 계승). §4.18 본문 보존 + 예고 병기(관례) |
| §4.18 ⑤ `too_large` action "과목·회차 단위로 나눠 개별 파일로 반입해 주세요" | **convert 잡(파일·URL 반입) 발생분 한정**으로 action에 "또는 [분할 반입]을 이용하세요." 병기 + `alternatives` = `['split_import']`(종전 "없음" → 값 1개. fetch·answer_key·재생성 등 [분할 반입] 버튼이 없는 경로는 문구·값 둘 다 기존 유지 — 실측 정정, 2026-08-04 stage-reviewer 재수정 경미-4: 문구가 job_kind를 아는 지점(`_fallback_error_info`)에서만 붙는다) + 원본 sources/ 저장 확정(㉲, job_kind 무관 — 모든 경로 공통) |
| §4.11 `alternatives` 값 목록 | **`'split_import'` 순수 추가**(아는 값만 렌더 전방 호환 — 기존 값·기본값 불변) |
| §4.11 "서버측 PDF 분할은 하지 않는다"(F40-④ `invalid_output` 서술) | **불변**(F49는 추출 텍스트의 분할 — pdf 경로(claude-cli 파일 전달)는 too_large 판정 자체가 없어 범위 밖) |
| §4.23 ⓒ·§4.24 ⓒ "잡 시작 8곳 전수"(`assert_engine_selectable`·`model?`) | `POST /api/import/split/{split_id}/analyze`가 새 지점으로 추가 — 실측 정정: 착수 시점 이미 9곳이라 **10곳**(위 ⓐ 표 각주† 참고, 공통 헬퍼 경유는 불변 — 이원화 금지) |
| §4.24 잡 kind 8종(목록·label·ref·복원 ⓓ 표) | **`'split_analyze'` 추가** — label·ref(`split_id`)·복원 화면(분할 위저드)·kind→라우트 매핑 상수 값 추가(정확한 종수는 위 각주† 참고) |
| §4.22 F46 수집 지점(convert·fetch 잡 실패 kind) | `split_analyze` 잡 실패 포함(㉳ — too_large·환경 실패 제외 규칙 동일) |

**DDL 변경 0건·Alembic 0건 — 재확인 근거 (2026-08-04, 결정 전건)**

- 이 절의 저장 지점 전수: **`sources/` 원본**(split 시작 시 1회 — 기존 관례) · **`import/split/` JSON**(분할 상태 최근 20건 — 파일, git·백업 제외) · **인메모리**(split 상태 TTL 1시간·`split_analyze` 잡 레코드) · 조각 convert 잡 이후는 **기존 convert 경로의 저장물 그대로**(변경 없음). **새 테이블·컬럼·인덱스 0, Alembic 0, settings 키 0. 신규 엔드포인트 4개**(분할 시작·정밀 분석·상태·투입). 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지).

**구현 앵커 (2026-08-04 — 파일 수준. 행 번호는 구현 시 실측)**

- 백엔드: 신설 `backend/services/split_service.py`(휴리스틱 스캔·오프셋 검증·재절단·`import/split/` 관리) + `backend/routers/split.py`(신규 4 엔드포인트) · `backend/services/doc_extract.py`(추출 재사용 — 무변경이 정상) · `backend/services/convert_service.py`(잡 kind `'split_analyze'` 등록·label·ref·조각 convert 잡 등록 지점·`alternatives` 값) · `backend/services/llm_engine_service.py`(검증 지점 9번째 — 헬퍼 호출만).
- 프론트: 신설 분할 위저드(`components/SplitImportWizard.tsx` — 이름 구현 재량: 분석→분할안 확인(체크박스·[합치기])→비용 확인→투입, Stepper·EngineSelect·LlmJobProgress 재사용) · `pages/Import.tsx`(too_large 실패 렌더에 [분할 반입] 버튼 — `alternatives` 값) · `utils/jobRoutes.ts`(kind 매핑 추가) · `api/types.ts`(split 타입·kind 유니온).


**S42 추기 (2026-08-28 — 조각이 한곳에 모이도록. `stage-42-import-bugfix.plan.md` B2-2)**

- 조각 **라벨에 `/` 금지** — 상한 초과·균등 분할 표기는 `(n-m)`(종전 `n/m`이 분류 2단으로 쪼개져 조각마다 엉뚱한 분류가 생겼다). LLM 정제 라벨의 `/`도 `-`로 치환.
- 위저드 ② 조각 접미(`pathSuffix`) 기본값 = **빈 문자열**(종전 라벨) — 기본 투입이면 모든 조각의 `category_path`가 **공통 경로 하나**가 된다(라벨은 표시·접미 입력 힌트로만). 공통 경로 초기값 = 원 `too_large` 항목의 `categoryPath`(전달 누락 정정).
- `enqueue`의 `category_paths`는 잡 등록 **이전에 전부 검증**(부분 등록 후 422 방지).
- 조각 preview 병합 = §4.3 `POST /api/import/preview/merge`. ImportQueue는 같은 split의 조각을 한 그룹으로 묶고, 전 조각 종료·ready ≥ 2면 [합쳐서 검토] 제공(조각별 개별 [검토]도 그대로). 병합 항목 = `jobId` 없이 `preview_id`만 가진 큐 항목(`ready`).

### 4.26 디자인 커스터마이즈 2계층 — 문서별 스타일·전역 테마 (S28 — F53. **계약 확정 2026-08-09, 착수 문서화 2026-08-13 — stage-28 착수 전 결정 ①~⑤·②-1~②-3 전건 해소분**)

> **[S62] `ui.theme_custom` 라이트 검증 기준 2벌 — 편성 2026-12-05 · Design v1.83 → 구현 실측 확정(2026-12-05) · Design v1.84 — 계약 그대로(FB-46 흡수분 = stage-60 잔여 · 규약 정본 = `stage-62-screens.plan.md` §2 H · 검토 정본 = 같은 문서 §7.5 · settings 키 0 · 에러 코드 신설 0 · `test_theme_custom_validation.py` 7건 + 동기 테스트 +1 · **검토 반영**: `detail.base == "reading"` 단언 추가(`{"light":{"text":"green"}}` — 독서실 배경 대비 4.37) · 격자 테스트 이름·주석 정정(bg만 바꾸는 8단계 격자에서 독서실만 미달 0개 · 시험지만 미달 703개) · **미실측** = 422가 뜨는 화면 · **범위 밖 발견(FB-46 잔여)**: 글자색 `yellow`는 기본 배경에서도 시험지 대비 4.46으로 항상 422(프론트 선택지 비활성 여부 미확인 — 기존 문제))**: 아래 ③의 서버 대비 검증에서 `light` 오버라이드는 **시험지(`:root`)와 독서실(`[data-theme='reading']`) 두 기본값 각각**에 대해 검사한다(오버라이드가 없는 항목에 그 기준의 기본 토큰을 채워 배경·표면 × 글자 4.5:1 · 보조 글자 3:1) — 하나라도 미달이면 422 `VALIDATION_ERROR`, `detail`에 **`base: "paper" | "reading"`** 1키 가산. `dark`는 무변. 근거: S60에서 라이트 커스텀이 두 라이트 테마에 공통으로 얹히게 됐는데 서버는 시험지 기준 1벌만 봤다(프론트 즉시 검증은 S60에서 이미 두 기준 — 이 개정은 API 직접 호출 우회만 막는다 · 저장돼 있는 값은 재검증하지 않는다). 서버 상수 사본 +4(독서실 `bg`·`surface`·`text`·`text-muted` — 단일 출처 `tokens.css`) · 동기 테스트에 독서실 블록 단언 추가 · 검증 동작 테스트 `backend/tests/test_theme_custom_validation.py`(신설).

> 근거: 계획서 §14 F53(단일 출처 — 계층 분리 정체성·②-1 저장 방식 3안 비교·②-2 화이트리스트·②-3 토큰 값 분리/size 명명 통일·③ 우선순위·④ 경계 규약·⑤ 폰트·R27). 구현 중 이 계약과 어긋나는 필요(특히 신규 엔드포인트)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-28 범위 요약).
> 원칙 재확인: **두 계층은 저장 위치·적용 범위·우선순위가 전부 다른 별개 계층**(합치는 설계는 착수 전 기각) · 색상은 토큰만(불변 규칙 5 — 전역 테마는 그 규칙의 배당금) · 임의 JSON 수용 금지(화이트리스트 검증 — 규칙 5 재관통 방지) · 에러 규약 §3 · 우선순위 = **문서 지정값 > 전역 설정 > 기본 토큰**(문서 미지정 항목은 전역 상속 — 부분 지정 허용).

**① 문서별 스타일 — documents PATCH `style` 필드 계약 (신규 엔드포인트 0 — §4.2 PATCH 확장. DDL 1건: `documents.style` TEXT NULL, §6.2 정본·Alembic 세트)**

- 요청: `PATCH /api/documents/{id}` body에 `style?: {font?, size?, bg?} | null` — **JSON 객체**(TEXT 컬럼 직렬화 저장).
- **서버 화이트리스트 검증(범위 밖 = 422)**:

  | 키 | 허용 값 | 렌더 근거 |
  |---|---|---|
  | `font` | `sans` \| `serif` \| `mono` | 시스템 폰트 스택 프리셋 3종(⑤ — 웹폰트 번들 기각·임의 글꼴명 기각) |
  | `size` | `small` \| `default` \| `large` \| `xl` | 기존 FontScale(F36-⑨) 3단계 명명 + `xl`(②-3 ⓑ 통일 — 기존 코드 명명이 이긴다). **지정 문서에서는 FontScale을 대체**(④ ⓒ — 곱연산 기각) |
  | `bg` | `red` \| `orange` \| `yellow` \| `green` \| `blue` \| `purple` \| `gray` | F52 팔레트 7색 **이름**(F52 결정 ③ 일관). 값은 문서 배경용 연한 틴트 토큰 **`--doc-bg-{색}`**(라이트·다크 쌍 — F52 형광펜 `--mark-*`와 이름 체계 공유·**값 분리**, ②-3 ⓐ) |

- **부분 지정 허용**: 있는 키만 검증·저장(예: `{"bg":"yellow"}` — font·size는 전역 상속). **`style: null` = 전체 해제**(NULL 저장 — 기본 상태). 미지 키·임의 hex(`{"bg":"#ff0000"}`)·범위 밖 값 = **422**(스타일만 무시하는 관용 없음 — 저장 계층은 F52 렌더 계층과 달리 엄격: 저장된 쓰레기는 영구 표면이 된다).
- `GET /api/documents/{id}` 응답에 `style` 포함(NULL = 미지정). `PATCH` 응답 동일.
- **적용 범위는 프론트 규약**: 그 문서 **본문 렌더 영역만**(앱 크롬 불변 — R27 ③). screens §5.3 S28.

**② 임베드 무시 = 계약 수준 봉인 (resolve-embeds에 `style` 부재)**

- `POST /api/documents/resolve-embeds`(§4.19) 응답 항목 스키마에 **`style` 필드를 추가하지 않는다** — 필터링이 아니라 **부재**(F43이 answer·explanation을 봉인한 기법과 동일). 임베드 카드 안에서 문서 스타일이 무시되는 것(④ ⓐ — 카드 스타일이 이긴다)이 렌더러 규칙이 아니라 계약 수준에서 끝난다. 이 봉인이 ②-1 3안 비교에서 안 1(컬럼)이 안 2(본문 directive)를 이긴 결정 축이다.

**③ 전역 앱 테마 — settings 키 `ui.theme_custom` (기존 settings API 재사용 — 신규 엔드포인트 0·DDL 0)**

- 형태: `ui.theme_custom` **키 1개** — `{light?: {…}, dark?: {…}}`. **라이트·다크 각각 별도 저장**, 미설정 테마·미설정 항목은 **기본 토큰 상속**(한쪽만 지정해도 테마 전환이 깨지지 않는다 — ④ ⓓ). 각 테마 객체의 항목 = 폰트(프리셋 3종)·기준 글자크기·배경/서피스 계열·글자/강조색 계열 토큰 오버라이드(구체 토큰 키 집합은 구현 재량 — 아래 자유도 경계만 계약).
- **자유도 경계(① 확정 — 문서별과 다르게 가는 지점)**: **배경·서피스 계열 = 자유 색 허용 + 명도 대비 자동 검증**(글자 토큰과의 대비 미달 조합 = **저장 거부 422** — R27 ②. 전역은 반입 경로와 무관(설정 저장소 — content 밖)하고 인쇄에도 안 나가므로(인쇄 라이트 강제) 자유 선택의 부작용 표면이 좁다. 대비 임계값 구체 수치는 구현 실측 — stage-28 완료 기록) · **글자색·강조색 계열 = 팔레트/프리셋 값만**(자유 hex = 422 — 본문 위 가독성 직결, 배경보다 실패 비용이 크다).
- 검증 위치: 기존 settings PUT의 **키별 검증 훅**(이 키에 한해 — 다른 settings 키 계약(§4.10) 불변). 서버 완성 문장으로 거부 사유 반환(§3).
- 적용 = **`<html>` 수준 CSS 변수 런타임 주입**(빌드 불요 — screens §7). 프리셋 몇 종(세피아·고대비 등) + 커스텀(목록 구현 재량 — 프리셋도 저장 형태는 같은 키의 값).
- **복구 경로(R27 ① — 계약)**: 설정 화면 [기본값으로 되돌리기] 상시 노출(키 삭제/초기화) + 토큰 무시 안전 모드 1개(URL 쿼리 등 — 구체 형태 구현 재량. 커스텀이 아무리 깨져도 기본 토큰으로 진입 가능한 문).

**④ 경계 규약 전수 (확정 2026-08-09 — screens §5.3·§6 연동)**

| 경계 | 계약 |
|---|---|
| 임베드 카드 안 | 문서 스타일 **무시**(위 ② — 응답 부재로 봉인. 상위 문서 화면 누더기 방지) |
| 인쇄(F22) | **배경 전부 무시**(전역·문서 공통 — §6 "인쇄는 항상 라이트" 연장. `--doc-bg-*`에는 `print-color-adjust: exact`를 걸지 않는다 — F52 형광펜·글자색 한정 결정 불변). **폰트·글자크기는 인쇄 유지**(잉크와 무관 — 정리본이 화면과 같은 서체) |
| FontScale(F36-⑨) | 문서 `style.size` 지정 시 **대체**(size 미지정 문서는 기존 동작 그대로 — 중복 축 방치 없음). F52 `:t` `s=` 상대 배율(em) 곱 합성은 별개 계층 — 무변경 |
| 다크 모드 | 커스텀은 라이트·다크 **각각 저장** — 테마 전환 상시 동작(한쪽만 지정 = 다른 쪽 기본 토큰) |
| 반입 경로 | §8.2 반입 JSON 규격 무변경 — LLM·URL·문서 추출이 style을 만들 경로 0(②-1 "반입 경로 격리") |

**DDL 1건·신규 엔드포인트 0개 — 재확인 근거 (2026-08-13, 착수 문서화)**

- 이 절의 저장 지점 전수: **`documents.style` 컬럼**(DDL 1건 — nullable·기본 NULL·기존 행 소급 0, §6.2 갱신 완료(2026-08-13) + Alembic 세트는 stage-28 구현분) · **settings 키 1개**(`ui.theme_custom` — 기존 테이블·기존 API). **새 엔드포인트 0**(documents PATCH 필드 확장 + settings PUT 재사용). LLM 0. 구현 중 이 전제가 깨지면 착수 중단 후 보고(임의 확정 금지).

**구현 앵커 (2026-08-13 — 파일 수준. 행 번호는 구현 시 실측)**

- 백엔드: `backend/models.py`(`style` 컬럼) + `backend/alembic/`(신규 리비전 — 왕복 검증) · documents 라우터/스키마(`style` 화이트리스트 검증·응답 포함) · settings 저장 경로(`ui.theme_custom` 키별 검증 훅) · resolve-embeds 스키마(무변경이 정상 — 회귀 확인만).
- 프론트: 설정 화면 그룹 ⑥(전역 테마 편집 — screens §5.11) · `styles/tokens.css`(`--doc-bg-*` 14개) · 테마 주입 유틸(신규 — `<html>` CSS 변수·screens §7) · DocEditor/문서 상세(문서 스타일 폼 — screens §5.3) · 본문 렌더 래퍼(우선순위 적용·임베드/인쇄 경계).

### 4.27 이미지 첨부 — 업로드·붙여넣기·드래그앤드롭 (S29 — F54. **계약 확정 2026-08-09, 착수 문서화 2026-08-14 — stage-29 착수 전 결정 ①~④ 전건 해소분**)

> 근거: 계획서 §14 F54(단일 출처 — ① 업로드 엔드포인트 1개·② MIME 화이트리스트(svg 제외)·③ 10MB·재인코딩 없음·④ 편집 UX·범위 밖 확정·스키마 영향). 구현 중 이 계약과 어긋나는 필요(특히 DDL·신규 의존·엔드포인트 증가)가 발견되면 임의 확정 없이 착수 중단 후 보고한다(stage-29 범위 요약).
> 원칙 재확인: **신규는 업로드 1개뿐** — 저장 디렉터리·서빙 라우트·경로 탈출 차단·내용 해시 중복 제거·백업 포함은 **기존 자산 재사용**(2026-08-09·2026-08-14 코드 실측). **판별은 내용(매직 바이트)이 정본** — 파일명·`content-type`은 판정에 쓰지 않는다(§4.18 ②-3 관례·R14 교훈). 에러 규약 §3(코드 4종 불증) · 불변 규칙 4(쓰기만·수정/삭제 코드 0) · 불변 규칙 5(프론트 신규 색 0).

**① 요청 — `POST /api/uploads`(경로명 구현 재량, 이 표기가 계약 기준)**

| 항목 | 계약 |
|---|---|
| Content-Type | `multipart/form-data`만. 그 외 = **422**(기존 `convert`·`split` 라우터의 "지원하지 않는 요청 형식입니다" 관례 문장 재사용) |
| 필드 | **`file`** 1개(기존 반입 경로 `convert`·`imports`와 같은 필드명 — 이름 통일). 파일 필드 부재·빈 파일 = 422(`reason='no_file'`) |
| 다중 파일 | **요청당 1개**(여러 장은 클라이언트가 **순차 호출** — 서버 배열 수용 없음. 부분 실패 표현·순서 보장이 클라이언트 루프로 자연 해결된다) |
| 인증 | 없음(홈 네트워크 전용 — R12. 기존 전 엔드포인트와 동일) |

**② 성공 응답 — `200 OK`**

```json
{ "url": "/images/3f2a91c7b04e5d18.png" }
```

- **필드는 `url` 하나뿐**(YAGNI — 프론트가 필요한 것은 삽입할 경로뿐이다. `bytes`·`filename`·`deduplicated` 등 추가 금지).
- **신규 저장과 중복(기존 파일 재사용)의 응답이 동일**하다 — 201/200 구분도 두지 않는다(클라이언트가 구분할 이유가 0이고, "새로 저장됐는지"는 사용자에게 의미 없는 정보다).
- `url`은 항상 **절대 경로 `/images/{16진수 16자}.{ext}`** — 기존 서빙 라우트(`main.py` `GET /images/{filename:path}`)가 그대로 서빙한다.

**③ 매직 바이트 판별 규칙 (① 확정 — 확장자·content-type 사칭 방어)**

| 포맷 | 시그니처(선두 바이트) | 결정 확장자 |
|---|---|---|
| PNG | `89 50 4E 47 0D 0A 1A 0A` | `png` |
| JPEG | `FF D8 FF` | **`jpg`**(`jpeg`로 저장하지 않는다 — 기존 `_save_fetch_images`와 동일 정규화) |
| GIF | `GIF87a` \| `GIF89a` | `gif` |
| WebP | `[0:4] == "RIFF"` **그리고** `[8:12] == "WEBP"` | `webp` |

- **구현체는 앱 전체에 1개** — 기존 `backend/services/convert_service.py`의 `_detect_image_magic(data) -> 'png'|'jpg'|'gif'|'webp'|None`을 **그대로 재사용**한다(`[S71]` 포인터 정정 2026-12-09: 현행 위치 = `backend/services/format_detect.py` — stage-71에서 이동 · 구현체 1개 그대로. 중복 구현 금지. 공용 모듈로 이동하는 것은 구현 재량이며, 이동 시 기존 호출부·테스트를 함께 갱신).
- WebP 판정에 12바이트가 필요하므로 판별은 **선두 최소 12바이트 확보 후** 수행한다.
- **위 4종에 해당하지 않으면 전부 거부** — svg(② 확정 제외 — 스크립트를 품을 수 있어 F52 결정 ①(raw HTML 기각)의 우회로가 된다)·pdf·zip·HTML 오류 페이지·실행 파일이 모두 같은 경로로 귀결된다.
- **폴백 금지**: 판별 실패 시 확장자나 `content-type`으로 되돌아가 추측하지 않는다(`_save_fetch_images`의 `.get(ctype, "png")` 기본값 폴백은 **내가 요청한 URL의 응답**이라 신뢰 조건이 다르다 — 업로드 경로에 복제 금지). 이것이 R14 실측 교훈("`.pdf` 파일명이면 HTML 오류 페이지도 통과하던 검사")의 이행 지점이다.

**④ 확장자·파일명 결정 규칙 (사용자 제공 파일명 신뢰 0)**

- 저장 파일명 = **`{sha256(전체 바이트).hexdigest()[:16]}.{③의 판별 확장자}`** — 사용자 파일명은 **경로 계산에 일절 쓰지 않는다**(로그·클라이언트 안내 문구에만 쓸 수 있다). 결과가 서빙 정규식 `^[0-9a-f]{16}\.(gif|png|jpg|jpeg|webp)$`를 항상 충족한다(R16 이중 차단 유지 — 서빙 라우트는 **무변경**).
- 저장 위치 = `sources/images/`(기존 디렉터리 — `mkdir(parents=True, exist_ok=True)`).
- **중복 = 쓰기 생략**: 같은 경로 파일이 이미 있으면 **바이트를 다시 쓰지 않고** 같은 URL을 반환한다(내용 해시라 같은 파일명 = 같은 내용. 덮어쓰기 0 — 불변 규칙 4 정합). 부분 기록 파일이 남지 않도록 임시 파일 → rename 권장(구현 재량).
- **DB 기록 0**: `sources` 테이블 행도, 이미지 메타 테이블도 만들지 않는다(**DDL 0건** — 어느 문서가 어느 이미지를 쓰는지는 본문이 단일 출처). 백업(F27)은 `sources/` zip 스냅샷이라 **개정 0건**(코드 변경 없이 자동 포함).

**⑤ 크기 상한과 적용 지점 (③ 확정 — 파일당 10MB)**

- 상한 = **10MB(10 × 1024 × 1024 바이트) / 파일**. 초과 = 422(`reason='too_large'`) + **파일 저장 0**.
- **적용은 스트리밍 중 조기 차단** — 본문을 청크로 읽으며 누적 바이트가 상한을 넘는 즉시 중단한다(전체를 메모리·임시 파일에 받은 뒤 재는 방식 금지).
- `Content-Length` 헤더가 있으면 읽기 전 **1차 차단**에 쓰되 **신뢰하지 않는다** — 실제 누적 바이트가 정본(헤더 위조·chunked 전송 대비).
- **재인코딩·리사이즈·썸네일·EXIF 스트립 없음** — 원본 바이트를 그대로 저장한다(Pillow 등 **신규 의존 0** — F42/R19 "포맷당 파서 1개·계획서 등재 후 추가" 원칙).

**⑥ 에러 표 (§3 규약 — 코드 집합 4종 불증, 구분자는 `detail.reason`)**

| 조건 | 상태 | code | detail.reason | message 형태(한국어 사람 말 + 다음 행동) |
|---|---|---|---|---|
| multipart 아님 | 422 | `VALIDATION_ERROR` | (기존 관례 detail) | "지원하지 않는 요청 형식입니다(multipart/form-data만 허용)" |
| `file` 필드 없음·빈 파일 | 422 | `VALIDATION_ERROR` | `no_file` | "올릴 이미지 파일이 없습니다" |
| 10MB 초과 | 422 | `VALIDATION_ERROR` | `too_large` | "이미지가 너무 큽니다(10MB 이하만 올릴 수 있습니다)" |
| 매직 바이트 4종 불일치(svg·pdf·위조 확장자 등) | 422 | `VALIDATION_ERROR` | `unsupported_type` | "이미지 파일이 아닙니다. PNG·JPG·GIF·WebP만 올릴 수 있습니다" |
| 디스크 쓰기 실패 등 서버 사정 | 500 | `INTERNAL` | — | 기존 공통 핸들러 |
| **[S76]** multipart인데 본문을 해석하지 못함(boundary 누락 · 구문 오류) | 422 | `VALIDATION_ERROR` | `bad_body` | "요청 본문을 해석할 수 없습니다(전송 형식 오류) — 다시 시도해 주세요"(§4.3 `[S74]` ①과 같은 문구) |

- **[S76](편성 2026-12-11 · Design v1.98 → 구현 실측 확정 2026-12-12 · Design v1.99 · 정본 = `stage-76-backend-input-robustness.plan.md` §2 D · FB-61 ⓒ)**: 위 표 마지막 행 가산. 종전 = python-multipart 구문 오류(`FormParserError`)는 **500 + 파서 영어 문구 노출**("Expected boundary character …") · starlette `MultiPartException`(boundary 누락 등)은 첫 행 문구 "multipart/form-data만 허용" + `detail.content_type:null`. **`[S74]` "§4.27 문구 무변" 번복** — 사유: 클라이언트가 multipart를 보냈는데 "multipart만 허용"이라 답하는 것은 원인과 다음 행동을 틀리게 알려 주고(첫 행 문구가 맞는 경우는 Content-Type 자체가 다를 때뿐), 같은 깨진 본문이 반입·변환·분할에서는 이미 `bad_body`다(`[S74]`) — 입구별로 답이 갈릴 이유가 없다. **첫 행(Content-Type이 multipart가 아님)은 문구·detail 무변** · 10MB 초과(`too_large`)는 해석 실패보다 먼저 판정(종전 순서 그대로) · 프론트는 `message`를 그대로 렌더하므로 화면 코드 무변. 파일 저장 0(거부 시 부작용 0 그대로).
- **413·415는 쓰지 않는다** — §3이 코드 집합을 4종으로 고정했고(상태 코드는 각 코드의 기본값, `INTERNAL`의 500/502만 예외), 원인 구분은 이미 `detail.reason` 전례(§3 상류 실패 규약)가 담당한다. 프론트는 `code`로 분기하지 않고 **서버 `message`를 그대로 렌더**한다.
- **거부 시 파일 시스템 부작용 0**(부분 파일·임시 파일 잔존 없음).

**⑦ 프론트 계약 요약 (④ 편집 UX — 상세는 screens §5.3 S29)**

- 진입점은 **공용 `MarkdownFieldEditor` 1곳**(DocEditor 본문·해설 전 사용처 자동 파급 — 사용처별 분기 금지). 그 안의 사용자 조작은 **붙여넣기 · 드래그앤드롭 · 툴바 이미지 삽입 버튼 3종**이며(툴바 버튼은 2026-08-14 추가 — screens §5.3 S29 ⓗ), **셋 다 같은 순차 업로드 루프를 공유한다**(요청당 파일 1개 = ① 계약 유지 · 서버 계약 ①~⑥ 무변경 · 신규 엔드포인트 0).
- 툴바 버튼은 숨긴 `<input type="file" accept=(③의 4종) multiple>` **1개를 여는 진입점일 뿐**이다 — 업로드·삽입·실패 표시 코드는 붙여넣기·드롭과 동일 경로(신규 업로드 경로 0).
- 삽입 문자열 = **`![](/images/…)`**(alt 비움). 삽입은 반드시 기존 **`insertAtCursor`** 경유 — 활성 편집 표면 추상화(`getSurface()`: 편집·분할 모드 = 본문 textarea / 미리보기 모드 = **활성 블록 textarea**, S27 자산)를 그대로 재사용하며 표면별 분기 코드를 새로 만들지 않는다.
- **업로드 전에 표면 존재를 먼저 확인**한다(진입점 3종 공통 — 미리보기 모드에서 활성 블록이 없으면 안내만 하고 **요청하지 않는다** — 삽입하지 못할 파일을 디스크에 쌓지 않기 위한 계약).
- 이미지가 없는 붙여넣기(텍스트·HTML)와 비이미지 드롭은 **업로드 요청 0**이며 기존 동작을 가로채지 않는다.

**DDL 0건·신규 엔드포인트 1개 — 재확인 근거 (2026-08-14, 착수 문서화 · 코드 실측)**

- 재사용 자산 전수: **저장 디렉터리** `sources/images/`(`storage_paths.SOURCES_IMAGES_DIR` — `[S71]` 포인터 정정 2026-12-09: 종전 표기 `convert_service.…` · 아래 `_detect_image_magic` = `format_detect` · `_save_fetch_images` = `jobs/fetch`) · **서빙** `GET /images/{filename:path}`(정규식 + `resolve()`·`is_relative_to` — R16 이행분, **무변경**) · **매직 판별** `_detect_image_magic` · **해시 파일명 규칙** `{sha256[:16]}.{ext}`(`_save_fetch_images`) · **백업** `backup_service`의 `sources/` zip(개정 0). 신규는 **업로드 라우터 1개**뿐이다.
- 저장 지점 전수: **파일 시스템만**(`sources/images/`). DB 쓰기 0 · DDL 0 · Alembic 0 · settings 키 0 · LLM 0 · 신규 의존 0(백엔드·프론트 공통).
- **범위 밖 확정(계획서 §14 F54)**: 동영상 업로드 · 외부 사이트 iframe 임베드 · **고아 이미지 정리**(불변 규칙 4 우선 — 디스크 상한은 실사용 실측 후 재검토). **← S52(편성 2026-09-14)**: 고아 이미지 정리는 별지 D8 확정(2단계 · 삭제 주체 = 사용자)에 따라 **§4.32**로 편성 — 불변 규칙 4 개정(업로드·수집 이미지 = 파생물) · 이 절의 업로드·서빙 계약은 무변(휴지통 `.trash/`는 서빙 정규식이 이미 거부).

**구현 앵커 (2026-08-14 — 파일 수준. 행 번호는 구현 시 실측)**

- 백엔드: `backend/routers/uploads.py`(신규) · `backend/main.py`(라우터 등록만 — 이미지 서빙·SPA 폴백 구간 diff 0이 정상) · `backend/services/convert_service.py`(`_detect_image_magic`·`SOURCES_IMAGES_DIR` 재사용 지점 — 공용 이동 시 호출부·테스트 동기).
- 프론트: `frontend/src/api/client.ts`의 `postForm` 재사용(FormData 처리 기존 구현) · `frontend/src/components/MarkdownFieldEditor.tsx`(paste·drop 핸들러·진행/실패 `role="status"`·`insertAtCursor` 경유) — 1차 구현분에서 `EditablePreview.tsx`는 **무변경**이었다(활성 블록 표면은 이미 `registerSurface`로 부모에 노출돼 있다). **후속 정밀화(2026-08-14)로 `EditablePreview.tsx` `handleDraftBlur` 1곳만 변경**된다 — 창 포커스 상실(`document.hasFocus() === false`)은 확정 사유가 아니라는 S27 계약 정밀화(screens §5.3 S27 ⓒ · stage-29 2-6). 툴바 이미지 삽입 버튼(⑦·screens S29 ⓗ)은 `MarkdownFieldEditor.tsx` 안에서 끝난다.

### 4.28 노트(베타) — 블록 문서 저장·CRUD (S33 — 에디터 v2 M33. **계약 확정 2026-08-16, 지시서 `stage-33-notes-surface.plan.md`**)

> 근거: 별지 `editor-v2.plan.md` §5.2(저장 모델)·§6(데이터 모델)·§12(D9 드래프트 격리) + 계획서 §6.2 `notes`(스키마 단일 출처). 이 절은 **에디터 v2가 `documents`를 건드리지 않고 착지할 신규 저장소**의 계약이다 — **기존 문서 API(§4.2)·FTS(§4.12)·백업(F27)·리더 경로는 1바이트도 변하지 않는다.**
> 원칙 3줄: ① **소스 오브 트루스 = 블록 JSON**(`content_blocks`) ② **Markdown(`content`)은 파생 프로젝션이며 서버가 만들지 않는다** — 클라이언트 변환기(M32 `editor2/transform/blocksToMarkdown`)의 산출물을 **함께 저장**할 뿐이다(앱의 Markdown 파서는 여전히 프론트의 remark 1개 — F42/R19·D4) ③ 서버는 블록 내부 구조를 **검증하지 않는다**(검증하는 순간 스키마 정본이 둘이 된다 — 정본은 `frontend/src/editor2/schema/blocks.ts`).
> 에러 규약 §3(코드 4종 불증 · 구분자는 `detail.reason`) · 페이지네이션 §3 · 소프트 삭제 §3·불변 규칙 3.

**① 엔드포인트 — 신규 5개(전부 [S33])**

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/notes` | 목록 — 페이지네이션·검색·소프트 삭제 필터(② 참조). 항목에 본문 필드 **미포함** | S33 |
| `POST /api/notes` | 생성 — `200 OK` + 노트 표현(**201을 쓰지 않는다** — §4.27 ②의 "구분을 만들지 않는다" 관례 계승) | S33 |
| `GET /api/notes/{id}` | 단건 — 본문 전체. 삭제분도 `200` + `is_active:false`(목록에서만 기본 제외 — §3) | S33 |
| `PATCH /api/notes/{id}` | 부분 수정 — `title` · (`content_blocks` + `content`) 쌍. **`is_active`는 받지 않는다**(복구 경로는 베타 범위 밖 **← S52 개정(2026-09-14)**: 복구는 아래 전용 `restore` 엔드포인트 — PATCH는 계속 받지 않는다) | S33 |
| `POST /api/notes/{id}/restore` | **소프트 삭제 복원**(`is_active=1` UPDATE만 · 멱등 · 404 · 본문 무접촉) — 계약 = **§4.32 [S52]**(편성 추기 2026-09-14 · 구현 실측 확정 2026-09-15 · 휴지통 목록은 `GET /api/trash/notes`) | **S52** |
| `DELETE /api/notes/{id}` | **소프트 삭제**(`is_active=0` UPDATE만 — 물리 삭제 코드 0) · **재삭제 멱등** · 응답 = 삭제된 노트 표현 | S33 |
| `POST /api/notes/{id}/duplicate` | **복제**(FB-2 잔여 — stage-48 편성 2026-09-12 · 구현 실측 확정 같은 날) — 요청 본문 없음 · `200 OK` + **새 노트의 표현** · 계약 = ⑦ | **S48** |

- **LLM 0 · 잡 0 · 파일 쓰기 0 · settings 키 0** — 이 기능은 DB 테이블 1개만 쓴다.
- 인증 없음(홈 네트워크 전용 — R12, 기존 전 엔드포인트와 동일).

**② 노트 표현(단건·생성·수정·삭제 응답 공통)**

```json
{
  "id": 12,
  "title": "정규화 정리",
  "content_blocks": { "version": 1, "blocks": [ { "id": "b1", "type": "paragraph", "content": [] } ] },
  "content": "## 정규화\n\n제1정규형은 …",
  "blocks_version": 1,
  "is_active": true,
  "created_at": "2026-08-16T21:03:11",
  "updated_at": "2026-08-16T21:07:52"
}
```

- `content_blocks`는 **JSON 객체로 주고받고 DB에는 TEXT로 직렬화 저장**한다(`json.dumps(ensure_ascii=False)`). 응답 시 역직렬화.
- `blocks_version` = `content_blocks.version`의 **컬럼 사본**(서버가 채운다). 사유: M34 지연 마이그레이션이 "버전 n 이하 전부"를 **SQL로** 찾아야 하는데, 서버가 JSON을 해석하지 않는 계약과 양립하려면 컬럼이어야 한다(§6.2 주석 동일).
- 목록 항목은 본문 대신 **`excerpt`**: `{ "id", "title", "excerpt", "blocks_version", "is_active", "created_at", "updated_at" }`.
  `excerpt` = 저장된 `content`의 **개행·연속 공백을 1칸으로 축약한 뒤 앞 200자 슬라이스**(*2026-08-16 구현에 맞춰 순서 정정 — 초판은 "슬라이스 후 축약"이었으나, 그 순서면 개행이 많은 노트에서 표시 가능한 글자가 200자에 크게 못 미친다. 결과 품질이 나은 쪽을 계약으로 삼는다*). **Markdown 기호를 제거하지 않는다** — 서버는 Markdown을 해석하지 않는다는 원칙 ②의 귀결이며, 표시 품질은 베타에서 수용한다.

**③ 요청 스키마와 검증 (얕은 검증만 — 딥 검증 금지)**

| 필드 | 규칙 |
|---|---|
| `title` | 문자열, **빈 문자열 허용**(목록의 "제목 없음" 표시는 프론트 몫 — 첫 헤딩 자동 추출 같은 추론 금지). 200자 초과 = 422 `title_too_long` |
| `content_blocks` | **객체**이고 `version`이 **1 이상 정수**, `blocks`가 **배열**인지까지만 확인. 블록 내부 타입·필드는 검사하지 않는다. 위반 = 422 `blocks_invalid`. **버전 상한을 두지 않는다**(서버는 스키마 진화의 게이트가 아니다) |
| `content` | 문자열(Markdown 프로젝션). 서버는 **생성·정규화·검증 어느 것도 하지 않는다** |
| 동반 규칙 | `content_blocks`와 `content`는 **항상 함께** 온다. 한쪽만 = 422 `projection_required`(생성·수정 공통 — 이원화 드리프트의 원천 차단) |
| 크기 상한 | `content_blocks` 직렬화 **1,000,000자** · `content` **200,000자**(기존 텍스트 상한 관례 §4.18 ⑤ 계승) · 초과 = 422 `too_large` |

- `POST`는 `title`·`content_blocks`·`content` 필수(빈 노트는 `{"version":1,"blocks":[]}` + `""`로 생성).
- `PATCH`는 **부분 지정**(주지 않은 필드 무변경). 단 동반 규칙은 그대로 적용된다.

**④ 목록 계약**

| 파라미터 | 계약 |
|---|---|
| `page`·`size` | §3 페이지네이션(`{items,total,page,size}`), 기본 `size=50` |
| `q` | `title`·`content` **LIKE 부분 일치**(공백 트림·비면 무시). **FTS5를 쓰지 않는다** — notes는 FTS 색인 대상이 아니다(⑥) · **[S74](편성 2026-12-10 → 구현 실측 확정 2026-12-10 · 지시서 `stage-74-v3-search-recall-ops.plan.md` §2 B)**: `q`의 `%`·`_`·`\`는 **글자 그대로** 일치(LIKE 이스케이프 — 종전 와일드카드로 오일치) · 질의 전체 한 덩어리 일치는 무변(토큰화 안 함) · 휴지통 노트 목록(§4.32)도 같은 규칙 |
| `include_inactive` | `1`이면 삭제분 포함(§3 소프트 삭제 규약). 기본은 `is_active=1`만 |
| 정렬 | `updated_at DESC` 고정(정렬 옵션 없음 — YAGNI) |

**⑤ 에러 표 (§3 규약 — 코드 집합 4종 불증)**

| 조건 | 상태 | code | detail.reason | message 형태(한국어 사람 말 + 다음 행동) |
|---|---|---|---|---|
| 노트 없음 | 404 | `NOT_FOUND` | — | "노트를 찾을 수 없습니다" |
| `content_blocks` 형태 위반 | 422 | `VALIDATION_ERROR` | `blocks_invalid` | "노트 내용을 저장할 수 없습니다(형식 오류) — 새로고침 후 다시 시도해 주세요" |
| 블록/프로젝션 한쪽만 전송 | 422 | `VALIDATION_ERROR` | `projection_required` | "노트 내용과 미리보기 텍스트는 함께 저장해야 합니다" |
| 크기 상한 초과 | 422 | `VALIDATION_ERROR` | `too_large` | "노트가 너무 큽니다 — 내용을 나눠 주세요" |
| 제목 200자 초과 | 422 | `VALIDATION_ERROR` | `title_too_long` | "제목이 너무 깁니다(200자 이하)" |
| 서버 사정 | 500 | `INTERNAL` | — | 기존 공통 핸들러 |

- 프론트는 `code`로 분기하지 않고 **서버 `message`를 그대로 렌더**한다(§3 관례).

**⑥ 경계·무접촉 확인 (재사용 자산 전수 — 2026-08-16 계약 시점)**

| 항목 | 계약 |
|---|---|
| DDL | **신규 테이블 1개(`notes`)만** — 계획서 §6.2가 단일 출처, **Alembic 세트 필수**(불변 규칙 6). `documents`·기타 테이블 diff 0 |
| FTS(§4.12) | **notes 미색인** — 가상 테이블·트리거 추가 0. 노트 검색은 ④의 LIKE(개인 노트는 건수가 작다. 필요 실측 시 계획서 먼저) |
| 백업(F27) | **개정 0건** — 백업은 `study.db` VACUUM INTO라 새 테이블이 자동 포함된다 |
| 이미지(§4.27) | **재사용** — 노트 표면의 붙여넣기·드롭·삽입 3진입점이 기존 `POST /api/uploads`를 그대로 호출한다(요청당 1장·순차 루프). 신규 업로드 경로 0 |
| 참조 칩 피커(S34) | **재사용** — 대상 검색 = **`GET /api/search?q=`**(FTS 검색 · item에 `doc_no`·`title`이 이미 있다 — 칩이 필요한 것 전부) · 최근/목록 보조 = `GET /api/documents`(§4.2 필터·페이지네이션) · 제목 조회 = `POST /api/documents/resolve-embeds`(§4.19) 배치. **전부 읽기 전용 사용**이라 `documents` 무접촉 계약과 정합. 신규 API 0 |
| 소프트 삭제 복구 | **엔드포인트 없음**(베타 범위 밖) — 삭제분 확인은 `include_inactive=1`로만. 휴지통 UI는 실수요 확인 후 계획서 먼저 **← S52 개정(편성 2026-09-14)**: `POST /api/notes/{id}/restore` + `GET /api/trash/notes` + 휴지통 화면(screens §5.17) — 계약 = §4.32. `include_inactive=1`은 그대로 유지 |
| 동시 편집 | 낙관적 잠금·버전 충돌 처리 **없음**(단일 사용자 전제 — 별지 §7.2). 마지막 저장이 이긴다 |

**구현 앵커 (2026-08-16 — 파일 수준. 행 번호는 구현 시 실측)**

- 백엔드: `backend/routers/notes.py`(신규) · `backend/schemas/note.py`(신규) · `backend/models.py`(`Note` 모델 추가만) · `backend/main.py`(라우터 등록 1줄) · `backend/alembic/versions/*`(신규 리비전 1개). **서비스 계층 신설 없음**(CRUD뿐 — 비즈니스 로직 0).
- 프론트: `frontend/src/editor2/api/notes.ts`(React Query 훅 — 기존 `api/client.ts` 재사용) · 화면은 screens §5.16.

**⑦ 노트 복제 — `POST /api/notes/{id}/duplicate` [S48] (stage-48 편성 추기 2026-09-12 → **구현 실측 2026-09-12 확정**(Design v1.58) — 아래 표 그대로 구현 · `test_notes_duplicate.py` 13 passed(제목 규칙 ⓐ~ⓖ·삭제분 404·원본 무변) · 규약 정본 = `stage-48-minor-polish.plan.md` 규약 C · 경위 = 같은 문서 §7)**

> 별지 `editor-v2.plan.md` §13 FB-2의 잔여분(복제). **DDL 0(계획서 §6.2 무변 · Alembic 불필요) · 기존 5개 엔드포인트 계약 무변 · `NoteOut` 표현 재사용 · 서비스 계층 신설 0.** 서버가 하는 일은 "행 1개 읽어 행 1개 INSERT"뿐이다 — 원칙 ③(블록 내부 미해석)을 그대로 지킨다.

| 항목 | 계약 |
|---|---|
| 요청 | 본문 **없음**(경로 파라미터 `id`만) |
| 응답 | `200 OK` + **새 노트의 노트 표현**(② 공통 — 201 사용 안 함 · `id`는 새 값 · `created_at`·`updated_at` 새 값 · `is_active: true`) |
| 제목 | `원제.rstrip() + " (사본)"` · 원제가 공백뿐이면 `"(사본)"` · 결과가 200자를 넘으면 **원제를 잘라** 200자 이하로 맞춘다(접미사 유지 — 복제가 `title_too_long`으로 실패하는 경로 0) · 반복 복제는 `" (사본)"` 누적(일련번호 0 — YAGNI) |
| 본문 | `content_blocks`(TEXT)·`content`·`blocks_version` **원본 컬럼 값 그대로 복사** — **블록 id 재부여 0**(블록 id는 문서 내부 유일성만 필요 · 앵커 칩은 헤딩 텍스트 기준 · 사이드카는 로드마다 재유도. 재부여는 서버의 블록 해석을 요구해 원칙 ③ 위반) · 크기 상한 재검증 불필요(원본이 이미 통과한 값) |
| 원본 | **무변**(읽기만) |
| 삭제된 원본(`is_active=0`) | **404 `NOT_FOUND`** — 없는 id와 같은 응답("노트를 찾을 수 없습니다"). 사유: 삭제분 복제는 ⑥ "복구 엔드포인트 없음"의 우회 경로가 된다(휴지통·복구 = D8-구현 별도) |
| 에러 | 404뿐(422 경로 없음 — 본문 없음·제목은 서버가 맞춤) · 500 공통 핸들러 · 프론트는 `message` 그대로 렌더(§3) |
| 트랜잭션 | INSERT 1건 + commit(`create_note`와 동일 경로) · LLM 0 · 파일 쓰기 0 · settings 키 0 |

- 구현 앵커: `backend/routers/notes.py` `duplicate_note` + 순수 제목 헬퍼 `_duplicate_title` · 테스트 `backend/tests/test_notes_duplicate.py`(in-memory SQLite + TestClient 관례) · 프론트 `api/notes.ts` `useDuplicateNote()` · 진입점은 screens §5.16 S48(목록 행 [복제] 1곳).

### 4.29 documents 블록 저장 — 에디터 v2 저장 전환·지연 마이그레이션 (S35 — 에디터 v2 M34. **계약 확정 2026-08-18, 지시서 `stage-35-documents-blocks.plan.md`**)

> 근거: 별지 `editor-v2.plan.md` §6(데이터 모델)·§8 M34 행 + 계획서 §6.2 documents 3컬럼(**R42** — 불변 규칙 6 절차) + **§4.28(S33 notes)의 원칙 전건 계승**. **신규 엔드포인트 0** — 기존 §4.2의 `GET /api/documents/{id}`·`PATCH /api/documents/{id}` 두 곳의 **필드 확장**뿐이다.
> 원칙 3줄: ① **전환 문서(`blocks_version IS NOT NULL`)의 소스 오브 트루스 = 블록 JSON**(`content_blocks`·`explanation_blocks`) — `content`·`explanation`은 **프로젝션 저장소로 역할 전환**(서버가 만들지 않는다 — 클라이언트 변환기(M32) 산출물을 함께 저장만. 리더·퀴즈·인쇄·FTS·LLM·백업은 계속 프로젝션을 소비 = **무변경**) ② 서버는 블록을 **해석·딥 검증하지 않는다**(정본 = `frontend/src/editor2/schema/blocks.ts` — §4.28 원칙 ③ 동일) ③ **미전환 문서(3컬럼 NULL)의 계약은 1바이트도 변하지 않는다**(하위 호환 = 퇴로 — M34 게이트 조건).
> 에러 규약 §3(코드 4종 불증) · 트랜잭션·소프트 삭제 등 기존 documents 계약 전건 유지.

**① 상세 응답 확장 — `GET /api/documents/{id}` [S35]**

- 추가 3필드: `content_blocks`(**객체 | null**) · `explanation_blocks`(**객체 | null**) · `blocks_version`(**정수 | null**). DB에는 TEXT로 직렬화 저장·응답 시 역직렬화(§4.28 ② 동일).
- **목록(`GET /api/documents`)·batch(`GET /api/documents/batch`)는 무변경** — 블록 필드 미포함(인쇄 뷰는 프로젝션 소비).

**② PATCH 확장 — 동반 규칙 2쌍 [S35]**

| 필드 | 규칙 |
|---|---|
| `content_blocks` ↔ `content` | **항상 함께**(한쪽만 = 422 `projection_required` — §4.28 ③ 동반 규칙 준용). `content_blocks: null` 전송은 **불허**(422 `blocks_invalid` — 전환 해제는 클라이언트 명령이 아니라 ④의 서버 규약) |
| `explanation_blocks` ↔ `explanation` | 동일 동반 규칙. **두 쌍은 서로 독립**(본문만·해설만 각각 저장 가능). `explanation_blocks: null` + `explanation` 동반 = 해설 블록 제거(전환 상태는 유지 — 전환 판정은 본문 축뿐) |
| 얕은 검증 | §4.28 ③ 동일 — `version` 1 이상 정수·`blocks` 배열까지만(버전 상한 없음). 위반 = 422 `blocks_invalid`. 크기 상한 = 블록 필드 각 **1,000,000자** 초과 = 422 `too_large` |
| `blocks_version` | 요청 필드가 아니다 — **서버가 `content_blocks.version`의 컬럼 사본으로 채운다**(§4.28 ② 전례. 지연 마이그레이션의 SQL 조회·전환 판정 단일 기준) |
| 그 외 필드 | `title`·`answer`·`choices`·`difficulty`·`style`·태그 등 기존 계약 **무변경** — 전환 상태를 건드리지 않는다 |

**③ 전환(지연 마이그레이션)의 성립 — 별도 엔드포인트 없음**

- **블록 쌍을 처음 동반한 PATCH가 곧 전환**이다. 열람·편집 진입은 DB를 쓰지 않는다(클라이언트가 Markdown → 블록을 **메모리에서만** 변환해 편집 표면에 올린다 — 리더 무변경·쓰기 증폭 0).
- **일괄 변환 금지**(R36) — 배치 변환은 이 API를 경유하는 **별도 수동 스크립트**(드라이런 기본·자동 실행 결선 금지)로만.

**④ 전환 해제(강등) 규약 — 이중 저장 드리프트의 원천 차단**

- **블록을 동반하지 않고 `content` 또는 `explanation`을 기록하는 모든 경로는 같은 트랜잭션에서 3컬럼(`content_blocks`·`explanation_blocks`·`blocks_version`)을 NULL로 되돌린다**(전환 해제). 해당 경로 = ⓐ 클라이언트 PATCH(구 편집기·DocEditor 모달 저장) ⓑ **서버 내부 기록 전부**(F30 재생성 [교체] · F44 답지 해설 반영·해설 채택 등 — 전수 목록은 stage-35 완료 기록이 정본). 구현은 공용 헬퍼 1곳(경로별 복붙 금지 — 누락 1곳이 곧 "옛 블록이 최신 본문을 되돌리는" 조용한 손실 경로다).
- **전환 해제는 손실 이벤트가 아니다** — 그 시점 최신 본문(프로젝션)이 소스로 승격될 뿐이고, 다음 편집 저장에서 지연 전환이 재전환한다(복구 경로 겸용). 블록에만 담기던 표현(프로젝션 손실 목록 — M36 문서화 대상)은 그 시점 프로젝션 기준으로 남는다 — **알려진 동작·매뉴얼 명시**(조용한 손실 아님).

**⑤ 봉인·무접촉 (재사용 자산 전수 — 2026-08-18 계약 시점)**

| 항목 | 계약 |
|---|---|
| 정답·해설 유출면(불변 규칙 1) | quiz/session·resolve-embeds 등 **파생 응답에 블록 필드 부재**(필터링이 아니라 부재 — §4.19·R20 봉인 기법 동일. `explanation_blocks`가 새 유출면이 되지 않는다) |
| FTS(§4.12) | 계속 `content`·`explanation`(프로젝션) 색인 — **blocks 미색인·가상 테이블/트리거 개정 0** |
| LLM(변환·재생성·해설 생성) | 프롬프트 입력·산출 전부 프로젝션 소비 — **무변경**(산출 반영은 ④ 전환 해제 경유) |
| 백업(F27) | **개정 0** — VACUUM INTO라 새 컬럼 자동 포함 |
| 리더·인쇄 | 프로젝션 소비 — **무변경**. 명시 예외 1건 = 리더 이미지 `{w=}` 반영(M33 이월분 — screens §5.3 S35·별도 격리) |
| DDL | 3컬럼 추가만(계획서 §6.2 단일 출처 · **Alembic 세트 필수** — 불변 규칙 6 · 기존 행 소급 0 = 전부 미전환) |

**⑥ 에러 표 — §4.28 ⑤ 준용(코드 집합 4종 불증)**

| 조건 | 상태 | code | detail.reason |
|---|---|---|---|
| 블록 형태 위반·`content_blocks: null` | 422 | `VALIDATION_ERROR` | `blocks_invalid` |
| 블록/프로젝션 한쪽만 전송 | 422 | `VALIDATION_ERROR` | `projection_required` |
| 블록 크기 상한 초과 | 422 | `VALIDATION_ERROR` | `too_large` |

> 각주(구현 실측 2026-08-18 — stage-35 검토 D-2): `content_blocks: null`을 **단독**(`content` 미동반)으로 보내면 동반 규칙 검사가 먼저 걸려 `projection_required`로 응답한다(1행과 2행이 겹치는 구간). `content` 동반 시에는 규정대로 `blocks_invalid`. 상태 코드·`code`는 두 경우 동일하므로 계약 위반이 아니라 우선순위 명시다.

**⑦ POST 확장 — 생성 시 블록 동반 [S36 — M35 표면 통합. 계약 확정 2026-08-19, 지시서 `stage-36-surface-unify.plan.md`]**

- `POST /api/documents`가 ②와 **같은 동반 규칙·얕은 검증·크기 상한**으로 `content_blocks`↔`content` · `explanation_blocks`↔`explanation` 쌍을 받는다(한쪽만 = 422 `projection_required` · 에러 표 ⑥ 그대로). 동반 생성된 문서는 **태생 전환**(`blocks_version`은 ②와 동일하게 서버가 컬럼 사본으로 채운다). 검증 로직은 PATCH 구현과 공용(복붙 금지).
- **블록 미동반 POST = 종전 계약 그대로 미전환 생성**(하위 호환 무변 — 반입·생성 서버 경로(F40/F42/F45 등)와 구 편집기는 1바이트도 변하지 않는다). **신규 엔드포인트 0 · 목록·batch·봉인(⑤) 무변.**
- 배경: M35 편집 표면 통합으로 신규 작성 경로(`/docs/new`·탐색/커리큘럼 create 모달)가 새 편집기를 쓰게 되면서, 생성 시점부터 블록 쌍을 저장할 길이 필요해졌다(생성 후 PATCH 2회 왕복은 기각 — 절반 저장 상태가 생긴다).

**구현 앵커 (2026-08-18 — 파일 수준. 행 번호는 구현 시 실측)**

- 백엔드: `backend/routers/documents.py`(상세·PATCH 확장 · **⑦ POST 확장은 S36 구현분**) · `backend/schemas/*`(문서 스키마 확장) · `backend/models.py`(3컬럼) · **전환 해제 공용 헬퍼 1곳**(서버측 content/explanation 기록 경로가 전부 경유) · `backend/alembic/versions/*`(신규 리비전 1개).
- 프론트: `frontend/src/editor2/**`(documents 편집 표면·저장 훅 — 사이드카 결선 필수) · 화면 계약 = screens §5.3 S35(진입 분기) · **§5.3 S36(표면 통합·UX 마감)**.

### 4.30 웹 임베드 북마크 카드 — 메타데이터 조회 (S37 — 에디터 v2 M35 후반부·R39. **계약 확정 2026-08-19 · 착수 문서화 2026-08-21 — 지시서 `stage-37-custom-blocks.plan.md`**(계약 확정·착수 분리는 §4.26 전례 — 본문은 선확정분 무개정). 범위 분할 정본 = `stage-36-surface-unify.plan.md` "범위 분할")

> 근거: 별지 `editor-v2.plan.md` §7.1 7번(웹사이트 임베드 = 화이트리스트 iframe + 북마크 카드 폴백)·§9 **R39**. 북마크 카드에 제목·설명·썸네일을 채우려면 대상 URL의 HTML(OpenGraph/`<title>`)을 읽어야 하는데, 브라우저에서 외부 사이트 fetch는 CORS로 불가하다 — **서버측 fetch 엔드포인트 1개**가 필요하다. 이 앱의 서버측 아웃바운드는 URL 반입(§4.18)·큐넷(§4.16)에 이어 세 번째이며, **사용자 지정 URL을 인증 없는 로컬 서버가 대신 fetch**하므로 SSRF 가드를 계약으로 명시한다(R12 — 홈 네트워크 전용이라도 내부망 프로브 경로를 열지 않는다).
> **원시 HTML 렌더가 아니다**(F43 ⓐ 불번복) — 서버는 메타 문자열만 추출해 돌려주고, 임베드 블록은 앱 컴포넌트다.

**① 엔드포인트 — 신규 1개**

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `POST /api/web-embed/preview` | body `{"url": "https://…"}` → 대상 페이지 메타 추출. **DB 쓰기 0 · 파일 쓰기 0 · LLM 0**(순수 조회 — 캐시 저장은 클라이언트가 블록 JSON 안에 한다) | S37 |

- 응답: `{"url", "title", "description", "site_name", "image", "favicon", "fetched_at"}` — `url` 외 전부 **문자열|null**(추출 실패 필드는 null·부분 성공 허용). `image`·`favicon`은 **원격 URL 그대로**(서버가 다운로드·저장하지 않는다 — `sources/` 무접촉·불변 규칙 4 무관).
- **캐시·오프라인 계약(클라이언트)**: 응답 메타는 **웹 임베드 블록의 prop으로 저장**되고(블록 JSON = 소스 — D1), 렌더는 항상 저장분을 쓴다(재조회는 사용자의 [메타 새로고침] 명시 조작뿐 — 열람·편집 진입 시 자동 재fetch 금지). 오프라인·썸네일 로드 실패 시 = 저장된 제목·도메인 텍스트 카드로 강등(썸네일 자리는 파비콘/도메인 이니셜 폴백 — 조용한 실패 없음·기능 성립).
- 메타 조회 실패는 **삽입을 막지 않는다** — URL만의 카드로 삽입(제목 없는 카드 = 정상 상태).

**② SSRF·자원 가드 (전건 서버 강제 — 계약)**

| 가드 | 계약 |
|---|---|
| 스킴 | `http`·`https`만(그 외 = 422 `invalid_url`) |
| 주소 차단 | **호스트명을 해석한 결과 IP**가 루프백·사설 대역(RFC1918)·링크로컬(169.254/16 — 클라우드 메타데이터 포함)·멀티캐스트이면 422 `blocked_address`. **리다이렉트 추적 시 매 홉 재검증**(첫 홉만 검사하는 우회 금지) · 리다이렉트 최대 5회 |
| 응답 제한 | `Content-Type`이 HTML 계열일 때만 본문 파싱 · 본문 읽기 상한 **512KB**(스트리밍 중 조기 차단 — §4.27 ⑤ 관례) · 타임아웃 **5초** |
| 산출 제한 | 추출 필드 각 **1,000자 절단** · HTML은 파싱 후 폐기(저장·전달 0 — 원시 HTML이 클라이언트로 가지 않는다) |
| 실패 | 타임아웃·HTTP ≥400·비HTML·상한 초과 = 422 `fetch_failed`(§3 코드 4종 불증 — 전부 `VALIDATION_ERROR`·message는 한국어 사람 말). 서버 결함만 500 |

- **[S74] 검증한 주소로만 연결(편성 2026-12-10 · Design v1.96 → 구현 실측 확정 2026-12-10 · Design v1.97 · V3-17 ③ · 정본 = `stage-74-v3-search-recall-ops.plan.md` §2 D)**: 위 "주소 차단"의 검증과 실제 연결 사이에 **이름을 다시 해석하지 않는다**(DNS 리바인딩 TOCTOU 봉합) — hop마다 `net_safety.assert_public_host`가 검증을 통과한 주소 목록을 돌려주고, 그 hop의 연결은 그 주소들로만 연다(`net_safety.pinned_opener`). HTTPS의 SNI·인증서 호스트명 검증과 `Host` 헤더는 원래 호스트명 그대로 · **프록시를 거치지 않는다**(직접 연결만 — 프록시가 재해석하면 고정이 무의미). 같은 규칙을 §4.11 URL 반입(F35-1 — `POST /api/convert` `{url}` · `fetch_source._download_source_url`)에도 적용 · §4.13 큐넷 어댑터(`fetchers/registry.py` — 코드 고정 호스트)는 무변. 가드 표의 계약(코드·reason·상한·리다이렉트 매 hop 재검증 최대 5회)은 무변 · 응답 무변 · DDL 0.

**③ iframe 화이트리스트 (프론트 계약 — 서버 무관)**

- iframe 실임베드는 **프론트 상수 도메인 화이트리스트**(YouTube 등 소수 — 목록은 상수 파일 1곳, settings 키 0·확장은 코드 수정)에 든 URL만. 그 외 전부 북마크 카드. iframe은 `sandbox` 필수·최소 허용 속성(세부는 stage-37 확정). **인쇄·프로젝션(리더) 렌더에서 iframe 금지** — 카드/링크로 강등.
- 프로젝션 강등 = **`::web` leaf directive**(확정 기록·근거는 별지 §5.4 신규 커스텀 행 비고 — 종전 "URL 링크" 잠정안의 개정). 왕복·리더 렌더 계약은 stage-37 지시서에서 상세 확정.

**말미 확인**: **DDL 0건 · Alembic 0건 · settings 키 0 · 신규 파이썬 의존 0 목표**(표준 라이브러리/기존 httpx 계열 재사용 — 구현 시 실측) · 잡 아님(동기 — 5초 상한이라 큐 불요).

### 4.31 문서 일괄 작업 — 연결·이동·해제·소프트 삭제 (S51 — FB-25. **편성 추기 2026-09-13 → 구현 실측 확정 2026-09-13(Design v1.64) — 지시서 `stage-51-explore-bulk-select.plan.md` §2·§7 정본**: 계약 그대로 구현 + 실측 확정 ⓐ(`move` 행 — 도착 제외) · 분류 존재 검사는 action별 관련 필드만(delete = 검사 0 — 규약 A 그대로) · `backend/tests/test_documents_bulk.py` 22건)

> 근거: 별지 `editor-v2.plan.md` §13 **FB-25**(탐색 그리드에서 여러 문서를 골라 한 번에 옮기고·연결하고·지우는 수단 0 · 문서 상세 "분류 이동"은 해제+연결 2동작). 단건 API 4개(§4.2 `links`·`DELETE /{id}`)는 무변 · 기존 `GET /api/documents/batch`는 **조회**(인쇄) 전용이라 이름을 `bulk`(변경 전용)로 구분한다. 다대다 원칙(§5.2 "드래그 = 연결 추가 · 이동 아님")과의 정합: `link`가 연결 추가, `move`는 **사용자가 출발 분류를 명시한 기존 연결의 재배치**(다른 분류의 연결은 그대로 · 새 연결 생성 0).

**① 엔드포인트 — 신규 1개** (`routers/documents.py` — `/{document_id}` 경로보다 앞에 등록 · `GET /batch` 전례)

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `POST /api/documents/bulk` | body `DocumentBulkRequest` → 한 트랜잭션 실행 → **200** `DocumentBulkResult`. DDL 0 · LLM 0 · `sources/` 무접촉 | S51 |

**② 본문 · 검사 순서 · 동작 계약**

| 항목 | 계약 |
|---|---|
| 본문 | `{ action: "link"\|"unlink"\|"move"\|"delete", document_ids: [int…](1~200 · 서버가 중복 제거), category_id?: int(link = 대상 · unlink/move = 출발 · delete = 무시), to_category_id?: int(move 전용), deep?: bool = false(unlink/move — 출발의 하위 트리 링크 포함 · 탐색 "하위 포함" 토글 값 그대로) }`. 상한 200 = `GET /api/documents` `size le=200`과 동일 |
| 검사 순서 | pydantic 422(값·상한·action별 필수 필드) → **404 문서**(없는 id 1건이라도 전체 거부 · `detail.missing_ids`) → 404 분류(`category_id`·`to_category_id`) → **422 의미**(`move` `from==to` · `link`/`unlink`/`move`에 비활성 문서 포함 `detail.inactive_ids` — `delete`는 비활성 허용) → 실행 → `commit` 1회(예외 = 전체 롤백 · 부분 성공 0). **409 없음** |
| `link` | `(category_id, doc)` 행 없으면 생성(`sort_order=0`·`local_note=NULL`·`linked_by='manual'` 모델 기본·`linked_rule_id=NULL`) `linked`+1 · 있으면 무접촉 `skipped`+1. 태그 규칙 스캔·`suggestions` 무접촉(단건 `add_link` 동일) · `local_note` 입력 없음 |
| `unlink` | 대상 = `category_documents` where `doc ∈ ids AND category ∈ (deep ? 출발 하위 트리 : {출발})` 행 삭제 → `unlinked` = 행 수 · 대상 0 문서 = `skipped`+1(멱등 · 200). **부수 테이블 무접촉**(`study_progress`·`resume_points`·`attempts`·`suggestions` — 단건 `remove_link` 파리티 · 분류 행 존속 = FK 무관 · 잔존 진도 행은 트리 진도에 영향 0(링크 경유 조인)·heatmap 기록 보존). 문서 행 무접촉(불변 규칙 3) |
| `move` | 대상 집합 = `unlink`와 동일 — **단, `to_category_id`는 대상에서 제외**(**실측 확정 ⓐ 2026-09-13 · Opus 검토 중요-1**: `deep=true`이고 도착이 출발 하위 트리 안이면 종전 정의로는 도착 행 자신까지 삭제돼 문서가 고아가 됐다 → 대상 집합 = 출발 하위 트리 − {도착} · 도착에만 연결된 문서 = `skipped` · 출발·도착 둘 다 연결 = 도착 유지·출발 행 삭제 `skipped` · `study_progress` 이관도 같은 집합). **문서당 1행 이관**(출발 자신 행 우선 → `(category_id, sort_order, document_id)` 첫 행) `UPDATE category_id=to` — `sort_order`·`local_note`·`linked_at`·`linked_by`·`linked_rule_id` **보존** → `moved`+1 · 나머지 대상 행 삭제. 도착에 같은 문서 행이 있으면 **도착 유지·대상 전부 삭제** `skipped`+1. 출발 링크 0 문서 = **새 연결 생성 없이** `skipped`+1. `study_progress`: `(출발 집합, doc)` 1행 → `(to, doc)` 이관 · 도착에 있으면 무접촉(삭제 0). `resume_points`·`attempts.category_id`·`suggestions` 무접촉(분류 행 존속 · 풀이 기록 맥락 = 당시 분류) |
| `delete` | `documents.is_active=0`만(단건 `DELETE /api/documents/{id}` 파리티) `deleted`+1 · 이미 비활성 `skipped`+1. 링크·태그·북마크·관계·attempts·srs 전부 무접촉 · 물리 삭제 0 |
| 응답 | **200** `{ "action", "requested": n(중복 제거 후), "linked": n, "unlinked": n, "moved": n, "deleted": n, "skipped": n }` 고정 7필드(해당 없는 카운터 0). 문서 단위 항등 `requested = (linked|moved|deleted) + skipped`(`unlink`는 `unlinked`가 링크 행 수라 예외 · `skipped` = 대상 0 문서 수). 정답·해설 0. 에러 = §3 포맷 · 코드 4종 안(`NOT_FOUND`·`VALIDATION_ERROR`) · `message` = 한국어 + 다음 행동 |
| 하지 않는 것 | 태그·타입·북마크 일괄(`action` 값 추가는 실수요 후) · 휴지통·복구(D8 이후) · `linked_by` 새 값 · `local_note` 배치 입력 · `unlink`/`move`에서 진도·이어하기·풀이 기록 정리(S50 규약을 문서 단위로 확장하지 않음) · 단건 API 4개·`GET /batch` 계약 변경 |

**말미 확인**: **DDL 0 · Alembic 0 · settings 키 0 · 신규 의존 0** · 프론트 계약 = screens §5.2 S51(탐색 다중 선택·선택 툴바) · §5.3 S51(문서 상세 [이동] = 이 API ids 1건 `move`) · 테스트 = `backend/tests/test_documents_bulk.py`(편성 필수 — 한 트랜잭션·dedup·부수 테이블 무접촉 회귀 방지) · invariant physical-delete 기준선은 링크 행 삭제분만 정당 갱신.

### 4.32 휴지통 — 소프트 삭제 복원 · 고아 이미지 2단계 정리 (S52 — D8-구현 · F61. **편성 추기 2026-09-14(Design v1.65) → 구현 실측 확정 2026-09-15(Design v1.66 — 계약 그대로 구현 · 실측 확정 ⓐ 1건 아래) — 지시서 `stage-52-trash-orphan-images.plan.md` §2·§7 정본**)

> **[S53] 추기(편성 2026-09-27 · Design v1.67 → 구현 실측 확정 2026-09-27 · Design v1.68 — 계약 그대로 구현 · 편차 = GET 404)**: 휴지통 비우기 `POST /api/trash/images/empty` 1개가 ① 표와 **⑦ 블록**으로 추가된다(별지 §10 D8 재론 = 사용자 확정 2026-09-27 · 아래 "최종 삭제 엔드포인트 없음"·⑥ "휴지통 비우기 0" 봉인 해제 · 자동·주기·용량 삭제는 여전히 0 · 정본 = `stage-53-trash-empty-entry.plan.md` §2 A·B). 실측 확정 = `tests/test_trash.py` 케이스 ⑧ 5건(20 → 25) · 편차 1 = POST 전용 경로에 GET → **404 `NOT_FOUND`**(405 아님 — `main.py` SPA catch-all이 `/api/*` 미매칭 GET을 404 JSON으로 통일하는 앱 전역 관례 · `main.py` 무접촉).

> **실측 확정 ⓐ(2026-09-15)**: `modified_at`(③ 스캔 보고서의 `orphans`·`trashed` 항목)은 파일 mtime을 **UTC 오프셋 포함 ISO 8601**(`2026-09-01T10:00:00+00:00`)로 낸다 — 문서·노트 `updated_at`(SQLite `CURRENT_TIMESTAMP` naive UTC)과 프론트 파서(`parseServerDate`)를 공유하므로 오프셋이 있어야 로컬 표시가 맞는다(검토 경미-1). 그 외 ①~⑤ 계약·에러 표 그대로(테스트 `tests/test_trash.py` 20건 고정).

> 별지 `editor-v2.plan.md` §10 D8 확정(2026-08-23 사용자 — 선택지 ⓑ 2단계 정리 · **삭제 주체 = 항상 사용자 · 앱 자동 삭제 0**)의 구현 계약. 마스터 §15 R41 ③④("복구 UI 없음")·§4.28 ⑥ "복구 엔드포인트 없음"·§4.27 말미 "고아 이미지 정리 범위 밖"의 봉인을 이 절이 해제한다. **불변 규칙 4 개정 동반**(계획서 §6.3 4 · `CLAUDE.md` — `sources/images/` 업로드·수집 이미지 = 앱 생성 파생물 · `sources/` 반입 원본은 종전대로 불변). **DDL 0**(계획서 §6.2 무변 · `deleted_at` 없음 — "삭제 시각"은 `updated_at`(소프트 삭제가 `onupdate`로 갱신 — 실측) · Alembic 0) · **신규 엔드포인트 7** · 기존 엔드포인트 무변(`DELETE` 2종 · `GET /images/` 서빙 · `POST /api/uploads` · `POST /api/documents/bulk`) · 파일 **삭제 코드 0**(이동만 · `services/trash_service.py` 1파일) · 에러 §3(코드 4종 불증 · `detail.reason`) · R16(파일명 = 서빙 정규식 fullmatch + `resolve()`·`is_relative_to` 루트 종속 검사).

**① 엔드포인트 — 신규 7개(전부 [S52] · 5개는 `routers/trash.py` `prefix=/api/trash` · 복원 2개는 각 리소스 라우터)**

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `GET /api/trash/documents?page&size` | 소프트 삭제 문서 목록 — **`is_active=0`만** · `updated_at DESC` · §3 페이지네이션(`Page[DocumentListItem]` 재사용 · 기본 50 · ≤200). `GET /api/documents`의 `include_inactive`(혼합)는 무변 | S52 |
| `POST /api/documents/{id}/restore` | 문서 복원 — `is_active=1` UPDATE + commit 1회 · `200 DocumentDetail`(기존 표현) · **이미 활성 = 200 그대로(멱등)** · 404 `NOT_FOUND`. 링크·태그·북마크·관계·`attempts`·`srs_cards`·블록 3컬럼 **전부 무접촉**(삭제가 무접촉이었으므로 그대로 되살아남 — 불변 규칙 2·3) | S52 |
| `GET /api/trash/notes?page&size` | 소프트 삭제 노트 목록 — `is_active=0`만 · `updated_at DESC` · `Page[NoteListItem]` 재사용 | S52 |
| `POST /api/notes/{id}/restore` | 노트 복원 — `is_active=1` UPDATE만 · `200 NoteOut` · 멱등 · 404. `PATCH`는 계속 `is_active`를 받지 않는다 · 복제(§4.28 ⑦)의 삭제분 404는 그대로(복원 후 복제) | S52 |
| `GET /api/trash/images?min_age_days=7` | **고아 이미지 스캔 보고서(읽기 전용 · 수동 트리거 · 페이지네이션 없음)** — 응답 ③ | S52 |
| `POST /api/trash/images/move` | 선택 파일을 `sources/images/{f}` → `sources/images/.trash/{f}`로 **이동**(삭제 아님) — 본문·가드·응답 ④ | S52 |
| `POST /api/trash/images/restore` | `.trash/{f}` → `images/{f}` 되돌리기 — ④ | S52 |
| `POST /api/trash/images/empty` | **[S53]** `.trash/` 직속 정규 이미지 파일 **전부 영구 삭제**(본문 없음 · 사용자 명시 클릭 전용 · 되돌릴 수 없음 · 자동 호출 0) — ⑦ · **구현 실측 확정 2026-09-27**(`routers/trash.py` · `db` 의존 0 · GET = 404) | S53 |

- **최종 삭제 엔드포인트 없음** — 사용자가 탐색기에서 `sources/images/.trash/` 폴더를 비운다(화면 안내 문구 + 절대 경로). 자동 비우기·용량 상한·보존 기간 트리거 0. **← S53 개정(2026-09-27 사용자 확정 · D8 재론)**: 최종 삭제 = 탐색기 **또는** ⑦ `empty`(사용자 명시 클릭 + 확인 모달 한정) · 자동 비우기·용량 상한·보존 기간 트리거는 **여전히 0**.
- **LLM 0 · settings 키 0 · DB 쓰기 = `is_active` UPDATE 2종뿐** · 스캔 결과는 저장하지 않는다.

**② 고아(orphan) 정의 — 지시서 규약 A**

| 항목 | 계약 |
|---|---|
| 대상 파일 | `sources/images/` **직속**(하위 폴더 미탐색) 중 서빙 정규식 `^[0-9a-f]{16}\.(gif|png|jpg|jpeg|webp)$` 충족 파일만. 불충족(`.tmp` 등) = 대상 밖 · `other_files` 집계만 |
| 참조원(합집합 · **`is_active` 무관 전 행**) | ⓐ `documents.content`·`choices`·`explanation`·`content_blocks`·`explanation_blocks` ⓑ `notes.content`·`content_blocks` ⓒ `import/auto/*.json`(`preview_store.AUTO_DIR` — 미승인 미리보기·보존 산출물 · 읽기만 · 파싱 실패 = 건너뜀). 추출 = 원문 문자열 정규식 `/images/([0-9a-f]{16}\.(?:gif|png|jpg|jpeg|webp))` 전역 매치 — **블록 JSON을 해석하지 않는다**(§4.28 원칙 ③ · 마크다운·JSON `"url"`·`{w=}` 접미 전부 같은 패턴) |
| 소프트 삭제분의 참조 | **살아 있는 참조**(이 절로 복원 가능) — 고아 아님 |
| 큐넷 수집 이미지 | 업로드 이미지와 **같은 규칙**(앱이 내려받아 생성한 파생물 · 파일명 규칙 동일) |
| 유예 `min_age_days` | 정수 · 기본 **7** · 0 허용 · ≤365(범위 밖 = 422). mtime이 `now − min_age_days`보다 최근이면 후보 제외(`recent_skipped`) — 편집 중 미저장·반입 진행 중(인메모리 단계) 오판 방지. UI 입력 없음(기본값 고정) |
| 반입 원본(`sources/` 밖 파일) | **스캔 대상 자체가 아니다**(불변 규칙 4 개정 범위 = `sources/images/`만) |

**③ 스캔 응답 — `200 OK`**

```json
{ "orphans":  [{ "filename": "3f2a91c7b04e5d18.png", "bytes": 12345, "modified_at": "2026-09-01T10:00:00+00:00" }],
  "trashed":  [{ "filename": "…", "bytes": 0, "modified_at": "…" }],
  "total_files": 120, "referenced": 110, "recent_skipped": 3, "other_files": 0,
  "trash_dir": "C:\\…\\sources\\images\\.trash", "min_age_days": 7 }
```

- `orphans` = ② 고아(`filename` 오름차순) · `trashed` = `.trash/` 현재 내용 · 카운터 항등 `total_files = referenced + len(orphans) + recent_skipped`(`other_files`는 별도). 문서 id·본문·"어느 문서가 쓰는지" 역참조 **0**(YAGNI). 썸네일은 프론트가 `GET /images/{filename}`(휴지통 파일은 서빙 안 됨 — 썸네일 없음).

**④ 이동·되돌리기 — 본문 · 가드 · 응답 (지시서 규약 C)**

| 항목 | 계약 |
|---|---|
| 본문 | `{ "filenames": [str, …] }` — 1 ≤ len ≤ 500 · 서버가 중복 제거 · 빈 배열/초과 = 422 `VALIDATION_ERROR` |
| 경로 가드(R16) | ⓐ 각 파일명 = 서빙 정규식 **fullmatch**(불일치 = **422 `invalid_filename`** `detail.filenames` · 전체 거부 · 부작용 0 — `../x`·`.trash/x`·`abc.png` 전부 여기서 차단) ⓑ `src`·`dst` `resolve()` 후 `is_relative_to(SOURCES_IMAGES_DIR.resolve())` 이중 검사 ⓒ 방향 고정(move = `images/{f}`→`images/.trash/{f}` · restore = 역방향) — 그 외 경로 0 |
| 참조 재검사(move만) | 요청 파일 전부에 ② 참조 집합을 **다시 계산**(유예 미적용 — 명시 선택은 mtime 무관) → 하나라도 참조 중이면 **422 `still_referenced`**(`detail.filenames`) + **이동 0**(all-or-nothing · 스캔 결과 stale 방어) |
| 이동 호출 | `shutil.move` **명시 사용**(invariant `fs-mutate` 패턴 검출 의도 — `Path.replace`로 우회 금지) · `services/trash_service.py` 안 2곳(move·restore)만 · `os.remove`·`unlink`·`rmtree` 0 · 기준선 갱신은 이 2곳만 정당(사용자 승인 후 `-UpdateBaseline`) |
| move 응답 | `200 { "moved": n, "skipped": n }` — 미존재 = `skipped`(멱등 · 404 아님) · `.trash/`에 같은 이름 존재 = 대상 유지·원본 그대로·`skipped`(덮어쓰기 0) |
| restore 응답 | `200 { "restored": n, "skipped": n }` — `images/{f}`가 이미 있으면(재업로드로 재생성) **휴지통 사본 그대로 두고 `skipped`**(삭제 0) · 미존재 = `skipped` |
| 서빙 | `.trash/` 파일은 `GET /images/{filename:path}` 정규식이 **이미 404**(`/`·`.` 선두 거부 — `main.py` 무변) · 되돌린 뒤 200 |
| 업로드 | `POST /api/uploads`는 휴지통을 보지 않는다(같은 해시가 `.trash/`에 있어도 `images/`에 새로 쓴다 — 중복 사본 허용 · 계약 무변) |
| 백업(F27) | `sources/` zip `rglob`이라 `.trash/`도 **자동 포함**(복원 시 휴지통까지 되살아남 · 코드 개정 0) |

**⑤ 에러 표 (§3 규약 — 코드 집합 4종 불증)**

| 조건 | 상태 | code | detail.reason | message 형태 |
|---|---|---|---|---|
| 복원 대상 문서·노트 없음 | 404 | `NOT_FOUND` | — | "문서를 찾을 수 없습니다" / "노트를 찾을 수 없습니다"(기존 문구) |
| `filenames` 빈 배열·500 초과 · `min_age_days` 범위 밖 | 422 | `VALIDATION_ERROR` | (pydantic) | 기존 관례 |
| 파일명 정규식 불일치 | 422 | `VALIDATION_ERROR` | `invalid_filename` | "허용되지 않는 파일명이 있습니다(…): 스캔 결과에서 고른 파일만 옮길 수 있습니다" |
| 참조 중 파일 포함(move) | 422 | `VALIDATION_ERROR` | `still_referenced` | "아직 사용 중인 이미지가 있어 옮기지 않았습니다(…): 스캔을 다시 실행하세요" |
| 파일 시스템 실패 | 500 | `INTERNAL` | — | 공통 핸들러 |

- 409 없음 · 프론트는 `code`로 분기하지 않고 서버 `message`를 그대로 렌더(§3) · 폴백 문구는 mutationFn 1곳.

**⑥ 하지 않는 것(지시서 §4 정본)**: 최종 삭제 API·휴지통 비우기(**← S53으로 해제** — ⑦ · 항목별 영구 삭제·자동 정리는 여전히 0)·자동 정리 · 문서·노트 일괄 복원(bulk `restore` action — 실수요 후 §4.31 추가) · `deleted_at` 컬럼 · 본문 `/images/` 링크 재작성 · 이미지 메타 DB·썸네일 생성 · 분류·태그·백업의 휴지통 · FB-24 ⓒ(`on_documents=delete` — §4.1 봉인 그대로) · `GET /images/` 서빙 규약 변경 · `import/auto/` 정리.

**⑦ [S53] 휴지통 비우기 — `POST /api/trash/images/empty`(편성 추기 2026-09-27 · Design v1.67 → **구현 실측 확정 2026-09-27 · Design v1.68 — 계약 그대로 구현 · 편차 = GET 404**(§3 `NOT_FOUND` · SPA catch-all 앱 전역 관례 — 405 아님) · 지시서 `stage-53-trash-empty-entry.plan.md` §2 A·B·§7 정본 · 구현 = `trash_service.empty_trash` + `routers/trash.py` + `schemas/trash.py` `TrashEmptyResult` · 테스트 ⑧ 5건)**

| 항목 | 계약 |
|---|---|
| 요청 | 본문 **없음**(선택 삭제 없음 — 전체 비우기만 · 사용자 확정 ⓐ) · 쿼리 0 · DB 무접촉(`db` 의존 0) |
| 대상 | `sources/images/.trash/` **직속** 항목 중 서빙 정규식 `^[0-9a-f]{16}\.(gif|png|jpg|jpeg|webp)$` **fullmatch** + `is_file()`(심볼릭 링크 제외)인 파일 전부 — **호출 시점 폴더 실측**(스캔 결과 stale 무관). 하위 폴더·비정규 이름(`.tmp` 등) = 무접촉·`skipped` · 폴더 자체 삭제 0(`rmdir`·`rmtree` 0) · `images/` 직속(휴지통 밖)·`sources/` 반입 원본 무접촉 |
| 경로 가드(R16) | 각 대상 `resolve()` 후 `is_relative_to(trash_dir.resolve())` 이중 검사(실패 = skipped) · 삭제 호출 = **`os.remove` 명시 1곳**(`services/trash_service.py` `empty_trash` — invariant `fs-mutate` 기준선 2 → 3 정당분 · 다른 파일 신규 검출 = 결함) |
| 참조 재검사 | **0** — 휴지통 파일은 서빙되지 않아 정의상 미참조(참조 중이면 ④ move 422로 진입 불가 · 되돌리기 후에만 재참조) |
| 실패 처리 | **best-effort** — 파일 1개 `OSError`는 그 파일만 `skipped` + 서버 warning 로그 후 계속(되돌릴 수 없는 조작이라 all-or-nothing 불성립) · 폴더 없음 = 200 `{0,0,0}`(멱등 · 폴더 생성 0) |
| 응답 | `200 { "deleted": n, "freed_bytes": n, "skipped": n }` — `deleted` = `os.remove` 성공 수 · `freed_bytes` = 삭제 직전 `st_size` 합 · `skipped` = 비정규·하위 폴더·가드 실패·OSError 합산 |
| 에러 | §3 포맷 · 코드 신설 0 · 422/409 없음(입력 0) · 치명 파일 시스템 실패만 500 `INTERNAL` 공통 핸들러 |
| 메서드 근거 | 같은 라우터의 부작용 조작(`/images/move`·`/restore`)이 POST 동사 관례 · §4.1 `DELETE /{id}`는 단건 리소스 삭제 관례라 컬렉션 부작용에 미사용 · `DELETE /api/trash/images`는 "이미지 삭제"(휴지통 밖 `images/`)로 오독 여지 → 동사 경로 `empty` |
| 화면 | screens §5.17 S53 — `[이미지]` 탭 휴지통 폴더 목록 제목 줄 `[휴지통 비우기]` · `ConfirmDialog danger` 실수치 "파일 n개 · 총 크기" + "되돌릴 수 없습니다" · 성공 후 재스캔 1회 · 자동 호출 0 |
| 하지 않는 것 | 항목별 영구 삭제 · 본문(`filenames`) 수용 · 자동·주기·용량 상한·보존 기간 삭제 · 문서·노트 물리 삭제(불변 규칙 3) · `.trash/` 폴더 삭제 · 스캔 강제 |

**S53 구현 앵커**: `backend/services/trash_service.py`(`empty_trash`) · `routers/trash.py`(`POST /images/empty`) · `schemas/trash.py`(`TrashEmptyResult`) · `tests/test_trash.py`(케이스 ⑧) · 프론트 `api/trash.ts` `useEmptyImageTrash` · `api/types.ts` · `pages/Trash.tsx` — 진입점·`?tab=`·모달 링크는 screens §5.17 S53.

**구현 앵커 (2026-09-14 — 파일 수준. 행 번호는 구현 시 실측)**

- 백엔드: `backend/routers/trash.py`(신규) · `backend/services/trash_service.py`(신규 — 참조 수집·스캔·이동·되돌리기 · 서빙 정규식 상수를 `main.py`와 **공용 1곳**으로) · `backend/schemas/trash.py`(신규) · `routers/documents.py`(`POST /{document_id}/restore`) · `routers/notes.py`(`POST /{note_id}/restore` · `_list_notes` 내부 인자) · `services/document_service.py`(`restore_document` · `list_documents` 내부 `inactive_only`) · `main.py`(라우터 등록 1줄 + 상수 import) · `tests/test_trash.py`(tmp 폴더 픽스처 — 실 `sources/` 무접촉).
- 프론트: `pages/Trash.tsx`(신규 · lazy) · `api/trash.ts`(신규) · `api/types.ts` · `api/documents.ts` `useRestoreDocument` · `editor2/api/notes.ts` `useRestoreNote` · `App.tsx` 라우트 · `pages/Settings.tsx` 데이터 그룹 카드 · 삭제 확인 문구 4곳 — 화면은 screens §5.17.

**말미 확인**: **DDL 0 · Alembic 0 · settings 키 0 · 신규 의존 0 · 파일 삭제 코드 0** · 프론트 계약 = screens §5.17(휴지통) · §5.11(설정 데이터 카드) · §5.2·§5.3·§5.16(삭제 문구) · 테스트 = `backend/tests/test_trash.py`(편성 필수 — 경로 가드·참조 재검사·복원 무접촉 회귀 방지) · invariant `fs-mutate` 기준선은 `trash_service.py` 2곳(**← S53: 3곳** — `os.remove` 1 추가)만 정당 갱신 · 불변 규칙 4 개정 = 계획서 §6.3 4 + `CLAUDE.md`(편성 시 이행 · **← S53 재개정 2026-09-27 동일 2곳**). **← S53 파일 삭제 코드 = `empty_trash` 1곳(사용자 명시 호출 전용)** — ⑦.

### 4.33 캡처 파이프라인 1단계 — 획득·원본 보관·LLM 정제 잡·리뷰·노트 삽입 (S54 — F62 · M39. **편성 추기 2026-09-27(Design v1.69) — 후보안(사용자 확정 대기 `capture.plan.md` §10 D-C1~D-C5 · 확정 전 코드 0) · 지시서 `stage-54-capture-slice-1.plan.md` §2 정본 · 캡처 전체 정본 = `capture.plan.md`**)

> **후보안 표기**: 이 절의 계약은 권고안(1단계 = 사진 `photo` · 정제 = 기존 LLM 비전 엔진 재사용 · 착지 = notes · 영속 = `capture_items` 테이블)을 전제로 쓰였다. D-C1(소스 종류)·D-C3(정제 엔진)·D-C5(착지)가 다르게 확정되면 착수 문서화 시 이 절을 개정한다(Design 판번 +1). **DDL 1**(`capture_items` — 후보 DDL = `capture.plan.md` §5 · 마스터 §6.2 등재는 확정 후 · Alembic 1건 예고 · §15 R47) · 신규 엔드포인트 **8** · 잡 kind **+1**(`capture_refine` — §4.24 `[S54]` 추기) · 신규 의존 0(권고안) · 에러 §3(코드 4종 불증 · `detail.reason`) · R16(id 기반 서빙 + 루트 종속 검사) · 별지 `editor-v2.plan.md` §5.5 수명주기 **불변 골격** 이행.

**① 엔드포인트 — 신규 8개(전부 `routers/capture.py` `prefix=/api/capture`)**

| 메서드/경로 | 설명 | 단계 |
|---|---|---|
| `POST /api/capture` | **획득** — multipart `file`(필수) + `kind`(`photo` — 1단계 허용값 · 그 외 422 `unsupported_kind`) + `captured_at?`(ISO 8601 · 클라이언트 `File.lastModified` · 없으면 서버 수신 시각 UTC). 서버 = 매직 바이트 판별(`png\|jpg\|jpeg\|gif\|webp` · 불일치 422 `unsupported_media`) · 20MB 상한(초과 422 `too_large` · `_SizeLimitedMultiPartParser` 재사용) · SHA-256 · `sources/capture/{hash12}_{safe_name}` 쓰기(있으면 건너뜀 — 원본 불변) → `capture_items` INSERT(status `stored`). `200 CaptureItem`(201 미사용 — §4.27 ② 관례) | S54 |
| `GET /api/capture?status=&page&size` | 목록 — §3 페이지네이션(`Page[CaptureItem]` · 기본 50 · ≤200) · `status` 미지정 = **`discarded` 제외** 전부 · `status=discarded`로 버린 항목 열람 · 정렬 `created_at DESC` | S54 |
| `GET /api/capture/{id}` | 상세 — `CaptureItem` + `raw_text`·`draft_md`·`error_info` · 404 | S54 |
| `GET /api/capture/{id}/original` | **원본 서빙**(리뷰 썸네일·확대) — 행의 `original_ref`를 `CAPTURE_DIR / ref`로 해석 · `resolve()` + `is_relative_to(CAPTURE_DIR.resolve())` + `is_file()` 불충족 = 404(R16 · 사용자 입력 경로 0) · `FileResponse` · `Content-Type` = 행 `mime` · 캐시 헤더 = 기본(개인용) | S54 |
| `POST /api/capture/{id}/refine` | **정제 잡 등록** — 본문 `{ engine?: string, model?: string }`(§4.23 `engine` 규칙 · §4.24 ④ `model?` 규칙 4개 그대로 — 9곳째) · 비전 불가 엔진(codex) = 422 `engine_no_vision`(문구 = `codex_adapter.py:286` 기존 문장 재사용) · status `stored\|drafted → refining` · 같은 캡처 `refining` 중 = 409 `bad_transition` · `202 { job_id }` · 잡 = 기존 큐 kind `capture_refine`(동시 1개 · TTL 1시간 · 취소 = §4.24 ②) | S54 |
| `GET /api/capture/jobs/{job_id}` | 잡 상태 — `{ status: queued\|running\|done\|error\|cancelled, progress?, error_info?, result?: { capture_id } }`(§4.11 `progress`·`error_info` 계약 그대로 · 원문·산출 본문 미노출 — 산출은 ③ 행에서) · TTL 만료 404 | S54 |
| `POST /api/capture/{id}/insert` | **노트 삽입 — 한 트랜잭션**(④) — `drafted`만(그 외 409 `bad_transition`) · `200 { capture: CaptureItem, note_id }` | S54 |
| `POST /api/capture/{id}/discard` · `POST /api/capture/{id}/restore` | `stored\|drafted → discarded` / `discarded → 직전 상태`(`draft_md` 있으면 `drafted` 아니면 `stored`) · 멱등(같은 상태 = 200 그대로) · **파일 무접촉 · 물리 삭제 0** · `inserted`는 discard 불가(409) | S54 |

- 물리 삭제 엔드포인트 없음 · `PATCH`(초안 편집) 없음(편집은 삽입 후 노트에서) · `is_active` 없음(`discarded`가 소프트 상태) · **LLM 호출은 `refine`뿐** · settings 키 0.

**② 상태 전이(`capture.plan.md` §7 ② 정본 — 그 외 전이 = 409 `CONFLICT` · `detail.reason: 'bad_transition'`)**

| 출발 → 도착 | 트리거 |
|---|---|
| `stored → refining` · `drafted → refining` | `POST /{id}/refine`(재정제는 done 시 종전 초안 덮어씀) |
| `refining → drafted` | 잡 done — `raw_text`·`draft_md`·`engine`·`model`·status **한 UPDATE** · `error_info` NULL |
| `refining → stored` | 잡 error·cancelled — `error_info` 기록(§4.11 형식) · 초안 무변(재정제 전 종전 초안은 `draft_md`에 남되 status는 `stored` — 화면은 "이전 초안" 표기) |
| `drafted → inserted` | `POST /{id}/insert` · **종착**(재삽입 0 — 노트에서 복사) |
| `stored\|drafted → discarded` / `discarded → 직전` | discard / restore |

**③ `CaptureItem` 응답 형식**

```json
{ "id": 12, "kind": "photo", "status": "drafted",
  "original_ref": "capture/3f2a91c7b04e_IMG_1234.jpg", "mime": "image/jpeg", "bytes": 2841233,
  "captured_at": "2026-09-27T05:03:11+00:00", "created_at": "...", "updated_at": "...",
  "engine": "claude-cli", "model": null,
  "raw_text": "…판독 원문(정제 전)…", "draft_md": "## 정규화\n- 제1정규형: …",
  "target_note_id": null, "error_info": null }
```

- 목록 항목은 `raw_text`·`draft_md` **생략**(`has_draft: bool`로 대체 — 페이로드 절약) · 정답·해설·문서 필드 **부재**(불변 규칙 1 — 캡처는 문서·퀴즈와 무관) · `model` = 유효 적용값(§4.23 ⑤ 산출 · null = 미전달).

**④ 삽입 계약 — `POST /api/capture/{id}/insert` (지시서 규약 H·I · `capture.plan.md` §7 ⑥)**

| 항목 | 계약 |
|---|---|
| 본문 | `{ note_id?: int, new_note?: { title: string }, content_blocks: string, content: string }` — `note_id`·`new_note` 정확히 하나(둘 다·둘 다 없음 = 422) · `content_blocks` = 앱 중립 블록 JSON 문자열(`{version, blocks}` — **클라이언트가 만든 최종 노트 전체**: 기존 노트면 기존 블록 + 초안 블록 append · 새 노트면 초안 블록만) · `content` = 같은 문서의 Markdown 프로젝션(클라이언트 변환기 산출 — 서버가 만들지 않는다 §4.28 ②③) |
| 서버 처리 | 한 트랜잭션: (a) `new_note` → `notes` INSERT(제목 · `content_blocks` · `content` · `blocks_version` = JSON `version`) / `note_id` → 활성 노트 UPDATE **전체 치환**(`PATCH /api/notes/{id}` 의미론 · 비활성·부재 = 404) (b) `capture_items` status `inserted` + `target_note_id` · 실패 시 전부 롤백 |
| 블록 검증 | **0**(§4.28 원칙 — 딥 검증·provenance 유무 검사 없음 · 서버는 블록을 해석하지 않는다) |
| provenance | 클라이언트가 초안 최상위 블록 전부에 `meta.provenance = { source:'capture', kind, capturedAt, model, sourceRef:'capture/{hash12}_{name}' }` 스탬프(필드명 정본 = `blocks.ts` · `source` 가산 — D-C8) · 사이드카ⓐ 보존 경로 무변 · 리더 표시 0(D5 착수 금지) |
| 응답 | `200 { capture, note_id }` · 후속 = 프론트 `noteKeys.all`·`captureKeys.all` invalidate |
| 자동 삽입 | **0** — 사용자 클릭 전용(별지 §5.5 불변 · F45 수신함 정신) |

**⑤ 에러 표(§3 규약 — 코드 집합 4종 불증)**

| 조건 | 상태 | code | detail.reason | message 형태 |
|---|---|---|---|---|
| 캡처·노트·잡 없음(TTL 만료 포함) | 404 | `NOT_FOUND` | — | "캡처를 찾을 수 없습니다" / "노트를 찾을 수 없습니다"(기존) / "작업을 찾을 수 없습니다"(기존) |
| `kind` 허용 외 | 422 | `VALIDATION_ERROR` | `unsupported_kind` | "이 단계에서는 사진 캡처만 지원합니다" |
| 매직 바이트 불일치 | 422 | `VALIDATION_ERROR` | `unsupported_media` | "지원하지 않는 이미지 형식입니다(png·jpg·gif·webp)" |
| 20MB 초과 | 422 | `VALIDATION_ERROR` | `too_large` | "사진이 너무 큽니다(20MB 이하만 올릴 수 있습니다)" |
| 비전 불가 엔진 | 422 | `VALIDATION_ERROR` | `engine_no_vision` | `codex_adapter.py:286` 기존 문장 |
| `engine` auto인데 `model` · 소목록 밖 `model` | 422 | `VALIDATION_ERROR` | (§4.24 ④ 그대로) | 기존 문장 |
| 전이 불가(`refining` 중 재정제 · `inserted` discard 등) | 409 | `CONFLICT` | `bad_transition` | "지금 상태({상태 한글})에서는 할 수 없는 작업입니다" |
| `note_id`·`new_note` 동시/부재 · 본문 형식 | 422 | `VALIDATION_ERROR` | (pydantic) | 기존 관례 |
| 엔진 실패 | (잡 `error`) | — | §4.11 `error_info` | 잡 상태로 표출(HTTP 오류 아님) |
| 파일 시스템 실패 | 500 | `INTERNAL` | — | 공통 핸들러 |

**⑥ 하지 않는 것(지시서 §4 정본)**: 녹음·STT · 메모 · documents 삽입 · 초안 `PATCH` · 물리 삭제·휴지통 탭 · 자동 정제·자동 삽입·일괄 정제 · `sources/images/` 사본·원본 사진 동반 삽입 · EXIF · FTS · 오프라인 큐 · HTTPS.

**구현 앵커(2026-09-27 — 파일 수준 · 행 번호는 구현 시 실측)**: 백엔드 `routers/capture.py`·`services/capture_service.py`·`schemas/capture.py`(신규) · `models.py` `CaptureItem` · `alembic/versions/<rev>_s54_capture_items.py` · `services/convert_service.py`(kind `capture_refine` · `_job_ref` · `model?` 9곳째 ← **`[S71]` 포인터 정정(2026-12-09 · 이 stage는 착수 전이라 현행 위치로 읽을 것)**: `convert_service.py`는 stage-71에서 소멸 — kind 핸들러·시작 함수 = `services/jobs/<kind>.py` 관례(파일명 = kind 문자열) + 등록 1줄 `services/jobs/__init__.py` · `_job_ref` = `job_runner.job_ref` · 엔진·모델 해석 = `services/jobs/_base.py` `_resolve_engine_and_model`) · `services/import_service.py`(`_save_source_file` 폴더 인자 공용화) · `prompts/capture_refine.md` · `main.py` 라우터 1줄 · `tests/test_capture.py`. 프론트 = screens §5.18.

**말미 확인**: **DDL 1(확정 후 §6.2 + Alembic) · 신규 엔드포인트 8 · 잡 kind +1 · 신규 의존 0(권고안) · 파일 조작 = 쓰기 1곳(move/remove 0) · 응답 정답·해설 0 · 자동 삽입 0.**

### 4.34 반입 건(import runs) — 영속·타임라인·레거시 이관 (S56 — F63 · M40. **편성 추기 2026-11-08 · Design v1.72 → 구현 실측 확정 2026-11-08 · Design v1.73**(계약 그대로 구현 + 실측 확정 ⓐ~ⓛ = 절 말미 `[S56 구현 실측 확정]` 단락 · Alembic `d4e7a2b91c56` · 구현 커밋 `96f64a4` + 검토 반영 `2c1bd0f`) · 사용자 확정 대기 0(위임 확정 D-I1~D-I8 · 이견 시 변경) · 지시서 `stage-56-import-runs.plan.md` §2 정본 · 완료 경위 §7)

> 원칙: **잡 큐(§4.10·§4.11·§4.24 — 인메모리 · TTL 1h · 동시 1개)·미리보기(§4.3 — TTL 1h + `import/auto/` 50건 R18)·분할(§4.25 — TTL 1h + 20건)은 무변** — 이 절은 그 위에 "반입 1건"의 **영속 실체(run)** 를 얹는다. run은 포인터(`job_id`·`preview_id`·`split_id`·`answer_key_id`)와 요약(`summary`)만 들고 **preview 본문은 테이블화하지 않는다**(R18 입장 유지 — 번복 아님). 응답은 id·수치·서버 완성 문구만(정답·해설·LLM 산출 원문 0 — 불변 규칙 1) · 에러·페이지네이션 §3 · 문구는 서버 값 그대로 렌더(§4.10 `notes` 관례) · 출처 = 별지 §13 FB-28 2단계 + FB-31 · 리스크 R48.

**① 저장(마스터 §6.2 정본 — DDL 2 · Alembic 1 `…_s56_import_runs.py` · R48)**: `import_runs`(`kind`·`label`·`source_name`·`source_url`·`category_path`·`status`·`job_id`·`preview_id`·`split_id`·`answer_key_id`·`error_kind`·`error_message`·`summary_json`·`is_active`·`created_at`·`updated_at`·`committed_at`) + `import_run_events`(`run_id`·`at`·`type`·`message`·`detail_json`). `kind` = `convert_file | convert_url | fetch | json_upload | answer_key` · `status` = `queued | converting | splitting | review_ready | committing | committed | failed | cancelled | expired` · [목록에서 지우기] = `is_active=0`(상태 무변 · 소프트 — 불변 규칙 3). **분할은 같은 run의 단계**(조각 preview id는 `summary.previews[]` 누적 · 자식 run 0) · **답지는 별도 run**(원 반입 run과 링크 0). `summary_json`은 서버가 쓰고 서버가 읽는 JSON(§4.28 "블록 JSON 서버 불해석"과 무관 — 그 원칙은 클라이언트 소유 블록 스키마 이중화 금지가 취지).

**② 기존 시작 API 응답 `run_id` 순수 가산(신규 "시작 API" 0)**

| 시작 엔드포인트 | run `kind` | 초기 `status` | 비고 |
|---|---|---|---|
| `POST /api/convert`(§4.10 — 파일 / URL) | `convert_file` / `convert_url` | `queued` | 잡 레코드 `_run_id` · `label` = 기존 잡 `_label` 재사용 |
| `POST /api/fetch/import`(§4.13) | `fetch` | `queued` | `source_name` = 회차 라벨 |
| `POST /api/import/split?run_id=`(§4.25) | 연결 또는 신설(소스 종류) | `splitting` | `run_id`가 있으면 그 run에 연결(**`failed`+`error_kind='too_large'`만 허용** · 그 외 409 `bad_transition`) · `enqueue`의 조각 convert 잡 전부 `_run_id` |
| `POST /api/import/preview`(§4.3 — 사용자 변환 JSON) | `json_upload` | `review_ready` | `preview_id` 즉시 · 보존본 없음(§4.3 S13 규칙 그대로) |
| `POST /api/import/answer-key`(§4.20 — 표기 정정 2026-11-08: 라우터 prefix `/api/import`) | `answer_key` | `queued` | `answer_key_id` · `category_path` = 범위 분류 |

`GET /api/llm/jobs` 항목 `run_id?`(§4.24 `[S56]`). `import/commit` · `preview/merge` · preview 복구 · `answer-key/{id}/apply` · 잡 종료·취소는 **서버 내부 훅**이 run을 전이시킨다(요청 계약 무변). preview_id → run 역조회 = `import_runs.preview_id` 일치 ∪ 분할 run의 `summary.previews[]` 포함(역조회 실패 = 레거시 preview — 훅 조용히 생략).

**③ 상태 전이 표(이벤트 `type` · 훅은 전부 best-effort + 경고 로그 · 잡 결과 무영향 · **커밋·답지 적용만 같은 트랜잭션**)**

| 지점 | 이벤트(`detail` 요지) | 전이 |
|---|---|---|
| 시작 API ② | `created` | → 초기 상태 |
| 워커 dequeue | `job_started {job_id}` | `queued → converting`(분할 조각 잡 = 이벤트만) |
| convert·fetch 잡 done | `preview_ready {preview_id, chunk_index?}` | `converting → review_ready` · 분할 run `splitting → review_ready`(첫 조각부터 · `summary.previews[]` 누적 — 카드 "조각 k/N") |
| answer_key 잡 done | `preview_ready` | `converting → review_ready`(매칭 결과 검토) |
| split_analyze 잡 done | `split_analyzed {chunks}` | 무변(`splitting`) |
| 잡 error | `job_failed {error_kind, message}` | `→ failed`(`error_kind` = `error_info.kind` 예 `too_large` · `error_message` = `error_info.message` — 엔진 원문 0) |
| 취소 확정(§4.24 ②) | `job_cancelled` | `→ cancelled` |
| `split/{id}/enqueue` | `split_enqueued {chunks, job_ids}` | `splitting` 유지 |
| `preview/merge` | `preview_merged {preview_ids, merged_preview_id}` | `run.preview_id = merged` · `review_ready` 유지 |
| `GET preview/{id}` 캐시 미스 복구 | `preview_recovered` | 무변 |
| **`import/commit`** | `committed {preview_id, created, merged, skipped, errored, document_ids, category_ids}` | **커밋 트랜잭션 안**(같은 세션 · 기존 commit 1회 · 실패 시 run 미갱신 — 불변 규칙 2 관례) · `review_ready → committed` + `committed_at` + `summary.commits[]`·`document_ids` 합집합 · 분할 run = 조각 커밋마다 이벤트 · **전 조각(또는 병합 preview) 커밋 완료 시 `committed`** |
| `answer-key/{id}/apply` | `answer_key_applied {applied, document_ids}` | `review_ready → committed`(같은 트랜잭션) |
| 서버 기동(`main.py` lifespan) | `expired {reason:'server_restart'}` | `queued\|converting\|splitting\|committing → expired`(**잡 재발견 0** · 이미 산출된 조각 preview·생성 문서 바로가기는 카드에 유지 — R48) |
| `runs/{id}/dismiss` | `dismissed` | 상태 무변 · `is_active=0` |
| `runs/adopt` | `adopted {legacy_id}` | 신설 `review_ready` |

**④ 신규 엔드포인트 4(`routers/import_runs.py` · `prefix=/api/import/runs` · `main.py` include 1줄 · LLM 0)**

| 메서드/경로 | 설명 |
|---|---|
| `GET /api/import/runs?status=&page=&size=` | 활성(`is_active=1`) run 목록 · `updated_at DESC` · §3 페이지네이션(`{items, total, page, size}` · 기본 50) · `status?` 필터 · 항목 = run 컬럼 + `summary`(구조화) + `last_event{type, message, at}` · **라이브 잡 진행은 싣지 않음**(클라이언트가 `job_id`로 `GET /api/llm/jobs` 전역 쿼리와 조인 — 쿼리 키 공유 · 중복 폴링 0) · **← S57(편성 2026-11-09 → 구현 실측 확정 2026-11-09 · Design v1.75)**: 항목에 `preview_available?`(불리언 또는 null) 순수 가산 — 아래 `[S57]` 단락 |
| `GET /api/import/runs/{id}` | `{run, events[], documents[{id, doc_no, title, is_active}], failure_cases[{case_id, kind, count, last_seen_at}], preview_available}` · `documents` = `summary.document_ids` 조회(비활성 포함 — "휴지통" 배지용) · `failure_cases` = §4.22 사례 중 `run_id == id` ∪ (`kind=='user_report'` ∧ `document.id ∈ summary.document_ids`)(FB-31 연결) · `preview_available` = 캐시 또는 `import/auto/` 보존본 **존재 검사만**(복구 호출 0) · 비활성 run도 조회 가능 |
| `POST /api/import/runs/{id}/dismiss` | 소프트 제거 `is_active=0` + 이벤트 `dismissed` · 진행 중(`queued\|converting\|splitting\|committing`) = **409 `CONFLICT` `bad_transition`** · 없음·이미 비활성 = 404 · 응답 `{id, is_active:false}` · 복원 API 0(R41 ④ 관례 — 실수요 시) · **← 구현 실측 확정 ⓑ(2026-11-08 · 검토 중요 ①)**: 409 조건은 **"진행 중 ∧ 활성 잡(`queued\|running`) 존재"로 축소** — 잡이 없는 진행 중 run(분할 `splitting` · 답지 직후 · 훅 실패 잔존)은 dismiss 200(이벤트 `detail.reason='no_active_job'` · 카드 고착 탈출 경로) |
| `POST /api/import/runs/adopt` | **레거시 localStorage 큐 1회 이관** — body `{entries:[StoredQueueEntry…]}`(프론트 타입 그대로 · 느슨 검증 · 미지 필드 무시) · **`previewId` 있고 `committed` 아닌 항목만** `review_ready` run 생성(kind 매핑 `file→convert_file` · `url→convert_url` · `fetch→fetch` · `split→convert_file`(조각 개별 · 병합 복원 0) · `label` 서버 완성 "『{fileName}』 변환(이관)" 류 · `category_path` 승계 · 이벤트 `adopted`) · 같은 `preview_id` run 존재 = skip(멱등) · 나머지(진행 중·실패·커밋 완료)는 버림 · 응답 `{created, skipped}` · **1회성 — 다음 핵심 stage 편성 시 퇴역 후보를 `backlog.md`에 등재(지시서 §6 7 의무)** |

목록 항목 예(`GET /api/import/runs` `items[]`):
```json
{
  "id": 12, "kind": "convert_file", "label": "『2023_2회_기출.pdf』 변환",
  "source_name": "2023_2회_기출.pdf", "source_url": null, "category_path": "정보처리기사/2023/2회",
  "status": "review_ready", "job_id": "job_ab12", "preview_id": "pv_9f3c", "split_id": null, "answer_key_id": null,
  "error_kind": null, "error_message": null,
  "summary": { "previews": [{ "preview_id": "pv_9f3c" }], "commits": [], "document_ids": [], "category_ids": [] },
  "is_active": true, "created_at": "2026-11-08T10:12:00", "updated_at": "2026-11-08T10:15:31", "committed_at": null,
  "last_event": { "type": "preview_ready", "message": "변환이 끝났습니다 — 미리보기에서 검토하세요", "at": "2026-11-08T10:15:31" }
}
```

**[S57] 목록 항목 `preview_available?` 순수 가산(편성 2026-11-09 · Design v1.74 → 구현 실측 확정 2026-11-09 · Design v1.75 — 계약 그대로 구현 · 편차 0 · API 실측 = 변환 JSON 업로드 직후 목록 `true` → 커밋 후 `null`(`committed`) · 서버 재시작(캐시 소실 · json_upload 보존본 없음) 뒤 `review_ready` 항목 `false` + 상세 최상위·`run` 항목도 `false` · `tests/test_import_runs.py` 21건 · FB-32 · 지시서 `stage-57-import-minor-bundle.plan.md` §2 A·B 정본)**: `GET /api/import/runs` `items[]` 각 항목(= 상세의 `run` 항목과 같은 형식)에 **`"preview_available": true | false | null`** 1필드. 값 = **`status == 'review_ready'`이고 `kind != 'answer_key'`인 run만** 상세와 같은 식으로 계산(`run.preview_id`가 있으면 그 preview · 없으면 `summary.previews[]` 중 미커밋 조각 any — 캐시 또는 `import/auto/` 보존본 **존재 검사만 · 복구 호출 0 유지** · 커밋 완료 preview = false) · **그 외 상태·답지 run = `null`**(해당 없음 — 답지 [검토]는 미리보기가 아니라 답지 화면 열기). 상세 `GET /{id}`의 최상위 `preview_available`은 그대로(기존 소비자 무변) + `run` 항목에도 같은 값. 비용 = 목록 1쪽(기본 50) 중 검토 대기 run만 · 미스일 때만 `import/auto/` glob 1회(보존 상한 50 — R18 무변) · 캐시 계층 신설 0. 프론트(§5.9 S56 B `← S57`)는 **`false`일 때만** [검토]·[합쳐서 검토]를 비활성(구 서버·`null` = 종전처럼 활성 → 상세 값이 오면 상세 우선). **DDL 0 · 신규 엔드포인트 0 · 응답에 정답·해설 0(불리언).** 구현 앵커: `services/import_run_service.py` `run_to_dict`·`list_runs`·`get_detail`(`_preview_available` 추출) · `_list_checks_preview`(목록 계산 조건 헬퍼 — 구현 실측) · `schemas/import_runs.py` `ImportRunItem`.

**⑤ 에러 표(§3 규약 — 코드 집합 불증)**

| 조건 | 상태 | code | detail.reason |
|---|---|---|---|
| run 없음 · 비활성 run dismiss | 404 | `NOT_FOUND` | — |
| 진행 중 run dismiss(**← 실측 확정 ⓑ: 활성 잡 `queued\|running`이 있을 때만** · 잡 없는 진행 중 run = 200 `no_active_job`) · `split?run_id=` 연결 불가 상태 | 409 | `CONFLICT` | `bad_transition` |
| `status` 필터 값 외 · `adopt` body 형식 | 422 | `VALIDATION_ERROR` | (pydantic) |
| 훅 DB 쓰기 실패 | (HTTP 오류 아님) | — | 경고 로그 · 잡·커밋 결과 무영향(커밋 훅만 같은 트랜잭션이라 커밋과 함께 실패) |

**⑥ 하지 않는 것(지시서 §4 정본)**: 서버 재시도 API([다시 시도] = 새 run) · run 복원 · 자동 삭제·보존 기간 · preview 본문 테이블화 · 잡 재큐잉·재발견 · 답지↔원 run 링크 · 분류 제안(§4.9) 연결 · 실시간 푸시(폴링만) · 제안함 탭 이동.

**[S56 구현 실측 확정 2026-11-08]**(계약 ①~⑥ 그대로 구현 · 아래는 구현이 설계와 다르게 확정한 것 — 정본 = `stage-56-import-runs.plan.md` §7 · Alembic `d4e7a2b91c56`(down `9b1e0f7c4a2d` · 빈 DB 왕복 성공 · 테이블 2 + 인덱스 3) · `tests/test_import_runs.py` 19건 · Opus 검토 조건부 통과 → 중요 3·경미 4 전건 반영): ⓐ **`summary` 키 3 추가** `chunks_total`·`chunks_failed`·`fetch_request{adapter, cert_ref, exam_ref, source_url, exam_key}`(DDL 무변 · 마스터 §6.2 `summary_json` 주석 갱신 · 비분할 run도 `previews[].committed_at` 기록) ⓑ **dismiss 409 조건 축소** = "진행 중 ∧ 활성 잡(`queued|running`) 존재"(④·⑤ 표 정정 · `no_active_job` 200 — 잡 없는 진행 중 run 고착 탈출) ⓒ `FetchImportWizard` 내부 diff 0 미준수 — `convertJob.ts` 퇴역(지시서 F-6 의무)과 충돌해 localStorage 슬롯 제거 + `onRunStarted` 콜백(불가피한 예외 1) ⓓ 사이트 반입 시작 → 패널 접힘으로 위저드 unmount → 완료 합류는 run 카드 [검토]로만(위저드 내 자동 합류 없음) ⓔ 답지 run [검토] = `?mode=answer_key` 위저드 열기(key_id 이어열기 없음 · 라벨 "답지 화면 열기") ⓕ `preview_available`에 **커밋 여부 반영**(커밋된 preview = false) · 상세 `GET /{id}` 조회 시점만 계산(목록 항목 미포함 — 별지 §13 FB-32 후보) ⓖ [다시 시도] = URL run `source_url` · 사이트 run `summary.fetch_request` 재제출(새 run) · 파일·JSON·답지 = [새 반입] 안내 · 엔진·모델 선택은 보존 안 됨(auto) ⓗ 분할 run 조각 실패·취소 시 run 전체 `failed` 아님 — 이벤트 + `chunks_failed` 누적 · 미리보기 0이고 전 조각 종료 시만 `failed`(③ 표 `job_failed` 행의 분할 run 예외) ⓘ `start_convert_job(split_chunk_index=)` 인자 추가 ⓙ 실패 사례(§4.22) `run_id`는 최신 값만(dedupe 갱신 시 덮어씀) ⓚ 답지 시작 경로 표기 `/api/import/answer-key`(② 표 정정 완료) ⓛ 미리보기 `notes`는 [검토] 시 `GET /api/convert/{job_id}` best-effort(잡 TTL 지나면 생략) · ③ 표 `job_started` 전이는 `kind=='answer_key'`도 `queued → converting`(검토 편차 ⑤ 한정 수용) · 시작 API는 **run 선생성 후 잡 등록**(`start_with_run` · 잡 등록 동기 오류 시 run `failed`+`is_active=0`) · 검토 미확인 의심 = 워커 훅 별도 세션 ↔ 긴 커밋 겹침 시 SQLite busy 5초 → 훅 쓰기 실패 가능(마스터 R48 ① 감시 · 재현 0). **API 실측(격리 워크트리 · 빈 DB · 임시 포트 · 종료)**: json_upload → `review_ready` → 커밋 `committed` + 이벤트 `created→committed` · 비지원 포맷 `failed/unsupported_format` · 260,000자 txt `failed/too_large` → `split?run_id=` 200 `splitting` · committed run `split?run_id=` 409 · adopt `{created:1, skipped:2}` → 재호출 `{0, 3}` 멱등 · dismiss 200 → 재dismiss 404 · `?status=bogus` 422 · 재시작 → `expired` · jobs 항목 `run_id`.

**구현 앵커(2026-11-08 — 파일 수준 · 행 번호는 구현 시 실측 → 구현 완료: `services/import_run_service.py`·`routers/import_runs.py`·`schemas/import_runs.py` 신설 · Alembic `alembic/versions/d4e7a2b91c56_s56_import_runs.py` · 프론트 `api/importRuns.ts`·`hooks/useImportRuns.ts`·`utils/legacyQueueAdopt.ts`·`pages/import/` 7파일)**: `models.py` `ImportRun`·`ImportRunEvent` · `alembic/versions/<rev>_s56_import_runs.py` · `services/import_run_service.py`(신규) · `routers/import_runs.py`·`schemas/import_runs.py`(신규) · `routers/convert.py`·`fetch.py`·`split.py`·`imports.py`(run 생성 · 응답 `run_id`) · `services/convert_service.py`(`start_*_job` `run_id` 인자 · `_process_job`·`cancel_job` 훅 · `_job_list_item` `run_id`) · `services/split_service.py`(`enqueue_split`) · `services/import_service.py`(`merge_previews`·복구·`commit_import` 훅) · `services/answer_key_service.py`(`apply_answer_key`) · `services/improve_service.py`(`collect_job_failure(run_id=)`) · `main.py`(lifespan 정리 훅 + 라우터 1줄) · `tests/test_import_runs.py`. 프론트 = screens §5.9 `[S56]`.

**말미 확인**: **DDL 2(§6.2 등재 · Alembic 1) · 신규 엔드포인트 4 · 기존 응답 순수 가산 6(시작 API 5 + 잡 항목) · 잡 kind 0 · 신규 의존 0 · 파일 조작 0 · 응답 정답·해설 0 · 자동 커밋 0(R7).**

### 4.35 추가 해설 — 온디맨드 생성·즉시 저장·영속 표시 (S59 — FB-41 · F64 · M41. **편성 추기 2026-12-04 · Design v1.77 → 구현 실측 확정 2026-12-04 · Design v1.78**(계약 그대로 구현 + 실측 확정 편차 = 절 말미 `[S59 구현 실측 확정]` 단락 · Alembic `e8b3c5d1f402`) · 사용자 확정 대기 0(위임 확정 규약 A~M · 이견 시 변경) · 지시서 `stage-59-extra-explanation.plan.md` §2 정본 · 완료 경위 §7)

> **[S59]** 근거: 별지 `editor-v2.plan.md` §13 FB-41(사용자 요구 2026-12-04) · 마스터 §5 F64 · §6.2 `documents.explanation_extra`(DDL 1 · Alembic 1 · R50). 구현 중 이 계약과 어긋나는 필요(추가 DDL·새 유출면)가 발견되면 임의 확정 없이 중단 후 보고.
> 원칙 재확인: **채점은 서버에서만(불변 규칙 1)** — 추가 해설은 **해설과 같은 경계**다(해설이 이미 실리는 응답에만 가산 · 채점 전 응답·임베드·잡 목록에는 스키마 부재) · **원 해설·정답 무접촉**(`answer`·`explanation`·블록 3컬럼을 쓰지 않는다 — §4.20 apply 2경로·R7 게이트 무변) · **승인 단계 없는 즉시 저장은 이 컬럼에 한한 예외**(§4.20 원칙 "미리보기 승인 없는 자동 병합 금지"는 정답·해설 병합 대상 — 예외 사유·대응 = 마스터 §15 R50 · 승인 없는 잡 내 저장 전례 = §4.21 결정 ⑤) · 실행 전 사용량 안내(F35) · 오류 원문 노출 금지(§4.11 `error_info`) · 에러 규약 §3.

**① 신규 엔드포인트 3개**

| 메서드/경로 | 설명 |
|---|---|
| `POST /api/documents/{id}/explanation-extra` | body `{engine?: 'auto'\|엔진id, model?: string, overwrite?: boolean}` → `202 {job_id}` — 잡 큐 재사용(kind **`explain_extra`** · 동시 1개 · §4.11 progress 계약 그대로 · `model?` = §4.24 ⓒ 규칙 (a)~(d)). **대상** = `explanation`이 비어 있지 않은 문서(타입 무관). **잡 완료 시 워커가 `documents.explanation_extra`에 저장한다(apply 엔드포인트 없음)** |
| `GET /api/documents/{id}/explanation-extra/{job_id}` | `{job_id, status: 'running'\|'done'\|'error'\|'cancelled', explanation_extra?: string(done일 때 저장된 전체 문자열 — 마커 포함), error, error_info, progress}` — 관리 경로 응답(§4.20 초안 응답 전례 · 채점 전 우회는 진입점 배치로 차단 — ④) |
| `DELETE /api/documents/{id}/explanation-extra` | 추가 해설 비우기(컬럼 NULL) → `204` · **멱등**(없어도 204) · 원 해설·정답 무접촉 · 진행 중 잡 무접촉 |

**② 기존 응답 순수 가산 5곳 — `explanation_extra: string | null`**(해설이 이미 실리는 곳만)

| 응답 | 조건 |
|---|---|
| `DocumentDetail`(§4.2 — 상세를 반환하는 전 엔드포인트 · `GET /batch` 포함) | 항상(값 또는 null) |
| `POST /api/attempts` 결과(§4.5) | 제출 이후 응답 — `explanation`과 나란히 |
| `POST /api/exam/submit` `results[]`(§4.14) | 제출 이후 |
| 응용 모의고사 제출 `results[]`(§4.21) | 제출 이후 |
| `GET /api/srs/today` 항목(§4.7) | **`explanation`과 같은 조건 — flashcard 타입만**(문제 타입 null) |

**가산하지 않는다(스키마 부재 유지 · 테스트 단언)**: `POST /api/quiz/session` 문항 · 모의고사 세션 문항 · `POST /api/documents/resolve-embeds`(§4.19 — R20) · 검색·목록·`study-track`·오답노트 목록 · `GET /api/llm/jobs` 항목(§4.24 — 산출 원문 0) · **요청 스키마 `DocumentCreate`·`DocumentUpdate`**(PATCH로 쓸 수 없다 — 쓰기 = 잡 저장 · DELETE뿐).

**③ 잡·저장 규약**

- **엔진 호출 = explain 잡과 같은 함수**(`_run_text_prompt` — `_do_explain_job`의 호출 루프를 추출해 공유 · 신규 LLM 호출 경로 0 · V3-03 전 과도 형태). 프롬프트 = 코드 내 조립: 입력 `title`·`content`·`choices`·`answer`·**원 해설**(서두 `> [AI 생성 해설` 마커 줄 제거) · 원본 파일 대조 지시 없음 · **이어지는 서술형**(과외 선생님이 말로 풀어 주듯 · 소제목·굵은 라벨·목록·메모식 나열 금지 · 2~4문단을 접속 표현으로 연결 · "~합니다" 체) — 흐름 = 단계마다 왜 그렇게 해도 되는가 → 쓰인 공식·개념이 왜 성립하는가 → 언제·어떻게 꺼내 쓰는가 → 맺는 한마디(2026-12-04 사용자 피드백으로 종전 "굵은 라벨 4부" 폐기) · 600~1,200자(암기형 400~800자) · 원 해설 반복 금지 · **창작 금지(R7·R21)** · "기존 해설 확인 필요" 1줄 규칙 · 이미지·임베드·링크 삽입 금지 · 출력 = 순수 JSON `{"explanation_extra": "…"}`(위반 = `invalid_output`). **문구 정본 = 지시서 §2 E**.
- **저장 값** = 마커 1줄 + 빈 줄 + 산출. 마커(서버 부착 · 고정 접두 **`[AI 추가 해설]`**): `> [AI 추가 해설] 2026-12-04 · Claude CLI — 원 해설을 풀어 쓴 LLM 생성 설명입니다(검토 없이 저장됨). 틀린 내용이 보이면 [다시 생성]하거나 [삭제]하세요.`(날짜·실제 실행 엔진 label = 서버). 메타 컬럼 0 · 블록 미동반(`demote_blocks` 무관 — §4.29 ④ 대상 아님).
- **덮어쓰기**: 이미 있으면 `overwrite:true`일 때만 교체(생성 중에는 기존 값 유지 · 완료 시 교체). 저장 시점 재검사 — 값이 생겼는데 `overwrite=false`였으면 저장하지 않고 잡 `error`.
- **취소**: 저장 직전 취소 플래그 재확인(취소 확정 = 저장 0). 저장 커밋 뒤 취소가 확정되는 수 ms 창은 수용(추가 해설은 남고 잡은 `cancelled` — [삭제]로 제거 가능).
- **연쇄**: F30 재생성 [교체](§4.10 `apply_regenerate_job`) = 같은 트랜잭션에서 `explanation_extra` NULL · 수동 PATCH·답지 반입·AI 풀이 적용 = 무접촉 · 고아 이미지 참조원(§4.32)에 `explanation_extra` 컬럼 추가(R43 — documents 5 → 6컬럼) · 백업·소프트 삭제·복원 = 컬럼이라 자동 · **FTS·인쇄·편집·임베드·반입 = 미포함**.
- 잡 목록(§4.24): kind `explain_extra` · `ref = {document_id}` · `label` = "『DOC-0001 제목』 추가 해설"(서버 완성) · 프론트 `jobRoutes.ts` → `/docs/{document_id}`.

**④ 진입점(구현·검토 확인 항목)**: [추가 해설] 버튼은 **해설이 화면에 드러난 뒤에만** 렌더한다(채점 결과 · 뒤집은 뒷면 · 문서 상세 [정답·해설 보기] 펼침 · 모의고사 결과 행 펼침) — 문제 풀이 중·시험 응시 중 화면에 진입점 0(§4.20 "진입점" 규정 상속). 화면 계약 = screens §5.3 `[S59]`.

**⑤ 에러 표(§3 규약 — 코드 집합 불증)**

| 조건 | 상태 | code | detail.reason |
|---|---|---|---|
| 문서 없음 · 잡 없음/만료/kind·문서 불일치 | 404 | `NOT_FOUND` | — |
| 원 해설이 비어 있음 | 422 | `VALIDATION_ERROR` | `explanation_required` |
| 이미 추가 해설 있음 + `overwrite` 미지정 | 409 | `CONFLICT` | `extra_exists` |
| 같은 문서의 `explain_extra` 잡이 대기·실행 중 | 409 | `CONFLICT` | `job_active`(+`detail.job_id` — 프론트가 그 잡을 이어받는다) |
| `engine`·`model` 규칙 위반 | 422 | `VALIDATION_ERROR` | (§4.23·§4.24 ④ 그대로) |

**⑥ 하지 않는 것(지시서 §4 정본)**: 초안·apply 단계 · 자동/일괄 생성 · 다회·이력 · 사용자 질문 입력·깊이 선택 · 개념 본문 대상 · FTS·인쇄·편집·임베드 · 길이 서버 검증 · estimate API · FB-35 ⓑ 자동 등급.

**[S59 구현 실측 확정 2026-12-04]**(계약 ①~⑥ 그대로 구현 · 아래는 구현이 확정·정정한 것 — 정본 = `stage-59-extra-explanation.plan.md` §7 · `tests/test_explanation_extra.py` · Opus 검토 조건부 통과 → 경미 4 전건 반영): ⓐ **Alembic `e8b3c5d1f402`**(down `d4e7a2b91c56` · 빈 DB 왕복 성공) — **downgrade = 네이티브 `op.drop_column`**(`batch_alter_table` 재생성은 documents FTS 트리거 3개 `documents_fts_ad/ai/au`를 지운다 — 실측 · SQLite 3.49.1 · 기존 마이그레이션 2건의 같은 결함 = 별지 §13 FB-42) ⓑ **동시 시작 경합 해소** — ⑤ 표 `job_active` 검사와 잡 등록을 한 락 구간에서 수행(같은 문서 동시 POST 2건 중 1건만 202) ⓒ **개념 문서 진입점 0** — ① "대상 = 타입 무관"은 서버 계약으로 유지하되, 문서 상세의 [정답·해설 보기] 구역은 문제·플래시카드 타입에만 열려 개념 문서의 해설은 표시되는 화면이 없다 → ④ 규칙상 버튼도 없다(표시 표면 신설은 범위 밖) ⓓ 프론트: 완료·삭제 후 무효화 키 = `documentKeys.detail(id)` · 409 `extra_exists`·잡 error·만료 404 시 문서 상세 재조회로 표시값 동기화 + `error_info.action` 분기 · 잡 추적 보조 = 세션 메모리 Map(localStorage 0 — 복원 훅은 running·queued만 재탐색) ⓔ 잡 kind는 `schemas/llm.py`에서 plain `str`이라 스키마 무변 ⓕ ③의 프롬프트 규격은 **이어지는 서술형**으로 개정(2026-12-04 사용자 피드백 — 문구 정본 = 지시서 §2 E). **API 스모크 ⓐ~ⓔ = 서버 미기동 TestClient로 통과**(202 → `running` → 재POST 409 `job_active` → 취소 · 422 `explanation_required` · 값 심은 뒤 상세·`attempts` 결과에 값 / `quiz/session`·`resolve-embeds`에 부재 · 409 `extra_exists` · DELETE 204 멱등 · `srs/today` flashcard만).

**구현 앵커(2026-12-04 편성 실측 — 행 번호는 구현 시 재확인 → 구현 완료: Alembic `alembic/versions/e8b3c5d1f402…` · 프론트 `api/explanationExtra.ts`·`components/ExplanationBlock.tsx`·`components/ExplanationExtraPanel.tsx`)**: `models.py` `Document :55·69` · `alembic/versions/<rev>_s59_explanation_extra.py`(down = head `d4e7a2b91c56`) · `services/convert_service.py`(`_process_job :1346~` · `_job_ref :1665~` · `_do_explain_job :3228~` · `start_explain_job :3267~` · `apply_regenerate_job :2871~`) · `schemas/explain.py` · `routers/documents.py :223~262` · 직렬화 5곳 `document_service.py:527`·`attempt_service.py:174`·`exam_service.py:225`·`applied_exam_service.py:704`·`srs_service.py:180` · `trash_service.py:65~80` · `tests/test_explanation_extra.py`(신규).

**말미 확인**: **DDL 1(§6.2 등재 · Alembic 1 · R50) · 신규 엔드포인트 3 · 기존 응답 순수 가산 5 · 잡 kind +1(`explain_extra`) · 신규 의존 0 · 파일 조작 0 · 채점 전 응답에 정답·해설·추가 해설 0 · 정답·원 해설 자동 변경 0(R7).**

### 4.36 문서 제목 규칙·시험 식별·반입 중복 3단계 판정 (S63 — FB-47 · F66 · M43. 편성 2026-12-06 · Design v1.85 → **구현 실측 확정(2026-12-06) · Design v1.86**(구현·검토 완료 · Alembic `f3a7c9e2b815` · 편차 = 각 항의 "실측 확정" 문단 · 경위 정본 = 지시서 §7 · **브라우저 실측 통과**(Playwright · 사본 DB 임시 서버 — 발견 1건 수정·재실측 · stage-63 §7.6)) · 사용자 확정 대기 0(제목 3형식·기출 제목 주제 없음 = 사용자 확정 · 착수 전 결정 ⓐ~ⓘ = 권고안 확정 · 이견 시 변경) · 지시서 `stage-63-title-rule-import-dedupe.plan.md` §2 정본)

> **[S63]** 근거: 별지 `editor-v2.plan.md` §13 FB-47(사용자 요구 + 반입 시뮬레이션 실측 2026-12-06) · 마스터 §5 F66 · §6.2 `documents.exam_ref`(DDL 1 · Alembic 1 · R51). 구현 중 이 계약과 어긋나는 필요(추가 DDL·새 `status` 값·본문 변경)가 발견되면 임의 확정 없이 중단 후 보고.
> 원칙: **제목은 중복 판정에 쓰지 않는다** · **기출 제목에 주제·단서 0**(풀이 화면이 제목을 그대로 보여 준다 — 불변 규칙 1의 취지) · **중복이어도 삭제·자동 병합 0**(불변 규칙 3 — 기본 결정만 건너뛰기) · **종목·회차·과목의 실제 값은 코드에 두지 않는다**(설정 키 — 사용자 입력·확인분만) · 식별·주제는 LLM이 **원본에 있는 것만**(R7) · 에러 규약 §3.

**① 저장** — `documents.exam_ref TEXT NULL`(+ 비유일 인덱스 `ix_documents_exam_ref`). 형식 `{종목}|{연도}-{회차}|{필기|실기}|{번호}`(예 `품질경영기사|2022-2|필기|88`) · `past_question`만 · 전 칸이 있어야 저장(반쪽 식별 0) · NULL = 없음. 쓰기 = 반입 커밋 [새로 추가] · [병합](대상이 NULL일 때만) · 일괄 정리 적용 **3곳뿐** — `PATCH /api/documents/{id}` 요청에는 필드 없음. 읽기 = `DocumentDetail.exam_ref`(순수 가산)뿐 — 목록·검색·`quiz/session`·`resolve-embeds`에는 스키마 부재. FTS 미색인 · 블록 무관.

**② 제목 형식(서버 조립 1곳 — `services/doc_identity.py` 순수 모듈)**

| 종류 | 판별 | 형식 | 재료 |
|---|---|---|---|
| 기출 | `past_question` + `exam_ref` 확정 | `2022-2회 필기 88번 [품질경영]`(과목 표에 없으면 `[…]` 생략) | `exam_ref` + 과목 표(⑤) — **LLM 0 · 주제·종목 미포함** |
| 모의고사(AI 응용 생성 · §4.21) | 응용 생성 문항 | `[품질경영] 관리도 해석`(과목을 못 정하면 주제만) | LLM 출력 `topic` + 근거 문서의 과목 |
| 확인 문제 | 반입 `question` + `topic`·`ask` | `정규화: 제3정규형의 조건` | 반입 항목 `topic`·`ask` |
| 그 밖(개념·플래시카드·재료 부족) | — | 들어온 제목 그대로(+ 경고) | — |

`topic`·`ask`는 각 30자 이하로 서버가 다듬는다(개행·끝 구두점 제거 · 내용 검증 0). 제목은 유일 값이 아니다.

**③ 반입 JSON 선택 필드 3(§8.2 `format_version` 1 유지 — 기존 파일 전부 통과)** — `exam: {cert?, year?, round?, date?, kind?, number?}`(기출) · `topic` · `ask`(확인 문제). 형식 위반은 **그 칸만 버리고 항목 경고**(오류 아님 — §4.17 ⑤ 부분 반입). 식별 해석 순서 = 항목 `exam` → 제목·`source_detail` 패턴 추정(`exam_inferred`) → 미리보기 시험 정보(④) → 날짜는 회차 표 조회(⑤) → 전부 차면 확정, 아니면 `exam_ref: null` + 경고 `exam_unidentified`.

> **③ 실측 확정(2026-12-06)**: 제목·`source_detail` 추정(`infer_exam`) — "YYYY년 N회 N번" 패턴에도 선택 필기/실기 그룹을 둔다 · 패턴이 구분을 못 잡으면 문자열에 `필기`/`실기` 중 **하나만** 있을 때 그것을 채택 · 날짜형(`YYYY-MM-DD … N번`)은 연도를 날짜에서 얻는다(회차는 ⑤ 표 조회).

**④ 엔드포인트(신규 3)**

| 메서드/경로 | 설명 |
|---|---|
| `POST /api/import/preview/{preview_id}/exam-context` | 요청 `{cert?, year?, round?, kind?, remember_round?: true}` — 칸이 빈 기출 항목에만 적용(번호는 채우지 않음) → 식별·제목·중복을 **다시 계산한 `PreviewResponse`**(같은 `preview_id` · `index` 불변 · 원문 대조 경고는 유지). 항목 날짜가 하나로 모이고 `remember_round`면 회차 표에 저장. 404 미리보기 없음(복구 1회 시도 뒤) · 409 커밋 완료분 · 422 형식 |
| `POST /api/documents/title-cleanup/preview` | 요청 `{groups?: [{key, cert?, year?, round?, kind?}], subjects?, exclude_ids?}` — 대상 = 활성 `past_question` 중 `exam_ref IS NULL`. **변경 0.** 응답 `{groups[], subject_proposal, items[{id, doc_no, old_title, new_title, exam_ref, group, reason}], conflicts[{exam_ref, document_ids}], summary{target, ready, unresolved, conflict}}` · `reason` ∈ `ok`·`no_number`·`needs_input`·`unchanged`·`excluded` |
| `POST /api/documents/title-cleanup/apply` | 같은 요청 + `expected_ready` — 서버 재계산 결과가 다르면 **409 `stale_preview`** · 같으면 한 트랜잭션으로 `ok`·`unchanged` 항목의 `exam_ref`·`title`만 갱신 + 회차·과목 표를 설정에 병합 → `{updated, unchanged, skipped, changes[{id, doc_no, old_title, new_title, exam_ref}]}`. 본문·보기·정답·해설·태그·분류·블록 무접촉 · LLM 0 |

두 `title-cleanup` 라우트는 `/{document_id}` 계열 앞에 선언(§4.31 `/bulk` 전례).

> **④ 실측 확정(2026-12-06) — `exam-context`**: 요청에 `cert`가 없으면 응답 `exam_context.cert`에 **제안값을 싣되 `needs`에는 `cert`를 그대로 둔다**(제안과 적용을 구분 — 화면은 종목 칸을 제안으로 미리 채우고 [적용]해야 반영) · `dates`와 회차 기억은 **항목 자체로 회차가 정해지지 않은** 기출의 날짜만 대상 · 기억할 종목 = 요청 종목 → 없으면 항목들의 단일 종목 · 연도 = 요청 → 없으면 날짜의 연도 · 422 = `cert` 1~40자 · `year` 1990~2099 · `round` ≥ 1 · 종목 정규화 실패 · 응답 `run_id`는 null.
>
> **④ 실측 확정(2026-12-06) — `title-cleanup`**: 묶음 빈 칸 채움 순서 = 제목·`source_detail` 추정 → 요청 `groups` → 설정 표(**요청이 추정값을 덮지 않는다**) · **종목은 요청에서만**(제안 `cert_suggestion` 자동 채택 0) · `groups[].kind` ∈ `필기`·`실기`(그 밖 422) · `subject_proposal`의 키 = 요청 종목 → `cert_suggestion` → `""` · 과목 우선순위 = 요청 `subjects`(구분 키가 있으면 **빈 목록도 권위** — "과목 없음") → 설정 표 → 제안 · 제안값으로 조립만 한 과목은 저장하지 않는다(요청 `subjects`만 저장 — 화면이 제안을 표 행으로 보내므로 실사용에서는 저장된다) · `conflicts`에는 이미 같은 `exam_ref`를 가진 활성 문서도 포함 · `summary.ready` = `ok` + `unchanged` · `unresolved` = `needs_input` + `no_number` · `target`은 제외분 포함 · apply `skipped` = 대상 − ready · 과목 구간 스키마 필드 = `from_`(alias `from` — JSON 키는 `from`). **한계**: 제목 추정이 틀린 문서는 `exclude_ids`로 빼는 것 외에 정정 수단이 없다(잔여 = 별지 §13 FB-47).

**⑤ 설정 키 `exam.profiles`(§4.10 — 기본 `{}` · DDL 0)** — `{종목: {rounds: {"YYYY-MM-DD": "YYYY-N"}, subjects: {"필기"|"실기": [{from, to, name}]}}}`. 검증 422: 형식 · 구간 `1 ≤ from ≤ to` · 같은 구분 안 겹침 금지 · `name` 1~20자. 쓰기 = ④ 첫째(회차 1건)·셋째(회차 + 과목) + 기존 `PUT /api/settings`.

> **⑤ 실측 확정(2026-12-06)**: 서버 내부 병합 `merge_exam_profiles` — `rounds`는 날짜 키 단위 덮어쓰기 · `subjects`는 구분(`필기`/`실기`) 단위 **배열 통째 교체**(구간 단위 병합 아님). 검증기는 객체가 아닌 값(null 포함) · 모르는 키 · 구간 키가 정확히 `{from, to, name}`이 아닌 것도 422.

**⑥ 중복 판정 3단계(미리보기 — 비교 대상 = 활성 문서 · 제목 미사용)**

정규화 = NFKC → casefold → 마크다운 이미지 → `[img]` → 공백 제거. 지문(指紋) = SHA-256(정규화 지문 + 보기) — 이미지 토큰을 뺀 길이 15자 미만이면 판정 불가. 유사도 = 글자 5-gram 자카드.

| 단계 | 조건 | `status` | 가산 필드 |
|---|---|---|---|
| 1 식별 일치 | 같은 `exam_ref`의 활성 문서 | `duplicate_suspect` | `dup_stage: 1` · `duplicate_of` · (자카드 < 0.1 그리고 지문 불일치면 경고 `exam_ref_mismatch`) |
| 2 지문 일치 | 지문(指紋) 일치 — 양쪽 식별이 서로 다른 경우 제외 · 판정 불가면 종전 제목+본문 해시로 폴백 | `duplicate_suspect` | `dup_stage: 2` · `duplicate_of` |
| 재출제 | 양쪽 식별 확정·서로 다름 · 지문 일치 또는 자카드 ≥ 0.6 | `ok` | `dup_candidates[].kind: "reissue"`(`exact`) |
| 3 유사 | 문제 타입 · 자카드 ≥ 0.6 | `ok` | `dup_stage: 3` · `dup_candidates[].kind: "similar"` — **표시만** |

`status` 값·`duplicate_of`·`merge_into`·기본 결정 규칙(§4.3)은 **무변**. 같은 미리보기 안 항목끼리는 판정하지 않는다. 복구 미리보기는 복구 시점 DB 기준 재판정(§4.3 그대로).

> **⑥ 실측 확정(2026-12-06)**: 지문(指紋) 15자 기준 = **지문 + 보기 합산 길이**(`[img]` 토큰 제외) · 재출제·3단계는 **1·2단계에 걸리지 않은 항목만** 판정하고, 유사(`similar`) 후보는 재출제 후보가 없을 때만 싣는다 · `dup_candidates` = 점수 내림차순(동점은 id 오름차순) 최대 3건 — `duplicate_of` 문서는 항상 포함 · 2단계 폴백(종전 제목+본문 해시) 일치 = `exact: true, score: 1.0` · 폴백 해시에 쓰는 제목 = 결정(조립) 제목. **계측**: 사본 DB(활성 약 233건) 100항목 미리보기 0.03초 · 합성 2,000건 상대 0.259초(역색인 — 5-gram을 공유하는 문서에만 자카드). **알려진 오탐 가능성(표본 미확인 · R51)**: 이미지를 고정 토큰 `[img]`로 바꾸므로, 일반 지문 + 이미지뿐인 보기를 가진 서로 다른 문항이 2단계로 잡힐 수 있다.

**⑦ 기존 계약 순수 가산(전부 기본값 있음)**

| 스키마 | 가산 |
|---|---|
| `PreviewItem` | `exam_ref: str\|null` · `exam_inferred: bool = false` · `title_original: str\|null`(조립으로 제목이 바뀐 경우 원 제목) · `dup_stage: 1\|2\|3\|null` · `dup_candidates: [{id, doc_no, title, exam_ref, kind: "duplicate"\|"reissue"\|"similar", exact: bool, score: float}]`(최대 3) |
| `PreviewItem.warnings` 값 | `exam_unidentified` · `exam_malformed` · `exam_ref_mismatch` · `title_rule_miss` · `title_is_content` — **5종 전부 표시만**(프론트 기본 반입 제외 대상 아님 — §4.17 ⑤의 제외 2종 무변) |
| `PreviewSummary` | `similar: 0` · `reissue: 0` · `exam_unidentified: 0` |
| `PreviewResponse` | `exam_context: {cert, year, round, kind, needs[], dates[], remembered} \| null`(기출 항목이 없으면 null) |
| `ImportDecision` | `approve_reissue: int[] = []`([새로 추가]일 때만 — `document_relations(from = 새 문서, to = 기존 문서, 'reissue_of', created_by 'import')` · 커밋과 같은 트랜잭션) |
| `CommitResult` | `reissue_linked: 0` |
| `DocumentDetail` | `exam_ref: str\|null` |
| `DocumentRelationOut.relation` 값 | `reissue_of`(수동 생성 불가 — `RELATION_TYPES` 무변 · `derived_from` 전례 · 삭제는 기존 경로) |

커밋: [새로 추가] = 조립 제목 + `exam_ref` 저장(**`override.title`이 있으면 그 제목이 이긴다** — 식별은 제목과 독립) · [병합] = 대상 `exam_ref`가 NULL이면 채움(대상 제목·본문 불변).

> **⑦ 실측 확정(2026-12-06)**: 재계산 경고 4종(`exam_unidentified`·`exam_ref_mismatch`·`title_rule_miss`·`title_is_content`)은 사이드카·`warnings_override` **승계 대상이 아니다**(매번 다시 계산 — `exam_malformed`만 승계) · [병합]의 `exam_ref` 채움은 대상이 `past_question`일 때만 · 재출제 관계 생성은 **양방향** 기존 관계를 확인(어느 방향이든 이미 있으면 무시) · `approve_reissue`의 id는 후보 목록과 대조하지 않는다(없는 문서만 조용히 무시 — `_create_relation` 전례) · 복구·병합 미리보기의 시험 정보 소실 한계 = §4.3 `[S63]` 포인터.

**⑧ 다른 경로** — 재생성 [교체](§4.20·F30 `apply_regenerate_job`)는 **문제 타입의 제목을 바꾸지 않는다** · AI 응용 생성(§4.21)은 출력 `topic` 1키 가산(누락 = 종전 "지문 첫 줄 40자" 폴백 · 문항 폐기 0) · 변환 프롬프트 `prompts/convert.md` §2 개정(`title` = 회차·번호만 · `exam`·`topic`·`ask` 행).

> **⑧ 실측 확정(2026-12-06)**: `convert.md` 예시는 past_question **1곳**만 정정(+ `exam` 객체) — `topic`·`ask`를 보여 주는 question 예시는 없다 · 자가 점검 **8-1** 추가 · 응용 생성의 `topic` 지시 위치 = `convert_service._build_applied_exam_prompt`(+ `_normalize_applied_exam_items` 통과 — `[S71]` 포인터 정정 2026-12-09: 현행 위치 = `services/jobs/applied_exam.py`) · 재생성 초안 화면은 문제 타입에서 제목 비교 칸을 숨기고 "제목은 바뀌지 않습니다." 1줄(screens §5.9 `[S63]`).
>
> **이름 충돌 주의(실측 확정)**: fetch 계열의 `exam_ref`(`fetchers/base.py` · `fetch_service.py` · `import_run_service.py`의 `fetch_request.exam_ref` — 사이트 게시물 키 `artlSeq`)는 이 절의 `documents.exam_ref`(시험 식별)와 **다른 값**이다. 개명·주석은 별지 §13 FB-49(미편성).

**⑨ 하지 않는 것(지시서 §4 정본)**: FB-48 본문 재서술 · 기존 AI 생성 문항 주제 재부여(LLM 잡) · 실기 기준 조정 · 식별 정정 UI·PATCH · 개념·플래시카드 제목 규칙 · 미리보기 내부 항목 간 중복 · 기존 DB 중복 자동 병합·삭제 · 새 `status` 값 · `format_version` 2 · 제목 이력·되돌리기 엔드포인트.

**구현 앵커(2026-12-06 편성 실측 — 행 번호는 구현 시 재확인)**: `models.py` `Document :79`(`source_detail`) · `DocumentRelation :279~294`(CHECK 없음) · Alembic head `e8b3c5d1f402` · `services/import_service.py`(`_normalize_hash :98` · `_validate_item :350~477` · `_existing_hash_map :483` · `create_preview :537~`(판정 `:659·689`) · `_create_document :971` · `_merge_document :1002` · `commit_import :1100~`) · `schemas/import_schema.py :58~164` · `services/applied_exam_service.py`(`validate_items` 통과 dict `:395~407` · `_derive_title :425` · `_save_generated :477~`) · `services/convert_service.py :2904` · `services/settings_service.py :14·275` · `prompts/convert.md :52·191·199` · 프론트 `pages/import/PreviewStep.tsx :82·143·383` · `importShared.ts:68` · `ImportPage.tsx:412`.

**구현 실측(2026-12-06 — 신설 파일)**: `alembic/versions/f3a7c9e2b815_s63_exam_ref.py`(down_revision `e8b3c5d1f402` · 빈 DB 왕복 성공 · 각 단계 FTS 트리거 3개 존재) · `services/doc_identity.py` · `services/title_cleanup_service.py` · `schemas/title_cleanup.py` · 프론트 `components/settings/TitleCleanupSection.tsx` · `utils/examRef.ts` · 테스트 `test_doc_identity.py`·`test_import_dedupe.py`·`test_title_cleanup.py`. 위 "구현 앵커"의 행 번호는 편성 시점 값(구현 뒤 밀렸다).

**말미 확인**: **DDL 1(컬럼 1 + 인덱스 1 · §6.2 등재 · Alembic 1 · R51) · 신규 엔드포인트 3 · 기존 스키마 순수 가산 7 · 반입 JSON 선택 필드 3 · settings 키 1 · 관계 값 1(DDL 0) · 잡 kind 0 · LLM 호출 경로 0 · 신규 의존 0 · 파일 조작 0 · 문서 본문 변경 0 · 물리 삭제 0.**

### 4.37 잡 영속화 — `jobs` 테이블·기동 복구·2레인·보존 (S70 — V3-06 · M44 · 게이트 G1. **편성 2026-12-08 · Design v1.89 → 구현 실측 확정 2026-12-08 · Design v1.90**(계약 수 무변 · 편차·세부는 절 끝 "구현 실측" 문단) · 사용자 확정 U1(`interrupted` 화면 표현)·U2(재시작 뒤 자동 실행) = **권고안 확정**(회신 없음 — 지시서 머리말 "회신이 없으면 권고안으로 구현") · 그 밖 = 위임 확정(이견 시 변경) · 지시서 `stage-70-v3-job-persistence.plan.md` §2 규약·§7 실측 정본 · 리스크 R52)

> 원칙: **잡 실행·진행 계약(§4.10·§4.11)과 kind별 시작·상태·적용 엔드포인트의 요청·응답 모양은 무변** — 이 절은 §4.24의 조회·제어 계층 아래에 "잡 메타의 영속"을 깐다. 응답은 종전대로 **메모리 레코드에서 파생**하고(폴링의 DB **조회** 0 — ← 구현 실측 2026-12-08 문언 정정: "폴링 DB 0"은 조회에 대한 것이다 · 보존 정리(⑥)의 DELETE가 목록 폴링에 편승해 24시간에 1회 이하 실행된다), DB는 재시작을 넘기는 근거로만 쓴다. `payload_json`·`result_json`(프롬프트·LLM 산출 포함 가능)은 **어떤 응답에도 그대로 싣지 않는다**(불변 규칙 1 · §4.24 "목록 항목에 산출 원문 0"). 신규 엔드포인트 0 · 에러 규약 §3.

**① 저장 — `[S70]`**: 테이블 `jobs`(DDL 정본 = 마스터 §6.2 · Alembic 1). 쓰기 4시점 — 등록(`queued` + payload · 큐 투입 전) · 시작(`queued → running` · **핸들러 호출 전 커밋 확인**) · 종료(`done|error|cancelled` + result/error) · 지우기(행 삭제). 전부 조건부 UPDATE(종료된 행은 되돌리지 않는다) · 잡 락 밖 · 단문 트랜잭션. 진행 정보(`progress`)·ETA 표본·일시정지 플래그는 영속하지 않는다.

**② 상태 — `[S70]`**: DB 상태 6종 `queued|running|done|error|cancelled|interrupted`. **`interrupted` = 서버 재시작(또는 백업 복원)으로 중단된 잡**(종료 상태 · 재실행 없음). 응답 노출:

| 응답 | 표현 | 계약 영향 |
|---|---|---|
| `GET /api/llm/jobs` 항목 | `status: 'interrupted'` + `error_info` 채움 + 정렬 = 종료 묶음(최신순) | **값 1종 가산**(목록 전용 — `queued`와 같은 성격) |
| 같은 항목 | `lane: 'bulk' \| 'interactive'` | **필드 1개 가산** |
| kind별 상태 조회(§4.10 등 전 kind) | `status: 'error'` + `error_info.kind: 'interrupted'` | `status` 값 집합 무변 · **§4.11 `error_info.kind` 값 1종 가산**(`message`·`action` = 서버 완성 문장 — "서버가 다시 시작되어 작업이 중단됐습니다." / "같은 화면에서 다시 시작하세요." · U1 = 권고안 확정 2026-12-08 · 가산 지점 = `schemas/convert.py` `ErrorKind`) |
| 취소 · 지우기 | `interrupted` = 종료 상태 → 취소 409(기존 문구) · 지우기 가능 | 무변 |

세션 의존 kind(`answer_key`·`applied_exam`·`improve_proposal`·`improve_regression`)의 재시작 뒤 항목은 `ref`의 id 값이 `null`이다(가리킬 세션이 없다 — 이동 링크 미노출).

**③ 기동 복구 — `[S70]`**(lifespan 1회 · best-effort): `running` 행 → **전부 `interrupted`**(어떤 kind도 재실행하지 않는다 — LLM 중복 호출 방지) · `queued` 행 → **재투입**(같은 `job_id` · 레인별 등록순) 또는 `interrupted`:

| kind | `queued` 재투입 |
|---|---|
| `convert`(파일 — 임시 원본 파일이 있을 때만) · `convert`(URL) · `fetch` · `split_analyze` · `regenerate` · `explain` · `explain_extra` | 가능 |
| `answer_key` · `applied_exam` · `improve_proposal` · `improve_regression` | 불가(인메모리 세션 소실 → `interrupted`) |

불변식 = **DB에 `queued`로 남은 잡은 LLM 호출이 시작된 적이 없다**(①의 "시작" 커밋 확인). 등록 7일이 지난 `queued` 행은 재투입하지 않는다. 종료 행 중 종료 1시간 안인 것은 목록에 다시 오른다(재생성·풀이 초안의 [적용]이 재시작을 넘긴다). `jobs` 테이블이 없는 DB(마이그레이션 전)에서는 영속을 끄고 종전 동작으로 폴백한다.

**④ 반입 건(§4.34 ③ 기동 정리)과의 연결 — `[S70]`**: "진행 상태 run 전부 `expired`"(R48 ②)를 **"살아 있는(`queued`) 잡이 없는 진행 상태 run만 `expired`"**로 바꾼다 — 재투입된 잡의 run은 닫히지 않는다. 분할 run의 중단된 조각 = 조각 실패 누적 + 타임라인 `job_failed`(`detail.error_kind:'interrupted'`). run 상태값·이벤트 type 추가 0 · `import_run_events` DDL 무변. 중단은 실패 사례 수집(§4.22 ①) 대상이 아니다.

**⑤ 2레인 — `[S70]`**: bulk(`convert`·`fetch`·`split_analyze`·`improve_regression`) / interactive(`regenerate`·`explain`·`explain_extra`·`answer_key`·`applied_exam`·`improve_proposal`). 레인당 동시 1(전체 최대 2). 목록 정렬 = 실행 중(최대 2 · 시작순) → 대기(전 레인 통산 등록순) → 종료(최신순). 일시정지 = 두 레인 공통 · ETA = kind별 그대로.

**⑥ 보존 — `[S70]`**: 목록 노출 창 = 종전 1시간(§4.24 ①). DB 행 = 종료 후 **7일** 뒤 삭제(기동 시 + 24시간에 1회 이하) · [목록에서 지우기] = 즉시 삭제. **자동 삭제 대상은 `jobs` 행뿐** — 문서·반입 건·`sources/`·미리보기 보존분 무접촉(불변 규칙 3·4 무관).

**⑦ 백업·복원(§4.10 백업) — `[S70]`**: 백업은 `jobs`를 **포함**한다(`VACUUM INTO` — 코드 0). 복원 직후 복원본의 `queued`·`running` 행은 **전부 `interrupted`**(재투입 0) · 진행 상태 run은 `expired` · 복원 응답 계약 무변.

**⑧ 임시 파일 — `[S70]`**: 기동 시 `convert_tmp/` 직속의 미참조 파일(재투입 잡의 원본이 아닌 것)을 지운다 — 삭제 지점은 기존 1곳(`services/jobs/_base.py` `_cleanup_job_tmp` — `[S71]` 포인터 정정 2026-12-09: 종전 표기 `convert_service.…` · 삭제 지점 수 1 그대로) · `sources/` 무접촉(불변 규칙 4).

구현 앵커(편성 시점): `services/job_runner.py`(`submit`·`worker_loop`·`process_job`·`cancel`·`dismiss`·`list_overview`·`register_handler`) · `services/job_store.py`·`services/job_recovery.py`(신설) · `services/convert_service.py`(핸들러 등록 메타·레코드 재구성) · `services/import_run_service.py`(`_on_job_event`·정리) · `services/backup_service.py`(`restore_backup` 끝) · `main.py` lifespan · `schemas/llm.py` `JobListItem`.

**구현 실측(2026-12-08 · Design v1.90 — PR A~F 머지 · 검토(Opus) 조건부 통과: 치명 0 · 중요 1 · 경미 4 → 같은 날 수정 PR · 테스트 수·게이트 = 지시서 §7 게이트 표 참조)**: ①~⑧ 계약 그대로 구현 · **응답 계약 편차 0**(가산 3 그대로) · Alembic 리비전 `b7d2e4f6a931`(`b7d2e4f6a931_s70_jobs.py` · down = `f3a7c9e2b815` · head 단일 · 빈 DB 왕복 성공 · `create_table`/`drop_table`뿐). 구현 방식 편차·세부(계약 무변):
- **ⓘ `lane` 파생 위치(②·⑤)**: 서비스 목록 dict(`job_runner`의 목록 파생)에는 `lane`이 없다 — 응답 스키마 `JobListItem`(`schemas/llm.py` `model_validator`)이 `job_runner.kind_lane(kind)`로 파생한다. HTTP 응답에는 항상 존재(계약 무변). 사유 = 기존 특성 테스트의 서비스 dict 키 정확 일치 단언 유지. 한계 = 파생이 `services.jobs` 패키지 import 시점에 채워지는 등록 표에 의존(`[S71]` 포인터 정정 2026-12-09: 종전 표기 `convert_service` · 스키마만 단독 import하면 전부 `bulk` — 현재 그런 사용처 0).
- **ⓙ 레인 분배 지점(⑤)**: `job_runner.submit`·`requeue_existing` 2곳뿐 — 워커는 자기 큐(`QUEUE` = bulk · `IQUEUE` = interactive)에 든 잡을 kind와 무관하게 처리한다(`convert_service._QUEUE` 재수출 = bulk 큐와 같은 객체 ← `[S71]` 정정 2026-12-09: 재수출 제거 — bulk 큐 = `job_runner.QUEUE`뿐). 실행 중 표지 = 레인별 `CURRENT_JOB_ID`·`ICURRENT_JOB_ID`(판정 = `running_ids()` 합집합) · 일시정지 이벤트 1개 공유 · 워커 사망 감지 = 레인별.
- **ⓚ `error_info.kind` 가산 지점(②)**: `schemas/convert.py` `ErrorKind` Literal에 `"interrupted"`(어휘 9 → 10) — `JobListItem.error_info`가 이 Literal을 쓴다.
- **ⓛ 보존 정리의 편승(⑥)**: 기동 1회(`job_recovery.recover_on_startup` 끝 — `after_restore`에는 없음) + 프로세스 수명 중에는 **목록 폴링(`list_overview` → `purge_expired` → `_maybe_purge_store`)에 실려** 24시간에 1회 이하 DB DELETE(잡 락 밖 · 저장소 미주입 = 무동작). 삭제 대상 = 종료 4종 중 `finished_at < now − 7일`뿐 — 미종료 행은 연령 무관 보존. 원칙의 "폴링 DB 0"은 조회에 대한 것(머리 원칙 문언 정정).
- **ⓜ 재시작 뒤 목록에 다시 오르는 종료 행의 범위(③)**: "종료 1시간 안" 중에서도 **세션 의존 4 kind의 `done` 행**과 **결과 원문이 영속되지 않은(`result_json` NULL — 상한 초과·직렬화 실패) `done` 행**은 올리지 않는다(결과를 받아 갈 곳이 없다 — 올리면 [적용]·[이동]이 막다른 길).
- **ⓝ 세션 의존 kind "불가"의 정확한 근거(③ 표)**: 재투입하면 핸들러는 실행되지만(핸들러는 세션 저장소를 읽지 않는다) 결과를 받아 갈 세션이 없어 조회가 404 — LLM 비용만 쓴다(지시서 §7.1 ⑥ · 결론 무변). `split_analyze` 재투입 = 상태 JSON(`import/split/{id}.json`)·원본에서 복구하고, 없으면 잡 `error`(안전한 실패).
- **ⓞ 시작 기록 엄격화(①·③ 불변식)**: `job_runner._record_started` — 예외 시 1회 재시도, 다시 실패하면 `_abort_unstarted`(핸들러 미호출 · 잡 `error`). 등록·종료·지우기 기록 실패 = 경고 로그.
- **ⓟ 복원(⑦)**: `job_recovery.after_restore`(`backup_service.restore_backup` 끝 1곳) — 규약에 없던 방어 1: 복원본에 `jobs` 표가 없으면 저장소 주입을 해제한다(종전 동작 폴백).
- **ⓠ 검토 반영(2026-12-08 수정 PR — 정본 = 지시서 §7)**: **중요 1** 백업 복원 시점에 레인 큐에 남은 옛 `job_id` 때문에 복원본에서 `interrupted`로 닫힌 잡이 실행될 수 있었다 → `worker_loop`의 건너뛰기 조건을 종료 상태 전체로 넓히고 `after_restore`가 레인 큐를 비운다 · **경미 1** 등록 INSERT 전에 도착한 취소가 DB 행을 `queued`로 남겨 다음 기동에 재투입될 수 있었다 → `submit`이 INSERT 뒤 메모리 상태를 다시 확인해 종료 기록을 재시도한다.
- **남기는 한계(코드로 막지 않음 — 마스터 §15 R52 `← 실측`)**: 대기 잡 취소의 종료 기록 자체가 DB 경합으로 실패하면 행이 `queued`로 남아 다음 기동(7일 안)에 실행될 수 있다(취소한 잡의 실행 — 중복 실행은 아님 · 불변식 "DB `queued` = LLM 호출 시작된 적 없음"은 유지) · 서버 사망 뒤 CLI 하위 프로세스 잔존 여부 미실측 · 같은 DB를 보는 두 번째 프로세스.
- **G1 판정**: 자동 검증 통과(프로세스 내 재시작 픽스처 + lifespan 2회 기동) · 실제 서버 재시작 1회 = 사용자 확인 대기(발행 게이트).

구현 앵커(실측): `services/job_store.py`(`JobStore.record_submitted|record_started|record_finished|record_dismissed|mark_interrupted|mark_unfinished_interrupted|purge_retention|list_rows` · 상수 `RUNTIME_KEYS`·`DISPLAY_KEYS`·`RESULT_MAX_BYTES`·`RETENTION`) · `services/job_recovery.py`(`install`·`recover_on_startup`·`after_restore`·`interrupted_error_info`·`REQUEUE_MAX_AGE`) · `services/job_runner.py`(`configure(store=)`·`register_handler(…, lane=, requeue=)`·`kind_lane`·`kind_requeueable`·`QUEUE`/`IQUEUE`·`_record_started`·`_abort_unstarted`·`restore_record`·`requeue_existing`·`emit_interrupted`·`reset_registry`·`running_ids`·`_maybe_purge_store`) · `services/convert_service.py`(`rebuild_job_record`·`sweep_convert_tmp`·등록 메타 10줄 ← **`[S71]` 포인터 정정(2026-12-09 — stage-71 V3-07 · 계약 무변 · `convert_service.py` 소멸)**: `rebuild_job_record`·`sweep_convert_tmp`·`_cleanup_job_tmp`·`_classify_job_failure`·`_new_job_base`·`_resolve_engine_and_model` = `services/jobs/_base.py` · 등록 메타 10줄 + `job_runner.configure(cleanup=…, classify_failure=…)` = `services/jobs/__init__.py` · kind별 `_do_*`/`start_*`/`get_*`/`apply_*` = `services/jobs/<kind>.py` 10파일 · 프롬프트 조립 공용 = `services/jobs/_prompting.py` · 디스패치·폴백·엔진 실패 처리(`_dispatch_engine_call`·`_run_llm_with_fallback`·`_handle_engine_failure`) = `services/llm_runner.py` · 판별 = `services/format_detect.py` · URL 다운로드 가드 = `services/fetch_source.py` · 출력 파싱·오류 문구 = `services/llm_output.py` · 경로 상수 = `services/storage_paths.py` · 분류 경로 정규화 = `services/category_path.py` · 잡 목록·취소·`job_ref`·`job_label`·`set_job_run_label` = `services/job_runner.py`. 이 문서의 과거 stage 구현 앵커에 남은 `convert_service` 표기는 그 시점 값이다 — 위 대응으로 읽는다) · `services/import_run_service.py`(`hook_job_interrupted`·`expire_runs_without_live_jobs`) · `services/backup_service.py`(`restore_backup` 끝) · `main.py`(lifespan `_recover_jobs` → `_maybe_auto_backup`) · `models.Job` · `schemas/llm.py` `JobListItem`·`JobListStatus` · `schemas/convert.py` `ErrorKind` · 테스트 5파일(`test_job_persistence_characterization`·`test_job_store`·`test_job_recovery`·`test_job_lanes`·`test_job_retention`).

**말미 확인**: **DDL 1(테이블 1 · 인덱스 0 · §6.2 등재 · Alembic 1 · R52) · 신규 엔드포인트 0 · 기존 응답 순수 가산 3(목록 `status` 값 1 · 목록 `lane` 필드 1 · `error_info.kind` 값 1) · 잡 kind 0 · settings 키 0 · 신규 의존 0 · 파일 삭제 = `convert_tmp/` 직속 한정(기존 삭제 지점 재사용) · 자동 삭제 = `jobs` 행 한정 · 응답에 프롬프트·산출 원문 0.**


