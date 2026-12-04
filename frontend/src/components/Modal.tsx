import { useRef } from 'react'
import type { MouseEvent, ReactNode } from 'react'
import { useOverlay } from '../hooks/useOverlay'
import { Button } from './ui'

interface ModalProps {
  title: string
  onClose: () => void
  children: ReactNode
  footer?: ReactNode
  widthClass?: string
  // 제목 옆·닫기 버튼 앞에 두는 보조 액션(예: stage-26 9-5 "창으로 열기") — 선택적.
  headerExtra?: ReactNode
}

export default function Modal({ title, onClose, children, footer, widthClass = 'max-w-md', headerExtra }: ModalProps) {
  // Esc(10-1ⓑ — 조합 키 제외, 최상단 1개만)·포커스 이동/트랩/복귀·스크롤 잠금은 공용 훅이 맡는다.
  const panelRef = useRef<HTMLDivElement>(null)
  useOverlay({ onClose, containerRef: panelRef })

  // 10-1ⓐ — 오버레이 "클릭"으로 닫던 것을 mousedown·mouseup이 **둘 다** 오버레이 자신일 때만
  // 닫히게 바꾼다. 기존 onClick 방식은 textarea 안에서 드래그를 시작해 오버레이 위에서 손을 떼면
  // (mousedown 대상과 mouseup 대상의 최근접 공통 조상이 오버레이가 되어) 의도치 않게 닫혔다
  // (Modal 공용 수정 — 이 컴포넌트를 쓰는 모든 모달에 적용).
  const mouseDownOnOverlay = useRef(false)
  function handleOverlayMouseDown(e: MouseEvent<HTMLDivElement>) {
    mouseDownOnOverlay.current = e.target === e.currentTarget
  }
  function handleOverlayMouseUp(e: MouseEvent<HTMLDivElement>) {
    const shouldClose = mouseDownOnOverlay.current && e.target === e.currentTarget
    mouseDownOnOverlay.current = false
    if (shouldClose) onClose()
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-scrim p-4"
      onMouseDown={handleOverlayMouseDown}
      onMouseUp={handleOverlayMouseUp}
      role="presentation"
    >
      <div
        ref={panelRef}
        tabIndex={-1}
        className={`w-full ${widthClass} max-h-[85vh] overflow-y-auto rounded-lg border border-border bg-surface-overlay p-5 shadow-overlay outline-none`}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <div className="mb-4 flex items-center justify-between gap-2">
          <h2 className="min-w-0 flex-1 text-lg font-semibold text-primary">{title}</h2>
          <div className="flex shrink-0 items-center gap-2">
            {headerExtra}
            <Button
              variant="ghost"
              size="sm"
              iconOnly
              icon="close"
              onClick={onClose}
              aria-label="닫기"
            />
          </div>
        </div>
        <div className="text-primary">{children}</div>
        {footer && <div className="mt-5 flex justify-end gap-2">{footer}</div>}
      </div>
    </div>
  )
}
