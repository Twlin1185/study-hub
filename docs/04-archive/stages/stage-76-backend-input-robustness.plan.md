# Stage 76 — 백엔드 입력 견고성: 검색 토큰 상한 · 본문 해석 실패 `bad_body` 나머지 입구 · 삭제 문서 진도 404 · 잡 러너 잠금 · 세션 팩토리 호출 시점 조회 (v2.0.x · 사소)

> 상태: **완료(2026-12-12 · 검토 통과 · **v2.09.5 발행 2026-12-12**(구현 PR #201 머지 · release PR · tag `v2.09.5`))** — 구현 커밋 `9bf2d8b`·`a89acf0` · Opus 검토 **통과**(치명 0 · 중요 0 · 경미 2 → 반영) · 전체 테스트 1723 → **1737 passed** · invariant PASS · DoD 8/8(CI PR #201 통과) · 경위 = §7. (편성 시점 머리말 ↓) 편성 2026-12-11 · 번호 76(stage-index 마지막 = 75) · 기준 = main(v2.09.4 발행 뒤) · 선행 0 · 진행 중 stage 0(stage-54 캡처는 착수 전 보류 그대로 — 무접촉) · **사용자 확정 대기 0** — FB-61 ⓔ = 사용자 결정(2026-12-11 · 404로 정합) · 그 밖 §2는 위임 판정을 근거와 함께 확정(이견 시 해당 규약만 교체) · 사용자 확인 항목 0(화면 변화 0).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기·운영 정비"): 500으로 떨어지던 입력 4종을 422/404로 정합(검색 토큰 수백 개 · 변환·분할 깨진 JSON · 이미지 업로드 깨진 multipart · 삭제 문서 진도 표시) + 잡 러너 잠금 범위 1곳 + 세션 팩토리 호출 시점 조회 6모듈 + 죽은 별칭 1. 새 기능 표면 0 · DDL 0 · 엔드포인트 0 · 요청·응답 스키마 0 · settings 키 0 · 프론트 0 · 신규 의존 0. → 산출 버전 = 규약 ② PP+1 = **v2.09.5 예정**(완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0.
> 생성 경위: `backlog.md` §2 **FB-61**(별지 `editor-v2.plan.md` §13 — stage-74 검토·구현 등재 · 권고 "ⓐⓑ 상한 값 결정만 · ⓒⓓ `[S74]` `bad_body` 나머지 입구 · ⓔ 의도 확인 먼저 · ⓕ 감시") ⓐ~ⓔ + **FB-62**(별지 §13 — stage-75 검토 등재 · 권고 "ⓐ 다음 잡 계열 stage 동승(1줄급) · ⓑ 잡·테스트 격리 계열 동승(FB-57 ⓑ 방식)") ⓐⓑ. 사용자 편성 확정 2026-12-11(범위 = FB-61 ⓐⓑⓒⓓⓔ + FB-62 ⓐⓑ · ⓔ = 404). 잔여로 남기는 것: FB-61 ⓕ(감시) · FB-62 ⓒ(stage-54 착수 문서화 때 재실측) — §4.
> 정본 포인터: 설계 색인 §3 `[S74]`·`[S76]`(에러 포맷 · `bad_body`) · api §4.3 `[S74]`·`[S76]`(변환·분할 본문) · §4.4 `[S76]`(학습 이벤트) · §4.5 `[S74]`(삭제 문서 답안 제출 404 — ⓔ 선례) · §4.9 `[S74]` 검색 recall 규칙 + `[S76]` 토큰 상한 · §4.27 ⑥ `[S76]`(이미지 업로드 에러 표) · §4.37(잡 러너 — 무변) · 호출 시점 조회 선례 = stage-75 §2 A(`backup_service` → `database.engine`) · `services/job_store.py`(머리 docstring `:5` — `database.SessionLocal` 호출 시점 조회) · 불변 규칙 1(채점 무접촉)·2(attempts 무접촉)·3·7(sm2 무접촉)·8(에러 포맷 §3)·9·10 · 서버 구동 0(테스트만).

## 1. 범위 (코드 실측 2026-12-11 — main · v2.09.4 발행 뒤)

| 대상 ID(등록부/출처) | 성격 | 요지 | 현행 코드 실측(Grep 근거) |
|---|---|---|---|
| FB-61 ⓐ(backlog §2 · 별지 §13) | 결함(경미 · stage-74 회귀) | 짧은 토큰 수백 개 검색 질의 → SQLite `Expression tree is too large (maximum depth 1000)` 500 | `backend/services/search_service.py:35-36` `_tokens`(공백 분할만 — 중복 제거·상한 0) · `:39-44` `_build_match_query`가 `_tokens(q)`를 따로 다시 부름 · `:47-56` `_like_clauses`(토큰마다 ` AND (… LIKE … OR … OR …)` 1절) · 호출 `:179`(LIKE 폴백)·`:239`(MATCH 경로 2자 이하 후필터) · `:224-234` `search` · `backend/routers/search.py:19` `q: str = Query(..., min_length=1)`(길이 상한 0) · 실측(stage-74 §7.3): 700토큰 정상 · 경계 700~1000 |
| FB-61 ⓑ(같음) | 정비(죽은 코드) | 별칭 `_escape_like = escape_like` 참조 0 | `search_service.py:141` · 백엔드 참조 0(Grep `_escape_like` — 그 줄뿐) |
| FB-61 ⓒ(같음) | 결함(stage-74 이전부터) | 이미지 업로드에 boundary는 있고 내용이 깨진 multipart → 500 + 파서 영어 문구 노출 | `backend/services/upload_service.py:168-186` `_read_single_file_field` — `:175` `_FilePartTooLarge` · `:177-178` `MultiPartException`만 → `_BAD_FORMAT_MESSAGE`(`:29` "지원하지 않는 요청 형식입니다(multipart/form-data만 허용)") + `detail={"content_type": None}` · python-multipart `FormParserError`(`:13` import 이미 있음) 미처리 → `backend/main.py:261-265` `internal_error_handler`가 500 + `detail=str(exc)`("Expected boundary character 45, got 116 …") · 대조: 같은 파일 `parse_form_limited` `:111-113`·`_parse_urlencoded_limited` `:143-144`는 `(MultiPartException, FormParserError)` → `bad_body`(stage-74 편차 1) · 비 multipart Content-Type 거부 = `handle_upload` `:214-215`(무변 대상) · 현행 고정 테스트 `backend/tests/test_security_guards.py:383-390` `test_s74_image_upload_broken_multipart_keeps_old_message` |
| FB-61 ⓓ(같음) | 결함(이전부터) | 변환·분할 JSON 분기의 깨진 JSON → 500 `INTERNAL` + 파서 원문 detail | `backend/routers/convert.py:59-62` · `backend/routers/split.py:57-60` — `payload = await request.json()` 예외 처리 0 → 같은 500 경로(`main.py:261-265`) · 백엔드 `request.json()` 호출 = 이 2곳뿐(Grep) · 공용 문구 `backend/exceptions.py:12-13` `BAD_BODY_MESSAGE` |
| FB-61 ⓔ(같음) | 결함(비대칭 · 사용자 결정 2026-12-11 = 404) | 개념 진도 완료 표시가 삭제된 문서를 받아 기록 | `backend/services/study_service.py:22-28` `_get_document_or_404`(`document is None`만) · 유일 호출 `:115`(`record_event` — `complete` `:119-132`·`position` `:134-141` 공통) · 대조 `backend/services/attempt_service.py:34-41`(`[S74]` — `is None or not document.is_active` → 404 · 쓰기 0) · 라우트 `backend/routers/study.py:21-22` · 프론트: `position` 전송은 실패를 삼킴(`frontend/src/pages/Study.tsx:137-139`·`:147-149` `.catch(() => {})`) · `complete`는 낙관적 갱신 후 `onError` 되돌림 + `onSettled` 트랙 재조회(`frontend/src/api/study.ts:54-81`) — 트랙은 이미 `is_active == 1`만(`study_service.py:57-60`) |
| FB-62 ⓐ(backlog §2 · 별지 §13) | 정비(잠금 범위 · 현행 도달 불가) | `active_tmp_paths()`가 잡 목록만 잠금 안에서 뜨고 임시 경로는 잠금 밖에서 읽음 | `backend/services/job_runner.py:358-365`(`:360-361` 잠금 안 = 목록 복사 · `:362-364` 잠금 밖 `_job_tmp_paths`) · `:96-101` `_job_tmp_paths`(순수 읽기 — 잠금 재획득 0) · `:30` `JOBS_LOCK = threading.Lock()`(비재진입) · 유일 호출 `backend/services/job_recovery.py:217` · 직접 테스트 0(Grep `active_tmp_paths` — 위 2곳뿐) |
| FB-62 ⓑ(같음) | 정비(코드·테스트 격리) | `database.SessionLocal` 이름 import 시점 복사 6곳 — conftest가 패치하는 `database.SessionLocal`을 따르지 않음 | 복사·사용: `backend/main.py:25`/`:62` · `services/applied_exam_service.py:29`/`:608` · `services/jobs/convert.py:14`/`:100` · `services/jobs/explain_extra.py:15`/`:153` · `services/jobs/fetch.py:15`/`:167` · `services/llm_runner.py:19`(`BASE_DIR`와 한 줄)/`:381` · 이미 호출 시점 = `services/job_store.py`(`database.SessionLocal()` 9곳)·`services/import_run_service.py:58`(함수 안 import) · conftest 패치 `backend/tests/conftest.py:223`·`:240`(+ docstring `:207-212`) · **모듈별 테스트 패치 6곳**: `tests/test_engine_controls.py:344`·`:373`(`llm_runner`) · `tests/test_explanation_extra.py:191`(`explain_extra_job`) · `tests/test_job_persistence_characterization.py:124`(`main` — `:125`가 `database`도 같은 값으로 · docstring `:16`) · `tests/test_job_recovery.py:185`(`main` — `:183` 값 = `database.SessionLocal`) · `tests/test_job_store.py:353`(`main` — `:352` 값 = `database.SessionLocal`) · `backend/scripts/recompute_embeds.py:21`은 단독 실행 스크립트(대상 아님 — §4) |

**DDL 0 · 엔드포인트 0 · 요청·응답 스키마 0 · settings 키 0 · 프론트 0 · 신규 의존 0.** 운영 동작 변화 = 500 → 422/404 4종(ⓐ는 500 → 200) + 이미지 업로드 boundary 누락 문구 교체 1(§2 D). 백엔드 diff 예상 = `services/` 9파일(`search_service`·`upload_service`·`study_service`·`job_runner`·`applied_exam_service`·`llm_runner`·`jobs/convert`·`jobs/explain_extra`·`jobs/fetch`) + `main.py` + `routers/` 2파일(`convert`·`split`) · `tests/` 예상 = `test_search_recall`·`test_security_guards`·`test_uploads`·`test_core_api_smoke`·`test_job_recovery`·`test_engine_controls`·`test_explanation_extra`·`test_job_persistence_characterization`·`test_job_store`·`conftest`(docstring).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · 사용자 확정 대기 0)

### A. FB-61 ⓐ — 검색 토큰 = 중복 제거 뒤 앞 64개 · 초과분 무시(위임 판정)

- `search_service.py`에 상수 `MAX_QUERY_TOKENS = 64`(`MIN_TRIGRAM_TOKEN_LEN` 옆 · 주석 "`[S76]` 질의 토큰 상한 — 토큰마다 AND 절이 붙어 SQLite 식 깊이 1000을 넘지 않게(실측 경계 700~1000)").
- `_tokens(q)`(`:35-36`) 한 곳에서: 공백 분할 → **같은 글자열 중복 제거(처음 나온 순서 유지 — `dict.fromkeys`)** → **앞 `MAX_QUERY_TOKENS`개**. `_build_match_query`(`:41`)·`search`(`:227`)가 모두 `_tokens`를 거치므로 MATCH 토큰·LIKE 토큰·스니펫 needle이 같은 목록을 쓴다 — 상한은 **3자 이상·2자 이하를 합친 목록**에 걸린다(두 경로 모두 유계).
- **초과분 = 조용히 무시**(422 아님 · 응답 표시 0). 판정 근거: ① 무시는 AND 조건을 덜 거는 쪽이라 결과가 "전부 적용"의 상위 집합(누락 0 — 거짓 일치만 늘 수 있음) ② 422는 문항 한 문단을 붙여 넣은 사용자에게 오류 화면을 준다 — 이 앱 프론트는 서버 `message`를 그대로 렌더할 뿐 재시도 안내가 없다 ③ 64 = 실측 정상 상한(700)의 1/10 이하 · 문항 한 문장(수십 토큰)을 넉넉히 덮음.
- **`q` 전체 길이 상한 = 도입하지 않음**(판정 근거: 토큰 1개의 길이는 식 깊이와 무관(절 1개) · 관측 실패 0 · 홈 네트워크 전용(R12) · `max_length`를 걸면 FastAPI 422 "입력값이 올바르지 않습니다"가 붙여 넣기 사용자에게 나간다 — 실수요 시 재론).
- 대소문자만 다른 토큰은 중복으로 보지 않는다(검사 쪽이 이미 대소문자 무시라 결과 동일 · 개수는 상한이 묶음).
- 모듈 docstring(`:11-14` `[S74]` 단락) 끝에 1구: "`[S76]` 토큰은 중복 제거 뒤 앞 64개만(초과분 무시)".

### B. FB-61 ⓑ — 죽은 별칭 삭제

- `search_service.py:141` `_escape_like = escape_like  # 하위 호환 별칭` 줄(+ 앞뒤 빈 줄 정리) 삭제. 착수 시 Grep `_escape_like`(백엔드 전체 · 테스트 포함) 0 재확인.

### C. FB-61 ⓓ — 변환·분할 JSON 분기: 해석 실패 = 422 `bad_body`

- `upload_service.py`(본문 해석 공용 헬퍼가 모인 곳 — `parse_form_limited` 옆)에 `async def read_json_body(request: Request)` 신설: `return await request.json()` · `except (json.JSONDecodeError, UnicodeDecodeError) as exc: raise ValidationAppError(BAD_BODY_MESSAGE, detail={"reason": "bad_body"}) from exc`(`import json` 가산). docstring 1줄: "`[S76]` JSON 본문 해석 실패(깨진·빈·UTF-8 아닌 바이트) = 422 `bad_body` — 파서 원문은 싣지 않는다 · 상한 없음(stage-58 결정 유지)".
- `routers/convert.py:60`·`routers/split.py:58`의 `await request.json()` → `await upload_service.read_json_body(request)`(두 라우터 모두 `upload_service`를 이미 import — `:47`·`:50`에서 사용). 그 아래 `isinstance(payload, dict)` 검사·문구 **무변**(배열·숫자 JSON = 종전 422 "요청 본문은 JSON 객체여야 합니다").
- 예외 집합 근거: starlette `Request.json()` = `json.loads(본문 바이트)` — 깨진·빈 본문 = `JSONDecodeError` · 잘못된 UTF-8 = `UnicodeDecodeError`(둘 다 `ValueError` 하위 — 그 밖 `ValueError`를 넓게 잡지 않는다). 착수 시 TestClient로 3종 모두 종전 500 재현 확인 후 수정(§3 V-1).

### D. FB-61 ⓒ — 이미지 업로드 깨진 multipart = 422 `bad_body` · §4.27 문구 처리(위임 판정 — `[S74]` 번복)

- `upload_service.py:177-178`을 `except (MultiPartException, FormParserError) as exc: raise ValidationAppError(BAD_BODY_MESSAGE, detail={"reason": "bad_body"}) from exc`로(`:175` `_FilePartTooLarge` 분기가 **먼저** — 순서 무변). 같은 파일 `:111`·`:143`과 같은 예외 집합·같은 문구.
- **§4.27 문구 처리 판정 = "깨진 본문" 행만 `bad_body`로 · "multipart 아님" 행(`handle_upload` `:214-215` — Content-Type이 multipart가 아님)은 문구·`detail.content_type` 무변.** `[S74]` §2 F ⑤-4 ⓑ의 "이미지 경로 무변"(근거: "그 경로에선 맞는 말")을 **번복** — 사유: ① boundary 누락·구문 오류는 클라이언트가 multipart를 **보낸** 경우라 "multipart/form-data만 허용"은 원인과 다음 행동을 틀리게 알린다(맞는 말인 경우는 Content-Type이 다를 때뿐 — 그 행은 남긴다) ② 같은 깨진 본문이 반입·변환·분할에서는 이미 `bad_body`다 — 입구별로 답이 갈릴 이유가 없다 ③ 구문 오류 쪽은 어차피 500을 고쳐야 하고, 두 예외를 다른 문구로 나누면 같은 증상에 두 답이 생긴다. 프론트는 `message`를 그대로 렌더(§4.27 ⑥ 끝 문단) — 화면 코드 무변.
- `_BAD_FORMAT_MESSAGE`는 `:215`에서 계속 쓰인다(상수 유지).
- **FB-61 ⓕ와의 관계**: 이 변환은 starlette 스풀 파일 정리 경로(`MultiPartException` 전용)를 바꾸지 않는다 — 구문 오류 때 메모리 스풀이 GC로 회수되는 현행 그대로(ⓕ 감시 유지 · §4).

### E. FB-61 ⓔ — 삭제 문서로 학습 이벤트 = 404 · 쓰기 0(사용자 결정 2026-12-11 + 적용 범위 위임 판정)

- `study_service.py:22-28` `_get_document_or_404`의 조건을 `if document is None or not document.is_active:`로 + docstring 1줄 "`[S76]` 비활성(삭제) 문서도 404 — `attempt_service._get_document_or_404`(`[S74]`)와 같은 규칙(쓰기 0으로 거부)". 응답 = 종전 404 그대로("문서를 찾을 수 없습니다" · `detail.document_id`).
- **적용 범위 = `complete`·`position` 공통**(위임 판정 — 헬퍼 1곳이 두 action을 함께 지킨다): `position`을 삭제 문서에 기록하면 `resume_points`가 휴지통 문서를 가리켜 이어하기 카드(`get_continue_cards` `:159-161`)가 그 분류를 조용히 건너뛰게 된다 — 기록할 이유가 없다. 프론트 `position` 전송은 실패를 삼키므로(§1) 체감 0. **이견 시 교체안**: `position`만 종전 유지 = `record_event`에서 `complete`일 때만 활성 검사(분기 1줄) — 이 규약 한 항만 바꾼다.
- 검사 순서 = 분류 404(`:114`) → 문서 404(`:115`) 종전 그대로 · 거부는 쓰기 전(`study_progress`·`resume_points` 무변 · `db.commit()` 미도달).
- 프론트 영향 0(§1 — 낙관적 표시 되돌림 + 트랙 재조회에서 그 문서는 이미 빠져 있음).

### F. FB-62 ⓐ — `active_tmp_paths()`는 경로 수집까지 잠금 안에서

- `job_runner.py:358-365`를 한 `with JOBS_LOCK:` 블록 안에서 비종료 잡을 돌며 `paths.extend(_job_tmp_paths(job))`까지 마치고, 잠금 밖에서 `return paths`. docstring 끝에 1구 "경로 수집도 잠금 안 — fetch 판별 성공 시 같은 잠금 안의 `_extra_tmp_paths` → `_tmp_path` 이동(`[S75]`)과 교차해도 누락 0".
- 교착 위험 0 근거: `_job_tmp_paths`(`:96-101`)는 잠금을 다시 잡지 않는 순수 읽기 · `JOBS_LOCK`은 비재진입 `Lock`이지만 블록 안에서 다른 잠금 획득 0.
- 현행 도달 불가(유일 호출 = 기동 복구 1회 · 핸들러 실행 전 — stage-75 검토 확인) → 동작 변화 0 · 호출처가 늘어날 때의 방어.

### G. FB-62 ⓑ — `SessionLocal`은 호출 시점에 `database.SessionLocal`로(FB-57 ⓑ 방식)

- 6모듈에서 `from database import SessionLocal`을 지우고 `import database`(이미 있으면 생략) · 사용처를 `database.SessionLocal()`로. `llm_runner.py:19`는 `from database import BASE_DIR` + `import database`로 나눈다(`BASE_DIR` 무접촉). 각 사용처 바로 위 주석 1줄 "세션 팩토리는 호출 시점에 `database.SessionLocal`로 읽는다(테스트 격리 — conftest가 `database.SessionLocal`을 패치 · `job_store`와 같은 방식)" — 모듈당 1회.
- **운영 동작 무변 근거**: 비테스트 코드에서 `database.SessionLocal`을 재대입하는 곳 0(착수 시 Grep 재확인) → 운영에서는 종전과 같은 객체.
- **격리 이득(실해 근거)**: 이름 복사는 import 시점의 원본(실 `study.db` 엔진에 묶인 팩토리)을 쥔다 — conftest 자동 가드(`conftest.py:223`)를 따르지 않으므로, 모듈별 패치를 빠뜨린 테스트가 그 경로에 닿으면 실 DB 세션이 열린다(예: `applied_exam_service:608` — 이 모듈을 따로 패치하는 테스트 0). 전환 뒤엔 가드가 6모듈에도 자동 적용.
- **테스트 패치 정리 6곳**(전환 뒤 모듈에 `SessionLocal` 속성이 없어 남은 `setattr(<모듈>, "SessionLocal", …)`는 `monkeypatch` 기본 `raising=True`로 `AttributeError` — 누락이 즉시 드러난다):

| 파일:줄 | 종전 | 교체 |
|---|---|---|
| `tests/test_job_recovery.py:185` | `monkeypatch.setattr(main, "SessionLocal", factory)` | **행 삭제**(`factory` = 이미 `database.SessionLocal` — `:183`) · `main` import가 다른 곳에서 안 쓰이면 정리 |
| `tests/test_job_store.py:353` | `monkeypatch.setattr(main, "SessionLocal", factory)` | **행 삭제**(`:352`와 같은 이유) · import 정리 동일 |
| `tests/test_job_persistence_characterization.py:124` | `monkeypatch.setattr(main, "SessionLocal", factory)` | **행 삭제**(`:125`가 `database`를 같은 값으로) + 머리 docstring `:16`의 "`main.SessionLocal`·" 1구 삭제 |
| `tests/test_engine_controls.py:344`·`:373` | `monkeypatch.setattr(llm_runner, "SessionLocal", TestSessionLocal)` | `monkeypatch.setattr(database, "SessionLocal", TestSessionLocal)` + 머리 `import database`(없으면) |
| `tests/test_explanation_extra.py:191` | `monkeypatch.setattr(explain_extra_job, "SessionLocal", session_factory)` | `monkeypatch.setattr(database, "SessionLocal", session_factory)` + 머리 `import database`(없으면) |

- **패치 대상이 `database`로 바뀌는 2파일의 부수 영향 확인(구현자 몫)**: 그 테스트 안에서 `database.SessionLocal`을 읽는 다른 경로(`job_store` 영속 · `import_run_service._session_factory` 기본값 · `get_db`)도 같은 팩토리를 보게 된다. 두 파일 모두 핸들러·내부 함수를 직접 부르는 단위 테스트라 영향 0으로 예상 — 부분 실행으로 확인하고, 실패하면 **준비 코드만** 고친다(단언 변경 0). 준비 수정으로도 안 되면 그 지점에서 중단·보고(규약 교체 판단은 plan-architect).
- conftest docstring `:207-212`의 "`install()`·`job_store`는 호출 시점에 … 조회" 문장에 "· 세션 팩토리를 쓰는 워커·기동 모듈 6곳(stage-76)"을 1구 가산(코드 무변).
- `database.engine`·`BASE_DIR` 이름 복사 · `scripts/recompute_embeds.py`는 대상 아님(§4).

### H. 검증 원칙

- 전부 pytest(래퍼) — 서버 구동 0 · LLM 0 · 네트워크 0 · 실 `study.db`·`sources/`·`convert_tmp/` 무접촉(conftest 격리 그대로).
- `scripts/run-tests.ps1`은 `backend/`로 Push-Location — `-Path`는 `tests/…` 형식(stage-73 §7.3 교훈).
- 기지 환경 의존: `claude` CLI가 PATH에 없으면 `applied_exam` 테스트 2건이 실패할 수 있다(코드 회귀 아님 — stage-75 §2 H) — `-Full`은 변경 전 기준선과 같은 실패 집합이면 통과로 판정하고 §7에 기록. FB-62 ⓑ 전환 뒤 `applied_exam` 계열이 격리 DB를 보게 되므로 그 2건의 실패 양상이 바뀌면 §7에 사실만 기록(통과로 바뀌는 것은 정상).
- 새 동작 테스트는 저장소 관례대로 추가(불변 규칙 7은 sm2만 필수 — 나머지는 회귀 방지용 가산).

## 3. 체크리스트

**프론트 = 0**(묶음 F 없음 — §2 C·D·E의 화면 영향 0 근거는 §1·§2 E).

### 묶음 B — 백엔드(backend-dev)

- [x] B-1 `services/search_service.py`: `MAX_QUERY_TOKENS = 64` + `_tokens` 중복 제거·상한(§2 A) · 모듈 docstring 1구 · `:141` 별칭 삭제(§2 B)
- [x] B-2 `services/upload_service.py`: `read_json_body` 신설(§2 C) · `_read_single_file_field` `:177-178` 예외 집합·문구 교체(§2 D) · `import json`
- [x] B-3 `routers/convert.py:60` · `routers/split.py:58` → `upload_service.read_json_body(request)`(§2 C)
- [x] B-4 `services/study_service.py:22-28` 활성 검사 + docstring(§2 E)
- [x] B-5 `services/job_runner.py:358-365` 수집을 잠금 안으로 + docstring 1구(§2 F)
- [x] B-6 6모듈 `SessionLocal` 호출 시점 조회(§2 G) — `main.py` · `services/applied_exam_service.py` · `services/jobs/convert.py` · `services/jobs/explain_extra.py` · `services/jobs/fetch.py` · `services/llm_runner.py`(`BASE_DIR` 분리)

### 묶음 T — 테스트(backend-dev)

- [x] T-1 `tests/test_search_recall.py`(기존 `session`·`_add` 픽스처 재사용) 가산: ① `test_s76_tokens_dedupe_and_cap` — `_tokens("a a b a")== ["a", "b"]` · 서로 다른 토큰 100개 → 길이 64 · 앞 64개 순서 유지 ② `test_s76_many_distinct_tokens_no_error`(parametrize 2: 서로 다른 **2자** 토큰 1000개 = LIKE 폴백 경로 · 서로 다른 **3자** 토큰 1000개 + 2자 토큰 1개 = MATCH + 후필터 경로) → `search()`가 예외 없이 반환 ③ `test_s76_tokens_beyond_cap_are_ignored` — 문서 1건의 본문에 서로 다른 2자 토큰 64개를 넣고, 같은 64개 + 문서에 없는 65번째 토큰으로 검색 → 그 문서가 나온다(무시 = 422 아님 · 결과 상위 집합)
- [x] T-2 `tests/test_security_guards.py` `[S74]` 절 아래 `[S76]` 절: ① `test_s76_broken_json_is_422_bad_body`(parametrize: URL 2 `/api/convert`·`/api/import/split` × 본문 3 `b"{not json"`·`b""`·`b'{"url": "\xff"}'`, `content-type: application/json`) → 422 · `code == "VALIDATION_ERROR"` · `detail == {"reason": "bad_body"}` · `"전송 형식 오류" in message` · 응답 본문에 `"Expecting"`·`"codec"` 0 ② `test_s76_image_upload_broken_multipart_is_422_bad_body` — 기존 `_BROKEN_MULTIPART` 헤더 + `b"this is not multipart at all"`로 `/api/uploads` → 422 `bad_body` · 응답 본문에 `"Expected boundary"` 0(종전 500 재현 경로) ③ `:383-390` `test_s74_image_upload_broken_multipart_keeps_old_message`를 **교체** — 이름 `test_s76_image_upload_missing_boundary_is_422_bad_body` · 같은 요청(boundary 없는 multipart) → `detail == {"reason": "bad_body"}`(§2 D 번복 · 보관 문서가 이 함수 이름을 인용하지 않음 — 편성 시 Grep 확인)
- [x] T-3 `tests/test_uploads.py:123-127` `test_upload_rejects_non_multipart_request`에 단언 2줄 가산 — `message == "지원하지 않는 요청 형식입니다(multipart/form-data만 허용)"` · `detail == {"content_type": "application/json"}`(§2 D "multipart 아님" 행 무변 고정 — 실제 `detail` 값은 착수 시 실측해 맞춘다)
- [x] T-4 `tests/test_core_api_smoke.py` `test_s74_attempt_on_inactive_document_is_404_without_writes`(`:221`) 옆에 `test_s76_study_event_on_inactive_document_is_404_without_writes` — `_seed` 문서 1건 비활성화 → `complete`·`position` 각각 404 `NOT_FOUND` · `StudyProgress`·`ResumePoint` 행 수·값 무변 · 활성 문서 `complete` = 204(§2 E)
- [x] T-5 `tests/test_job_recovery.py`에 `test_s76_active_tmp_paths_collects_under_lock` — `job_runner.JOBS`에 비종료 잡 1(`_tmp_path` + `_extra_tmp_paths` 1) · 종료 잡 1을 `monkeypatch`로 넣고, `job_runner._job_tmp_paths`를 "호출 시 `job_runner.JOBS_LOCK.locked()`를 기록 후 원래 함수에 위임"하는 래퍼로 패치 → 반환 = 비종료 잡 경로 2개뿐 · 기록 전부 `True`(§2 F)
- [x] T-6 `SessionLocal` 패치 정리 6곳(§2 G 표) + `test_job_persistence_characterization.py:16` docstring · `conftest.py:207-212` docstring 1구

### 묶음 V — 검증

- [x] V-1 변경 전 기준선: `powershell -ExecutionPolicy Bypass -File scripts/run-tests.ps1 -Full` 1회(통과·실패 수 기록) + 종전 500 재현 3종 확인(TestClient — 검색 서로 다른 2자 토큰 1000개 · 변환 깨진 JSON · 이미지 업로드 깨진 multipart · 기록만)
- [x] V-2 부분 실행 통과: `-Path tests/test_search_recall.py` · `tests/test_search_snippet.py` · `tests/test_security_guards.py` · `tests/test_uploads.py` · `tests/test_core_api_smoke.py` · `tests/test_job_recovery.py` · `tests/test_job_store.py` · `tests/test_job_persistence_characterization.py` · `tests/test_engine_controls.py` · `tests/test_explanation_extra.py` · `tests/test_applied_exam.py` · `tests/test_convert_split.py` · `tests/test_split_import.py`(V-3 전체 실행으로 갈음 가능 — 갈음 시 §7에 명기)
- [x] V-3 `scripts/run-tests.ps1 -Full` 전체 통과(V-1 기준선 대비 새 실패 0 · 증가 수 = 신규 테스트 수(파라미터 전개 기준 · §7에 기록) · 감소 0 — T-2 ③은 교체라 ±0)
- [x] V-4 `powershell -ExecutionPolicy Bypass -File scripts/invariant-scan.ps1` **PASS**
- [x] V-5 Grep 0건 확인: `backend`에서 `_escape_like` · `backend/main.py`·`backend/services`에서 `^from database import[^\n]*SessionLocal`(줄머리 import만 — `import_run_service.py:58` 함수 안 import는 들여쓰기라 제외) · `backend/tests`에서 `setattr\((main|llm_runner|explain_extra_job|applied_exam_service), "SessionLocal"` · `backend/routers`에서 `await request\.json\(\)`
- [x] V-6 (권고) 전체 테스트 전후 워크트리 실 디렉터리 `sources/images/`·`convert_tmp/` 생성·증가 0(FB-52 기준 유지 — §7에 전후 값)
- [x] V-7 `stage-reviewer`(Opus) 검토 — 특히 ① `_tokens` 상한이 MATCH·LIKE·스니펫에 같은 목록으로 가는지 ② 이미지 업로드 예외 순서(`_FilePartTooLarge` 먼저) · "multipart 아님" 행 무변 ③ 학습 이벤트 404가 쓰기 전인지 ④ `active_tmp_paths` 블록 안 교착 여지 0 ⑤ 운영 경로에서 `database.SessionLocal` 재대입 0 · 패치 대상 전환 2파일의 부수 영향

### 묶음 D — 문서

- [x] D-1 설계 `[S76]` — 색인 §3 1줄 · api §4.3 · §4.4 · §4.9 · §4.27 ⑥ 블록 + 머리말 Design v1.98(**편성 시 완료 2026-12-11** — v1.95 줄 archive 이동)
- [x] D-2 설계 `[S76]` 5곳의 "착수 전" → "구현 실측 확정(날짜)" + 편차 기록 + 머리말 다음 판번(완료 시 — 편차 0이어도 판번 올림 · stage-74 전례)
- [x] D-3 §7 완료 기록 · 체크박스 `[x]` 갱신(불변 규칙 10)

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **FB-61 ⓕ** — `FormParserError` 시 starlette 스풀 파일 정리 경로 미경유(메모리 스풀 · GC 회수 · 영향 작음 · 상위 라이브러리 동작) → **감시 유지**. §2 D의 422 변환은 이 경로를 바꾸지 않는다 · starlette 내부(`_files_to_close_on_error` 등) 접근·서브클래스 정리 코드 0.
- **FB-62 ⓒ** — 캡처 문서(`capture.plan.md`·`stage-54-capture-slice-1.plan.md`)의 `upload_service`·`import_service` 기존 줄 번호 → stage-54 착수 문서화 때 재실측(이 stage가 `upload_service` 줄을 더 밀어도 고치지 않는다 — 같은 재실측에 흡수).
- **FB-57 ⓐⓓ** — 잡 레코드 상태 literal `"running"` 정리 · 엔진별 프롬프트 빌더 통합(종전 판정 그대로 — 잡 모델·프롬프트 계열 stage).
- `q` 전체 길이 상한 · 토큰 대소문자 정규화 · 검색 정렬·스니펫·FTS 토크나이저 변경(§2 A 판정).
- JSON 본문 크기 상한·전역 본문 크기 미들웨어(stage-58 결정 유지) · pydantic 본문을 받는 라우트의 깨진 JSON 응답(FastAPI `RequestValidationError` → 422 "입력값이 올바르지 않습니다" — 기존 형식 그대로 · `detail` 안 파서 메시지 정리 포함 0) · `ClientDisconnect` 등 그 밖 본문 예외.
- 이미지 업로드 "multipart 아님" 행 문구·`detail.content_type` · 10MB 상한·판별 규칙(§4.27 ①~⑤) · 반입 미리보기·답지·변환·분할 multipart 경로(`[S74]` 무변).
- 학습 이벤트의 그 밖 검사(분류 비활성 개념 없음 · 문서 type 검사 · 분류-문서 연결 여부 검사) · 이어하기 카드·트랙 조회 규칙 · 배치 제출(§4.14·§4.21) 비활성 422 규칙.
- `release_tmp`(잠금 밖 호출이 설계) · `_job_tmp_paths` 자체 · 정리 콜백 규칙.
- `database.engine`·`BASE_DIR`·`DB_PATH` 이름 복사 · `backend/scripts/recompute_embeds.py`(단독 실행 스크립트 — 테스트·앱이 import하지 않음) · `import_run_service._session_factory` 주입 구조 · 다른 테스트의 단언 변경(§3 T-2 ③ 교체 외).
- 프론트·DDL·API 계약(상태 코드·reason 정합 외)·settings·신규 의존 — 0 · 매뉴얼 무접촉.
- 범위 밖 발견은 이 문서에 구현을 추가하지 않고 `/backlog`로 새 FB 등재.

## 5. DoD

**실행 검증**

1. **FB-61 ⓐ**: 서로 다른 2자 토큰 1000개·3자 토큰 1000개 질의가 예외 없이 반환(T-1 ②) · 중복 제거·64 상한·초과분 무시(T-1 ①③) · 기존 `test_search_recall.py`·`test_search_snippet.py`·코어 스모크 검색 2건(쿼리 수 고정) 무변 통과.
2. **FB-61 ⓑ**: V-5 `_escape_like` 0.
3. **FB-61 ⓓ**: 변환·분할 × 깨진·빈·비 UTF-8 JSON 6경우 전부 422 `bad_body` · 파서 원문 0(T-2 ①) · V-5 라우터 `await request.json()` 0 · `[S74]` multipart·urlencoded 테스트 무변 통과.
4. **FB-61 ⓒ**: 이미지 업로드 구문 오류·boundary 누락 = 422 `bad_body` · 파서 원문 0(T-2 ②③) · 비 multipart = 종전 문구·detail(T-3) · `test_uploads.py` 전체 통과(10MB 경계·판별·중복 무변).
5. **FB-61 ⓔ**: 삭제 문서 `complete`·`position` = 404 · 쓰기 0 · 활성 문서 204(T-4).
6. **FB-62 ⓐ**: T-5 통과(경로 수집 전부 잠금 안 · 비종료 잡만).
7. **FB-62 ⓑ**: V-5 Grep 0(줄머리 `SessionLocal` 이름 import · 모듈별 테스트 패치) · 6곳 패치 정리 후 해당 파일 통과.
8. `run-tests.ps1 -Full` 통과(V-3) · `invariant-scan.ps1` PASS · CI 2잡(`backend`·`frontend`) 통과 · DDL·프론트 diff 0 · 백엔드 diff = §1 끝 목록뿐.

**사용자 확인**: 없음(화면·동작 변화 = 오류 응답 정합뿐 — 발행 뒤 확인할 시나리오 없음).

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.09.5(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정 · 규약 ②) — 사용자 말로: "아주 긴 검색어(낱말 수백 개)를 넣어도 오류가 나지 않음(앞 64낱말까지만 조건에 씀) · 깨진 요청을 보냈을 때 '서버 내부 오류' 대신 '전송 형식 오류 — 다시 시도' 안내 · 휴지통에 있는 문서에는 학습 진도가 기록되지 않음 + 내부 정비 2건".
2. 발행 시(release PR): `VERSION` = `2.09.5` · tag · `CLAUDE.md` 머리 버전 줄 1곳 · 이 문서를 `docs/04-archive/stages/`로 `git mv`(이동만).
3. `docs/01-plan/stage-index.md` 76행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **FB-61 행**: ⓐ~ⓔ 완료로 종결하지 않고 상태를 `감시`로(비고 "ⓐ~ⓔ 완료(stage-76 · 날짜) · ⓕ 잔여 = 감시") · **FB-62 행**: 상태 `미편성`으로 되돌리고 비고 "ⓐⓑ 완료(stage-76 · 날짜) · ⓒ 잔여 = stage-54 착수 문서화 때 재실측" · 경과 서사 추기 금지 · `scripts/backlog-scan.ps1` PASS 확인.
5. 출처 추기 — 별지 `editor-v2.plan.md` §13 **FB-61·FB-62** 행 배정 셀 끝에 `← 완료(날짜): stage-76 — …`(완료 소항목 · 잔여 명시 — FB-61 ⓕ 감시 · FB-62 ⓒ).
6. 설계 = §3 D-2(`[S76]` 5곳 실측 확정 + 머리말 판번 · 머리말 회전 의무 — 넘치는 가장 오래된 `(vX.Y: …)` 줄은 `design-changelog.md` 맨 위로 원문 이동) · 마스터 계획 = 무접촉(사소 — §14 M 행 없음 · §15 R 없음).
7. 매뉴얼 = 무접촉(사용자 표면 0 — 오류 문구는 서버가 내려주는 그대로).
8. 다음 = `backlog.md`에서 고른다(`/stage-status` 뒤 `/stage-plan`).

## 7. 완료 기록

### 7.1 경위 (2026-12-12)

- 작업 = 워크트리 `.claude/worktrees/stage-76` · 브랜치 `stage-76-backend-input-robustness` · 기준 main `f86f4cf`(v2.09.4 발행 + stage-76 편성 뒤).
- 구현 = `backend-dev`(Sonnet) 1묶음(B-1~B-6 · T-1~T-6 순차) → 커밋 `9bf2d8b` · 검토 = `stage-reviewer`(Opus) → 경미 2 메인 반영 → 커밋 `a89acf0`.
- 검토 판정 = **통과**(치명 0 · 중요 0 · 경미 2). V-7 ①~⑤ 전부 충족 — ① `_tokens` 단일 목록이 MATCH(64 토큰 실측)·LIKE·스니펫 needle로 ② `_FilePartTooLarge` 분기 먼저 · 비 multipart 행 무변 ③ 분류 404 → 문서 404가 쓰기·`commit` 전 ④ `active_tmp_paths` 블록 안 잠금 획득 0 ⑤ 비테스트 `database.SessionLocal` 대입 = 정의 1곳뿐 · 패치 전환 2파일 부수 영향 0(직접 호출 단위 테스트).
  - 경미 1(반영): T-1 ② 두 번째 파라미터("3자 1000 + 2자 1")는 상한을 풀어도 통과(MATCH 문자열 1 · LIKE 절 1) — MATCH 후필터 경로의 실제 위험 모양 "3자 1 + 2자 1000"(상한 해제 시 `Expression tree is too large` 재현 — 검토자 프로브)을 세 번째 파라미터로 가산.
  - 경미 2(반영): T-2 ③ 교체 테스트에 `code == "VALIDATION_ERROR"` · `"전송 형식 오류" in message` 단언 가산.

### 7.2 검증 기록

- **V-1 기준선**: 변경 전 전체 1723 passed(실패 0 — `claude` CLI가 PATH에 있어 `applied_exam` 2건도 통과) · 종전 500 재현 3종: 검색 서로 다른 2자 토큰 1000개 = `OperationalError: Expression tree is too large (maximum depth 1000)` · `/api/convert` `{not json` = 500 `INTERNAL` + "Expecting property name…" · `/api/uploads` 깨진 multipart = 500 `INTERNAL` + "Expected boundary character 45…".
- **V-2**: 부분 실행 전부 통과(search_recall · search_snippet · security_guards · uploads · core_api_smoke · job_recovery · job_store · job_persistence_characterization · engine_controls · explanation_extra) + V-3 전체 실행으로 나머지(applied_exam · convert_split · split_import) 갈음.
- **V-3**: 전체 **1737 passed · 실패 0** — +14 = T-1 5(`dedupe_and_cap` 1 + `many_distinct_tokens_no_error` 파라미터 3(검토 반영 +1) + `beyond_cap` 1) · T-2 7(`broken_json` 6 + `image_upload_broken_multipart` 1 · ③ 교체 ±0) · T-4 1 · T-5 1. 감소 0. ※ `run-tests.ps1`의 `-Full`은 "원시 전체 출력" 스위치이고 인자 없이도 전체 실행(요약) — 지시서의 `-Full` 표기는 둘 다 전체 실행이라 결과 동일.
- **V-4**: `invariant-scan.ps1` PASS(기준선 무변).
- **V-5**: Grep 4패턴 0건(`_escape_like` · 줄머리 `from database import … SessionLocal`(`backend/scripts/recompute_embeds.py:21`만 — §4 대상 외) · 테스트 모듈별 `SessionLocal` setattr · 라우터 `await request.json()` — 유일 호출 = `upload_service.read_json_body` 안).
- **V-6**: 워크트리 `sources/images/`·`convert_tmp/` 전후 모두 부재(생성 0).
- T-3 실측 `detail` = `{"content_type": "application/json"}`(지시서 예상 그대로).

### 7.3 편차·특이사항

- 규약 편차 0(§2 A~G 그대로). 실측 보강: boundary가 있는 깨진 본문의 실제 예외 = python-multipart `MultipartParseError`(`FormParserError` 하위 — 종전 500 경로) · boundary 누락 = starlette `MultiPartException`.
- T-1 ② 파라미터 = 지시서 2개 + 검토 반영 1개(7.1 경미 1).
- 테스트 3파일(`test_job_recovery`·`test_job_store`·`test_job_persistence_characterization`)의 `main` import는 다른 곳에서 계속 쓰여 유지.
- 설계 D-2 = api `[S76]` 4곳 + 색인 §3 1줄 "구현 실측 확정 2026-12-12 · Design v1.99" · 머리말 회전(v1.96 줄 → `design-changelog.md`).
- 범위 밖 새 발견 0(등재 0).
