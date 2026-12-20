// CI·로컬 공용 검증 러너 — DB·서버 없이 도는 s*.mjs 16개를 순차 실행한다.
// 중간에 멈추지 않고 전부 돌린 뒤 실패 목록을 요약하고, 하나라도 실패하면 exit 1.
// (s30은 git 이력 `86d171d~1`을 읽는다 — CI checkout은 fetch-depth: 0 필요)
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const DIR = path.dirname(fileURLToPath(import.meta.url))

const SCRIPTS = [
  's30-roundtrip',
  's32-roundtrip-blocks',
  's33-adapter-roundtrip',
  's34-parity',
  's34-paste-check',
  's36-editor-ux',
  's37-custom-blocks',
  's40-toolbar-filter',
  's41-columns-editor',
  's41-columns-roundtrip',
  's47-mark-escape',
  's72-session-persist',
  's73-flashcard-leave',
  's77-gen-api',
  's78-feedback-surface',
  's79-defect-bundle',
]

const failed = []
for (const name of SCRIPTS) {
  const t0 = Date.now()
  const r = spawnSync(process.execPath, [path.join(DIR, `${name}.mjs`)], {
    cwd: path.dirname(DIR),
    encoding: 'utf8',
    maxBuffer: 64 * 1024 * 1024,
    timeout: 180_000, // 멈춘 스크립트는 끊고 FAIL(signal)로 집계한다 — 평소 1~10초
  })
  const sec = ((Date.now() - t0) / 1000).toFixed(1)
  if (r.status === 0) {
    console.log(`PASS ${name} (${sec}s)`)
  } else {
    console.log(`FAIL ${name} (exit ${r.status ?? r.signal ?? 'error'}, ${sec}s)`)
    const text = `${r.stdout ?? ''}${r.stderr ?? ''}${r.error ? String(r.error) : ''}`
    const tail = text.split(/\r?\n/).filter((l) => l.length > 0).slice(-20)
    for (const line of tail) console.log(`    ${line}`)
    failed.push(name)
  }
}

console.log('')
if (failed.length > 0) {
  console.log(`verify: ${SCRIPTS.length - failed.length}/${SCRIPTS.length} 통과 · 실패 = ${failed.join(', ')}`)
  process.exitCode = 1 // exit() 대신 — 파이프로 받는 Windows에서 요약 줄이 잘리지 않게
} else {
  console.log(`verify: ${SCRIPTS.length}/${SCRIPTS.length} 통과`)
}
