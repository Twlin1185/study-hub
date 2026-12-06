import { forwardRef } from 'react'
import type { SVGAttributes } from 'react'
import { ICONS } from './icons'
import type { IconName } from './icons'

// S65(FB-51) — 아이콘 이름별 `{ __html }` 객체를 모듈에서 **한 번만** 만든다(참조 고정).
// 렌더마다 새 객체를 넘기면 React가 매번 innerHTML을 다시 주입해 svg 안쪽 노드가 교체되고,
// 아이콘 버튼을 누르는 도중(mousedown~mouseup) 재렌더가 끼면 두 이벤트의 대상이 갈려 click이 발화하지 않는다.
const ICON_HTML = Object.fromEntries(
  (Object.keys(ICONS) as IconName[]).map((name) => [name, { __html: ICONS[name] }]),
) as Record<IconName, { __html: string }>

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
      dangerouslySetInnerHTML={ICON_HTML[name]}
    />
  )
})

export default Icon
