import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import { documentKeys } from './documents'
import { settingsKeys } from './settings'
import type {
  TitleCleanupApplyRequest,
  TitleCleanupApplyResult,
  TitleCleanupPreview,
  TitleCleanupRequest,
} from './types'

// stage-63(api §4.36 ④ · 규약 K) — 기존 기출 제목 정리. 미리보기는 변경 0(순수 조회)이라 mutation 형태로
// 호출만 한다(요청 본문이 크고 캐시 대상이 아님). 적용은 서버가 다시 계산해 expected_ready가 다르면 409
// (detail.reason = "stale_preview").
export function useTitleCleanupPreview() {
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: (body: TitleCleanupRequest) =>
      api.post<TitleCleanupPreview>('/documents/title-cleanup/preview', body),
  })
}

export function useTitleCleanupApply() {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: 'local' },
    mutationFn: (body: TitleCleanupApplyRequest) =>
      api.post<TitleCleanupApplyResult>('/documents/title-cleanup/apply', body),
    onSuccess: () => {
      // 제목·exam_ref가 바뀌므로 문서 목록·상세·검색을 새로 읽고, 회차·과목 표가 설정에 병합되므로 설정도.
      qc.invalidateQueries({ queryKey: documentKeys.all })
      qc.invalidateQueries({ queryKey: ['search'] })
      qc.invalidateQueries({ queryKey: settingsKeys.all })
    },
  })
}
