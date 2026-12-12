import { memo } from 'react'
import { dismissToast, holdToast, releaseToast, useToastStore } from '../stores/toast'
import type { ToastItem } from '../stores/toast'
import { Button, Icon } from './ui'

// 전역 토스트 표시(stage-78 §2 A·B) — `main.tsx`에서 <App/> 바깥에 1회 마운트(루트 경계 밖 — 화면이
// 무너져도 산다). 하단 중앙 · 모바일은 하단 탭 막대(57px) 위 · z-[60](모달 가림막 z-50 위).
// 자동 소멸 타이머는 저장소가 쥔다 — 여기서는 포인터·포커스 정지/재개만 알린다(상태·재렌더 0:
// 누르는 도중 재렌더가 일어나 닫기 버튼 아이콘 노드가 교체되면 click이 발화하지 않는다 — ExploreDeleteNotice 실측).
// 포커스를 빼앗지 않고(Esc 닫기도 없음 — Esc는 모달 스택 몫) 실패는 role="alert", 성공은 role="status".

const ToastRow = memo(function ToastRow({ toast }: { toast: ToastItem }) {
  const isError = toast.kind === 'error'
  return (
    <div
      role={isError ? 'alert' : 'status'}
      className="pointer-events-auto flex items-start gap-2 rounded-lg border border-border bg-surface-overlay p-3 text-sm text-primary shadow-overlay"
      onMouseEnter={() => holdToast(toast.id)}
      onMouseLeave={(e) => {
        // 포커스가 안쪽 버튼에 남아 있으면 계속 정지.
        if (!e.currentTarget.contains(document.activeElement)) releaseToast(toast.id)
      }}
      onFocus={() => holdToast(toast.id)}
      onBlur={(e) => {
        if (e.relatedTarget instanceof Node && e.currentTarget.contains(e.relatedTarget)) return
        if (!e.currentTarget.matches(':hover')) releaseToast(toast.id)
      }}
    >
      <span className={`mt-0.5 shrink-0 ${isError ? 'text-wrong' : 'text-correct'}`}>
        <Icon name={isError ? 'alert' : 'check'} size={18} />
      </span>
      <div className="min-w-0 flex-1">
        <p className="break-words font-medium">{toast.message}</p>
        {toast.detail && <p className="mt-0.5 break-words text-xs text-muted">{toast.detail}</p>}
      </div>
      <Button
        iconOnly
        icon="close"
        variant="ghost"
        size="sm"
        aria-label="알림 닫기"
        className="-my-1 -mr-1 shrink-0"
        onClick={() => dismissToast(toast.id)}
      />
    </div>
  )
})

export default function ToastViewport() {
  const toasts = useToastStore((s) => s.toasts)
  if (toasts.length === 0) return null
  return (
    <div className="pointer-events-none fixed bottom-[calc(57px+env(safe-area-inset-bottom)+0.5rem)] left-1/2 z-[60] flex w-[min(calc(100%-1.5rem),28rem)] -translate-x-1/2 flex-col gap-2 md:bottom-6 print:hidden">
      {toasts.map((t) => (
        <ToastRow key={t.id} toast={t} />
      ))}
    </div>
  )
}
