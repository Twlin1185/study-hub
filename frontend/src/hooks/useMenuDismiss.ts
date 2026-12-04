import { useEffect, useRef } from 'react'
import type { KeyboardEvent, RefObject } from 'react'

interface Options {
  open: boolean
  onClose: () => void
  /** ⋯ 버튼 — Esc로 닫을 때 포커스를 돌려준다. */
  triggerRef: RefObject<HTMLElement | null>
}

/**
 * 팝오버 메뉴(카드 ⋯ · 트리 ⋯) 공용 키보드 동작 — 전면 오버레이(useOverlay)와 달리 스택·스크롤 잠금에 끼지 않는다.
 * 반환 `menuRef`는 `role="menu"` 요소에, `onKeyDown`은 버튼+메뉴를 감싼 요소에 붙인다.
 *  ① Esc = 닫고 ⋯로 포커스 복귀(preventDefault — useOverlay Esc가 defaultPrevented를 무시하므로 드로어는 유지)
 *  ② 열 때 첫 항목 포커스 · ③ ↑/↓ 순환 · ④ Tab = 닫고 자연 이동(가두지 않음)
 */
export function useMenuDismiss({ open, onClose, triggerRef }: Options) {
  const menuRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    menuRef.current?.querySelector<HTMLElement>('[role="menuitem"]')?.focus()
  }, [open])

  function onKeyDown(e: KeyboardEvent) {
    if (!open) return
    if (e.key === 'Escape') {
      e.preventDefault()
      onClose()
      triggerRef.current?.focus()
      return
    }
    if (e.key === 'Tab') {
      // 먼저 ⋯로 포커스를 돌려놓는다 — 메뉴가 사라지며 포커스가 body로 떨어지면 바깥 오버레이의
      // Tab 순환이 첫 항목으로 보내 버린다. preventDefault는 하지 않아 기본 Tab이 ⋯ 다음으로 간다.
      triggerRef.current?.focus()
      onClose()
      return
    }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      const items = Array.from(menuRef.current?.querySelectorAll<HTMLElement>('[role="menuitem"]') ?? [])
      if (items.length === 0) return
      e.preventDefault()
      const idx = items.indexOf(document.activeElement as HTMLElement)
      const next =
        e.key === 'ArrowDown'
          ? (idx + 1) % items.length
          : idx <= 0
            ? items.length - 1
            : idx - 1
      items[next].focus()
    }
  }

  return { menuRef, onKeyDown }
}
