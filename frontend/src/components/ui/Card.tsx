import { forwardRef } from 'react'
import type { HTMLAttributes } from 'react'

export interface CardProps extends HTMLAttributes<HTMLElement> {
  as?: 'section' | 'article' | 'div'
  /** none / sm(12) / md(16 · 기본) */
  padding?: 'none' | 'sm' | 'md'
  /** hover 시 border-border-strong */
  interactive?: boolean
}

const PAD = { none: '', sm: 'p-3', md: 'p-4' } as const

const Card = forwardRef<HTMLElement, CardProps>(function Card(
  { as: Tag = 'div', padding = 'md', interactive = false, className = '', ...rest },
  ref,
) {
  const cls = [
    'bg-surface border border-border rounded-lg shadow-card',
    PAD[padding],
    interactive ? 'hover:border-border-strong transition-colors' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ')
  const Component = Tag as 'div'
  return <Component ref={ref as React.Ref<HTMLDivElement>} className={cls} {...rest} />
})

export default Card
