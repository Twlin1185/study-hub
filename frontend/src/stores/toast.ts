import { create } from 'zustand'

// 전역 토스트 저장소(stage-78 §2 B) — React 밖(MutationCache·정리 코드)에서도 호출한다.
// 성공 = 1줄 · 약 4초 뒤 자동 소멸(포인터·포커스가 올라 있으면 정지 → 벗어나면 4초 새로) ·
// 실패 = 머리 1줄 + 선택 상세 1줄 · 닫을 때까지 유지. 같은 항목은 합치고 최대 3개.
export type ToastKind = 'success' | 'error'

export interface ToastItem {
  id: number
  kind: ToastKind
  message: string
  detail?: string
}

export const SUCCESS_MS = 4000
export const MAX_TOASTS = 3

interface ToastStore {
  toasts: ToastItem[]
}

export const useToastStore = create<ToastStore>(() => ({ toasts: [] }))

let seq = 0
// 타이머는 저장소 모듈이 쥔다(컴포넌트 재렌더와 무관 — 정지·재개가 재렌더를 일으키지 않게).
const timers = new Map<number, ReturnType<typeof setTimeout>>()
// 포인터·포커스가 올라 있는(정지 중인) 항목 — 같은 성공이 다시 들어와도 정지를 풀지 않게.
const held = new Set<number>()

function clearTimer(id: number) {
  const t = timers.get(id)
  if (t != null) {
    clearTimeout(t)
    timers.delete(id)
  }
}

function armTimer(id: number) {
  clearTimer(id)
  timers.set(
    id,
    setTimeout(() => {
      timers.delete(id)
      dismissToast(id)
    }, SUCCESS_MS),
  )
}

export function dismissToast(id: number) {
  clearTimer(id)
  held.delete(id)
  useToastStore.setState((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) }))
}

/** 전부 비운다(검증·초기화용). */
export function clearToasts() {
  for (const id of Array.from(timers.keys())) clearTimer(id)
  held.clear()
  useToastStore.setState({ toasts: [] })
}

/** 포인터·포커스가 올라 있는 동안 자동 소멸 정지. */
export function holdToast(id: number) {
  held.add(id)
  clearTimer(id)
}

/** 벗어났다 — 성공 항목이면 4초를 새로 센다(실패는 자동 소멸 0). */
export function releaseToast(id: number) {
  held.delete(id)
  const t = useToastStore.getState().toasts.find((x) => x.id === id)
  if (t?.kind === 'success') armTimer(id)
}

function push(kind: ToastKind, message: string, detail?: string) {
  const state = useToastStore.getState()
  const same = state.toasts.find((t) => t.kind === kind && t.message === message && t.detail === detail)
  if (same) {
    // 중복 합치기 — 새로 쌓지 않는다(성공이면 타이머만 다시 센다 — 단 정지 중이면 정지 유지:
    // 포인터·포커스가 올라 있는 동안 사라지면 안 된다. 벗어날 때 release가 4초를 새로 센다).
    if (kind === 'success' && !held.has(same.id)) armTimer(same.id)
    return same.id
  }
  const id = ++seq
  let next = [...state.toasts, { id, kind, message, detail }]
  while (next.length > MAX_TOASTS) {
    // 넘치면 가장 오래된 성공부터, 성공이 없으면 가장 오래된 실패를 내린다.
    // (방금 쌓은 항목은 후보에서 뺀다 — 실패 3개 위에 온 성공이 곧바로 사라지지 않게.)
    const older = next.slice(0, -1)
    const victim = older.find((t) => t.kind === 'success') ?? older[0]
    clearTimer(victim.id)
    held.delete(victim.id)
    next =next.filter((t) => t.id !== victim.id)
  }
  useToastStore.setState({ toasts: next })
  if (kind === 'success') armTimer(id)
  return id
}

export const toast = {
  success: (message: string) => push('success', message),
  error: (message: string, detail?: string) => push('error', message, detail),
}
