# Stage 68 — V3-04 프롬프트 파일화: 코드 인라인 프롬프트 → `prompts/*.md` · 원본 첨부 조립 2단화 + 사소 정비 동승(`httpcore` 고정 · cp949 tmp 단언) (v2.0.x · 사소)

> 상태: **완료(2026-12-07)** — 구현 PR #143~#146 머지 · Opus 조건부 통과(치명 0 · 중요 0 · 경미 4 = FB-55 등재) · 전체 테스트 1143 → 1226 passed · 골든 30건 diff 0 · **v2.07.6 발행(2026-12-07 · 단독)** · 경위 = §7 · 편성 2026-12-07 · 번호 68 · 선행 = V3-03(stage-67 — **충족** · v2.07.5 발행) · 진행 중 stage 0 · **사용자 확정 대기 0**(세부 규약 §2는 위임 판정 = 권고안 확정 · 이견 시 해당 규약만 변경 — 특히 §2 A의 대상 확장 2종) · **사용자 확인 항목 0**(§5).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "버그픽스·다듬기·문서·운영 정비"): 동작 무변 리팩토링. 새 기능 표면 0 · DDL 0 · API 0 · 응답 스키마 0 · settings 키 0 · 기능 퇴역 0 · 프론트 0 · 사용자 대면 변경 0 · **의도된 동작 변경 0**(LLM에 가는 프롬프트 문자열이 바이트 단위로 같다). `v3.plan.md`가 V3-04를 "(사소)"로 명기. → 산출 버전 = 규약 ② PP+1 = **v2.07.6 예정**(완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0.
> 생성 경위: `backlog.md` §1 **V3-P2**(정본 `v3.plan.md` §4 P2 **V3-04** 92~97행 — 게이트 **G2**의 둘째 조각 · 마감 아님) + 동승 **FB-54 ⓐⓑ**(별지 §13 — stage-67 범위 밖 발견: `httpcore` 미고정 · 특성 테스트 cp949 tmp 단언 누락). V3-P2 행의 나머지(V3-05~07)와 FB-40ⓐⓒⓔⓕ는 이 stage 밖(미편성 그대로).
> 정본 포인터: 범위·순서 = `v3.plan.md` V3-04 · 원칙 = 같은 문서 §1("성숙한 로직은 옮기되 다시 쓰지 않는다" · "리팩토링 stage는 동작 무변을 테스트로 증명") · 패치 지점 = `v3.plan.md` §8 V-R4(재수출·어댑터 단계 유지 → V3-07 일괄 이전) · 창작 금지 = 마스터 §15 **R7**(문구 무변) · **설계 3분할 무변 · DDL 0 · API 0**(프롬프트 파일 배치는 내부 구조 — 설계가 기술하는 `prompts/` 계약은 `convert.md`·`convert.cases.md`·`taxonomy.md`뿐이고 이 stage는 그 셋을 건드리지 않는다 · B-0 ⑦에서 재확인) · 불변 규칙 9·10 · D10/R40(신규 의존 0 — `httpcore`는 이미 설치된 전이 의존의 명시).

## 1. 범위 (코드 실측 2026-12-07 — `convert_service.py` 약 3,967줄 · stage-67 완료 후)

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Grep·Read 근거 `파일:라인`) |
|---|---|---|---|
| **V3-04 ① 문구 파일화**(backlog §1 V3-P2 · `v3.plan.md` 93~95행) | 리팩토링(동작 무변) | 코드 인라인 프롬프트 문구를 `prompts/*.md`로 — 조립 결과 바이트 동일 | 아래 "인라인 프롬프트 전수 표". `v3.plan.md`의 "6종"은 전부 실재(①~⑥) · **실측 추가 2종**(⑦ `_explanation_spec_lines` — ③④가 끼워 쓰는 공용 블록이라 빼면 ③④가 완결되지 않는다 · ⑧ `_build_explain_extra_prompt` — 가장 큰 정적 블록) → **파일화 대상 8종** · 코드 잔류 3종(⑨~⑪ — §2 A) |
| **V3-04 ② 첨부 방식 2단화**(`v3.plan.md` 95행) | 리팩토링(동작 무변) | 엔진별 빌더 10개 = "지시문 + 첨부 방식" 2단 · 엔진×판별군 → 첨부 방식 결정 1곳 | 아래 "엔진별 빌더 전수 표". `v3.plan.md`의 "10개"와 **일치**(convert 5 + 답지 5). 엔진 분기 지역 함수(`_build_prompt`) = **4곳**(`_do_convert` `:1779` · `_do_fetch` `:2111` · `_do_answer_key_job` `:2810` · `_regression_run_case` `:3721`) — 그중 3곳이 같은 결정표, `_do_fetch`만 다르다(§2 F) |
| **현행 파일 프롬프트 로딩**(기준선) | — | 이미 파일인 프롬프트가 읽히는 방식 = 이 stage가 따를 관례 | `prompts/` = **저장소 루트**(`backend/prompts/` 없음 · Glob) — `convert.md`·`taxonomy.md` 2개(+ 런타임 `convert.cases.md`). 경로 기준 = `database.BASE_DIR`(`backend/database.py:13` — `Path(__file__).resolve().parent.parent` · cwd 무관). 상수 = `convert_service.py:67~68` · `improve_service.py:51~56`. 읽기 = `improve_service.load_convert_prompt_with_casebook` `:743~759` — **매 호출 `read_text(encoding="utf-8")` · 캐시 없음**(apply가 `:718`에서 파일을 고쳐 쓰므로) · 호출 3곳(`convert_service.py:1754·2071·3713`). 부재 검사 = `ValidationAppError("prompts/convert.md 프롬프트 파일을 찾을 수 없습니다")` 3곳(`:2181·2311·2367`). **개행 실측**: 작업본 `prompts/convert.md` = CRLF(`\r` 218줄) · `taxonomy.md` = LF — 혼재해도 `read_text`(범용 개행)라 현행 무해. `.gitattributes`에 `prompts/` 규칙 없음(3줄 — `*.bat`·`frontend/dist/**`·`0_README.txt`의 `-text`) · `*.bat`/`*.ps1`/`*.yml`에 `prompts` 언급 0(배포 허용 목록 없음) |
| **기존 프롬프트 단위 테스트**(기준선) | — | "바이트 동일"을 지금 무엇이 지키는가 | **전문 문자열을 고정하는 테스트는 없다** — 전부 부분 문자열·키워드 단언: `test_explanation_spec.py`(5건 · ③④⑦) · `test_applied_exam.py:627·1102`(②) · `test_explanation_extra.py:99·121`(⑧) · `test_doc_format_detect.py:590`(convert API 빌더의 `group` 전달) · `test_improve.py:410~447`(`convert.md` 로더) · `test_convert_directives.py`(⑨) · `test_llm_dispatch.py:160~184`(엔진별 형태 — 경로/마커 포함 여부). ①⑤⑥과 답지 빌더 5개를 직접 부르는 테스트 0건(Grep). → `v3.plan.md` 95행 "기존 프롬프트 단위 테스트가 지킨다"는 **성립하지 않는다** — 스냅숏을 이동 전에 먼저 고정한다(§2 D · V-0) |
| **FB-54 ⓐ `httpcore` 고정**(backlog §2 · 별지 §13) | 정비(의존) | `backend/requirements.txt` 직접 고정 1줄 | `httpcore` 행 없음 · `h11==0.16.0` `:19` · `httptools` `:20` · `httpx==0.28.1` `:23`(+ 주석 `:21~22` — FB-53 전례) · `anyio` `:5` · `certifi` `:9` · `idna` `:24` 고정됨 |
| **FB-54 ⓑ cp949 tmp 단언**(backlog §2 · 별지 §13) | 정비(테스트) | cp949 입력에서 ⓘ codex·API는 재인코딩 tmp를 만들지 않는다 ⓙ CLI로 폴백하는 그 시점에 지연 생성된다 — 를 단언 | `backend/tests/test_llm_dispatch.py:160~184` `_check_text_source` — CLI 분기는 `_cli_recoded_path`·`_extra_tmp_paths`를 단언(`:173~177`) · **codex 분기 `:178~180`·API 분기 `:181~184`는 tmp 부재 단언 없음** · 폴백 테스트 `:370~390`은 `enc` 기본값 `utf8`만(`:374` · `:387`) → cp949 폴백 미관찰. 운영 코드는 올바름(`_ensure_cli_recoded_tmp` `:1719` — 호출 2곳 `:1790·2817` 모두 CLI 분기 안 · 회귀 묶음은 `_tmp_for_case` `:3715`) |

### 인라인 프롬프트 전수 표 (Grep `너는 |출력하라` — `backend/services/` 3파일 · 그 밖 0건)

| # | 이름(`파일:라인`) | 형태 | 동적 요소 | `v3.plan` | 판정 |
|---|---|---|---|---|---|
| ① | `_ANSWER_KEY_INSTRUCTIONS`(`convert_service.py:2696~2708`) | 정적 상수(끝 `\n`) | 없음 | 명기 | 파일화 |
| ② | `_APPLIED_EXAM_INSTRUCTIONS` `:3340` · `_TAGS_INSTRUCTION` `:3353` · `_TOPIC_INSTRUCTION` `:3359` · `_SCHEMA_ONESHOT` `:3364` · `_SCHEMA_ACCUMULATE` `:3377` + 틀 `_build_applied_exam_prompt` `:3393~3424` | 정적 조각 5(스키마 2개는 **앞에 `\n`**) + 줄 목록 틀 | 모드 분기 · `requested_count` · 근거 문서 반복 | 명기 | 파일화(조각 5 + 틀 1) |
| ③ | `_build_regenerate_prompt`(`:2443~2489`) | 줄 목록 `"\n".join` | 문서 필드 8 · `reason` · 조건 2(`source_note`+CLI 줄 `:2470~2473` · 문제 타입 규격 `:2474~2478`) | 명기 | 파일화(틀 1 + 조건 문장 조각) |
| ④ | `_build_explain_prompt`(`:2934~2966`) | 〃 | 문서 필드 5 · 조건 1(`source_note`+CLI 줄 `:2952~2955`) · ⑦ 삽입 | 명기 | 파일화 |
| ⑤ | `improve_service._GEN_INSTRUCTIONS`(`improve_service.py:765~789`) | 정적 상수(삼중 따옴표 · 끝 `\n`) | 없음 | 명기 | 파일화(틀 `_build_gen_prompt` `:818~834` · `_case_input_section` `:792~815`는 잔류 — §2 A) |
| ⑥ | `split_service.build_analyze_prompt`(`split_service.py:616~653`) | 줄 목록 | `state` 5키 · 경계 후보 반복 · 빈 목록 대체 줄 `:643` | 명기 | 파일화 |
| ⑦ | `_explanation_spec_lines`(`convert_service.py:2911~2931`) | 줄 목록 2변형(객관식 7줄 · 단답 6줄) | 변형 선택뿐 | **없음(실측 추가)** | 파일화 — ③④의 일부 |
| ⑧ | `_build_explain_extra_prompt`(`:3155~3189`) | 줄 목록(정적 규격 13줄 포함) | 문서 필드 5 · 기존 해설 | **없음(실측 추가)** | 파일화 |
| ⑨ | `_category_directive_lines` `:1866` · `_fetch_directives` `:1895` · `_manual_category_directives` `:1989` | 조건부 지시 줄 생성기 | 줄마다 조건·값 | 없음 | **잔류**(§2 A) |
| ⑩ | `_do_fetch` 구조화 모드 꼬리(`:2132`) | 1줄 | — | 없음 | **잔류** |
| ⑪ | API 텍스트 블록 라벨 `"\n\n## 원본 파일 내용 ({filename})\n\n{text}\n"`(`:1715` · `:2770` — 2벌) | 값 서식 | — | 없음 | 잔류(1함수로 합침 — §2 E) |

### 엔진별 빌더 전수 표 (10개 — 이름·시그니처 유지 대상)

공통 구조 = `f"{지시문}\n\n---\n\n"` + 첨부 꼬리. 지시문 = convert는 인자 `convert_md`(`load_convert_prompt_with_casebook()` 결과) · 답지는 ①.

| 첨부 방식(`mode`) | convert 빌더 | 답지 빌더 | 꼬리의 동적 값 |
|---|---|---|---|
| `cli_path`(파일 경로 — Read 도구) | `_build_convert_prompt_cli(convert_md, tmp_path)` `:1620` | `_build_answer_key_prompt_cli(tmp_path, filename)` `:2711` | `tmp_path.resolve()` · (답지만) `filename` |
| `codex_extract`(pypdf 추출 텍스트 임베드) | `_build_convert_prompt_codex(convert_md, tmp_path, *, group=None)` `:1648` | `_build_answer_key_prompt_codex(tmp_path, filename, *, group=None)` `:2722` | `codex_adapter.build_text_for_prompt(...)` · convert는 **`tmp_path.name`** · 답지는 `filename` |
| `api_file`(API 콘텐츠 블록) | `_build_convert_prompt_api(convert_md, tmp_path, *, group, file_type)` `:1631` | `_build_answer_key_prompt_api(tmp_path, filename, *, group, file_type)` `:2735` | `_api_content_blocks_for_file(...)`(`:612`) · convert는 `tmp_path.name` |
| `embedded`(판별·추출 텍스트 임베드) | `_build_embedded_text_prompt(convert_md, filename, text)` `:1693` | `_build_answer_key_embedded_prompt(filename, text)` `:2749` | `filename` · `text` |
| `embedded_api`(텍스트를 API 텍스트 블록으로) | `_build_embedded_text_prompt_api(convert_md, filename, text)` `:1706` | `_build_answer_key_embedded_prompt_api(filename, text)` `:2761` | `filename` · 블록 = ⑪ |

**꼬리 문구는 10개가 전부 다르다**(제목 줄 · "위 지시(§0~§8)에 따라…" 유무 · 줄 순서 · codex 안내문 표현) — 문구를 "방식당 1개"로 합치면 바이트가 바뀐다 → 첨부 꼬리 파일은 **10개 그대로**(§2 E).

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · **사용자 확정 대기 0**)

**A. 대상 = 8종 파일화 · 3종 잔류**
- 파일화 = ①~⑧. `v3.plan.md` 6종에 ⑦⑧을 더한다 — ⑦은 ③④가 끼워 쓰는 블록이라 빼면 "프롬프트 1개 = 파일에서 읽힌다"가 깨지고, ⑧은 같은 종류의 가장 큰 인라인 문구(정적 13줄)다. `v3.plan.md` 목록은 2026-11-10 감사 시점 표본이며 목표("코드 인라인 프롬프트를 파일로") 안의 확장으로 판정(위임 판정 — 이견 시 ⑧만 빼도 나머지는 성립).
- 잔류 = ⑨⑩⑪ + ⑤의 틀(`_build_gen_prompt`·`_case_input_section`). 근거: 줄마다 조건·값 서식이 문구보다 많아 파일로 빼면 틀과 조각이 코드·파일 양쪽에 흩어진다. ⑨는 `test_convert_directives.py`가 이미 지킨다. 후속 필요 시 V3-07(분할)에서 재론 — 이 stage는 등재하지 않는다.
- **파일로 가는 것 / 코드에 남는 것의 경계**(①~⑧ 안에서): 파일 = 사람이 읽는 지시 문장 전부(**조건부로 붙는 문장 포함** — R7 원본 대조 줄 `:2473·2955` · 재생성의 해설 조건 줄 `:2477`). 코드 = 조건 판단 · 반복 · 값 서식(`json.dumps(..., ensure_ascii=False)` · `', '.join` · `or '(없음)'` 류 **대체값** — `'(없음 — 정답도 함께 추론해 산출하라)'` `:2950` · 빈 경계 대체 줄 `split_service.py:643` · 근거 문서 1건 서식 `:3416~3421` 포함).

**B. 파일 위치·명명** — 기존 `prompts/`(저장소 루트 · `BASE_DIR / "prompts"`)에 평면 배치 · 확장자 `.md` · 이름 = `<묶음>[.<조각>].md`(기존 `convert.cases.md`의 점 표기 관례). 하위 폴더 신설 0. 확정 목록(26개):

| 파일 | 출처 | 종류 |
|---|---|---|
| `answer_key.md` | ① | 정적 |
| `applied_exam.instructions.md` · `applied_exam.topic.md` · `applied_exam.tags.md` · `applied_exam.schema_oneshot.md` · `applied_exam.schema_accumulate.md` | ② 상수 5 | 정적 조각 |
| `applied_exam.request.md` | ② 틀 | 템플릿 |
| `regenerate.md` | ③ | 템플릿 |
| `regenerate.spec_condition.md` | ③ 조건 줄 `:2477` | 정적 조각 |
| `explain.md` | ④ | 템플릿 |
| `explain_extra.md` | ⑧ | 템플릿 |
| `explanation_spec.choice.md` · `explanation_spec.short.md` | ⑦ 2변형 | 정적(줄 목록 = `text.split("\n")`) |
| `shared.source_read_cli.md` | ③④ 공용 R7 줄(`:2473` = `:2955` 동일 문자열) | 정적 조각 |
| `improve_gen.md` | ⑤ | 정적 |
| `split_analyze.md` | ⑥ | 템플릿 |
| `attach.convert.<mode>.md` × 5 · `attach.answer_key.<mode>.md` × 5(`mode` = `cli_path`·`codex_extract`·`api_file`·`embedded`·`embedded_api`) | 빌더 10개의 꼬리 | 템플릿 |

조각을 더 쪼개거나 합쳐야 바이트가 맞는 경우(예: `## 원본 출처` 제목 줄의 소속)는 구현자 재량 — 단 규칙 C를 지키고 최종 목록을 §7에 적는다(편차 기록). `convert.md`·`convert.cases.md`·`taxonomy.md`는 **무접촉**.

**C. 로딩 = 신규 잎 모듈 `backend/services/prompt_store.py`**(import = `database.BASE_DIR` · `exceptions` · 표준 라이브러리뿐 — `convert_service`·`improve_service`·`split_service`를 import하지 않는다)

```python
PROMPTS_DIR = BASE_DIR / "prompts"

def load(name: str) -> str                    # prompts/<name>.md → 문자열
def render(name: str, **values: str) -> str   # load 후 {{key}} 자리표시자 1회 치환
```

- **인코딩·개행**: `Path.read_text(encoding="utf-8")`만 쓴다(범용 개행 — 작업본이 CRLF여도 `\n`으로 읽힌다 · 현행 `convert.md`와 같은 경로). `read_bytes`·`open(newline="")`·`utf-8-sig` 금지. → **`.gitattributes`에 `prompts/` 규칙을 추가하지 않는다**(추가하면 CRLF인 기존 `convert.md`가 재정규화돼 무관한 diff가 난다).
- **끝 개행 규칙**: 모든 파일은 개행 1개로 끝난다(편집기 기본) · `load`는 **끝의 `\n` 정확히 1개만** 떼어 반환(`\n`으로 끝나지 않으면 예외 — 편집기 사고 탐지). 원 상수가 `\n`으로 끝나던 것(① · ② 5개 · ⑤)은 호출부가 `+ "\n"`을 명시한다. ② 스키마 2개의 **선두 `\n`**도 호출부가 붙인다(파일은 `## 출력 형식(엄수)`로 시작). BOM 금지(있으면 스냅숏이 깨진다 + V-0 형식 테스트).
- **자리표시자**: `{{[a-z_]+}}`만 · **1회 통과 함수 치환**(`re.sub(pattern, lambda m: values[m.group(1)], template)` — 끼워 넣은 값은 다시 훑지 않는다: 문서 본문·`convert.md`에 `{{…}}`가 있어도 안전 · 문자열 치환 인자는 백슬래시를 해석하므로 금지). 템플릿의 자리표시자 집합 ≠ 넘긴 키 집합이면 예외(누락·잉여 모두). JSON 예시의 단일 중괄호(`{"items": [...]}`)는 대상이 아니다. `str.format`·f-string 평가 금지.
- **캐시 없음**(매 호출 읽기) — 현행 `convert.md` 관례와 같고(§1), 파일이 수 KB · 호출 빈도 = LLM 잡 1건당 수 회라 비용이 무의미하며, 캐시는 테스트 격리·수정 반영 문제를 새로 만든다.
- **부재** = `ValidationAppError("prompts/<name>.md 프롬프트 파일을 찾을 수 없습니다", detail={"path": ...})`(`convert.md`의 기존 문구 관례 `:2183`) — import 시점 로딩 금지(모듈 상수로 읽지 않는다: 서버 기동·테스트 수집이 파일에 묶인다).
- **경로 기준**: `BASE_DIR`(cwd 무관 — 임베디드 파이썬·`2_StartServer.bat`·`run-tests.ps1` 어디서 띄워도 같다). 기존 `convert_service.PROMPTS_DIR`·`improve_service.PROMPTS_DIR` 상수는 **그대로 둔다**(통합은 V3-07).
- 삭제되는 모듈 상수: `_ANSWER_KEY_INSTRUCTIONS` · `_APPLIED_EXAM_*` 5개 · `_GEN_INSTRUCTIONS` — 테스트·타 모듈 참조 0(Grep · B-0 ②에서 재확인 — 참조가 나오면 그 이름은 함수 호출 결과를 담는 방식이 아니라 **삭제를 보류하고 보고**).

**D. "바이트 동일"의 증명 = 이동 전에 고정한 골든 스냅숏**(stage-67 V-0 방식)
- `backend/tests/test_prompt_snapshots.py`(신설) + 골든 `backend/tests/prompt_snapshots/<묶음>__<변형>.txt`. **운영 코드가 한 줄도 바뀌기 전**(PR-A)에 현행 코드로 골든을 생성·커밋하고, 이후 B 커밋 내내 **골든·테스트 파일 diff 0**으로 통과해야 한다.
- 비교 = **바이트**: `prompt.encode("utf-8") == golden.read_bytes()`. 골든은 `write_bytes`로만 쓴다. `.gitattributes`에 `backend/tests/prompt_snapshots/** -text` 1줄 추가(기존 3규칙과 같은 관용 — 개행 변환 차단). 추가로 모든 프롬프트에 `"\r" not in prompt` 단언.
- 갱신 모드 = 환경변수 `PROMPT_SNAPSHOT_UPDATE=1`일 때만 골든을 쓴다 · 기본은 비교 · 골든 부재 = 실패(자동 생성 금지).
- 기기 의존 값: `tmp_path.resolve()` 문자열은 비교 전에 `<TMP_PATH>` 토큰으로 치환. `codex_adapter.build_text_for_prompt`·`convert_service._api_content_blocks_for_file`은 고정 반환값으로 패치(API 빌더는 `prompt_text`를 골든으로 · `embedded_api`는 `blocks[0]["text"]`도 골든으로).
- **최소 변형 행렬(28 프롬프트 + 블록 2)**: convert 빌더 5 · 답지 빌더 5 · ③ 재생성 4(문제+보기+출처+CLI / 같은 입력 API / concept·출처 없음 / 문제·보기 없음·빈 필드 대체값) · ④ 풀이 4(객관식+출처+CLI / 객관식+출처+API / 단답·정답 없음 / 정답 있음·출처 없음) · ⑧ 추가 해설 2(보기 유·무) · ② 응용 4(모드 2 × 근거 0건 / 2건[보기·정답 있는 문서 + 본문 없는 문서]) · ⑤ 제안 2(`_build_gen_prompt` — 사례집 빈/있음 · `test_improve.py`의 격리 픽스처 관례) · ⑥ 분할 2(후보 있음/없음). 입력에 한글·따옴표·`{{x}}`·백슬래시·개행을 섞는다(치환 안전성).
- 파일 형식 테스트(같은 파일 · PR-B부터 추가 — 운영 파일이 생긴 뒤): §2 B 목록 전건 존재 · UTF-8 BOM 없음 · 끝 개행 1개 · 자리표시자 집합 = 기대값 · `load`가 CRLF 사본(임시 디렉터리)에서도 같은 문자열을 돌려준다.

**E. 단계 ② 해석(1) — 조립 2단 = 함수 1곳, 빌더 10개는 이름·시그니처 유지**
- `convert_service.py`에 `_assemble_source_prompt(instructions: str, attach: str) -> str` = `f"{instructions}\n\n---\n\n{attach}"` **1곳**. 빌더 10개의 본문은 `_assemble_source_prompt(<지시문>, prompt_store.render("attach.<kind>.<mode>", ...))` 한 줄(+ API 2종은 `blocks` 동반)로 줄인다.
- 빌더 10개의 **이름·인자·반환형은 그대로**(얇은 함수로 잔류) — `test_doc_format_detect.py:594`가 `_build_convert_prompt_api`를 직접 부르고, convert와 답지는 인자 관례가 다르다(convert의 API·codex 꼬리는 원본 파일명이 아니라 **`tmp_path.name`**을 싣는다 — 합치면 이 차이를 인자로 다시 풀어야 한다). 빌더 통합·`convert_service` 밖 이동은 **V3-07**(V-R4와 같은 방향 — stage-67이 실행기 3종에 남긴 얇은 어댑터와 같은 단계적 유지).
- ⑪ API 텍스트 블록 2벌(`:1715·2770`)은 `_api_text_block(filename: str, text: str) -> List[dict]` 1함수로 합친다(문자열 동일 — 코드 잔류).
- stage-67의 `_dispatch_engine_call`·`_run_llm_with_fallback`·얇은 실행기 어댑터 3개 = **무접촉**. `PromptBuilder` 계약(`engine -> (prompt, blocks)` · 매 시도 `try` 안에서 현재 엔진으로 호출)도 그대로다.

**F. 단계 ② 해석(2) — 엔진×판별군 → 첨부 방식 결정 1곳**

```python
def _source_attach_mode(engine: str, group: str) -> str
```

| 엔진 \ `detected.group` | `text` | `docx`·`xlsx` | 그 외(`pdf`·`image`) |
|---|---|---|---|
| `ENGINE_CLAUDE_CLI` | `cli_path` | `embedded` | `cli_path` |
| `ENGINE_CODEX_CLI` | `embedded` | `embedded` | `codex_extract` |
| 그 외(= API · 현행 `else`) | `embedded_api` | `embedded_api` | `api_file` |

- 적용 = 같은 결정표를 쓰는 **3곳**(`_do_convert` `:1779` · `_do_answer_key_job` `:2810` · `_regression_run_case` `:3721`). 각 지역 함수는 `mode`를 받아 **묶음 고유 처리를 그대로** 한 뒤 해당 빌더를 부른다: cp949 재인코딩 tmp(`_ensure_cli_recoded_tmp` — **`mode == "cli_path"`이고 `group == "text"`·`encoding == "cp949"`일 때만** · 회귀 묶음은 `_tmp_for_case`를 방식별로 그 자리에서) · `suffix` 결합 위치(`:1784~1807`) · 회귀 묶음의 `filename`·`data`.
- **`_do_fetch` 파일 모드(`:2111~2130`)는 적용하지 않는다** — 임베드 분기가 없다(판별군과 무관하게 CLI=경로 · codex=추출 · API=블록). 결정표에 태우면 `text`/`docx` 대표 파일에서 프롬프트가 바뀐다 = 동작 변경. 차이를 없애지 않는다(§4).
- tmp를 결정 함수 안에서 만들지 않는다 · 결정 함수는 순수 함수(파일·잡 접근 0). 지역 함수가 `try` 안·시도마다 불리는 구조(지연 생성의 근거)는 무변.
- 적용 중 표와 다른 차이가 드러나면 **그 묶음만 원상 유지하고 보고**(맞추려고 수정 금지).

**G. 단계 ③ = 하지 않는다** — `improve` 개선·회귀 루프의 대상(`convert.md`·사례집)을 새 파일들로 넓힐지는 `v3.plan.md` 95행대로 별도 결정. 이 stage 뒤에도 `prompt_edit` 제안·잠금 구간·apply는 `convert.md`만 다룬다.

**H. FB-54 ⓐ** — `backend/requirements.txt`의 `h11==0.16.0` 다음 줄에 `httpcore==<B-0 ⑤ 실측>`(예상 1.0.9) + 주석 1~2줄(FB-53 전례 `:21~22` 형식: 누가 쓰는지 · 왜 직접 고정인지). 조건: ⓐ 해석 버전 변화 0 ⓑ `pip check` 충돌 0 ⓒ 라이선스 BSD-3-Clause 확인(D10/R40). `httpx`·`anthropic` 등 다른 줄 변경 0.

**I. FB-54 ⓑ** — `test_llm_dispatch.py`에 **추가만**(기존 단언·함수의 수정·삭제 0):
- ⓘ **새 테스트**: convert·answer_key × {codex, API} × cp949 단발 → `job.get("_cli_recoded_path") is None` · `job["_extra_tmp_paths"] == []`. (공용 검사 함수 `_check_text_source`의 codex·API 분기에는 넣지 않는다 — 그 함수는 폴백 테스트에서도 불려, CLI를 먼저 거친 잡에서는 tmp가 있는 것이 정상이기 때문.)
- ⓙ 새 테스트: convert·answer_key × 전환 {codex→CLI, API→CLI} × cp949 → 첫 실패 처리 시점(`_handle_engine_failure`를 그 테스트 안에서 감싼 관찰자)에는 `_cli_recoded_path` 없음 · 폴백 뒤에는 있음 · 그 파일이 utf-8 재인코딩본 · `_extra_tmp_paths == [recoded]` · CLI 프롬프트가 그 경로를 싣는다.
- 회귀 묶음(`test_regression_single_shot_dispatch` `:480~`)이 cp949 × codex·API에서 `_extra_tmp_paths == []`를 단언하지 않으면 같은 단언을 새 테스트로 추가.
- **변이 확인**(작업 트리에서만 · 커밋 금지): 별지 §13 FB-54의 변이(`_do_convert`·`_do_answer_key_job` 조립 맨 앞에서 엔진과 무관하게 `_ensure_cli_recoded_tmp` 호출)를 임시로 넣어 새 테스트가 **실패**하는지 확인하고 되돌린다 — 결과를 §7에.

**J. 실행 순서·PR 분할**

| PR | 내용 | 운영 코드 | 게이트 |
|---|---|---|---|
| PR-A | V-0 골든 스냅숏 + `.gitattributes` 1줄 + FB-54 ⓑ 테스트 + FB-54 ⓐ `requirements.txt` | **0줄** | 전체 테스트 = 기준선 + 추가분 |
| PR-B | `prompt_store.py` + 정적 묶음 ①②⑤⑥ 파일화 + 형식 테스트 | `convert_service`·`improve_service`·`split_service` | 전체 테스트 · 골든 diff 0 |
| PR-C | ③④⑦⑧ 파일화 | `convert_service` | 〃 |
| PR-D | 단계 ②(§2 E·F) — 첨부 꼬리 10 + `_assemble_source_prompt` + `_api_text_block` + `_source_attach_mode` | `convert_service` | 〃 + 결정표 테스트 |
| PR-E | 완료 절차 문서 | 0 | CI |

묶음을 한 PR에 더 넣지 않는다(프롬프트는 LLM 품질에 직결 — 깨지면 어느 이동인지 바로 좁혀야 한다).

**K. 검증 수단** — 테스트 = `scripts/run-tests.ps1`(`-Path` 부분 · `-Full` 전체 — `python -m pytest` 직접 실행 불가) · 불변 = `scripts/invariant-scan.ps1` · **서버 구동 없음**(uvicorn·vite 0 — 이 stage는 HTTP 표면이 바뀌지 않아 임시 포트 자체 검증도 불요). **실 CLI·API 호출 0** — 실행기·인자 조립은 무접촉이고 프롬프트 동일성은 골든이 바이트로 증명한다. 대신 메인 세션이 **프로세스 내 스모크 1회**(V-5): 저장소 밖 cwd에서 임베디드 파이썬으로 `prompt_store.load`·빌더 1개를 호출해 경로 기준을 확인(LLM 호출·리스너 0). 구현 중 실 호출이 필요하다고 판단되면 서브에이전트가 하지 않고 **메인 세션 1회**로 올린다. 서브에이전트 프롬프트에는 "프로세스 일괄 종료 명령 금지 · 편집은 Edit 도구"를 명시한다.

**L. 문서 영향** — 설계 3분할 **무변**(계약 변경 0) · 마스터 계획 **무변**(M·F·R 행 0) · 매뉴얼 **갱신 불요**(사용자 대면 변경 0) · CLAUDE.md 무접촉. 코드 주석의 "문구 정본" 포인터(`_explanation_spec_lines` `:2913` · `_build_explain_extra_prompt` `:3156` docstring)는 파일 경로를 가리키게 고친다(주석만).

## 3. 체크리스트

실행 순서 = §2 J 표(A → B → C → D → E). 소유 파일 밖을 고쳐야 할 것 같으면 **고치지 말고 보고**한다. **프론트 묶음 없음**(`frontend/**` 변경 0 · dist 재빌드 불요).

### 묶음 B — 백엔드(backend-dev · 프롬프트는 LLM 품질 직결이라 메인 세션이 각 PR 뒤 게이트 확인)

소유 파일: `backend/services/prompt_store.py`(신설) · `backend/services/convert_service.py` · `backend/services/improve_service.py`(`_GEN_INSTRUCTIONS`·`_build_gen_prompt`의 그 1줄만) · `backend/services/split_service.py`(`build_analyze_prompt` 본문만) · `prompts/*.md`(§2 B의 신규 26개만) · `backend/requirements.txt`(1줄 + 주석). 그 밖 `backend/services/**` · `routers/**` · `models` · `schemas` · `alembic/**` · `prompts/convert.md`·`taxonomy.md` 변경 0.

- [x] B-0 착수 실측(코드 0 · 결과를 §7에): ① 전체 테스트 기준선(`scripts/run-tests.ps1 -Full` — 1143 passed 예상 · 다르면 그 수가 기준선 · `test_applied_exam`의 2건은 `claude` CLI 미탐지 시 실패하는 환경 의존 — 회귀로 세지 않는다) ② `backend/`(테스트 포함)에서 `_ANSWER_KEY_INSTRUCTIONS`·`_APPLIED_EXAM_`·`_GEN_INSTRUCTIONS`를 정의 모듈 **밖**에서 쓰는 곳 Grep(0 예상) ③ §1 두 전수 표의 줄 번호·시그니처 재확인(빌더 10 · 지역 함수 4 · 인라인 11항 — 다르면 멈추고 보고) ④ `Grep "너는 |출력하라" backend/services`로 표 밖 인라인 프롬프트 유무(0 예상 — 나오면 보고 · 임의 편입 금지) ⑤ `python-embed\python.exe -m pip show httpcore`의 Version·License·Required-by ⑥ `git ls-files prompts` · `git check-ignore -v prompts/answer_key.md`(무시 규칙 0이어야 한다) · `git config core.autocrlf` 값 기록 ⑦ 설계 3분할의 `prompts/` 언급(Grep 15건)이 `convert.md`·`convert.cases.md`·`taxonomy.md` 맥락뿐인지(다른 계약이 나오면 보고) ⑧ `convert_service.py`·`improve_service.py`·`split_service.py` 줄 수.
- [x] B-1 `prompt_store.py` 신설(§2 C — `load`·`render` · 끝 개행·자리표시자·부재 규칙). `convert_service` 등을 import하지 않는지 확인.
- [x] B-2 정적 묶음 파일화(PR-B): ① `answer_key.md` → `_ANSWER_KEY_INSTRUCTIONS` 삭제 · 답지 빌더 5개가 `prompt_store.load("answer_key") + "\n"`을 지시문으로 ② `applied_exam.*` 6개 → 상수 5 삭제 · `_build_applied_exam_prompt`는 조각 결합 + `render("applied_exam.request", ...)` ⑤ `improve_gen.md` → `_GEN_INSTRUCTIONS` 삭제 · `_build_gen_prompt`의 `parts[0]`만 교체 ⑥ `split_analyze.md` → `build_analyze_prompt` 본문 교체(함수 이름·`state` 계약 무변). → 게이트(골든 diff 0).
- [x] B-3 줄 목록 묶음 파일화(PR-C): ⑦ `explanation_spec.choice.md`·`.short.md` → `_explanation_spec_lines`는 변형 선택 + `load(...).split("\n")`(반환형 `List[str]` 유지) · `shared.source_read_cli.md` · `regenerate.spec_condition.md` · ③ `regenerate.md` · ④ `explain.md` · ⑧ `explain_extra.md`. 빌더 4개의 이름·시그니처 무변 · 조건 판단은 코드에 남긴다(§2 A). docstring의 정본 포인터 갱신(§2 L). → 게이트.
- [x] B-4 단계 ②(PR-D): `attach.convert.*`·`attach.answer_key.*` 10개 · `_assemble_source_prompt` · `_api_text_block` · 빌더 10개 본문 축약(§2 E) → 게이트 → `_source_attach_mode` 추가 + 3곳 적용(§2 F — `_do_fetch` 무접촉) → 게이트. 이 시점 Grep: `convert_service.py`의 `\\n\\n---\\n\\n` 리터럴 = `_assemble_source_prompt` 1곳 + `_do_fetch` 구조화 꼬리 `:2132` 1곳 예상(다르면 수치를 §7에 — 맞추려고 고치지 않는다).
- [x] B-5 FB-54 ⓐ: `requirements.txt`에 `httpcore==<B-0 ⑤>` + 주석(§2 H) → 조건 ⓐ~ⓒ 확인. (PR-A에 포함.)

### 묶음 F — 프론트

- 없음(`frontend/**` 변경 0).

### 묶음 V — 검증(메인 세션 · 테스트 작성은 backend-dev)

소유 파일: `backend/tests/test_prompt_snapshots.py`(신설) · `backend/tests/prompt_snapshots/**`(신설) · `backend/tests/test_llm_dispatch.py`(**추가만**) · `.gitattributes`(1줄 추가). **기존 테스트 함수의 수정·삭제·skip 표시 0**.

- [x] V-0 골든 스냅숏(§2 D) — **B-1 이전에** 현행 코드에서 생성·전건 통과 → 통과 수 기록(= 추가분 N1 · 최소 28). 덮지 못한 변형을 §7에. `.gitattributes` 1줄 동반.
- [x] V-1 FB-54 ⓑ 테스트(§2 I ⓘⓙ) — 현행 코드에서 통과(= 추가분 N2) + 변이 확인(실패 관찰 → 원복 · `git status`로 변이 잔존 0 확인).
- [x] V-2 형식 테스트(§2 D 끝 항) — PR-B에서 추가하고 PR-C·D에서 파일 목록·자리표시자 기대값을 늘린다(= 추가분 N3) · `_source_attach_mode` 결정표 테스트(엔진 3 × 판별군 5 = 15 — PR-D · N3에 합산).
- [x] V-3 PR별 게이트 기록: PR-A~D 각각 뒤 `scripts/run-tests.ps1 -Full` 결과(= 기준선 + 추가분 · 실패 0)와 **골든 디렉터리·`test_prompt_snapshots.py`의 스냅숏 비교부 diff 0**(V-0 이후)을 §7 표로.
- [x] V-4 `scripts/invariant-scan.ps1` PASS(신규 위반 0 — 기준선 갱신 금지).
- [x] V-5 프로세스 내 스모크(§2 K — 메인 세션 1회): 저장소 밖 cwd에서 `prompt_store.load("answer_key")` 길이 > 0 · 빌더 1개 호출 성공 · LLM 호출·리스너 신설 0.
- [x] V-6 Grep 판정(§5 DoD 2·3의 패턴) 수치를 §7에.
- [x] V-7 CI: PR-A~E 각각 `backend`·`frontend` 2잡 통과(프론트는 무변 — 통과만 확인).

### 묶음 D — 문서

- [x] D-1 이 문서 체크박스 `[x]` · §7 완료 기록(커밋·PR · B-0 실측 · 게이트 표 · N1·N2·N3 · 최종 파일 목록과 §2 B 대비 편차 · 줄 수 전후 · `httpcore` 버전·라이선스 · 변이 확인 결과 · 스모크 결과 · 검토 결과).
- [x] D-2 `v3.plan.md` — V3-04 절 `← 완료(날짜): stage-68` 1줄(실측 = 파일화 8종·잔류 3종·빌더 10개 유지 + DoD 해석 = "스냅숏은 신규 골든 — 기존 테스트는 키워드 단언뿐" · "첨부 방식 1곳 = 조립 함수 + 결정표, 빌더 통합은 V3-07" 포함) · §2 G2 행에 "V3-04 조각 완료 — 프롬프트 파일화 · `convert_service.py` <줄 수>" 추기 · 224행 감사 대응 표는 무접촉.
- [x] D-3 설계 3분할 · 마스터 계획 · 매뉴얼 · `frontend/**` · `prompts/convert.md`·`taxonomy.md` **무접촉** 확인(diff 0).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **프롬프트 내용 변경** — 문구 다듬기 · 오탈자 수정 · 공백·개행 정리 · 줄 순서 · 중복 문구 합치기 · 조각 간 표현 통일 전부 금지. 골든이 바뀌어야 통과하는 변경은 이 stage의 것이 아니다(발견한 개선점은 `/backlog` 등재). **R7 창작 금지 문구**(`창작 금지`·`지어내지 마라`·`지어낸 사실`·`근거 부족 — 원본 확인 필요`·원본 대조 줄) 무변.
- **단계 ③ — `improve` 개선·회귀 루프의 대상 확장**(새 파일을 `prompt_edit` 제안·잠금 구간·apply·회귀 대상에 넣기) — `v3.plan.md` 별도 결정.
- **`convert.md`·`convert.cases.md`·`taxonomy.md`와 그 로더**(`load_convert_prompt_with_casebook` · `CONVERT_PROMPT_PATH` 3곳 부재 검사 · `improve_service`의 읽기·쓰기 6곳) · 기존 `PROMPTS_DIR` 상수 2개 통합 — 무접촉(V3-07).
- **잔류 3종 파일화**(⑨ 지시 줄 생성기 3함수 · ⑩ fetch 구조화 꼬리 · ⑪ 블록 라벨) · `_build_gen_prompt`·`_case_input_section` 틀 · 값 서식·대체값의 파일화.
- **빌더 10개의 통합·개명·시그니처 변경·`convert_service` 밖 이동** · 프롬프트 조립 전용 모듈 분리 · 재수출 제거 — V3-07. **`_do_fetch` 파일 모드를 결정표에 맞추기**(묶음 간 차이를 없애는 정리 금지 — 차이 발견 시 그 묶음 보류 + 보고).
- **디스패치·폴백·실행기**(`_dispatch_engine_call` · `_run_llm_with_fallback` · 얇은 어댑터 3개 · `llm_runner.py` · `claude_cli_adapter.py`) · 엔진 선택·한도·모델 로직 — 무접촉. 디스패치 루프의 `llm_runner` 이전 = V3-05·07.
- **잡 러너 추출(V3-05) · 잡 영속화(V3-06) · `convert_service` 분할(V3-07) · FB-40 ⓐⓒⓔⓕ** — 미편성 그대로(다음 stage).
- **프롬프트 캐시 · 핫 리로드 UI · 프롬프트 편집 화면 · 버전 관리·다국어** 등 새 기능.
- **기존 테스트 수정**(키워드 단언을 스냅숏으로 바꾸기 포함) · skip·xfail 표시 · `invariant-baseline.json` 갱신 · V-0 이후 골든 재생성.
- **`httpcore` 외 의존 추가·버전 변경** · `httpx`·`anthropic` 올리기(빠진 전이 의존이 더 보이면 보고만).
- **`.gitattributes`의 `prompts/` 규칙** · 기존 파일 개행 재정규화.
- **DDL · Alembic · API·응답 스키마 · settings 키 · 프론트 · 설계 3분할 · 마스터 계획 · 매뉴얼 · CLAUDE.md** · stage-54 캡처 지시서.

## 5. DoD

**실행 검증**

1. **바이트 동일**: V-0 골든(N1 ≥ 28 프롬프트 + 블록 2)이 PR-A(운영 코드 0줄 변경)에서 통과했고, PR-B~D 내내 **골든 파일 diff 0**으로 통과(`git diff <PR-A 머지 커밋>..HEAD -- backend/tests/prompt_snapshots` = 빈 출력). 전 프롬프트 `"\r"` 0.
2. **파일화 완료**(Grep · `backend/services/` · 테스트 제외): `_ANSWER_KEY_INSTRUCTIONS`·`_APPLIED_EXAM_`·`_GEN_INSTRUCTIONS` **0건** · `너는 Study Hub` **0건**(8종 전부 파일로) · `prompts/`에 §2 B 목록(편차는 §7 기록) 전건 존재 · `prompt_store.py`에서 `^\s*(from|import)\s.*(convert_service|improve_service|split_service)` **0건** · `read_bytes|utf-8-sig|lru_cache` **0건**(`prompt_store.py`).
3. **2단 조립 1곳**: `_assemble_source_prompt\(` = 정의 1 + 빌더 10개에서 각 1 · `_source_attach_mode\(` = 정의 1 + 호출 3(`_do_convert`·`_do_answer_key_job`·`_regression_run_case`) · 빌더 10개의 `def` 줄(이름·인자) diff 0 · `_do_fetch`의 `_build_prompt` 본문 diff 0.
4. **R7 무변**: DoD 1 통과 + 기존 키워드 테스트(`test_explanation_spec.py` 5건 · `test_applied_exam.py` · `test_explanation_extra.py`) 무수정 통과.
5. **기존 테스트 무수정 통과**: B-0 기준선 전건 통과 · 기존 테스트 파일 diff = `test_llm_dispatch.py` **추가분**뿐(기존 함수 수정·삭제·skip 0 — `git diff`로 확인). 최종 = 기준선 + N1 + N2 + N3 · 실패 0.
6. **FB-54**: ⓐ `requirements.txt`에 `httpcore==<실측>` 1줄 · 해석 버전 변화 0 · `pip check` 충돌 0 · BSD-3-Clause ⓑ 새 테스트 N2건 통과 + 변이 확인에서 **실패가 관찰됨**(§7 기록) · 변이 잔존 0.
7. **경로 기준**: V-5 스모크 통과(저장소 밖 cwd · LLM 호출 0 · 리스너 신설 0).
8. `scripts/invariant-scan.ps1` PASS(기준선 갱신 0) · CI `backend`·`frontend` 2잡이 PR-A~E 전부에서 통과 · `frontend/**`·설계 3분할·마스터 계획·매뉴얼·`prompts/convert.md`·`prompts/taxonomy.md` diff 0 · DDL 0 · 라우터 diff 0.

**사용자 확인** — 없음(동작 무변 · 사용자 대면 변경 0). 발행 후 실사용에서 LLM 산출 품질 이상이 보이면 FB 등재로 처리한다.

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.07.6(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정). 항목에 "의도된 동작 변경 0 — 프롬프트 바이트 동일" 명기.
2. `VERSION` · tag · `CLAUDE.md` 머리 버전 줄은 발행 시(release PR)에만.
3. `docs/01-plan/stage-index.md` 68행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **FB-54 행을 §2 → §4(종결)로 이동**(`종결(stage-68 · 날짜)`) · **V3-P2 행은 §1 잔류**(상태 `미편성` 유지 · 비고의 "V3-04 = stage-68 편성"을 "V3-04 완료(stage-68 · 날짜)"로 · 잔여 = 05·06·07) · 기준일 줄 추기 · `scripts/backlog-scan.ps1` PASS 확인. 범위 밖 발견(표 밖 인라인 프롬프트 · 보류한 묶음 · 문구 개선점 · 빠진 전이 의존 등)은 `/backlog`로 새 FB 또는 V3-P2 행 비고(이 문서에 구현 추가 금지).
5. 출처 추기 — 별지 §13 **FB-54** 행 `← 완료(날짜): stage-68` · `v3.plan.md` V3-04·G2(D-2).
6. 설계 3분할 · 마스터 계획 = **무접촉**.
7. 매뉴얼 = **갱신 불요**(사용자 대면 변경 0).
8. 다음 = backlog V3-P2의 V3-05(잡 러너 추출 — FB-40ⓐⓔ 흡수 후보) 편성(`/stage-plan`).

## 7. 완료 기록

**구현·검토 완료 2026-12-07** — 산출 버전 **v2.07.6(발행 대기)** · 사용자 확인 항목 없음.

### 커밋·PR

| PR | 브랜치 | 내용 | 머지 커밋 | CI |
|---|---|---|---|---|
| #143 (PR-A) | `stage-68a-golden-snapshots` | 골든 스냅숏 30 + `.gitattributes` 1줄 + FB-54ⓑ 테스트 8 + `httpcore` 고정(운영 코드 0줄) | `f4c1e01` | backend·frontend 통과 |
| #144 (PR-B) | `stage-68b-static-prompts` | `prompt_store.py` + ①②⑤⑥ 파일 9개 + 형식 테스트 13 | `d0aeabf` | 통과 |
| #145 (PR-C) | `stage-68c-line-prompts` | ③④⑦⑧ 파일 7개 + 형식 테스트 7 | `e2bb9e4` | 통과 |
| #146 (PR-D) | `stage-68d-attach-two-stage` | 첨부 꼬리 10개 + `_assemble_source_prompt` + `_api_text_block` + `_source_attach_mode`(3곳) + 형식 10 · 결정표 15 | `2316848` | 통과 |
| PR-E | `stage-68e-docs` | 완료 절차 문서(이 기록) | — | — |

### B-0 착수 실측

- ① 기준선 = **1143 passed**(예상과 일치).
- ② 삭제 대상 상수의 정의 모듈 밖 참조 0건(같은 접두어의 `tag_rule_service._APPLIED_EXAM_ORIGIN`은 `"applied_exam"` 문자열 상수 — 무관).
- ③ §1 두 전수 표의 줄 번호·시그니처 전부 일치(빌더 10 · 지역 함수 4 · 인라인 11항).
- ④ 표 밖 인라인 프롬프트 0건.
- ⑤ `httpcore` 1.0.9 · License-Expression BSD-3-Clause · Required-by `httpx`.
- ⑥ `git ls-files prompts` = `convert.md`·`taxonomy.md` · 무시 규칙 0 · `core.autocrlf=true`.
- ⑦ 설계 3분할의 `prompts/` 언급 = `convert.md`·`convert.cases.md`·`taxonomy.md` 맥락뿐(+ 범위 밖 캡처 설계의 `capture_refine.md` 언급 — 이 stage와 무관).
- ⑧ 줄 수(전체): `convert_service.py` 3,967 · `improve_service.py` 1,037 · `split_service.py` 813.

### 게이트 표 (V-3)

| 시점 | `run-tests.ps1 -Full` | 골든 diff | invariant |
|---|---|---|---|
| 착수 전 | 1143 passed | — | PASS |
| PR-A | 1181 passed(+N1 30 · +N2 8) | (생성) | PASS |
| PR-B | 1194 passed(+형식 9 · 로더 단위 4) | 0 | PASS |
| PR-C | 1201 passed(+형식 7) | 0 | PASS |
| PR-D | **1226 passed**(+형식 10 · 결정표 15) | 0 | PASS |

- **N1 = 30**(프롬프트 28 + 블록 2 — convert 6 · answer_key 6 · regenerate 4 · explain 4 · explain_extra 2 · applied_exam 4 · improve_gen 2 · split_analyze 2) · **N2 = 8**(`test_cp949_non_cli_engine_creates_no_recoded_tmp` 4 · `test_cp949_recoded_tmp_created_only_at_fallback_to_cli` 4 · 회귀 묶음은 기존 테스트가 이미 `_extra_tmp_paths == []`를 단언해 추가 없음) · **N3 = 45**(형식 26 · `prompt_store` 단위 4 · 결정표 15). 최종 = 1143 + 30 + 8 + 45 = 1226 · 실패 0.
- `git diff f4c1e01..HEAD -- backend/tests/prompt_snapshots` = 빈 출력 · `test_prompt_snapshots.py`는 PR-A 이후 **추가만**(스냅숏 비교부 무변) · 기존 테스트 파일 diff = `test_llm_dispatch.py` 추가 48줄뿐(삭제 0).
- **골든이 덮지 못한 변형**(§2 D 최소 행렬 밖 — 검토 지적 · 모두 골든이 덮은 조각의 조합): 재생성 "비문제 타입 + 출처 있음" · "문제 타입 + CLI + 출처 없음" · 풀이 "보기 1개(→ 단답 규격)" · 응용 "보기만/정답만 있는 근거 문서".

### 최종 파일 목록과 §2 B 대비 편차

- `prompts/` 신규 **26개 = §2 B 목록과 일치**(`answer_key` · `applied_exam.{instructions,topic,tags,schema_oneshot,schema_accumulate,request}` · `regenerate` · `regenerate.spec_condition` · `explain` · `explain_extra` · `explanation_spec.{choice,short}` · `shared.source_read_cli` · `improve_gen` · `split_analyze` · `attach.{convert,answer_key}.{cli_path,codex_extract,api_file,embedded,embedded_api}`).
- 편차(재량 범위 — 검토 판정): ⓐ `## 원본 출처` 제목 줄은 파일이 아니라 코드의 조건부 블록 값에 잔류(`_build_regenerate_prompt`·`_build_explain_prompt` 2곳) ⓑ 조건부 블록 자리표시자 `{{basis_docs}}`·`{{source_block}}`·`{{spec_block}}`는 앞 줄 끝에 붙고 값이 `"\n…"` 또는 `""`(0건·N건의 개행 수를 바이트로 맞추기 위함) ⓒ 답지 지시문은 모듈 함수 `_answer_key_instructions()`(= `prompt_store.load("answer_key") + "\n"`) 1곳으로 5개 빌더가 공유.
- 줄 수(전체) 전 → 후: `convert_service.py` 3,967 → **3,797** · `improve_service.py` 1,037 → 1,010 · `split_service.py` 813 → 798 · `prompt_store.py` 42(신설).

### Grep 판정 (V-6 — `backend/services` · 테스트 제외)

- `_ANSWER_KEY_INSTRUCTIONS`·`_GEN_INSTRUCTIONS` 0건 · `_APPLIED_EXAM_` = **삭제 대상 상수 0건**(패턴을 글자 그대로 세면 무관한 기존 상수 `tag_rule_service._APPLIED_EXAM_ORIGIN` 3건 — 착수 전에도 3건) · `너는 Study Hub` 0건.
- `prompt_store.py`: 세 서비스 import 0건 · `read_bytes|utf-8-sig|lru_cache` 0건.
- `_assemble_source_prompt(` = 정의 1 + 빌더 10 · `_source_attach_mode(` = 정의 1 + 호출 3 · `\n\n---\n\n` 리터럴 = 조립 함수 1 + `_do_fetch` 구조화 꼬리 1(예상과 일치) · 빌더 10개 `def` 줄 diff 0 · `_do_fetch` diff 0.
- 결정표 3곳 대조: 현행 분기가 표와 전부 일치 — 보류한 묶음 없음.

### FB-54

- ⓐ `httpcore==1.0.9` + 주석 2줄(`h11` 다음 줄) · 설치·업그레이드 없음(해석 버전 변화 0) · `pip check` = "No broken requirements found." · BSD-3-Clause.
- ⓑ 변이 확인: `_do_convert`·`_do_answer_key_job`의 `_build_prompt` 맨 앞에서 엔진과 무관하게 `_ensure_cli_recoded_tmp`를 부르는 변이 → **8 failed · 220 passed**(실패 = 새 테스트 8건뿐 — 단발 4건은 `assert <경로> is None` · 폴백 4건은 관찰 기록 `[(경로, [경로])] == [(None, [])]`) → 원복 · `git diff --stat -- backend/services` 빈 출력(변이 잔존 0).

### 스모크 (V-5)

- 메인 세션 1회: 저장소 밖 cwd(세션 스크래치 폴더)에서 임베디드 파이썬으로 `prompt_store.load("answer_key")` 길이 423 · `_build_answer_key_embedded_prompt` 호출 성공(길이 578) · `PROMPTS_DIR`의 `*.md` 28개(26 + `convert`·`taxonomy`) · LLM 호출 0 · 리스너 신설 0. 검토자도 같은 스모크를 독립 수행해 통과.

### 검토 (stage-reviewer · Opus · PR-D HEAD 기준)

- **조건부 통과** — DoD 8항 중 6항 충족 · 2항(6ⓑ 변이 기록 · 8의 PR-E CI)은 검토 시점 문서 PR 몫으로 부분 → 이 기록과 PR-E CI로 충족. 치명 0 · 중요 0 · **경미 4(미수정 — FB-55 등재)**: 테스트 미사용 변수 `_B` · 형식 테스트 끝 개행 검사가 CRLF 작업본에서 무력 · `_do_convert` 주석 위치 · `## 원본 출처` 리터럴 2곳.
- 중점 확인: 골든의 증명력(패치는 반환값만 고정 · 1회 치환 안전성 입력 포함) · `_source_attach_mode` 3곳 = 이전 분기와 의미 동일(cp949 tmp 생성 조건·시점 · `suffix` 위치 · `_tmp_for_case` 호출 조건 · 미지 엔진/판별군 폴백) · 개행(인덱스 26개 전부 LF · Windows CRLF 작업본과 리눅스 CI 양쪽 통과) · §4 위반 0.
- 테스트 공백(결함 아님 → **FB-55ⓐ 등재**): 잡 수준 `_build_prompt`를 실제로 거치는 테스트는 `text` 판별군뿐 — V3-07 빌더 통합 전에 대표 판별군별 잡 수준 스모크 권고.

### 남은 것

- 발행 = release PR(`VERSION` 2.07.6 · tag · CLAUDE.md 버전 줄 · 이 문서 archive 이동).
- 다음 = backlog V3-P2의 V3-05(잡 러너 추출) 편성(`/stage-plan`).
