import { forwardRef } from 'react'
import type { HTMLAttributes } from 'react'

export interface PageContainerProps extends HTMLAttributes<HTMLDivElement> {
  /** narrow = max-w-xl · default = max-w-3xl · wide = max-w-5xl */
  width?: 'narrow' | 'default' | 'wide'
}

const WIDTH = { narrow: 'max-w-xl', default: 'max-w-3xl', wide: 'max-w-5xl' } as const

const PageContainer = forwardRef<HTMLDivElement, PageContainerProps>(function PageContainer(
  { width = 'default', className = '', ...rest },
  ref,
) {
  return <div ref={ref} className={`mx-auto w-full p-4 md:p-6 ${WIDTH[width]} ${className}`} {...rest} />
})

export default PageContainer
