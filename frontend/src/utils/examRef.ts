// stage-63(api §4.36 ①) — documents.exam_ref `종목|연도-회차|필기·실기|번호` 를 사람 말로 푼다.
// 예: "품질경영기사|2022-2|필기|88" → "품질경영기사 2022-2회 필기 88번". 형식이 어긋나면 null(원문 숨김).
export function formatExamRef(ref: string | null | undefined): string | null {
  if (!ref) return null
  const parts = ref.split('|')
  if (parts.length !== 4) return null
  const [cert, yearRound, kind, number] = parts
  if (!cert || !yearRound || !kind || !number) return null
  return `${cert} ${yearRound}회 ${kind} ${number}번`
}
