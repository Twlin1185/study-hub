// stage-77 — OpenAPI 스냅숏 → TypeScript 타입 생성기(저장소 자체 변환 · npm 의존 0 · `node:` 내장만).
//
// 사슬: 백엔드 pydantic → `python backend/scripts/dump_openapi.py` → `frontend/openapi.json`(정규화 스냅숏)
//       → `npm run gen:api`(이 스크립트) → `frontend/src/api/schema.gen.ts`(타입만 · 커밋본).
//
//   node scripts/gen-api.mjs --write   → openapi.json 을 읽어 src/api/schema.gen.ts 기록(기본)
//   node scripts/gen-api.mjs --check   → 메모리에서 생성해 커밋본과 비교(LF 정규화)
//   exit 0 일치/기록 완료 · 1 불일치(재생성 필요) · 2 입력 없음 · 3 미지원 구성(생성 불가 — JSON 포인터 경로 + 키워드)
//
// 지원 키워드 표(정본) = docs/01-plan/stage-77-v3-api-types.plan.md §2 C. 표 밖 키워드·충돌은 조용히
// 오역하지 않고 즉시 실패한다. 입력 범위 = `components.schemas`만. 테스트 = scripts/s77-gen-api.mjs.
// 응답 전용 = 전 속성 필수 — FastAPI가 `response_model` 전 필드를 직렬화 · 예외 ⓕ는 `types.ts` overlay(지시서 §2 C).
// 경로 재지정(테스트용): 환경변수 GEN_API_INPUT · GEN_API_OUTPUT.
import { existsSync, readFileSync, realpathSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const FRONT = resolve(dirname(fileURLToPath(import.meta.url)), '..')

const ANNOTATIONS = new Set([
  'title', 'description', 'default', 'format', 'maxLength', 'minLength',
  'minItems', 'maxItems', 'minimum', 'maximum', 'contentMediaType',
])
const STRUCTURAL = new Set([
  '$ref', 'type', 'enum', 'const', 'anyOf', 'properties', 'required', 'additionalProperties', 'items',
])
const REF_PREFIX = '#/components/schemas/'
const IDENT = /^[A-Za-z_$][A-Za-z0-9_$]*$/

const BANNER = [
  '// 생성물 — 수기 수정 금지 (frontend/scripts/gen-api.mjs 출력 · 타입만)',
  '// 갱신 = python backend/scripts/dump_openapi.py → npm run gen:api (설계 §3 [S77])',
]

function esc(seg) {
  return String(seg).replace(/~/g, '~0').replace(/\//g, '~1')
}

function fail(ptr, msg) {
  throw new Error(`${ptr || '#'}: ${msg}`)
}

function isPlainObject(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v)
}

function key(name) {
  return IDENT.test(name) ? name : JSON.stringify(name)
}

function literal(v, ptr) {
  if (v === null || typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean') {
    return JSON.stringify(v)
  }
  return fail(ptr, `리터럴로 쓸 수 없는 enum/const 값 (${typeof v})`)
}

function literalMatches(v, types) {
  return types.some((t) => {
    if (t === 'string') return typeof v === 'string'
    if (t === 'integer') return Number.isInteger(v)
    if (t === 'number') return typeof v === 'number'
    if (t === 'boolean') return typeof v === 'boolean'
    if (t === 'null') return v === null
    return false
  })
}

// 반환 { t: 타입 문자열, union: 최상위가 유니온인지 } — 배열 원소에서 괄호 판단용
function convert(node, ptr, ind, names) {
  if (!isPlainObject(node)) fail(ptr, '스키마가 객체가 아님')
  for (const k of Object.keys(node)) {
    if (!STRUCTURAL.has(k) && !ANNOTATIONS.has(k)) fail(`${ptr}/${esc(k)}`, `미지원 키워드 "${k}"`)
  }
  const present = Object.keys(node).filter((k) => STRUCTURAL.has(k))
  const has = (k) => Object.prototype.hasOwnProperty.call(node, k)
  const conflict = (a, b) => fail(ptr, `형 키워드 충돌 "${a}" + "${b}"`)

  if (has('$ref')) {
    const other = present.find((k) => k !== '$ref')
    if (other) conflict('$ref', other)
    const ref = node.$ref
    if (typeof ref !== 'string' || !ref.startsWith(REF_PREFIX)) fail(`${ptr}/$ref`, `미지원 $ref ${JSON.stringify(ref)} (#/components/schemas/ 만)`)
    const name = ref.slice(REF_PREFIX.length)
    if (!names.has(name)) fail(`${ptr}/$ref`, `$ref 대상 스키마 없음 "${name}"`)
    return { t: `components["schemas"][${JSON.stringify(name)}]`, union: false }
  }

  if (has('anyOf')) {
    const other = present.find((k) => k !== 'anyOf')
    if (other) conflict('anyOf', other)
    if (!Array.isArray(node.anyOf) || node.anyOf.length === 0) fail(`${ptr}/anyOf`, 'anyOf 가 비어 있지 않은 배열이 아님')
    const parts = node.anyOf.map((el, i) => convert(el, `${ptr}/anyOf/${i}`, ind, names))
    return { t: parts.map((p) => p.t).join(' | '), union: parts.length > 1 || parts[0].union }
  }

  const types = has('type') ? (Array.isArray(node.type) ? node.type : [node.type]) : null

  if (has('enum') || has('const')) {
    if (has('enum') && has('const')) conflict('enum', 'const')
    const lit = has('enum') ? 'enum' : 'const'
    const other = present.find((k) => k !== lit && k !== 'type')
    if (other) conflict(lit, other)
    let values
    if (lit === 'enum') {
      if (!Array.isArray(node.enum) || node.enum.length === 0) fail(`${ptr}/enum`, 'enum 이 비어 있지 않은 배열이 아님')
      values = node.enum
    } else {
      values = [node.const]
    }
    if (types) {
      for (const v of values) {
        if (!literalMatches(v, types)) fail(`${ptr}/${lit}`, `값 ${JSON.stringify(v)} 이(가) type ${JSON.stringify(node.type)} 과 어긋남`)
      }
    }
    const parts = values.map((v) => literal(v, `${ptr}/${lit}`))
    return { t: parts.join(' | '), union: parts.length > 1 }
  }

  if (!types) {
    const other = present[0]
    if (other) fail(ptr, `"${other}" 은(는) type 없이 쓸 수 없음`)
    return { t: 'unknown', union: false }
  }

  if (types.length === 0) fail(`${ptr}/type`, 'type 이 비어 있음')
  if (has('items') && !types.includes('array')) fail(ptr, '"items" 는 type: array 층에서만')
  const objectish = ['properties', 'required', 'additionalProperties'].find((k) => has(k))
  if (objectish && !types.includes('object')) fail(ptr, `"${objectish}" 는 type: object 층에서만`)

  const parts = types.map((t) => {
    switch (t) {
      case 'string': return 'string'
      case 'integer':
      case 'number': return 'number'
      case 'boolean': return 'boolean'
      case 'null': return 'null'
      case 'object': return objectBody(node, ptr, ind, names)
      case 'array': return arrayBody(node, ptr, ind, names)
      default: return fail(`${ptr}/type`, `미지원 type ${JSON.stringify(t)}`)
    }
  })
  return { t: parts.join(' | '), union: parts.length > 1 }
}

function arrayBody(node, ptr, ind, names) {
  if (!Object.prototype.hasOwnProperty.call(node, 'items')) return 'unknown[]'
  const el = convert(node.items, `${ptr}/items`, ind, names)
  return el.union ? `(${el.t})[]` : `${el.t}[]`
}

function objectBody(node, ptr, ind, names) {
  const props = node.properties ?? {}
  if (!isPlainObject(props)) fail(`${ptr}/properties`, 'properties 가 객체가 아님')
  const required = node.required ?? []
  if (!Array.isArray(required)) fail(`${ptr}/required`, 'required 가 배열이 아님')
  const propNames = Object.keys(props)
  for (const r of required) {
    if (!Object.prototype.hasOwnProperty.call(props, r)) fail(`${ptr}/required`, `required 이름 "${r}" 이(가) properties 에 없음`)
  }
  const ap = node.additionalProperties
  const apEmpty = ap === undefined || ap === true || (isPlainObject(ap) && Object.keys(ap).length === 0)

  if (propNames.length === 0) {
    if (ap === false) return 'Record<string, never>'
    if (apEmpty) return '{ [key: string]: unknown; }'
    const v = convert(ap, `${ptr}/additionalProperties`, ind, names)
    return `{ [key: string]: ${v.t}; }`
  }

  if (!(apEmpty || ap === false)) {
    fail(`${ptr}/additionalProperties`, 'properties 와 함께 쓰는 비어 있지 않은 additionalProperties 스키마는 미지원')
  }
  const inner = `${ind}    `
  const lines = ['{']
  for (const name of [...propNames].sort()) {
    const v = convert(props[name], `${ptr}/properties/${esc(name)}`, inner, names)
    lines.push(`${inner}${key(name)}${names.force || required.includes(name) ? '' : '?'}: ${v.t};`)
  }
  if (ap === true || (isPlainObject(ap) && Object.keys(ap).length === 0)) lines.push(`${inner}[key: string]: unknown;`)
  lines.push(`${ind}}`)
  return lines.join('\n')
}

// 응답 전용 필수화 — `paths`에서 응답 루트·요청 루트 `$ref`를 모아 `components.schemas` 본문의 `$ref`로 닫는다.
// 응답 도달 ∧ 요청 미도달 = 응답 전용(전 속성 필수). paths 는 `$ref` 수집만(키워드 검사는 schemas 에만).
const HTTP_METHODS = new Set(['get', 'put', 'post', 'delete', 'patch', 'options', 'head', 'trace'])

function collectRefs(node, ptr, names, out) {
  if (Array.isArray(node)) {
    node.forEach((v, i) => collectRefs(v, `${ptr}/${i}`, names, out))
  } else if (isPlainObject(node)) {
    for (const [k, v] of Object.entries(node)) {
      if (k === '$ref') {
        if (typeof v !== 'string' || !v.startsWith(REF_PREFIX) || !names.has(v.slice(REF_PREFIX.length))) {
          fail(`${ptr}/$ref`, `도달 판정 불가 $ref ${JSON.stringify(v)} (#/components/schemas/<존재 이름> 만)`)
        }
        out.add(v.slice(REF_PREFIX.length))
      } else {
        collectRefs(v, `${ptr}/${esc(k)}`, names, out)
      }
    }
  }
}

function noRefs(node, ptr, names) {
  const tmp = new Set()
  collectRefs(node, ptr, names, tmp)
  if (tmp.size > 0) fail(ptr, '응답·요청 3구역(responses·requestBody·parameters) 밖의 $ref')
}

function closure(roots, schemas, names) {
  const seen = new Set()
  const stack = [...roots]
  while (stack.length > 0) {
    const nm = stack.pop()
    if (seen.has(nm)) continue
    seen.add(nm)
    const next = new Set()
    collectRefs(schemas[nm], `/components/schemas/${esc(nm)}`, names, next)
    stack.push(...next)
  }
  return seen
}

export function classify(spec, names) {
  const empty = new Set()
  if (spec.paths === undefined) return { responseOnly: empty, request: empty, response: empty, both: empty }
  if (!isPlainObject(spec.paths)) fail('/paths', 'paths 가 객체가 아님')
  const resRoots = new Set()
  const reqRoots = new Set()
  for (const [p, item] of Object.entries(spec.paths)) {
    const ip = `/paths/${esc(p)}`
    if (!isPlainObject(item)) fail(ip, 'path item 이 객체가 아님')
    for (const [k, v] of Object.entries(item)) {
      const kp = `${ip}/${esc(k)}`
      if (k === '$ref') fail(kp, 'path item 수준 $ref 는 미지원 (도달 판정 불가)')
      else if (k === 'parameters') collectRefs(v, kp, names, reqRoots)
      else if (!HTTP_METHODS.has(k)) noRefs(v, kp, names)
      else if (!isPlainObject(v)) fail(kp, 'HTTP 메서드 연산이 객체가 아님')
      else {
        for (const [ok, ov] of Object.entries(v)) {
          const op = `${kp}/${esc(ok)}`
          if (ok === 'responses') collectRefs(ov, op, names, resRoots)
          else if (ok === 'requestBody' || ok === 'parameters') collectRefs(ov, op, names, reqRoots)
          else noRefs(ov, op, names)
        }
      }
    }
  }
  const schemas = spec.components.schemas
  const response = closure(resRoots, schemas, names)
  const request = closure(reqRoots, schemas, names)
  const responseOnly = new Set([...response].filter((n) => !request.has(n)))
  const both = new Set([...response].filter((n) => request.has(n)))
  return { responseOnly, request, response, both }
}

export function generateSchemaTs(spec) {
  if (!isPlainObject(spec)) fail('', '스냅숏이 객체가 아님')
  if (typeof spec.openapi !== 'string' || !spec.openapi.startsWith('3.1.')) {
    fail('/openapi', `OpenAPI 3.1.x 만 지원 (입력 ${JSON.stringify(spec.openapi)})`)
  }
  const schemas = spec.components?.schemas
  if (!isPlainObject(schemas)) fail('/components/schemas', 'components.schemas 없음')
  const names = new Set(Object.keys(schemas))
  const ind = '        '
  const out = [...BANNER, '', 'export interface components {', '    schemas: {']
  const { responseOnly } = classify(spec, names)
  for (const name of [...names].sort()) {
    names.force = responseOnly.has(name)
    const v = convert(schemas[name], `/components/schemas/${esc(name)}`, ind, names)
    out.push(`${ind}${key(name)}: ${v.t};`)
  }
  out.push('    };', '}')
  return `${out.join('\n')}\n`
}

// 정션·심볼릭 링크 경로로 실행해도 같은 파일이면 진입(argv[1] 은 링크 경로 · import.meta.url 은 realpath)
function isDirectRun() {
  if (!process.argv[1]) return false
  try {
    return realpathSync(resolve(process.argv[1])) === realpathSync(fileURLToPath(import.meta.url))
  } catch {
    return false
  }
}

function main() {
  const mode = process.argv[2] ?? '--write'
  if (mode !== '--write' && mode !== '--check') {
    console.error('사용법: node scripts/gen-api.mjs [--write|--check]')
    return 2
  }
  const input = process.env.GEN_API_INPUT ?? join(FRONT, 'openapi.json')
  const output = process.env.GEN_API_OUTPUT ?? join(FRONT, 'src', 'api', 'schema.gen.ts')
  if (!existsSync(input)) {
    console.error(`입력 없음: ${input} — python backend/scripts/dump_openapi.py 로 스냅숏을 먼저 만든다`)
    return 2
  }
  let text
  try {
    text = generateSchemaTs(JSON.parse(readFileSync(input, 'utf8')))
  } catch (e) {
    console.error(`생성 불가(미지원 구성): ${e instanceof Error ? e.message : String(e)}`)
    return 3
  }
  if (mode === '--write') {
    writeFileSync(output, text, 'utf8')
    console.log(`기록: ${output}`)
    return 0
  }
  const committed = existsSync(output) ? readFileSync(output, 'utf8').replace(/\r\n/g, '\n') : null
  if (committed === text) {
    console.log('API 타입 최신 (schema.gen.ts == openapi.json 생성 결과)')
    return 0
  }
  console.error('API 타입 낡음 — `npm run gen:api` 로 재생성해 커밋한다 (schema.gen.ts != openapi.json 생성 결과)')
  return 1
}

if (isDirectRun()) {
  process.exitCode = main()
}
