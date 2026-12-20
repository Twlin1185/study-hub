// 이탈 시 저장 실패 보존본 — **표면 중립** 저장소(stage-78 §2 G · 설계 §7 `[S78]`).
// `sessionSnapshotStorage.ts`(크래시 스냅샷 — 진입 시점 체크포인트)의 형제 모듈이다. 그쪽은
// "[취소]가 돌아갈 자리", 이쪽은 "화면을 떠날 때 마지막 저장이 실패해 서버에 닿지 못한 편집"이다.
//
// - 키 = `studyhub.<surface>.unsaved.<id>`(surface = `note` | `doc` — 스냅샷 키와 같은 접두)
// - **localStorage**(탭을 닫아도 남아야 한다 — 크래시 스냅샷과 같은 이유)
// - 값 = `{ v: 1, savedAt: <ISO>, payload: <보낸 PATCH 본문 그대로> }`
// - 읽기 = 파싱·형태 검증 실패면 키 삭제 + 없음
// - 직렬화 1,500,000자 상한 · 넘거나 `setItem` 예외면 쓰지 않고 실패 반환
// - **만료 0**(사용자 데이터 — 자동 삭제 금지) · 대상당 슬롯 1(새 실패가 덮어쓴다)
// - 지우는 때(호출부 몫) = [버리기] 확정 · [되살리기] 뒤 첫 저장 성공 · 진입 시 서버 내용과 같음
//
// **import 0**(형제 `sessionSnapshotStorage.ts`와 같이) — 문서 상세(엔트리 청크)가 보존본 확인을 위해
// 정적으로 가져오므로 아무것도 끌고 오지 않게 둔다. 실패 토스트는 호출부(편집 표면)가 `notify`로
// `toast.error`를 넘긴다(검증 스크립트도 같은 방식으로 주입).

export type UnsavedSurface = 'note' | 'doc'

export interface UnsavedEntry {
  v: 1
  savedAt: string
  payload: Record<string, unknown>
}

export type UnsavedWriteResult = 'ok' | 'too_large' | 'failed'

/** 직렬화 길이 상한(문자 수) — localStorage 한도(대개 5MB ≈ UTF-16 약 250만 자) 안에서 스냅샷과 나눠 쓴다. */
export const UNSAVED_MAX_CHARS = 1_500_000

export function unsavedStorageKey(surface: UnsavedSurface, id: number): string {
  return `studyhub.${surface}.unsaved.${id}`
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
}

function isUnsavedEntry(value: unknown): value is UnsavedEntry {
  return isPlainObject(value) && value.v === 1 && typeof value.savedAt === 'string' && isPlainObject(value.payload)
}

function removeKey(key: string): void {
  try {
    window.localStorage.removeItem(key)
  } catch {
    // 지우기 실패는 조용히 무시한다 — 다음 읽기에서 다시 검증한다.
  }
}

/** 부재 = `null` · 손상(파싱 실패·형태 불일치) = 키 삭제 + `null`. */
export function readUnsaved(surface: UnsavedSurface, id: number): UnsavedEntry | null {
  const key = unsavedStorageKey(surface, id)
  let raw: string | null
  try {
    raw = window.localStorage.getItem(key)
  } catch {
    return null
  }
  if (!raw) return null
  try {
    const parsed: unknown = JSON.parse(raw)
    if (isUnsavedEntry(parsed)) return parsed
  } catch {
    // 아래에서 삭제
  }
  removeKey(key)
  return null
}

/** 보낸 PATCH 본문을 그대로 보관한다 — 상한 초과 `'too_large'` · 쓰기 예외(용량·비공개 모드) `'failed'`. */
export function saveUnsaved(
  surface: UnsavedSurface,
  id: number,
  payload: object,
  now: Date = new Date(),
): UnsavedWriteResult {
  let serialized: string
  try {
    const entry: UnsavedEntry = { v: 1, savedAt: now.toISOString(), payload: payload as Record<string, unknown> }
    serialized = JSON.stringify(entry)
  } catch {
    return 'failed'
  }
  if (serialized.length > UNSAVED_MAX_CHARS) return 'too_large'
  try {
    window.localStorage.setItem(unsavedStorageKey(surface, id), serialized)
    notifyUnsavedChanged(surface, id)
    return 'ok'
  } catch {
    return 'failed'
  }
}

export function clearUnsaved(surface: UnsavedSurface, id: number): void {
  removeKey(unsavedStorageKey(surface, id))
  notifyUnsavedChanged(surface, id)
}

/** 같은 탭 구독자(문서 상세 보기 모드의 "저장하지 못한 편집" 1줄)에게 보존본 변화를 알린다. */
export const UNSAVED_CHANGED_EVENT = 'studyhub:unsaved-changed'

function notifyUnsavedChanged(surface: UnsavedSurface, id: number): void {
  try {
    window.dispatchEvent(new window.CustomEvent(UNSAVED_CHANGED_EVENT, { detail: { surface, id } }))
  } catch {
    // 알림 실패는 보존 동작에 영향 없다 — 구독자는 다음 진입에서 다시 읽는다.
  }
}

function stableStringify(value: unknown): string {
  return JSON.stringify(value, (_k, v: unknown) => {
    if (v !== null && typeof v === 'object' && !Array.isArray(v)) {
      const o = v as Record<string, unknown>
      return Object.fromEntries(Object.keys(o).sort().map((k) => [k, o[k]]))
    }
    return v
  })
}

/**
 * 블록 밖 사이드카(표 열 정렬 `table:align` 등) 동등 — 지우는 때 ③("이미 반영됨") 판정 전용.
 * 키 순서 무관 비교 · 애매하면(직렬화 예외) "다르다" = 보존 유지.
 */
export function sidecarsEqual(a: unknown, b: unknown): boolean {
  try {
    return stableStringify(a ?? {}) === stableStringify(b ?? {})
  } catch {
    return false
  }
}

/** 언마운트 저장 실패 토스트 문구(§2 G — 표면 2 × 보관 성패 2). */
export function unmountFailureToast(
  surface: UnsavedSurface,
  result: UnsavedWriteResult,
): { message: string; detail: string } {
  const message = surface === 'note' ? '노트를 저장하지 못했습니다' : '문서를 저장하지 못했습니다'
  const detail =
    result === 'ok'
      ? '편집 내용은 이 브라우저에 보관했습니다 — 다시 열면 되살릴 수 있습니다'
      : '이 브라우저에 보관하지도 못했습니다(저장 공간 부족)'
  return { message, detail }
}

/**
 * 화면을 떠날 때의 저장 1건 판정(`settleLeaveSaves`가 호출) — `send`는 `mutateAsync`(또는 이미
 * 진행 중인 저장의 약속).
 *
 * 호출별 콜백(`onSuccess`·`onError`)은 구독자가 사라지면 불리지 않지만(TanStack `hasListeners` 게이트 — 화면이
 * 이미 언마운트됐다), `mutateAsync`의 약속은 구독자 없이도 거절된다. 그래서 실패를 여기서 잡아
 * ① 보존(`saveUnsaved`) ② 실패 토스트 1건(`notify` — 호출부가 `toast.error`를 넘긴다)을 띄운다.
 * `clearOnSuccess` = [되살리기] 뒤라면 이 저장의 성공이 "첫 저장 성공"(지우는 때 ②)이다.
 */
export function sendUnmountSave(
  surface: UnsavedSurface,
  id: number,
  payload: object,
  send: () => Promise<unknown>,
  opts: { notify: (message: string, detail?: string) => unknown; clearOnSuccess?: boolean },
): Promise<'saved' | UnsavedWriteResult> {
  let pending: Promise<unknown>
  try {
    pending = send()
  } catch (error) {
    pending = Promise.reject(error)
  }
  return pending.then(
    () => {
      if (opts.clearOnSuccess) clearUnsaved(surface, id)
      return 'saved' as const
    },
    () => {
      const result = saveUnsaved(surface, id, payload)
      const text = unmountFailureToast(surface, result)
      opts.notify(text.message, text.detail)
      return result
    },
  )
}

/** 화면 안에서 보낸 저장의 진행 중 기록(stage-79 §2 A-1) — 떠날 때 `settleLeaveSaves`가 이어받는다. */
export interface InFlightSave {
  /** 보낸 PATCH 본문(보존본과 같은 모양). */
  payload: object
  /** `mutateAsync`가 돌려준 **원본** 약속 — 거절이 보여야 한다(`.catch`를 단 파생 약속이 아니다). */
  promise: Promise<unknown>
  /** 보낼 때 캡처 — [되살리기] 뒤에 보낸 저장인가(지우는 때 ②). */
  clearOnSuccess: boolean
}

/** 떠나는 순간 만들어 둔 마지막 저장 — `send`는 부를 때 비로소 요청이 나간다. */
export interface LastSave {
  payload: object
  send: () => Promise<unknown>
  clearOnSuccess: boolean
}

/**
 * 화면을 떠날 때의 저장 정리(stage-79 §2 A-2) — 두 편집 표면 공용.
 *
 * | 진행 중 | 마지막 | 동작 |
 * |---|---|---|
 * | 없음 | 없음 | 아무것도 안 함(`'idle'`) |
 * | 없음 | 있음 | **동기로** 바로 보냄 — 실패 = 보관 + 토스트 |
 * | 있음 | 없음 | 새 요청 0 — 진행 중 저장을 이어받아 실패 = 그 저장이 보낸 내용을 보관 + 토스트 |
 * | 있음 | 있음 | 앞 저장이 끝난 뒤(성공·실패 무관) 보냄 — 마지막 저장의 결과만 판정 |
 *
 * 마지막 행: 옛 내용이 새 내용을 덮지 않게 줄을 세운다. 앞 저장의 실패는 마지막 저장이 전체 내용을
 * 담으므로 알리지 않는다. 앞 저장의 성공으로 보존본을 지우는 일은 마지막 저장을 보내기 **전에**
 * 끝낸다 — 마지막 저장 실패로 방금 보관한 것을 지우는 순서가 생기지 않는다.
 */
export function settleLeaveSaves(
  surface: UnsavedSurface,
  id: number,
  inFlight: InFlightSave | null,
  last: LastSave | null,
  notify: (message: string, detail?: string) => unknown,
): Promise<'idle' | 'saved' | UnsavedWriteResult> {
  const sendLast = (save: LastSave) =>
    sendUnmountSave(surface, id, save.payload, save.send, { notify, clearOnSuccess: save.clearOnSuccess })

  if (!inFlight) return last ? sendLast(last) : Promise.resolve('idle' as const)
  if (!last) return sendLast({ ...inFlight, send: () => inFlight.promise })
  return inFlight.promise
    .then(
      () => {
        if (inFlight.clearOnSuccess) clearUnsaved(surface, id)
      },
      () => undefined,
    )
    .then(() => sendLast(last))
}

/** 보존본 필드 검증(되살리기 전) — 블록 문서 모양(`{ blocks: [] }`)인지. 아니면 "되살릴 수 없는 형식". */
export function isBlockDocumentLike(value: unknown): boolean {
  return isPlainObject(value) && Array.isArray(value.blocks)
}

/** 안내 띠의 시각 표기 — 손상된 시각 문자열은 원문 그대로. */
export function formatUnsavedAt(savedAt: string): string {
  const d = new Date(savedAt)
  return Number.isNaN(d.getTime()) ? savedAt : d.toLocaleString()
}
