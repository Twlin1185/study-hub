import { forwardRef } from 'react'
import type { InputHTMLAttributes } from 'react'

export interface InputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> {
  /** md 40 · lg 44 */
  size?: 'md' | 'lg'
  invalid?: boolean
}

const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { size = 'md', invalid = false, className = '', ...rest },
  ref,
) {
  const cls = [
    size === 'lg' ? 'ui-field-lg' : 'ui-field-md',
    'w-full rounded border bg-surface px-3 text-sm text-primary placeholder:text-muted',
    invalid ? 'border-wrong' : 'border-border-strong',
    'disabled:opacity-50 disabled:cursor-not-allowed',
    className,
  ].join(' ')
  return <input ref={ref} className={cls} aria-invalid={invalid || undefined} {...rest} />
})

export default Input
