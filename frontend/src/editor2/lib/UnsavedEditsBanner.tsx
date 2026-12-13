// 이탈 저장 실패 복구 안내 띠(stage-78 §2 G · 설계 §5.19) — 노트 편집·문서 편집 표면 상단 공용.
// [되살리기](주) = 호출부가 편집기에 적용 → 자동 저장 · [버리기] = 확인창(danger) 뒤 호출부가 키 삭제.
import { useState } from 'react'
import ConfirmDialog from '../../components/ConfirmDialog'
import { formatUnsavedAt } from './unsavedEdits'

interface UnsavedEditsBannerProps {
  savedAt: string
  /** 되살리기 실패 사유(변환 `unsupported` 등) — 있으면 띠 안에 1줄. 보존본은 그대로 남는다. */
  errorMessage?: string | null
  /** 크래시 복구 다이얼로그가 떠 있는 동안 — 다이얼로그가 먼저다. */
  disabled?: boolean
  onRevive: () => void
  onDiscard: () => void
}

export default function UnsavedEditsBanner({
  savedAt,
  errorMessage,
  disabled,
  onRevive,
  onDiscard,
}: UnsavedEditsBannerProps) {
  const [confirmDiscard, setConfirmDiscard] = useState(false)
  // 확인창은 띠(`role="status"` 라이브 영역) **밖**에 둔다 — `Modal`은 포털이 아니라서 안에 두면
  // 대화상자 내용까지 상태 알림으로 읽힌다.
  return (
    <>
      <div
        role="status"
        className="flex flex-col gap-2 rounded border border-warning bg-surface px-3 py-2 text-sm text-primary"
      >
        <p>지난번 화면을 떠날 때 저장하지 못한 편집이 있습니다({formatUnsavedAt(savedAt)})</p>
        {errorMessage && <p className="text-xs text-wrong">{errorMessage}</p>}
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={onRevive}
            disabled={disabled}
            className="min-h-[36px] rounded bg-accent px-3 py-1.5 text-sm font-medium text-on-accent hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            되살리기
          </button>
          <button
            type="button"
            onClick={() => setConfirmDiscard(true)}
            disabled={disabled}
            className="min-h-[36px] rounded border border-border px-3 py-1.5 text-sm text-primary hover:bg-bg disabled:cursor-not-allowed disabled:text-muted"
          >
            버리기
          </button>
        </div>
      </div>
      {confirmDiscard && (
        <ConfirmDialog
          title="저장하지 못한 편집 버리기"
          message="저장하지 못한 편집을 버릴까요? 되돌릴 수 없습니다."
          confirmLabel="버리기"
          danger
          onConfirm={() => {
            setConfirmDiscard(false)
            onDiscard()
          }}
          onClose={() => setConfirmDiscard(false)}
        />
      )}
    </>
  )
}
