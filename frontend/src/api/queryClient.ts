import { MutationCache, QueryClient } from '@tanstack/react-query'
import { toast } from '../stores/toast'
import { errMsg } from '../utils/errMsg'

// 뮤테이션 메타(stage-78 §2 C) — 훅 정의(`useMutation` 옵션)에 단다. 오타는 tsc 오류.
//  - errorSurface 'local'      = 모든 소비처가 실패를 화면에 직접 표시한다 → 전역 토스트 안 띄움
//  - errorSurface 'background' = 사람이 누르지 않는 자동 반복 호출(폴링) → 토스트 안 띄움
//  - 지정 없음                  = 기본: 전역 토스트(fire-and-forget 포함)
//  - errorTitle                = 토스트 머리 문구("~하지 못했습니다") — 있으면 서버 문구는 상세 줄로
declare module '@tanstack/react-query' {
  interface Register {
    mutationMeta: {
      errorSurface?: 'local' | 'background'
      errorTitle?: string
    }
  }
}

/** 혼합 훅(소비처마다 실패 표시 여부가 다른 훅)의 선택 인자 — 소비처가 자기 인스턴스의 표시 방식을 알린다. */
export interface MutationErrorOpts {
  errorSurface?: 'local' | 'background'
}

const DEFAULT_ERROR_TITLE = '요청을 처리하지 못했습니다.'

/** `MutationCache.onError` 기본 처리 — 검증 스크립트가 직접 호출한다. */
export function handleMutationError(error: unknown, meta: { errorSurface?: 'local' | 'background'; errorTitle?: string } | undefined) {
  if (meta?.errorSurface) return
  if (meta?.errorTitle) {
    toast.error(meta.errorTitle, errMsg(error, '잠시 뒤 다시 시도해 주세요.'))
  } else {
    toast.error(errMsg(error, DEFAULT_ERROR_TITLE))
  }
}

// 조회(쿼리) 실패는 전역 토스트 0 — 폴링·백그라운드 재조회가 서버 꺼짐에 토스트를 쏟는다(화면 안 표시가 정본).
export function createQueryClient() {
  return new QueryClient({
    mutationCache: new MutationCache({
      onError: (error, _variables, _onMutateResult, mutation) => handleMutationError(error, mutation.meta),
    }),
    defaultOptions: {
      queries: {
        retry: 1,
        staleTime: 30_000,
      },
    },
  })
}

export const queryClient = createQueryClient()
