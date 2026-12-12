// 답안 제출 실패 1줄(stage-78 §2 F) — 보기 목록 바로 아래, 손이 있는 자리에 표시한다(토스트 아님).
// 서버 응답이 **없을 때만** 그린다 — 정답·해설을 클라이언트가 만들지 않는다(불변 규칙 1).
// 답안은 기록되지 않은 상태 그대로라(성공 콜백에서만 기록) 같은 보기를 다시 누르면 재제출이다.
export default function SubmitErrorNotice({ message }: { message: string }) {
  return (
    <div role="alert" className="mt-2 text-sm text-wrong">
      <p>답안을 제출하지 못했습니다 — {message}</p>
      <p className="mt-0.5 text-xs text-muted">같은 보기를 다시 누르면 다시 제출합니다</p>
    </div>
  )
}
