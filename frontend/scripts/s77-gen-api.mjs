// stage-77 — gen-api.mjs 변환 검증(§3 F-2 ①~⑤). 실행: `node scripts/s77-gen-api.mjs`(frontend/). 의존 0(node 내장).
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { generateSchemaTs } from './gen-api.mjs'

const FRONT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
let n = 0

const spec = (schemas, openapi = '3.1.0') => ({ openapi, components: { schemas } })
// 단일 스키마 X 의 타입 부분(`        X: ` 뒤 ~ 마지막 `;`)만 뽑는다. 다른 스키마는 extra 로.
function typeOf(schema, extra = {}) {
  const out = generateSchemaTs(spec({ X: schema, ...extra }))
  const m = out.match(/\n {8}X: ([\s\S]*?);\n(?: {8}[A-Za-z_$"]|    \};)/)
  assert.ok(m, `X 추출 실패:\n${out}`)
  return m[1]
}
function eq(label, schema, expected, extra) {
  assert.equal(typeOf(schema, extra), expected, label)
  n++
}
function throwsAt(label, s, ptrPart) {
  assert.throws(() => generateSchemaTs(s), (e) => e instanceof Error && e.message.includes(ptrPart), label)
  n++
}
const wrap = (schema, extra = {}) => spec({ X: schema, ...extra })

// ① 지원 변환
eq('$ref', { $ref: '#/components/schemas/Y' }, 'components["schemas"]["Y"]', { Y: { type: 'string' } })
eq('string', { type: 'string' }, 'string')
eq('integer', { type: 'integer' }, 'number')
eq('number', { type: 'number' }, 'number')
eq('boolean', { type: 'boolean' }, 'boolean')
eq('null', { type: 'null' }, 'null')
eq('type 배열 표기', { type: ['string', 'null'] }, 'string | null')
eq('object 빈', { type: 'object' }, '{ [key: string]: unknown; }')
eq('array items 없음', { type: 'array' }, 'unknown[]')
eq('array items', { type: 'array', items: { type: 'string' } }, 'string[]')
eq('배열 안 유니온 괄호', { type: 'array', items: { anyOf: [{ type: 'string' }, { type: 'null' }] } }, '(string | null)[]')
eq('enum 문자열', { type: 'string', enum: ['a', 'b'] }, '"a" | "b"')
eq('enum 이스케이프', { type: 'string', enum: ['a"b', 'c\\d', "it's"] }, '"a\\"b" | "c\\\\d" | "it\'s"')
eq('enum 수·불리언·null', { enum: [1, true, null] }, '1 | true | null')
eq('const + type', { type: 'string', const: 'k' }, '"k"')
eq('const 단독', { const: 3 }, '3')
eq('anyOf null 유니온', { anyOf: [{ type: 'string' }, { type: 'null' }] }, 'string | null')
eq('anyOf 주석 공존', { anyOf: [{ type: 'integer' }, { type: 'null' }], title: 'T', default: null }, 'number | null')
eq(
  'properties required/optional',
  { type: 'object', properties: { b: { type: 'string' }, a: { type: 'integer' } }, required: ['a'] },
  '{\n            a: number;\n            b?: string;\n        }',
)
eq('ap 스키마', { type: 'object', additionalProperties: { type: 'integer' } }, '{ [key: string]: number; }')
eq('ap true', { type: 'object', additionalProperties: true }, '{ [key: string]: unknown; }')
eq('ap {}', { type: 'object', additionalProperties: {} }, '{ [key: string]: unknown; }')
eq('ap 미기재', { type: 'object' }, '{ [key: string]: unknown; }')
eq('ap false', { type: 'object', additionalProperties: false }, 'Record<string, never>')
eq(
  'properties + ap true',
  { type: 'object', properties: { a: { type: 'string' } }, additionalProperties: true },
  '{\n            a?: string;\n            [key: string]: unknown;\n        }',
)
eq(
  'properties + ap false',
  { type: 'object', properties: { a: { type: 'string' } }, additionalProperties: false },
  '{\n            a?: string;\n        }',
)
eq(
  '주석 키워드 무시',
  {
    type: 'string', title: 'T', description: 'd', default: 'x', format: 'date', maxLength: 3, minLength: 1,
    minimum: 0, maximum: 9, contentMediaType: 'text/plain',
  },
  'string',
)
eq('배열 주석', { type: 'array', items: { type: 'integer' }, minItems: 1, maxItems: 2 }, 'number[]')
eq('형 없음 {}', {}, 'unknown')
eq('형 없음 title', { title: 'Any' }, 'unknown')
{
  const out = generateSchemaTs(wrap({ type: 'object', properties: { 'a-b': { type: 'string' }, from: { type: 'string' } }, required: ['a-b', 'from'] }))
  assert.ok(out.includes('"a-b": string;') && out.includes('from: string;'))
  n++
}
{
  const out = generateSchemaTs(spec({ 'Weird-Name': { type: 'string' } }))
  assert.ok(out.includes('"Weird-Name": string;'))
  n++
}
{
  const out = generateSchemaTs(wrap({ type: 'string' }))
  assert.ok(out.endsWith('\n') && !out.endsWith('\n\n') && !out.includes('\r'))
  assert.equal(out.split('\n').slice(0, 2).every((l) => l.startsWith('//')), true)
  assert.equal((out.match(/^export /gm) ?? []).length, 1)
  n++
}

// ② 미지원 = 실패 (메시지에 JSON 포인터 경로)
const P = '/components/schemas/X'
for (const kw of ['allOf', 'oneOf', 'prefixItems', 'discriminator', 'nullable', 'not', 'pattern', '$defs']) {
  throwsAt(`미지원 ${kw}`, wrap({ type: 'object', [kw]: [] }), `${P}/${kw}`)
}
throwsAt('중첩 경로', wrap({ type: 'object', properties: { a: { type: 'array', items: { oneOf: [] } } } }), `${P}/properties/a/items/oneOf`)
throwsAt('외부 $ref', wrap({ $ref: 'http://x/y.json' }), `${P}/$ref`)
throwsAt('비-schemas $ref', wrap({ $ref: '#/components/responses/R' }), `${P}/$ref`)
throwsAt('없는 스키마 $ref', wrap({ $ref: '#/components/schemas/Nope' }), `${P}/$ref`)
throwsAt('required 밖 이름', wrap({ type: 'object', properties: { a: { type: 'string' } }, required: ['zz'] }), `${P}/required`)
throwsAt('$ref + type', wrap({ $ref: '#/components/schemas/X', type: 'string' }), P)
throwsAt('anyOf + type', wrap({ anyOf: [{ type: 'string' }], type: 'string' }), P)
throwsAt('$ref + anyOf', wrap({ $ref: '#/components/schemas/X', anyOf: [] }), P)
throwsAt('enum + const', wrap({ enum: ['a'], const: 'a' }), P)
throwsAt('enum + properties', wrap({ type: 'object', enum: ['a'], properties: {} }), P)
throwsAt('enum 값 형 불일치', wrap({ type: 'string', enum: [1] }), `${P}/enum`)
throwsAt('const 값 형 불일치', wrap({ type: 'integer', const: 'a' }), `${P}/const`)
throwsAt('properties + 비어 있지 않은 ap', wrap({ type: 'object', properties: { a: { type: 'string' } }, additionalProperties: { type: 'string' } }), `${P}/additionalProperties`)
throwsAt('properties 가 object 아님', wrap({ type: 'string', properties: { a: { type: 'string' } } }), P)
throwsAt('properties type 없음', wrap({ properties: { a: { type: 'string' } } }), P)
throwsAt('items 가 array 아님', wrap({ type: 'string', items: { type: 'string' } }), P)
throwsAt('미지원 type', wrap({ type: 'tuple' }), `${P}/type`)
assert.throws(() => generateSchemaTs(spec({ X: { type: 'string' } }, '3.0.3')), /\/openapi/)
n++

// ③ 오판 방지 — 필드 이름이 키워드와 같아도 속성
{
  const out = generateSchemaTs(wrap({
    type: 'object',
    properties: { allOf: { type: 'string' }, description: { type: 'string' }, items: { type: 'array', items: { type: 'string' } }, default: { type: 'integer' } },
    required: ['allOf', 'items'],
  }))
  assert.ok(out.includes('allOf: string;'))
  assert.ok(out.includes('description?: string;'))
  assert.ok(out.includes('items: string[];'))
  assert.ok(out.includes('default?: number;'))
  n++
}

// ④ 결정성 — 키 순서를 뒤섞은 같은 스펙 → 같은 바이트
{
  const a = spec({
    B: { type: 'object', properties: { y: { type: 'string' }, x: { type: 'integer' } }, required: ['x', 'y'] },
    A: { type: 'string', enum: ['q', 'p'] },
  })
  const b = {
    components: { schemas: {
      A: { enum: ['q', 'p'], type: 'string' },
      B: { required: ['y', 'x'], properties: { x: { type: 'integer' }, y: { type: 'string' } }, type: 'object' },
    } },
    openapi: '3.1.0',
  }
  assert.equal(generateSchemaTs(a), generateSchemaTs(b))
  const out = generateSchemaTs(a)
  assert.ok(out.indexOf('        A:') < out.indexOf('        B:'))
  assert.ok(out.indexOf('x: number') < out.indexOf('y: string'))
  n++
}

// ⑥ 응답 전용 필수화
{
  const ref = (name) => ({ $ref: `#/components/schemas/${name}` })
  const resp = (name, code = '200') => ({ responses: { [code]: { content: { 'application/json': { schema: ref(name) } } } } })
  const obj = (props, extra = {}) => ({ type: 'object', properties: props, ...extra })
  const gen = (schemas, paths) => generateSchemaTs({ openapi: '3.1.0', components: { schemas }, paths })
  const body = (out, name) => out.split(`\n        ${name}: {`)[1].split('\n        };')[0]

  // ⓐ 응답 전용 — required 밖도 `:` · `| null` 유지
  let out = gen({ A: obj({ a: { type: 'string' }, b: { anyOf: [{ type: 'string' }, { type: 'null' }] } }, { required: ['a'] }) }, { '/x': { get: resp('A') } })
  assert.ok(body(out, 'A').includes('b: string | null;') && !body(out, 'A').includes('?:'))
  n++
  // ⓑ requestBody 만 → required 그대로
  out = gen({ A: obj({ a: { type: 'string' } }) }, { '/x': { post: { requestBody: { content: { 'application/json': { schema: ref('A') } } } } } })
  assert.ok(body(out, 'A').includes('a?: string;'))
  n++
  // ⓒ 연산 parameters 만 → required 그대로 (path item parameters 포함)
  out = gen({ A: obj({ a: { type: 'string' } }), B: obj({ b: { type: 'string' } }) }, {
    '/x': { parameters: [{ name: 'q', in: 'query', schema: ref('B') }], get: { parameters: [{ name: 'p', in: 'query', schema: ref('A') }] } },
  })
  assert.ok(body(out, 'A').includes('a?: string;') && body(out, 'B').includes('b?: string;'))
  n++
  // ⓓ 양쪽 도달 → required 그대로
  out = gen({ A: obj({ a: { type: 'string' } }) }, { '/x': { post: { ...resp('A'), requestBody: { content: { 'application/json': { schema: ref('A') } } } } } })
  assert.ok(body(out, 'A').includes('a?: string;'))
  n++
  // ⓔ 중첩 A → properties B → items C
  out = gen({
    A: obj({ b: ref('B') }),
    B: obj({ cs: { type: 'array', items: ref('C') }, z: { type: 'string' } }),
    C: obj({ c: { type: 'string' } }),
  }, { '/x': { get: resp('A') } })
  assert.ok(body(out, 'B').includes('z: string;') && body(out, 'C').includes('c: string;') && !out.includes('?:'))
  n++
  // ⓕ 요청 X → B · 응답 A → B : B 는 양쪽 도달
  out = gen({ A: obj({ b: ref('B') }), B: obj({ z: { type: 'string' } }), X: obj({ b: ref('B') }) }, {
    '/x': { post: { ...resp('A'), requestBody: { content: { 'application/json': { schema: ref('X') } } } } },
  })
  assert.ok(body(out, 'B').includes('z?: string;') && body(out, 'A').includes('b: components'))
  n++
  // ⓖ 미도달 → required 그대로
  out = gen({ A: obj({ a: { type: 'string' } }), U: obj({ u: { type: 'string' } }) }, { '/x': { get: resp('A') } })
  assert.ok(body(out, 'U').includes('u?: string;'))
  n++
  // ⓗ 200 외 상태 코드도 응답 루트
  out = gen({ A: obj({ a: { type: 'string' } }), V: obj({ v: { type: 'string' } }) }, { '/x': { post: { responses: { 201: { content: { 'application/json': { schema: ref('A') } } }, 422: { content: { 'application/json': { schema: ref('V') } } } } } } })
  assert.ok(body(out, 'A').includes('a: string;') && body(out, 'V').includes('v: string;'))
  n++
  // ⓘ 실패 — 외부·없는 이름 $ref · 3구역 밖 $ref / paths 안 화이트리스트 밖 키워드는 허용
  const S = { A: obj({ a: { type: 'string' } }) }
  assert.throws(() => gen(S, { '/x': { get: { responses: { 200: { content: { j: { schema: { $ref: 'http://x/y' } } } } } } } }), /\/paths\//)
  assert.throws(() => gen(S, { '/x': { get: resp('Nope') } }), /\/paths\//)
  assert.throws(() => gen(S, { '/x': { get: { callbacks: { cb: { schema: ref('A') } } } } }), /\/paths\/.*callbacks/)
  n += 3
  // path item 수준 $ref · 비객체 연산 값 = throw
  assert.throws(() => gen(S, { '/x': { $ref: '#/components/schemas/A' } }), /\/paths\/~1x\/\$ref/)
  assert.throws(() => gen(S, { '/x': { get: 'oops' } }), /\/paths\/~1x\/get/)
  n += 2
  out = gen(S, { '/x': { get: { responses: { 200: { examples: { e: { value: 1 } }, content: { j: { schema: ref('A'), examples: { k: 1 } } } } } } } })
  assert.ok(body(out, 'A').includes('a: string;'))
  n++
}

// ⑤ 실 스냅숏 — 커밋된 openapi.json → 커밋된 schema.gen.ts
{
  const snap = join(FRONT, 'openapi.json')
  const gen = join(FRONT, 'src', 'api', 'schema.gen.ts')
  if (existsSync(snap) && existsSync(gen)) {
    const out = generateSchemaTs(JSON.parse(readFileSync(snap, 'utf8')))
    assert.equal(readFileSync(gen, 'utf8').replace(/\r\n/g, '\n'), out)
    n++
  }
}

console.log(`s77-gen-api: ${n}건 통과`)
