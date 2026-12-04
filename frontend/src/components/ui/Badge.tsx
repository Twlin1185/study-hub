import { forwardRef } from 'react'
import type { HTMLAttributes } from 'react'

export type BadgeTone = 'neutral' | 'accent' | 'correct' | 'wrong' | 'warning'

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  tone?: BadgeTone
}

const Badge = forwardRef<HTMLSpanElement, BadgeProps>(function Badge(
  { tone = 'neutral', className = '', ...rest },
  ref,
) {
  const cls = `ui-badge-${tone} inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${className}`
  return <span ref={ref} className={cls} {...rest} />
})

export default Badge
