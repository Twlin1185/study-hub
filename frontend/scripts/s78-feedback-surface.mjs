// stage-78 — **피드백·오류 표면 검증**(§2 I ⓐ~ⓖ — PR-A ⓐⓑⓒⓓⓕⓖ · PR-C ⓔ). 실행: `node scripts/s78-feedback-surface.mjs`(frontend/).
//
// 부분 1(순수 — DOM 없이): 소스를 jiti로 그대로 로드(s72·s73 관례).
//   ⓐ errMsg — ApiError → 서버 문구 · 연결 실패(상태 0)·일반 Error·문자열·undefined → 폴백
//   ⓑ api/client 오류 매핑 — fetch 대역: 연결 예외 → ApiError 상태 0·NETWORK_ERROR · 비JSON 502 → 502 + "요청 실패 (HTTP 502)" ·
//      깨진 JSON 400 → 400 · 정상 JSON 오류 → 서버 문구·code·detail · 204·성공 JSON 경로 무변
//   ⓒ 토스트 저장소 — 중복 합치기 · 최대 3(성공 먼저 내림) · 성공 4초 소멸(가짜 타이머) · 정지/재개 · 실패 유지 · 닫기
//   ⓓ MutationCache 기본 처리 — meta 없음 → 토스트 1 · local/background → 0 · errorTitle → 머리 + 상세
// 부분 2(React — jsdom + react-dom/client + act):
//   ⓔ unsavedEdits — 키 체계 · 쓰기·읽기 · 슬롯 1 덮어쓰기 · 만료 0 · 손상 6종 폐기 · 상한 초과 'too_large'(기존 유지) ·
//      setItem 예외 'failed' · 삭제 · 실패 토스트 문구 4종 · 언마운트 저장(실패 → 보존 + 토스트 / 보관 실패 문구 /
//      성공 → 토스트 0 · clearOnSuccess면 삭제) · StrictMode 합성 언마운트(useEffect·useLayoutEffect) 거짓 보존 0
//   ⓕ RouteErrorBoundary — 렌더 예외 → 경계 문구·[다시 시도]·[새로고침]·홈 링크·"자세히" · 청크 오류 모양 → [새로고침]만 ·
//      resetKey 변경 → 자식 다시 렌더 · [다시 시도] → 초기화 · variant root → 링크 없음 · isChunkLoadError 판정
//   ⓖ PageFallback — 200ms 전 비표시 · 뒤 role="status"
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import path from 'node:path'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const FRONT = path.resolve(HERE, '..')
const SRC = path.join(FRONT, 'src')

const require = createRequire(path.join(FRONT, 'package.json'))
const jitiBabelTransform = require('jiti/dist/babel')
const ts = require('typescript')
const jiti = require('jiti')(path.join(FRONT, 'scripts/_loader.cjs'), {
  interopDefault: true,
  esmResolve: true,
  cache: true,
  requireCache: true,
  extensions: ['.js', '.mjs', '.cjs', '.ts', '.mts', '.cts', '.tsx', '.jsx', '.json'],
  // 경계·fallback은 `.tsx` — jiti 1.x 기본 변환은 JSX를 모른다(s37 관례: `.tsx`만 typescript로 직접 트랜스파일).
  transform(topts) {
    if (!/\.[cm]?tsx$/.test(topts.filename ?? '')) return jitiBabelTransform(topts)
    const out = ts.transpileModule(topts.source, {
      fileName: topts.filename,
      compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, esModuleInterop: true },
    })
    return { code: out.outputText }
  },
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

// ================= 부분 1 — 순수 =================
const { ApiError, api } = jiti(path.join(SRC, 'api/client.ts'))
const { errMsg } = jiti(path.join(SRC, 'utils/errMsg.ts'))

// ---- ⓐ errMsg ----
{
  const e = new ApiError(404, { error: { code: 'NOT_FOUND', message: '없는 문서입니다' } })
  ok('ⓐ ApiError → 서버 문구', errMsg(e, 'fb') === '없는 문서입니다')
  ok('ⓐ 연결 실패 ApiError(0) → 합성 한국어 문구', errMsg(new ApiError(0, { error: { code: 'NETWORK_ERROR', message: 'M' } }), 'fb') === 'M')
  ok('ⓐ 일반 Error → 폴백', errMsg(new Error('영어 원문'), 'fb') === 'fb')
  ok('ⓐ TypeError → 폴백', errMsg(new TypeError('Failed to fetch'), 'fb') === 'fb')
  ok('ⓐ 문자열 → 폴백', errMsg('x', 'fb') === 'fb')
  ok('ⓐ undefined → 폴백', errMsg(undefined, 'fb') === 'fb')
  ok('ⓐ body 없는 ApiError → 요청 실패 (HTTP n)', errMsg(new ApiError(503), 'fb') === '요청 실패 (HTTP 503)')
}

// ---- ⓑ client 오류 매핑 ----
async function callWith(fetchImpl) {
  const saved = globalThis.fetch
  globalThis.fetch = fetchImpl
  try {
    return { value: await api.get('/x') }
  } catch (error) {
    return { error }
  } finally {
    globalThis.fetch = saved
  }
}
{
  let r = await callWith(async () => {
    throw new TypeError('Failed to fetch')
  })
  ok('ⓑ 연결 예외 → ApiError', r.error instanceof ApiError)
  ok('ⓑ 연결 예외 → 상태 0 · NETWORK_ERROR', r.error?.status === 0 && r.error?.code === 'NETWORK_ERROR', String(r.error?.code))
  ok('ⓑ 연결 예외 → 한국어 안내', /서버에 연결할 수 없습니다/.test(r.error?.message ?? ''))

  r = await callWith(async () => new Response('<html>Bad Gateway</html>', { status: 502, headers: { 'content-type': 'text/html' } }))
  ok('ⓑ 비JSON 502 → ApiError 502', r.error instanceof ApiError && r.error.status === 502)
  ok('ⓑ 비JSON 502 → 폴백 문구', r.error?.message === '요청 실패 (HTTP 502)', r.error?.message)
  ok('ⓑ 비JSON 502 → code INTERNAL', r.error?.code === 'INTERNAL')

  r = await callWith(async () => new Response('{"error": ', { status: 400, headers: { 'content-type': 'application/json' } }))
  ok('ⓑ 깨진 JSON 400 → ApiError 400(SyntaxError 아님)', r.error instanceof ApiError && r.error.status === 400, String(r.error?.name))
  ok('ⓑ 깨진 JSON 400 → 폴백 문구', r.error?.message === '요청 실패 (HTTP 400)')

  r = await callWith(
    async () =>
      new Response(JSON.stringify({ error: { code: 'CONFLICT', message: '이미 있습니다', detail: { a: 1 } } }), {
        status: 409,
        headers: { 'content-type': 'application/json' },
      }),
  )
  ok('ⓑ 정상 JSON 오류 → 서버 문구·code·detail', r.error?.message === '이미 있습니다' && r.error?.code === 'CONFLICT' && r.error?.detail?.a === 1)
  ok('ⓑ 정상 JSON 오류 → 상태 409', r.error?.status === 409)

  r = await callWith(async () => new Response(null, { status: 204 }))
  ok('ⓑ 204 → undefined', r.error === undefined && r.value === undefined)

  r = await callWith(async () => new Response('{"ok":1}', { status: 200, headers: { 'content-type': 'application/json' } }))
  ok('ⓑ 성공 JSON → 본문', r.value?.ok === 1)

  r = await callWith(async () => new Response('{"error":{"message":"m"}}', { status: 500, headers: { 'content-type': 'application/json' } }))
  ok('ⓑ code 없는 봉투 → INTERNAL', r.error?.code === 'INTERNAL' && r.error?.message === 'm')
}

// ---- ⓒ 토스트 저장소(가짜 타이머) ----
const toastMod = jiti(path.join(SRC, 'stores/toast.ts'))
const { toast, useToastStore, dismissToast, holdToast, releaseToast, clearToasts, SUCCESS_MS, MAX_TOASTS } = toastMod
const realSetTimeout = globalThis.setTimeout
const realClearTimeout = globalThis.clearTimeout
const fake = { now: 0, seq: 0, items: new Map() }
function installFakeTimers() {
  fake.now = 0
  fake.items.clear()
  globalThis.setTimeout = (fn, ms = 0) => {
    const id = ++fake.seq
    fake.items.set(id, { at: fake.now + ms, fn })
    return id
  }
  globalThis.clearTimeout = (id) => void fake.items.delete(id)
}
function advance(ms) {
  const target = fake.now + ms
  for (;;) {
    let next = null
    for (const [id, t] of fake.items) if (t.at <= target && (next === null || t.at < next.t.at)) next = { id, t }
    if (!next) break
    fake.now = next.t.at
    fake.items.delete(next.id)
    next.t.fn()
  }
  fake.now = target
}
const list = () => useToastStore.getState().toasts
function restoreTimers() {
  globalThis.setTimeout = realSetTimeout
  globalThis.clearTimeout = realClearTimeout
}
installFakeTimers()
try {
  ok('ⓒ 상수 — 성공 4000ms · 최대 3', SUCCESS_MS === 4000 && MAX_TOASTS === 3)

  clearToasts()
  toast.error('A', 'detail')
  toast.error('A', 'detail')
  ok('ⓒ 같은 실패 2회 → 1개(중복 합치기)', list().length === 1)
  toast.error('A', 'other')
  ok('ⓒ detail이 다르면 별개', list().length === 2)
  toast.error('A')
  ok('ⓒ detail 없음도 별개', list().length === 3)
  ok('ⓒ 새 항목은 뒤(아래)에 붙는다', list()[2].detail === undefined && list()[0].detail === 'detail')

  clearToasts()
  toast.success('S1')
  toast.error('E1')
  toast.error('E2')
  toast.error('E3')
  ok('ⓒ 넘치면 가장 오래된 성공부터 내림 — 길이 3', list().length === 3)
  ok('ⓒ 성공 S1이 내려갔다', !list().some((t) => t.message === 'S1') && list().map((t) => t.message).join() === 'E1,E2,E3')

  toast.error('E4')
  ok('ⓒ 성공이 없으면 가장 오래된 실패를 내림', list().map((t) => t.message).join() === 'E2,E3,E4')
  toast.success('S2')
  ok('ⓒ 실패 3개 위에 온 성공은 살아남고 가장 오래된 실패가 내려감', list().map((t) => t.message).join() === 'E3,E4,S2')

  clearToasts()
  toast.success('S')
  advance(SUCCESS_MS - 1)
  ok('ⓒ 성공 3999ms — 아직 있음', list().length === 1)
  advance(1)
  ok('ⓒ 성공 4000ms — 사라짐', list().length === 0)

  clearToasts()
  toast.success('S')
  advance(3000)
  toast.success('S') // 중복 — 타이머만 다시 센다
  ok('ⓒ 성공 중복 → 1개', list().length === 1)
  advance(3000)
  ok('ⓒ 중복 합치기가 타이머를 다시 센다(처음부터 6000ms 경과인데 살아 있음)', list().length === 1)
  advance(1000)
  ok('ⓒ 다시 센 4초 뒤 사라짐', list().length === 0)

  clearToasts()
  toast.error('E')
  advance(10 * 60 * 1000)
  ok('ⓒ 실패는 자동 소멸 0(10분 뒤에도 유지)', list().length === 1)
  dismissToast(list()[0].id)
  ok('ⓒ 닫기 → 제거', list().length === 0)

  clearToasts()
  toast.success('S')
  const sid = list()[0].id
  advance(2000)
  holdToast(sid)
  advance(60_000)
  ok('ⓒ 정지(hold) 중에는 소멸 0', list().length === 1)
  toast.success('S') // 정지 중 같은 성공이 다시 들어와도(중복 합치기) 타이머를 다시 켜지 않는다
  advance(60_000)
  ok('ⓒ 정지 중 같은 성공 재유입 → 정지 유지(소멸 0)', list().length === 1 && list()[0].id === sid)
  releaseToast(sid)
  advance(SUCCESS_MS - 1)
  ok('ⓒ 해제(release) 뒤 4초를 새로 센다 — 3999ms 아직 있음', list().length === 1)
  advance(1)
  ok('ⓒ 해제 4000ms 뒤 사라짐', list().length === 0)

  clearToasts()
  toast.error('E')
  const eid = list()[0].id
  holdToast(eid)
  releaseToast(eid)
  advance(60_000)
  ok('ⓒ 실패에 release해도 자동 소멸 안 생김', list().length === 1)
  clearToasts()
  ok('ⓒ 타이머 누수 0', fake.items.size === 0, `남은 타이머 ${fake.items.size}`)
} finally {
  restoreTimers()
}

// ---- ⓓ MutationCache 기본 처리 ----
{
  const qcMod = jiti(path.join(SRC, 'api/queryClient.ts'))
  const qc = qcMod.createQueryClient()
  ok('ⓓ defaultOptions 무변 — retry 1 · staleTime 30000', qc.getDefaultOptions().queries?.retry === 1 && qc.getDefaultOptions().queries?.staleTime === 30000)
  async function fire(meta, error) {
    clearToasts()
    const m = qc.getMutationCache().build(qc, {
      mutationFn: async () => {
        throw error
      },
      meta,
    })
    await m.execute(undefined).catch(() => {})
    return list()
  }
  const apiErr = new ApiError(500, { error: { code: 'INTERNAL', message: '서버 문구' } })
  let t = await fire(undefined, apiErr)
  ok('ⓓ meta 없음 → 토스트 1(서버 문구)', t.length === 1 && t[0].kind === 'error' && t[0].message === '서버 문구' && t[0].detail === undefined, JSON.stringify(t))
  t = await fire(undefined, new Error('x'))
  ok('ⓓ meta 없음 + 일반 Error → 기본 문구', t.length === 1 && t[0].message === '요청을 처리하지 못했습니다.')
  t = await fire({ errorSurface: 'local' }, apiErr)
  ok('ⓓ local → 토스트 0', t.length === 0)
  t = await fire({ errorSurface: 'background' }, apiErr)
  ok('ⓓ background → 토스트 0', t.length === 0)
  t = await fire({ errorTitle: '판정을 저장하지 못했습니다' }, apiErr)
  ok('ⓓ errorTitle → 머리 + 서버 문구 상세', t.length === 1 && t[0].message === '판정을 저장하지 못했습니다' && t[0].detail === '서버 문구', JSON.stringify(t))
  t = await fire({ errorTitle: '판정을 저장하지 못했습니다' }, new ApiError(0, { error: { code: 'NETWORK_ERROR', message: '서버에 연결할 수 없습니다 — PC에서 서버가 켜져 있는지 확인해 주세요.' } }))
  ok('ⓓ 연결 실패 + errorTitle → 상세에 연결 안내', t.length === 1 && /연결할 수 없습니다/.test(t[0].detail ?? ''))
  t = await fire({ errorSurface: 'local', errorTitle: '무시됨' }, apiErr)
  ok('ⓓ local이면 errorTitle이 있어도 0', t.length === 0)
  clearToasts()
}

// ================= 부분 2 — React 실측 =================
const { JSDOM } = require('jsdom')
const dom = new JSDOM('<!doctype html><html><body></body></html>', { url: 'http://localhost/', pretendToBeVisual: true })
globalThis.window = dom.window
globalThis.document = dom.window.document
globalThis.IS_REACT_ACT_ENVIRONMENT = true

const React = require('react')
const { createRoot } = require('react-dom/client')
const { createElement: h, act, StrictMode } = React
const { MemoryRouter } = require('react-router-dom')

const rebMod = jiti(path.join(SRC, 'components/RouteErrorBoundary.tsx'))
const RouteErrorBoundary = rebMod.default
const { isChunkLoadError } = rebMod
const PageFallback = jiti(path.join(SRC, 'components/PageFallback.tsx')).default

// 경계가 console.error로 기록하는 것(+React 로그)을 잠재운다.
const realConsoleError = console.error
console.error = () => {}

function mount(el, { strict = false } = {}) {
  const container = document.createElement('div')
  document.body.appendChild(container)
  const root = createRoot(container)
  act(() => root.render(strict ? h(StrictMode, null, el) : el))
  return { container, root, rerender: (next) => act(() => root.render(strict ? h(StrictMode, null, next) : next)), unmount: () => act(() => root.unmount()) }
}
const buttonByText = (c, text) => Array.from(c.querySelectorAll('button')).find((b) => b.textContent.trim() === text)
const click = (el) => act(() => el.click())

// ---- ⓔ unsavedEdits(이탈 저장 실패 보존본 — §2 G) ----
{
  const ue = jiti(path.join(SRC, 'editor2/lib/unsavedEdits.ts'))
  const ls = window.localStorage
  const storageProto = Object.getPrototypeOf(ls)
  const realSetItem = storageProto.setItem
  const throwOnSetItem = () => {
    storageProto.setItem = function () {
      throw new dom.window.DOMException('quota', 'QuotaExceededError')
    }
  }
  const restoreSetItem = () => {
    storageProto.setItem = realSetItem
  }
  ls.clear()
  clearToasts()

  ok('ⓔ 키 체계 — studyhub.<surface>.unsaved.<id>', ue.unsavedStorageKey('note', 7) === 'studyhub.note.unsaved.7' && ue.unsavedStorageKey('doc', 12) === 'studyhub.doc.unsaved.12')
  ok('ⓔ 상한 상수 1,500,000자', ue.UNSAVED_MAX_CHARS === 1_500_000)

  // 쓰기·읽기
  const payload = { title: '제목', content_blocks: { version: 1, blocks: [] }, content: '' }
  const at = new Date('2026-12-12T03:04:05.000Z')
  ok('ⓔ 쓰기 → ok', ue.saveUnsaved('note', 7, payload, at) === 'ok')
  const raw = JSON.parse(ls.getItem('studyhub.note.unsaved.7'))
  ok('ⓔ 저장 값 = { v:1, savedAt ISO, payload 그대로 }', raw.v === 1 && raw.savedAt === at.toISOString() && JSON.stringify(raw.payload) === JSON.stringify(payload) && Object.keys(raw).length === 3, JSON.stringify(raw))
  const read = ue.readUnsaved('note', 7)
  ok('ⓔ 읽기 → 같은 항목', read && read.v === 1 && read.savedAt === at.toISOString() && read.payload.title === '제목')
  ok('ⓔ 다른 표면·다른 id는 별개', ue.readUnsaved('doc', 7) === null && ue.readUnsaved('note', 8) === null)

  // 대상당 슬롯 1 — 새 실패가 덮어쓴다
  ue.saveUnsaved('note', 7, { title: '나중' })
  ok('ⓔ 슬롯 1 — 덮어쓰기', ue.readUnsaved('note', 7)?.payload.title === '나중')

  // 만료 0 — 오래된 항목도 그대로 읽힌다
  ue.saveUnsaved('doc', 3, { title: '옛것' }, new Date('2000-01-01T00:00:00Z'))
  ok('ⓔ 만료 0 — 2000년 항목도 읽힘', ue.readUnsaved('doc', 3)?.payload.title === '옛것')

  // 손상 폐기 — 파싱 실패 · 형태 불일치(v · savedAt · payload)
  const corrupt = [
    'not json{',
    JSON.stringify({ v: 2, savedAt: 'x', payload: {} }),
    JSON.stringify({ v: 1, savedAt: 5, payload: {} }),
    JSON.stringify({ v: 1, savedAt: 'x', payload: [] }),
    JSON.stringify({ v: 1, savedAt: 'x', payload: null }),
    JSON.stringify([1, 2]),
  ]
  let corruptOk = true
  for (const value of corrupt) {
    ls.setItem('studyhub.doc.unsaved.9', value)
    const r = ue.readUnsaved('doc', 9)
    if (r !== null || ls.getItem('studyhub.doc.unsaved.9') !== null) corruptOk = false
  }
  ok('ⓔ 손상 6종 → null + 키 삭제', corruptOk)

  // 상한 초과 → too_large · 기존 슬롯 유지(쓰지 않는다)
  ue.saveUnsaved('note', 11, { title: '기존' })
  ok('ⓔ 상한 초과 → too_large', ue.saveUnsaved('note', 11, { content: 'x'.repeat(1_500_001) }) === 'too_large')
  ok('ⓔ 상한 초과는 쓰지 않음(기존 유지)', ue.readUnsaved('note', 11)?.payload.title === '기존')

  // setItem 예외 → failed
  throwOnSetItem()
  const failed = ue.saveUnsaved('note', 12, { title: 'q' })
  restoreSetItem()
  ok('ⓔ setItem 예외 → failed', failed === 'failed' && ls.getItem('studyhub.note.unsaved.12') === null)

  // 삭제
  ue.clearUnsaved('note', 11)
  ok('ⓔ clearUnsaved → 없음', ue.readUnsaved('note', 11) === null)

  // 같은 탭 변화 이벤트(문서 상세 보기 모드 1줄 재읽기용) — 쓰기·삭제 각 1회
  const evts = []
  const onEvt = (e) => evts.push(e.detail)
  window.addEventListener('studyhub:unsaved-changed', onEvt)
  ue.saveUnsaved('doc', 21, { title: 'e' })
  ok('ⓔ 쓰기 → unsaved-changed 1회(doc/21)', evts.length === 1 && evts[0].surface === 'doc' && evts[0].id === 21)
  ue.clearUnsaved('doc', 21)
  ok('ⓔ 삭제 → unsaved-changed 추가 1회', evts.length === 2 && evts[1].surface === 'doc' && evts[1].id === 21)
  window.removeEventListener('studyhub:unsaved-changed', onEvt)

  // 실패 토스트 문구 4종(§2 G)
  const t1 = ue.unmountFailureToast('note', 'ok')
  const t2 = ue.unmountFailureToast('doc', 'ok')
  const t3 = ue.unmountFailureToast('note', 'too_large')
  const t4 = ue.unmountFailureToast('doc', 'failed')
  const KEPT = '편집 내용은 이 브라우저에 보관했습니다 — 다시 열면 되살릴 수 있습니다'
  const LOST = '이 브라우저에 보관하지도 못했습니다(저장 공간 부족)'
  ok('ⓔ 토스트 문구 — 노트/문서 × 보관 성패', t1.message === '노트를 저장하지 못했습니다' && t1.detail === KEPT && t2.message === '문서를 저장하지 못했습니다' && t2.detail === KEPT && t3.message === '노트를 저장하지 못했습니다' && t3.detail === LOST && t4.message === '문서를 저장하지 못했습니다' && t4.detail === LOST)

  // 언마운트 저장 — 실패 → 보존 + 토스트 1 / 성공 → 토스트 0(+clearOnSuccess면 삭제)
  ls.clear()
  clearToasts()
  const N = { notify: toast.error } // 실제 화면과 같이 토스트 저장소의 toast.error를 넘긴다
  let r = await ue.sendUnmountSave('note', 21, { title: 'A' }, () => Promise.reject(new Error('net')), N)
  ok('ⓔ 언마운트 저장 실패 → ok(보존) + 토스트 1(보관했습니다)', r === 'ok' && ue.readUnsaved('note', 21)?.payload.title === 'A' && list().length === 1 && list()[0].kind === 'error' && list()[0].message === '노트를 저장하지 못했습니다' && list()[0].detail === KEPT, JSON.stringify(list()))
  clearToasts()
  r = await ue.sendUnmountSave('doc', 22, { title: 'B' }, () => {
    throw new Error('sync')
  }, N)
  ok('ⓔ send 동기 예외도 실패로 → 보존', r === 'ok' && ue.readUnsaved('doc', 22)?.payload.title === 'B' && list().length === 1 && list()[0].message === '문서를 저장하지 못했습니다')
  clearToasts()
  throwOnSetItem()
  r = await ue.sendUnmountSave('doc', 23, { title: 'C' }, () => Promise.reject(new Error('net')), N)
  restoreSetItem()
  ok('ⓔ 실패 + 보관도 실패 → failed + "보관하지도 못했습니다"', r === 'failed' && ue.readUnsaved('doc', 23) === null && list().length === 1 && list()[0].detail === LOST)
  clearToasts()
  r = await ue.sendUnmountSave('note', 21, { title: 'A2' }, () => Promise.resolve({}), N)
  ok('ⓔ 성공(되살리기 전) → 토스트 0 · 보존본 유지(그 밖 저장 성공은 지우지 않음)', r === 'saved' && list().length === 0 && ue.readUnsaved('note', 21)?.payload.title === 'A')
  r = await ue.sendUnmountSave('note', 21, { title: 'A2' }, () => Promise.resolve({}), { ...N, clearOnSuccess: true })
  ok('ⓔ 성공(되살리기 뒤) → 보존본 삭제(지우는 때 ②)', r === 'saved' && ue.readUnsaved('note', 21) === null)

  // StrictMode 합성 언마운트 — 실제 화면과 같은 가드(dirty일 때만 언마운트 저장)로 거짓 보존 0.
  // 노트(useEffect 정리)·문서(useLayoutEffect 정리) 두 모양 모두.
  ls.clear()
  clearToasts()
  for (const [label, useCleanupEffect, surface] of [
    ['useEffect', React.useEffect, 'note'],
    ['useLayoutEffect', React.useLayoutEffect, 'doc'],
  ]) {
    let sends = 0
    let cleanups = 0
    const dirtyHandle = { current: null }
    function Harness() {
      const dirtyRef = React.useRef(false)
      dirtyHandle.current = dirtyRef
      useCleanupEffect(
        () => () => {
          cleanups++
          if (!dirtyRef.current) return
          void ue.sendUnmountSave(surface, 31, { title: 'D' }, () => {
            sends++
            return Promise.reject(new Error('net'))
          }, N)
        },
        [],
      )
      return null
    }
    const m = mount(h(Harness), { strict: true })
    await act(async () => {
      await sleep(0)
    })
    // cleanups === 1 = 합성 언마운트(정리 함수)가 실제로 돌았다는 증거 — 그래도 dirty가 아니라 전송 0.
    ok(`ⓔ StrictMode(${label}) 합성 언마운트 → 정리 1회 · 전송 0 · 보존 0 · 토스트 0`, cleanups === 1 && sends === 0 && ue.readUnsaved(surface, 31) === null && list().length === 0, `cleanups=${cleanups}`)
    dirtyHandle.current.current = true
    m.unmount()
    await act(async () => {
      await sleep(0)
    })
    ok(`ⓔ StrictMode(${label}) dirty 진짜 언마운트 → 전송 1 · 실패 보존 · 토스트 1`, sends === 1 && ue.readUnsaved(surface, 31)?.payload.title === 'D' && list().length === 1, `sends=${sends}`)
    clearToasts()
  }
  ls.clear()
}

// ---- ⓕ isChunkLoadError ----
{
  const e1 = new Error('Failed to fetch dynamically imported module: http://x/assets/a.js')
  const e2 = new Error('Importing a module script failed.')
  const e3 = new Error('error loading dynamically imported module')
  const e4 = new Error('Unable to preload CSS for /assets/a.css')
  const e5 = Object.assign(new Error('x'), { name: 'ChunkLoadError' })
  ok('ⓕ 청크 오류 모양 5종 판정', [e1, e2, e3, e4, e5].every(isChunkLoadError))
  ok('ⓕ 일반 Error·비 Error → false', !isChunkLoadError(new Error('boom')) && !isChunkLoadError('Failed to fetch dynamically imported module') && !isChunkLoadError(null))
}

// ---- ⓕ 경계 화면 ----
{
  let mode = 'throw' // 'throw' | 'chunk' | 'ok'
  function Child() {
    if (mode === 'throw') throw new Error('boom 렌더 예외')
    if (mode === 'chunk') throw new Error('Failed to fetch dynamically imported module: /assets/Trash-abc.js')
    return h('p', { 'data-testid': 'child' }, '정상 화면')
  }
  const wrap = (resetKey, variant) =>
    variant === 'root'
      ? h(RouteErrorBoundary, { resetKey, variant }, h(Child))
      : h(MemoryRouter, null, h(RouteErrorBoundary, { resetKey, variant }, h(Child)))

  // 렌더 예외
  mode = 'throw'
  let m = mount(wrap('/a'), { strict: true })
  let text = m.container.textContent
  ok('ⓕ 렌더 예외 — 제목', /화면을 표시하지 못했습니다/.test(text))
  ok('ⓕ 렌더 예외 — 본문', /일시적인 오류일 수 있습니다/.test(text))
  ok('ⓕ 렌더 예외 — [다시 시도]·[새로고침] 버튼', !!buttonByText(m.container, '다시 시도') && !!buttonByText(m.container, '새로고침'))
  ok('ⓕ 렌더 예외 — 홈 링크', !!m.container.querySelector('a[href="/"]'))
  ok('ⓕ 렌더 예외 — role="alert"', !!m.container.querySelector('[role="alert"]'))
  const det = m.container.querySelector('details')
  ok('ⓕ 렌더 예외 — 접힌 details에 error.message 1줄(스택 0)', !!det && !det.open && /boom 렌더 예외/.test(det.textContent) && !/\sat\s/.test(det.textContent))
  ok('ⓕ 렌더 예외 — 자식 비표시', !m.container.querySelector('[data-testid="child"]'))

  // [다시 시도] — 고쳐진 뒤 누르면 자식이 다시 나온다
  mode = 'ok'
  click(buttonByText(m.container, '다시 시도'))
  ok('ⓕ [다시 시도] → 경계 상태 초기화 · 자식 다시 렌더', !!m.container.querySelector('[data-testid="child"]'))
  m.unmount()

  // 청크 오류
  mode = 'chunk'
  m = mount(wrap('/a'))
  text = m.container.textContent
  ok('ⓕ 청크 오류 — 제목', /화면 파일을 받지 못했습니다/.test(text))
  ok('ⓕ 청크 오류 — 본문', /서버 연결이 끊겼거나 새 버전이 배포됐습니다/.test(text))
  ok('ⓕ 청크 오류 — [새로고침] 있음 · [다시 시도] 없음', !!buttonByText(m.container, '새로고침') && !buttonByText(m.container, '다시 시도'))
  ok('ⓕ 청크 오류 — 홈 링크', !!m.container.querySelector('a[href="/"]'))
  ok('ⓕ 청크 오류 — details 없음', !m.container.querySelector('details'))
  m.unmount()

  // resetKey
  mode = 'throw'
  m = mount(wrap('/a'))
  ok('ⓕ resetKey — 먼저 경계 화면', /화면을 표시하지 못했습니다/.test(m.container.textContent))
  mode = 'ok'
  m.rerender(wrap('/a'))
  ok('ⓕ resetKey 같으면 경계 화면 유지', /화면을 표시하지 못했습니다/.test(m.container.textContent))
  m.rerender(wrap('/b'))
  ok('ⓕ resetKey 바뀌면 자식 다시 렌더', !!m.container.querySelector('[data-testid="child"]'))
  m.unmount()

  // root variant — 라우터 없이도 렌더(링크 무의존)
  mode = 'throw'
  m = mount(wrap('x', 'root'))
  ok('ⓕ root — 라우터 없이 경계 화면 렌더', /화면을 표시하지 못했습니다/.test(m.container.textContent))
  ok('ⓕ root — 링크(<a>) 0 · 버튼으로 홈', !m.container.querySelector('a') && !!buttonByText(m.container, '홈으로'))
  ok('ⓕ root — 전체 화면 가운데 정렬 클래스', /min-h-screen/.test(m.container.innerHTML))
  m.unmount()
}

// ---- ⓖ PageFallback ----
{
  let m = mount(h(PageFallback))
  ok('ⓖ 마운트 직후 비표시', !m.container.querySelector('[role="status"]'))
  await act(async () => {
    await sleep(120)
  })
  ok('ⓖ 120ms — 아직 비표시(200ms 지연)', !m.container.querySelector('[role="status"]'))
  await act(async () => {
    await sleep(160)
  })
  const st = m.container.querySelector('[role="status"]')
  ok('ⓖ 280ms — role="status" 표시', !!st)
  ok('ⓖ 기본 label', st?.getAttribute('aria-label') === '화면을 불러오는 중…', String(st?.getAttribute('aria-label')))
  ok('ⓖ Skeleton 포함', !!m.container.querySelector('.ui-skeleton'))
  m.unmount()

  m = mount(h(PageFallback, { label: '노트를 불러오는 중…' }))
  await act(async () => {
    await sleep(260)
  })
  ok('ⓖ label 인자', m.container.querySelector('[role="status"]')?.getAttribute('aria-label') === '노트를 불러오는 중…')
  m.unmount()

  // 200ms 전에 언마운트 — 타이머 정리(경고·예외 없음)
  m = mount(h(PageFallback))
  m.unmount()
  await sleep(260)
  ok('ⓖ 일찍 언마운트해도 예외 없음', true)
}

console.error = realConsoleError
console.log(`s78-feedback-surface: ${pass} 통과 · ${fail} 실패`)
process.exitCode = fail > 0 ? 1 : 0
