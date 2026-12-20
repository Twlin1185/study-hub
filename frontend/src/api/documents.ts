import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, ApiError, type Paginated } from './client'
import { categoryKeys } from './categories'
import type {
  DocumentBatchResponse,
  DocumentBulkRequest,
  DocumentBulkResult,
  DocumentDetail,
  DocumentListFilters,
  DocumentListItem,
  DocumentStyle,
  DocumentType,
  RelationType,
} from './types'
import { errMsg } from '../utils/errMsg'
import type { MutationErrorOpts } from './queryClient'

export const documentKeys = {
  all: ['documents'] as const,
  list: (filters: DocumentListFilters) => ['documents', 'list', filters] as const,
  detail: (id: number) => ['documents', 'detail', id] as const,
}

// 일괄 작업 실패 폴백 문구 — 규약 I "폴백 1곳" 단일 출처(S50 관례). ApiError는 서버 message 그대로.
const BULK_DOCUMENTS_FALLBACK_MESSAGE = '일괄 작업에 실패했습니다.'

function buildQuery(filters: DocumentListFilters): string {
  const params = new URLSearchParams()
  if (filters.category_id != null) params.set('category_id', String(filters.category_id))
  if (filters.deep) params.set('deep', '1')
  if (filters.type) params.set('type', filters.type)
  if (filters.tag) params.set('tag', filters.tag)
  if (filters.orphan) params.set('orphan', '1')
  if (filters.bookmarked) params.set('bookmarked', '1')
  params.set('page', String(filters.page ?? 1))
  params.set('size', String(filters.size ?? 50))
  return params.toString()
}

export function useDocuments(filters: DocumentListFilters) {
  return useQuery({
    queryKey: documentKeys.list(filters),
    queryFn: () => api.get<Paginated<DocumentListItem>>(`/documents?${buildQuery(filters)}`),
  })
}

export function useDocument(id: number | null) {
  return useQuery({
    queryKey: documentKeys.detail(id ?? -1),
    queryFn: () => api.get<DocumentDetail>(`/documents/${id}`),
    enabled: id != null,
  })
}

export interface CreateDocumentInput {
  type: DocumentType
  title: string
  content?: string | null
  choices?: string[] | null
  answer?: string | null
  explanation?: string | null
  difficulty?: number | null
  category_id?: number | null
}

export interface CreateDocumentResult {
  document: DocumentDetail
  linkError?: string
}

// 설계 §4.2: POST /documents는 category_id를 받지 않는다 (백엔드 DocumentCreate 스키마에 없음).
// 분류 자동 연결은 생성 성공 후 POST /documents/{id}/links를 체이닝해서 구현한다.
export function useCreateDocument() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: async ({ category_id, ...body }: CreateDocumentInput): Promise<CreateDocumentResult> => {
      const document = await api.post<DocumentDetail>('/documents', body)
      if (category_id != null) {
        try {
          await api.post<void>(`/documents/${document.id}/links`, { category_id })
        } catch (e) {
          return {
            document,
            linkError: errMsg(e, '분류 연결에 실패했습니다.'),
          }
        }
      }
      return { document }
    },
    onSuccess: (result) => {
      // 문서는 생성되었으므로 목록은 항상 갱신. 트리(doc_count)는 연결이 실제로 성공했을 때만 갱신.
      qc.invalidateQueries({ queryKey: documentKeys.all })
      if (!result.linkError) {
        qc.invalidateQueries({ queryKey: categoryKeys.tree })
      }
    },
  })
}

export interface UpdateDocumentInput {
  id: number
  title?: string
  content?: string | null
  choices?: string[] | null
  answer?: string | null
  explanation?: string | null
  difficulty?: number | null
  // S28(F53 ①, 설계 §4.26 ①) — 부분 지정 허용, null = 전체 해제.
  style?: DocumentStyle | null
}

export function useUpdateDocument() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: ({ id, ...body }: UpdateDocumentInput) =>
      api.patch<DocumentDetail>(`/documents/${id}`, body),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: documentKeys.detail(variables.id) })
      qc.invalidateQueries({ queryKey: documentKeys.all })
    },
  })
}

export function useDeleteDocument(opts?: MutationErrorOpts) {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: opts?.errorSurface, errorTitle: '문서를 삭제하지 못했습니다' },
    mutationFn: (id: number) => api.delete<void>(`/documents/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: documentKeys.all })
      qc.invalidateQueries({ queryKey: categoryKeys.tree })
    },
  })
}

// S52(§4.32, F61) — 휴지통(/trash) 문서 탭 [복원]. 멱등(이미 활성 상태여도 200).
export function useRestoreDocument() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: (id: number) => api.post<DocumentDetail>(`/documents/${id}/restore`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: documentKeys.all })
      qc.invalidateQueries({ queryKey: categoryKeys.tree })
      // 휴지통(/trash) 문서 탭 목록도 함께 무효화 — 복원 후 행이 남아있지 않도록(검토 지적).
      qc.invalidateQueries({ queryKey: ['trash'] })
    },
  })
}

export function useSetDocumentTags() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorTitle: '태그를 저장하지 못했습니다' },
    mutationFn: ({ id, tags }: { id: number; tags: string[] }) =>
      api.put<DocumentDetail>(`/documents/${id}/tags`, { tags }),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: documentKeys.detail(variables.id) })
      qc.invalidateQueries({ queryKey: documentKeys.all })
      qc.invalidateQueries({ queryKey: ['tags'] })
    },
  })
}

export interface LinkDocumentInput {
  id: number
  category_id: number
  local_note?: string
  sort_order?: number
}

export function useLinkDocument(opts?: MutationErrorOpts) {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: opts?.errorSurface, errorTitle: '분류에 연결하지 못했습니다' },
    mutationFn: ({ id, ...body }: LinkDocumentInput) =>
      api.post<void>(`/documents/${id}/links`, body),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: documentKeys.detail(variables.id) })
      qc.invalidateQueries({ queryKey: documentKeys.all })
      qc.invalidateQueries({ queryKey: categoryKeys.tree })
    },
  })
}

export function useUnlinkDocument() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorTitle: '분류 연결을 해제하지 못했습니다' },
    mutationFn: ({ id, categoryId }: { id: number; categoryId: number }) =>
      api.delete<void>(`/documents/${id}/links/${categoryId}`),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: documentKeys.detail(variables.id) })
      qc.invalidateQueries({ queryKey: documentKeys.all })
      qc.invalidateQueries({ queryKey: categoryKeys.tree })
    },
  })
}

// ---- 관계 Relations (설계 §4.2, F24) ----

export function useAddRelation() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: ({ id, toDocumentId, relation }: { id: number; toDocumentId: number; relation: RelationType }) =>
      api.post<DocumentDetail>(`/documents/${id}/relations`, { to_document_id: toDocumentId, relation }),
    onSuccess: (data, variables) => {
      qc.setQueryData(documentKeys.detail(variables.id), data)
    },
  })
}

export function useDeleteRelation() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorTitle: '관련 문서 연결을 해제하지 못했습니다' },
    mutationFn: ({ id, toDocumentId }: { id: number; toDocumentId: number }) =>
      api.delete<void>(`/documents/${id}/relations/${toDocumentId}`),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: documentKeys.detail(variables.id) })
    },
  })
}

// ---- 북마크 (설계 §4.2, F29 — 낙관적 업데이트 대상) ----

interface ToggleBookmarkContext {
  previousDetail?: DocumentDetail
}

// PUT/DELETE .../bookmark는 갱신된 DocumentDetail을 반환한다(백엔드 routers/documents.py 대조 완료).
export function useToggleBookmark() {
  const qc = useQueryClient()
  return useMutation<DocumentDetail, unknown, { id: number; bookmarked: boolean }, ToggleBookmarkContext>({
    meta: { errorTitle: '북마크를 저장하지 못했습니다' },
    mutationFn: ({ id, bookmarked }) =>
      bookmarked ? api.put<DocumentDetail>(`/documents/${id}/bookmark`) : api.delete<DocumentDetail>(`/documents/${id}/bookmark`),
    onMutate: async ({ id, bookmarked }) => {
      await qc.cancelQueries({ queryKey: documentKeys.all })
      const previousDetail = qc.getQueryData<DocumentDetail>(documentKeys.detail(id))

      qc.getQueryCache()
        .findAll({ queryKey: ['documents', 'list'] })
        .forEach((query) => {
          qc.setQueryData<Paginated<DocumentListItem>>(query.queryKey, (old) =>
            old ? { ...old, items: old.items.map((d) => (d.id === id ? { ...d, bookmarked } : d)) } : old,
          )
        })

      if (previousDetail) {
        qc.setQueryData<DocumentDetail>(documentKeys.detail(id), { ...previousDetail, bookmarked })
      }

      return { previousDetail }
    },
    onError: (_err, variables, context) => {
      if (context?.previousDetail) {
        qc.setQueryData(documentKeys.detail(variables.id), context.previousDetail)
      }
      qc.invalidateQueries({ queryKey: documentKeys.all })
    },
    onSuccess: (data, variables) => {
      // 서버가 돌려준 최신 DocumentDetail을 그대로 반영해 재요청 없이 정확한 상태를 유지한다.
      qc.setQueryData(documentKeys.detail(variables.id), data)
    },
    onSettled: () => {
      qc.invalidateQueries({ queryKey: documentKeys.all })
    },
  })
}

// ---- 일괄 작업 (설계 §4.31, S51 — FB-25) ----
// 탐색 다중 선택 툴바 + 문서 상세 [이동] 공용. invalidate 범위 = 단건 link/unlink 훅과 동일
// (documents.all + categories.tree — all 접두가 detail도 덮는다).
export function useBulkDocuments() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: async (body: DocumentBulkRequest) => {
      try {
        return await api.post<DocumentBulkResult>('/documents/bulk', body)
      } catch (e) {
        if (e instanceof ApiError) throw e
        throw new Error(BULK_DOCUMENTS_FALLBACK_MESSAGE)
      }
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: documentKeys.all })
      qc.invalidateQueries({ queryKey: categoryKeys.tree })
    },
  })
}

// ---- 다건 조회 (설계 §4.2, 인쇄 뷰용) ----

// stage-79 §2 D — ids는 URL에 실리고 서버는 문서마다 상세 조회를 하므로 200건씩 나눠 차례로(동시 1) 조회해
// 합친다. 중복 제거·오름차순. 0건이면 요청 0 · 200건 이하면 요청 1회(종전과 같음) · 중간 청크 실패 = 전체 실패.
export const DOCUMENTS_BATCH_CHUNK = 200

export async function fetchDocumentsBatch(ids: number[]): Promise<DocumentBatchResponse> {
  const unique = [...new Set(ids)].sort((a, b) => a - b)
  const out: DocumentBatchResponse = []
  for (let i = 0; i < unique.length; i += DOCUMENTS_BATCH_CHUNK) {
    const chunk = unique.slice(i, i + DOCUMENTS_BATCH_CHUNK)
    out.push(...(await api.get<DocumentBatchResponse>(`/documents/batch?ids=${chunk.join(',')}`)))
  }
  return out
}

export function useDocumentsBatch(ids: number[]) {
  const key = [...ids].sort((a, b) => a - b).join(',')
  return useQuery({
    queryKey: ['documents', 'batch', key],
    queryFn: () => fetchDocumentsBatch(ids),
    enabled: ids.length > 0,
  })
}
