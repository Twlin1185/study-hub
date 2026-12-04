import { forwardRef } from 'react'
import type { HTMLAttributes } from 'react'

export interface SkeletonProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'text' | 'block' | 'card'
  /** text 변형의 줄 수(기본 3) */
  lines?: number
  /** block 변형의 높이(CSS 길이 · 기본 '4rem') */
  height?: string
}

const BAR = 'ui-skeleton animate-pulse bg-border'

const Skeleton = forwardRef<HTMLDivElement, SkeletonProps>(function Skeleton(
  { variant = 'text', lines = 3, height = '4rem', className = '', ...rest },
  ref,
) {
  let body
  if (variant === 'text') {
    body = Array.from({ length: Math.max(1, lines) }, (_, i) => (
      <div
        key={i}
        className={`${BAR} h-3 rounded-sm`}
        style={{ width: i === lines - 1 && lines > 1 ? '60%' : '100%' }}
      />
    ))
  } else if (variant === 'block') {
    body = <div className={`${BAR} rounded`} style={{ height }} />
  } else {
    body = (
      <div className="rounded-lg border border-border bg-surface p-4">
        <div className={`${BAR} mb-3 h-4 w-1/3 rounded-sm`} />
        <div className={`${BAR} mb-2 h-3 w-full rounded-sm`} />
        <div className={`${BAR} h-3 w-2/3 rounded-sm`} />
      </div>
    )
  }
  return (
    <div
      ref={ref}
      aria-busy="true"
      className={`flex flex-col gap-2 ${className}`}
      {...rest}
    >
      <span className="ui-sr-only">불러오는 중</span>
      {body}
    </div>
  )
})

export default Skeleton
