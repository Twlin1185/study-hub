import { useEffect, useRef } from 'react'
import type { RefObject } from 'react'

// stage-61 §2 E — 전면 오버레이 공용 동작(스택 · Esc 최상단 1개 · 첫 포커스 · Tab 트랩 · 복귀 · 스크롤 잠금).
// 시각 부품은 만들지 않는다 — 동작만 수렴. 신규 의존 0.

export interface UseOverlayOptions {
  /** 기본 true(조건부 마운트 컴포넌트용). */
  open?: boolean
  onClose: () => void
  /** role="dialog" 패널 요소 — `tabIndex={-1}` + `outline-none` 을 달 것. */
  containerRef: RefObject<HTMLElement | null>
  /** 기본 true. false면 Esc가 무시된다(닫기 없는 강제 모달). */
  closeOnEsc?: boolean
  /** 기본 true. */
  restoreFocus?: boolean
  /** 기본 true. */
  lockScroll?: boolean
}

interface Entry {
  containerRef: RefObject<HTMLElement | null>
  onClose: () => void
  closeOnEsc: boolean
}

// ① 모듈 수준 스택 — window keydown 리스너는 스택 전체에 1개.
const stack: Entry[] = []

const FOCUSABLE =
  'a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"]), [contenteditable="true"]'

function focusables(root: HTMLElement): HTMLElement[] {
  return Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE)).filter((el) => {
    if ((el as HTMLButtonElement).disabled) return false
    if (el.closest('[inert]')) return false
    if (el.getAttribute('aria-hidden') === 'true') return false
    // 숨김 판정 — display:none/visibility:hidden 은 offsetParent 또는 클라이언트 rect 로 걸러낸다.
    if (el.getClientRects().length === 0) return false
    return getComputedStyle(el).visibility !== 'hidden'
  })
}

function onKeyDown(e: KeyboardEvent) {
  const top = stack[stack.length - 1]
  if (!top) return
  if (e.key === 'Escape') {
    // 10-1ⓑ 유지 — 조합 키·한글 조합 중·안쪽 위젯이 이미 소비한 Esc는 무시.
    if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing || e.defaultPrevented) return
    if (!top.closeOnEsc) return
    top.onClose()
    return
  }
  // 안쪽 위젯(편집기 들여쓰기 등)이 이미 소비한 Tab에는 개입하지 않는다(Esc 무시 조건과 대칭).
  if (e.key !== 'Tab' || e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return
  const panel = top.containerRef.current
  if (!panel) return
  const active = document.activeElement
  // 패널 밖 다른 요소(포털 메뉴 등)에 포커스가 있으면 개입하지 않는다.
  if (active && active !== document.body && active !== panel && !panel.contains(active)) return
  const items = focusables(panel)
  if (items.length === 0) {
    e.preventDefault()
    panel.focus()
    return
  }
  const first = items[0]
  const last = items[items.length - 1]
  if (e.shiftKey) {
    if (active === panel || active === first || active === document.body || !active) {
      e.preventDefault()
      last.focus()
    }
  } else if (active === panel || active === last || active === document.body || !active) {
    e.preventDefault()
    first.focus()
  }
}

// ⑥ 스크롤 잠금 — 참조 계수. 실측: Layout 루트가 `min-h-screen`이라 `<main>`이 아니라 문서(<html>)가 스크롤한다.
let lockCount = 0
let saved: { htmlOverflow: string; bodyPaddingRight: string } | null = null

function acquireLock() {
  if (lockCount++ > 0) return
  const html = document.documentElement
  const body = document.body
  saved = { htmlOverflow: html.style.overflow, bodyPaddingRight: body.style.paddingRight }
  const barWidth = window.innerWidth - html.clientWidth
  if (barWidth > 0) {
    const current = parseFloat(getComputedStyle(body).paddingRight) || 0
    body.style.paddingRight = `${current + barWidth}px`
  }
  html.style.overflow = 'hidden'
}

function releaseLock() {
  if (lockCount === 0 || --lockCount > 0) return
  if (saved) {
    document.documentElement.style.overflow = saved.htmlOverflow
    document.body.style.paddingRight = saved.bodyPaddingRight
    saved = null
  }
}

export function useOverlay({
  open = true,
  onClose,
  containerRef,
  closeOnEsc = true,
  restoreFocus = true,
  lockScroll = true,
}: UseOverlayOptions) {
  // 최신 콜백·옵션을 ref로 — 스택 항목은 열린 동안 1개 객체를 유지한다.
  const latest = useRef({ onClose, closeOnEsc })
  latest.current = { onClose, closeOnEsc }

  // ⑤ autoFocus 가 커밋 중 포커스를 옮기기 전(렌더 시점)의 요소를 복귀 대상으로 잡아 둔다.
  const trigger = useRef<Element | null>(null)
  if (open && !trigger.current && typeof document !== 'undefined') trigger.current = document.activeElement
  // 패널 안에서 처음 포커스를 받은 요소(autoFocus 입력 등) — 개발 모드 StrictMode의 가상 재마운트에서
  // 정리 단계가 포커스를 트리거로 되돌린 뒤에도 같은 요소로 돌아가게 한다.
  const inner = useRef<HTMLElement | null>(null)

  useEffect(() => {
    if (!open) {
      trigger.current = null
      inner.current = null
      return
    }
    const entry: Entry = {
      containerRef,
      get onClose() {
        return latest.current.onClose
      },
      get closeOnEsc() {
        return latest.current.closeOnEsc
      },
    }
    // 렌더 때 잡은 트리거가 이미 사라졌으면(다른 오버레이 안의 버튼이 연 경우) 지금 포커스된 요소로 대신한다.
    const opener =
      trigger.current && document.contains(trigger.current) ? trigger.current : document.activeElement
    if (stack.length === 0) window.addEventListener('keydown', onKeyDown)
    stack.push(entry)
    if (lockScroll) acquireLock()

    // ③ 첫 포커스: 이미 패널 안 → 그대로 · [data-autofocus] → 패널 자체.
    const panel = containerRef.current
    if (panel) {
      const active = document.activeElement
      if (active instanceof HTMLElement && panel.contains(active)) {
        inner.current = active
      } else {
        const remembered = inner.current && panel.contains(inner.current) ? inner.current : null
        const target = remembered ?? panel.querySelector<HTMLElement>('[data-autofocus]') ?? panel
        target.focus({ preventScroll: true })
      }
    }

    return () => {
      const i = stack.indexOf(entry)
      if (i >= 0) stack.splice(i, 1)
      if (stack.length === 0) window.removeEventListener('keydown', onKeyDown)
      if (lockScroll) releaseLock()
      trigger.current = null
      if (restoreFocus && opener instanceof HTMLElement && document.contains(opener)) {
        opener.focus({ preventScroll: true })
      }
    }
  }, [open, containerRef, lockScroll, restoreFocus])
}
