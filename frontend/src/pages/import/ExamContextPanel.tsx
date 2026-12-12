import { useState } from 'react'
import { useApplyExamContext } from '../../api/import'
import type {
  ExamKind,
  ImportExamContext,
  ImportExamContextRequest,
  ImportPreviewResponse,
} from '../../api/types'
import { Button, Input, Select } from '../../components/ui'
import { errMsg } from '../../utils/errMsg'

interface ExamContextPanelProps {
  previewId: string
  context: ImportExamContext
  // 비어 있는 기출 항목 수(안내 문구용)
  emptyCount: number
  onApplied: (data: ImportPreviewResponse) => void
}

// stage-63(규약 F·L) — 미리보기 ② 시험 정보 패널. `exam_context.needs`가 비어 있지 않을 때만 부모가 렌더한다.
// 필요한 칸만 보여 주고, 날짜가 하나로 모이면 회차 칸 앞에 "2022-04-24 =" 를 붙인다(회차 표 저장 제안).
export default function ExamContextPanel({ previewId, context, emptyCount, onApplied }: ExamContextPanelProps) {
  const apply = useApplyExamContext(previewId)
  const needs = new Set(context.needs)
  const [cert, setCert] = useState(context.cert ?? '')
  const [year, setYear] = useState(context.year != null ? String(context.year) : '')
  const [round, setRound] = useState(context.round != null ? String(context.round) : '')
  const [kind, setKind] = useState<ExamKind | ''>(context.kind ?? '')
  const [error, setError] = useState<string | null>(null)

  const singleDate = context.dates.length === 1 ? context.dates[0] : null

  function buildBody(): ImportExamContextRequest | string {
    const body: ImportExamContextRequest = { remember_round: true }
    if (needs.has('cert') && cert.trim()) body.cert = cert.trim()
    if (needs.has('year') && year.trim()) {
      const y = Number(year)
      if (!Number.isInteger(y) || y < 1990 || y > 2099) return '연도는 1990~2099 사이의 숫자로 입력하세요.'
      body.year = y
    }
    if (needs.has('round') && round.trim()) {
      const r = Number(round)
      if (!Number.isInteger(r) || r < 1 || r > 99) return '회차는 1 이상의 숫자로 입력하세요.'
      body.round = r
    }
    if (needs.has('kind') && kind) body.kind = kind
    if (Object.keys(body).length === 1) return '채울 칸을 하나 이상 입력하세요.'
    return body
  }

  function handleApply() {
    const body = buildBody()
    if (typeof body === 'string') {
      setError(body)
      return
    }
    setError(null)
    apply.mutate(body, {
      onSuccess: (data) => onApplied(data),
      onError: (e) => setError(errMsg(e, '시험 정보를 적용하지 못했습니다.')),
    })
  }

  return (
    <div className="flex flex-col gap-3 rounded-lg border border-border bg-surface p-3 text-sm">
      <p className="text-primary">
        기출 {emptyCount}건의 시험 정보가 비어 있습니다 — 채우면 제목을 규칙대로 만들고 같은 시험 중복을 잡습니다.
      </p>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {needs.has('cert') && (
          <label className="flex flex-col gap-1 text-xs text-muted">
            종목
            <Input value={cert} onChange={(e) => setCert(e.target.value)} placeholder="예: 정보처리기사" maxLength={40} />
          </label>
        )}
        {needs.has('year') && (
          <label className="flex flex-col gap-1 text-xs text-muted">
            연도
            <Input
              value={year}
              onChange={(e) => setYear(e.target.value)}
              inputMode="numeric"
              placeholder="예: 2022"
              maxLength={4}
            />
          </label>
        )}
        {needs.has('round') && (
          <label className="flex flex-col gap-1 text-xs text-muted">
            {singleDate ? `${singleDate} = □회` : '회차'}
            <Input value={round} onChange={(e) => setRound(e.target.value)} inputMode="numeric" placeholder="예: 2" maxLength={2} />
          </label>
        )}
        {needs.has('kind') && (
          <label className="flex flex-col gap-1 text-xs text-muted">
            필기/실기
            <Select wrapperClassName="w-full" value={kind} onChange={(e) => setKind(e.target.value as ExamKind | '')}>
              <option value="">선택</option>
              <option value="필기">필기</option>
              <option value="실기">실기</option>
            </Select>
          </label>
        )}
      </div>
      {singleDate && needs.has('round') && (
        <p className="text-xs text-muted">회차를 입력하면 이 날짜의 회차가 기억되어 다음 반입부터 자동으로 채워집니다.</p>
      )}
      {error && <p className="text-xs text-wrong">{error}</p>}
      {context.remembered && !error && <p className="text-xs text-muted">회차 표에 저장했습니다.</p>}
      <div className="flex justify-end">
        <Button size="sm" onClick={handleApply} loading={apply.isPending}>
          적용
        </Button>
      </div>
    </div>
  )
}
