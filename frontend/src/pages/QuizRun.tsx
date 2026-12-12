import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import MarkdownView from '../components/MarkdownView'
import ExplanationBlock from '../components/ExplanationBlock'
import InlineRichText from '../components/markdown/InlineRichText'
import ConfirmDialog from '../components/ConfirmDialog'
import ProgressBar from '../components/ProgressBar'
import BookmarkButton from '../components/BookmarkButton'
import { useQuizSessionStore } from '../stores/quizSession'
import type { QuizAnswerRecord } from '../stores/quizSession'
import { useCreateQuizSession, useSubmitAttempt } from '../api/quiz'
import { returnLabel } from '../stores/sessionPersist'
import { useUpdateReviewNote } from '../api/reviewNotes'
import { useDocument, useToggleBookmark } from '../api/documents'
import { useSettings } from '../api/settings'
import { useDocStyle } from '../hooks/useDocStyle'
import { MARKDOWN_SCALE_CLASS } from '../utils/docStyle'
import ReportErrorButton from '../components/ReportErrorButton'
import { pickConceptRelations } from '../utils/relations'
import { CIRCLED_DIGITS, formatAnswer } from '../utils/answerFormat'
import type { QuizQuestion, WrongReason } from '../api/types'
import { Button, PageContainer } from '../components/ui'
import SubmitErrorNotice from '../components/SubmitErrorNotice'
import { errMsg } from '../utils/errMsg'

// 틀린이유 원탭 4버튼 (설계 §5.6, F36-⑤)
const WRONG_REASONS: WrongReason[] = ['개념부족', '실수', '함정', '시간부족']

// 정답 자동 다음 카운트다운 (설계 §5.6, F36-⑥) — 오답은 항상 정지.
const AUTO_ADVANCE_MS = 1500

// stage-62 §2 A — Button이 아닌 작은 컨트롤(칩)의 터치 히트 영역 44px(시각·PC 배치 무변).
const COARSE_HIT =
  'relative [@media(pointer:coarse)]:after:absolute [@media(pointer:coarse)]:after:left-1/2 [@media(pointer:coarse)]:after:top-1/2 [@media(pointer:coarse)]:after:h-11 [@media(pointer:coarse)]:after:w-[max(100%,2.75rem)] [@media(pointer:coarse)]:after:-translate-x-1/2 [@media(pointer:coarse)]:after:-translate-y-1/2'

// stage-62 §2 C — 판정 줄 스크롤 여백: 모바일 = 하단 탭바(56px + 테두리 1px + safe-area) + 8px · PC = 16px.
const VERDICT_SCROLL_MARGIN = 'scroll-mb-[calc(4rem+1px+env(safe-area-inset-bottom))] md:scroll-mb-4'

// stage-62 §2 C — 판정 줄이 그려진 직후 보이게 한다(block: nearest — 이미 보이면 무이동,
// 아래로 잘렸을 때만 최소 이동). 모션 축소 설정이면 즉시 이동. key = 답한 문항(없으면 null).
function useRevealOnAnswer(key: number | null) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (key == null) return
    const el = ref.current
    if (!el) return
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
    el.scrollIntoView({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' })
  }, [key])
  return ref
}

function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as HTMLElement | null
  if (!el) return false
  return el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.isContentEditable
}

const RELATION_LABEL: Record<string, string> = {
  explains: '설명',
  related: '관련',
  prerequisite: '선행 개념',
}

// 해설 영역의 "관련 개념 바로가기" — quiz/session 응답엔 relations가 없어(서버 채점 원칙, §8)
// 정답 공개 이후 문서 상세를 조회해 relations를 가져온다 (설계 §5.6).
// 파생 embeds 행은 제외한다(설계 §4.19 ⑦ — 관계 목록에 섞어 표시하지 않는다. 공용 필터 사용).
function RelatedConceptLinks({ documentId }: { documentId: number }) {
  const navigate = useNavigate()
  const docQuery = useDocument(documentId)
  const relations = pickConceptRelations(docQuery.data?.relations ?? [])
  if (relations.length === 0) return null

  return (
    <div className="mt-3 border-t border-border pt-3">
      <p className="mb-1.5 text-xs font-semibold text-muted">관련 개념</p>
      <div className="flex flex-wrap gap-1.5">
        {relations.map((rel) => (
          <button
            key={`${rel.document_id}-${rel.relation}-${rel.direction}`}
            type="button"
            onClick={() => navigate(`/docs/${rel.document_id}`)}
            className={`rounded-full bg-accent-soft px-2.5 py-1 text-xs font-medium text-accent hover:opacity-80 ${COARSE_HIT}`}
            title={rel.title}
          >
            {RELATION_LABEL[rel.relation] ?? rel.relation} · {rel.title}
          </button>
        ))}
      </div>
    </div>
  )
}

// 퀴즈 카드 북마크 별 — QuizQuestionOut(quiz/session 응답)엔 bookmarked 필드가 없어(백엔드
// schemas/quiz.py와 대조 완료) 문서 상세를 조회해 실제 상태를 표시한다. 낙관적 업데이트는
// useToggleBookmark가 documents 상세 캐시를 직접 갱신하므로 이 조회에도 즉시 반영된다.
function QuizCardBookmark({ documentId }: { documentId: number }) {
  const docQuery = useDocument(documentId)
  return <BookmarkButton documentId={documentId} bookmarked={docQuery.data?.bookmarked ?? false} size="sm" />
}

function formatElapsed(ms: number): string {
  const totalSec = Math.max(0, Math.floor(ms / 1000))
  const m = Math.floor(totalSec / 60)
  const s = totalSec % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

// 설계 §5.6 — 퀴즈 화면. 문제 카드 선택 즉시 attempts 제출 → 정오 색상 + 해설 노출 → [다음].
// 세션 상태(문항·답안·타이머)는 전역 zustand quizSession 스토어(설계 §7).
export default function QuizRunPage() {
  const navigate = useNavigate()
  const status = useQuizSessionStore((s) => s.status)
  const questions = useQuizSessionStore((s) => s.questions)
  const currentIndex = useQuizSessionStore((s) => s.currentIndex)
  const answers = useQuizSessionStore((s) => s.answers)
  const categoryId = useQuizSessionStore((s) => s.categoryId)
  const startedAt = useQuizSessionStore((s) => s.startedAt)
  const finishedAt = useQuizSessionStore((s) => s.finishedAt)
  const cardShownAt = useQuizSessionStore((s) => s.cardShownAt)
  const restored = useQuizSessionStore((s) => s.restored)
  const returnTo = useQuizSessionStore((s) => s.returnTo)
  const recordAnswer = useQuizSessionStore((s) => s.recordAnswer)
  const goNext = useQuizSessionStore((s) => s.goNext)
  const reset = useQuizSessionStore((s) => s.reset)

  const submitAttempt = useSubmitAttempt()
  const updateReviewNote = useUpdateReviewNote()
  const toggleBookmark = useToggleBookmark()
  const settingsQuery = useSettings()
  const autoAdvanceOn = settingsQuery.data?.['quiz.auto_advance'] === 'on'

  const [exitConfirm, setExitConfirm] = useState(false)
  const [now, setNow] = useState(() => Date.now())
  // 정답 자동 다음 카운트다운(남은 ms). null이면 비활성. 아무 키/탭으로 즉시 진행 (F36-⑥).
  const [autoRemain, setAutoRemain] = useState<number | null>(null)
  const autoActiveRef = useRef(false)
  // S59 규약 L — 추가 해설 영역을 누르면 그 문항의 자동 다음을 끈다(재개 없음 · 사용자가 [다음]).
  // stage-72 §2 F — 복원 진입이면 그 문항의 자동 다음을 끈다(정답 + 자동 다음 on인 문항이 뜨자마자
  // 넘어가지 않게 · 사용자가 [다음]). restored 플래그가 꺼져도 그 문항에서 유지된다.
  const [autoCancelledIndex, setAutoCancelledIndex] = useState<number | null>(() => {
    const s = useQuizSessionStore.getState()
    if (!s.restored || s.status !== 'active') return null
    // 이미 답한 문항으로 복원됐을 때만(미답 문항은 답한 뒤 자동 다음이 종전대로 동작한다).
    const cur = s.questions[s.currentIndex]
    return cur && s.answers[cur.document_id] ? s.currentIndex : null
  })
  // stage-72 §2 J — 결과 화면의 [틀린 N문제 다시 풀기]는 이 화면을 떠나지 않고 새 세션을 연다(재마운트
  // 없음). 지난 세션의 억제 인덱스가 새 세션의 같은 번호 문항에 남지 않게 세션이 바뀌면 지운다.
  const sessionStartRef = useRef(startedAt)
  useEffect(() => {
    if (sessionStartRef.current === startedAt) return
    sessionStartRef.current = startedAt
    setAutoCancelledIndex(null)
  }, [startedAt])
  // stage-72 §2 F — hydration 뒤에만 idle 가드를 판정한다(복원 전 idle로 설정 화면에 튕기지 않게).
  const [hydrated, setHydrated] = useState(() => useQuizSessionStore.persist.hasHydrated())
  useEffect(() => {
    if (hydrated) return
    const unsub = useQuizSessionStore.persist.onFinishHydration(() => setHydrated(true))
    // 구독 직전에 끝났을 수 있다 — 재확인.
    if (useQuizSessionStore.persist.hasHydrated()) setHydrated(true)
    return unsub
  }, [hydrated])
  // 제출 in-flight 가드(FB-38ⓒ) — 키보드 핸들러의 stale closure와 무관하게 중복 제출을 막는다.
  const submittingRef = useRef(false)
  // stage-78 §2 F — 제출 실패 1줄(문항별 — 다른 문항으로 가면 사라진다).
  const [submitError, setSubmitError] = useState<{ documentId: number; message: string } | null>(null)
  // stage-72 §2 I — 명시 종료(결과 화면 돌아가기 · 중도 종료 확정) 중에는 idle 가드가 `/quiz`로 덮어쓰지
  // 않는다(reset()이 status를 idle로 바꾸면 가드가 returnTo 이동을 replace로 가로챈다 — ExamRun의
  // allowLeaveRef와 같은 구조).
  const leavingRef = useRef(false)

  // 새로고침/닫기 시 세션 종료 확인 (설계 §5.6 — 진행 중인 세션 이탈은 브라우저 경고)
  useEffect(() => {
    if (status !== 'active') return
    const handler = (e: BeforeUnloadEvent) => {
      e.preventDefault()
      e.returnValue = ''
    }
    window.addEventListener('beforeunload', handler)
    return () => window.removeEventListener('beforeunload', handler)
  }, [status])

  // 상단 경과 시간 표시 — 1초 tick
  useEffect(() => {
    if (status !== 'active') return
    const id = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(id)
  }, [status])

  useEffect(() => {
    if (hydrated && status === 'idle' && !leavingRef.current) {
      navigate('/quiz', { replace: true })
    }
  }, [hydrated, status, navigate])

  // 현재 문제의 북마크 상태(B 단축키용) — quiz/session 응답엔 bookmarked가 없어 문서 상세로 조회.
  const currentDocId = status === 'active' ? (questions[currentIndex]?.document_id ?? null) : null
  const currentDocQuery = useDocument(currentDocId)
  // S28(F53 ①·⑤, 설계 §4.26) — quiz/session 응답(QuizQuestion)엔 style이 없어(서버 채점 원칙과
  // 무관 — 그냥 좁은 스키마) 위에서 이미 조회 중인 문서 상세의 style을 재사용한다(새 조회 0건).
  const { scale: docScale, fontClassName: docFontClass, bgClassName: docBgClass } = useDocStyle(
    currentDocQuery.data?.style,
  )

  function advanceNow() {
    autoActiveRef.current = false
    goNext()
  }

  function cancelAutoAdvance() {
    autoActiveRef.current = false
    setAutoCancelledIndex(currentIndex)
  }

  function toggleCurrentBookmark(docId: number) {
    const bm = currentDocQuery.data?.bookmarked ?? false
    toggleBookmark.mutate({ id: docId, bookmarked: !bm })
  }

  // 키보드 단축키 (설계 §5.6, F36-④): 1~4 보기·Enter 다음·B 북마크. 입력 포커스 중 무시.
  useEffect(() => {
    if (status !== 'active') return
    function onKey(e: KeyboardEvent) {
      if (isTypingTarget(e.target)) return
      // S59 규약 L — 모달(추가 해설 확인·오류 신고 등)이 열려 있으면 페이지 단축키 무시.
      if (document.querySelector('[role="dialog"]')) return
      const q = questions[currentIndex]
      if (!q) return
      // 자동 다음 카운트다운 중엔 아무 키나 즉시 진행
      if (autoActiveRef.current) {
        e.preventDefault()
        advanceNow()
        return
      }
      if (e.key === 'b' || e.key === 'B') {
        e.preventDefault()
        toggleCurrentBookmark(q.document_id)
        return
      }
      const ans = answers[q.document_id]
      if (!ans) {
        if (e.key >= '1' && e.key <= '4') {
          const idx = Number(e.key) - 1
          if (idx < (q.choices?.length ?? 0)) {
            e.preventDefault()
            handleSelect(idx)
          }
        }
      } else if (e.key === 'Enter') {
        e.preventDefault()
        goNext()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, currentIndex, answers, currentDocQuery.data?.bookmarked])

  // 정답 자동 다음 (설계 §5.6, F36-⑥) — 정답 & 설정 on일 때만. 오답은 항상 정지.
  useEffect(() => {
    const q = questions[currentIndex]
    const ans = q ? answers[q.document_id] : undefined
    if (
      status !== 'active' ||
      !ans ||
      !ans.result.is_correct ||
      !autoAdvanceOn ||
      autoCancelledIndex === currentIndex
    ) {
      autoActiveRef.current = false
      setAutoRemain(null)
      return
    }
    autoActiveRef.current = true
    const start = Date.now()
    setAutoRemain(AUTO_ADVANCE_MS)
    const interval = window.setInterval(() => {
      setAutoRemain(Math.max(0, AUTO_ADVANCE_MS - (Date.now() - start)))
    }, 100)
    const timeout = window.setTimeout(() => {
      autoActiveRef.current = false
      goNext()
    }, AUTO_ADVANCE_MS)
    return () => {
      window.clearInterval(interval)
      window.clearTimeout(timeout)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, currentIndex, answers, autoAdvanceOn, autoCancelledIndex])

  // stage-62 §2 C — 답한 직후 판정 줄([다음])이 화면 안에 들어오게(배치·스크롤만 — 제출·채점 무변).
  const currentQ = status === 'active' ? questions[currentIndex] : undefined
  const verdictRef = useRevealOnAnswer(currentQ && answers[currentQ.document_id] ? currentIndex : null)

  if (!hydrated || status === 'idle') return null

  if (status === 'finished') {
    return (
      <QuizSummary
        questions={questions}
        answers={answers}
        elapsedMs={(finishedAt ?? now) - (startedAt ?? now)}
        updateReviewNote={updateReviewNote}
        categoryId={categoryId}
        returnTo={returnTo}
        onExit={() => {
          const dest = returnTo ?? '/quiz' // reset 전에 잡는다
          leavingRef.current = true
          reset()
          navigate(dest)
        }}
      />
    )
  }

  const question = questions[currentIndex]
  const answered = answers[question.document_id]
  const elapsed = formatElapsed(now - (startedAt ?? now))

  function handleSelect(choiceIndex: number) {
    if (answered || submittingRef.current) return
    const timeSpent = cardShownAt ? Math.max(0, Math.round((Date.now() - cardShownAt) / 1000)) : 0
    const myAnswer = String(choiceIndex + 1)
    submittingRef.current = true
    setSubmitError(null)
    submitAttempt.mutate(
      {
        document_id: question.document_id,
        category_id: categoryId ?? undefined,
        my_answer: myAnswer,
        time_spent: timeSpent,
        mode: 'quiz',
      },
      {
        onSuccess: (result) => {
          recordAnswer(question.document_id, myAnswer, timeSpent, result)
        },
        onError: (e) => setSubmitError({ documentId: question.document_id, message: errMsg(e, '잠시 뒤 다시 선택해 주세요.') }),
        onSettled: () => {
          submittingRef.current = false
        },
      },
    )
  }

  const isLastQuestion = currentIndex + 1 >= questions.length
  const nextLabel = isLastQuestion ? '결과 보기' : '다음'

  return (
    <PageContainer width="narrow" className="pb-24 md:pb-24">
      <h1 className="ui-sr-only">퀴즈 풀이</h1>
      <div className="mb-3 flex items-center justify-between gap-2">
        <Button variant="ghost" size="sm" iconLeft="close" onClick={() => setExitConfirm(true)}>
          종료
        </Button>
        <span className="text-sm text-muted">{elapsed}</span>
      </div>

      {/* stage-72 §2 G — 저장소에서 복원된 세션이면 1줄 안내(첫 동작 — 답 선택·다음 — 에 사라진다). */}
      {restored && <p className="mb-3 text-xs text-muted">풀던 퀴즈를 이어서 엽니다</p>}

      <div className="mb-4">
        <ProgressBar
          value={(currentIndex + 1) / questions.length}
          label={`${currentIndex + 1}/${questions.length}`}
        />
      </div>

      <div className={`mb-4 rounded-lg border border-border p-4 ${docBgClass || 'bg-surface'} ${docFontClass}`}>
        <div className="mb-2 flex items-center justify-between gap-2">
          <span className="inline-block rounded bg-accent-soft px-2 py-0.5 text-xs font-medium text-accent">
            {question.doc_no}
          </span>
          <QuizCardBookmark documentId={question.document_id} />
        </div>
        <MarkdownView content={question.content} scale={docScale} />
      </div>

      <div className="flex flex-col gap-2">
        {(question.choices ?? []).map((choice, i) => {
          const value = String(i + 1)
          const isMine = answered?.my_answer === value
          const isCorrectChoice = Boolean(answered) && answered.result.answer === value
          let stateClass = 'border-border bg-surface text-primary hover:bg-bg'
          if (answered) {
            if (isCorrectChoice) stateClass = 'border-correct bg-correct/10 text-correct'
            else if (isMine) stateClass = 'border-wrong bg-wrong/10 text-wrong'
          }
          // S28(검토 3차 잔여-3) — 보기 버튼도 "본문 렌더 영역"에 포함해 폰트·글자크기만 확장
          // 적용한다. 배경·테두리·글자색(stateClass — 정오 상태 표시)은 그대로 둔다(선택 상태
          // 시각이 우선 — 문서 배경으로 덮지 않는다).
          return (
            <button
              key={i}
              type="button"
              disabled={Boolean(answered) || submitAttempt.isPending}
              onClick={() => handleSelect(i)}
              className={`flex items-center gap-2 rounded-lg border px-3 py-2.5 text-left transition-colors disabled:cursor-default ${MARKDOWN_SCALE_CLASS[docScale]} ${docFontClass} ${stateClass}`}
            >
              <span className="font-medium">{CIRCLED_DIGITS[i] ?? `${i + 1}.`}</span>
              <InlineRichText content={choice} scale={docScale} />
            </button>
          )
        })}
      </div>
      {!answered && submitError?.documentId === question.document_id && <SubmitErrorNotice message={submitError.message} />}

      {/* stage-62 §2 C — 판정 줄(판정 글자 + 위 [다음]). 카운트다운 글자는 이 버튼에만. */}
      {answered && (
        <div ref={verdictRef} className={`mt-4 flex items-center justify-between gap-3 ${VERDICT_SCROLL_MARGIN}`}>
          <p className={`text-sm font-semibold ${answered.result.is_correct ? 'text-correct' : 'text-wrong'}`}>
            {answered.result.is_correct ? '정답입니다' : '오답입니다'}
          </p>
          <Button variant="primary" onClick={advanceNow}>
            {autoRemain != null ? `다음 (${(autoRemain / 1000).toFixed(1)}초 · 탭하면 즉시)` : nextLabel}
          </Button>
        </div>
      )}

      {answered && (
        <div className="mt-3 rounded-lg border border-border bg-surface p-4">
          <div className="mb-2 flex items-center justify-end gap-2">
            <ReportErrorButton documentId={question.document_id} variant="inline" />
          </div>

          {/* 틀린이유 원탭 (설계 §5.6, F36-⑤) — 오답 & 오답노트 연결 시에만 */}
          {!answered.result.is_correct && answered.result.review_note_id != null && (
            <WrongReasonButtons reviewNoteId={answered.result.review_note_id} updateReviewNote={updateReviewNote} />
          )}

          <div className={`text-sm text-primary ${docFontClass}`}>
            {/* S59(§5.3 [S59]) — 해설 + 추가 해설 영역(관련 개념 위). 상호작용 시 자동 다음 취소(규약 L). */}
            <ExplanationBlock
              documentId={question.document_id}
              explanation={answered.result.explanation}
              explanationExtra={answered.result.explanation_extra}
              scale={docScale}
              onInteract={cancelAutoAdvance}
            />
          </div>
          <RelatedConceptLinks documentId={question.document_id} />
          <p className="mt-3 text-xs text-muted">단축키: 1~4 보기 · Enter 다음 · B 북마크</p>
          {/* stage-62 §2 C — 긴 해설을 읽고 내려온 자리의 [다음](같은 동작 · 카운트다운 글자 없음) */}
          <Button variant="secondary" fullWidth className="mt-3" onClick={advanceNow}>
            {nextLabel}
          </Button>
        </div>
      )}

      {exitConfirm && (
        <ConfirmDialog
          title="퀴즈 종료"
          message="지금 나가면 이번 세션 진행 상황이 사라집니다. 종료할까요?"
          confirmLabel="종료"
          danger
          onClose={() => setExitConfirm(false)}
          onConfirm={() => {
            const dest = returnTo ?? '/quiz' // reset 전에 잡는다(stage-72 §2 I)
            leavingRef.current = true
            reset()
            navigate(dest)
          }}
        />
      )}
    </PageContainer>
  )
}

function QuizSummary({
  questions,
  answers,
  elapsedMs,
  updateReviewNote,
  categoryId,
  returnTo,
  onExit,
}: {
  questions: QuizQuestion[]
  answers: Record<number, QuizAnswerRecord>
  elapsedMs: number
  updateReviewNote: ReturnType<typeof useUpdateReviewNote>
  categoryId: number | null
  returnTo: string | null
  onExit: () => void
}) {
  const navigate = useNavigate()
  const createSession = useCreateQuizSession()
  const startQuiz = useQuizSessionStore((s) => s.start)
  const [retryError, setRetryError] = useState<string | null>(null)
  const total = questions.length
  const correctCount = questions.filter((q) => answers[q.document_id]?.result.is_correct).length
  const accuracy = total > 0 ? Math.round((correctCount / total) * 100) : 0
  const wrongQuestions = questions.filter((q) => answers[q.document_id] && !answers[q.document_id].result.is_correct)
  // 돌아가기 목적지가 오답노트면 [오답노트] 버튼은 같은 곳 2개라 그리지 않는다.
  const isReviewNotesDest = returnTo !== null && /^\/review-notes(?:[/?#]|$)/.test(returnTo)

  // 틀린 문항만 같은 /quiz/run에서 새 세션으로(이동 0). Study·ExamRun의 재도전과 같은 요청 형태(공용 훅 아님).
  function handleRetryWrong() {
    setRetryError(null)
    const documentIds = wrongQuestions.map((q) => q.document_id)
    createSession.mutate(
      {
        mode: 'sequential',
        count: documentIds.length,
        document_ids: documentIds,
        ...(categoryId != null ? { category_id: categoryId } : {}),
      },
      {
        onSuccess: (data) => {
          if (data.items.length === 0) {
            setRetryError('재도전할 문제를 찾지 못했습니다.')
            return
          }
          startQuiz(data.items, 'sequential', categoryId, returnTo)
        },
        onError: () => setRetryError('재도전 세션을 시작하지 못했습니다.'),
      },
    )
  }

  return (
    <PageContainer width="narrow">
      <h1 className="mb-4 text-xl font-semibold text-primary">퀴즈 결과</h1>

      <div className="mb-4 grid grid-cols-2 gap-3">
        <div className="rounded-lg border border-border bg-surface p-4 text-center">
          <p className="text-2xl font-semibold text-primary">{accuracy}%</p>
          <p className="text-xs text-muted">
            정답률 ({correctCount}/{total})
          </p>
        </div>
        <div className="rounded-lg border border-border bg-surface p-4 text-center">
          <p className="text-2xl font-semibold text-primary">{formatElapsed(elapsedMs)}</p>
          <p className="text-xs text-muted">소요 시간</p>
        </div>
      </div>

      {wrongQuestions.length > 0 && (
        <div className="mb-4">
          <h2 className="mb-2 text-sm font-semibold text-primary">틀린 문제</h2>
          <div className="flex flex-col gap-2">
            {wrongQuestions.map((q) => (
              <WrongQuestionRow
                key={q.document_id}
                question={q}
                answer={answers[q.document_id]}
                updateReviewNote={updateReviewNote}
              />
            ))}
          </div>
        </div>
      )}

      {/* stage-72 §2 J — 결과 화면의 다음 행동. 돌아가기 글자 = 종료 목적지에서 파생(목적지가 글자로 보인다). */}
      {wrongQuestions.length > 0 ? (
        <div className="flex flex-col gap-2 sm:flex-row">
          <Button
            variant="primary"
            className="flex-1"
            disabled={createSession.isPending}
            onClick={handleRetryWrong}
          >
            틀린 {wrongQuestions.length}문제 다시 풀기
          </Button>
          {!isReviewNotesDest && (
            <Button variant="secondary" className="flex-1" onClick={() => navigate('/review-notes')}>
              오답노트
            </Button>
          )}
          <Button variant="secondary" className="flex-1" onClick={onExit}>
            {returnLabel(returnTo)}
          </Button>
        </div>
      ) : (
        <Button variant="primary" fullWidth onClick={onExit}>
          {returnLabel(returnTo)}
        </Button>
      )}
      {retryError && <p className="mt-3 text-sm text-wrong">{retryError}</p>}
    </PageContainer>
  )
}

// 틀린이유 원탭 4버튼 (설계 §5.6, F36-⑤) — review_note_id로 PATCH 즉시 기록, 재탭 시 변경.
function WrongReasonButtons({
  reviewNoteId,
  updateReviewNote,
}: {
  reviewNoteId: number
  updateReviewNote: ReturnType<typeof useUpdateReviewNote>
}) {
  const [selected, setSelected] = useState<WrongReason | null>(null)

  function pick(reason: WrongReason) {
    const next = selected === reason ? null : reason
    setSelected(next)
    updateReviewNote.mutate({ id: reviewNoteId, wrong_reason: next })
  }

  return (
    <div className="mb-3">
      <p className="mb-1.5 text-xs font-medium text-muted">틀린 이유 (오답노트에 바로 기록)</p>
      <div className="flex flex-wrap gap-1.5">
        {WRONG_REASONS.map((reason) => (
          <button
            key={reason}
            type="button"
            onClick={() => pick(reason)}
            aria-pressed={selected === reason}
            className={`${COARSE_HIT} rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
              selected === reason
                ? 'border-accent bg-accent text-on-accent'
                : 'border-border bg-surface text-primary hover:bg-bg'
            }`}
          >
            {reason}
          </button>
        ))}
      </div>
    </div>
  )
}

function WrongQuestionRow({
  question,
  answer,
  updateReviewNote,
}: {
  question: QuizQuestion
  answer: QuizAnswerRecord
  updateReviewNote: ReturnType<typeof useUpdateReviewNote>
}) {
  const [note, setNote] = useState('')
  const [saved, setSaved] = useState(false)
  const reviewNoteId = answer.result.review_note_id

  return (
    <div className="rounded-lg border border-border bg-surface p-3">
      <p className="mb-1 truncate text-sm text-primary" title={question.title}>
        {question.title}
      </p>
      <p className="mb-2 text-xs text-muted">
        내 답: {formatAnswer(answer.my_answer)} · 정답: {formatAnswer(answer.result.answer)}
      </p>
      {reviewNoteId != null ? (
        <div className="flex gap-1.5">
          <input
            value={note}
            onChange={(e) => {
              setNote(e.target.value)
              setSaved(false)
            }}
            placeholder="오답노트 메모…"
            className="flex-1 rounded border border-border bg-bg px-2 py-1.5 text-xs text-primary outline-none focus:border-accent"
          />
          <Button
            variant="primary"
            size="sm"
            className="shrink-0"
            onClick={() =>
              updateReviewNote.mutate({ id: reviewNoteId, note }, { onSuccess: () => setSaved(true) })
            }
          >
            {saved ? '저장됨' : '저장'}
          </Button>
        </div>
      ) : (
        <p className="text-xs text-muted">오답노트 연결 없음</p>
      )}
    </div>
  )
}
