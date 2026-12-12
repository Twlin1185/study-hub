import { ApiError } from '../api/client'

/**
 * 오류 문구 1곳(stage-78 §2 D) — 서버 봉투 문구(`ApiError.message`)가 있으면 그것, 아니면 호출처 폴백.
 * 연결 실패는 `api/client.ts`가 상태 0 `ApiError`(한국어 안내)로 합성하므로 여기서 따로 분기하지 않는다.
 */
export function errMsg(e: unknown, fallback: string): string {
  return e instanceof ApiError ? e.message : fallback
}
