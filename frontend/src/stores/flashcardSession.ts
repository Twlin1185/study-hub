import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { DocumentType } from '../api/types'
import {
  flashcardSessionStorage,
  SESSION_KEYS,
  SESSION_PERSIST_VERSION,
  toPersistedFlashcard,
} from './sessionPersist'
import type { PersistedFlashcard } from './sessionPersist'

// 플래시카드 큐 항목 — srs/today 항목과 documents 목록 항목 모두에서 만들 수 있다.
// srs 큐 경로는 콘텐츠가 함께 오므로 embedded=true(별도 조회 불필요),
// 범위(category_id) 경로는 embedded=false로 documents/{id}를 조회한다.
export interface FlashcardCard {
  document_id: number
  doc_no: string
  type: DocumentType
  title: string
  embedded: boolean
  content?: string | null
  answer?: string | null
  explanation?: string | null
  // S59(api §4.35 ②) — srs 큐 경로의 추가 해설(flashcard 타입만 채워짐). 범위 경로는 documents/{id}.
  explanation_extra?: string | null
}

export type FlashcardStatus = 'idle' | 'active' | 'finished'

// 계획서 §10 q 매핑: 안다=4·모른다=1 (다른 값 임의 사용 금지).
export const FLASHCARD_Q_KNOW = 4
export const FLASHCARD_Q_DONT_KNOW = 1

// 미전송 판정(전송 지연 방식, 설계 §4.12·§5.7 F36-⑧). 항상 최대 1건 — 직전 판정만 undo 가능.
export interface PendingJudgment {
  document_id: number
  q: number
}

interface FlashcardSessionState {
  status: FlashcardStatus
  // stage-72 §2 F — 세션의 범위: category_id(범위 모드) 또는 null(큐 모드). 복원된 세션의 scope가
  // 현재 URL과 다르면 화면이 reset 뒤 새로 시작한다.
  scope: number | null
  cards: FlashcardCard[]
  index: number
  flipped: boolean
  // document_id -> q (4=안다 / 1=모른다)
  results: Record<number, number>
  // 아직 서버에 확정 전송하지 않은 직전 판정(undo 대상). null이면 되돌릴 판정 없음.
  pending: PendingJudgment | null
  // stage-72 §2 G — 런타임 전용(저장 안 함): 저장소에서 복원된 active 세션이면 참. start·flip·
  // setFlipped·grade·undo·reset에서 거짓 — "이어서 엽니다" 안내 1줄을 첫 동작에 지우는 신호.
  restored: boolean

  start: (cards: FlashcardCard[], scope: number | null) => void
  flip: () => void
  setFlipped: (v: boolean) => void
  // 현재 카드에 판정(q)을 기록하고 다음 카드로 넘어간다. 마지막이면 finished.
  // pending을 새 판정으로 교체한다 — 이전 pending 확정 전송은 호출부 책임(grade 호출 전에 flush).
  grade: (q: number) => void
  // 직전 판정을 되돌린다(미전송이므로 서버 롤백 불필요) — 해당 카드로 복귀, 결과·pending 제거.
  undo: () => void
  // [S73] §2 A — 미전송 판정을 읽고 비운다(동기 1회). 어느 경로가 먼저 돌든 판정 1건은 1번만 전송된다.
  // results·index·status는 건드리지 않는다(persist가 set 때 저장 → 저장소 pending도 즉시 null).
  takePending: () => PendingJudgment | null
  reset: () => void
}

const initialState = {
  status: 'idle' as FlashcardStatus,
  scope: null as number | null,
  cards: [] as FlashcardCard[],
  index: 0,
  flipped: false,
  results: {} as Record<number, number>,
  pending: null as PendingJudgment | null,
  restored: false,
}

// 설계 §7: flashcardSession은 지정된 zustand 로컬 스토어 3개 중 하나.
// stage-72 §2 — sessionStorage(`study-hub:session:flashcard`)에 persist: 새로고침·탭 폐기 뒤 복원한다
// (복원 = 앞면 · flipped 미저장 · pending 저장 → 복원 뒤 다음 판정·이탈에서 종전 경로로 전송).
export const useFlashcardSessionStore = create<FlashcardSessionState>()(
  persist(
    (set, get) => ({
  ...initialState,

  start: (cards, scope) => set({ ...initialState, status: 'active', cards, scope }),

  flip: () => set((s) => ({ flipped: !s.flipped, restored: false })),

  setFlipped: (v) => set({ flipped: v, restored: false }),

  grade: (q) => {
    const { cards, index, results } = get()
    const card = cards[index]
    if (!card) return
    const nextResults = { ...results, [card.document_id]: q }
    const pending: PendingJudgment = { document_id: card.document_id, q }
    if (index + 1 >= cards.length) {
      set({ results: nextResults, status: 'finished', flipped: false, pending, restored: false })
    } else {
      set({ results: nextResults, index: index + 1, flipped: false, pending, restored: false })
    }
  },

  undo: () => {
    const { cards, index, results, status, pending } = get()
    if (!pending) return
    // 판정한 카드 인덱스: 마지막(finished)은 현재 index, 그 외엔 직전(index-1).
    const judgedIndex = status === 'finished' ? index : index - 1
    if (judgedIndex < 0) return
    const nextResults = { ...results }
    const card = cards[judgedIndex]
    if (card) delete nextResults[card.document_id]
    set({ index: judgedIndex, results: nextResults, flipped: false, status: 'active', pending: null, restored: false })
  },

  takePending: () => {
    const p = get().pending
    if (p) set({ pending: null })
    return p
  },

  reset: () => set({ ...initialState }),
    }),
    {
      name: SESSION_KEYS.flashcard,
      version: SESSION_PERSIST_VERSION,
      storage: flashcardSessionStorage,
      partialize: (s): PersistedFlashcard => toPersistedFlashcard(s),
      merge: (persisted, current) => {
        const p = persisted as PersistedFlashcard | undefined
        if (!p || p.status === 'idle') return current
        return {
          ...current,
          status: p.status,
          scope: p.scope,
          cards: p.cards,
          index: p.index,
          results: p.results,
          pending: p.pending,
          flipped: false,
          restored: p.status === 'active',
        }
      },
    },
  ),
)

// [S73] §2 B — 세션 종료 헬퍼: 꺼내기 → 전송 → reset 순서 고정. 세션을 끝내는 모든 경로(페이지 언마운트·
// 범위 불일치·완료 화면 leaveTo·진행 화면 [종료])가 이것을 쓴다. 전송은 주입(React·api import 0 — Node 검증용).
export function endFlashcardSession(send: (p: PendingJudgment) => void): void {
  const store = useFlashcardSessionStore.getState()
  const p = store.takePending()
  if (p) send(p)
  store.reset()
}

// [S73] §2 C — 페이지 언마운트 정리는 한 틱 지연 + 재마운트 시 취소. StrictMode(dev) 합성 언마운트는 같은
// 커밋 안에서 setup이 다시 돌아 예약이 곧바로 취소되고(세션·미전송 판정 보존), 실제 언마운트만 다음 틱에 실행된다.
// 모듈 변수 타이머 1개 — 새 페이지 인스턴스의 마운트도 이전 인스턴스의 예약을 취소할 수 있게.
let leaveTimer: number | null = null

export function scheduleFlashcardLeave(run: () => void): void {
  cancelFlashcardLeave()
  leaveTimer = window.setTimeout(() => {
    leaveTimer = null
    run()
  }, 0)
}

export function cancelFlashcardLeave(): void {
  if (leaveTimer != null) {
    window.clearTimeout(leaveTimer)
    leaveTimer = null
  }
}
