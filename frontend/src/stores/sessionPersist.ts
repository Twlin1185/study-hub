// stage-72 §2 — 풀이 세션 3종(퀴즈·모의고사·플래시카드)의 sessionStorage 저장·복원 순수 모듈.
//
// React·DOM 최상위 import 0(타입 import만) — `sessionStorage`는 함수 안에서만 접근한다.
// `frontend/scripts/s72-session-persist.mjs`가 jiti로 이 파일을 그대로 로드해 검증한다(§2 M).
//
// 규칙
//  - 저장 변환은 **필드를 하나씩 적는다**(객체 전개 금지) — 서버 타입에 필드가 늘어도 저장소로 새지 않는다.
//  - 불변 규칙 1(§2 D): 채점 전 문항의 정답·해설이 저장소에 없다. 문항 저장 타입에 answer·explanation·
//    explanation_extra 키가 없고(아래 컴파일 타임 단언), 정답이 실리는 자리는 서버의 제출 후 응답
//    (`answers[id].result` · `report`)뿐이다. 플래시카드 뒷면은 불변 1 범위 밖이되, type !== 'flashcard'
//    카드는 뒷면 3필드를 떨어뜨린다(방어).
//  - 버전 불일치·형태 손상 = 폐기(키 삭제 · 초기 상태). 쓰기·읽기 실패 = 저장만 포기(세션은 메모리로 계속).
import type { PersistStorage } from 'zustand/middleware'
import type { AttemptResponse, DocumentType, ExamCut, ExamOrder, ExamSubmitResponse, QuizMode, QuizQuestion } from '../api/types'
import type { ExamFlatItem, ExamSubjectMeta } from './examSession'
import type { FlashcardCard, PendingJudgment } from './flashcardSession'

export const SESSION_PERSIST_VERSION = 1

export const SESSION_KEYS = {
  quiz: 'study-hub:session:quiz',
  exam: 'study-hub:session:exam',
  flashcard: 'study-hub:session:flashcard',
} as const

export type SessionStatus = 'idle' | 'active' | 'finished'

// ---------------------------------------------------------------------------
// 저장 타입 (§2 C 화이트리스트)
// ---------------------------------------------------------------------------

export interface PersistedQuizQuestion {
  document_id: number
  doc_no: string
  type: DocumentType
  title: string
  content: string | null
  choices: string[] | null
  difficulty: number | null
}

export interface PersistedQuizAnswer {
  my_answer: string
  time_spent: number
  // 서버 AttemptResponse 그대로 — 답한 뒤 이미 화면에 공개된 값(§2 D 허용).
  result: AttemptResponse
}

export interface PersistedQuiz {
  status: SessionStatus
  mode: QuizMode | null
  categoryId: number | null
  returnTo: string | null
  questions: PersistedQuizQuestion[]
  currentIndex: number
  answers: Record<number, PersistedQuizAnswer>
  startedAt: number | null
  finishedAt: number | null
}

export interface PersistedExamItem {
  document_id: number
  doc_no: string
  type: DocumentType
  title: string
  content: string | null
  choices: string[] | null
  difficulty: number | null
  subject_category_id: number
  subject_name: string
}

export interface PersistedExam {
  status: SessionStatus
  items: PersistedExamItem[]
  subjectsMeta: ExamSubjectMeta[]
  currentIndex: number
  answers: Record<number, string>
  cut: ExamCut
  timeLimitMinutes: number
  order: ExamOrder
  startedAt: number | null
  deadlineAt: number | null
  finishedAt: number | null
  // 제출 뒤에만 non-null(서버 ExamSubmitResponse).
  report: ExamSubmitResponse | null
  applied: boolean
  appliedRunCategoryId: number | null
}

export interface PersistedFlashcardCard {
  document_id: number
  doc_no: string
  type: DocumentType
  title: string
  embedded: boolean
  content: string | null
  answer: string | null
  explanation: string | null
  explanation_extra: string | null
}

export interface PersistedFlashcard {
  status: SessionStatus
  // category_id(범위 모드) 또는 null(큐 모드).
  scope: number | null
  cards: PersistedFlashcardCard[]
  index: number
  results: Record<number, number>
  pending: PendingJudgment | null
}

// 컴파일 타임 단언 — 저장 문항 타입에 정답·해설 키가 생기면 tsc가 실패한다(§2 M).
type AnswerKeys = 'answer' | 'explanation' | 'explanation_extra'
type NoAnswerKeys<T> = [Extract<keyof T, AnswerKeys>] extends [never] ? true : never
export const NO_ANSWER_KEYS_QUIZ_QUESTION: NoAnswerKeys<PersistedQuizQuestion> = true
export const NO_ANSWER_KEYS_EXAM_ITEM: NoAnswerKeys<PersistedExamItem> = true

// ---------------------------------------------------------------------------
// 저장 변환 (필드 하나씩 — 객체 전개 금지)
// ---------------------------------------------------------------------------

interface QuizSource {
  status: SessionStatus
  mode: QuizMode | null
  categoryId: number | null
  returnTo: string | null
  questions: QuizQuestion[]
  currentIndex: number
  answers: Record<number, PersistedQuizAnswer>
  startedAt: number | null
  finishedAt: number | null
}

export function toPersistedQuiz(s: QuizSource): PersistedQuiz {
  const answers: Record<number, PersistedQuizAnswer> = {}
  for (const key of Object.keys(s.answers)) {
    const a = s.answers[Number(key)]
    answers[Number(key)] = { my_answer: a.my_answer, time_spent: a.time_spent, result: a.result }
  }
  return {
    status: s.status,
    mode: s.mode,
    categoryId: s.categoryId,
    returnTo: s.returnTo,
    questions: s.questions.map((q) => ({
      document_id: q.document_id,
      doc_no: q.doc_no,
      type: q.type,
      title: q.title,
      content: q.content,
      choices: q.choices,
      difficulty: q.difficulty,
    })),
    currentIndex: s.currentIndex,
    answers,
    startedAt: s.startedAt,
    finishedAt: s.finishedAt,
  }
}

interface ExamSource {
  status: SessionStatus
  items: ExamFlatItem[]
  subjectsMeta: ExamSubjectMeta[]
  currentIndex: number
  answers: Record<number, string>
  cut: ExamCut
  timeLimitMinutes: number
  order: ExamOrder
  startedAt: number | null
  deadlineAt: number | null
  finishedAt: number | null
  report: ExamSubmitResponse | null
  applied: boolean
  appliedRunCategoryId: number | null
}

export function toPersistedExam(s: ExamSource): PersistedExam {
  const answers: Record<number, string> = {}
  for (const key of Object.keys(s.answers)) answers[Number(key)] = s.answers[Number(key)]
  return {
    status: s.status,
    items: s.items.map((it) => ({
      document_id: it.document_id,
      doc_no: it.doc_no,
      type: it.type,
      title: it.title,
      content: it.content,
      choices: it.choices,
      difficulty: it.difficulty,
      subject_category_id: it.subject_category_id,
      subject_name: it.subject_name,
    })),
    subjectsMeta: s.subjectsMeta.map((m) => ({ category_id: m.category_id, name: m.name, count: m.count })),
    currentIndex: s.currentIndex,
    answers,
    cut: { subject_min: s.cut.subject_min, pass_avg: s.cut.pass_avg },
    timeLimitMinutes: s.timeLimitMinutes,
    order: s.order,
    startedAt: s.startedAt,
    deadlineAt: s.deadlineAt,
    finishedAt: s.finishedAt,
    report: s.report,
    applied: s.applied,
    appliedRunCategoryId: s.appliedRunCategoryId,
  }
}

interface FlashcardSource {
  status: SessionStatus
  scope: number | null
  cards: FlashcardCard[]
  index: number
  results: Record<number, number>
  pending: PendingJudgment | null
}

export function toPersistedFlashcard(s: FlashcardSource): PersistedFlashcard {
  const results: Record<number, number> = {}
  for (const key of Object.keys(s.results)) results[Number(key)] = s.results[Number(key)]
  return {
    status: s.status,
    scope: s.scope,
    cards: s.cards.map((c) => {
      // 방어(§2 D) — flashcard 타입이 아닌 카드의 뒷면 3필드는 저장하지 않는다.
      const back = c.type === 'flashcard'
      return {
        document_id: c.document_id,
        doc_no: c.doc_no,
        type: c.type,
        title: c.title,
        embedded: c.embedded,
        content: c.content ?? null,
        answer: back ? (c.answer ?? null) : null,
        explanation: back ? (c.explanation ?? null) : null,
        explanation_extra: back ? (c.explanation_extra ?? null) : null,
      }
    }),
    index: s.index,
    results,
    pending: s.pending ? { document_id: s.pending.document_id, q: s.pending.q } : null,
  }
}

// ---------------------------------------------------------------------------
// 복원 검증 (실패 = null) — 새 객체로 다시 조립한다(주입된 임의 키는 버려진다)
// ---------------------------------------------------------------------------

type Obj = Record<string, unknown>

function isObj(v: unknown): v is Obj {
  return typeof v === 'object' && v !== null && !Array.isArray(v)
}
const isStr = (v: unknown): v is string => typeof v === 'string'
const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)
const isBool = (v: unknown): v is boolean => typeof v === 'boolean'
const isStrOrNull = (v: unknown): v is string | null => v === null || isStr(v)
const isNumOrNull = (v: unknown): v is number | null => v === null || isNum(v)
const isIdx = (v: unknown, len: number): v is number =>
  typeof v === 'number' && Number.isInteger(v) && v >= 0 && v < len

const DOC_TYPES = new Set<string>(['concept', 'question', 'past_question', 'flashcard'])
function isDocType(v: unknown): v is DocumentType {
  return isStr(v) && DOC_TYPES.has(v)
}
function isStrArrOrNull(v: unknown): v is string[] | null {
  return v === null || (Array.isArray(v) && v.every(isStr))
}
const QUIZ_MODES = new Set<string>(['sequential', 'random', 'wrong_only', 'bookmarked'])

function restoreStatus(v: unknown): 'active' | 'finished' | null {
  return v === 'active' || v === 'finished' ? v : null
}

function restoreQuizQuestion(v: unknown): PersistedQuizQuestion | null {
  if (!isObj(v)) return null
  if (!isNum(v.document_id) || !isStr(v.doc_no) || !isDocType(v.type) || !isStr(v.title)) return null
  if (!isStrOrNull(v.content) || !isStrArrOrNull(v.choices) || !isNumOrNull(v.difficulty)) return null
  return {
    document_id: v.document_id,
    doc_no: v.doc_no,
    type: v.type,
    title: v.title,
    content: v.content,
    choices: v.choices,
    difficulty: v.difficulty,
  }
}

function restoreMap<T>(v: unknown, pick: (x: unknown) => T | null): Record<number, T> | null {
  if (!isObj(v)) return null
  const out: Record<number, T> = {}
  for (const key of Object.keys(v)) {
    const id = Number(key)
    if (!Number.isFinite(id)) return null
    const val = pick(v[key])
    if (val === null) return null
    out[id] = val
  }
  return out
}

export function restoreQuiz(raw: unknown): PersistedQuiz | null {
  if (!isObj(raw)) return null
  const status = restoreStatus(raw.status)
  if (!status) return null
  if (raw.mode !== null && !(isStr(raw.mode) && QUIZ_MODES.has(raw.mode))) return null
  if (!isNumOrNull(raw.categoryId)) return null
  if (!Array.isArray(raw.questions) || raw.questions.length === 0) return null
  const questions: PersistedQuizQuestion[] = []
  for (const q of raw.questions) {
    const r = restoreQuizQuestion(q)
    if (!r) return null
    questions.push(r)
  }
  if (!isIdx(raw.currentIndex, questions.length)) return null
  const answers = restoreMap<PersistedQuizAnswer>(raw.answers, (a) => {
    if (!isObj(a) || !isStr(a.my_answer) || !isNum(a.time_spent) || !isObj(a.result)) return null
    if (!isBool(a.result.is_correct) || !isStr(a.result.answer)) return null
    return { my_answer: a.my_answer, time_spent: a.time_spent, result: a.result as unknown as AttemptResponse }
  })
  if (!answers) return null
  if (!isNumOrNull(raw.startedAt) || !isNumOrNull(raw.finishedAt)) return null
  return {
    status,
    mode: raw.mode as QuizMode | null,
    categoryId: raw.categoryId,
    returnTo: sanitizeReturnTo(raw.returnTo),
    questions,
    currentIndex: raw.currentIndex,
    answers,
    startedAt: raw.startedAt,
    finishedAt: raw.finishedAt,
  }
}

function restoreExamItem(v: unknown): PersistedExamItem | null {
  const q = restoreQuizQuestion(v)
  if (!q || !isObj(v)) return null
  if (!isNum(v.subject_category_id) || !isStr(v.subject_name)) return null
  return {
    document_id: q.document_id,
    doc_no: q.doc_no,
    type: q.type,
    title: q.title,
    content: q.content,
    choices: q.choices,
    difficulty: q.difficulty,
    subject_category_id: v.subject_category_id,
    subject_name: v.subject_name,
  }
}

export function restoreExam(raw: unknown): PersistedExam | null {
  if (!isObj(raw)) return null
  const status = restoreStatus(raw.status)
  if (!status) return null
  if (!Array.isArray(raw.items) || raw.items.length === 0) return null
  const items: PersistedExamItem[] = []
  for (const it of raw.items) {
    const r = restoreExamItem(it)
    if (!r) return null
    items.push(r)
  }
  if (!Array.isArray(raw.subjectsMeta)) return null
  const subjectsMeta: ExamSubjectMeta[] = []
  for (const m of raw.subjectsMeta) {
    if (!isObj(m) || !isNum(m.category_id) || !isStr(m.name) || !isNum(m.count)) return null
    subjectsMeta.push({ category_id: m.category_id, name: m.name, count: m.count })
  }
  if (!isIdx(raw.currentIndex, items.length)) return null
  const answers = restoreMap<string>(raw.answers, (a) => (isStr(a) ? a : null))
  if (!answers) return null
  if (!isObj(raw.cut) || !isNum(raw.cut.subject_min) || !isNum(raw.cut.pass_avg)) return null
  if (!isNum(raw.timeLimitMinutes)) return null
  if (raw.order !== 'random' && raw.order !== 'sequential') return null
  if (!isNumOrNull(raw.startedAt) || !isNumOrNull(raw.deadlineAt) || !isNumOrNull(raw.finishedAt)) return null
  if (status === 'active' && (raw.startedAt === null || raw.deadlineAt === null)) return null
  let report: ExamSubmitResponse | null = null
  if (raw.report !== null) {
    if (!isObj(raw.report) || !Array.isArray(raw.report.results) || !isObj(raw.report.total)) return null
    report = raw.report as unknown as ExamSubmitResponse
  }
  if (status === 'finished' && report === null) return null
  if (!isBool(raw.applied) || !isNumOrNull(raw.appliedRunCategoryId)) return null
  return {
    status,
    items,
    subjectsMeta,
    currentIndex: raw.currentIndex,
    answers,
    cut: { subject_min: raw.cut.subject_min, pass_avg: raw.cut.pass_avg },
    timeLimitMinutes: raw.timeLimitMinutes,
    order: raw.order,
    startedAt: raw.startedAt,
    deadlineAt: raw.deadlineAt,
    finishedAt: raw.finishedAt,
    report,
    applied: raw.applied,
    appliedRunCategoryId: raw.appliedRunCategoryId,
  }
}

export function restoreFlashcard(raw: unknown): PersistedFlashcard | null {
  if (!isObj(raw)) return null
  const status = restoreStatus(raw.status)
  if (!status) return null
  if (!isNumOrNull(raw.scope)) return null
  if (!Array.isArray(raw.cards) || raw.cards.length === 0) return null
  const cards: PersistedFlashcardCard[] = []
  for (const c of raw.cards) {
    if (!isObj(c)) return null
    if (!isNum(c.document_id) || !isStr(c.doc_no) || !isDocType(c.type) || !isStr(c.title) || !isBool(c.embedded)) return null
    if (!isStrOrNull(c.content) || !isStrOrNull(c.answer) || !isStrOrNull(c.explanation) || !isStrOrNull(c.explanation_extra)) return null
    const back = c.type === 'flashcard'
    cards.push({
      document_id: c.document_id,
      doc_no: c.doc_no,
      type: c.type,
      title: c.title,
      embedded: c.embedded,
      content: c.content,
      answer: back ? c.answer : null,
      explanation: back ? c.explanation : null,
      explanation_extra: back ? c.explanation_extra : null,
    })
  }
  // finished는 index가 마지막 카드를 가리킨다(grade가 index를 올리지 않음) — 범위 검사는 공통.
  if (!isIdx(raw.index, cards.length)) return null
  const results = restoreMap<number>(raw.results, (q) => (isNum(q) ? q : null))
  if (!results) return null
  let pending: PendingJudgment | null = null
  if (raw.pending !== null) {
    if (!isObj(raw.pending) || !isNum(raw.pending.document_id) || !isNum(raw.pending.q)) return null
    pending = { document_id: raw.pending.document_id, q: raw.pending.q }
  }
  return { status, scope: raw.scope, cards, index: raw.index, results, pending }
}

// ---------------------------------------------------------------------------
// returnTo (§2 I)
// ---------------------------------------------------------------------------

/** 문자열 · `/`로 시작 · `//`로 시작하지 않음 · `/quiz/run`이 아님 → 통과, 아니면 null. */
export function sanitizeReturnTo(v: unknown): string | null {
  if (typeof v !== 'string') return null
  if (!v.startsWith('/') || v.startsWith('//')) return null
  const path = v.split(/[?#]/)[0]
  if (path === '/quiz/run') return null
  return v
}

function pathOf(returnTo: string): string {
  return returnTo.split(/[?#]/)[0]
}
function underRoute(path: string, route: string): boolean {
  return path === route || path.startsWith(`${route}/`)
}

/** 종료 버튼 글자 — 목적지에서 파생(§2 I). */
export function returnLabel(returnTo: string | null): string {
  if (returnTo === null) return '퀴즈 설정으로'
  const p = pathOf(returnTo)
  if (p === '/') return '홈으로'
  if (underRoute(p, '/study')) return '학습으로 돌아가기'
  if (underRoute(p, '/review-notes')) return '오답노트로 돌아가기'
  if (underRoute(p, '/exam/run')) return '모의고사 결과로 돌아가기'
  if (underRoute(p, '/curriculum')) return '커리큘럼으로 돌아가기'
  return '돌아가기'
}

// ---------------------------------------------------------------------------
// 타이머 순수 함수 (§2 E)
// ---------------------------------------------------------------------------

/** 마감 판정 — 정각(deadlineAt === now)도 마감으로 본다(화면의 `now >= deadlineAt`과 같다). */
export function isPastDeadline(deadlineAt: number | null, now: number): boolean {
  return deadlineAt !== null && deadlineAt <= now
}

/** 제출 `elapsed_seconds` = `min(now, deadlineAt) − startedAt`(상한 = 제한 시간), 초 단위 반올림 · 0 미만 없음. */
export function examElapsedSeconds(startedAt: number | null, deadlineAt: number | null, now: number): number {
  if (startedAt === null) return 0
  const end = deadlineAt === null ? now : Math.min(now, deadlineAt)
  return Math.max(0, Math.round((end - startedAt) / 1000))
}

// ---------------------------------------------------------------------------
// 안전 저장소 (PersistStorage) — 예외 0
// ---------------------------------------------------------------------------

let warned = false
function warnOnce(what: string, e: unknown) {
  if (warned) return
  warned = true
  console.warn(`[session-persist] ${what} — 이 세션은 새로고침 복원 없이 메모리로만 계속됩니다.`, e)
}

function removeKey(key: string) {
  try {
    if (typeof sessionStorage !== 'undefined') sessionStorage.removeItem(key)
  } catch {
    // 접근 불가 — 흡수.
  }
}

/**
 * persist용 저장소. getItem은 읽기·파싱·버전·형태 검증을 전부 감싸 실패 시 키를 지우고 null을 돌려준다
 * (예외 0 → hydrate가 항상 끝난다). setItem은 idle이면 키 삭제, 아니면 저장 · 예외는 흡수한다.
 */
export function createSessionStorage<P extends { status: SessionStatus }>(
  key: string,
  restore: (raw: unknown) => P | null,
): PersistStorage<P> {
  return {
    getItem: () => {
      try {
        if (typeof sessionStorage === 'undefined') return null
        const text = sessionStorage.getItem(key)
        if (text === null) return null
        const parsed: unknown = JSON.parse(text)
        if (!isObj(parsed) || parsed.version !== SESSION_PERSIST_VERSION) {
          removeKey(key)
          return null
        }
        const state = restore(parsed.state)
        if (!state) {
          removeKey(key)
          return null
        }
        return { state, version: SESSION_PERSIST_VERSION }
      } catch (e) {
        removeKey(key)
        warnOnce('저장된 세션을 읽지 못했습니다', e)
        return null
      }
    },
    setItem: (_name, value) => {
      try {
        if (typeof sessionStorage === 'undefined') return
        if (value.state.status === 'idle') {
          sessionStorage.removeItem(key)
          return
        }
        sessionStorage.setItem(key, JSON.stringify({ state: value.state, version: SESSION_PERSIST_VERSION }))
      } catch (e) {
        warnOnce('세션 저장에 실패했습니다', e)
      }
    },
    removeItem: () => removeKey(key),
  }
}

export const quizSessionStorage = createSessionStorage<PersistedQuiz>(SESSION_KEYS.quiz, restoreQuiz)
export const examSessionStorage = createSessionStorage<PersistedExam>(SESSION_KEYS.exam, restoreExam)
export const flashcardSessionStorage = createSessionStorage<PersistedFlashcard>(
  SESSION_KEYS.flashcard,
  restoreFlashcard,
)
