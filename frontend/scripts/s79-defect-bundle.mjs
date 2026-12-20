// stage-79 — **결함 묶음 검증**(§3 V-1). 실행: `node scripts/s79-defect-bundle.mjs`(frontend/).
//
// 섹션 1(F-3·F-4):
//   ⓐ 홈 순서(FB-65) — daily_start만 누락 → 맨 앞 · streak만 누락 → dday 바로 뒤(사용자가 dday를 옮겨도) ·
//      둘 다 누락(저장 모양 9개) · 빈 배열 → 기본 순서 · 누락 0 → 순서·col 무변 · 숨긴 위젯 유지 · 파싱 실패 → 기본
//   ⓑ 홈 열 — 전부 col 0 → 자동 분배 유지 · 전부 같은 1 → 삽입분도 1 · 섞인 열 → 앞 위젯의 열 · 맨 앞 → 0
//   ⓔ fetchDocumentsBatch — 0건 = 요청 0 · 200건 = 1회 · 201건 = 2회 순차 · 중복 제거 · 중간 청크 실패 = 전체 실패
// 섹션 2(F-1 — jsdom):
//   ⓒ settleLeaveSaves 4경우 × 표면 2 — 보관 내용 · 토스트 수 · 요청 순서 · 보존본 삭제 순서
//   ⓓ 실제 useUpdateNote 훅 + StrictMode — 재마운트 뒤 콜백 생존 · 진행 중 언마운트 → 보관·토스트 1 · 미처리 거절 0
//
// 소스를 jiti로 그대로 로드한다(s78 관례 — 복사본 검사 금지).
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

// ================= 섹션 1 =================
const { parseHomeLayout, defaultLayout, WIDGET_REGISTRY, distributeColumns } = jiti(path.join(SRC, 'utils/homeLayout.ts'))
const REG = WIDGET_REGISTRY.map((w) => w.id)
const ids = (layout) => layout.widgets.map((w) => w.id)
const saved = (list) => JSON.stringify({ columns: 'auto', widgets: list.map((w, i) => ({ order: i, ...w })) })
const w = (id, col = 0, visible = true) => ({ id, visible, col })
const without = (...drop) => REG.filter((id) => !drop.includes(id))

// ---- ⓐ 홈 순서 ----
{
  let r = parseHomeLayout(saved(without('daily_start').map((id) => w(id))))
  ok('ⓐ daily_start만 누락 → 맨 앞', ids(r)[0] === 'daily_start' && ids(r).length === 11 && ids(r).join() === REG.join())

  r = parseHomeLayout(saved(without('streak').map((id) => w(id))))
  ok('ⓐ streak만 누락 → dday 바로 뒤', ids(r).indexOf('streak') === ids(r).indexOf('dday') + 1 && ids(r).join() === REG.join())

  // 사용자가 dday를 맨 끝으로 옮긴 배치 — streak은 여전히 dday 바로 뒤
  const moved = [...without('streak', 'dday'), 'dday']
  r = parseHomeLayout(saved(moved.map((id) => w(id))))
  ok('ⓐ dday를 옮긴 배치에서도 streak은 dday 바로 뒤', ids(r).indexOf('streak') === ids(r).indexOf('dday') + 1 && ids(r).at(-1) === 'streak')

  r = parseHomeLayout(saved(without('daily_start', 'streak').map((id) => w(id))))
  ok('ⓐ 둘 다 누락(9개) → 기본 순서', ids(r).join() === REG.join(), ids(r).join())

  r = parseHomeLayout(saved([]))
  ok('ⓐ 빈 배열 → 기본 순서·전부 표시', ids(r).join() === REG.join() && r.widgets.every((x) => x.visible && x.col === 0))

  const custom = [...REG].reverse()
  r = parseHomeLayout(saved(custom.map((id, i) => w(id, i % 3))))
  ok('ⓐ 누락 0 → 순서·col 무변', ids(r).join() === custom.join() && r.widgets.every((x, i) => x.col === i % 3))

  r = parseHomeLayout(saved(without('daily_start', 'streak').map((id) => w(id, 0, id !== 'heatmap'))))
  ok('ⓐ 숨긴 위젯 유지', r.widgets.find((x) => x.id === 'heatmap').visible === false && r.widgets.find((x) => x.id === 'streak').visible)

  const origWarn = console.warn
  console.warn = () => {}
  r = parseHomeLayout('{깨진')
  console.warn = origWarn
  ok('ⓐ 파싱 실패 → 기본', ids(r).join() === REG.join() && r.columns === 'auto')
  ok('ⓐ null → 기본', ids(parseHomeLayout(null)).join() === ids(defaultLayout()).join())
}

// ---- ⓑ 홈 열 ----
{
  let r = parseHomeLayout(saved(without('daily_start', 'streak').map((id) => w(id, 0))))
  ok('ⓑ 전부 col 0 → 삽입분도 0(자동 분배 유지)', r.widgets.every((x) => x.col === 0))
  const d = distributeColumns(r.widgets, 2)
  ok('ⓑ 자동 분배 유지 → 두 열 모두 채워짐', d[0].length > 0 && d[1].length > 0)

  r = parseHomeLayout(saved(without('daily_start', 'streak').map((id) => w(id, 1))))
  ok('ⓑ 전부 같은 1 → 삽입분도 1', r.widgets.every((x) => x.col === 1))

  // 섞인 열: continue 0 · today_review 2 · 나머지 1 — streak은 dday의 열을 따른다
  const mixed = without('daily_start', 'streak').map((id) => w(id, id === 'continue' ? 0 : id === 'dday' ? 2 : 1))
  r = parseHomeLayout(saved(mixed))
  ok('ⓑ 섞인 열 → 앞 위젯(dday)의 열 2', r.widgets.find((x) => x.id === 'streak').col === 2)
  ok('ⓑ 섞인 열 → 맨 앞 삽입은 0', r.widgets[0].id === 'daily_start' && r.widgets[0].col === 0)

  // 보이는 위젯이 없으면 0 · 숨긴 위젯의 col은 판정에서 제외
  r = parseHomeLayout(saved(without('daily_start').map((id) => w(id, 2, false))))
  ok('ⓑ 보이는 것이 없음 → 0', r.widgets[0].id === 'daily_start' && r.widgets[0].col === 0)
  r = parseHomeLayout(saved(without('daily_start').map((id) => w(id, id === 'heatmap' ? 0 : 1, id !== 'heatmap'))))
  ok('ⓑ 숨긴 위젯의 col은 판정 제외(보이는 것 전부 1 → 1)', r.widgets[0].id === 'daily_start' && r.widgets[0].col === 1)
}

// ---- ⓔ fetchDocumentsBatch ----
{
  const { fetchDocumentsBatch } = jiti(path.join(SRC, 'api/documents.ts'))
  const calls = []
  let inFlight = 0
  let maxInFlight = 0
  let failOn = -1
  const origFetch = globalThis.fetch
  globalThis.fetch = async (url) => {
    inFlight++
    maxInFlight = Math.max(maxInFlight, inFlight)
    calls.push(String(url))
    await new Promise((r) => setTimeout(r, 2))
    inFlight--
    if (calls.length === failOn) {
      return new Response('{"error":{"code":"X","message":"m"}}', { status: 500, headers: { 'content-type': 'application/json' } })
    }
    const list = new URL(String(url), 'http://x').searchParams.get('ids').split(',').map((n) => ({ id: Number(n) }))
    return new Response(JSON.stringify(list), { status: 200, headers: { 'content-type': 'application/json' } })
  }
  const reset = () => {
    calls.length = 0
    maxInFlight = 0
    failOn = -1
  }
  const range = (n) => Array.from({ length: n }, (_, i) => i + 1)
  try {
    reset()
    let out = await fetchDocumentsBatch([])
    ok('ⓔ 0건 → 요청 0·빈 배열', calls.length === 0 && Array.isArray(out) && out.length === 0)

    reset()
    out = await fetchDocumentsBatch(range(200))
    ok('ⓔ 200건 → 요청 1회', calls.length === 1 && out.length === 200)

    reset()
    out = await fetchDocumentsBatch(range(201).reverse())
    ok('ⓔ 201건 → 요청 2회', calls.length === 2 && out.length === 201)
    ok('ⓔ 순차(동시 1)', maxInFlight === 1)
    ok('ⓔ 오름차순 청크 — 1~200 다음 201', calls[0].endsWith(range(200).join(',')) && calls[1].endsWith('=201'))
    ok('ⓔ 결과도 오름차순 합침', out.every((d, i) => d.id === i + 1))

    reset()
    out = await fetchDocumentsBatch([3, 1, 3, 2, 1])
    ok('ⓔ 중복 제거·오름차순', calls.length === 1 && calls[0].endsWith('ids=1,2,3') && out.length === 3)

    reset()
    failOn = 2
    let threw = false
    try {
      await fetchDocumentsBatch(range(450))
    } catch {
      threw = true
    }
    ok('ⓔ 중간 청크 실패 = 전체 실패(뒤 청크 요청 0)', threw && calls.length === 2)
  } finally {
    globalThis.fetch = origFetch
  }
}

// ================= 섹션 2 — ⓒⓓ 이탈 저장(F-1) =================
const { JSDOM } = require('jsdom')
const dom = new JSDOM('<!doctype html><html><body></body></html>', { url: 'http://localhost/', pretendToBeVisual: true })
for (const key of ['window', 'document', 'HTMLElement', 'Node', 'Element', 'CustomEvent', 'localStorage']) {
  Object.defineProperty(globalThis, key, { value: key === 'window' ? dom.window : dom.window[key], configurable: true, writable: true })
}
globalThis.IS_REACT_ACT_ENVIRONMENT = true
const ue = jiti(path.join(SRC, 'editor2/lib/unsavedEdits.ts'))
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const unhandled = []
process.on('unhandledRejection', (e) => unhandled.push(e))

function deferred() {
  let resolve, reject
  const promise = new Promise((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

// ---- ⓒ settleLeaveSaves 4경우 ----
for (const surface of ['note', 'doc']) {
  const A = { title: '앞' }
  const Z = { title: '마지막' }
  const run = (clears = false, withInFlight = true, withLast = true) => {
    localStorage.clear()
    const toasts = []
    const front = deferred()
    const back = deferred()
    const st = { sends: 0, toasts, front, back }
    st.done = ue.settleLeaveSaves(
      surface,
      7,
      withInFlight ? { payload: A, promise: front.promise, clearOnSuccess: clears } : null,
      withLast
        ? {
            payload: Z,
            send: () => {
              st.sends++
              return back.promise
            },
            clearOnSuccess: clears,
          }
        : null,
      (m) => toasts.push(m),
    )
    return st
  }
  const kept = () => ue.readUnsaved(surface, 7)?.payload.title ?? null

  let s = run(false, false, false)
  ok(`ⓒ ${surface} 둘 다 없음 → idle`, (await s.done) === 'idle' && kept() === null && s.toasts.length === 0)

  s = run(false, false, true)
  ok(`ⓒ ${surface} 마지막만 → 동기 전송`, s.sends === 1)
  s.back.reject(new Error('x'))
  await s.done
  ok(`ⓒ ${surface} 마지막만 실패 → 보관·토스트 1`, kept() === '마지막' && s.toasts.length === 1)

  s = run(false, true, false)
  s.front.reject(new Error('x'))
  await s.done
  ok(`ⓒ ${surface} 진행 중만 실패 → 보낸 내용 보관·토스트 1·새 요청 0`, kept() === '앞' && s.toasts.length === 1 && s.sends === 0)

  s = run(false, true, false)
  s.front.resolve({})
  await s.done
  ok(`ⓒ ${surface} 진행 중만 성공 → 보관 0·토스트 0·새 요청 0`, kept() === null && s.toasts.length === 0 && s.sends === 0)

  s = run(true, true, false)
  ue.saveUnsaved(surface, 7, { title: '이전' })
  s.front.resolve({})
  await s.done
  ok(`ⓒ ${surface} 되살리기 뒤 진행 중 성공 → 보존본 삭제`, kept() === null)

  s = run(false, true, false)
  ue.saveUnsaved(surface, 7, { title: '이전' })
  s.front.resolve({})
  await s.done
  ok(`ⓒ ${surface} 되살리기 전 진행 중 성공 → 보존본 유지`, kept() === '이전')

  s = run()
  await sleep(5)
  ok(`ⓒ ${surface} 둘 다 → 앞 저장이 끝나기 전 마지막 요청 0`, s.sends === 0)
  s.front.reject(new Error('x'))
  await sleep(5)
  ok(`ⓒ ${surface} 둘 다 → 앞이 끝난 뒤 1 · 앞 실패만으로는 보관·토스트 0`, s.sends === 1 && kept() === null && s.toasts.length === 0)
  s.back.resolve({})
  await s.done
  ok(`ⓒ ${surface} 앞 실패 + 마지막 성공 → 보관 0·토스트 0`, kept() === null && s.toasts.length === 0)

  s = run(true)
  ue.saveUnsaved(surface, 7, { title: '이전' })
  s.front.resolve({})
  await sleep(5)
  s.back.reject(new Error('x'))
  await s.done
  ok(`ⓒ ${surface} 앞 성공(되살리기 뒤) + 마지막 실패 → 마지막 내용 보관·토스트 1`, kept() === '마지막' && s.toasts.length === 1)

  s = run()
  s.front.reject(new Error('x'))
  s.back.reject(new Error('y'))
  await s.done
  ok(`ⓒ ${surface} 둘 다 실패 → 마지막 내용·토스트 1`, kept() === '마지막' && s.toasts.length === 1)
}

// ---- ⓓ 실제 훅(`useUpdateNote`) 하네스 — 편집 표면과 같은 모양의 저장·정리 ----
{
  const React = require('react')
  const { createRoot } = require('react-dom/client')
  const { QueryClientProvider } = require('@tanstack/react-query')
  const { createQueryClient } = jiti(path.join(SRC, 'api/queryClient.ts'))
  const { useUpdateNote } = jiti(path.join(SRC, 'editor2/api/notes.ts'))
  const { createElement: h, act, StrictMode, useEffect, useLayoutEffect, useRef } = React

  for (const [label, useCleanup] of [['useEffect', useEffect], ['useLayoutEffect', useLayoutEffect]]) {
    localStorage.clear()
    const toasts = []
    const cb = { success: 0, error: 0 }
    const requests = []
    const origFetch = globalThis.fetch
    globalThis.fetch = (url, init) => {
      const d = deferred()
      requests.push({ ...d, body: JSON.parse(init.body) })
      return d.promise
    }
    const respond = (d, status = 200) =>
      d.resolve(new Response(JSON.stringify(status === 200 ? { id: 5 } : { error: { code: 'X', message: 'm' } }), { status, headers: { 'content-type': 'application/json' } }))
    let save
    function Harness() {
      const update = useUpdateNote()
      const inFlight = useRef(null)
      const leftRef = useRef(false)
      save = (title) => {
        const payload = { title }
        const promise = update.mutateAsync(
          { id: 5, ...payload },
          {
            onSuccess: () => {
              if (leftRef.current) return
              inFlight.current = null
              cb.success++
            },
            onError: () => {
              if (leftRef.current) return
              inFlight.current = null
              cb.error++
            },
          },
        )
        inFlight.current = { payload, promise, clearOnSuccess: false }
        promise.catch(() => {})
      }
      useCleanup(() => {
        leftRef.current = false
        return () => {
          leftRef.current = true
          void ue.settleLeaveSaves('note', 5, inFlight.current, null, (m) => toasts.push(m))
        }
      }, [])
      return null
    }
    const root = createRoot(document.body.appendChild(document.createElement('div')))
    const client = createQueryClient()
    act(() => root.render(h(StrictMode, null, h(QueryClientProvider, { client }, h(Harness)))))
    try {
      await act(async () => {
        save('1')
        await sleep(5)
        respond(requests[0])
        await sleep(10)
      })
      ok(`ⓓ ${label} StrictMode 재마운트 뒤 저장 콜백 살아 있음`, cb.success === 1 && requests.length === 1, JSON.stringify(cb))

      await act(async () => {
        save('2')
        await sleep(5)
        respond(requests[1], 500)
        await sleep(10)
      })
      ok(`ⓓ ${label} 화면 안 실패 → onError 1 · 보관 0 · 토스트 0`, cb.error === 1 && ue.readUnsaved('note', 5) === null && toasts.length === 0, JSON.stringify(cb))

      await act(async () => {
        save('3')
        await sleep(5)
      })
      act(() => root.unmount())
      respond(requests[2], 500)
      await sleep(30)
      ok(`ⓓ ${label} 진행 중 언마운트 → 거절: 호출별 콜백 0`, cb.error === 1 && cb.success === 1, JSON.stringify(cb))
      ok(`ⓓ ${label} 진행 중 언마운트 → 보관 1(보낸 내용) · 토스트 1 · 새 요청 0`, ue.readUnsaved('note', 5)?.payload.title === '3' && toasts.length === 1 && requests.length === 3)
      client.clear()
    } finally {
      globalThis.fetch = origFetch
    }
  }
  ok('ⓓ unhandledRejection 0', unhandled.length === 0, String(unhandled[0]))

  // 실제 두 표면이 위 하네스와 같은 배선을 쓰는지(편집기는 여기서 띄우지 않는다 — 화면 실측은 브라우저).
  const fs = require('node:fs')
  for (const f of ['editor2/pages/NoteEditPage.tsx', 'editor2/documents/DocBlockEditor.tsx']) {
    const src = fs.readFileSync(path.join(SRC, f), 'utf8')
    ok(
      `ⓓ ${path.basename(f)} 배선 — 콜백 2곳 leftRef 차단 · 정리 settleLeaveSaves 1 · 호출별 mutate 0`,
      (src.match(/if \(leftRef\.current\) return/g) ?? []).length === 2 &&
        (src.match(/void settleLeaveSaves\(/g) ?? []).length === 1 &&
        !/update(Note|Document)\.mutate\(/.test(src),
    )
  }
}

console.log(`s79-defect-bundle: ${pass} 통과 · ${fail} 실패`)
process.exitCode = fail > 0 ? 1 : 0
