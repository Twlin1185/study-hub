import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Button } from './ui'

// S64(FB-50) — 탐색 화면 한정 알림 띠(표시 전용 · 상태·뮤테이션은 Explore.tsx). 전역 토스트 아님.
export interface ExploreDeleteNoticeState {
  kind: 'deleted' | 'restored' | 'delete-error' | 'restore-error'
  docId: number
  title: string
  message?: string
}

interface Props {
  notice: ExploreDeleteNoticeState | null
  restoring: boolean
  onUndo: () => void
  onClose: () => void
}

const AUTO_CLOSE_MS: Record<ExploreDeleteNoticeState['kind'], number | null> = {
  deleted: 10000,
  restored: 4000,
  'delete-error': null,
  'restore-error': null,
}

export default function ExploreDeleteNotice({ notice, restoring, onUndo, onClose }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [paused, setPaused] = useState(false)
  const onCloseRef = useRef(onClose)
  useEffect(() => {
    onCloseRef.current = onClose
  })

  // 자동 소멸 — notice 교체·일시정지 해제 시 처음부터 다시 센다. 정리 함수가 언마운트·교체 시 타이머를 지운다.
  useEffect(() => {
    if (!notice || paused) return
    const ms = AUTO_CLOSE_MS[notice.kind]
    if (ms == null) return
    const t = window.setTimeout(() => onCloseRef.current(), ms)
    return () => window.clearTimeout(t)
  }, [notice, paused])

  // notice가 바뀌면 정지 상태 초기화(띠가 교체되어도 이전 호버 상태가 남지 않게).
  useEffect(() => {
    setPaused(false)
  }, [notice])

  // "삭제됨"으로 바뀔 때 컨테이너로 포커스 이동(카드가 사라져 포커스가 body로 떨어지는 것 대응).
  useEffect(() => {
    if (notice?.kind === 'deleted') containerRef.current?.focus()
  }, [notice])

  if (!notice) return null

  const isAlert = notice.kind === 'delete-error' || notice.kind === 'restore-error'
  const titleEl = (
    <span className="block truncate font-medium" title={notice.title}>
      '{notice.title}'
    </span>
  )

  let body
  switch (notice.kind) {
    case 'deleted':
      body = (
        <>
          {titleEl}
          <span className="block">문서를 삭제했습니다.</span>
          <span className="block text-xs text-muted">휴지통에서도 복원할 수 있습니다.</span>
        </>
      )
      break
    case 'restored':
      body = (
        <>
          {titleEl}
          <span className="block">문서를 되돌렸습니다.</span>
        </>
      )
      break
    case 'delete-error':
      body = (
        <>
          {titleEl}
          <span className="block">문서를 삭제하지 못했습니다.</span>
          <span className="block text-wrong">{notice.message || '삭제에 실패했습니다.'}</span>
        </>
      )
      break
    case 'restore-error':
      body = (
        <>
          {titleEl}
          <span className="block text-wrong">되돌리지 못했습니다.</span>
          <span className="block text-wrong">{notice.message || '복원에 실패했습니다.'}</span>
          <span className="block text-xs text-muted">휴지통에서 복원해 주세요.</span>
        </>
      )
      break
  }

  return (
    <div
      ref={containerRef}
      tabIndex={-1}
      role={isAlert ? 'alert' : 'status'}
      aria-live={isAlert ? undefined : 'polite'}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      // 컨테이너 자체의 포커스("삭제됨" 때 옮겨 온 것)는 정지 사유가 아니다 — 안쪽 버튼에 닿았을 때만 멈춘다.
      // (컨테이너 포커스까지 멈추면 삭제 직후 늘 정지 상태가 되어 10초 소멸이 돌지 않는다)
      onFocus={(e) => {
        if (e.target !== e.currentTarget) setPaused(true)
      }}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setPaused(false)
      }}
      className="fixed bottom-[calc(57px+env(safe-area-inset-bottom)+0.5rem)] left-3 right-3 z-30 flex items-start gap-2 rounded-lg border border-border bg-surface-overlay p-3 text-sm text-primary shadow-overlay outline-none md:bottom-6 md:left-auto md:right-6 md:w-96 print:hidden"
    >
      <div className="min-w-0 flex-1">{body}</div>
      <div className="flex shrink-0 items-center gap-1">
        {notice.kind === 'deleted' && (
          <Button variant="secondary" size="sm" disabled={restoring} onClick={onUndo}>
            {restoring ? '되돌리는 중…' : '되돌리기'}
          </Button>
        )}
        {notice.kind === 'restore-error' && (
          <Button as={Link} to="/trash?tab=documents" variant="secondary" size="sm">
            휴지통 열기
          </Button>
        )}
        <Button variant="ghost" size="sm" iconOnly icon="close" aria-label="알림 닫기" onClick={onClose} />
      </div>
    </div>
  )
}
