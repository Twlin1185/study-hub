import { Link } from 'react-router-dom'
import { useDashboard } from '../../api/dashboard'
import { Button, Card } from '../ui'

// 홈 위젯: 오늘의 복습 (설계 §5.1). 복습 대상 0건이면 표시하지 않는다.
export default function TodayReviewWidget() {
  const { data } = useDashboard()
  if (!data || data.today_review <= 0) return null

  return (
    <section>
      <Card padding="sm" className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm text-primary">오늘의 복습 {data.today_review}개</span>
        <div className="flex gap-2">
          <Button as={Link} to="/flashcards" variant="secondary" size="sm">
            플래시카드
          </Button>
          <Button as={Link} to="/review" variant="primary" size="sm">
            복습 시작
          </Button>
        </div>
      </Card>
    </section>
  )
}
