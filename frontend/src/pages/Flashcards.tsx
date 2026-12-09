import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import MarkdownView from '../components/MarkdownView'
import ExplanationBlock from '../components/ExplanationBlock'
import FlipCard from '../components/FlipCard'
import ProgressBar from '../components/ProgressBar'
import { useContinueList } from '../api/study'
import { useSrsToday } from '../api/srs'
import { useSrsAnswer } from '../api/srs'
import { useDocument, useDocuments } from '../api/documents'
import { useDocStyle } from '../hooks/useDocStyle'
import { ApiError } from '../api/client'
import {
  FLASHCARD_Q_DONT_KNOW,
  FLASHCARD_Q_KNOW,
  cancelFlashcardLeave,
  endFlashcardSession,
  scheduleFlashcardLeave,
  useFlashcardSessionStore,
} from '../stores/flashcardSession'
import type { FlashcardCard, PendingJudgment } from '../stores/flashcardSession'
import { formatAnswer } from '../utils/answerFormat'
import { Button, Skeleton } from '../components/ui'

function errMsg(e: unknown, fallback: string) {
  return e instanceof ApiError ? e.message : fallback
}

// 설계 §5.7 플래시카드 모드. 범위(category_id) 지정 시 해당 분류의 flashcard 문서, 없으면 오늘의
// 복습 큐에서 flashcard 타입만. 판정은 srs/answer (풀이 기록 없는 SM-2 갱신).
export default function FlashcardsPage() {
  const [params] = useSearchParams()
  const categoryIdParam = params.get('category_id')
  const categoryId = categoryIdParam != null ? Number(categoryIdParam) : null

  // 범위 모드: 분류의 flashcard 문서 목록. 큐 모드: 오늘의 복습 큐(flashcard 필터).
  const docsQuery = useDocuments(
    categoryId != null
      ? { category_id: categoryId, deep: true, type: 'flashcard', size: 200 }
      : { size: 1 },
  )
  const todayQuery = useSrsToday()

  const usingScope = categoryId != null
  const isLoading = usingScope ? docsQuery.isLoading : todayQuery.isLoading
  const isError = usingScope ? docsQuery.isError : todayQuery.isError
  const error = usingScope ? docsQuery.error : todayQuery.error

  const cards: FlashcardCard[] = usingScope
    ? (docsQuery.data?.items ?? []).map((d) => ({
        document_id: d.id,
        doc_no: d.doc_no,
        type: d.type,
        title: d.title,
        embedded: false,
      }))
    : (todayQuery.data ?? [])
        .filter((it) => it.type === 'flashcard')
        .map((it) => ({
          document_id: it.document_id,
          doc_no: it.doc_no,
          type: it.type,
          title: it.title,
          // srs 큐 항목은 뒤집기용 answer·explanation을 직접 실어준다(§4.7) — 재조회 불필요.
          embedded: true,
          content: it.content,
          answer: it.answer,
          explanation: it.explanation,
          explanation_extra: it.explanation_extra,
        }))

  const status = useFlashcardSessionStore((s) => s.status)
  const sessionScope = useFlashcardSessionStore((s) => s.scope)
  const start = useFlashcardSessionStore((s) => s.start)
  // [S73] §2 B — 세션 종료 시 미전송 판정 전송(설계 §4.12 — invalidate 4종은 훅 그대로).
  const srsAnswer = useSrsAnswer()
  const send = (p: PendingJudgment) => srsAnswer.mutate({ document_id: p.document_id, q: p.q })

  // stage-72 §2 F — hydration 뒤에만 세션 유무를 판정한다(복원 전 idle로 새로 시작해 덮어쓰지 않게).
  const [hydrated, setHydrated] = useState(() => useFlashcardSessionStore.persist.hasHydrated())
  useEffect(() => {
    if (hydrated) return
    const unsub = useFlashcardSessionStore.persist.onFinishHydration(() => setHydrated(true))
    if (useFlashcardSessionStore.persist.hasHydrated()) setHydrated(true)
    return unsub
  }, [hydrated])

  // 복원된(또는 진행 중인) 세션이 현재 URL 범위와 같으면 쿼리 상태와 무관하게 그 세션을 그린다.
  const sessionMatches = hydrated && status !== 'idle' && sessionScope === categoryId
  // 범위가 다른 세션(같은 탭에서 다른 범위 주소를 연 경우)은 버리고 종전 흐름으로 새로 시작한다.
  const sessionMismatch = hydrated && status !== 'idle' && sessionScope !== categoryId

  // [S73] §2 E — 버리기 전에 미전송 판정을 먼저 보낸다(FB-60 ⓑ). StrictMode 이중 실행 시 두 번째는 꺼낼 것 0.
  useEffect(() => {
    if (sessionMismatch) endFlashcardSession(send)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionMismatch])

  // 데이터가 준비되면 세션 시작(한 번). 복원된 세션이 있으면(status !== 'idle') 덮어쓰지 않는다.
  useEffect(() => {
    if (hydrated && status === 'idle' && !isLoading && cards.length > 0) {
      start(cards, categoryId)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hydrated, status, isLoading, cards.length])

  // [S73] §2 C·D — 화면을 떠나면 미전송 판정을 보내고 세션 종료(이탈 전송 주인 = 이 페이지 1곳). 정리는 한 틱
  // 지연 예약이고 setup이 예약을 취소한다 — StrictMode(dev) 합성 언마운트는 곧바로 취소돼 세션이 보존된다(FB-60 ⓒ).
  // 새로고침·탭 폐기는 언마운트가 아니라 페이지 소멸이라 이 정리가 돌지 않고, 저장된 세션이 복원된다.
  useEffect(() => {
    cancelFlashcardLeave()
    return () => scheduleFlashcardLeave(() => endFlashcardSession(send))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  if (!hydrated) {
    return (
      <div className="p-4">
        <h1 className="ui-sr-only">플래시카드</h1>
        <Skeleton variant="card" />
      </div>
    )
  }
  // stage-72 §2 F ⓙ — 세션이 있으면 쿼리 로딩·오류·0건 분기보다 먼저(큐 모드에서 다 판정한 뒤 새로고침하면
  // srs/today가 0건이라도 완료 화면이 떠야 한다).
  if (sessionMatches) return <FlashcardSession />

  if (isLoading) {
    return (
      <div className="p-4">
        <h1 className="ui-sr-only">플래시카드</h1>
        <Skeleton variant="card" />
      </div>
    )
  }
  if (isError) {
    return (
      <div className="p-4">
        <h1 className="ui-sr-only">플래시카드</h1>
        <p className="text-sm text-wrong">{errMsg(error, '플래시카드를 불러오지 못했습니다.')}</p>
      </div>
    )
  }
  if (cards.length === 0) {
    return (
      <EmptyState
        message={
          usingScope
            ? '이 범위에 플래시카드가 없습니다.'
            : '오늘 복습할 플래시카드가 없습니다.'
        }
      />
    )
  }

  return <FlashcardSession />
}

function EmptyState({ message }: { message: string }) {
  const navigate = useNavigate()
  return (
    <div className="mx-auto max-w-md p-4">
      <h1 className="ui-sr-only">플래시카드</h1>
      <div className="flex flex-col items-start gap-3 rounded-lg border border-border bg-surface p-5">
        <p className="text-sm text-primary">{message}</p>
        <Button variant="primary" size="sm" onClick={() => navigate('/')}>
          홈으로
        </Button>
      </div>
    </div>
  )
}

function FlashcardSession() {
  const navigate = useNavigate()
  const status = useFlashcardSessionStore((s) => s.status)
  const cards = useFlashcardSessionStore((s) => s.cards)
  const index = useFlashcardSessionStore((s) => s.index)
  const flipped = useFlashcardSessionStore((s) => s.flipped)
  const results = useFlashcardSessionStore((s) => s.results)
  const flip = useFlashcardSessionStore((s) => s.flip)
  const grade = useFlashcardSessionStore((s) => s.grade)
  const undo = useFlashcardSessionStore((s) => s.undo)
  const pending = useFlashcardSessionStore((s) => s.pending)
  const restored = useFlashcardSessionStore((s) => s.restored)

  const srsAnswer = useSrsAnswer()
  const continueQuery = useContinueList()
  const nextCard = continueQuery.data?.[0] ?? null
  const [error, setError] = useState<string | null>(null)

  // 전송 지연 확정(설계 §4.12 F36-⑧) — 미전송 판정을 서버로 보낸다.
  function flush(p: PendingJudgment | null) {
    if (p) srsAnswer.mutate({ document_id: p.document_id, q: p.q })
  }

  const card = cards[index]
  // srs 큐 경로(embedded)는 콘텐츠가 이미 있으므로 조회하지 않는다. 범위 경로만 documents/{id} 조회.
  const needsFetch = card != null && !card.embedded
  const docQuery = useDocument(needsFetch ? card.document_id : null)
  const content = card?.embedded ? card.content : docQuery.data?.content
  const answer = card?.embedded ? card.answer : docQuery.data?.answer
  const explanation = card?.embedded ? card.explanation : docQuery.data?.explanation
  const explanationExtra = card?.embedded ? card.explanation_extra : docQuery.data?.explanation_extra
  const cardLoading = needsFetch && docQuery.isLoading
  // S28(F53 ①·⑤, 설계 §4.26) — embedded 큐 항목(SRS 큐가 콘텐츠를 직접 실어줌)은 documents 조회
  // 자체를 하지 않으므로 style도 알 수 없다(전역 상속). 범위 경로만 문서 지정 스타일을 적용한다.
  const { scale: docScale, fontClassName: docFontClass, bgClassName: docBgClass } = useDocStyle(
    card?.embedded ? null : docQuery.data?.style,
  )

  // 전송 지연 방식(F36-⑧): 판정은 즉시 기록·진행하되, 서버 확정은 "다음 카드 진입"에 미룬다.
  // 직전 pending을 먼저 확정 전송한 뒤 새 판정으로 교체 — 새 판정은 undo(미전송 취소) 가능.
  function handleGrade(q: number) {
    if (!card) return
    setError(null)
    flush(pending)
    grade(q)
  }

  function handleUndo() {
    undo()
  }

  // 완료 화면 이탈 시 미확정 판정을 확정 전송한다 (검토 지시 2 — 완료 화면 진입 즉시 flush하지 않음).
  // [S73] §2 B ③ — 꺼내기 → 전송 → reset은 헬퍼가 고정 순서로 수행한 뒤 이동한다.
  function leaveTo(to: string) {
    endFlashcardSession(flush)
    navigate(to)
  }

  // [S73] §2 D — 라우팅 등 이탈 시 미확정 판정 전송은 페이지(FlashcardsPage)의 언마운트 정리 1곳이 맡는다.
  // (종전 이 자리의 언마운트 flush는 React 정리 순서 부모 → 자식 때문에 reset 뒤의 null을 읽었다 — FB-60 ⓐ)

  // 키보드: 스페이스=뒤집기, ←=모른다(q1), →=안다(q4) (설계 §5.7)
  useEffect(() => {
    if (status !== 'active') return
    function onKey(e: KeyboardEvent) {
      // S59 규약 L — 모달(추가 해설 확인·삭제 등)이 열려 있으면 뒤집기·판정 단축키 무시.
      if (document.querySelector('[role="dialog"]')) return
      if (e.key === ' ' || e.code === 'Space') {
        e.preventDefault()
        flip()
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault()
        handleGrade(FLASHCARD_Q_DONT_KNOW)
      } else if (e.key === 'ArrowRight') {
        e.preventDefault()
        handleGrade(FLASHCARD_Q_KNOW)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, index, flipped, srsAnswer.isPending])

  if (status === 'finished') {
    const knew = Object.values(results).filter((q) => q >= 3).length
    const didnt = Object.values(results).filter((q) => q < 3).length
    return (
      <div className="mx-auto max-w-md p-4">
        <h1 className="mb-4 text-xl font-semibold text-primary">플래시카드 완료</h1>
        <div className="mb-4 grid grid-cols-2 gap-3">
          <div className="rounded-lg border border-border bg-surface p-4 text-center">
            <p className="text-2xl font-semibold text-correct">{knew}</p>
            <p className="text-xs text-muted">안다</p>
          </div>
          <div className="rounded-lg border border-border bg-surface p-4 text-center">
            <p className="text-2xl font-semibold text-wrong">{didnt}</p>
            <p className="text-xs text-muted">모른다</p>
          </div>
        </div>
        {/* 마지막 판정 되돌리기 (검토 지시 2) — 완료 화면에서 미전송 취소, 마지막 카드로 복귀 */}
        {pending != null && (
          <Button variant="secondary" fullWidth iconLeft="undo" className="mb-3" onClick={handleUndo}>
            마지막 판정 되돌리기
          </Button>
        )}
        {/* stage-72 §2 K — 복습 완료 화면과 같은 규칙·글자의 [이어하기로 계속](있을 때 주 버튼) */}
        <div className="flex flex-col gap-2">
          {nextCard && (
            <Button variant="primary" fullWidth onClick={() => leaveTo(`/study/${nextCard.category_id}`)}>
              이어하기로 계속 ▶
            </Button>
          )}
          <Button variant={nextCard ? 'secondary' : 'primary'} fullWidth onClick={() => leaveTo('/')}>
            홈으로
          </Button>
        </div>
      </div>
    )
  }

  if (!card) return null

  const remaining = cards.length - index

  const front = (
    <>
      <div className="mb-2 flex items-center justify-between gap-2">
        <span className="rounded bg-accent-soft px-2 py-0.5 text-xs font-medium text-accent">{card.doc_no}</span>
        <span className="text-xs text-muted">앞면</span>
      </div>
      <div className={`flex flex-1 flex-col justify-center ${docFontClass}`}>
        {cardLoading ? (
          <Skeleton variant="text" lines={3} />
        ) : (
          <MarkdownView content={content ?? card.title} scale={docScale} />
        )}
      </div>
      <p className="mt-3 text-center text-xs text-muted">탭 / 스페이스로 뒤집기</p>
    </>
  )

  const back = (
    <>
      <div className="mb-2 flex items-center justify-between gap-2">
        <span className="rounded bg-accent-soft px-2 py-0.5 text-xs font-medium text-accent">{card.doc_no}</span>
        <span className="text-xs text-muted">뒷면</span>
      </div>
      <div className={`flex flex-1 flex-col justify-center gap-2 overflow-y-auto ${docFontClass}`}>
        {answer && (
          <p className="text-sm text-primary">
            <span className="font-semibold">정답: </span>
            {formatAnswer(answer)}
          </p>
        )}
        {/* S59(§5.3 [S59]) — 해설이 표시될 때만 공용 블록(라벨 없음). 해설 없으면 본문 폴백 종전 그대로.
            영역 안 제스처는 패널이 카드(뒤집기·스와이프)로 전파하지 않는다. */}
        {(explanation ?? '').trim() !== '' ? (
          <ExplanationBlock
            documentId={card.document_id}
            explanation={explanation}
            explanationExtra={explanationExtra}
            scale={docScale}
            showLabel={false}
          />
        ) : (
          <MarkdownView content={explanation ?? content ?? '내용 없음'} scale={docScale} />
        )}
      </div>
      <p className="mt-3 text-center text-xs text-muted">← 모른다 · 안다 →</p>
    </>
  )

  return (
    <div className="mx-auto max-w-md p-4 pb-24">
      <h1 className="ui-sr-only">플래시카드</h1>
      <div className="mb-3 flex items-center justify-between gap-2">
        <Button
          variant="ghost"
          size="sm"
          iconLeft="close"
          onClick={() => {
            // 이탈 전 미전송 판정 확정(실제 판정한 카드는 세션 종료로 확정, §5.7 · [S73] §2 B ④ 헬퍼 경유).
            endFlashcardSession(flush)
            navigate('/')
          }}
        >
          종료
        </Button>
        <span className="text-sm text-muted">남은 {remaining}장</span>
      </div>

      {/* stage-72 §2 G — 저장소에서 복원된 세션이면 1줄 안내(첫 동작 — 뒤집기·판정 — 에 사라진다). */}
      {restored && <p className="mb-3 text-xs text-muted">보던 카드부터 이어서 엽니다</p>}

      <div className="mb-4">
        <ProgressBar value={cards.length > 0 ? index / cards.length : 0} label={`${index}/${cards.length}`} />
      </div>

      <FlipCard
        flipped={flipped}
        front={front}
        back={back}
        onFlip={flip}
        onSwipeLeft={() => handleGrade(FLASHCARD_Q_DONT_KNOW)}
        onSwipeRight={() => handleGrade(FLASHCARD_Q_KNOW)}
        frontBgClassName={docBgClass}
        backBgClassName={docBgClass}
      />

      {/* stage-62 §2 J — 키보드(Tab)로 닿는 뒤집기 수단(카드 래퍼는 role="group"이라 포커스 대상 아님) */}
      <div className="mt-3 flex justify-center">
        <Button variant="secondary" size="sm" onClick={() => flip()}>
          뒤집기
        </Button>
      </div>

      {error && <p className="mt-3 text-center text-sm text-wrong">{error}</p>}

      <div className="mt-5 flex gap-3">
        <button
          type="button"
          onClick={() => handleGrade(FLASHCARD_Q_DONT_KNOW)}
          className="flex-1 rounded-lg border border-wrong px-4 py-3 text-sm font-medium text-wrong hover:bg-wrong/10"
        >
          모른다
        </button>
        <button
          type="button"
          onClick={() => handleGrade(FLASHCARD_Q_KNOW)}
          className="flex-1 rounded-lg border border-correct px-4 py-3 text-sm font-medium text-correct hover:bg-correct/10"
        >
          안다
        </button>
      </div>

      {/* 판정 undo 1회 (설계 §5.7, F36-⑧) — 직전 판정 미전송 취소, 서버 롤백 없음 */}
      {pending != null && (
        <Button variant="secondary" fullWidth iconLeft="undo" className="mt-3" onClick={handleUndo}>
          직전 판정 되돌리기
        </Button>
      )}
    </div>
  )
}
