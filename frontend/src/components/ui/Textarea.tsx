import { forwardRef } from 'react'
import type { TextareaHTMLAttributes } from 'react'

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  invalid?: boolean
}

const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(function Textarea(
  { invalid = false, className = '', ...rest },
  ref,
) {
  const cls = [
    'w-full rounded border bg-surface px-3 py-2 text-sm text-primary placeholder:text-muted',
    invalid ? 'border-wrong' : 'border-border-strong',
    'disabled:opacity-50 disabled:cursor-not-allowed',
    className,
  ].join(' ')
  return <textarea ref={ref} className={cls} aria-invalid={invalid || undefined} {...rest} />
})

export default Textarea
