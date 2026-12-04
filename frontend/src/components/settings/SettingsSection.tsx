import type { ReactNode } from 'react'

interface SettingsSectionProps {
  id: string
  title: string
  /** 지금 고른 그룹인가 — 아니면 본문을 숨긴다(마운트는 유지 → 입력 초안 보존). */
  active: boolean
  /** 모바일 아코디언에서 접힘(전부 접기) 상태 — PC는 무시한다. */
  collapsed: boolean
  /** 모바일 머리 누름 */
  onHeaderClick: () => void
  children: ReactNode
}

// 설정 화면 6그룹(stage-8 plan §4, F38) — stage-62 §2 G: 한 번에 한 그룹. PC(≥768px)는 고른 그룹의
// 섹션만 보이고(머리는 제목만), 모바일은 머리 6개 중 하나만 열린다. 숨긴 그룹도 마운트는 유지한다
// (조회 재요청 0 · 저장 안 한 초안 보존).
export default function SettingsSection({
  id,
  title,
  active,
  collapsed,
  onHeaderClick,
  children,
}: SettingsSectionProps) {
  const open = active && !collapsed
  const bodyCls = !active ? 'hidden' : collapsed ? 'hidden md:flex' : 'flex'

  return (
    <section id={id} className={`scroll-mt-16 ${active ? '' : 'md:hidden'}`}>
      <button
        type="button"
        onClick={onHeaderClick}
        aria-expanded={open}
        aria-controls={`${id}-body`}
        className="mb-2 min-h-11 md:min-h-0 flex w-full items-center justify-between gap-2 border-b border-border pb-2 text-left md:pointer-events-none md:cursor-default"
      >
        <h2 className="text-base font-semibold text-primary">{title}</h2>
        <span className="text-muted md:hidden" aria-hidden>
          {open ? '▲' : '▼'}
        </span>
      </button>
      <div id={`${id}-body`} className={`${bodyCls} flex-col gap-4`}>
        {children}
      </div>
    </section>
  )
}
