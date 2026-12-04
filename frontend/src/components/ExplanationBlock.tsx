import type { MarkdownScale } from '../api/types'
import MarkdownView from './MarkdownView'
import ExplanationExtraPanel from './ExplanationExtraPanel'

interface ExplanationBlockProps {
  documentId: number
  explanation: string | null | undefined
  explanationExtra: string | null | undefined
  scale?: MarkdownScale
  // 추가 해설 본문에만 덧입힐 문서 폰트 클래스(선택). 원 해설은 호출부 래퍼가 종전대로 감싼다.
  fontClassName?: string
  docNo?: string
  // 기본 true — "해설" 라벨. 뒤집기 카드 뒷면은 라벨 없이(false) 종전과 같다.
  showLabel?: boolean
  // 규약 L — QuizRun만 전달(자동 다음 카운트다운 취소).
  onInteract?: () => void
}

// 설계 §5.3 [S59] · 지시서 규약 K — 공용 해설 블록(얇은 조립). 원 해설 렌더는 종전 호출과
// 동일(라벨 span + MarkdownView · 래퍼 div는 호출부 유지) — 그 아래에 추가 해설 영역만 덧붙인다.
// 진입점은 "해설이 화면에 드러난 뒤"에만 이 블록을 렌더하는 호출부 배치로 보장한다(api §4.35 ④).
export default function ExplanationBlock({
  documentId,
  explanation,
  explanationExtra,
  scale,
  fontClassName,
  docNo,
  showLabel = true,
  onInteract,
}: ExplanationBlockProps) {
  const panel = (
    <ExplanationExtraPanel
      // 문서가 바뀌면 패널 상태(잡 추적·모달·접기)를 통째로 새로 시작한다.
      key={documentId}
      documentId={documentId}
      hasExplanation={(explanation ?? '').trim() !== ''}
      initialExtra={explanationExtra}
      scale={scale}
      onInteract={onInteract}
    />
  )
  return (
    <>
      {showLabel && <span className="font-semibold">해설</span>}
      <MarkdownView content={explanation} scale={scale} docNo={docNo} />
      {fontClassName ? <div className={fontClassName}>{panel}</div> : panel}
    </>
  )
}
