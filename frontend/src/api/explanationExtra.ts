import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { QueryClient } from '@tanstack/react-query'
import { api } from './client'
import { documentKeys } from './documents'
import { llmJobsKey } from './llm'
import type { ConvertJobStartResponse, DocumentDetail, ExplanationExtraJobResponse, LlmEngine } from './types'

const POLL_INTERVAL_MS = 2000

// 설계 §4.35(S59, F64) — 추가 해설. 잡 kind 'explain_extra' · 완료 시 워커가 그 자리에서
// documents.explanation_extra에 저장한다(apply 단계 없음 — 규약 B). api/explain.ts 전례.

// 표시값 캐시(규약 K) — 문서별 "최신으로 확인된 추가 해설"(string | null). 채점 결과처럼 화면
// state에 박제된 응답(attempts 결과 등)이 낡는 것을 막기 위해 생성 완료·삭제·재생성 교체 시 여기에
// 기록하고, ExplanationExtraPanel은 이 값이 있으면(undefined가 아니면) 응답 값보다 우선한다.
// 서버 조회 없음(enabled:false 쿼리로만 구독) — 캐시 키는 리소스 경로 관례를 따른다.
export const explanationExtraKey = (documentId: number) => ['explanation-extra', documentId] as const

export function writeExplanationExtraCache(qc: QueryClient, documentId: number, value: string | null) {
  qc.setQueryData<string | null>(explanationExtraKey(documentId), value)
}

// 문서 상세를 새로 조회해(staleTime 0) 서버의 추가 해설이 있으면 표시값 캐시에 기록하고 그 값을
// 돌려준다(없으면 null · 캐시 무변). 낡은 화면 state 때문에 생기는 막다른 상태 해소용 — 시작 409
// extra_exists · 잡 error 종료 · 잡 조회 404(만료)에서만 부른다(검토 반영).
export async function refreshExplanationExtraFromDocument(qc: QueryClient, documentId: number): Promise<string | null> {
  try {
    const doc = await qc.fetchQuery({
      queryKey: documentKeys.detail(documentId),
      queryFn: () => api.get<DocumentDetail>(`/documents/${documentId}`),
      staleTime: 0,
    })
    const value = doc.explanation_extra
    if (typeof value === 'string' && value.trim() !== '') {
      writeExplanationExtraCache(qc, documentId, value)
      return value
    }
  } catch {
    // 조회 실패 = 종전 오류 표시 유지.
  }
  return null
}

export function useExplanationExtraCache(documentId: number) {
  return useQuery<string | null>({
    queryKey: explanationExtraKey(documentId),
    // enabled:false라 호출되지 않는다 — setQueryData로만 채워진다.
    queryFn: () => null,
    enabled: false,
    staleTime: Infinity,
    // 같은 세션에서 이전 문제로 돌아갔을 때도 표시를 유지해야 하므로 GC하지 않는다(값은 문서당 수 KB).
    gcTime: Infinity,
  })
}

// 시작 — 202 {job_id}. 실패 코드(§4.35 ⑤): 422 explanation_required · 409 extra_exists ·
// 409 job_active(detail.job_id — 호출부가 그 잡을 이어받는다).
export function useStartExplanationExtra() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: ({
      documentId,
      engine,
      model,
      overwrite,
    }: {
      documentId: number
      engine?: LlmEngine
      model?: string
      overwrite?: boolean
    }) =>
      api.post<ConvertJobStartResponse>(`/documents/${documentId}/explanation-extra`, {
        engine,
        model,
        overwrite: overwrite || undefined,
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: llmJobsKey }),
  })
}

// GET .../explanation-extra/{job_id} 폴링 — 진행 중(running)일 때만 간격 폴링(useExplainJob 전례).
export function useExplanationExtraJob(documentId: number | null, jobId: string | null) {
  return useQuery({
    queryKey: ['documents', documentId ?? -1, 'explanation-extra', jobId ?? ''],
    queryFn: () => api.get<ExplanationExtraJobResponse>(`/documents/${documentId}/explanation-extra/${jobId}`),
    enabled: documentId != null && jobId != null,
    refetchInterval: (query) => (query.state.data?.status === 'running' ? POLL_INTERVAL_MS : false),
    retry: false,
  })
}

// DELETE — 204 멱등. 성공 시 표시값 캐시를 null로 기록 + 문서 상세 무효화.
export function useDeleteExplanationExtra() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: ({ documentId }: { documentId: number }) =>
      api.delete<void>(`/documents/${documentId}/explanation-extra`),
    onSuccess: (_data, variables) => {
      writeExplanationExtraCache(qc, variables.documentId, null)
      qc.invalidateQueries({ queryKey: documentKeys.detail(variables.documentId) })
    },
  })
}
