import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import './index.css'
import './stores/theme'
import './chartSetup'
import App from './App.tsx'
import { queryClient } from './api/queryClient'
import RouteErrorBoundary from './components/RouteErrorBoundary'
import ToastViewport from './components/ToastViewport'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouteErrorBoundary variant="root">
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </RouteErrorBoundary>
      {/* 전역 토스트 — <App/> 바깥(루트 경계 밖): 화면이 무너져도 토스트는 산다(stage-78 §2 B). */}
      <ToastViewport />
    </QueryClientProvider>
  </StrictMode>,
)

// PWA(F18) — 앱 셸만 캐시하는 최소 서비스 워커 등록 (public/sw.js). 데이터(API) 캐시는 하지 않는다.
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {
      // 등록 실패는 PWA 설치만 못 할 뿐 앱 동작에는 영향 없음 — 조용히 무시
    })
  })
}
