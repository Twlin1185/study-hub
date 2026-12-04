import { Link } from 'react-router-dom'
import { Icon } from '../ui'

// 홈 위젯: 북마크 모아보기 진입 (설계 §5.1).
// 링크 전체가 카드 — Card 부품은 Link를 받지 않으므로 같은 표면 클래스(Card interactive)를 그대로 쓴다.
export default function BookmarksWidget() {
  return (
    <section>
      <Link
        to="/explore?bookmarked=1"
        className="flex items-center justify-between rounded-lg border border-border bg-surface p-3 text-sm text-primary shadow-card transition-colors hover:border-border-strong hover:bg-bg"
      >
        <span className="inline-flex items-center gap-1.5">
          <Icon name="star-filled" size={16} />
          북마크 모아보기
        </span>
        <Icon name="chevron-right" size={16} className="text-muted" />
      </Link>
    </section>
  )
}
