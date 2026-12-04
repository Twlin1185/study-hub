import { create } from 'zustand'

// 판정 규칙은 index.html 인라인 FOUC 스크립트와 동기(stage-60 §2 C) — 한쪽을 바꾸면 다른 쪽도.
export type ThemeChoice = 'paper' | 'reading' | 'dark' | 'system'
export type LightTheme = 'paper' | 'reading'
export type ResolvedTheme = 'paper' | 'reading' | 'dark'

const KEY_THEME = 'theme'
const KEY_LIGHT = 'theme_light'

function systemPrefersDark(): boolean {
  return (
    typeof window !== 'undefined' &&
    !!window.matchMedia?.('(prefers-color-scheme: dark)').matches
  )
}

function safeGet(key: string): string | null {
  try {
    return window.localStorage.getItem(key)
  } catch {
    return null
  }
}

function safeSet(key: string, value: string) {
  try {
    window.localStorage.setItem(key, value)
  } catch {
    /* 저장 실패 무시 */
  }
}

function normalizeLight(v: string | null): LightTheme {
  return v === 'reading' ? 'reading' : 'paper'
}

/** 읽기 시 이행: light -> paper 되쓰기 · theme_light 없으면 paper 기록. */
function readInitial(): { theme: ThemeChoice; lastLight: LightTheme } {
  if (typeof window === 'undefined') return { theme: 'system', lastLight: 'paper' }
  const raw = safeGet(KEY_THEME)
  let theme: ThemeChoice = 'system'
  if (raw === 'paper' || raw === 'reading' || raw === 'dark' || raw === 'system') theme = raw
  else if (raw === 'light') {
    theme = 'paper'
    safeSet(KEY_THEME, 'paper')
  }
  const storedLight = safeGet(KEY_LIGHT)
  const lastLight = normalizeLight(storedLight)
  if (storedLight !== 'paper' && storedLight !== 'reading') safeSet(KEY_LIGHT, lastLight)
  return { theme, lastLight }
}

function resolve(theme: ThemeChoice, lastLight: LightTheme): ResolvedTheme {
  if (theme === 'system') return systemPrefersDark() ? 'dark' : lastLight
  return theme
}

function applyDom(resolved: ResolvedTheme) {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  root.classList.toggle('dark', resolved === 'dark')
  root.setAttribute('data-theme', resolved)
}

interface ThemeState {
  theme: ThemeChoice
  lastLight: LightTheme
  resolved: ResolvedTheme
  setTheme: (theme: ThemeChoice) => void
}

const initial = readInitial()

export const useThemeStore = create<ThemeState>((set, get) => ({
  theme: initial.theme,
  lastLight: initial.lastLight,
  resolved: resolve(initial.theme, initial.lastLight),
  setTheme: (theme) => {
    let lastLight = get().lastLight
    if (theme === 'paper' || theme === 'reading') {
      lastLight = theme
      safeSet(KEY_LIGHT, lastLight)
    }
    safeSet(KEY_THEME, theme)
    const resolved = resolve(theme, lastLight)
    applyDom(resolved)
    set({ theme, lastLight, resolved })
  },
}))

/** 명암 단일 출처 — resolved === 'dark'. */
export function useIsDark(): boolean {
  return useThemeStore((s) => s.resolved === 'dark')
}

// 초기 적용 (모듈 로드 시 1회)
applyDom(useThemeStore.getState().resolved)

// system 선택 시 OS 설정 변경 구독 (resolved 갱신 포함)
if (typeof window !== 'undefined' && window.matchMedia) {
  const media = window.matchMedia('(prefers-color-scheme: dark)')
  const handler = () => {
    const { theme, lastLight } = useThemeStore.getState()
    if (theme !== 'system') return
    const resolved = resolve(theme, lastLight)
    applyDom(resolved)
    useThemeStore.setState({ resolved })
  }
  media.addEventListener?.('change', handler)
}
