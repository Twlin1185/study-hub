import { forwardRef } from 'react'
import type { ButtonHTMLAttributes, ReactNode, Ref } from 'react'
import { Link } from 'react-router-dom'
import type { LinkProps } from 'react-router-dom'
import Icon from './Icon'
import type { IconName } from './icons'

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'cta'
export type ButtonSize = 'sm' | 'md' | 'lg'

interface CommonProps {
  variant?: ButtonVariant
  size?: ButtonSize
  iconLeft?: IconName
  iconRight?: IconName
  loading?: boolean
  fullWidth?: boolean
}

/** 글자 있는 버튼 */
interface TextMode {
  iconOnly?: false
  children?: ReactNode
}
/** 아이콘 전용 — aria-label 필수(타입으로 강제) */
interface IconOnlyMode {
  iconOnly: true
  icon: IconName
  'aria-label': string
  children?: never
}

type Mode = TextMode | IconOnlyMode

export type ButtonAsButtonProps = CommonProps &
  Mode &
  Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'children' | 'aria-label'> & {
    as?: 'button'
    'aria-label'?: string
  }

export type ButtonAsLinkProps = CommonProps &
  Mode &
  Omit<LinkProps, 'children' | 'aria-label'> & {
    as: typeof Link
    disabled?: boolean
    'aria-label'?: string
  }

export type ButtonProps = ButtonAsButtonProps | ButtonAsLinkProps

const VARIANT: Record<ButtonVariant, string> = {
  primary: 'bg-accent text-on-accent hover:bg-accent-hover border border-transparent',
  secondary: 'bg-surface border border-border-strong text-primary hover:bg-bg',
  ghost: 'bg-transparent border border-transparent text-muted hover:bg-bg hover:text-primary',
  danger: 'bg-wrong text-surface border border-transparent hover:opacity-90',
  cta: 'bg-cta text-on-cta border border-cta-border hover:opacity-90',
}

const SIZE: Record<ButtonSize, string> = {
  sm: 'ui-btn-sm px-3 text-sm gap-1.5',
  md: 'ui-btn-md px-4 text-sm gap-2',
  lg: 'ui-btn-lg px-5 text-base gap-2',
}

const ICON_ONLY_SIZE: Record<ButtonSize, string> = {
  sm: 'ui-btn-sm px-0 w-8 text-sm',
  md: 'ui-btn-md px-0 w-10 text-sm',
  lg: 'ui-btn-lg px-0 w-11 text-base',
}

const ICON_PX: Record<ButtonSize, number> = { sm: 16, md: 20, lg: 20 }

const Button = forwardRef<HTMLElement, ButtonProps>(function Button(props, ref) {
  const {
    variant = 'primary',
    size = 'md',
    iconLeft,
    iconRight,
    loading = false,
    fullWidth = false,
    className = '',
    ...restAll
  } = props
  // 분기 전용 키를 DOM에 흘리지 않도록 분리
  const { iconOnly, icon, children, as, disabled, ...rest } = restAll as typeof restAll & {
    iconOnly?: boolean
    icon?: IconName
    children?: ReactNode
    as?: unknown
    disabled?: boolean
  }

  const isDisabled = !!disabled || loading
  const cls = [
    'ui-btn inline-flex items-center justify-center rounded font-medium whitespace-nowrap select-none transition-colors',
    // 비활성(disabled·loading)일 때는 hover 표현을 뺀다 — 링크형(as={Link})에도 같게 적용.
    isDisabled
      ? VARIANT[variant]
          .split(' ')
          .filter((c) => !c.startsWith('hover:'))
          .join(' ')
      : VARIANT[variant],
    iconOnly ? ICON_ONLY_SIZE[size] : SIZE[size],
    fullWidth ? 'w-full' : '',
    isDisabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  const px = ICON_PX[size]
  const content = (
    <>
      {loading ? (
        <span className="ui-spinner" aria-hidden="true" />
      ) : iconOnly && icon ? (
        <Icon name={icon} size={px} />
      ) : iconLeft ? (
        <Icon name={iconLeft} size={px} />
      ) : null}
      {!iconOnly && children}
      {!loading && !iconOnly && iconRight ? <Icon name={iconRight} size={px} /> : null}
    </>
  )

  if (as === Link) {
    const linkProps = rest as Omit<LinkProps, 'children'>
    return (
      <Link
        ref={ref as Ref<HTMLAnchorElement>}
        {...linkProps}
        className={cls}
        aria-disabled={isDisabled || undefined}
        aria-busy={loading || undefined}
        tabIndex={isDisabled ? -1 : linkProps.tabIndex}
        onClick={(e) => {
          if (isDisabled) {
            e.preventDefault()
            return
          }
          linkProps.onClick?.(e)
        }}
      >
        {content}
      </Link>
    )
  }

  const btnProps = rest as ButtonHTMLAttributes<HTMLButtonElement>
  return (
    <button
      ref={ref as Ref<HTMLButtonElement>}
      type="button"
      {...btnProps}
      className={cls}
      disabled={isDisabled}
      aria-busy={loading || undefined}
    >
      {content}
    </button>
  )
})

export default Button
