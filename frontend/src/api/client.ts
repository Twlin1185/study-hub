// 공통 fetch 래퍼 — 설계 §3 API 공통 규약
// Base URL: /api (같은 origin). 에러 포맷: { error: { code, message, detail } }

export interface ApiErrorBody {
  error: {
    code: 'VALIDATION_ERROR' | 'NOT_FOUND' | 'CONFLICT' | 'INTERNAL' | string
    message: string
    detail?: unknown
  }
}

export class ApiError extends Error {
  code: string
  detail: unknown
  status: number

  // body는 선택 — 오류 응답이 JSON 봉투가 아니면(프록시 502 HTML 등) undefined로 들어온다(stage-78 §2 D).
  constructor(status: number, body?: ApiErrorBody) {
    super(body?.error?.message ?? `요청 실패 (HTTP ${status})`)
    this.name = 'ApiError'
    this.status = status
    this.code = body?.error?.code ?? 'INTERNAL'
    this.detail = body?.error?.detail ?? null
  }
}

export interface Paginated<T> {
  items: T[]
  total: number
  page: number
  size: number
}

const BASE_URL = '/api'
const NETWORK_ERROR_MESSAGE = '서버에 연결할 수 없습니다 — PC에서 서버가 켜져 있는지 확인해 주세요.'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  // FormData는 브라우저가 boundary 포함 Content-Type을 직접 설정해야 하므로 강제 지정하지 않는다.
  const isFormData = typeof FormData !== 'undefined' && init?.body instanceof FormData
  let res: Response
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers: {
        ...(init?.body && !isFormData ? { 'Content-Type': 'application/json' } : {}),
        ...init?.headers,
      },
    })
  } catch {
    // 서버 꺼짐·네트워크 단절(`TypeError: Failed to fetch`) — 상태 0의 클라이언트 합성 오류(서버 §3 코드 목록 무변).
    throw new ApiError(0, { error: { code: 'NETWORK_ERROR', message: NETWORK_ERROR_MESSAGE } })
  }

  if (res.status === 204) {
    return undefined as T
  }

  const isJson = res.headers.get('content-type')?.includes('application/json')

  if (!res.ok) {
    // 오류 응답 본문이 JSON이 아니거나 깨졌으면 body 없이 던진다(생성자가 "요청 실패 (HTTP n)" 폴백).
    let errBody: ApiErrorBody | undefined
    if (isJson) {
      try {
        errBody = (await res.json()) as ApiErrorBody
      } catch {
        errBody = undefined
      }
    }
    throw new ApiError(res.status, errBody)
  }

  const body = isJson ? await res.json() : undefined
  return body as T
}

export const api = {
  get: <T>(path: string) => request<T>(path, { method: 'GET' }),
  post: <T>(path: string, data?: unknown) =>
    request<T>(path, { method: 'POST', body: data !== undefined ? JSON.stringify(data) : undefined }),
  patch: <T>(path: string, data?: unknown) =>
    request<T>(path, { method: 'PATCH', body: data !== undefined ? JSON.stringify(data) : undefined }),
  put: <T>(path: string, data?: unknown) =>
    request<T>(path, { method: 'PUT', body: data !== undefined ? JSON.stringify(data) : undefined }),
  delete: <T>(path: string) => request<T>(path, { method: 'DELETE' }),
  // multipart/form-data 전용 (예: import/preview의 파일 업로드)
  postForm: <T>(path: string, form: FormData) => request<T>(path, { method: 'POST', body: form }),
}
