import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { AttemptResponse, QuizMode, QuizQuestion } from '../api/types'
import {
  quizSessionStorage,
  sanitizeReturnTo,
  SESSION_KEYS,
  SESSION_PERSIST_VERSION,
  toPersistedQuiz,
} from './sessionPersist'
import type { PersistedQuiz } from './sessionPersist'

export interface QuizAnswerRecord {
  my_answer: string
  time_spent: number
  result: AttemptResponse
}

export type QuizSessionStatus = 'idle' | 'active' | 'finished'

interface QuizSessionState {
  status: QuizSessionStatus
  mode: QuizMode | null
  categoryId: number | null
  // stage-72 §2 I — 종료 목적지(출발 경로). sanitizeReturnTo를 통과한 값만 들어온다(저장 대상).
  // 값의 사용(종료 버튼)·호출부 전달은 PR-C.
  returnTo: string | null
  questions: QuizQuestion[]
  currentIndex: number
  // key = document_id
  answers: Record<number, QuizAnswerRecord>
  cardShownAt: number | null
  startedAt: number | null
  finishedAt: number | null
  // stage-72 §2 G — 런타임 전용(저장 안 함): 저장소에서 복원된 active 세션이면 참. start()와 상태를
  // 바꾸는 액션에서 거짓 — 화면의 "이어서 엽니다" 안내 1줄을 첫 동작에 지우는 신호.
  restored: boolean

  start: (questions: QuizQuestion[], mode: QuizMode, categoryId: number | null, returnTo?: string | null) => void
  recordAnswer: (documentId: number, myAnswer: string, timeSpent: number, result: AttemptResponse) => void
  goNext: () => void
  finish: () => void
  reset: () => void
  clearRestored: () => void
}

const initialState = {
  status: 'idle' as QuizSessionStatus,
  mode: null as QuizMode | null,
  categoryId: null as number | null,
  returnTo: null as string | null,
  questions: [] as QuizQuestion[],
  currentIndex: 0,
  answers: {} as Record<number, QuizAnswerRecord>,
  cardShownAt: null as number | null,
  startedAt: null as number | null,
  finishedAt: null as number | null,
  restored: false,
}

// 설계 §7: 퀴즈 세션(문항·답안·타이머)은 zustand 로컬 상태. 문항별 time_spent는
// "카드 표시~제출" 구간이므로 cardShownAt을 기준으로 계산한다 (설계 §5.6).
// stage-72 §2 — sessionStorage(`study-hub:session:quiz`)에 persist: 새로고침·탭 폐기 뒤 복원한다.
// 저장은 sessionPersist.ts의 화이트리스트 변환만(채점 전 정답·해설 0), 복원 실패·버전 불일치는 폐기.
// cardShownAt은 저장하지 않고 복원 시각으로 재설정한다(자리 비운 시간이 time_spent 통계에 섞이지 않게).
export const useQuizSessionStore = create<QuizSessionState>()(
  persist(
    (set, get) => ({
      ...initialState,

      start: (questions, mode, categoryId, returnTo = null) =>
        set({
          ...initialState,
          status: 'active',
          mode,
          categoryId,
          returnTo: sanitizeReturnTo(returnTo),
          questions,
          startedAt: Date.now(),
          cardShownAt: Date.now(),
        }),

      recordAnswer: (documentId, myAnswer, timeSpent, result) =>
        set((state) => ({
          answers: { ...state.answers, [documentId]: { my_answer: myAnswer, time_spent: timeSpent, result } },
          restored: false,
        })),

      goNext: () => {
        const { currentIndex, questions } = get()
        if (currentIndex + 1 >= questions.length) {
          set({ status: 'finished', finishedAt: Date.now(), restored: false })
        } else {
          set({ currentIndex: currentIndex + 1, cardShownAt: Date.now(), restored: false })
        }
      },

      finish: () => set({ status: 'finished', finishedAt: Date.now(), restored: false }),

      reset: () => set({ ...initialState }),

      clearRestored: () => {
        if (get().restored) set({ restored: false })
      },
    }),
    {
      name: SESSION_KEYS.quiz,
      version: SESSION_PERSIST_VERSION,
      storage: quizSessionStorage,
      partialize: (s): PersistedQuiz => toPersistedQuiz(s),
      merge: (persisted, current) => {
        const p = persisted as PersistedQuiz | undefined
        if (!p || p.status === 'idle') return current
        return {
          ...current,
          status: p.status,
          mode: p.mode,
          categoryId: p.categoryId,
          returnTo: p.returnTo,
          questions: p.questions,
          currentIndex: p.currentIndex,
          answers: p.answers,
          startedAt: p.startedAt,
          finishedAt: p.finishedAt,
          cardShownAt: p.status === 'active' ? Date.now() : null,
          restored: p.status === 'active',
        }
      },
    },
  ),
)
