# Stage 인덱스 (stage-45 A — 전수 1표)

> **사용 규약**: stage 문서를 찾을 때는 이 인덱스부터 — 본문 전체 읽기 금지(경로 확인 후 해당 문서만 부분 읽기).
> 상태의 정본은 각 stage 문서 머리말 "상태" 줄이다 — 이 표는 1줄 압축일 뿐, 재서술하지 않는다.
> 새 stage 편성 시 이 표에 1행 추가가 의무다(버전 영향 핵심/사소 명기 포함 — CHANGELOG 머리 규약 참조).
> **다음 stage는 여기가 아니라 잔여 등록부 `backlog.md`에서 고른다**(stage = 할 일을 정한 뒤 쓰는 산출물 · 편성 = `/stage-plan` · 2026-09-03).

경로: **발행 완료분 = `docs/04-archive/stages/`**(2026-11-10 이동 — stage 1~53·55·56 · 2026-12-06 이동 — stage 57~64 · 2026-12-07 이동 — stage 65·66·67·68·69 · 2026-12-08 이동 — stage 70 · 2026-12-09 이동 — stage 71 · 2026-12-09 이동 — stage 72 · 2026-12-10 이동 — stage 73 · 2026-12-10 이동 — stage 74 · 2026-12-11 이동 — stage 75 · 2026-12-12 이동 — stage 76) · **미완료·발행 대기분 = `docs/01-plan/`**(파일 목록이 정본 — 여기에 번호를 적지 않는다). 발행(VERSION·tag)이 끝난 stage 문서는 release PR에서 `git mv`로 archive에 옮긴다(이동만 — 재작성 금지). 버전 영향(핵심/사소)은 v2.00.1 이후 편성분부터 기재(소급 판정 금지 — CHANGELOG 규약 ③).

| # | 제목 | 버전대 | 상태 | 완료일 | 버전 영향 | 산출 버전 | 파일 |
|---|---|---|---|---|---|---|---|
| 1 | 뼈대 (M1) | v1 | 완료 | | — | | stage-1-skeleton.plan.md |
| 2 | 반입 (M2) | v1 | 완료 | | — | | stage-2-import.plan.md |
| 3 | 학습 루프 (M3) | v1 | 완료 | | — | | stage-3-study-loop.plan.md |
| 4 | 시각화·인쇄·북마크 (M4) | v1 | 완료 | | — | | stage-4-insight-print.plan.md |
| 5 | 복습 (M5) | v1 | 완료 | | — | | stage-5-srs.plan.md |
| 6 | 자동화·다듬기 (M6) | v1 | 완료 | | — | | stage-6-automation.plan.md |
| 7 | 홈 커스터마이즈 (M7) | v1 | 완료 | | — | | stage-7-home-layout.plan.md |
| 8 | LLM 인프라 (M8) | v1.x | 완료 | | — | | stage-8-llm-infra.plan.md |
| 9 | 일상 다듬기 (M9) | v1.x | 완료 | | — | | stage-9-daily-polish.plan.md |
| 10 | 콘텐츠·동기 (M10) | v1.x | 완료 | | — | | stage-10-content-motivation.plan.md |
| 11 | 시험 직전 도구 (M11) | v1.x | 완료 | | — | | stage-11-exam-tools.plan.md |
| 12 | 콘텐츠 확장·도움말 (M12) | v1.x | 완료 | | — | | stage-12-content-help.plan.md |
| 13 | 사설 어댑터 제거·수동 반입 (M13) | v1.x | 완료 | | — | | stage-13-fetch-cleanup-manual-import.plan.md |
| 14 | 큐넷 공식 오픈API 연동 (M14) | v1.x | 완료 | | — | | stage-14-qnet-openapi.plan.md |
| 15 | 멀티 벤더 LLM 엔진: Codex CLI | v1.x | 완료 | 2026-07-28 | — | | stage-15-multi-engine-codex.plan.md |
| 16 | 다양한 문서 포맷 반입 | v1.x | 완료 | 2026-07-29 | — | | stage-16-doc-formats.plan.md |
| 17 | 문서 상호참조·표현 UX | v1.x | 완료 | 2026-08-02 | — | | stage-17-doc-transclusion.plan.md |
| 18 | 해설·정답 보완 플로우 | v1.x | 완료 | 2026-08-02 | — | | stage-18-answer-explanation.plan.md |
| 19 | 응용 모의고사 | v1.x | 완료 | 2026-08-02 | — | | stage-19-applied-exam.plan.md |
| 20 | 반입 자기 개선 루프 | v1.x | 완료 | 2026-08-02 | — | | stage-20-import-self-improve.plan.md |
| 21 | 엔진 운용 제어 | v1.x | 완료 | 2026-08-03 | — | | stage-21-engine-controls.plan.md |
| 22 | LLM 작업 센터 | v1.x | 완료 | 2026-08-05 | — | | stage-22-llm-job-center.plan.md |
| 23 | 대용량 원본 LLM 분할 반입 | v1.x | 완료 | 2026-08-05 | — | | stage-23-llm-split-import.plan.md |
| 24 | 응용 모의고사 누적·1회성 모드 | v1.x | 완료 | 2026-08-05 | — | | stage-24-applied-exam-mode.plan.md |
| 25 | 해설·정답 표시 품질 | v1.x | 완료 | 2026-08-05 | — | | stage-25-explanation-display.plan.md |
| 26 | 문서 인라인 표현 문법 | v1.x | 완료 | 2026-08-15 | — | | stage-26-inline-formatting.plan.md |
| 27 | 편집 가능 미리보기 | v1.x | 완료 | 2026-08-15 | — | | stage-27-editable-preview.plan.md |
| 28 | 디자인 커스터마이즈 2계층 | v1.x | 완료 | 2026-08-15 | — | | stage-28-doc-style.plan.md |
| 29 | 이미지 첨부 | v1.x | 완료 | 2026-08-15 | — | | stage-29-image-upload.plan.md |
| 30 | WYSIWYG 편집 | v1.x | 완료 | 2026-08-15 | — | v1.90.1 | stage-30-wysiwyg.plan.md |
| 31 | 에디터 v2: BlockNote 분석 게이트 | v2.00.0 | 완료 | 2026-08-15 | — | | stage-31-blocknote-analysis.plan.md |
| 32 | 에디터 v2: 변환 계층 | v2.00.0 | 완료 | 2026-08-16 | — | | stage-32-transform-layer.plan.md |
| 33 | 에디터 v2: 노트 저장·표면 골격 | v2.00.0 | 완료 | 2026-08-16 | — | | stage-33-notes-surface.plan.md |
| 34 | 에디터 v2: 노트 방언 이식 | v2.00.0 | 완료 | 2026-08-17 | — | | stage-34-notes-dialect.plan.md |
| 35 | 에디터 v2: documents 탑재 | v2.00.0 | 완료 | 2026-08-19 | — | | stage-35-documents-blocks.plan.md |
| 36 | 에디터 v2: 편집 표면 통합 | v2.00.0 | 완료 | 2026-08-20 | — | | stage-36-surface-unify.plan.md |
| 37 | 에디터 v2: 커스텀 블록 3종 | v2.00.0 | 완료 | 2026-08-22 | — | | stage-37-custom-blocks.plan.md |
| 38 | 에디터 v2: 모바일 마감 | v2.00.0 | 완료 | 2026-08-22 | — | v2.00.0 | stage-38-mobile-v2-closeout.plan.md |
| 39 | FB-2: 저장/취소 상시 버튼 | v2.0.x | 완료 | 2026-08-25 | — | (소급 항목) | stage-39-note-save-controls.plan.md |
| 40 | 툴바 정비 (FB-9·6·11) | v2.0.x | 완료 | 2026-08-25 | — | (소급 항목) | stage-40-editor-toolbar.plan.md |
| 41 | 다단(FB-10) 고정 열 columns | v2.0.x | 완료 | 2026-08-31 | — | (소급 항목) | stage-41-flow-columns.plan.md |
| 42 | 반입 파이프라인 결함 4건 | v2.0.x | 완료 | 2026-08-31 | — | (소급 항목) | stage-42-import-bugfix.plan.md |
| 43 | 구 편집기 퇴역 + 새 노트 편집기 완성 | v2.0.x | 완료 | 2026-09-03 | 핵심 | v2.01.1 (43+46 묶음) | stage-43-editor-retire.plan.md |
| 44 | 문서 체계 재편 1: v1 이력 대이동 | v2.0.x | 완료 | 2026-08-31 | 사소 | v2.00.1 (44+45 묶음) | stage-44-docs-reorg-archive.plan.md |
| 45 | 문서 체계 재편 2: 인덱스·버전 체계 | v2.0.x | 완료 | 2026-09-01 | 사소 | v2.00.1 (44+45 묶음) | stage-45-docs-index-version-scheme.plan.md |
| 46 | 툴바·마이크로마크 피드백 4건 (FB-16~19) | v2.0.x | 완료 | 2026-09-03 | 사소 | v2.01.1 (43+46 묶음) | stage-46-toolbar-micromarks.plan.md |
| 47 | 마크 탈출 제스처 + 원자 가드 구독 정합 + 고아 모듈 정리 (FB-20 · FB-6-후속① · 고아모듈 — FB-14는 정정·종결) | v2.0.x | 완료 | 2026-09-12 | 사소 | v2.01.2 | stage-47-mark-escape.plan.md |
| 48 | 노트 복제 + 편집 표면 다듬기 3건 (FB-2-잔여 · FB-21 · FB-22 · 코드-언어select) | v2.0.x | 완료 | 2026-09-12 | 사소 | v2.01.3→v2.02.1 (2026-09-14 · 48+49+50+51 동시 발행) | stage-48-minor-polish.plan.md |
| 49 | 모바일 전체 내비 드로어 + 코드 블록 구문 강조·복사 + 참조로 붙여넣기 (FB-8 · FB-11-ⓑ · D11-ⓐ) | v2.0.x | 완료 | 2026-09-13 | 사소 | v2.01.3→v2.02.1 (2026-09-14 · 48+49+50+51 동시 발행) | stage-49-mobile-nav-code-highlight-ref-paste.plan.md |
| 50 | 분류 삭제 결함 수정 + 선택형 삭제 (FB-24 ①·②) | v2.0.x | 완료 | 2026-09-13 | 사소 | v2.01.3→v2.02.1 (2026-09-14 · 48+49+50+51 동시 발행) | stage-50-category-delete.plan.md |
| 51 | 탐색 문서 다중 선택 + 일괄 도구 (FB-25) | v2.0.x | 완료 | 2026-09-13 | 핵심 | v2.02.1 (2026-09-14 · 48+49+50+51 한 발행 단위) | stage-51-explore-bulk-select.plan.md |
| 52 | 통합 휴지통: 문서·노트 복원 + 고아 이미지 2단계 정리 (D8-구현 · 불변 규칙 4 개정) | v2.0.x | 완료 | 2026-09-15 | 핵심 | v2.03.1 (2026-09-27 · 52+53 한 발행 단위) | stage-52-trash-orphan-images.plan.md |
| 53 | 휴지통 후속: 전체 비우기 + 진입 경로 (FB-26 · FB-27 · D8 재론 — 불변 규칙 4 재개정) | v2.0.x | 완료 | 2026-09-27 | 사소 | v2.03.1 (2026-09-27 · 52+53 한 발행 단위 · 사소 합류) | stage-53-trash-empty-entry.plan.md |
| 54 | 캡처 파이프라인 1단계: 최소 수직 슬라이스 — 획득 → 원본 보관 → LLM 정제 → 리뷰 → 노트 삽입 (F62 · M39 · 별지 `capture.plan.md` §8 1단계 · R44~R47) | v2.0.x | 착수 전 — **편성 보류(사용자 확정 대기 D-C1~D-C5 · 2026-09-27)** | | 핵심 | 미정 (v2.05.1 예정 — v2.04.1은 stage-56이 발행 · 규약 ② 선점 없음 · stage-59가 먼저 완료되면 v2.06.1) | stage-54-capture-slice-1.plan.md |
| 55 | 반입 화면 통합 1단계: 소스 선택 1동작 + Stepper 1개 + 큐넷 키 인라인 등록 + 드로어 가산 (FB-28 1단계 · FB-29 · FB-30 드로어분) | v2.0.x | 완료 | 2026-11-08 | 사소 | v2.03.2→v2.04.1 (2026-11-09 · 55+56 한 발행 단위 · 사소 합류) | stage-55-import-unified-view.plan.md |
| 56 | 반입 건(import runs) 영속 + 타임라인 카드 + 레거시 큐 이관 (FB-28 2단계 · FB-31 동승 · F63 · M40 · R48 · DDL 2 · API 4) | v2.0.x | 완료 | 2026-11-08 | 핵심 | v2.04.1 (2026-11-09 · 55+56 한 발행 단위) | stage-56-import-runs.plan.md |
| 57 | 반입 사소 묶음: run 목록 `preview_available` + 날짜 키 정합 + 해설 규격 + 작업 센터 run 그룹 (FB-32 · FB-33 · FB-35 ⓐ · FB-36 · DDL 0 · 엔드포인트 0 · 응답 순수 가산 2) | v2.0.x | 완료 | 2026-11-09 | 사소 | v2.04.2→v2.07.2 (2026-12-06 · 57~64 한 발행 단위 · 합류) | stage-57-import-minor-bundle.plan.md |
| 58 | 보안 신뢰 경계 + 데이터 무결성 긴급 묶음: CLI Read 전용 · 경로 id 가드 · Host/Origin 가드 · 업로드 50MB · 의존 갱신 + 잡 TTL · 시험 중복 문항 · 중복 제출 · 새로고침 보류 · 복원 안전 (FB-37 · FB-38 · R49 · DDL 0 · 엔드포인트 0) | v2.0.x | 완료 | 2026-11-10 | 사소 | v2.04.3→v2.07.2 (2026-12-06 · 57~64 한 발행 단위 · 합류) | stage-58-security-integrity.plan.md |
| 59 | 추가 해설 요청: 해설이 보이는 전 화면 [추가 해설] → AI 심화 해설 생성·즉시 저장·영속 표시 (FB-41 · F64 · M41 · R50 · DDL 1 `documents.explanation_extra` · API 3 · 응답 순수 가산 5 · 잡 kind `explain_extra`) | v2.0.x | 완료 | 2026-12-04 | 핵심 | v2.05.1→v2.07.2 (2026-12-06 · 57~64 한 발행 단위 · 합류) | stage-59-extra-explanation.plan.md |
| 60 | 디자인 기반 + 새 비주얼: 토큰 체계(색 3벌 시험지·독서실·다크 + 반경·그림자·포커스 링) · 공용 부품 `components/ui/` · 자체 SVG 아이콘 · 테마 목록(+ 시스템 따름) + 홈 이어하기 막다른 길 (FB-44 · FB-46ⓐ · F65 · M42 · DDL 0 · API 0 · 백엔드 = 상수 동기만) | v2.0.x | 완료 | 2026-12-04 | 핵심 | v2.06.1→v2.07.2 (2026-12-06 · 57~64 한 발행 단위 · 합류) | stage-60-design-foundation.plan.md |
| 61 | 셸·내비: 모바일 탭 라벨 · 드로어 정리(14 → 9 · D-V4 ⓑ)·Esc · 사이드바 그룹 · 제목 위계 · 오버레이 포커스·모달 스택(`useOverlay`) · scrim 토큰 · 개수 배지 색 · 헤더 터치 타깃 + 뒤집기 카드 가려진 면 `inert` (FB-45 · FB-43 동승 · V3-11 일부 흡수 · DDL 0 · API 0 · 백엔드 0) | v2.0.x | 완료 | 2026-12-05 | 사소 | v2.06.2→v2.07.2 (2026-12-06 · 57~64 한 발행 단위 · 합류) | stage-61-shell-nav.plan.md |
| 62 | 화면별 흐름: 탐색 카드·트리 잘림 · 풀이 [다음] 위치(퀴즈·복습·학습) · 문서 스타일 접기 · 검색 스니펫 정리 · 커리큘럼 집계·노드 행 정리 · 설정 그룹 전환형 + 페이지 `h1` · 메뉴 Esc · 터치 타깃 · 뒤집기 카드 역할 · 테마 커스텀 서버 검증 2벌 (FB-46 ⓑ~ⓖ · V3-11 잔여 2건 흡수 · DDL 0 · 신규 엔드포인트 0 · 응답 스키마 0 · 백엔드 2파일) | v2.0.x | 완료 | 2026-12-05 | 사소 | v2.06.3→v2.07.2 (2026-12-06 · 57~64 한 발행 단위 · 합류) | stage-62-screens.plan.md |
| 63 | 문서 제목 규칙 통일 + 반입 중복 판정 개편: 시험 식별 `exam_ref` · 제목 서버 조립 3형식(기출 제목에 주제 없음) · 제목 제외 3단계 판정(식별 일치 · 지문+보기 일치 · 유사 표시만) + 재출제 `reissue_of` 연결 · 미리보기 시험 정보 입력 · 기존 기출 일괄 정리(LLM 0) (FB-47 슬라이스 · F66 · M43 · R51 · DDL 1 `documents.exam_ref` + 인덱스 · API 3 · 스키마 순수 가산 7 · settings 키 1 `exam.profiles` · 잡 kind 0) | v2.0.x | 완료 | 2026-12-06 | 핵심 | v2.07.1→v2.07.2 (2026-12-06 · 57~64 한 발행 단위 · 합류) | stage-63-title-rule-import-dedupe.plan.md |
| 64 | 탐색에서 문서 바로 삭제: 카드 ⋯ 메뉴 [삭제] + 즉시 삭제(확인 모달 없음)·[되돌리기] 알림 띠(탐색 한정 · 하단 고정 · 10초) (FB-50 · 프론트만 · 기존 단건 삭제·복원 훅 재사용 · DDL 0 · 신규 엔드포인트 0 · 백엔드 0 · 신규 의존 0) | v2.0.x | 완료 | 2026-12-06 | 사소 | v2.07.2 (2026-12-06 · 57~64 한 발행 단위) | stage-64-explore-card-delete.plan.md |
| 65 | V3-01 테스트 기반: conftest 공용 픽스처(`migrated_db`·`db_session`·`client`) · 파일 시스템 격리 autouse(5개 디렉터리) · 코어 API 스모크 8라우터 · 쿼리 수 상한 단언 + 사소 결함 동승 — Alembic downgrade 2건 FTS 트리거 보존 · 공용 `ui/Icon` 안쪽 노드 교체 수정 · 환경 의존 테스트 2건 밀폐 (V3-P1 V3-01 · FB-40ⓓ · FB-42 · FB-51 · DDL 0 · API 0 · 운영 백엔드 코드 0 · 신규 의존 0) | v2.0.x | 완료 | 2026-12-07 | 사소 | v2.07.3→v2.07.4 (2026-12-07 · 65+66 한 발행 단위 · 합류) | stage-65-v3-test-foundation.plan.md |
| 66 | V3-02 CI·품질 게이트: GitHub Actions 2잡(백엔드 pytest · invariant-scan / 프론트 typecheck · lint · verify · dist 신선도 · build) · 프론트 `typecheck`·`verify`·`lint:ci` 스크립트 · `strict` 명시 · `exhaustive-deps` warn 기준선 · 전이 의존 명시 (V3-P1 V3-02 · G4 · V-R5 · 선행 = stage-65 · DDL 0 · API 0 · 운영 코드 0 · 사용자 조작 1 = main 필수 체크 등록) | v2.0.x | 완료 (사용자 조작 1 = main 필수 체크 등록 대기) | 2026-12-07 | 사소 | v2.07.4 (2026-12-07 · 65+66 한 발행 단위) | stage-66-v3-ci-quality-gate.plan.md |
| 67 | V3-03 LLM 호출 단일화: 엔진 디스패치·폴백 루프 10묶음(9함수) → 공용 함수 1곳 · 실행기 3종 본체 `llm_runner.py` 이동(잡 결합은 콜백 · `convert_service`에는 같은 이름의 얇은 어댑터로 테스트 패치 지점 유지) · CLI 인자 조립 `claude_cli_adapter` 1곳 + 진단 ping 도구 제한 편입 + 사소 정비 동승 — 테스트 격리 autouse 3상수 · `httpx` 직접 고정 (V3-P2 V3-03 · G2 첫 조각 · FB-40ⓑ · FB-52 · FB-53 · R49 ① · 동작 무변(의도된 변경 1 = ping 인자) · DDL 0 · API 0 · 프론트 0 · 설계 무변) | v2.0.x | 완료 | 2026-12-07 | 사소 | v2.07.5 (2026-12-07 · 단독 발행) | stage-67-v3-llm-runner.plan.md |
| 68 | V3-04 프롬프트 파일화: 코드 인라인 프롬프트 8종(`v3.plan` 6종 + 실측 추가 2 — 해설 규격 블록 · 추가 해설) → `prompts/*.md` 26개 · 신규 잎 모듈 `prompt_store.py`(`read_text` · 캐시 없음 · `{{key}}` 1회 치환) · 엔진별 빌더 10개 = "지시문 + 첨부 꼬리" 2단(조립 함수 1곳 · 엔진×판별군 결정표 1곳 — 빌더 이름·시그니처 유지) · 이동 전 골든 스냅숏으로 바이트 동일 증명 + 사소 정비 동승 — `httpcore` 직접 고정 · 특성 테스트 cp949 tmp 단언 (V3-P2 V3-04 · G2 둘째 조각 · FB-54ⓐⓑ · R7 문구 무변 · 동작 무변(의도된 변경 0) · DDL 0 · API 0 · 프론트 0 · 설계 무변) | v2.0.x | 완료 | 2026-12-07 | 사소 | v2.07.6 (2026-12-07 · 단독 발행) | stage-68-v3-prompt-files.plan.md |
| 69 | V3-05 잡 러너 추출: 잡 레지스트리·큐·워커·취소·일시정지·목록·ETA → 신규 `job_runner.py`(단방향 의존 · kind 10분기 → `register_handler` · `convert_service`에는 같은 이름의 재수출·어댑터로 테스트 패치 지점 유지) · 훅 4종 + 실패 수집을 `on_event` 구독으로 · `is_active` 공개 API · 지연 import 12 → 6 이하 · 세션 저장소 5곳 `TtlStore`(연결 잡 진행 중 만료 금지) · `_source_bytes` 제거 + 잡 종료 시 `convert_tmp/` 잔류 0 · `busy_timeout=5000`·`synchronous=NORMAL` · 워커 사망 감지·재기동 + 사소 정비 동승 — 판별군별 잡 수준 스모크 · 테스트 정비 2 · 주석 위치 (V3-P2 V3-05 · G2 셋째 조각 · FB-40ⓐⓔ · FB-55ⓐ~ⓓ · 이동 전 특성 테스트로 무변 증명 · 의도된 변경 5(지시서 §2 A) · DDL 0 · API 0 · 프론트 0 · 설계 무변) | v2.0.x | 완료 | 2026-12-07 | 사소 | v2.07.7 (2026-12-07 · 단독 발행) | stage-69-v3-job-runner.plan.md |
| 70 | V3-06 잡 영속화: `jobs` 테이블(잡 메타 기록 4시점 · 조회는 메모리 파생 그대로) · 기동 복구 — 대기 잡 재투입(같은 `job_id` · 가능 kind 6 / 세션 의존 4는 불가) · 실행 중이던 잡 `interrupted`(재실행 0) · 반입 건 기동 정리를 "살아 있는 잡이 없는 진행 상태만 `expired`"로 대체 · 2레인(bulk / interactive · 레인당 동시 1) · 종료 행 7일 보존 · 백업 포함 + 복원 후 무력화 · 기동 시 `convert_tmp/` 미참조 파일 청소 + 사소 동승 — 워커 사망 시 CLI 하위 프로세스 종료 · 설계의 낡은 잡 포인터 2곳 정정 (V3-P2 V3-06 · **V3 게이트 G1** · M44 · R52 · FB-56ⓑⓒ · DDL 1 `jobs`(인덱스 0) + Alembic 1 · 신규 엔드포인트 0 · 응답 순수 가산 3 · 잡 kind 0 · 의도된 변경 8(지시서 §2 A) · U1·U2 = 권고안 확정 · 설계 §4.37 `[S70]`) | v2.0.x | 완료 | 2026-12-08 | 핵심 | v2.08.1 (발행 2026-12-08 — 사용자 위임 · 실제 서버 재시작 확인은 발행 뒤) | stage-70-v3-job-persistence.plan.md |
| 71 | V3-07 `convert_service` 분할·공용화: 잎 모듈 5(`fetch_source`·`format_detect`·`llm_output`·`category_path`·`storage_paths`) + `services/jobs/<kind>` 10 + 공용 2·배선 · 디스패치·폴백의 `llm_runner` 이전(실행기 어댑터 3종은 `llm_runner`로 이동 — 정식 경계) · V-R4 이음매 전부 제거 + 테스트 패치 지점 이전(허용 수정 T1~T5) · **`convert_service.py` 소멸(파사드 없음)** · 지연 import 14 → 4 · `routers/notes.py` 로직 → `note_service.py` · 중복 헬퍼 통합 + 사소 정비 동승 — fetch 판별 실패 시 임시 파일 정리 · preview id `fullmatch` · `## 원본 출처` 상수 · `exam_ref` 주석 (V3-P2 V3-07 · **G2 마감** · V-R4 종결 · FB-40ⓒ · FB-49 주석 · FB-55ⓔ · FB-56ⓐ · 이동 전 특성 고정으로 무변 증명 · 의도된 변경 3(지시서 §2 A) · 불변 검사 기준선은 자리 이동만 · DDL 0 · API 0 · 프론트 0 · 설계 계약 무변(내부 포인터만 정정)) | v2.0.x | 완료 | 2026-12-09 | 사소 | v2.08.2 (발행 2026-12-09 — 사용자 상시 위임) | stage-71-v3-convert-split.plan.md |
| 72 | V3-08 세션 연속성: 풀이 세션 3종(`quizSession`·`examSession`·`flashcardSession`) `sessionStorage` 저장·복원(키 3 · 버전 1 · 저장 스키마 화이트리스트 — 채점 전 문항의 정답·해설 0) · 모의고사 = 절대 마감 시각 유지 + 마감 뒤 복원은 자동 제출 대신 확인 창 + 제출 경과 시간 상한 · 퀴즈 문항 시간 기준 재설정 · 복원 안내 1줄 · 퀴즈 `returnTo`(종료 목적지 = 출발 경로 — 시작 호출부 7곳) · 퀴즈 종료 요약 [틀린 N문제 다시 풀기]·[오답노트] · 복습 완료 [오답노트] · 플래시카드 완료 [이어하기로 계속] · 오늘의 복습은 저장 없음 · 브라우저 경고·자동 새로고침 보류 목록 무변 (V3-P3 V3-08 · **V3 게이트 G5** · M45 · V-R3 = 타입 + `verify` 스크립트 · 실화면 실측은 B-0으로 이행 · UX 선택지 6 = 권고안 확정(사후 확인) · DDL 0 · API 0 · 백엔드 0 · 신규 의존 0 · 설계 screens §7·§5.6·§5.7·§5.12 `[S72]`) | v2.0.x | 완료 | 2026-12-09 | 핵심 | v2.09.1 (발행 2026-12-09 — 사용자 상시 위임 · 사용자 확인 2건 발행 뒤) | stage-72-v3-session-continuity.plan.md |
| 73 | 플래시카드 이탈 시 미전송 판정 확정: 앱 안 이동(하단 탭·사이드바·뒤로가기)·범위가 다른 주소에서도 마지막 판정을 세션 종료 전에 전송 — 스토어 `takePending`(읽고 비우기 1회 · 중복 0) + 세션 종료 헬퍼 1개(꺼내기 → 전송 → `reset`) · 이탈 전송 주인 = 페이지 1곳(자식 언마운트 flush 제거) · StrictMode 합성 언마운트 방어(종료 한 틱 지연 + 재마운트 시 취소 — 노트 편집기 선례 변형) + 사소 정비 동승 — `useAppUpdate` 렌더 중 ref 대입 → 효과 · 낡은 위치 포인터 3곳(`.gitignore`·`CategoryPathField`·`schemas/note.py`) (FB-60 ⓐⓑⓒ · FB-40 ⓕ · FB-58 ⓑ · 검증 = `s73-flashcard-leave.mjs` `verify` 편입 · §2 C·D = 권고안 확정(사후 확인) · DDL 0 · API 0 · 백엔드 동작 0 · 신규 의존 0 · 설계 screens §5.7·§7 `[S73]`) | v2.0.x | 완료 | 2026-12-10 | 사소 | v2.09.2 | stage-73-flashcard-flush-minor-fixes.plan.md |
| 74 | V3-16 검색 recall + V3-17 운영 정비 일부: 검색 토큰 전부 AND(3자 이상 = FTS MATCH · 2자 이하 = `title`·`content`·`explanation` LIKE 후필터 · LIKE 폴백도 토큰별 AND + 해설) · 노트 검색 `%`·`_` 글자 그대로 · 삭제 문서로 답안 제출 = 404(쓰기 0) · 링크 프리뷰·URL 반입 = 검증한 주소로만 연결(DNS 재조회 0 · 직접 연결) · `requirements.txt` dev 분리(`pytest`) + 미사용 2 제거(`python-dotenv`·`pydantic-settings`) · 깨진 본문 = 422 `bad_body`(프레임워크 400 포함) · 변환·분할 urlencoded 본문 64KB (V3-P5 V3-16 · V3-17 ②③④⑤ · 후보① 흡수 · stage-58 경미 4·5 · R39·R49 관련 · 의도된 변경 13(지시서 §2 H) · 위임 판정 = 사용자 확정 대기 0 · DDL 0 · 엔드포인트 0 · 응답 스키마 0 · 프론트 0 · 신규 의존 0 · 설계 api §4.3·§4.5·§4.9·§4.12·§4.28·§4.30 + 색인 §3 `[S74]`) | v2.0.x | 완료 | 2026-12-10 | 사소 | v2.09.3 (발행 2026-12-10 — 사용자 상시 위임 · 사용자 확인 2건 발행 뒤) | stage-74-v3-search-recall-ops.plan.md |
| 75 | 잡·백업 계열 백엔드 정비: `backup_service` `engine` 호출 시점 조회(테스트 패치 대상 4곳 `database`로) · `jr` 픽스처 두 레인 유휴 대기 · fetch 성공 시 임시 경로를 정리 목록 1곳에만(경고 로그 중복 해소 + 새 동작 테스트 1) · `upload_service` `SOURCES_IMAGES_DIR` 호출 시점 조회 · 낡은 주석 2곳(+ 테스트 1) · 캡처 문서 `convert_service` 포인터 정정(편성 시 완료) (FB-57 ⓑⓒ · FB-58 ⓐⓒⓓⓔ · DDL 0 · API 0 · 프론트 0 · 신규 의존 0 · 설계 변경 0) | v2.0.x | 완료 | 2026-12-11 | 사소 | v2.09.4 | stage-75-job-backup-hygiene.plan.md |
| 76 | 백엔드 입력 견고성: 검색 토큰 중복 제거 + 앞 64개 상한(초과분 무시 — 짧은 토큰 수백 개 500 해소) · 죽은 별칭 삭제 · 변환·분할 깨진 JSON → 422 `bad_body` · 이미지 업로드 깨진 multipart → 422 `bad_body`(`[S74]` §4.27 문구 무변 번복) · 삭제 문서 학습 이벤트 → 404(쓰기 0 · 사용자 결정) · `active_tmp_paths` 수집 잠금 안 · `SessionLocal` 호출 시점 조회 6모듈(+ 테스트 패치 6곳) (FB-61 ⓐ~ⓔ · FB-62 ⓐⓑ · DDL 0 · API 0(상태 코드 정합만) · 프론트 0 · 신규 의존 0) | v2.0.x | 완료 | 2026-12-12 | 사소 | v2.09.5 | stage-76-backend-input-robustness.plan.md |
| 77 | V3-13 API 타입 생성: OpenAPI 정규화 스냅숏 `frontend/openapi.json`(파이썬 import 덤프 — 서버 구동 0 · 주석 키 제거) → `npm run gen:api`(`openapi-typescript` 정확 고정) → `src/api/schema.gen.ts` → `api/types.ts` = 생성 타입 별칭·재수출만(프론트 전용 = `api/clientTypes.ts` · 드리프트 = `DRIFT-n` 표 · 처분 규칙 §2 F) · `response_model` 의무 규칙 테스트(보강 대상 0 판정 — 누락 11 = 204 9 + 파일·CSV 2) · CI = `backend` pytest 스냅숏 일치 + `frontend` step "API 타입 신선도"(잡 id 무변) · PR-A 백엔드 → PR-B 파이프라인 → PR-C1~C4 영역별 교체 (V3-P4 V3-13 · **V3 게이트 G3** · FB-49 개명 재론 = 하지 않음(계약 변경) · 위임 판정 = 사용자 확정 대기 0 · 사후 확인 3 · DDL 0 · API 0(요청·응답 바이트 0 — 백엔드 앱 코드 diff 0) · 화면 0 · 신규 개발 의존 1 · 설계 색인 §3 `[S77]`) | v2.0.x | 착수 전 | | 사소 | 미정 (v2.09.6 예정) | stage-77-v3-api-types.plan.md |

버전대 경계: stage 1~7 = v1(MVP M1~M7) · 8~30 = v1.x(→ v1.90.1, 2026-08-15) · 31~38 = v2.00.0(에디터 v2, 2026-08-22 발행) · 39~ = v2.0.x. stage 39~42의 산출 버전 "(소급 항목)" = 새 버전 규약 발효(v2.00.1) 전 완료분 — CHANGELOG에 소급 항목만 있고 번호 재부여 없음(규약 ②).
