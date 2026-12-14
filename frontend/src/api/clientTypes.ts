// 프론트 전용 타입의 집 — OpenAPI가 기술하지 않는 모양(stage-77 §2 E).
// 분류: ① 쿼리 파라미터 묶음·함수 인자 모양  ② UI 파생 유니온·라벨 키  ③ 백엔드 Any/Dict의 프론트 해석  ④ 백엔드 str의 프론트 좁히기 유니온(§2 F ⓓ)
// types.ts와 type-only 순환 import(값 import 없음 — 컴파일 시 소거).
import type { ExamKind, LlmFallbackPolicy, QuizSessionRequest, StageCount, SubjectRange } from './types'

// ==== 분류 1 — 쿼리·인자 묶음 ====

// [분류 1] DocumentListFilters
export interface DocumentListFilters {
  category_id?: number
  deep?: boolean
  type?: DocumentType
  tag?: string
  orphan?: boolean
  bookmarked?: boolean
  page?: number
  size?: number
}

// [분류 1] ReviewNoteFilters
export interface ReviewNoteFilters {
  resolved?: boolean
  wrong_reason?: WrongReason
  category_id?: number
  page?: number
  size?: number
}

// [분류 1] QuizTypeFilter
// quiz/session·exam/session 요청의 types 필터 — 서버가 받는 값(question·past_question)만.
export type QuizTypeFilter = NonNullable<QuizSessionRequest['types']>

// ==== 분류 2 — UI 파생 유니온·라벨 키 ====

// [분류 2] MarkdownScale
// 렌더 전용 크기 확장 — 기존 설정 계약 FontScale(3단계)은 불변, MarkdownView의 scale prop만
// 문서 스타일 size(xl 포함)를 받을 수 있게 넓힌다(설계 §4.26 ①·②-3 ⓑ).
export type MarkdownScale = FontScale | 'xl'

// [분류 2] LevelHint
export type LevelHint = '자격증' | '시험' | '과목' | '단원'

// ==== 분류 3 — 백엔드 Any/Dict의 프론트 해석 ====

// [분류 3] SettingsResponse
// settings는 key-value 저장이라 응답 스키마가 고정되어 있지 않음. 현재 알려진 키만 타입에 반영.
export interface SettingsResponse {
  'exam.profiles'?: ExamProfiles
  'srs.daily_limit'?: number
  'quiz.default_count'?: number
  // 설계 §4.10 — 값은 문자열 "daily"(자동 백업 활성) | ""(비활성). 백엔드 기동 훅이
  // `auto != "daily"`면 early return하므로 boolean이 아닌 이 문자열 계약을 그대로 따라야 한다.
  'backup.auto'?: string
  'ddays.custom'?: CustomDDay[]
  // ---- LLM 엔진 설정 (설계 §4.11, S8) ----
  'llm.priority'?: LlmPriority
  'llm.fallback'?: LlmFallbackPolicy
  'llm.api_model'?: string
  // ---- 엔진 운용 제어 (설계 §4.23, S21, F47) ----
  // 부정 목록(결정 ①) — 레지스트리 등재 id만 쓴다(알 수 없는 id는 서버가 무시). 빈 배열·키
  // 부재 = 전 엔진 활성.
  'llm.disabled'?: LlmEngineId[]
  // 엔진id → 선택 모델id(결정 ③). legacy `llm.api_model`은 읽기 별칭으로만 남고 이 키에는
  // 쓰지 않는다(§4.23 ⓑ).
  'llm.models'?: Partial<Record<LlmEngineId, string>>
  // ---- 학습 UX (설계 §4.12, S9) ----
  // 정답 시 1.5초 자동 다음(오답은 항상 정지). 기본 off.
  'quiz.auto_advance'?: QuizAutoAdvance
  // 본문 글자 크기 3단계(문서 상세·학습 모드 공통). 기본 default.
  'study.font_scale'?: FontScale
  // ---- 일일 목표 (설계 §4.13, S10, F26) ----
  // 양의 정수, 미설정·0 = 목표 없음. 시간은 "문제 풀이 시간 기준"(개념 열람 시간 미측정).
  'goal.daily_questions'?: number
  'goal.daily_minutes'?: number
  // ---- D-Day 복습 강도 조절 (설계 §4.14, S11, F16) ---- 기본 'on'.
  'srs.dday_boost'?: 'on' | 'off'
  // ---- 전역 앱 테마 커스텀 (설계 §4.26 [S28] ③, F53) ----
  // 라이트·다크 각각 별도 저장, 미설정 테마·항목 = 기본 토큰 상속. 배경·서피스는 자유 색
  // (서버가 글자색과의 명도 대비 검증 — 미달 422), 글자색·강조색은 팔레트/프리셋 값만(자유 hex
  // 422). 프리셋도 저장 형태는 이 키의 값과 동일(§4.26 ③). null = 복구 경로([기본값으로
  // 되돌리기]의 저장 형태 — 백엔드 settings_service._validate_theme_custom이 None을 검증 없이
  // 통과시킨다).
  'ui.theme_custom'?: ThemeCustom | null
  [key: string]: unknown
}

// [분류 3] CustomDDay
// 임의 D-Day(§4.10, §5.11) — settings.ddays.custom = [{id, label, date}]
export interface CustomDDay {
  id: string
  label: string
  date: string
}

// [분류 3] ThemeCustom
export interface ThemeCustom {
  light?: ThemeCustomPalette
  dark?: ThemeCustomPalette
}

// [분류 3] ThemeCustomPalette
export interface ThemeCustomPalette {
  font?: DocFont
  size?: DocSize
  bg?: string
  surface?: string
  text?: PaletteColorName
  accent?: PaletteColorName
}

// [분류 3] ExamProfile
// stage-63(api §4.36 ⑤) — 설정 키 exam.profiles. 쓰기는 반입 시험 정보·제목 정리 적용이 서버에서 병합한다
// (프론트가 PUT으로 직접 쓰지 않는다). 읽기 = 과목 표 편집 초기값.
export interface ExamProfile {
  rounds?: Record<string, string>
  subjects?: Partial<Record<ExamKind, SubjectRange[]>>
}

// [분류 3] ExamProfiles
export type ExamProfiles = Record<string, ExamProfile>

// [분류 3] SettingsPatch
export type SettingsPatch = Partial<SettingsResponse>

// [분류 3] QuizAutoAdvance
// S9(F36-⑥⑨) settings 값 타입.
export type QuizAutoAdvance = 'on' | 'off'

// [분류 3] FontScale
export type FontScale = 'small' | 'default' | 'large'

// [분류 3] PaletteColorName
// 백엔드 settings_service.py 대조 완료(2026-08-13, 검토 치명-1 수정) — 서버 허용 키는
// {font,size,bg,surface,text,accent}뿐이다(_THEME_OVERRIDE_KEYS) — **`fontSize`가 아니라
// `size`**이며 문서 스타일과 동일한 4단계(THEME_SIZES = DOC_STYLE_SIZES 그대로)라 DocSize를
// 그대로 재사용한다. 글자색·강조색은 F52 팔레트 7색 이름 재사용(DocBg와 같은 값 집합, 자유 hex
// 금지)이고, 배경·서피스만 자유 hex + 서버 대비 검증.
// 팔레트 색 이름(F52 7색) — 문서 bg(DocBg)·전역 테마 text/accent가 공유하는 값 집합.
export type PaletteColorName = DocBg

// [분류 3] CategoryStageProgress
export interface CategoryStageProgress {
  concept: StageCount
  question: StageCount
  past_question: StageCount
}

// [분류 3] LlmJobRef
// kind별 참조 id(§4.24 ⓓ 표) — [화면으로 이동]·복원 훅 공유 키. 모르는/없는 필드는 생략된다
// (필드 유무로 렌더를 결정하는 기존 관례, §4.17② 참고).
export interface LlmJobRef {
  preview_id?: string | null
  document_id?: number | null
  gen_id?: string | null
  reg_id?: string | null
  key_id?: string | null
  // S23(§4.25) — split_analyze 잡의 참조. ref 표 원문은 "ref는 split_id"뿐이라 다른 필드와 동일한
  // optional 관례로 추가한다.
  split_id?: string | null
}

// [분류 3] ImproveHunk
export interface ImproveHunk {
  before: string
  after: string
}

// [분류 3] ImproveProposalPayload
// kind별 payload — casebook만 entry_markdown, prompt_edit만 hunks(+preview_after·policy_check
// 서버 합성), code_issue만 repro_markdown이 채워진다(§4.22 ②·③). 프론트는 kind로 분기해 읽는다.
export interface ImproveProposalPayload {
  entry_markdown?: string
  hunks?: ImproveHunk[]
  repro_markdown?: string
}

// [분류 3] SubjectTable
// 설정 키 exam.profiles 의 과목 표 부분 — {종목: {필기|실기: 구간[]}}.
export type SubjectTable = Record<string, Partial<Record<ExamKind, SubjectRange[]>>>

// ==== 분류 4 — 백엔드 str의 프론트 좁히기 유니온 ====

// [분류 4] DocumentType
export type DocumentType = 'concept' | 'question' | 'past_question' | 'flashcard'

// [분류 4] RelationType
// direction: 'from' = 이 문서가 관계를 선언(예: 개념이 "explains") / 'to' = 상대가 선언.
// DELETE /documents/{id}/relations/{to_id}는 direction:'from'인 관계만 해제 가능(백엔드
// remove_relation이 from_document_id==현재 문서인 행만 대상으로 함) — UI에서 구분해야 한다.
export type RelationType = 'explains' | 'related' | 'prerequisite'

// [분류 4] DerivedRelationType
// 파생 관계(F43, 설계 §4.19 ⑥) — 본문 임베드 `![[DOC-…]]`를 저장 시 스캔해 만드는 인덱스 행
// (created_by='embed'). 사용자가 직접 선택·해제할 수 없고, 문서 상세의 역참조 목록·삭제 경고에만
// 쓰인다. 그래서 사용자 선택용 RelationType과 분리한다.
export type DerivedRelationType = 'embeds'

// [분류 4] ImportedRelationType
// stage-63 — 'reissue_of' = 같은 문제의 다른 회차(반입 커밋이 만든다 · 수동 생성 불가). 표시 라벨만
// 있고 사용자 선택지(RelationType)에는 넣지 않는다.
export type ImportedRelationType = 'reissue_of'

// [분류 4] AnyRelationType
export type AnyRelationType = RelationType | DerivedRelationType | ImportedRelationType

// [분류 4] DocFont
// documents.style TEXT NULL 컬럼 — JSON 직렬화. 부분 지정 허용(있는 키만) · null = 전체 해제.
// 화이트리스트 밖 값(임의 hex 등)은 서버가 422로 거부한다(§4.26 ①).
export type DocFont = 'sans' | 'serif' | 'mono'

// [분류 4] DocSize
export type DocSize = 'small' | 'default' | 'large' | 'xl'

// [분류 4] DocBg
export type DocBg = 'red' | 'orange' | 'yellow' | 'green' | 'blue' | 'purple' | 'gray'

// [분류 4] ImportItemStatus
export type ImportItemStatus = 'ok' | 'duplicate_suspect' | 'error'

// [분류 4] ImportAction
export type ImportAction = 'new' | 'skip' | 'merge'

// [분류 4] ImportItemWarning
// S15(설계 §4.17 ⑤·⑥, R7 보강) — 변환 신뢰 게이트 경고. 변환 파이프라인(convert·fetch) preview
// 항목에만 존재하고, 직접 업로드 JSON에는 필드 자체가 없다(비적용). 모르는 값은 무시(전방 호환,
// alternatives 관례). solved_answer·fabrication_suspect는 프론트가 기본 반입 제외로 렌더하고,
// match_unavailable은 배지·안내만(기본 포함 유지) — 판정 규칙은 §4.17이 단일 출처.
// stage-42(B4-S7/S1) 추가 — 'no_category'(분류 제안 0건) · 'category_malformed'(제안 형식
// 오류를 항목 error가 아니라 경고로 강등, 회수 가능분은 그대로 반영). 배지·안내 문구만이고
// 반입 자체를 막지 않는다.
export type ImportItemWarning =
  | 'solved_answer'
  | 'fabrication_suspect'
  | 'match_unavailable'
  | 'no_category'
  | 'category_malformed'
  // stage-63(api §4.36 ⑦) — 5종 모두 표시만(기본 반입 제외 대상 아님).
  | 'exam_unidentified'
  | 'exam_malformed'
  | 'exam_ref_mismatch'
  | 'title_rule_miss'
  | 'title_is_content'

// [분류 4] ExamContextNeed
export type ExamContextNeed = 'cert' | 'year' | 'round' | 'kind'

// [분류 4] StudyItemStatus
export type StudyItemStatus = 'not_started' | 'in_progress' | 'done'

// [분류 4] AttemptMode
// 'study' = 학습 모드 인라인 문제 제출 (백엔드 AttemptCreate.mode 허용값, 설계 §5.5)
export type AttemptMode = 'quiz' | 'review' | 'flashcard' | 'study'

// [분류 4] WrongReason
export type WrongReason = '개념부족' | '실수' | '함정' | '시간부족'

// [분류 4] LlmEngine
// 파일 업로드/URL 반입 모두에서 선택 가능한 엔진 (POST /convert, POST .../regenerate 공통).
// 'auto' = 우선순위 설정(llm.priority) 따름 — 기본값. 'cli'|'api'는 legacy 별칭(서버가 읽기 시
// claude-cli/claude-api로 매핑 — 설계 §4.17①, 422 아님) — 신규 엔진 id도 함께 허용한다.
export type LlmEngine = 'auto' | LlmEngineId | 'cli' | 'api'

// [분류 4] LlmEngineId
// S15(설계 §4.17①) — 엔진 레지스트리 id. F34 cli|api 이항 가정 해체.
export type LlmEngineId = 'claude-cli' | 'claude-api' | 'codex-cli'

// [분류 4] LlmPriority
// settings `llm.priority` 신 규격 — 엔진 id 배열(순서=시도 순서). legacy 스칼라('cli'|'api')는
// 서버가 읽기 시 배열로 매핑하고, 쓰기는 항상 이 배열 형식(설계 §4.17①) — 프론트는 이 필드를
// 직접 읽지 않고 항상 정규화된 `LlmStatusResponse.priority`를 단일 출처로 사용한다.
export type LlmPriority = LlmEngineId[]

// [분류 4] FetchAdapterId
// S13: 사설 사이트 어댑터 제거 — 등록 어댑터는 qnet 단독(설계 §4.13, 계획서 §14 F35-2).
export type FetchAdapterId = 'qnet'

// [분류 4] LlmJobKind
// 전역 잡 목록·취소·대기열 일시정지·요청 단위 model 오버라이드. 신규 엔드포인트 4개는 전부
// LLM 0·DB 0(인메모리 조회·플래그) — §4.24 ⓐ. 전 kind 9종(S23 — 'split_analyze' 합류, §4.25)이
// 같은 잡 큐·레코드를 공유하므로 목록 1개가 전 kind를 덮는다(현행 실측).
export type LlmJobKind =
  | 'convert'
  | 'fetch'
  | 'regenerate'
  | 'answer_key'
  | 'explain'
  | 'applied_exam'
  | 'improve_proposal'
  | 'improve_regression'
  // S23(§4.25 ㉱, F49) — 대용량 원본 분할 반입의 LLM 정밀 분석 잡(휴리스틱·조각 변환은 잡 kind가
  // 아니다: 전자는 동기 LLM 0, 후자는 기존 'convert' 잡 재사용).
  | 'split_analyze'
  // S59(§4.35, F64) — 추가 해설 생성 잡(ref.document_id).
  | 'explain_extra'

