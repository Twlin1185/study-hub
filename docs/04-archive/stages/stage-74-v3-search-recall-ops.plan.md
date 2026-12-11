# Stage 74 — 검색 recall 전건(V3-16) + 운영 정비 일부(V3-17 ②③④⑤) (v2.0.x · 사소)

> 상태: **완료(2026-12-10) · v2.09.3 발행(2026-12-10 · release PR — 사용자 확인 2건(§5 9·10) 미실시 → 발행 뒤 확인 · V-5 사후 실측 통과(2026-12-11 — `pypi.org` 대체 호스트))** — 구현 PR #196 머지 `b1419e5` · 구현 커밋 `f96606c`(고정 연결)·`983250a`(검색·노트·답안·본문·의존)·`3ce0a78`(매뉴얼) · 브랜치 `claude/wonderful-gates-ydhgyz` · 기준 main `6a90637` · PR #196 · Opus 검토 **조건부 통과(치명 0 · 중요 0 · 경미 2 → FB-61 ⓐⓑ 등재 · 처분 = 사용자)** · 편차 4 = 검토 수용(§7.1) · DoD 1~8 충족 · 9·10 사용자 실사용 = 미실시(발행 뒤 확인) · 경위 = §7. (편성 당시 머리말:) **착수 전**(편성 2026-12-10 · 번호 74 · 기준 = 작업 브랜치 HEAD `cf52932`(v2.09.2 발행 뒤) · 선행 stage 없음 · 진행 중 stage 0(stage-54 캡처는 착수 전 보류 그대로 — 무접촉) · **사용자 확정 대기 0** — §2는 전건 위임 판정(근거 포함 · 이견 시 해당 규약만 교체) · 사용자 확인 항목 = §5 실사용 2건(비차단 — 발행 뒤 확인 가능)).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기·문서·운영 정비"): 검색 recall 결함 수정(2자 토큰을 조용히 버림 · 해설 미검색 · 노트 `%`·`_` 오일치) + 삭제 문서 답안 기록 결함 차단 + SSRF 검증–연결 사이 DNS 재조회 틈 봉합 + 의존 정비 + 본문 해석 오류의 §3 코드 정합(400 → 422)·urlencoded 본문 상한. **새 기능 표면 0 · DDL 0 · 신규 엔드포인트 0 · 응답 스키마 0 · settings 키 0 · 프론트 0 · 신규 의존 0**(의존은 제거 2 · dev 분리 1). 기존 API의 결함 경로 거부(삭제 문서 → 404 — `srs/answer` 선례와 같은 모양)·비규약 상태 코드 정정은 계약 추가가 아니라 설계 §3 정합 버그픽스. → 산출 버전 = 규약 ② PP+1 = **v2.09.3 예정**(완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0.
> 생성 경위: `backlog.md` §1 **V3-P5**(`v3.plan.md` §4 P5) 중 결정 대기가 없는 결함·보안 성격 항목 — **V3-16 전건**(마스터 §14 후보 주석 ① 흡수 · `backlog.md` "후보① FTS-recall" 행) + **V3-17 일부 ②③④⑤**(삭제 문서 답안 제출 · 링크 프리뷰 DNS 재조회 · `requirements.txt` dev 분리·미사용 의존 · stage-58 Opus 검토 "기록만" 경미 4·5). 등록부 TODO 중 결함류인 FB-59(착수 전 결정 ②③ 미확정 + 브라우저 실측 필요)·FB-39(D-V1 → V3-10)·V3-09(D-V3)는 결정 대기라 비선정. 잔여로 남기는 V3-17 항목 = 후보② 복원 후 재시작 UX · katex 메이저 갱신 검토(§4) · `preview_store` `fullmatch`(FB-40ⓒ)는 **stage-71에서 이미 완료**(`backend/services/preview_store.py:62` — 이 stage 대상 아님).
> 정본 포인터: 검색 = 설계 `.api.md` §4.9(`[S62]` 스니펫 규약 · **`[S74]` recall 규칙 — 이 편성에서 추기**)·§4.12 M6 이월 ①(trigram 제약 — `[S74]` 개정 포인터) · 노트 목록 = §4.28 ④ · 답안 제출 = §4.5 · 웹 임베드 SSRF = §4.30 ② · 업로드 상한 = §4.3 `[S58]` · 에러 포맷 = 색인 `.design.md` §3 · 리스크 = 마스터 §15 R49(신뢰 경계 — "새 업로드 지점은 상한 동반") · 별지 §9 R39(웹 임베드) · R12(내부망 프로브 금지) · 불변 규칙 1·2·3·7·8·9·10 · D10/R40(신규 의존 0).

## 1. 범위 (코드 실측 2026-12-10 — HEAD `cf52932` · 줄 번호는 작성 시점 값)

| 대상 ID(등록부/출처) | 성격 | 요지 | 현행 코드 실측(Grep 근거) |
|---|---|---|---|
| V3-16 ① (`v3.plan.md` §4 P5 · 후보①) | 결함(recall) | 3자 이상 토큰이 하나라도 있으면 2자 이하 토큰을 **조용히 버린다** — "DB 정규화"가 "정규화"만으로 매칭 | `backend/services/search_service.py:31-37` `_build_match_query`(`long_tokens`만 MATCH) · `:191-196` `search`(MATCH 문자열이 비면 LIKE 폴백) · MATCH 쿼리 2개 `:203-213`(COUNT)·`:218-238`(행 — `bm25` 정렬) |
| V3-16 ② (같음) | 결함(recall) | LIKE 폴백이 `title`·`content`만 본다(FTS는 `explanation`까지 색인) · 질의 전체를 **한 덩어리 문자열**로 일치("DB 키" = 붙어 있을 때만) | `search_service.py:138-188` `_search_like_fallback` — 패턴 `:142` `f"%{_escape_like(q.strip())}%"` · WHERE `:154`·`:170`(title OR content) · 스니펫 `:122-135` `_plain_snippet`(content → title, 질의 전체를 needle로) · FTS 색인 열 = `title, content, explanation`(`backend/alembic/versions/70c7e667765f_s9_fts_trigram_rebuild.py:55`) |
| V3-16 ③ (같음 — 원문 표기 `routers/notes.py:146`은 stage-71 이전 위치) | 결함 | 노트 검색 `q`의 `%`·`_`가 와일드카드로 동작(이스케이프 0) — "50%"·"a_b" 오일치 | `backend/services/note_service.py:139-144` `_list_notes`(`like = f"%{q}%"` → `.like(like)`) · 호출 = `list_notes` `:157-160`(`GET /api/notes`) + 휴지통 노트 목록(`inactive_only` — `routers/trash.py`) · 앱 안 LIKE 사용처는 이 2곳(검색·노트)뿐(Grep `\.like\(\| LIKE ` — `alembic`·`tests` 제외) |
| V3-17 ② (`v3.plan.md` §4 P5) | 결함(무결성) | `POST /api/attempts`가 **삭제 문서(`is_active=0`)로도 채점·기록** — attempts·오답노트·SM-2 카드가 휴지통 문서에 생긴다 | `backend/services/attempt_service.py:34-40` `_get_document_or_404`(None만 검사) · `:148-178` `submit_attempt` · 선례: `srs_service.py:131-135`(`srs/answer` — None 또는 비활성 = 404 `NOT_FOUND`) · `exam_service.py:173-177`·`applied_exam_service.py:679-683`(배치 제출 — 비활성 = 422 — 무변) |
| V3-17 ③ (같음 · R39·R12) | 보안(SSRF TOCTOU) | 호스트 검증(`getaddrinfo`)과 실제 연결(urllib이 **다시** 해석) 사이 DNS 재조회 틈 — 검증 때 공인 IP, 연결 때 사설 IP를 주는 DNS 리바인딩이면 가드 우회 | `backend/services/net_safety.py:91-107` `assert_public_host`(반환 없음) · 호출처: `web_embed_service.py:83-96`(래퍼)·`:135`(opener — 루프 밖 1회 생성)·`:144`(hop마다 검증)·`:148`(`opener.open`) · `fetch_source.py:42-52`(래퍼)·`:78`·`:87`·`:91`(URL 반입 — 같은 구조) · `fetchers/registry.py:44-49`·`:101`·`:160`(큐넷 어댑터) · 프록시 처리 0(Grep `ProxyHandler\|proxies` 0건 — urllib 기본 `ProxyHandler`가 환경 프록시를 따름) |
| V3-17 ④ (같음) | 정비(의존) | 런타임 `requirements.txt`에 테스트 도구 `pytest` 동거 + **미사용** 고정 의존 2 | `backend/requirements.txt:36` `pydantic-settings==2.14.2` · `:38` `python-dotenv==1.2.2` · `:39` `pytest==9.1.1` — 사용 실측: `dotenv\|pydantic_settings\|BaseSettings\|load_dotenv` = `*.py·*.ps1·*.bat·*.yml` 0건 · uvicorn의 `python-dotenv` 선택 의존은 `--env-file`일 때만 — 기동 스크립트 `2_StartServer.bat:60`·`Dev_StartServer.bat:59` 미사용 · 비테스트 코드의 `import pytest` 0건 · 설치 경로 3곳: CI `.github/workflows/ci.yml:31`(pip 캐시 키)·`:33`(`pip install -r backend/requirements.txt`)·`:36`(`python -m pytest -q`) · `1_Setup.bat:80`(런타임 설치)·`:87`(import 확인 — pytest 미포함) · `scripts/run-tests.ps1:35`(`import pytest` — 설치 안내 0) · `README.md:40`(개발 환경 설치 1줄) · 매뉴얼 `user-manual.html:347`(사용자 설치 1줄 — 런타임) |
| V3-17 ⑤-4 (stage-58 Opus 검토 경미 4 — archive `stage-58-security-integrity.plan.md:131`) | 결함(§3 정합·문구) | 깨진 multipart 본문 → ⓐ FastAPI `UploadFile` 경로(반입 미리보기·답지)는 프레임워크 **400** "There was an error parsing the body"(§3 코드 집합 밖 · 영어) ⓑ `parse_form_limited` 경로(변환·분할)는 422지만 **이미지 업로드 문구** "지원하지 않는 요청 형식입니다(multipart/form-data만 허용)"(multipart를 보냈는데 "multipart만 허용") | ⓐ `backend/routers/imports.py:38-46`(`/preview` — `UploadFile` 2)·`:121-128`(`/answer-key`) → `main.py:243-251` `http_exception_handler`(404 외 = `VALIDATION_ERROR` · 상태 코드는 그대로 400) · ⓑ `backend/services/upload_service.py:84-109` `parse_form_limited`(`:108-109` `MultiPartException` → `_BAD_FORMAT_MESSAGE` `:28` · `detail={"content_type": None}`) · 호출 = `routers/convert.py:47`·`routers/split.py:50` · 앱 코드의 의도적 400 = 0건(Grep `400\|HTTP_400` — `routers/`·`services/`·`main.py`) |
| V3-17 ⑤-5 (stage-58 경미 5) | 보안(자원 상한) | `parse_form_limited`의 **urlencoded 본문은 상한 밖** — `request.form()`이 본문 전체를 읽는다(R49 "새 업로드 지점은 상한 동반"의 빈틈) | `upload_service.py:88-90`(multipart가 아니면 `return await request.form()`) · 도달 조건 = `convert.py:44-47`·`split.py:47-50`의 `application/x-www-form-urlencoded` 분기(실 프론트는 multipart·JSON만 보냄 — 조작 요청 경로) |

기존 테스트(회귀 기준선 — 무수정 통과 대상): `backend/tests/test_search_snippet.py`(19건 · 통합 `:111-152` 임시 DB + trigram 가상 테이블 픽스처) · `test_core_api_smoke.py:17-18`(검색 쿼리 수 상한 각 2)·`:25`(`POST /api/attempts` 상한 10) · `test_note_service_characterization.py` · `test_web_embed_service.py`(`:60-65` `urllib.request.build_opener` 페이크 치환 · `:184`·`:202` `example.com` 실 DNS 조회) · `test_convert_split_characterization.py:662-729`(URL 다운로드 — `build_opener` 페이크 · `:718` `net_safety.assert_public_host` 몽키패치) · `test_security_guards.py:224-285`(업로드 상한 3경로 · `parse_form_limited`·`read_upload_limited`).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · 사용자 확정 대기 0)

### A. 검색 recall — 토큰 전부 AND · 3자 이상 = FTS MATCH · 2자 이하 = LIKE 후필터 (V3-16 ①②)

- **토큰화 무변**: `q.strip()`을 공백으로 나눈 비지 않은 토큰. **토큰이 0개면 `([], 0)`**(쿼리 0 — 종전 공백 질의는 `"%%"` 패턴으로 전 문서를 돌려줬다 · 의도된 변경 A-4).
- **의미 = 모든 토큰이 문서의 `title`·`content`·`explanation` 중 어딘가에 들어 있다(토큰 간 AND)**. 검사 열 = FTS 색인 열과 **정확히 같은 3열** — `answer`·`explanation_extra`는 어느 경로에서도 보지 않는다(불변 규칙 1 · §4.9 "answer 미인덱싱").
- **경로 1 — 3자 이상 토큰 ≥ 1개**: MATCH 문자열 = 3자 이상 토큰만(종전 `_build_match_query` 그대로) + **2자 이하 토큰마다** WHERE에 `AND (d.title LIKE :s{i} ESCAPE '\' OR d.content LIKE :s{i} ESCAPE '\' OR d.explanation LIKE :s{i} ESCAPE '\')` 가산(`:s{i}` = `%{이스케이프(토큰)}%`). **COUNT 쿼리와 행 쿼리 둘 다**에 같은 절 — `total`과 `items`가 같은 집합. 정렬 `bm25`·`SNIPPET_TOKENS`·스니펫 선택(본문 > 해설 > 제목) 무변 — 하이라이트는 MATCH 토큰에만 붙는다(2자 토큰 미하이라이트 = 수용 — trigram `snippet()`의 한계 · §4.9 `[S62]` 규칙 무변).
- **경로 2 — 전 토큰 2자 이하(LIKE 폴백)**: 토큰마다 위와 같은 3열 OR 절을 **AND로 연결**(종전 = 질의 전체 한 덩어리 · title/content만 — 의도된 변경 A-2·A-3). 정렬 `d.id DESC`(최신순) 무변.
- **LIKE 폴백 스니펫**(`_plain_snippet` 개정): 원천 필드 = **본문 → 해설 → 제목 순으로 토큰이 처음 나오는 필드**(FTS 경로의 본문 > 해설 > 제목과 같은 우선순위) · 그 필드에서 가장 앞에 나오는 토큰 위치 기준 좌우 `LIKE_SNIPPET_WINDOW` 발췌 · 어느 필드에도 없으면(이론상 불가 — 방어) 종전처럼 본문(없으면 제목) 앞 120자. 하이라이트 0 · `clean_snippet` 통과 무변.
- **쿼리 수 무변**: 두 경로 모두 COUNT 1 + 행 1(총 0이면 1) — `test_core_api_smoke.py:17-18` 상한 2 유지. 후필터를 파이썬 쪽 반복 조회로 구현하지 않는다(같은 SQL의 WHERE).
- **이스케이프 헬퍼**: `search_service._escape_like`를 공개 이름 **`escape_like`**로 바꾸고(같은 파일 · 본문 무변) §2 B가 재사용한다. 새 모듈 신설 0.
- **근거**: "DB 정규화"는 사용자가 두 낱말을 모두 원한 질의다 — 2자 토큰을 버리면 결과가 넓어져 엉뚱한 문서가 섞이고, 그렇다고 결과를 0으로 만들면 trigram 이전보다 나빠진다. 후필터 LIKE는 MATCH로 이미 좁힌 집합 위에서만 돌아 비용이 작다(문서 수 수천 규모 · 개인용). 경로 2의 한 덩어리 일치는 "DB 키"처럼 낱말 순서·인접을 강요해 경로 1과 의미가 어긋난다 — 두 경로를 "토큰 AND"로 통일한다.

### B. 노트 검색 — `%`·`_`·`\`는 글자 그대로 (V3-16 ③)

- `note_service._list_notes` `:139-144`: `like = f"%{escape_like(q)}%"` · `models.Note.title.like(like, escape="\\")` · `models.Note.content.like(like, escape="\\")`.
- **의미는 종전 그대로** — 질의 전체 한 덩어리 부분 일치(토큰화 안 함 — §4.28 ④ "LIKE 부분 일치" 계약 · notes는 FTS 미색인 · 토큰 AND 확장은 YAGNI). 바뀌는 것은 와일드카드 오일치 제거뿐. 휴지통 노트 목록(`inactive_only`)도 같은 함수라 함께 적용된다(의도).

### C. 삭제 문서로 답안 제출 = 404 `NOT_FOUND` (V3-17 ②)

- `attempt_service._get_document_or_404` `:34-40`의 조건을 `document is None or not document.is_active`로 — **404 `NOT_FOUND` "문서를 찾을 수 없습니다" · `detail={"document_id": …}`**(메시지·detail 종전 부재 경로와 동일 · 호출처는 `submit_attempt` 1곳뿐 — Grep).
- **코드 선택 근거(§3 기존 규약 안에서)**: 단건 문서 동작 엔드포인트의 선례 `srs/answer`(`srs_service.py:131-135`)가 "없음 또는 비활성 = 404"다 — 소프트 삭제 문서는 기본 조회에서 "없는 것"으로 취급(§3 소프트 삭제 규약). 배치 제출(`exam`·`applied_exam`)의 422는 "요청 묶음 안 항목 검증"이라 성격이 달라 무변.
- **트랜잭션**: 검사는 `try` 블록(`:157`) **앞** — 쓰기 0으로 거부(불변 규칙 2의 "한 트랜잭션"은 성립한 제출에만 해당 · 거부 시 attempts·오답노트·SM-2 어느 것도 생기지 않음). 조회 수 증가 0(`db.get` 1회 그대로 — 상한 10 무변).
- **프론트 0**: 퀴즈·학습·복습의 제출 실패 처리 무변 — 세션 도중 문서를 지운 드문 경우 `QuizRun.tsx:323-339`·`Study.tsx:346-357`·`:947-952`는 실패를 조용히 넘긴다(종전 네트워크 실패와 같은 표면 · `Review.tsx:171`은 메시지 표시). 제출 실패 표면 일원화 = **V3-09**(D-V3 토스트 결정 선행 — §4).

### D. 아웃바운드 연결 = 검증한 주소로만 (V3-17 ③)

- **`net_safety.assert_public_host(host) -> list[str]`**: 검증 규칙 무변(해석된 **모든** 주소가 공개 대역이어야 통과 · 실패 예외 2종 무변) + **검증을 통과한 주소 목록을 반환**(중복 제거 · `getaddrinfo` 순서 유지). 반환값을 쓰지 않는 기존 호출처(`fetchers/registry.py:46`)는 무변.
- **신규 `net_safety.pinned_opener(addrs) -> urllib.request.OpenerDirector`**: `urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirectHandler(), <고정 HTTP 핸들러>, <고정 HTTPS 핸들러>)`.
  - 고정 핸들러 = `urllib.request.HTTPHandler`·`HTTPSHandler` 하위 클래스 — 연결 클래스(`http.client.HTTPConnection`·`HTTPSConnection` 하위)의 `connect()`가 **이름 해석 없이** `addrs`를 순서대로 `socket.create_connection((addr, port), timeout, source_address)` 시도(첫 성공 사용 · 전부 실패면 마지막 오류 — 종전 `create_connection`의 다중 주소 시도와 같은 체감).
  - HTTPS: 연결된 소켓을 `ssl_context().wrap_socket(sock, server_hostname=<URL의 호스트명>)` — **SNI·인증서 호스트명 검증은 원래 호스트명 기준**(IP로 바꾸지 않는다) · `Host` 헤더 = urllib이 URL에서 만드는 값 그대로.
  - **`ProxyHandler({})` = 직접 연결만**(의도된 변경 D-3): 프록시를 거치면 프록시가 다시 이름을 해석해 IP 고정이 무의미해지고, 내부망 주소로 가는 프록시 경로가 열린다(R12). 현행 코드는 프록시를 의식한 적이 없다(Grep 0) — 개인 홈 네트워크 전제.
- **적용 2곳 — 사용자가 URL을 지정하는 경로**: `web_embed_service.fetch_preview`(링크 프리뷰 · §4.30) · `fetch_source._download_source_url`(URL 반입 · §4.11 F35-1 · §4.18). 각 hop마다 `addrs = _assert_public_host(host)` → `opener = net_safety.pinned_opener(addrs)` → `opener.open(...)`(루프 밖 opener 1회 생성 → **hop마다 생성**으로). 래퍼 `_assert_public_host`는 예외 변환 무변 + 목록 반환. 리다이렉트 매 hop 재검증·최대 5회·타임아웃·본문 상한·content-type 규칙 전부 무변.
- **`fetchers/registry.py`(큐넷 어댑터) 무변**: 사용자 지정 URL이 아니라 코드 고정 공개 호스트 — 같은 틈이 이론상 있으나 공격자가 해석 결과를 고를 수 없다. 필요해지면 같은 프리미티브로 2줄 교체(§4).
- **테스트 패치 지점 보존**: opener 생성은 여전히 `urllib.request.build_opener` 호출 1곳을 거친다(`pinned_opener` 안) → `test_web_embed_service.py:60-65`·`test_convert_split_characterization.py:662-671`의 페이크 치환이 그대로 먹는다 · `net_safety.assert_public_host` 몽키패치(`:718`)도 그대로 먹는다(래퍼가 같은 이름을 부름). **기존 테스트 무수정 통과가 DoD**.
- 신규 의존 0(표준 라이브러리 `http.client`·`socket`·`ssl`·`functools`만).

### E. 의존 분리 — 런타임 / 개발 (V3-17 ④)

- `backend/requirements.txt`에서 **3줄 삭제**: `pydantic-settings==2.14.2`(`:36`) · `python-dotenv==1.2.2`(`:38`) · `pytest==9.1.1`(`:39`). 사용 실측 근거 = §1 표(작성 시점 Grep 0건 — 착수 시 B-0에서 재확인). 다른 줄 무변(전이 의존 정리는 하지 않는다 — §4).
- **신규 `backend/requirements-dev.txt`**: 머리 주석 1~2줄("테스트·개발 도구 — 런타임은 requirements.txt") + `-r requirements.txt` + `pytest==9.1.1`(버전 무변).
- **CI**(`.github/workflows/ci.yml`): 설치 `:33` → `python -m pip install -r backend/requirements-dev.txt` · pip 캐시 키 `:31` → 두 파일(`backend/requirements.txt`·`backend/requirements-dev.txt` — 여러 줄 값) · 잡 id·이름·step 순서 무변(필수 체크 이름 보존 — 파일 머리 주석 규칙).
- **`scripts/run-tests.ps1`**: pytest 실행 전 `import pytest` 가능 여부 1회 확인 → 없으면 **ASCII 1줄** 안내(`pytest is not installed. Run: python-embed\python.exe -m pip install -r backend\requirements-dev.txt`) 후 `exit 2`(기존 "embedded python not found" 분기와 같은 종료 코드 · 파일 머리의 ASCII 전용 규칙 준수). 성공 경로 출력·요약 필터 무변.
- **`1_Setup.bat` 무변**(사용자 설치 = 런타임만 — dev 분리의 목적). 이미 설치된 임베디드 파이썬의 `pytest`·`python-dotenv`·`pydantic-settings`는 pip가 지우지 않는다 → 로컬 `run-tests.ps1`은 그대로 동작(제거는 사용자 선택 — §4).
- **`README.md:40`** 개발 환경 절에 1줄: `pip install -r requirements-dev.txt   # 테스트(pytest)까지 — 런타임만이면 requirements.txt`. 매뉴얼(`user-manual.html:347`) = 사용자 설치라 무변.
- 라이선스: 추가 0 · 삭제 2(BSD-3·MIT) — D10/R40 무관.

### F. 본문 해석 실패 = 422 `bad_body` · urlencoded 본문 상한 64KB (V3-17 ⑤ — stage-58 경미 4·5)

- **공용 문구 1개**: `exceptions.py`에 상수 `BAD_BODY_MESSAGE = "요청 본문을 해석할 수 없습니다(전송 형식 오류) — 다시 시도해 주세요"`. reason = **`bad_body`**.
- **⑤-4 ⓐ 프레임워크 400 → 422**: `main.py` `http_exception_handler`(`:243-251`)에서 `exc.status_code == 400`이면 **HTTP 422 · `VALIDATION_ERROR` · `BAD_BODY_MESSAGE` · `detail={"reason": "bad_body"}`**(원문 영어 detail은 응답에 싣지 않는다 — §3 "message는 한국어 사람 말"). 근거: §3 코드 집합(422/404/409/500 + 정의된 예외 403·502)에 400이 없고, 앱 코드가 의도적으로 400을 내는 곳은 0건(§1 Grep) — 400은 FastAPI 본문 해석 실패에서만 온다. 그 외 상태 코드 매핑 무변(404 → `NOT_FOUND` · 403 등은 그대로).
- **⑤-4 ⓑ 변환·분할 경로 문구**: `upload_service.parse_form_limited` `:108-109`의 `MultiPartException` → `ValidationAppError(BAD_BODY_MESSAGE, detail={"reason": "bad_body"})`(422 무변 · 이미지 문구·`content_type: None` 제거). **이미지 업로드 경로(`_read_single_file_field` `:142-143` · `handle_upload` `:179`)는 무변** — §4.27 계약 문구("multipart/form-data만 허용")가 그 경로에선 맞는 말(다른 형식 거부와 공유).
- **⑤-5 urlencoded 상한**: `parse_form_limited`의 multipart 아닌 분기(`:89-90`)를 — 상수 **`MAX_FORM_BODY_BYTES = 64 * 1024`**(`upload_service.py` · 이 분기가 실어 나르는 값은 `url`·`engine`·`model`·`category_path` 문자열뿐 — 64KB면 충분) · ① `Content-Length`가 상한 초과면 읽기 전 거부 ② 본문은 누적 바이트가 상한을 넘는 순간 중단하는 비동기 래퍼 스트림으로 `starlette.formparsers.FormParser(request.headers, <래퍼>).parse()`(멀티파트의 `_SizeLimitedMultiPartParser`와 같은 "스트리밍 중 조기 차단" 원칙 · 공개 API만 — `request._body` 등 비공개 속성 금지). 초과 = **422 `VALIDATION_ERROR` · "요청 본문이 너무 큽니다(64KB 이하)" · `detail={"reason": "body_too_large"}`**(multipart 파일 상한의 `upload_too_large`와 구분 — 파일이 아니다).
- **하지 않는다**: JSON 본문 상한(변환·분할의 JSON 분기 포함 — 모든 FastAPI JSON 엔드포인트와 같은 조건 · stage-58 "전역 본문 크기 미들웨어 0" 결정 유지 — §4).
- 프론트 0: `client.ts`는 `code`로 분기하지 않고 `message`를 렌더(§3) · `upload_too_large`·`bad_body`를 reason으로 분기하는 소비처 0(Grep `reason ===` — 무관 5건).

### G. 검증 규약 — 회귀 테스트를 이미 테스트가 있는 영역에 추가한다

- 불변 규칙 7(필수 = `sm2.py`뿐)은 그대로다. 다만 이 stage가 바꾸는 6영역은 **이미 pytest가 있고 CI가 매 PR 실행**한다(§1 마지막 문단) → 바뀐 동작마다 **새 동작 단언 테스트를 추가**한다(실행 스모크로 갈음하지 않는다 — 다음 리팩토링 때 회귀를 잡는 유일한 장치). **기존 테스트는 무수정 통과**(수정이 필요하면 착수 중단 후 §7에 사유 기록 — 의도된 변경 목록 §2 H 밖의 동작 변화 신호).
- 신규 파일 2: `backend/tests/test_search_recall.py`(검색 — `test_search_snippet.py:111-152`의 임시 DB + trigram 가상 테이블 구성을 같은 방식으로) · `backend/tests/test_net_pinning.py`(net_safety 고정 연결). 나머지는 기존 파일에 가산: 노트 = `test_note_service_characterization.py` · 답안 = `test_core_api_smoke.py`(또는 같은 픽스처를 쓰는 새 테스트 함수) · 업로드·본문 = `test_security_guards.py`.
- **외부 네트워크 금지**(새 테스트): 고정 연결 실연결 검증은 **테스트 안 스레드 `http.server`(127.0.0.1 · 포트 0 · 테스트 끝에 `shutdown`)** 로 하고 `assert_public_host`를 몽키패치해 임의 호스트명 → `["127.0.0.1"]`을 돌려주게 한다(가드 우회는 테스트 안에서만). HTTPS는 `socket.create_connection`·`SSLContext.wrap_socket`을 몽키패치해 인자(주소·`server_hostname`)만 단언. uvicorn·vite 구동 0(서버 구동 금지 규칙 — 테스트 내 표준 라이브러리 수신 소켓은 해당 없음).

### H. 의도된 변경 (동작이 바뀌는 것 — 전부)

| # | 경로 | 종전 | 이후 |
|---|---|---|---|
| A-1 | `GET /api/search` 혼합 질의 | 2자 토큰 무시 | 2자 토큰도 AND 조건(3열 LIKE) — 결과가 **줄어들 수 있다**(더 정확) · `total` 동일 집합 |
| A-2 | `GET /api/search` 2자 이하만 | 질의 전체 한 덩어리 · title/content | 토큰별 AND · title/content/explanation |
| A-3 | 같은 경로 스니펫 | content → title | content → explanation → title(토큰이 처음 나오는 필드) |
| A-4 | 공백뿐인 `q` | 전 문서(`%%`) | 빈 결과 |
| B-1 | `GET /api/notes?q=`·휴지통 노트 | `%`·`_` 와일드카드 | 글자 그대로 |
| C-1 | `POST /api/attempts` 비활성 문서 | 200 + 기록 | 404 `NOT_FOUND` · 쓰기 0 |
| D-1 | 링크 프리뷰·URL 반입 연결 | 연결 시 이름 재해석 | 검증한 주소로만 연결(SNI·인증서 = 호스트명) |
| D-2 | 같은 경로 opener | 요청당 1회 생성 | hop당 1회 생성 |
| D-3 | 같은 경로 프록시 | 환경 프록시를 따름 | 직접 연결만 |
| E-1 | 설치 | 런타임에 pytest·미사용 2 | 런타임 / dev 분리 · 미사용 2 제거 |
| F-1 | 깨진 multipart(반입 미리보기·답지) | 400 영어 | 422 `bad_body` 한국어 |
| F-2 | 깨진 multipart(변환·분할) | 422 이미지 문구 | 422 `bad_body` |
| F-3 | urlencoded 본문(변환·분할) | 상한 없음 | 64KB · 422 `body_too_large` |

## 3. 체크리스트

### 묶음 B — 백엔드 (backend-dev · Sonnet)

- [x] B-0 착수 실측: §1 줄 번호 재확인 · `dotenv|pydantic_settings|BaseSettings|load_dotenv` 0건 재확인(전 저장소 `*.py·*.ps1·*.bat·*.yml·*.toml·*.cfg`) · starlette `FormParser(headers, stream).parse()` 시그니처와 FastAPI 본문 해석 실패의 400 발생을 설치본에서 확인(버전 `requirements.txt` 고정값) — 어긋나면 §7에 기록 후 같은 의미로 적응
- [x] B-1 `services/search_service.py`: `_escape_like` → `escape_like`(공개 · 본문 무변) · 토큰화 헬퍼(긴/짧은 토큰 분리) · 경로 1의 2자 토큰 후필터(COUNT·행 쿼리 둘 다) · 경로 2 토큰별 AND + `explanation` · `_plain_snippet` 원천 필드 규칙 · 토큰 0개 = 빈 결과(§2 A) · 모듈 docstring의 "전 토큰이 2자 이하면 title/content LIKE로 폴백" 문장을 `[S74]` 규칙으로 갱신
- [x] B-2 `services/note_service.py:139-144`: `escape_like` import · `.like(…, escape="\\")` 2곳(§2 B)
- [x] B-3 `services/attempt_service.py:34-40`: 비활성 문서도 404(§2 C) · 함수 docstring 1줄(`[S74]` — `srs/answer` 선례)
- [x] B-4 `services/net_safety.py`: `assert_public_host` 반환값(검증 주소 목록) · 고정 연결 클래스 2 + 핸들러 2 + `pinned_opener(addrs)`(§2 D) · 모듈 docstring에 "검증한 주소로만 연결(`[S74]`)" 1줄
- [x] B-5 `services/web_embed_service.py`·`services/fetch_source.py`: 래퍼가 목록 반환 · hop마다 `pinned_opener(addrs)` · 루프 밖 opener 생성 제거 · 그 외 diff 0(§2 D)
- [x] B-6 `exceptions.py` `BAD_BODY_MESSAGE` · `main.py` `http_exception_handler` 400 → 422 `bad_body`(§2 F ⓐ) · `services/upload_service.py` `parse_form_limited` — `MultiPartException` 문구·reason 교체(ⓑ) + urlencoded 분기 64KB 상한(⑤-5) · 이미지 경로 diff 0
- [x] B-7 의존: `backend/requirements.txt` 3줄 삭제 · `backend/requirements-dev.txt` 신설 · `.github/workflows/ci.yml` 설치·캐시 키 · `scripts/run-tests.ps1` pytest 부재 안내(ASCII) · `README.md:40` 1줄(§2 E)
- [x] B-8 테스트 가산(§2 G) — 최소 단언:
  - 검색(`test_search_recall.py`): ① "DB 정규화" — 본문에 "정규화"만 있는 문서 제외 · 둘 다 있는 문서 포함 · `total` = `len(items)` ② 2자 토큰이 **해설에만** 있어도 매칭 ③ 2자 이하만("DB 키") — 떨어져 있어도 매칭 · 한쪽만 있으면 제외 ④ LIKE 폴백이 해설에서 매칭 + 스니펫이 해설 발췌 ⑤ `%`·`_` 토큰이 와일드카드로 동작하지 않음 ⑥ `answer`에만 있는 2자 토큰은 매칭 0(불변 규칙 1) ⑦ 비활성 문서 제외 무변 ⑧ 공백 질의 = 빈 결과
  - 노트(`test_note_service_characterization.py` 가산): `q="50%"`가 "500"을 매칭하지 않음 · `q="a_b"`가 "axb"를 매칭하지 않음 · 글자 그대로 포함 문서는 매칭
  - 답안: 비활성 문서 `POST /api/attempts` = 404 `NOT_FOUND` + `attempts`·`review_notes`·`srs_cards` 행 수 전후 동일 · 활성 문서 경로 무변
  - 고정 연결(`test_net_pinning.py`): ① `assert_public_host`가 검증 주소 목록 반환 · 차단 대역 섞이면 종전 예외 ② 스레드 `http.server` + 몽키패치된 해석 → `fetch_preview("http://pinned.test:<port>/")`가 고정 주소로 연결되고 `Host` 헤더 = `pinned.test:<port>` ③ **리바인딩 재현**: 해석 함수가 1회차 공개 주소·2회차 `127.0.0.1`을 돌려주게 해도 연결은 1회차 주소로만(해석 호출 횟수 = hop당 1) ④ HTTPS 연결이 `server_hostname=<호스트명>`으로 감싼다 ⑤ opener에 프록시가 끼지 않는다(환경변수 `HTTP_PROXY` 설정 상태에서도 직접 연결)
  - 업로드·본문(`test_security_guards.py` 가산): 깨진 multipart → `/api/import/preview`·`/api/import/answer-key`·`/api/convert`·`/api/import/split` 전부 422 `bad_body` · 이미지 업로드 깨진 본문은 종전 문구 그대로 · urlencoded 64KB+1 → 422 `body_too_large`(Content-Length 있음·없음(청크 전송) 2경우) · 64KB 이하 urlencoded `url` 필드는 종전처럼 통과(변환 잡 시작은 페이크/몽키패치로 — 실제 다운로드 0)

### 묶음 F — 프론트

- 해당 없음(프론트 0 — §2 C·F). `frontend/**` diff 0이 DoD.

### 묶음 V — 검증

- [x] V-1 `powershell -ExecutionPolicy Bypass -File scripts/run-tests.ps1` 전체 통과 — 전후 passed 수 §7 기록 · 기존 테스트 무수정(diff 0 — 가산 함수·신규 파일만)
- [x] V-2 `scripts/invariant-scan.ps1` PASS(기준선 갱신 0 목표 — 갱신이 필요하면 사유 §7)
- [x] V-3 의존 분리 확인: 깨끗한 가상환경(임시 디렉터리 · 저장소 밖)에 `requirements.txt`만 설치 → `python -c "import main"`(backend/ 에서 — 앱 import 성공) · `pip check` 충돌 0 · `requirements-dev.txt` 설치 → `python -m pytest -q` 실행 가능 · 끝나면 가상환경 삭제. 불가 환경이면 CI 결과로 갈음하고 §7에 명기
- [x] V-4 `run-tests.ps1` pytest 부재 분기: 코드 판독 + (가능하면) `pytest`가 없는 파이썬 경로로 분기 문자열 확인 — 임베디드 파이썬에서 실제 제거 실험 금지(사용자 환경 변경)
- [x] V-5 **사후 실측 통과(2026-12-11 — 대체 호스트 `https://pypi.org/` · §7.2)** · 발행 당시 생략(샌드박스 DNS 불가 — §5 사용자 확인 10번으로 이관 · 검토자가 로컬 자체 서명 TLS로 SNI·인증서·호스트명 검증 대체 실측) (선택 · 네트워크 필요) 고정 연결 실호출 1회: 프로세스 안에서 `web_embed_service.fetch_preview("https://example.com/")` → 제목 추출 성공(실 TLS + SNI 경로) — 불가하면 생략하고 §5 사용자 확인으로 넘김
- [x] V-6 CI 2잡 통과(PR) — `backend` 잡이 `requirements-dev.txt`로 설치해 pytest 실행
- [x] V-7 `stage-reviewer`(Opus) 검토 — 특히 ① 검색 후필터가 COUNT·행 쿼리 양쪽에 같은 절인지 · `answer` 미검사 ② 고정 연결의 SNI·인증서 검증이 호스트명 기준인지 · 해석이 hop당 1회인지 ③ 400 매핑이 다른 상태 코드를 건드리지 않는지 ④ urlencoded 상한이 스트리밍 중 차단인지(전체 버퍼 후 측정 아님)

### 묶음 D — 문서

- [x] D-1 설계: `.api.md` `[S74]` 블록 6곳(§4.3 · §4.5 · §4.9 · §4.12 포인터 · §4.28 ④ · §4.30 ②)과 색인 `.design.md` §3 `[S74]` 1줄의 "편성 — 착수 전" → "구현 실측 확정(날짜)" + 편차 기록 · 색인 머리말 판번 +1(머리말 회전 의무 — 넘치는 가장 오래된 줄은 `docs/04-archive/design-changelog.md` 맨 위로 원문 이동)
- [x] D-2 매뉴얼 `docs/manual/user-manual.html:1833` "짧은 검색어(2자 이하)도 결과가 나옵니다" 뒤에 1구: "여러 낱말을 띄어 쓰면(예: "DB 정규화") 모든 낱말이 들어 있는 문서만 나옵니다 — 짧은 낱말도 빠지지 않습니다(해설 속 글자도 찾습니다)." · 그 외 매뉴얼 무변(오류 문구·의존은 사용자 표면 아님)
- [x] D-3 §7 완료 기록 · 체크박스 `[x]` 갱신(불변 규칙 10)

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **V3-15 조회 성능**(DDL · 인덱스 · N+1 · 쿼리 수 상한 하향) — 별도 편성(핵심/사소 판정은 그때). 이 stage는 쿼리 수 상한을 **바꾸지 않는다**(검색 2 · 답안 10 그대로).
- **V3-17 잔여**: ① 백업 복원 후 재시작 유도 UX(후보② — 화면 표면 · `backlog.md` "후보② 복원-재시작" 행 그대로 미배정) ② katex 메이저 갱신 검토(`@blocknote/math-block` 고정과 충돌 — R33 · 프론트 의존) — 둘 다 다음 V3-P5 편성 몫.
- `preview_store` `fullmatch`(FB-40ⓒ) — stage-71 완료분 · 손대지 않는다.
- **동승 비편성**: FB-57(잡 계열 잔여) · FB-58 ⓐⓒⓓⓔ · FB-59 · FB-60 ⓓⓔⓕ · FB-39/D-V1 — 각 행 조건 그대로.
- 검색: trigram 토크나이저 교체·FTS 색인 열 변경·`answer`/`explanation_extra` 검색·2자 토큰 하이라이트·정렬 변경·노트 FTS(“노트-FTS·인쇄” 행 — 이월)·노트 검색 토큰화.
- 제출 실패 표면(퀴즈·학습 제출 실패 시 안내 0 — `QuizRun.tsx:323-339` 등) — **V3-09**(D-V3 토스트 결정 선행). 이 stage의 404는 기존 실패 경로를 탄다.
- `study_service._get_document_or_404`(`study_service.py:22-28` — 개념 진도 완료 표시도 비활성 문서를 받음) — 답안 제출이 아니라 진도 표시라 범위 밖 · 완료 시 §7 "범위 밖 발견"으로 기록 → `/backlog` 등재 판단.
- 편성 중 관찰(미검증 — 코드 판독): `routers/convert.py:59-60`·`routers/split.py:57-58`의 JSON 분기 `await request.json()`은 깨진 JSON에서 `JSONDecodeError`가 잡히지 않아 500으로 보일 수 있다 — 이 stage는 고치지 않는다(urlencoded·multipart만) · 구현 중 실측해 §7 "범위 밖 발견"으로 기록 → `/backlog` 등재 판단.
- `fetchers/registry.py`(큐넷 어댑터)의 고정 연결 적용 · 이미지 업로드 경로(§4.27) 문구·상한 · JSON 본문 상한·전역 본문 크기 미들웨어(stage-58 결정 유지).
- 의존: 전이 의존 정리(`colorama`·`watchfiles`·`websockets`·`httptools` 등 — 실측 별도) · pytest 전이 의존 고정 · `1_Setup.bat` 수정 · 사용자 임베디드 파이썬에서 패키지 제거.
- 프론트·화면·`frontend/dist`·settings 키·DDL·Alembic·신규 엔드포인트·응답 스키마 — 0.
- 범위 밖 발견은 이 문서에 구현을 추가하지 않고 `/backlog`로 새 FB 등재.

## 5. DoD

**실행 검증**

1. **V3-16 ①**: `test_search_recall.py` ①②⑦ 통과 · 코드 판독 — 2자 토큰 후필터 절이 COUNT·행 쿼리 둘 다에 있고 검사 열이 `title`·`content`·`explanation` 3개뿐(`answer` 0 — 단언 ⑥).
2. **V3-16 ②**: 단언 ③④⑧ 통과 · LIKE 폴백 WHERE에 `explanation` 포함 · 스니펫 원천 필드 규칙(§2 A).
3. **V3-16 ③**: 노트 단언 통과 · `note_service.py`의 `.like(` 2곳 모두 `escape=` 동반(Grep).
4. **V3-17 ②**: 비활성 문서 제출 404 + 쓰기 0 단언 통과 · 활성 문서 `POST /api/attempts` 기존 스모크 무변(쿼리 상한 10 그대로).
5. **V3-17 ③**: `test_net_pinning.py` ①~⑤ 통과(리바인딩 재현 ③ 포함) · `test_web_embed_service.py`·`test_convert_split_characterization.py` **무수정 통과** · `web_embed_service.py`·`fetch_source.py`의 `opener.open` 직전에 `pinned_opener(…)` 생성(Grep).
6. **V3-17 ④**: `requirements.txt`에 `pytest`·`python-dotenv`·`pydantic-settings` 0건 · `requirements-dev.txt` = `-r requirements.txt` + `pytest==9.1.1` · CI `backend` 잡이 dev 파일로 설치·통과 · V-3 결과(또는 CI 갈음 명기).
7. **V3-17 ⑤**: 업로드·본문 단언 통과(4경로 `bad_body` · 이미지 경로 무변 · urlencoded 2경우 `body_too_large` · 이하 통과) · `main.py` 핸들러에서 400 외 상태 매핑 diff 0.
8. 전체: `run-tests.ps1` 전체 통과(기존 테스트 diff 0) · `invariant-scan.ps1` PASS · CI 2잡 통과 · `frontend/**`·`alembic/**`·`models.py`·`schemas/**` diff 0 · 신규 엔드포인트 0(`/openapi.json` 경로 수 무변 — 가능하면 전후 비교).

**사용자 확인**(비차단 — 발행 뒤 확인 가능)

9. 실제 DB에서 검색 "(2자 낱말) (3자 이상 낱말)" 1회(예: "DB 정규화") — 두 낱말이 모두 든 문서만 나온다. 이상 시 FB 등재.
10. 노트 편집기에서 웹 임베드 카드 [메타 새로고침](또는 새 링크 붙여넣기) 1회 — 제목·썸네일이 종전처럼 채워진다(실 TLS 경로 — V-5를 생략했다면 필수 확인 항목). 실패 시 FB 등재(프록시 환경이면 D-3 의도된 변경과 대조).

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.09.3(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정 · 규약 ②) — 사용자 말로: "검색에서 띄어 쓴 짧은 낱말(예: 'DB 정규화'의 'DB')도 조건에 들어간다(종전: 무시)" · "짧은 낱말만으로 찾을 때 해설 속 글자도 찾는다" · "노트 검색에서 `%`·`_`를 글자 그대로 찾는다" · (내부) 삭제 문서 답안 기록 차단 · 링크 미리보기·URL 반입의 연결 주소 고정 · 의존 정리 · 오류 응답 정합.
2. 발행 시(release PR): `VERSION` = `2.09.3` · tag · `CLAUDE.md` 머리 버전 줄 1곳 · 이 문서를 `docs/04-archive/stages/`로 `git mv`(이동만).
3. `docs/01-plan/stage-index.md` 74행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **V3-P5 행**: 종결하지 않는다(V3-15·V3-17 잔여) — 상태 `미편성`으로 되돌리고 비고를 "16 완료(stage-74 · 날짜) · 17 일부 완료(②③④⑤ · stage-74) · 15 · 17 잔여(후보② 복원 재시작 UX · katex 검토)"로 · **"후보① FTS-recall" 행 = §4 종결 이동**(`종결(stage-74 · 날짜)`) · "후보② 복원-재시작" 행 무변 · 경과 서사 추기 금지 · `scripts/backlog-scan.ps1` PASS 확인.
5. 출처 추기 — `v3.plan.md` §4 **V3-16 끝에 `← 완료(날짜): stage-74`** · **V3-17 끝에 `← 일부 완료(날짜): stage-74 — ②③④⑤ · 잔여 = 후보②·katex`** · §6 매핑 표의 "검색 2자 토큰 누락 …" 행·"삭제 문서 답안 제출 · DNS 재조회 …" 행 처분 칸에 같은 표기 · **마스터 §14 "v1.x 후보" 주석 ①** 끝에 `← 종결(날짜): stage-74(V3-16)` 추기 + 마스터 머리말 판번 +1(머리말 회전 의무 — 넘치는 가장 오래된 줄은 `docs/04-archive/plan-changelog.md` 맨 위로 원문 이동).
6. 설계 = §3 D-1 · 매뉴얼 = §3 D-2 · R 행 = 무변(R49·R39 감시 그대로 — 종결 판정 대상 아님).
7. 다음 = `backlog.md`에서 고른다(V3-P3 잔여 09~11은 결정 D-V1·D-V3 선행 — `/stage-status` 뒤 `/stage-plan`).

## 7. 완료 기록

### 7.1 구현·검토 (2026-12-10)

- 구현 = `backend-dev`(Sonnet) 2개 병렬 — 묶음 A(B-0·B-1·B-2·B-3·B-6·B-7·B-8 해당분 · 커밋 `983250a`) · 묶음 D(B-4·B-5·B-8 고정 연결 · 커밋 `f96606c`). 문서 D-1·D-2·D-3 = 메인. 파일 겹침 0.
- 검토 = `stage-reviewer`(Opus) **조건부 통과 — 치명 0 · 중요 0 · 경미 2**(→ §7.3 FB-61 ⓐⓑ · 처분은 사용자). V-7 중점 4건 확인: ① `like_where`가 COUNT·행 쿼리에 같은 문자열 + 같은 `params` · 검사 열 3개(`answer`·`explanation_extra` 0) · 바인드 이름 `s{i}` 충돌 0 ② SNI·인증서 = 호스트명(로컬 자체 서명 TLS 실측 — 미신뢰 `CERTIFICATE_VERIFY_FAILED` · 이름 불일치 `Hostname mismatch` · 서버 수신 SNI = 호스트명 3/3) · `ssl_context()` = `check_hostname=True`·`CERT_REQUIRED` · 해석 hop당 1회(302 리다이렉트 실측 `['first.test','second.test']`) · 소켓 누수 0 ③ `main.py`는 400 분기 앞 삽입뿐(404·405 실호출 무변) ④ urlencoded 상한 = 스트리밍 중 차단(30KB 청크 10개 중 4개 소비 뒤 중단).
- **편차 4(검토 수용)**: ① `parse_form_limited`가 `MultiPartException` 외에 python-multipart `FormParserError`(구문 오류 — starlette가 감싸지 않음 · 미처리 시 `/api/convert`·`/api/import/split` 500)도 `bad_body` 422로 — 의미 동일 · 의존 기존 ② `_escape_like = escape_like` 별칭 잔존(참조 0 — 경미 2) ③ 고정 핸들러 `list(addrs or [])` — 빈 목록이면 `OSError`(이름 해석 복귀 경로 0) ④ HTTPS `do_open(context=ssl_context())` — 무해(오버라이드 `connect()`가 같은 캐시 객체로 감쌈).
- B-0 실측: `dotenv|pydantic_settings|BaseSettings|load_dotenv` 0건 · starlette 1.3.1 `FormParser(headers, stream, *, max_fields, max_part_size).parse()` 일치 · `Request.form()`이 파서 예외를 `HTTPException(400)`으로 올림 확인 · `_escape_like` 외부 참조 0.

### 7.2 검증 결과

| 항목 | 결과 |
|---|---|
| V-1 전체 테스트 | 로컬(Linux venv — PowerShell 부재로 `run-tests.ps1` 대신 같은 인자의 `python -m pytest -q --tb=line -p no:warnings`): **1691 passed / 5 failed → 1717 passed / 5 failed**(신규 26 수집 — 신규 파일 2 = 16(`test_search_recall.py` 10 · `test_net_pinning.py` 6) · 기존 파일 가산 함수 7 = 10(노트·답안·본문 — 파라미터 포함)) · 실패 5 = 전후 동일 환경 탓(Windows 경로·프로세스 3 · 샌드박스 `example.com` DNS 2 — 검토자가 가짜 DNS로 `test_web_embed_service.py` 19/19 확인) · CI(Windows) `backend` 잡 PASS · 기존 테스트 삭제 줄 0 |
| V-2 invariant-scan | CI `backend` 잡의 `invariant-scan.ps1` PASS(로컬은 PowerShell 부재 — 수동 대조: `attempt_service` `.commit()` 1회 · services/routers 추가 줄의 삭제·이동 호출 0) · 기준선 갱신 0 |
| V-3 의존 분리 | 깨끗한 venv(scratchpad · 저장소 밖)에 `requirements.txt`만 → `import main` 성공 · `pip check` 충돌 0 · `import pytest` 실패(의도) → `requirements-dev.txt` 설치 뒤 pytest 실행 · venv 삭제 |
| V-4 pytest 부재 분기 | 코드 판독(ASCII 전용 · `exit 2` · `$ErrorActionPreference='Continue'` 아래 `2>$null`) — 실제 제거 실험 0 |
| V-5 실 TLS | 발행 당시 **생략**(샌드박스 DNS 불가 · 대체 = 검토자 로컬 자체 서명 TLS 실측(7.1 ②)) → **사후 실측 통과(2026-12-11 · main `d1b3568` · v2.09.5 코드)**: 깨끗한 venv(scratchpad · `requirements.txt`만)에서 프로세스 안 `web_embed_service.fetch_preview` 실호출 — `https://pypi.org/` = 성공(title "Python Package Index" · site_name·description·image·favicon 채움 — 고정 연결의 실 TLS + SNI + 공인 인증서·호스트명 검증 경로) · `https://github.com/` = TLS 연결·본문 수신 후 512KB 상한 422(가드 정상) · `https://example.com/` = 샌드박스 DNS 미해석 422(지시서 지정 호스트는 이 환경에서 불가 — 허용 호스트로 대체) |
| V-6 CI 2잡 | PASS(PR #196 · head `78371f4` — `backend` = `requirements-dev.txt` 설치 · `frontend`) |
| 계약 | OpenAPI 경로 수 123 → 123 · `frontend/**`·`alembic/**`·`models.py`·`schemas/**` diff 0 · 신규 의존 0(제거 2 · dev 분리 1) |

DoD 대조: 1~8 충족(8의 `run-tests.ps1`·`invariant-scan.ps1` = CI Windows 잡으로 확인) · **9·10(사용자 실사용) = 미실시**(비차단 — 발행 뒤 확인 · 10번은 V-5 생략으로 필수였으나 V-5 사후 실측 통과(2026-12-11)로 일반 확인 항목으로 환원).

### 7.3 범위 밖 발견 → FB-61 등재 (2026-12-10 · 코드 0)

- ⓐ (검토 경미 1 · 이 stage 회귀) 짧은 토큰 수백 개 질의 → 500(SQLite 식 깊이 1000) ⓑ (검토 경미 2) 죽은 별칭 `_escape_like` ⓒ 이미지 업로드 깨진 multipart → 500(`_read_single_file_field` — §4 이미지 경로 무변으로 미수정) ⓓ 변환·분할 JSON 분기 깨진 JSON → 500(§4 관찰 실측 확인) ⓔ `study_service._get_document_or_404` 비활성 문서 수용(§4 관찰) ⓕ `FormParserError` 시 starlette 스풀 정리 경로 미경유(관찰). 정본 = 별지 `editor-v2.plan.md` §13 FB-61 · 등록부 `backlog.md` §2.

### 7.4 사용자 확인 대기 (비차단 — 발행 뒤)

- §5 9번(실 DB "DB 정규화" 검색) · 10번(웹 임베드 [메타 새로고침] — 편집기 UI 경로 · 실 TLS 자체는 V-5 사후 실측으로 확인됨 2026-12-11) · 경미 2건(FB-61 ⓐⓑ) 처분.

