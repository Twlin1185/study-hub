// stage-72 — **세션 저장·복원 순수 모듈 검증**(V-R3 · §2 M). 실행: `node scripts/s72-session-persist.mjs`(frontend/).
//
// DOM 없이 `src/stores/sessionPersist.ts`를 jiti로 그대로 로드해 돌린다(React·DOM import 0 모듈).
//
//   ⓐ 저장 결과 3종의 키 집합이 §2 C와 정확히 일치(문항·카드 원소 포함)
//   ⓑ 입력 문항·시험 문항에 answer·explanation·explanation_extra·임의 키를 주입해도 저장 결과에 없다
//   ⓒ 미답 문항 id에 대해 저장 JSON 문자열에 주입한 정답 표식이 0회
//   ⓓ type !== 'flashcard' 카드의 뒷면 3필드 탈락
//   ⓔ cardShownAt·flipped·restored 미저장
//   ⓕ 버전 불일치·필수 필드 누락·인덱스 범위 밖·status 어휘 밖 → 복원 null
//   ⓖ 왕복(저장 → 복원)이 저장 필드에서 동치
//   ⓗ sanitizeReturnTo 표  ⓘ returnLabel 표  ⓙ 마감 판정·elapsed 상한 순수 함수
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import path from 'node:path'
import { isDeepStrictEqual } from 'node:util'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const FRONT = path.resolve(HERE, '..')
const SRC = path.join(FRONT, 'src')

const require = createRequire(path.join(FRONT, 'package.json'))
const jitiBabelTransform = require('jiti/dist/babel')
const jiti = require('jiti')(path.join(FRONT, 'scripts/_loader.cjs'), {
  interopDefault: true,
  esmResolve: true,
  cache: true,
  requireCache: true,
  extensions: ['.js', '.mjs', '.cjs', '.ts', '.mts', '.cts', '.tsx', '.jsx', '.json'],
  transform: (topts) => jitiBabelTransform(topts),
})

const sp = jiti(path.join(SRC, 'stores/sessionPersist.ts'))

let pass = 0
let fail = 0
function ok(name, cond, detail = '') {
  if (cond) {
    pass++
  } else {
    fail++
    console.log(`FAIL ${name}${detail ? ` — ${detail}` : ''}`)
  }
}
const keys = (o) => Object.keys(o).sort()
const sameKeys = (o, list) => isDeepStrictEqual(keys(o), [...list].sort())

// ---- 픽스처 ----
const LEAK = 'LEAK_ANSWER_MARKER_7f3a'
function quizQ(id, extra = {}) {
  return {
    document_id: id, doc_no: `Q-${id}`, type: 'question', title: `t${id}`, content: `c${id}`,
    choices: ['a', 'b', 'c', 'd'], difficulty: 2, ...extra,
  }
}
const attempt = { is_correct: true, answer: '1', explanation: 'exp', review_note_id: null, srs: null }
const quizSrc = (over = {}) => ({
  status: 'active', mode: 'sequential', categoryId: 3, returnTo: '/study/3',
  questions: [quizQ(1), quizQ(2), quizQ(3)], currentIndex: 1,
  answers: { 1: { my_answer: '1', time_spent: 5, result: attempt } },
  startedAt: 1000, finishedAt: null, cardShownAt: 5555, restored: true, ...over,
})
function examItem(id, extra = {}) {
  return { ...quizQ(id), subject_category_id: 9, subject_name: '과목A', ...extra }
}
const examSrc = (over = {}) => ({
  status: 'active', items: [examItem(1), examItem(2)], subjectsMeta: [{ category_id: 9, name: '과목A', count: 2 }],
  currentIndex: 0, answers: { 1: '2' }, cut: { subject_min: 40, pass_avg: 60 }, timeLimitMinutes: 30, order: 'random',
  startedAt: 1000, deadlineAt: 1000 + 30 * 60_000, finishedAt: null, report: null, applied: false,
  appliedRunCategoryId: null, restored: true, ...over,
})
function card(id, type = 'flashcard', extra = {}) {
  return { document_id: id, doc_no: `F-${id}`, type, title: `f${id}`, embedded: true, content: 'c',
    answer: 'ANS', explanation: 'EXP', explanation_extra: 'EXTRA', ...extra }
}
const flashSrc = (over = {}) => ({
  status: 'active', scope: null, cards: [card(1), card(2)], index: 1, results: { 1: 4 },
  pending: { document_id: 1, q: 4 }, flipped: true, restored: true, ...over,
})

const QUIZ_KEYS = ['status', 'mode', 'categoryId', 'returnTo', 'questions', 'currentIndex', 'answers', 'startedAt', 'finishedAt']
const QUIZ_Q_KEYS = ['document_id', 'doc_no', 'type', 'title', 'content', 'choices', 'difficulty']
const EXAM_KEYS = ['status', 'items', 'subjectsMeta', 'currentIndex', 'answers', 'cut', 'timeLimitMinutes', 'order',
  'startedAt', 'deadlineAt', 'finishedAt', 'report', 'applied', 'appliedRunCategoryId']
const EXAM_ITEM_KEYS = [...QUIZ_Q_KEYS, 'subject_category_id', 'subject_name']
const FLASH_KEYS = ['status', 'scope', 'cards', 'index', 'results', 'pending']
const FLASH_CARD_KEYS = ['document_id', 'doc_no', 'type', 'title', 'embedded', 'content', 'answer', 'explanation', 'explanation_extra']

// ⓐ 키 집합
const pq = sp.toPersistedQuiz(quizSrc())
const pe = sp.toPersistedExam(examSrc())
const pf = sp.toPersistedFlashcard(flashSrc())
ok('ⓐ quiz 키', sameKeys(pq, QUIZ_KEYS), keys(pq).join())
ok('ⓐ quiz 문항 키', pq.questions.every((q) => sameKeys(q, QUIZ_Q_KEYS)))
ok('ⓐ quiz 답 키', sameKeys(pq.answers[1], ['my_answer', 'time_spent', 'result']))
ok('ⓐ exam 키', sameKeys(pe, EXAM_KEYS), keys(pe).join())
ok('ⓐ exam 문항 키', pe.items.every((q) => sameKeys(q, EXAM_ITEM_KEYS)))
ok('ⓐ flashcard 키', sameKeys(pf, FLASH_KEYS), keys(pf).join())
ok('ⓐ flashcard 카드 키', pf.cards.every((c) => sameKeys(c, FLASH_CARD_KEYS)))

// ⓑ·ⓒ 주입 방어
const inject = { answer: LEAK, explanation: LEAK, explanation_extra: LEAK, bogus: LEAK }
const pq2 = sp.toPersistedQuiz(quizSrc({ questions: [quizQ(1, inject), quizQ(2, inject), quizQ(3, inject)] }))
const pe2 = sp.toPersistedExam(examSrc({ items: [examItem(1, inject), examItem(2, inject)] }))
ok('ⓑ quiz 주입 키 0', pq2.questions.every((q) => sameKeys(q, QUIZ_Q_KEYS)))
ok('ⓑ exam 주입 키 0', pe2.items.every((q) => sameKeys(q, EXAM_ITEM_KEYS)))
// 미답 문항(2·3 / 2)만 보는 ⓒ — 답한 1번 result는 서버 응답이라 별도(주입 대상 아님)
ok('ⓒ quiz JSON에 표식 0회', !JSON.stringify(pq2).includes(LEAK))
ok('ⓒ exam JSON에 표식 0회', !JSON.stringify(pe2).includes(LEAK))
const roundQ = sp.restoreQuiz(JSON.parse(JSON.stringify(pq2)))
ok('ⓒ 복원본에도 표식 0회', roundQ !== null && !JSON.stringify(roundQ).includes(LEAK))
// 저장소에 주입된 오염 JSON을 복원해도 키가 새지 않는다
const dirty = JSON.parse(JSON.stringify(pq))
dirty.questions[0].answer = LEAK
dirty.questions[0].explanation = LEAK
const restoredDirty = sp.restoreQuiz(dirty)
ok('ⓒ 오염 저장본 복원 시 정답 키 제거', restoredDirty !== null && !JSON.stringify(restoredDirty).includes(LEAK))

// ⓓ flashcard 방어
const pf2 = sp.toPersistedFlashcard(flashSrc({ cards: [card(1, 'flashcard'), card(2, 'question'), card(3, 'concept')] }))
ok('ⓓ flashcard 카드 뒷면 유지', pf2.cards[0].answer === 'ANS' && pf2.cards[0].explanation === 'EXP' && pf2.cards[0].explanation_extra === 'EXTRA')
ok('ⓓ 비 flashcard 뒷면 3필드 탈락', pf2.cards.slice(1).every((c) => c.answer === null && c.explanation === null && c.explanation_extra === null))
ok('ⓓ 문자열에 비 flashcard 뒷면 표식 없음', (() => {
  const s = JSON.stringify(sp.toPersistedFlashcard(flashSrc({ cards: [card(1, 'flashcard'), card(2, 'question', { answer: LEAK, explanation: LEAK, explanation_extra: LEAK })] })))
  return !s.includes(LEAK)
})())
const dirtyF = JSON.parse(JSON.stringify(pf2))
dirtyF.cards[1].answer = LEAK
const restoredDirtyF = sp.restoreFlashcard(dirtyF)
ok('ⓓ 오염 저장본 복원 시 비 flashcard 뒷면 제거', restoredDirtyF !== null && !JSON.stringify(restoredDirtyF).includes(LEAK))

// ⓔ 런타임 필드 미저장
const all = JSON.stringify([pq, pe, pf])
ok('ⓔ cardShownAt 미저장', !all.includes('cardShownAt'))
ok('ⓔ flipped 미저장', !all.includes('flipped'))
ok('ⓔ restored 미저장', !all.includes('restored'))

// ⓕ 폐기 조건 → null
const J = (o) => JSON.parse(JSON.stringify(o))
ok('ⓕ quiz 정상 복원', sp.restoreQuiz(J(pq)) !== null)
ok('ⓕ quiz status 어휘 밖', sp.restoreQuiz({ ...J(pq), status: 'paused' }) === null)
ok('ⓕ quiz status idle', sp.restoreQuiz({ ...J(pq), status: 'idle' }) === null)
ok('ⓕ quiz 인덱스 범위 밖(초과)', sp.restoreQuiz({ ...J(pq), currentIndex: 3 }) === null)
ok('ⓕ quiz 인덱스 범위 밖(음수)', sp.restoreQuiz({ ...J(pq), currentIndex: -1 }) === null)
ok('ⓕ quiz 필수 필드 누락(questions)', (() => { const o = J(pq); delete o.questions; return sp.restoreQuiz(o) === null })())
ok('ⓕ quiz 문항 필드 누락', (() => { const o = J(pq); delete o.questions[0].title; return sp.restoreQuiz(o) === null })())
ok('ⓕ quiz 답 형태 손상', (() => { const o = J(pq); o.answers[1].result = 'x'; return sp.restoreQuiz(o) === null })())
ok('ⓕ quiz mode 어휘 밖', sp.restoreQuiz({ ...J(pq), mode: 'zzz' }) === null)
ok('ⓕ quiz 비객체', sp.restoreQuiz('x') === null && sp.restoreQuiz(null) === null)
ok('ⓕ exam 정상 복원', sp.restoreExam(J(pe)) !== null)
ok('ⓕ exam 인덱스 범위 밖', sp.restoreExam({ ...J(pe), currentIndex: 2 }) === null)
ok('ⓕ exam status 어휘 밖', sp.restoreExam({ ...J(pe), status: 'x' }) === null)
ok('ⓕ exam order 어휘 밖', sp.restoreExam({ ...J(pe), order: 'x' }) === null)
ok('ⓕ exam active인데 deadlineAt 없음', sp.restoreExam({ ...J(pe), deadlineAt: null }) === null)
ok('ⓕ exam finished인데 report 없음', sp.restoreExam({ ...J(pe), status: 'finished' }) === null)
ok('ⓕ exam 필수 필드 누락(cut)', (() => { const o = J(pe); delete o.cut; return sp.restoreExam(o) === null })())
ok('ⓕ flashcard 정상 복원', sp.restoreFlashcard(J(pf)) !== null)
ok('ⓕ flashcard 인덱스 범위 밖', sp.restoreFlashcard({ ...J(pf), index: 2 }) === null)
ok('ⓕ flashcard status 어휘 밖', sp.restoreFlashcard({ ...J(pf), status: 'x' }) === null)
ok('ⓕ flashcard scope 형태 손상', sp.restoreFlashcard({ ...J(pf), scope: 'x' }) === null)
ok('ⓕ flashcard 카드 형태 손상', (() => { const o = J(pf); o.cards[0].embedded = 'y'; return sp.restoreFlashcard(o) === null })())
ok('ⓕ flashcard scope 숫자 허용', sp.restoreFlashcard({ ...J(pf), scope: 7 })?.scope === 7)

// ⓕ 저장소 래퍼 — 버전 불일치·손상 JSON·예외 흡수(가짜 sessionStorage)
function fakeStorage(init = {}) {
  const m = new Map(Object.entries(init))
  return {
    getItem: (k) => (m.has(k) ? m.get(k) : null),
    setItem: (k, v) => void m.set(k, String(v)),
    removeItem: (k) => void m.delete(k),
    _m: m,
  }
}
const KEY = sp.SESSION_KEYS.quiz
const origWarn = console.warn
let warnCount = 0
console.warn = () => { warnCount++ }
try {
  globalThis.sessionStorage = fakeStorage({ [KEY]: JSON.stringify({ state: pq, version: 99 }) })
  ok('ⓕ 버전 불일치 → null + 키 삭제', sp.quizSessionStorage.getItem(KEY) === null && !globalThis.sessionStorage._m.has(KEY))
  globalThis.sessionStorage = fakeStorage({ [KEY]: '{not json' })
  ok('ⓕ 손상 JSON → null(예외 0) + 키 삭제', sp.quizSessionStorage.getItem(KEY) === null && !globalThis.sessionStorage._m.has(KEY))
  globalThis.sessionStorage = fakeStorage({ [KEY]: JSON.stringify({ state: { ...pq, currentIndex: 99 }, version: 1 }) })
  ok('ⓕ 형태 손상 → null + 키 삭제', sp.quizSessionStorage.getItem(KEY) === null && !globalThis.sessionStorage._m.has(KEY))
  globalThis.sessionStorage = fakeStorage()
  sp.quizSessionStorage.setItem(KEY, { state: pq, version: 1 })
  const got = sp.quizSessionStorage.getItem(KEY)
  ok('ⓖ 저장소 왕복 동치', got !== null && isDeepStrictEqual(got.state, pq) && got.version === 1)
  sp.quizSessionStorage.setItem(KEY, { state: { ...pq, status: 'idle' }, version: 1 })
  ok('idle 저장 = 키 삭제', !globalThis.sessionStorage._m.has(KEY))
  globalThis.sessionStorage = {
    getItem: () => { throw new Error('denied') }, setItem: () => { throw new Error('quota') }, removeItem: () => { throw new Error('denied') },
  }
  let threw = false
  try {
    sp.quizSessionStorage.setItem(KEY, { state: pq, version: 1 })
    sp.quizSessionStorage.setItem(KEY, { state: pq, version: 1 })
    sp.quizSessionStorage.getItem(KEY)
    sp.quizSessionStorage.removeItem(KEY)
  } catch {
    threw = true
  }
  ok('쓰기·읽기 예외 흡수', !threw)
  ok('console.warn 1회만', warnCount === 1, `warn ${warnCount}회`)
  delete globalThis.sessionStorage
  ok('sessionStorage 부재 안전', sp.quizSessionStorage.getItem(KEY) === null)
} finally {
  console.warn = origWarn
  delete globalThis.sessionStorage
}

// ⓖ 왕복 동치
ok('ⓖ quiz 왕복', isDeepStrictEqual(sp.restoreQuiz(J(pq)), pq))
ok('ⓖ exam 왕복', isDeepStrictEqual(sp.restoreExam(J(pe)), pe))
ok('ⓖ flashcard 왕복', isDeepStrictEqual(sp.restoreFlashcard(J(pf)), pf))
const reportish = { taken_at: 't', passed: true, cut: { subject_min: 40, pass_avg: 60 }, total: { score: 1, correct: 1, count: 1 },
  elapsed_seconds: 3, subjects: [], results: [] }
const peDone = sp.toPersistedExam(examSrc({ status: 'finished', report: reportish, finishedAt: 5000 }))
ok('ⓖ exam finished 왕복(report 포함)', isDeepStrictEqual(sp.restoreExam(J(peDone)), peDone))
const pqDone = sp.toPersistedQuiz(quizSrc({ status: 'finished', finishedAt: 9 }))
ok('ⓖ quiz finished 왕복', isDeepStrictEqual(sp.restoreQuiz(J(pqDone)), pqDone))
ok('ⓖ returnTo 왕복', sp.restoreQuiz(J(pq)).returnTo === '/study/3')
ok('ⓖ 복원 시 returnTo 재검증', sp.restoreQuiz({ ...J(pq), returnTo: '//evil' }).returnTo === null)
ok('ⓖ flashcard scope null 왕복', sp.restoreFlashcard(J(pf)).scope === null)

// ⓗ sanitizeReturnTo
for (const v of ['/', '/study/3', '/review-notes?x=1', '/curriculum/2']) ok(`ⓗ 정상 ${v}`, sp.sanitizeReturnTo(v) === v)
for (const v of ['//x', 'http://x', 'quiz', '/quiz/run', '/quiz/run?a=1', 5, null, undefined, {}]) {
  ok(`ⓗ 거부 ${String(v)}`, sp.sanitizeReturnTo(v) === null)
}
ok('ⓗ /quiz/runner 는 허용(접두 오탐 방지)', sp.sanitizeReturnTo('/quiz/runner') === '/quiz/runner')

// ⓘ returnLabel (§2 I 7행)
const labels = [
  [null, '퀴즈 설정으로'], ['/', '홈으로'], ['/study/12', '학습으로 돌아가기'],
  ['/review-notes?tab=1', '오답노트로 돌아가기'], ['/exam/run', '모의고사 결과로 돌아가기'],
  ['/curriculum/4', '커리큘럼으로 돌아가기'], ['/somewhere', '돌아가기'],
]
for (const [input, want] of labels) ok(`ⓘ returnLabel ${String(input)}`, sp.returnLabel(input) === want, sp.returnLabel(input))
ok('ⓘ /?x 는 홈', sp.returnLabel('/?q=1') === '홈으로')
ok('ⓘ /studyx 는 접두 오탐 없음', sp.returnLabel('/studyx') === '돌아가기')

// ⓙ 마감 판정·elapsed 상한
const S = 1_000_000
const D = S + 30 * 60_000
ok('ⓙ 마감 전', sp.isPastDeadline(D, D - 1) === false)
ok('ⓙ 정각 = 마감', sp.isPastDeadline(D, D) === true)
ok('ⓙ 마감 후', sp.isPastDeadline(D, D + 1) === true)
ok('ⓙ deadline null', sp.isPastDeadline(null, D) === false)
ok('ⓙ elapsed 마감 전 = now − start', sp.examElapsedSeconds(S, D, S + 90_000) === 90)
ok('ⓙ elapsed 정각 = 제한 시간', sp.examElapsedSeconds(S, D, D) === 1800)
ok('ⓙ elapsed 마감 후 상한 = 제한 시간', sp.examElapsedSeconds(S, D, D + 3 * 3600_000) === 1800)
ok('ⓙ elapsed startedAt null = 0', sp.examElapsedSeconds(null, D, D) === 0)
ok('ⓙ elapsed 음수 방지', sp.examElapsedSeconds(S, D, S - 5000) === 0)

console.log(`s72-session-persist: ${pass} PASS / ${fail} FAIL`)
if (fail > 0) process.exit(1)
