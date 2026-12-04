import { forwardRef } from 'react'
import type { SVGAttributes } from 'react'
import { ICONS } from './icons'
import type { IconName } from './icons'

export interface IconProps extends Omit<SVGAttributes<SVGSVGElement>, 'children'> {
  name: IconName
  /** 16 / 20(기본) / 24 */
  size?: number
  /** 지정하면 role="img" + aria-label, 없으면 aria-hidden */
  label?: string
}

const Icon = forwardRef<SVGSVGElement, IconProps>(function Icon(
  { name, size = 20, label, ...rest },
  ref,
) {
  const a11y = label
    ? ({ role: 'img', 'aria-label': label } as const)
    : ({ 'aria-hidden': true } as const)
  return (
    <svg
      ref={ref}
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      focusable="false"
      {...a11y}
      {...rest}
      dangerouslySetInnerHTML={{ __html: ICONS[name] }}
    />
  )
})

export default Icon
