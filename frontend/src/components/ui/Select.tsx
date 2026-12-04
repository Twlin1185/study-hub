import { forwardRef } from 'react'
import type { SelectHTMLAttributes } from 'react'
import Icon from './Icon'

export interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, 'size'> {
  /** md 40 · lg 44 */
  size?: 'md' | 'lg'
  invalid?: boolean
  /** 바깥 래퍼에 붙는 클래스(폭 지정 등) */
  wrapperClassName?: string
}

const Select = forwardRef<HTMLSelectElement, SelectProps>(function Select(
  { size = 'md', invalid = false, className = '', wrapperClassName = '', children, ...rest },
  ref,
) {
  const cls = [
    size === 'lg' ? 'ui-field-lg' : 'ui-field-md',
    'w-full appearance-none rounded border bg-surface pl-3 pr-9 text-sm text-primary',
    invalid ? 'border-wrong' : 'border-border-strong',
    'disabled:opacity-50 disabled:cursor-not-allowed',
    className,
  ].join(' ')
  return (
    <span className={`relative inline-block ${wrapperClassName}`}>
      <select ref={ref} className={cls} aria-invalid={invalid || undefined} {...rest}>
        {children}
      </select>
      <Icon
        name="chevron-down"
        size={16}
        className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-muted"
      />
    </span>
  )
})

export default Select
