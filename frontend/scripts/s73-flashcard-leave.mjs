// stage-73 — **플래시카드 이탈 시 미전송 판정 확정 검증**(§2 H · FB-60 ⓐⓑⓒ). 실행: `node scripts/s73-flashcard-leave.mjs`(frontend/).
//
// 부분 1(순수 — 필수): `src/stores/flashcardSession.ts`를 jiti로 그대로 로드(s72 관례). DOM 없이 `window` = Node 전역 대역.
//   ① takePending 연속 2회 → 첫 번째만 non-null · 뒤 pending === null(+ 저장소 pending도 null)
//   ② endFlashcardSession(send) → send 1회(같은 document_id·q) · 뒤 status === 'idle'
//   ③ pending null이면 send 0회 · reset은 수행
//   ④ schedule 직후 동기 cancel → 타이머 경과 뒤 run 0회  ⑤ schedule만 → run 1회  ⑥ schedule 2회 연속 → run 1회
//
// 부분 2(React 실측 — 권고): jsdom 전역 + react-dom/client createRoot + react act + <StrictMode>.
// 페이지 파일(Flashcards.tsx)은 로드하지 않는다(라우터·쿼리·MarkdownView 의존) — 페이지와 같은 모양의 최소
// 부모/자식 컴포넌트 + 실제 export 헬퍼로:
//   ⓟ 전제 기록 — 종전 배선(부모 정리 = reset · 자식 정리 = getState().pending)에서 자식이 null을 읽는다
//      (이 React 판의 정리 순서 부모 → 자식 — 새 코드는 이 순서에 기대지 않는다 §2 A)
//   ⓐ 새 배선 — active + pending 상태로 StrictMode 마운트 → 직후(+타이머 경과 뒤) 보존·send 0(ⓒ)
//      → 언마운트 + 타이머 경과 → send 1회·idle(ⓐ)
//   ⓑ 범위 불일치 — 다른 scope 세션 + pending으로 마운트 → send 1회 · idle
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import path from 'node:path'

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
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

// ---- 가짜 sessionStorage(persist 동기 저장 확인용) ----
function fakeStorage() {
  const m = new Map()
  return {
    getItem: (k) => (m.has(k) ? m.get(k) : null),
    setItem: (k, v) => void m.set(k, String(v)),
    removeItem: (k) => void m.delete(k),
    _m: m,
  }
}
globalThis.sessionStorage = fakeStorage()
// 부분 1은 DOM 없이 — 헬퍼가 쓰는 window.setTimeout/clearTimeout만 Node 전역으로 대역.
globalThis.window = globalThis

const fs = jiti(path.join(SRC, 'stores/flashcardSession.ts'))
const sp = jiti(path.join(SRC, 'stores/sessionPersist.ts'))
const store = fs.useFlashcardSessionStore
const KEY = sp.SESSION_KEYS.flashcard

function card(id) {
  return { document_id: id, doc_no: `F-${id}`, type: 'flashcard', title: `f${id}`, embedded: true, content: 'c',
    answer: 'A', explanation: 'E', explanation_extra: null }
}
// active 세션 + 미전송 판정 1건(카드 1을 q=4로 판정하고 카드 2에 있는 상태)
function seedActive(scope = null, pending = { document_id: 1, q: 4 }) {
  store.getState().start([card(1), card(2)], scope)
  store.getState().grade(pending ? pending.q : 4)
  if (!pending) store.setState({ pending: null })
}
function storedPending() {
  const raw = globalThis.sessionStorage.getItem(KEY)
  if (raw == null) return 'absent'
  return JSON.parse(raw).state.pending
}

// ================= 부분 1 — 순수 =================
// ①
seedActive()
ok('① 시드: pending 있음', store.getState().pending?.document_id === 1)
ok('① 시드: 저장소에 pending 저장', storedPending()?.document_id === 1)
const t1 = store.getState().takePending()
const t2 = store.getState().takePending()
ok('① 첫 takePending non-null', t1 != null && t1.document_id === 1 && t1.q === 4)
ok('① 두 번째 takePending null', t2 === null)
ok('① 뒤 상태 pending === null', store.getState().pending === null)
ok('① 저장소 pending도 null(동기 저장)', storedPending() === null, JSON.stringify(storedPending()))
ok('① results·index·status 무변', store.getState().status === 'active' && store.getState().index === 1
  && store.getState().results[1] === 4)

// ②
seedActive()
{
  const sent = []
  fs.endFlashcardSession((p) => sent.push(p))
  ok('② send 1회', sent.length === 1, `${sent.length}회`)
  ok('② 같은 document_id·q', sent[0]?.document_id === 1 && sent[0]?.q === 4)
  ok('② 뒤 status idle', store.getState().status === 'idle')
  ok('② 뒤 pending null', store.getState().pending === null)
}

// ③
seedActive(null, null)
{
  const sent = []
  fs.endFlashcardSession((p) => sent.push(p))
  ok('③ pending null → send 0회', sent.length === 0)
  ok('③ reset 수행', store.getState().status === 'idle' && store.getState().cards.length === 0)
}

// ④⑤⑥
{
  let runs = 0
  fs.scheduleFlashcardLeave(() => runs++)
  fs.cancelFlashcardLeave()
  await sleep(15)
  ok('④ schedule 직후 cancel → run 0회', runs === 0, `${runs}회`)

  runs = 0
  fs.scheduleFlashcardLeave(() => runs++)
  ok('⑤ 예약 직후(동기)엔 미실행', runs === 0)
  await sleep(15)
  ok('⑤ schedule만 → run 1회', runs === 1, `${runs}회`)

  runs = 0
  fs.scheduleFlashcardLeave(() => runs++)
  fs.scheduleFlashcardLeave(() => runs++)
  await sleep(15)
  ok('⑥ schedule 2회 연속 → run 1회', runs === 1, `${runs}회`)

  fs.cancelFlashcardLeave()
  ok('cancel 무예약 호출 무해', true)
}

// ================= 부분 2 — React 실측 =================
const { JSDOM } = require('jsdom')
const dom = new JSDOM('<!doctype html><html><body></body></html>', { url: 'http://localhost/', pretendToBeVisual: true })
globalThis.window = dom.window
globalThis.document = dom.window.document
globalThis.IS_REACT_ACT_ENVIRONMENT = true

const React = require('react')
const { createRoot } = require('react-dom/client')
const { StrictMode, createElement: h, useEffect, act } = React

function mount(element, strict = true) {
  const container = document.createElement('div')
  document.body.appendChild(container)
  const root = createRoot(container)
  act(() => {
    root.render(strict ? h(StrictMode, null, element) : element)
  })
  return {
    unmount() {
      act(() => root.unmount())
      container.remove()
    },
  }
}

// 같은 React 인스턴스인지(zustand 훅이 이 React를 쓰는지) — 아니면 훅 호출이 깨진다.
const useStore = store

// ---- ⓟ 종전 배선 재현(전제 기록) ----
{
  seedActive()
  const childRead = []
  function OldChild() {
    useEffect(() => () => { childRead.push(store.getState().pending) }, [])
    return null
  }
  function OldPage() {
    useEffect(() => () => store.getState().reset(), [])
    return h(OldChild)
  }
  const m = mount(h(OldPage), false)
  m.unmount()
  ok('ⓟ 종전 배선: 자식 정리가 null을 읽음(정리 순서 부모 → 자식)', childRead.length === 1 && childRead[0] === null,
    JSON.stringify(childRead))
}

// ---- 새 배선: 페이지와 같은 모양의 최소 부모/자식 ----
let sent = []
const send = (p) => sent.push(p)
function Child() {
  const index = useStore((s) => s.index)
  return h('div', null, `card ${index}`)
}
function Page({ categoryId }) {
  const status = useStore((s) => s.status)
  const sessionScope = useStore((s) => s.scope)
  const sessionMatches = status !== 'idle' && sessionScope === categoryId
  const sessionMismatch = status !== 'idle' && sessionScope !== categoryId
  // 페이지 §2 E와 같은 모양
  useEffect(() => {
    if (sessionMismatch) fs.endFlashcardSession(send)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionMismatch])
  // 페이지 §2 C와 같은 모양
  useEffect(() => {
    fs.cancelFlashcardLeave()
    return () => fs.scheduleFlashcardLeave(() => fs.endFlashcardSession(send))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  return sessionMatches ? h(Child) : null
}

// ⓟ' 종전 페이지 정리(reset 단독)는 StrictMode 마운트 직후 세션을 지운다 — ⓒ 재현 기록
{
  seedActive()
  function OldStrictPage() {
    useEffect(() => () => store.getState().reset(), [])
    return null
  }
  const m = mount(h(OldStrictPage), true)
  ok("ⓟ' 종전 배선 StrictMode: 마운트 직후 세션 소실(ⓒ 재현)", store.getState().status === 'idle')
  m.unmount()
}

// ⓐ(+ⓒ)
{
  seedActive(null)
  sent = []
  const m = mount(h(Page, { categoryId: null }), true)
  ok('ⓒ StrictMode 마운트 직후 status active', store.getState().status === 'active', store.getState().status)
  ok('ⓒ 마운트 직후 pending 보존', store.getState().pending?.document_id === 1)
  ok('ⓒ 마운트 직후 send 0회', sent.length === 0, `${sent.length}회`)
  ok('ⓒ 자식이 그려짐', document.body.textContent.includes('card 1'))
  await sleep(15)
  ok('ⓒ 타이머 경과 뒤에도 보존·send 0회', store.getState().status === 'active' && store.getState().pending != null
    && sent.length === 0)

  m.unmount()
  ok('ⓐ 언마운트 직후(같은 틱)엔 아직 미실행', sent.length === 0 && store.getState().status === 'active')
  await sleep(15)
  ok('ⓐ 언마운트 + 타이머 경과 → send 1회', sent.length === 1, `${sent.length}회`)
  ok('ⓐ 그 판정(document_id·q)', sent[0]?.document_id === 1 && sent[0]?.q === 4)
  ok('ⓐ status idle', store.getState().status === 'idle')
  ok('ⓐ 저장소 세션 제거(idle 저장 = 키 삭제)', storedPending() === 'absent')
}

// ⓐ' 언마운트 직후 같은 틱에 새 페이지 인스턴스가 마운트되면 예약 취소 = 같은 세션 계속
{
  seedActive(null)
  sent = []
  const m1 = mount(h(Page, { categoryId: null }), true)
  m1.unmount()
  const m2 = mount(h(Page, { categoryId: null }), true)
  await sleep(15)
  ok("ⓐ' 같은 틱 재마운트 → 예약 취소 · send 0 · 세션 유지", sent.length === 0 && store.getState().status === 'active'
    && store.getState().pending?.document_id === 1)
  m2.unmount()
  await sleep(15)
  ok("ⓐ' 이후 실제 언마운트 → send 1회", sent.length === 1, `${sent.length}회`)
}

// ⓑ 범위 불일치
{
  seedActive(5, { document_id: 1, q: 1 })
  sent = []
  const m = mount(h(Page, { categoryId: null }), true)
  ok('ⓑ 범위 불일치 → send 1회(StrictMode 이중 실행에도)', sent.length === 1, `${sent.length}회`)
  ok('ⓑ 그 판정', sent[0]?.document_id === 1 && sent[0]?.q === 1)
  ok('ⓑ status idle', store.getState().status === 'idle')
  m.unmount()
  await sleep(15)
  ok('ⓑ 이후 언마운트 → 추가 전송 0', sent.length === 1, `${sent.length}회`)
}

console.log(`s73-flashcard-leave: ${pass} PASS / ${fail} FAIL`)
if (fail > 0) process.exit(1)
