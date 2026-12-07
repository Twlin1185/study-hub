import type { LlmJobItem, LlmJobKind, LlmJobRef } from '../api/types'

// 설계 §4.24 ⓓ(S22, F48) — kind→ref→화면 매핑 "상수 1곳". JobCenterPanel의 [화면으로 이동]과
// 재진입 복원 훅이 같은 표를 근거로 삼는다(개별 구현 금지). 모르는(미래) kind는 여기 없으므로
// jobCenterRoute()가 null을 반환해 호출부가 링크를 렌더하지 않는다(전방 호환 — alternatives 관례).
//
// convert·fetch·answer_key·applied_exam·improve_proposal·improve_regression은 화면 자체가
// 고정 라우트라 ref 없이도 이동 가능하다(그 화면 안에서 복원 훅·기존 localStorage가 구체 잡을
// 다시 찾는다). regenerate·explain만 문서별 화면이라 ref.document_id가 있어야 이동할 수 있다.
const JOB_KIND_ROUTES: Partial<Record<LlmJobKind, (ref: LlmJobRef) => string | null>> = {
  convert: () => '/import',
  fetch: () => '/import',
  // S70(§4.37) — 세션 의존 4종은 서버 재시작 뒤 ref id가 null이다 → 이동처 없음(링크 미렌더).
  answer_key: (ref) => (ref.key_id != null ? '/import?mode=answer_key' : null),
  regenerate: (ref) => (ref.document_id != null ? `/docs/${ref.document_id}` : null),
  explain: (ref) => (ref.document_id != null ? `/docs/${ref.document_id}` : null),
  // S59(§4.35 ③) — 추가 해설 잡은 해설 표면 어디서든 시작되지만 이동처는 문서 상세 1곳.
  explain_extra: (ref) => (ref.document_id != null ? `/docs/${ref.document_id}` : null),
  applied_exam: (ref) => (ref.gen_id != null ? '/exam?mode=applied' : null),
  improve_proposal: (ref) => (ref.gen_id != null ? '/suggestions?tab=improve' : null),
  improve_regression: (ref) => (ref.reg_id != null ? '/suggestions?tab=improve' : null),
  // S23(§4.25, F49) — split_id가 있으면 딥링크로 곧장 붙이고(위저드가 GET으로 상태를 이어
  // 받는다), 없어도 answer_key와 같은 kind-only 복원 관례로 화면은 연다(위저드 내부
  // useJobRecovery가 kind만으로 매칭해 splitId를 스스로 찾는다).
  split_analyze: (ref) =>
    ref.split_id
      ? `/import?mode=split_import&split_id=${encodeURIComponent(ref.split_id)}`
      : '/import?mode=split_import',
}

// stage-56(F-4, 설계 §5.9 [S56] E) — 항목에 run_id가 있으면 반입 계열 4종은 전부 반입 건 딥링크로
// 간다(/import?run=). run_id가 없으면(레거시 잡 호환) 아래 표의 현행 라우트.
const RUN_LINK_KINDS: ReadonlySet<LlmJobKind> = new Set<LlmJobKind>(['convert', 'fetch', 'split_analyze', 'answer_key'])

export function jobCenterRoute(item: Pick<LlmJobItem, 'kind' | 'ref' | 'run_id'>): string | null {
  if (item.run_id != null && RUN_LINK_KINDS.has(item.kind)) return `/import?run=${item.run_id}`
  const fn = JOB_KIND_ROUTES[item.kind]
  if (!fn) return null
  return fn(item.ref ?? {})
}
