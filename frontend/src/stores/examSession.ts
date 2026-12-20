import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { DocumentType, ExamCut, ExamOrder, ExamSubjectSession, ExamSubmitResponse } from '../api/types'
import { examSessionStorage, SESSION_KEYS, SESSION_PERSIST_VERSION, toPersistedExam } from './sessionPersist'
import type { PersistedExam } from './sessionPersist'

// 모의고사 문항 1개(과목 컨텍스트 포함) — subjects[].items를 과목 순서 그대로 평탄화한다.
// 네비게이터가 과목 구간을 subjectsMeta의 count로 순서대로 잘라 표시하므로(설계 §5.12),
// 평탄화 시 과목 순서를 뒤섞지 않는다.
export interface ExamFlatItem {
  document_id: number
  doc_no: string
  type: DocumentType
  title: string
  content: string | null
  choices: string[] | null
  difficulty: number | null
  subject_category_id: number
  subject_name: string
}

export interface ExamSubjectMeta {
  category_id: number
  name: string
  count: number
}

export type ExamSessionStatus = 'idle' | 'active' | 'finished'

export const DEFAULT_CUT: Required<ExamCut> = { subject_min: 40, pass_avg: 60 }

interface ExamSessionState {
  status: ExamSessionStatus
  items: ExamFlatItem[]
  subjectsMeta: ExamSubjectMeta[]
  currentIndex: number
  // key = document_id, 값이 있으면 응답한 것(미응답은 키 자체가 없음)
  answers: Record<number, string>
  cut: ExamCut
  timeLimitMinutes: number
  order: ExamOrder
  startedAt: number | null
  deadlineAt: number | null
  finishedAt: number | null
  report: ExamSubmitResponse | null
  // S19(§4.21·§7) — applied 컨텍스트(신규 스토어 없음, 기존 examSession 확장). applied=true면
  // 제출을 applied-exam/submit으로 분기하고, 리포트에 "AI 생성 모의고사" 배지·근거 링크(basis)를
  // 렌더한다. appliedRunCategoryId는 이 세션이 속한 격리 런 분류 id(참고용 — 제출 자체는 서버가
  // 검증, 프론트는 분기 신호로만 사용).
  applied: boolean
  appliedRunCategoryId: number | null
  // stage-72 §2 G — 런타임 전용(저장 안 함): 저장소에서 복원된 active 세션이면 참. start·setAnswer·goTo·
  // submitted·reset에서 거짓 — "이어서 엽니다" 안내 1줄을 첫 동작에 지우는 신호.
  restored: boolean

  start: (
    subjects: ExamSubjectSession[],
    timeLimitMinutes: number,
    cut: ExamCut,
    order: ExamOrder,
    applied?: boolean,
    appliedRunCategoryId?: number | null,
  ) => void
  setAnswer: (documentId: number, value: string) => void
  goTo: (index: number) => void
  submitted: (report: ExamSubmitResponse) => void
  reset: () => void
  clearRestored: () => void
}

const initialState = {
  status: 'idle' as ExamSessionStatus,
  items: [] as ExamFlatItem[],
  subjectsMeta: [] as ExamSubjectMeta[],
  currentIndex: 0,
  answers: {} as Record<number, string>,
  cut: DEFAULT_CUT,
  timeLimitMinutes: 0,
  order: 'random' as ExamOrder,
  startedAt: null as number | null,
  deadlineAt: null as number | null,
  finishedAt: null as number | null,
  report: null as ExamSubmitResponse | null,
  applied: false,
  appliedRunCategoryId: null as number | null,
  restored: false,
}

// 설계 §7 — zustand examSession(문항·답안·카운트다운·리포트). 제출 전엔 전부 로컬(서버는 무상태,
// §4.14). stage-72 §2 — sessionStorage(`study-hub:session:exam`)에 persist: 새로고침·탭 폐기 뒤 복원한다
// (탭을 닫으면 소멸 · 마감 시각은 절대 시각 그대로 — 자리를 비워도 시간은 흐른다). 저장은
// sessionPersist.ts의 화이트리스트 변환만, 복원 실패·버전 불일치는 폐기. 화면의 beforeunload·라우터
// 가드는 그대로(탭 닫기 경고).
export const useExamSessionStore = create<ExamSessionState>()(
  persist(
    (set, get) => ({
  ...initialState,

  start: (subjects, timeLimitMinutes, cut, order, applied = false, appliedRunCategoryId = null) => {
    const items: ExamFlatItem[] = subjects.flatMap((s) =>
      s.items.map((q) => ({
        document_id: q.document_id,
        doc_no: q.doc_no,
        type: q.type,
        title: q.title,
        content: q.content,
        choices: q.choices,
        difficulty: q.difficulty,
        subject_category_id: s.category_id,
        subject_name: s.name,
      })),
    )
    const subjectsMeta: ExamSubjectMeta[] = subjects.map((s) => ({
      category_id: s.category_id,
      name: s.name,
      count: s.items.length,
    }))
    const now = Date.now()
    set({
      ...initialState,
      status: 'active',
      items,
      subjectsMeta,
      cut,
      timeLimitMinutes,
      order,
      startedAt: now,
      deadlineAt: now + timeLimitMinutes * 60_000,
      applied,
      appliedRunCategoryId,
    })
  },

  setAnswer: (documentId, value) =>
    set((state) => ({ answers: { ...state.answers, [documentId]: value }, restored: false })),

  goTo: (index) => {
    const { items } = get()
    if (index < 0 || index >= items.length) return
    set({ currentIndex: index, restored: false })
  },

  submitted: (report) => set({ status: 'finished', finishedAt: Date.now(), report, restored: false }),

  reset: () => set({ ...initialState }),

  clearRestored: () => {
    if (get().restored) set({ restored: false })
  },
    }),
    {
      name: SESSION_KEYS.exam,
      version: SESSION_PERSIST_VERSION,
      storage: examSessionStorage,
      partialize: (s): PersistedExam => toPersistedExam(s),
      merge: (persisted, current) => {
        const p = persisted as PersistedExam | undefined
        if (!p || p.status === 'idle') return current
        return {
          ...current,
          status: p.status,
          items: p.items,
          subjectsMeta: p.subjectsMeta,
          currentIndex: p.currentIndex,
          answers: p.answers,
          cut: p.cut,
          timeLimitMinutes: p.timeLimitMinutes,
          order: p.order,
          startedAt: p.startedAt,
          deadlineAt: p.deadlineAt,
          finishedAt: p.finishedAt,
          report: p.report,
          applied: p.applied,
          appliedRunCategoryId: p.appliedRunCategoryId,
          restored: p.status === 'active',
        }
      },
    },
  ),
)
