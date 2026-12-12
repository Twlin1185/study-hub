import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import { categoryKeys } from './categories'
import { documentKeys } from './documents'
import { settingsKeys } from './settings'
import type {
  ImportCommitRequest,
  ImportCommitResult,
  ImportExamContextRequest,
  ImportPreviewResponse,
} from './types'

export interface ImportPreviewInput {
  jsonFile: File
  sourceFile?: File | null
}

// 설계 §4.3: multipart로 JSON 파일 업로드(+ 선택적 원본 파일 source_file).
// JSON 파일의 필드명은 명세에 명시되어 있지 않아 'file'로 가정 — 최종 보고 참고.
export function useImportPreview() {
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: ({ jsonFile, sourceFile }: ImportPreviewInput) => {
      const form = new FormData()
      form.append('file', jsonFile)
      if (sourceFile) form.append('source_file', sourceFile)
      return api.postForm<ImportPreviewResponse>('/import/preview', form)
    },
  })
}

// stage-63(api §4.36 ④) — 미리보기 시험 정보 입력. 서버가 식별·제목·중복 판정을 다시 계산한
// ImportPreviewResponse(같은 preview_id · index 불변)를 돌려준다. 회차를 기억하면 설정(exam.profiles)이
// 바뀔 수 있어 설정 캐시를 무효화한다.
export function useApplyExamContext(previewId: string) {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: (body: ImportExamContextRequest) =>
      api.post<ImportPreviewResponse>(`/import/preview/${encodeURIComponent(previewId)}/exam-context`, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: settingsKeys.all }),
  })
}

export function useImportCommit() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: (body: ImportCommitRequest) => api.post<ImportCommitResult>('/import/commit', body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: documentKeys.all })
      qc.invalidateQueries({ queryKey: categoryKeys.tree })
      qc.invalidateQueries({ queryKey: ['tags'] })
      // stage-56 — 커밋 훅이 서버 run을 committed로 전이시키므로 반입 건 목록을 새로 읽는다.
      qc.invalidateQueries({ queryKey: ['import', 'runs'] })
    },
  })
}

// stage-42(B2-2, §4.3) — 분할 조각 미리보기 병합. 각 조각의 정규화 문서를 주어진 순서로 연결한
// 새 preview(항목 재인덱스·경고 승계·보존 O)를 돌려준다 — 응답 모양은 GET preview와 동일
// (ImportPreviewResponse). 원 조각 preview는 삭제되지 않는다(TTL 자연 만료). 누락·만료 preview_id는
// 404(RunCard가 인라인 에러로 표시).
export function useMergePreviews() {
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: (previewIds: string[]) =>
      api.post<ImportPreviewResponse>('/import/preview/merge', { preview_ids: previewIds }),
  })
}
