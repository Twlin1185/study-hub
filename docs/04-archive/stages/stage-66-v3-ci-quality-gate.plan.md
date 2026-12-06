# Stage 66 — V3-02 CI·품질 게이트: GitHub Actions 2잡(pytest · invariant-scan / typecheck · lint · verify · dist 신선도 · build) (G4) (v2.0.x · 사소)

> 상태: **발행 완료 — v2.07.4(2026-12-07 · stage-65·66 한 발행 단위 · 사용자 위임 발행(2026-12-06 "알아서 발행") · 사용자 대면 기능 변경 0)** · 이하 = 발행 전 기록 그대로 — **완료 (발행 대기 · 사용자 조작 1 = main 필수 체크 등록)** · 구현·검토 2026-12-07 · DoD 1~7 충족(DoD 1의 main push 실행은 머지 직후 확인 — §7) · Opus 조건부 통과(치명 0 · 중요 0 · 경미 2 반영) · 경위 = §7 · 편성 2026-12-06 · 번호 66 · **선행 = stage-65 머지**(파일 시스템 격리 · 환경 의존 테스트 밀폐가 있어야 러너에서 테스트가 깨끗이 돈다) · **사용자 확정 대기 0** — 사용자 지시(2026-12-06) "알아서 스테이지로 묶고 알아서 편성" → 세부 규약(§2)은 위임 판정 = **권고안 확정 · 이견 시 해당 규약만 변경**. **사용자 조작 필요 1건**(main 보호 규칙에 필수 체크 등록 — 저장소 설정 · DoD 사용자 항목으로 분리 · 구현·머지는 그것 없이 완료).
> **버전 영향: 사소**(CHANGELOG 머리 규약 ③ — "문서·운영 정비"): 워크플로 1파일 + 프론트 스크립트·lint·tsconfig 설정. 새 기능 표면 0 · DDL 0 · API 0 · 응답 스키마 0 · settings 키 0 · 기능 퇴역 0 · 사용자 대면 변경 0 · `package.json` devDependency 명시 1~2건(이미 설치돼 있는 전이 의존의 명시 — 해석 버전 무변 · §2 G). → 산출 버전 = 규약 ② PP+1 = **v2.07.4 예정**(stage-65가 v2.07.3 예정 — "선점 없음" 규약대로 완료 순서로 확정). 마스터 §14 M 행 · §5 F 행 **추가 없음**(사소) · R 신설 0(관련 = `v3.plan.md` §8 **V-R5**).
> 생성 경위: `backlog.md` §1 **V3-P1**(정본 `v3.plan.md` §4 P1 **V3-02** 61~71행 · 게이트 **G4** `v3.plan.md` 22행 — "CI가 PR마다 품질 게이트를 돌린다"). 동승 없음.
> 정본 포인터: 범위·순서 = `v3.plan.md` V3-02 · 러너 환경 차이 = §8 V-R5(252행 — "러너 OS를 실측으로 정하고 차이는 문서화") · 결정 대기 **D-V2**(dist 추적 — `v3.plan.md` 202행)는 **건드리지 않는다**(이 stage는 "커밋된 dist의 신선도 검사"만) · 설계 계약 **무변**(판번 그대로) · 불변 규칙 9·10 · D10/R40(저장소 public — 신규 의존은 MIT·Apache-2.0·BSD·MPL만 · 공개 저장소라 Actions 사용량 한도 무관) · 토큰 규약 1(`frontend/dist` 읽기·grep 금지 — 해시 파일 대조는 스크립트 종료 코드로만).

## 1. 범위 (워크플로 신설 + 프론트 설정 · 코드 실측 2026-12-06)

| 대상 ID(등록부 · 출처) | 성격 | 요지 | 현행 코드 실측(Glob·Grep·Read 근거) |
|---|---|---|---|
| **V3-02 ① 프론트 스크립트**(backlog §1 V3-P1 · `v3.plan.md` 65행) | 정비(도구) | `typecheck` · `verify` 신설 + `jiti` 명시 | `frontend/package.json:6~12` scripts = `dev`·`build`(`tsc -b && vite build` `:8`)·`postbuild`(`node scripts/source-hash.mjs --write` `:9`)·`lint`(`oxlint` `:10`)·`preview` — **`typecheck`·`verify` 없음**. 검증 스크립트 = `frontend/scripts/s*.mjs` **15개**(+ 헬퍼 `s32-normalize.mjs` · `roundtrip-corpus.mjs`): DB·서버 필수 4개 = `s32-realdoc-check`(`node:sqlite` `:11`) · `s35-realdoc-adapter`(`:16`) · `s35-doc-roundtrip`(`:22`) · `s35-batch-convert`(`fetch` `localhost:8000` `:82·90`) → **나머지 11개**(`s30-roundtrip` · `s32-roundtrip-blocks` · `s33-adapter-roundtrip` · `s34-parity` · `s34-paste-check` · `s36-editor-ux` · `s37-custom-blocks` · `s40-toolbar-filter` · `s41-columns-editor` · `s41-columns-roundtrip` · `s47-mark-escape` — `v3.plan.md`의 "11개"와 일치). 이 중 `s37`(`:371·399`)·`s41-columns-roundtrip`(`:935·963`)은 `study.db`가 없으면 실문서 절만 건너뜀 · `s30`은 `execFileSync`로 외부 명령 실행(`:305` — 용도 F-0 실측). `jiti` = `devDependencies`에 없음(`package.json:40~55`) · lock에는 전이 의존으로 1.21.7(`package-lock.json:2824~2826`) · 스크립트는 1.x 호출 형태 `require('jiti')(file, opts)`(`s30-roundtrip.mjs:29`). **`jsdom`도 같은 상태**(`s34-paste-check.mjs:22` import · `devDependencies`에 없음 · lock `:2834~2836` 29.1.1) |
| **V3-02 ② 타입·lint 강화**(`v3.plan.md` 66행) | 정비(도구) | `strict: true` 명시 · `exhaustive-deps` warn + 기준선 | `frontend/tsconfig.app.json:2~24` — **`strict` 키 없음**(Grep `"strict"` · tsconfig 3파일 0건 · `extends` 0건) · 있는 것 = `noUnusedLocals`·`noUnusedParameters`·`erasableSyntaxOnly`·`noFallthroughCasesInSwitch`(`:20~23`) · `typescript ~6.0.2`(`package.json:50`). `frontend/.oxlintrc.json:3~7` — plugins `react`·`typescript`·`oxc` · rules 2개(`react/rules-of-hooks: error` · `react/only-export-components: warn`) — **`exhaustive-deps` 규칙 없음**. 소스의 `exhaustive-deps` 문자열 = **43건 / 27파일**(Grep `frontend/src` — disable 주석 + 주석 속 언급 포함 수치 · `v3.plan.md`의 "40건"은 2026-11-10 값) |
| **V3-02 ③ 워크플로**(`v3.plan.md` 67행) | 신설(CI) | `.github/workflows/ci.yml` 2잡 | **`.github/` 없음**(Glob `.github/**` 0건). 백엔드: `backend/requirements.txt` 존재(45행 · 전부 `==` 고정 · `pytest==9.1.1` `:33`) · 로컬 래퍼 `scripts/run-tests.ps1`은 `python-embed\python.exe` 전용(`:24~30` 없으면 exit 2) → **러너에서는 못 쓴다**. `scripts/invariant-scan.ps1` = PowerShell(ASCII 전용 `:7~8` · 종료 코드 0/1 `:14`) · 경로 제외 정규식이 **역슬래시 고정**(`:96` `\\dist\\`) → 리눅스 러너에서는 `dist` 제외가 안 먹을 수 있다(러너 OS 판정 근거 — §2 C). 기준선 파일 = `scripts/invariant-baseline.json`(`:24`) |
| **V3-02 ④ dist 신선도**(`v3.plan.md` 68행) | 신설(CI) | 커밋된 `frontend/dist/.source-hash` ↔ 소스 해시 | 해시 산식 = **`frontend/scripts/source-hash.mjs:46~65`** `computeSourceHash()`(입력 = `src/**`·`public/**` + 설정 9파일 `:23~34` — `package.json`·`package-lock.json`·`tsconfig*.json` 포함 · 줄끝 LF 정규화 `:61` → OS 무관) · `--check` 종료 코드 0 최신 / 1 빌드 없음 / 2 소스 변경(`:79~94`) · 기록 = `--write`(`:72~78` — `postbuild`가 호출). `scripts/ensure-frontend-build.ps1:30`은 이 `--check`를 부르는 얇은 래퍼(판정 로직 없음 — CI는 `.mjs`를 직접 부른다) |
| **V3-02 ⑤ 필수 체크 등록**(`v3.plan.md` 69행) | 사용자 조작 | main 보호 규칙 | 저장소 설정 — 에이전트 범위 밖(DoD 사용자 항목) |

## 2. 확정 규약 (착수 전 결정 — 이 문서가 정본 · **사용자 확정 대기 0** · 사용자 조작 필요 1 = §5 사용자 항목)

**A. 선행·순서** — stage-65 머지 뒤 착수. 실행 순서 = **F(프론트 스크립트·설정) → B(워크플로 · 백엔드 잡) → V → D**. `ci.yml`은 묶음 B의 단독 소유(프론트 잡의 명령 목록은 F가 확정해 넘긴다 — 한 파일 동시 편집 0).

**B. 워크플로 골격** — `.github/workflows/ci.yml` **1파일** · 트리거 = `pull_request`(모든 대상 브랜치) + `push`(`main`) · **`paths` 필터 없음**(필수 체크로 등록된 잡이 "건너뜀"이 되면 문서만 고친 PR이 병합 불가로 고착된다) · `concurrency`로 같은 PR의 이전 실행 취소 · `permissions: contents: read` · 잡 **2개 — id와 이름을 `backend` · `frontend`로 고정**(이 이름이 보호 규칙의 필수 체크 이름이 된다 — 바꾸면 사용자 재등록 필요). 액션은 GitHub 공식(`actions/checkout` · `actions/setup-python` · `actions/setup-node`)만 — 서드파티 액션 0 · 버전은 구현 시점의 최신 메이저 태그로 고정. 시크릿·배포·아티팩트 업로드 0.

**C. 러너 OS = 구현 시 실측으로 확정**(V-R5) — 출발값 **`windows-latest`**(두 잡 모두): 제품 실행 환경이 Windows이고(시작 스크립트 `.bat` · 경로 구분자), `invariant-scan.ps1:96`이 역슬래시 경로에 묶여 있다. 실측 절차: ① 두 잡을 `windows-latest`로 통과시킨다 ② **프론트 잡만** `ubuntu-latest`로 1회 돌려 본다(Node 도구뿐이고 해시는 줄끝 정규화로 OS 무관) — 전 단계 통과 + 실행 시간이 30% 이상 짧으면 프론트 잡은 ubuntu로 확정, 아니면 windows 유지 ③ 백엔드 잡은 windows 고정(스크립트 수정 없이 로컬과 같은 결과를 내는 쪽 — ubuntu 호환을 위해 `invariant-scan.ps1`을 고치지 않는다). 확정값·시간·관찰된 차이는 §7과 `v3.plan.md` V-R5 행 추기에 남긴다.

**D. 백엔드 잡** — Python **3.12**(임베디드와 같은 마이너 — `python-embed/python312._pth`) · pip 캐시 · `pip install -r backend/requirements.txt` · `backend/`에서 **`python -m pytest -q`**(일반 CPython은 cwd가 `sys.path`에 들어가므로 래퍼 불요 · 로컬은 종전대로 `scripts/run-tests.ps1`) · 저장소 루트에서 `scripts/invariant-scan.ps1`(러너의 PowerShell · 종료 코드로 판정).
- 러너에는 `study.db` · `sources/` · `import/` · `python-embed/` · LLM CLI가 **없다**. 그 때문에 실패하는 테스트가 나오면: **5건 이하** = 테스트 쪽을 stage-65 공용 픽스처·`monkeypatch`로 환경 독립으로 고친다(운영 코드 수정 0 · §7에 목록) · **5건 초과** = 멈추고 보고(범위 재판정 — 임의로 skip 표시 금지).
- 러너의 SQLite 버전이 로컬과 달라 생기는 차이(FTS trigram · DROP COLUMN)는 V-R5 차이로 기록하고, 테스트가 깨지면 위 규칙을 따른다.

**E. 프론트 잡** — Node 버전 = 로컬 `node -v`의 메이저와 일치(F-0 실측 · `.nvmrc` 신설 0 — 워크플로에 숫자로 고정) · npm 캐시 · `frontend/`에서 순서대로: `npm ci` → `npm run typecheck` → `npm run lint:ci` → `npm run verify` → **`node scripts/source-hash.mjs --check`** → `npm run build`. 신선도 검사는 **반드시 build 앞**(`postbuild`가 해시 파일을 다시 써 버린다 — `package.json:9`). 각 명령은 별도 step(어느 체크가 깨졌는지 이름으로 보이게).

**F. 스크립트 3개**(`frontend/package.json`)
- `typecheck` = `tsc -b`(build의 앞 절반과 같은 명령 — `noEmit: true`라 산출 0).
- `verify` = `node scripts/verify.mjs` — **러너 스크립트 1개 신설**(목록 상수 · 순차 실행 · 중간에 멈추지 않고 전부 돌린 뒤 실패 목록 요약 · 하나라도 실패하면 exit 1 · 출력은 스크립트당 PASS/FAIL 1줄 + 실패분의 마지막 20줄). 목록 = §1 ①의 **11개**. F-0에서 각 스크립트가 ⓐ 실패 시 0이 아닌 종료 코드를 내는지 ⓑ `study.db`·서버·git 이력 없이 끝까지 도는지 확인 — ⓐ가 안 되는 스크립트는 **고치지 않고** 목록에서 빼고 보고(검증 스크립트 본문 수정은 이 stage 밖), ⓑ가 안 되면 제외 또는(`s30`의 외부 명령이 git 이력을 요구할 때) 워크플로 checkout 깊이 조정 중 싼 쪽을 택해 기록. 최종 개수는 실측값으로 §7에 적는다(11과 다르면 사유).
- `lint:ci` = §2 I. 기존 `lint`(`oxlint`)는 무변.

**G. 전이 의존의 명시** — `jiti`를 `devDependencies`에 **`^1.21.7`**로 추가(lock의 현재 해석 버전 · **2.x 금지** — 스크립트가 1.x 호출 형태). `s34-paste-check`가 verify 목록에 남으면 `jsdom`도 같은 방식으로 명시(lock의 현재 해석 버전대). 조건: ① 추가 뒤 `package-lock.json`의 **해석 버전이 바뀌지 않는다**(바뀌면 되돌리고 보고) ② 라이선스 확인(R40 절차 — `node_modules/<pkg>/package.json`의 `license` · 둘 다 MIT 예상) ③ 런타임 번들 무영향(devDependency · 엔트리 청크 Δ 0 예상 — R37 기록).

**H. `strict: true` 명시** — `tsconfig.app.json`에 1줄 추가. TypeScript 6.0은 `strict`가 기본값이라는 전제(F-0에서 `npx tsc -p tsconfig.app.json --showConfig`로 **현재 유효값 확인**) → 명시해도 오류 0 예상. 실측이 다르면: 새 오류 **10건 이하** = 이 stage에서 타입만 고친다(동작 변경 0) · **초과** = 명시를 보류하고 FB 등재(§7에 오류 수 · 이 stage의 다른 항목은 계속).

**I. `exhaustive-deps` = warn + 총 경고 수 상한** — `.oxlintrc.json`에 규칙을 `warn`으로 추가(규칙 키 표기는 기존 `react/rules-of-hooks` 전례와 oxlint 설정 스키마를 F-0에서 대조해 확정). **기존 disable 주석은 수정 0**(그대로 기준선). 켠 뒤 `oxlint` 총 경고 수를 실측하고 `lint:ci` = `oxlint --max-warnings <실측 총계>`로 고정 → **경고가 늘면 CI 실패**, 줄이면 숫자를 같이 내린다. 새로 드러난 경고를 이 stage에서 고치지 않는다(§4). 플래그가 현 버전에서 지원되지 않으면 `lint:ci` = `oxlint`(오류만 실패)로 두고 경고 수는 §7 기록으로 대신한다.

**J. dist 재빌드·커밋은 이 stage의 필수 작업** — `package.json` · `package-lock.json` · `tsconfig.app.json`은 해시 입력이다(`source-hash.mjs:24~34`). 이 stage가 셋을 바꾸므로 `npm run build` → `frontend/dist`(+ `.source-hash`) 커밋을 **같은 PR에** 넣지 않으면 자기 신선도 검사에서 떨어진다. `.oxlintrc.json` · `frontend/scripts/**` · `.github/**`는 입력이 아니다. F-0에서 `git ls-files frontend/dist/.source-hash`로 해시 파일이 **추적 중**인지 확인 — 미추적이면 멈추고 보고(D-V2와 닿는 문제라 임의 조치 금지).

**K. "일부러 깨뜨린 PR" 검증 방식** — 임시 브랜치 1개(예 `ci-break-check`)의 **draft PR**에 깨뜨리는 커밋을 하나씩 올려 해당 step 실패를 확인하고 되돌린다. 확인 대상 7개: ① pytest(단언 1개 뒤집기) ② invariant-scan(규칙 위반 1줄) ③ typecheck(타입 오류 1줄) ④ lint(`rules-of-hooks` 위반 또는 경고 상한 초과) ⑤ verify(목록의 스크립트 1개가 실패하게) ⑥ dist 신선도(`src/` 1줄 수정 후 dist 미갱신) ⑦ build(import 경로 깨기). 끝나면 **PR 닫기(병합 금지) + 브랜치 삭제**. 실행 링크·결과·소요 시간을 §7에 적는다.

**L. 사용자 조작 분리** — main 보호 규칙의 필수 체크 등록(`backend` · `frontend`)은 사용자만 할 수 있다. 구현·검증·머지는 등록 없이 끝낸다(등록 전에는 "돌기는 하지만 병합을 막지는 않는" 상태 — G4의 "필수 체크" 요건은 사용자 등록으로 충족). 완료 보고에 등록 절차를 3줄로 안내한다(Settings → Branches/Rulesets → main → Require status checks → `backend`·`frontend`).

**M. 문서 영향** — 설계 3분할 **무변** · 마스터 계획 무변 · 매뉴얼 **갱신 불요**(사용자 대면 변경 0) · CLAUDE.md 무접촉(머리 버전 줄은 발행 시에만). CI 사용법·로컬과의 차이 기록처 = 이 문서 §7 + `v3.plan.md` V3-02·V-R5 추기.

## 3. 체크리스트

실행 순서: **F → B → V → D**. 소유 파일 밖을 고쳐야 할 것 같으면 **고치지 말고 보고**한다.

### 묶음 F — 프론트(frontend-dev)

소유 파일: `frontend/package.json` · `frontend/package-lock.json` · `frontend/tsconfig.app.json` · `frontend/.oxlintrc.json` · `frontend/scripts/verify.mjs`(신설) · 빌드 산출 `frontend/dist`. `frontend/src/**` 변경 0(§2 H의 10건 이하 타입 수정 예외만) · 기존 `frontend/scripts/s*.mjs`·`source-hash.mjs` 변경 0.

- [x] F-0 착수 실측(코드 0): ① 로컬 `node -v`·`npm -v` 기록 ② `npx tsc -p tsconfig.app.json --showConfig`에서 `strict` 유효값 ③ 현재 `npm run lint` 오류·경고 수 ④ §1 ①의 11개 스크립트를 하나씩 실행 — 통과 여부 · 실패 시 종료 코드 · `study.db`를 치운 조건(다른 작업 디렉터리 사본 등 — 원본 DB 무접촉)에서도 끝나는지 · `s30`의 외부 명령 용도 ⑤ `jiti`·`jsdom`의 lock 해석 버전과 `license` ⑥ `git ls-files frontend/dist/.source-hash` 추적 여부 ⑦ `node scripts/source-hash.mjs --check` 현재 종료 코드(0이어야 출발 가능 — 아니면 보고).
- [x] F-1 `package.json` — `typecheck` · `verify` · `lint:ci` 추가(§2 F·I) · `devDependencies`에 `jiti`(+ 조건부 `jsdom`) 명시(§2 G) → `package-lock.json` 해석 버전 무변 확인.
- [x] F-2 `scripts/verify.mjs` 신설 — §2 F(목록 상수 · 순차 · 전부 실행 후 요약 · exit 코드).
- [x] F-3 `tsconfig.app.json` — `strict: true` 명시(§2 H · 오류 수에 따른 분기).
- [x] F-4 `.oxlintrc.json` — `exhaustive-deps` warn 추가 → 총 경고 수 실측 → `lint:ci` 상한 숫자 확정(§2 I).
- [x] F-5 `npm run build` → dist 커밋 대상에 포함(§2 J) → `node scripts/source-hash.mjs --check` 종료 코드 0.
- [x] F-6 자기 점검(로컬에서 CI와 같은 순서): `npm ci` → `typecheck` → `lint:ci` → `verify` → `source-hash --check` → `build` 전부 성공 · 엔트리 청크 Δ 기록(0 예상) · 프론트 잡 명령 목록을 B에 전달.

### 묶음 B — 워크플로·백엔드 잡(backend-dev)

소유 파일: `.github/workflows/ci.yml`(신설) · (§2 D 조건부) `backend/tests/**`의 환경 독립 수정 5건 이하. `backend/` 운영 코드 · `scripts/*.ps1` · `backend/requirements.txt` 변경 0.

- [x] B-0 착수 실측(코드 0): ① stage-65 머지 확인(공용 픽스처·격리 존재) ② `scripts/run-tests.ps1` 전체 실패 0 · `scripts/invariant-scan.ps1` PASS(로컬 기준선) ③ `scripts/invariant-baseline.json`이 추적 중인지 ④ `backend/requirements.txt`만으로 테스트 import가 성립하는지(코드 판독 — `TestClient`가 요구하는 HTTP 클라이언트가 고정 목록에 직접 있는지 포함 · 없으면 보고).
- [x] B-1 `ci.yml` 골격 — §2 B(트리거 · concurrency · permissions · 잡 id/이름 `backend`·`frontend`).
- [x] B-2 `backend` 잡 — §2 D(Python 3.12 · pip 캐시 · 설치 · `python -m pytest -q` · `invariant-scan.ps1`) · step 이름으로 pytest / invariant-scan 구분.
- [x] B-3 `frontend` 잡 — §2 E(F-6이 넘긴 명령 목록 · 순서 고정 · step 분리).
- [x] B-4 첫 실행: 브랜치를 올려 PR을 열고 두 잡 결과 확인 → 러너 환경 때문에 깨지는 테스트는 §2 D 규칙(5건 이하 수정 / 초과 보고) · 수정분은 로컬 `run-tests.ps1`에서도 통과.
- [x] B-5 러너 OS 실측 — §2 C(프론트 잡 ubuntu 1회 비교 → 확정) · 잡별 실행 시간 기록.

### 묶음 V — 검증

- [x] V-1 정상 PR: 두 잡 전 step 통과 · 실행 시간(잡별 · 전체) 기록.
- [x] V-2 깨뜨린 PR: §2 K의 7개를 1개씩 — 각각 **해당 step만** 실패함을 확인(다른 원인으로 먼저 깨지면 무효 · 재시도) → draft PR 닫기 + 임시 브랜치 삭제 확인.
- [x] V-3 로컬 회귀: `scripts/run-tests.ps1` 실패 0 · `invariant-scan` PASS · `npm run build` 성공 · 시작 스크립트 경로(`scripts/ensure-frontend-build.ps1`)가 종전대로 "최신" 판정(해시 일치).
- [x] V-4 stage-reviewer(Opus) 검토 — 특히 ① 워크플로 권한 최소·시크릿 0·서드파티 액션 0 ② 필수 체크 고착 경로(`paths` 필터 · 조건부 skip) 부재 ③ 신선도 검사가 build 앞인지 ④ `--max-warnings` 숫자가 실측값인지 · 기존 disable 무수정 ⑤ verify 목록에서 빠진 스크립트의 사유 ⑥ 명시한 의존의 해석 버전 무변·라이선스 ⑦ 러너 때문에 고친 테스트가 skip·약화가 아닌 환경 독립화인지 ⑧ 소유 파일·§4 경계 준수.

### 묶음 D — 문서

- [x] D-1 이 문서 체크박스 `[x]` · §7 완료 기록(커밋 · 러너 OS 확정값과 근거 · 잡별 실행 시간 · verify 목록 최종 · 경고 상한 숫자 · `strict` 실측 · 명시 의존·라이선스 · 깨뜨린 PR 7건 결과 · 러너 때문에 고친 테스트 목록 · 로컬↔러너 차이 · 미실측 · 검토 결과).
- [x] D-2 `v3.plan.md` — V3-02 항목 `← 완료(날짜): stage-66` 1줄 · §8 V-R5 행에 확정 러너·관찰된 차이 추기 · §2 게이트 G4 충족 여부(필수 체크 등록은 사용자 항목 — 등록 전이면 "워크플로 가동 · 등록 대기"로) 추기.
- [x] D-3 설계 3분할 · 마스터 계획 · 매뉴얼 **무접촉** 확인(diff 0).

## 4. 이 단계에서 하지 않는 것 (불변 규칙 9 — 이 절이 우선)

- **D-V2 결정**(dist를 git에서 빼고 릴리스 산출물로 옮기기) — 건드리지 않는다. 이 stage는 현행(추적 유지)을 전제로 신선도만 본다.
- **배포 자동화** · 릴리스·태그 워크플로 · 아티팩트 업로드 · 커버리지 수집 · 배지 · 알림 연동 · 정기 실행(schedule) · 의존성 자동 갱신 봇.
- **main 보호 규칙 설정** — 사용자 조작(§5). 에이전트가 저장소 설정 API로 대신하지 않는다.
- **새로 드러난 lint 경고·`exhaustive-deps` 지적 고치기** · 기존 disable 주석 정리 — 기준선 고정만.
- **검증 스크립트 본문 수정**(`s*.mjs` — 종료 코드·DB 의존 개선 포함) · DB 필요 4개의 CI 편입(시드 DB 제작) · 프론트 단위 테스트 러너 도입.
- **`scripts/*.ps1` 수정**(리눅스 호환화 포함) · `backlog-scan.ps1`의 CI 편입 · `run-tests.ps1` 변경 — 로컬 절차는 그대로.
- **`backend/requirements.txt` 변경** · 운영 코드 수정 · DDL · API.
- **`.nvmrc`·`.python-version`·pre-commit 훅 신설** · 포매터 도입.
- stage-54 캡처 지시서 · CLAUDE.md · 설계 문서 무접촉.

## 5. DoD

**실행 검증**

1. **정상 PR 통과**: `backend`·`frontend` 두 잡이 PR과 main push에서 돌고 전 step 통과 · 잡별 실행 시간 기록.
2. **깨뜨린 PR**: pytest · invariant-scan · typecheck · lint · verify · dist 신선도 · build **7개 각각**이 해당 step에서 실패함을 1회씩 확인 → 임시 PR 닫힘·브랜치 삭제.
3. **프론트 스크립트**: `npm run typecheck` · `npm run verify` · `npm run lint:ci`가 로컬에서 동작 · `jiti`(+ 해당 시 `jsdom`)가 `devDependencies`에 명시되고 lock 해석 버전 무변.
4. **타입·lint**: `strict` 유효(명시 또는 §2 H 보류 사유 기록) · `exhaustive-deps` warn 가동 + 경고 상한 고정(또는 §2 I 대체 기록).
5. **dist**: 이 PR의 dist가 소스 해시와 일치(`source-hash --check` 0) · 로컬 시작 스크립트 판정 무변.
6. **러너 환경**: OS 확정값·근거·로컬과의 차이가 §7과 `v3.plan.md` V-R5에 기록 · 러너 때문에 약화(skip)된 테스트 0.
7. 로컬 전체 테스트 실패 0 · `invariant-scan` PASS · 운영 코드 diff 0 · 신규 의존 = 명시분뿐(MIT · 해석 버전 무변).

**사용자 조작(구현·머지와 분리 — 이것 없이 stage는 완료 처리)**

8. **main 보호 규칙에 필수 체크 등록**: GitHub 저장소 Settings → Branches(또는 Rulesets) → `main` → "Require status checks to pass" → `backend` · `frontend` 선택. 등록 뒤 임의 PR 1건에서 체크가 "Required"로 표시되는지 확인 → 회신 시 `v3.plan.md` G4에 충족 추기. (저장소에서 Actions가 꺼져 있으면 Settings → Actions에서 허용 — B-4 첫 실행이 돌지 않을 때만 해당.)

## 6. 완료 시 절차

1. `docs/03-release/CHANGELOG.md` 1항목 — **v2.07.4(발행 대기)**(완료 시점의 미발행 stage 상황으로 번호 확정 · stage-65와의 발행 단위 합류 여부는 발행 시점 판정).
2. `VERSION`은 발행 시(release PR)에만 갱신 · tag 동일 · `CLAUDE.md` 머리 버전 줄도 발행 시에만.
3. `docs/01-plan/stage-index.md` 66행 상태·완료일·산출 버전 갱신.
4. `docs/01-plan/backlog.md` — **V3-P1 행을 §1 → §4(종결)로 이동**(`종결(stage-65·66 · 날짜)` — V3-01·V3-02 전건 이행 · 필수 체크 등록이 미회신이면 비고에 "G4 = 사용자 등록 대기" 1구) · V3-P2 행 비고의 "선행 = V3-P1"에 충족 표기 · V3-P4 행 "선행 = V3-02" 충족 표기 · 기준일 줄 추기 · `scripts/backlog-scan.ps1` PASS 확인. 범위 밖 발견(러너에서 드러난 환경 의존 · 새 lint 지적 묶음 · 종료 코드를 안 내는 검증 스크립트)은 `/backlog`로 새 FB 또는 해당 V3 단계 행 비고(이 문서에 구현 추가 금지).
5. 출처 추기 — `v3.plan.md` V3-02 `← 완료` · V-R5 · G4(D-2).
6. 설계 3분할 · 마스터 계획 = **무접촉**(사소 · 계약 변경 0).
7. 매뉴얼 = **갱신 불요**(사용자 대면 변경 0).
8. 완료 보고에 **사용자 조작 안내**(DoD 8 — 3줄)를 포함한다. 다음 = backlog에서 V3-P2·P3 편성(`/stage-plan`).

## 7. 완료 기록

- **커밋·PR**: 구현 커밋(워크플로 + 프론트 스크립트·설정 + dist 해시) · frontend 러너 ubuntu 확정 · 검토 반영 · 완료 절차 문서 · PR #133 · 브랜치 `stage-66-v3-ci-quality-gate`. 깨뜨린 PR = #134(draft · **닫음 · 병합 0 · 브랜치 삭제**).
- **러너 OS 확정(V-R5)**: `backend` = **windows-latest**(`invariant-scan.ps1:96` 역슬래시 경로 — 스크립트 무수정) · `frontend` = **ubuntu-latest**(run 47668334503 — 전 step 통과 · 1분 24초 vs windows 2분 25초 = 약 42% 단축 → §2 C 기준 30% 초과). 확정 구성 실행 run 47669670758: backend 1분 30초 · frontend 1분 27초(전체 약 1분 30초 — 병렬). 첫 실행 run 47668035559(둘 다 windows): backend 1분 8초 · frontend 2분 25초.
- **백엔드 잡**: Python 3.12 · pip 캐시(적중 확인) · `python -m pytest -q` → 러너 **919 passed**(로컬 919와 동일) · **러너 때문에 고친 테스트 0건**(stage-65 격리·스텁으로 충분) · `invariant-scan.ps1` PASS(pwsh 7).
- **프론트 묶음 실측(F-0)**: node v24.19.0 · npm 11.17.0 → 워크플로 Node `24` · `strict` 명시 후 `tsc -b` 오류 0(종전에도 기본 유효) · `.source-hash` 추적 중 · 시작 시 `--check` 0.
- **verify 목록(최종 11 — 뺀 것 0)**: `s30-roundtrip` · `s32-roundtrip-blocks` · `s33-adapter-roundtrip` · `s34-parity` · `s34-paste-check` · `s36-editor-ux` · `s37-custom-blocks` · `s40-toolbar-filter` · `s41-columns-editor` · `s41-columns-roundtrip` · `s47-mark-escape` — 전부 실패 시 0 아닌 종료 코드(소스 판독 + 로컬 실행) · 서버 의존 0 · `s37`·`s41-columns-roundtrip`은 `study.db`가 없으면 실문서 절만 건너뜀 · **`s30`은 `git show 86d171d~1:…`를 읽어 프론트 checkout에 `fetch-depth: 0`**. 러너 소요 약 73초(로컬 30초).
- **lint**: `lint:ci` = `oxlint --max-warnings 21`(실측 총계 21 = only-export-components 15 · exhaustive-deps 4 · no-unused-vars 2 · 오류 0 — 21 통과 · 20 실패 확인) · `react/exhaustive-deps`는 명시 전에도 기본 활성이라 새로 드러난 경고 0(4건이 기준선 · disable 주석 무수정). **편차**: `.oxlintrc.json`에 `ignorePatterns: ["dist/**"]` 추가 — 없으면 추적 중인 dist 번들까지 검사해 경고가 폭증하고 종전 `npm run lint`도 exit 1이었다(검토: 타당 · 기존 `lint`에도 개선).
- **명시 의존**: `jiti ^1.21.7`(MIT) · `jsdom ^29.1.1`(MIT) — lock diff = 루트 devDependencies 2줄뿐(해석 버전 무변) · 엔트리 청크 1,571.48 kB Δ 0(R37).
- **dist**: 해시 입력(`package.json`·lock·`tsconfig.app.json`) 변경 → 재빌드 · 변경된 추적 파일 = `dist/.source-hash` 1개(에셋 파일명 무변) · `--check` 0 · 로컬 `ensure-frontend-build.ps1` "up to date".
- **깨뜨린 PR 7종(V-2 — 5회 실행 · 각 잡의 실패 step이 정확히 해당 step 하나 · 앞 step 성공 · 뒤 step skip)**: run 47668572923 = invariant-scan(src에 색 리터럴 1줄) + lint(scripts에 미사용 변수 → 22 > 21) · run 47668771294 = pytest(실패 테스트 파일 추가) + typecheck(타입 오류 1줄) · run 47668951314 = verify(실패하는 항목을 목록에 추가 — 집계·종료 코드 전파 확인) · run 47669256927 = dist 신선도(src 1줄 추가 · dist 미갱신) · run 47669453463 = build(없는 CSS import — tsc·신선도 통과 뒤 번들 단계 실패). **§2 K 대비 방식 차이**: pytest는 기존 단언 뒤집기 대신 새 실패 테스트 추가 · verify는 기존 스크립트를 깨는 대신 실패 항목 추가(검증 스크립트 본문 무수정 원칙).
- **검토(Opus)**: 조건부 통과 — 치명 0 · 중요 0 · **경미 2 반영**: ① `cancel-in-progress`를 PR 실행에만(main push 실행은 연속 머지에도 커밋마다 완주) ② 잡 `timeout-minutes: 20` + `verify.mjs` 자식 `timeout` 180초 + `process.exitCode`(파이프 출력 잘림 방지). 확인된 것: 권한 `contents: read`·시크릿 0·공식 액션 3종(v7)·`paths` 필터·조건부 skip 0·신선도 검사 build 앞·fork PR 읽기 전용.
- **로컬 회귀(V-3)**: 전체 919 passed · invariant PASS · build 성공 · 시작 스크립트 판정 무변.
- **범위 밖 발견**: `httpx`가 `requirements.txt`에 직접 고정돼 있지 않음(전이 의존) → **FB-53 등재**.
- **main push 실행(DoD 1 마감)**: PR #133 머지 직후 run 47670685112 — backend 1분 32초 · frontend 1분 25초 성공. **미실측**: (없음 — main push 확인됨) · 필수 체크 "Required" 표시(사용자 등록 뒤).
- **사용자 조작(DoD 8)**: GitHub 저장소 Settings → Branches(또는 Rules → Rulesets) → `main` → "Require status checks to pass" → `backend` · `frontend` 선택.
