import { Component } from 'react'
import type { ErrorInfo, ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Button } from './ui'

// 경계 화면(stage-78 §2 E — V3-12가 재사용하는 계약: 이름·경로·인자 `variant?`·`resetKey?` 고정).
// 배치 2곳: ① App.tsx — <Layout> 안 <Routes> 감싸기(resetKey = pathname · 셸 생존) ② main.tsx — <App/>
// 바깥 variant="root"(셸이 무너진 경우 · 라우터 링크 무의존). 자동 새로고침 0 — 새로고침은 사용자 버튼만.

const CHUNK_ERROR_RE =
  /Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module|Unable to preload CSS/i

/** 지연 청크(React.lazy import) 로드 실패 모양인가. */
// oxlint-disable-next-line react/only-export-components -- 계약상 같은 파일 export(stage-78 §2 E)
export function isChunkLoadError(error: unknown): boolean {
  if (!(error instanceof Error)) return false
  return error.name === 'ChunkLoadError' || CHUNK_ERROR_RE.test(error.message)
}

export interface RouteErrorBoundaryProps {
  children?: ReactNode
  /** 바뀌면 경계 상태를 초기화한다(다른 화면으로 가면 새로 시도). */
  resetKey?: string
  /** 'root' = 전체 화면 가운데 정렬 + 링크 없는 버튼(셸 밖). 기본 'route'. */
  variant?: 'route' | 'root'
}

interface State {
  error: Error | null
  key: string | undefined
}

export default class RouteErrorBoundary extends Component<RouteErrorBoundaryProps, State> {
  state: State = { error: null, key: this.props.resetKey }

  static getDerivedStateFromError(error: unknown): Partial<State> {
    return { error: error instanceof Error ? error : new Error(String(error)) }
  }

  // resetKey가 바뀌면 경계 상태를 초기화한다(다른 화면으로 가면 새로 시도).
  static getDerivedStateFromProps(props: RouteErrorBoundaryProps, state: State): Partial<State> | null {
    if (props.resetKey !== state.key) return { error: null, key: props.resetKey }
    return null
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('[RouteErrorBoundary]', error, info.componentStack)
  }

  private reset = () => this.setState({ error: null })

  render() {
    const { error } = this.state
    if (!error) return this.props.children
    const root = this.props.variant === 'root'
    const chunk = isChunkLoadError(error)
    const reload = () => window.location.reload()
    return (
      <div
        role="alert"
        className={
          root
            ? 'flex min-h-screen items-center justify-center bg-bg p-4'
            : 'mx-auto w-full max-w-xl p-4 md:p-6'
        }
      >
        <div className="w-full max-w-xl rounded-lg border border-border bg-surface p-4 md:p-6">
          <h1 className="mb-2 text-lg font-semibold text-primary">
            {chunk ? '화면 파일을 받지 못했습니다' : '화면을 표시하지 못했습니다'}
          </h1>
          <p className="mb-4 text-sm text-muted">
            {chunk
              ? '서버 연결이 끊겼거나 새 버전이 배포됐습니다. 서버가 켜져 있는지 확인한 뒤 새로고침해 주세요.'
              : '일시적인 오류일 수 있습니다.'}
          </p>
          <div className="flex flex-wrap items-center gap-2">
            {chunk ? (
              <Button onClick={reload}>새로고침</Button>
            ) : (
              <>
                <Button onClick={this.reset}>다시 시도</Button>
                <Button variant="secondary" onClick={reload}>
                  새로고침
                </Button>
              </>
            )}
            {root ? (
              <Button variant="secondary" onClick={() => window.location.assign('/')}>
                홈으로
              </Button>
            ) : (
              <Button as={Link} to="/" variant="secondary">
                홈으로
              </Button>
            )}
          </div>
          {!chunk && (
            <details className="mt-4 text-xs text-muted">
              <summary className="cursor-pointer">자세히</summary>
              <p className="mt-1 break-words">{error.message}</p>
            </details>
          )}
        </div>
      </div>
    )
  }
}
