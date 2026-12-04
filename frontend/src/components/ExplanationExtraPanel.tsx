import { useEffect, useState } from 'react'
import type { KeyboardEvent, ReactNode, SyntheticEvent } from 'react'
import { createPortal } from 'react-dom'
import { useQueryClient } from '@tanstack/react-query'
import { ApiError } from '../api/client'
import { jobUnavailable } from '../api/convert'
import { documentKeys } from '../api/documents'
import {
  useDeleteExplanationExtra,
  useExplanationExtraCache,
  refreshExplanationExtraFromDocument,
  useExplanationExtraJob,
  useStartExplanationExtra,
  writeExplanationExtraCache,
} from '../api/explanationExtra'
import { useLlmStatus } from '../api/llm'
import { useJobRecovery } from '../hooks/useJobRecovery'
import type { LlmEngine, LlmEngineStatus, MarkdownScale } from '../api/types'
import Modal from './Modal'
import ConfirmDialog from './ConfirmDialog'
import MarkdownView from './MarkdownView'
import LlmJobProgress from './LlmJobProgress'
import LlmErrorInfoView from './LlmErrorInfo'
import EngineSelectCollapsible from './EngineSelectCollapsible'

function errMsg(e: unknown, fallback: string) {
  return e instanceof ApiError ? e.message : fallback
}

// ExplainJobPanel 전례(§4.20 결정 ④ · F35) — 과금형 1줄 표기용.
const BILLING_LABEL: Record<string, string> = {
  subscription: '구독형(정액)',
  metered: '종량 과금',
}

// 이 탭(세션) 안에서 문서별로 진행 중인 추가 해설 잡 — 메모리 전용(localStorage 키 신설 0 · 규약 K).
// 패널이 언마운트돼도(다음 문제로 이동) 같은 세션에서 그 문서로 돌아오면 폴링을 이어받아 완료 값을
// 캐시에 기록한다(useJobRecovery는 running·queued만 재발견하므로 이동 중 완료된 잡을 못 본다).
const sessionJobs = new Map<number, string>()

// 패널 안의 포인터 제스처를 조상(FlipCard 뒤집기·스와이프 판정)으로 전파하지 않는다(규약 L).
// 포털로 띄운 모달도 React 트리상 조상으로 버블링되므로 같은 차단을 건다.
// 키 이벤트는 Space·Enter만 막는다(검토 반영) — 패널 버튼에 포커스가 있을 때 그 키는 버튼 활성화
// 몫이고, window의 페이지 단축키(뒤집기·다음)로 새지 않게 한다(React의 stopPropagation은 네이티브
// 전파도 끊어 window 리스너에 닿지 않는다). Esc 등 다른 키는 그대로 — Modal의 Esc 닫기 유지.
function stop(e: SyntheticEvent) {
  e.stopPropagation()
}
function stopActivationKeys(e: KeyboardEvent<HTMLDivElement>) {
  if (e.key === ' ' || e.key === 'Enter' || e.code === 'Space') e.stopPropagation()
}
const gestureGuard = {
  onPointerDown: stop,
  onPointerUp: stop,
  onPointerMove: stop,
  onPointerCancel: stop,
  onKeyDown: stopActivationKeys,
}

// 모달은 body로 포털한다 — FlipCard 뒷면처럼 transform이 걸린 조상 안에서는 position:fixed가
// 뷰포트가 아니라 그 조상 기준이 되어 모달이 카드 안에 갇히기 때문.
function Portal({ children }: { children: ReactNode }) {
  return createPortal(<div {...gestureGuard}>{children}</div>, document.body)
}

interface ExplanationExtraPanelProps {
  documentId: number
  // 원 해설이 비어 있지 않은가(규약 F) — false면 [추가 해설]·[다시 생성] 진입점 0([삭제]만).
  hasExplanation: boolean
  // 응답에 실려 온 값(DocumentDetail·attempts 결과 등). 표시값 캐시가 있으면 그쪽이 우선.
  initialExtra: string | null | undefined
  scale?: MarkdownScale
  // 사용자가 패널과 상호작용(버튼)할 때 1회 통지 — QuizRun이 자동 다음 카운트다운을 끈다(규약 L).
  onInteract?: () => void
}

// 설계 §5.3 [S59] · 지시서 규약 C·J·K — 추가 해설 영역(표시·생성·진행·오류·다시 생성·삭제).
// 진입점 배치(해설이 드러난 뒤에만)는 호출부 책임이다(api §4.35 ④).
export default function ExplanationExtraPanel({
  documentId,
  hasExplanation,
  initialExtra,
  scale,
  onInteract,
}: ExplanationExtraPanelProps) {
  const qc = useQueryClient()
  const cacheQuery = useExplanationExtraCache(documentId)
  const cached = cacheQuery.data
  const shown = cached !== undefined ? cached : (initialExtra ?? null)
  const hasExtra = shown != null && shown.trim() !== ''

  const [jobId, setJobIdState] = useState<string | null>(() => sessionJobs.get(documentId) ?? null)
  // 이 마운트에서 한 번이라도 잡을 추적했으면 복원 훅을 끈다 — 방금 끝난 잡을 잡 목록 캐시(폴링
  // 지연)에서 "진행 중"으로 재발견해 복원 표기가 깜박이는 것을 막는다.
  const [tracked, setTracked] = useState(() => sessionJobs.has(documentId))
  const [recoveredNotice, setRecoveredNotice] = useState(false)
  const [confirmMode, setConfirmMode] = useState<null | 'create' | 'regenerate'>(null)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [expanded, setExpanded] = useState(true)

  const startMutation = useStartExplanationExtra()
  const deleteMutation = useDeleteExplanationExtra()

  function setJob(id: string | null) {
    if (id) {
      sessionJobs.set(documentId, id)
      setTracked(true)
    } else {
      sessionJobs.delete(documentId)
    }
    setJobIdState(id)
  }

  useJobRecovery({
    kind: 'explain_extra',
    enabled: jobId == null && !tracked,
    matchRef: (ref) => ref.document_id === documentId,
    resetKey: documentId,
    onRecovered: (job) => {
      setJob(job.job_id)
      setRecoveredNotice(true)
    },
  })

  const jobQuery = useExplanationExtraJob(jobId != null ? documentId : null, jobId)
  const job = jobId != null ? jobQuery.data : undefined
  const unavailable = jobId != null ? jobUnavailable(jobQuery) : null

  // 완료 = 서버가 이미 저장함(규약 B) → 표시값 캐시에 기록 + 문서 상세 무효화 후 추적 해제.
  // 취소·오류 = 세션 추적만 해제하고 상태 표기는 남긴다(버튼은 함께 복귀).
  useEffect(() => {
    if (jobId == null || !job) return
    if (job.status === 'done') {
      if (typeof job.explanation_extra === 'string') {
        writeExplanationExtraCache(qc, documentId, job.explanation_extra)
      }
      qc.invalidateQueries({ queryKey: documentKeys.detail(documentId) })
      setJob(null)
      setRecoveredNotice(false)
    } else if (job.status === 'cancelled' || job.status === 'error') {
      sessionJobs.delete(documentId)
      if (job.status === 'error') {
        // 검토 반영 — 저장 시점 재검사(다른 경로가 먼저 저장) 등으로 실패했어도 서버에 값이 있으면
        // 표시로 전환한다. 화면에 추가 해설이 없던 경우만 오류 표기를 걷는다([다시 생성] 실패는 오류 유지).
        const hadExtra = hasExtra
        const failedJobId = jobId
        void refreshExplanationExtraFromDocument(qc, documentId).then((value) => {
          if (value != null && !hadExtra) {
            setJobIdState((cur) => (cur === failedJobId ? null : cur))
          }
        })
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobId, job?.status])

  // 404(만료·서버 재시작) = 추적 초기화(규약 K) + 서버 값 재확인(완료 후 만료됐을 수 있음 — 검토 반영).
  useEffect(() => {
    if (unavailable === 'lost') {
      setJob(null)
      setRecoveredNotice(false)
      void refreshExplanationExtraFromDocument(qc, documentId)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [unavailable])

  // 해설도 추가 해설도 없고 추적 중인 잡도 없으면 렌더 0(규약 K).
  if (!hasExplanation && !hasExtra && jobId == null) return null

  function openConfirm(mode: 'create' | 'regenerate') {
    onInteract?.()
    startMutation.reset()
    setConfirmMode(mode)
  }

  function submitStart(engine: LlmEngine, model: string | null) {
    const overwrite = confirmMode === 'regenerate'
    startMutation.mutate(
      { documentId, engine, model: model ?? undefined, overwrite },
      {
        onSuccess: (data) => {
          setJob(data.job_id)
          setRecoveredNotice(false)
          setConfirmMode(null)
        },
        onError: (e) => {
          // 409 job_active — 같은 문서의 진행 중 잡을 이어받는다(§4.35 ⑤).
          if (e instanceof ApiError && e.status === 409) {
            const detail = e.detail as { reason?: unknown; job_id?: unknown } | null
            if (detail && detail.reason === 'job_active' && typeof detail.job_id === 'string') {
              setJob(detail.job_id)
              setRecoveredNotice(true)
              setConfirmMode(null)
            } else if (detail && detail.reason === 'extra_exists') {
              // 검토 반영 — 다른 탭·경로에서 이미 생성됨: 서버 값을 가져와 표시([다시 생성]으로 전환)
              // 하고 모달을 닫는다. 값을 못 가져오면 모달의 오류 문구를 그대로 둔다.
              void refreshExplanationExtraFromDocument(qc, documentId).then((value) => {
                if (value != null) setConfirmMode(null)
              })
            }
          }
        },
      },
    )
  }

  const running = jobId != null && unavailable == null && (!job || job.status === 'running')
  const errored = jobId != null && job?.status === 'error'
  const cancelled = jobId != null && job?.status === 'cancelled'

  let actions: ReactNode
  if (running) {
    actions = (
      <div className="mt-2 flex flex-col gap-1.5">
        {recoveredNotice && <p className="text-xs text-accent">진행 중 작업을 복원했습니다.</p>}
        <LlmJobProgress progress={job?.progress} includeDownloading={false} />
        <p className="text-xs text-muted">생성 중 — 다른 문제로 넘어가도 완료되면 저장됩니다.</p>
      </div>
    )
  } else if (jobId != null && unavailable === 'unreachable') {
    actions = (
      <div className="mt-2 flex flex-col gap-1.5">
        <p className="text-xs text-wrong">{errMsg(jobQuery.error, '추가 해설 생성 진행 상황을 확인할 수 없습니다.')}</p>
        <div className="flex flex-wrap gap-x-3">
          <button
            type="button"
            onClick={() => jobQuery.refetch()}
            className="inline-flex min-h-9 min-w-11 items-center justify-center px-1 text-xs text-accent hover:underline"
          >
            다시 확인
          </button>
          <button
            type="button"
            onClick={() => setJob(null)}
            className="inline-flex min-h-9 min-w-11 items-center justify-center px-1 text-xs text-muted hover:text-primary"
          >
            닫기
          </button>
        </div>
      </div>
    )
  } else {
    const primaryLabel = errored ? '다시 시도' : hasExtra ? '다시 생성' : '추가 해설'
    actions = (
      <div className="mt-1 flex flex-col gap-1">
        {errored && (
          <div className="mt-1 rounded border border-wrong bg-surface p-2">
            <LlmErrorInfoView errorInfo={job?.error_info} legacyError={job?.error} />
          </div>
        )}
        {cancelled && <p className="mt-1 text-xs text-muted">작업이 취소되었습니다.</p>}
        <div className="flex flex-wrap items-center gap-x-3">
          {hasExplanation && (
            <button
              type="button"
              onClick={() => openConfirm(hasExtra ? 'regenerate' : 'create')}
              className={`inline-flex min-h-9 min-w-11 items-center justify-center px-1 hover:underline ${
                hasExtra && !errored ? 'text-xs text-muted hover:text-primary' : 'text-sm text-accent'
              }`}
            >
              {primaryLabel}
            </button>
          )}
          {hasExtra && (
            <button
              type="button"
              onClick={() => {
                onInteract?.()
                deleteMutation.reset()
                setDeleteOpen(true)
              }}
              className="inline-flex min-h-9 min-w-11 items-center justify-center px-1 text-xs text-muted hover:text-primary hover:underline"
            >
              삭제
            </button>
          )}
        </div>
      </div>
    )
  }

  return (
    <div {...gestureGuard}>
      {hasExtra && (
        <div className="mt-3 border-t border-border pt-2">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-muted">추가 해설</span>
            <button
              type="button"
              onClick={() => {
                onInteract?.()
                setExpanded((v) => !v)
              }}
              aria-expanded={expanded}
              className="inline-flex min-h-9 min-w-11 items-center justify-center px-1 text-xs text-muted hover:text-primary"
            >
              {expanded ? '접기' : '펼치기'}
            </button>
          </div>
          {expanded && <MarkdownView content={shown} scale={scale} />}
        </div>
      )}
      {actions}

      {confirmMode && (
        <Portal>
          <ExtraConfirmModal
            regenerate={confirmMode === 'regenerate'}
            pending={startMutation.isPending}
            errorMessage={
              startMutation.isError ? errMsg(startMutation.error, '추가 해설 생성을 시작하지 못했습니다.') : null
            }
            onClose={() => setConfirmMode(null)}
            onSubmit={submitStart}
          />
        </Portal>
      )}

      {deleteOpen && (
        <Portal>
          <ConfirmDialog
            title="추가 해설 삭제"
            message="추가 해설을 삭제합니다 — 원 해설은 그대로입니다."
            confirmLabel="삭제"
            danger
            submitting={deleteMutation.isPending}
            errorMessage={deleteMutation.isError ? errMsg(deleteMutation.error, '삭제하지 못했습니다.') : null}
            onClose={() => setDeleteOpen(false)}
            onConfirm={() =>
              deleteMutation.mutate({ documentId }, { onSuccess: () => setDeleteOpen(false) })
            }
          />
        </Portal>
      )}
    </div>
  )
}

// 실행 전 확인(규약 J) — 열 때마다 엔진·모델 선택을 새로 시작한다(모달 언마운트 = 초기화).
function ExtraConfirmModal({
  regenerate,
  pending,
  errorMessage,
  onClose,
  onSubmit,
}: {
  regenerate: boolean
  pending: boolean
  errorMessage: string | null
  onClose: () => void
  onSubmit: (engine: LlmEngine, model: string | null) => void
}) {
  const [engine, setEngine] = useState<LlmEngine>('auto')
  const [model, setModel] = useState<string | null>(null)
  const statusQuery = useLlmStatus()
  const engines = statusQuery.data?.engines ?? []
  const priority = statusQuery.data?.priority ?? []
  const resolvedEngine: LlmEngineStatus | null =
    engine === 'auto'
      ? (priority
          .map((id) => engines.find((e) => e.id === id))
          .find((e): e is LlmEngineStatus => e != null && e.available && e.enabled) ?? null)
      : (engines.find((e) => e.id === engine) ?? null)

  return (
    <Modal title={regenerate ? '추가 해설 다시 생성' : '추가 해설'} onClose={onClose}>
      <div className="flex flex-col gap-3 text-sm">
        <p className="text-primary">
          문제·보기·정답과 지금 해설을 근거로 AI가 더 쉽고 자세한 설명을 만듭니다 — LLM 1회 호출
        </p>
        {regenerate && <p className="text-primary">기존 추가 해설을 새로 생성한 내용으로 바꿉니다.</p>}
        <div className="flex flex-col gap-1">
          <EngineSelectCollapsible value={engine} onChange={setEngine} modelValue={model} onModelChange={setModel} />
          {resolvedEngine && (
            <p className="text-xs text-muted">
              과금: {BILLING_LABEL[resolvedEngine.billing] ?? resolvedEngine.billing}
            </p>
          )}
        </div>
        <div className="rounded border border-warning bg-accent-soft px-3 py-2 text-xs text-primary">
          AI가 생성한 설명은 검토 없이 저장됩니다 — 오개념이 섞일 수 있으니 틀리면 [다시 생성]하거나 [삭제]하세요.
        </div>
        {errorMessage && <p className="text-sm text-wrong">{errorMessage}</p>}
        <div className="mt-1 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded border border-border px-3 py-1.5 text-sm text-primary hover:bg-bg"
          >
            취소
          </button>
          <button
            type="button"
            disabled={pending}
            onClick={() => onSubmit(engine, model)}
            className="rounded bg-accent px-3 py-1.5 text-sm font-medium text-on-accent hover:opacity-90 disabled:opacity-50"
          >
            {pending ? '시작 중…' : '생성'}
          </button>
        </div>
      </div>
    </Modal>
  )
}
