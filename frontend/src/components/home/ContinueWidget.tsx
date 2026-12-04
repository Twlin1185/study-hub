import { Link } from 'react-router-dom'
import { useDashboard } from '../../api/dashboard'
import ProgressBar from '../ProgressBar'
import { Button, Card } from '../ui'

// 홈 위젯: 이어하기 (설계 §5.1). 데이터 0건이면 표시하지 않는다(기존 관례).
export default function ContinueWidget() {
  const { data } = useDashboard()
  if (!data || data.continue.length === 0) return null

  return (
    <section>
      <h2 className="mb-2 text-sm font-semibold text-primary">이어하기</h2>
      <div className="flex flex-col gap-2">
        {data.continue.slice(0, 3).map((card) => (
          <Card key={card.category_id} padding="sm">
            <p className="mb-1 truncate text-sm text-primary" title={card.path}>
              {card.path}
            </p>
            <div className="mb-2">
              <ProgressBar
                value={card.total > 0 ? card.done / card.total : 0}
                label={`${card.done}/${card.total}`}
              />
            </div>
            <Button as={Link} to={`/study/${card.category_id}`} variant="primary" size="sm">
              이어하기
            </Button>
          </Card>
        ))}
      </div>
    </section>
  )
}
