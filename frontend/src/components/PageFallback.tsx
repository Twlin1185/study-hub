import { useEffect, useState } from 'react'
import { PageContainer, Skeleton } from './ui'

// Suspense fallback(stage-78 §2 E — V3-12 재사용 계약: 인자 `label?`만, 데이터·라우터 의존 0).
// 200ms 뒤에 보인다 — 빠른 로드에서 깜빡임을 만들지 않는다.
export const PAGE_FALLBACK_DELAY_MS = 200

export default function PageFallback({ label = '화면을 불러오는 중…' }: { label?: string }) {
  const [visible, setVisible] = useState(false)
  useEffect(() => {
    const t = window.setTimeout(() => setVisible(true), PAGE_FALLBACK_DELAY_MS)
    return () => window.clearTimeout(t)
  }, [])
  if (!visible) return null
  return (
    <PageContainer role="status" aria-label={label}>
      <Skeleton variant="text" lines={3} />
    </PageContainer>
  )
}
