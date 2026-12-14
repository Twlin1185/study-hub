// 문서 상호참조 — 임베드 해석 API (설계 §4.19 ③, S17/F43).
//
// POST /api/documents/resolve-embeds — 본문 전용 배치 조회(읽기 전용).
// **answer·explanation 필드는 응답 스키마에 존재하지 않는다**(필터링이 아니라 부재 — 불변 규칙 1).
// 이 모듈은 TanStack Query를 쓰지 않는다: 설계 §4.19가 "열람 컴포넌트 수명 동안의 메모리 캐시,
// 전역 영속 캐시 금지"를 확정했기 때문이다(캐시는 components/markdown/embedResolver.ts).
import { api } from './client'
import type { components, DocumentType } from './types'

// 요청 상한 — 중복 제거 후 50개 (§4.19 ③). 초과분은 여러 배치로 나눠 보낸다.
export const RESOLVE_EMBEDS_MAX = 50

// 생성 별칭(stage-77 F-12) — 서버 응답 계약 그대로, type만 DocumentType으로 좁힌다(ⓓ · DRIFT-47).
// found=false면 title·type·content·is_active·id는 null. 삭제 문서(is_active=false)는 title만 오고 content=null.
// 문서 내부 PK(id)는 found=true면 항상 제공(설계 §4.19 ③ 보완, 2026-08-02 — 삭제 문서 포함).
export type EmbedResolveItem = Omit<components['schemas']['EmbedResolveItem'], 'type'> & { type: DocumentType | null } // DRIFT-47 ⓓ


interface ResolveEmbedsResponse {
  items: EmbedResolveItem[]
}

// 중복 제거 + 50개 단위 분할 배치. 호출자는 한 번에 필요한 doc_no를 모아서 넘긴다.
export async function resolveEmbeds(docNos: string[]): Promise<EmbedResolveItem[]> {
  const unique = Array.from(new Set(docNos.filter(Boolean)))
  const out: EmbedResolveItem[] = []
  for (let i = 0; i < unique.length; i += RESOLVE_EMBEDS_MAX) {
    const chunk = unique.slice(i, i + RESOLVE_EMBEDS_MAX)
    const res = await api.post<ResolveEmbedsResponse>('/documents/resolve-embeds', { doc_nos: chunk })
    out.push(...(res?.items ?? []))
  }
  return out
}
