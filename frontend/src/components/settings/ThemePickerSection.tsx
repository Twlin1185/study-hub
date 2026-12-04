import { useRef } from 'react'
import type { KeyboardEvent } from 'react'
import { useThemeStore } from '../../stores/theme'
import type { LightTheme, ResolvedTheme, ThemeChoice } from '../../stores/theme'
import { Card } from '../ui'

// 테마 선택(stage-60 F-T1) — 라디오 그룹 4항목. 선택 즉시 적용·저장(별도 저장 버튼 없음).
// 견본은 data-theme 래퍼 안에서 그 테마의 기본 토큰을 그대로 쓴다(TS에 hex 없음).

const THEME_NAME: Record<ResolvedTheme, string> = { paper: '시험지', reading: '독서실', dark: '다크' }

const ITEMS: { value: ThemeChoice; label: string; desc: string }[] = [
  { value: 'paper', label: '시험지', desc: '잉크 남색 · 종이 톤' },
  { value: 'reading', label: '독서실', desc: '짙은 녹색 · 스탠드 노랑 주 행동' },
  { value: 'dark', label: '다크', desc: '어두운 남색 톤 · 눈부심 적음' },
  { value: 'system', label: '시스템 따름', desc: '기기 설정에 맞춤' },
]

/** 견본 한 조각 — 배경 위 표면 카드 · 본문 1줄 · 보조 1줄 · 강조 점 · 주 행동 점. */
function SwatchBody() {
  return (
    <div className="flex h-full flex-col justify-center bg-bg p-2">
      <div className="rounded border border-border bg-surface p-2">
        <p className="truncate text-xs font-semibold text-primary">본문 글자</p>
        <p className="truncate text-xs text-muted">보조 글자</p>
        <div className="mt-1 flex gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-accent" />
          <span className="h-2.5 w-2.5 rounded-full border bg-cta border-cta-border" />
        </div>
      </div>
    </div>
  )
}

function Swatch({ value, lastLight }: { value: ThemeChoice; lastLight: LightTheme }) {
  if (value === 'system') {
    return (
      <div className="flex overflow-hidden rounded border border-border" aria-hidden>
        <div className="w-1/2" data-theme={lastLight}>
          <SwatchBody />
        </div>
        <div className="dark w-1/2" data-theme="dark">
          <SwatchBody />
        </div>
      </div>
    )
  }
  return (
    <div
      className={`overflow-hidden rounded border border-border ${value === 'dark' ? 'dark' : ''}`}
      data-theme={value}
      aria-hidden
    >
      <SwatchBody />
    </div>
  )
}

export default function ThemePickerSection() {
  const theme = useThemeStore((s) => s.theme)
  const lastLight = useThemeStore((s) => s.lastLight)
  const resolved = useThemeStore((s) => s.resolved)
  const setTheme = useThemeStore((s) => s.setTheme)
  const refs = useRef<(HTMLButtonElement | null)[]>([])

  function onKeyDown(e: KeyboardEvent<HTMLButtonElement>, index: number) {
    let next = -1
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') next = (index + 1) % ITEMS.length
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') next = (index - 1 + ITEMS.length) % ITEMS.length
    else if (e.key === 'Home') next = 0
    else if (e.key === 'End') next = ITEMS.length - 1
    if (next < 0) return
    e.preventDefault()
    setTheme(ITEMS[next].value)
    refs.current[next]?.focus()
  }

  return (
    <Card as="section">
      <h3 className="mb-1 text-sm font-semibold text-primary">테마</h3>
      <p className="mb-3 text-xs text-muted">고르면 바로 적용·저장됩니다.</p>
      <div role="radiogroup" aria-label="테마" className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {ITEMS.map((item, i) => {
          const checked = theme === item.value
          return (
            <button
              key={item.value}
              ref={(el) => {
                refs.current[i] = el
              }}
              type="button"
              role="radio"
              aria-checked={checked}
              tabIndex={checked ? 0 : -1}
              onClick={() => setTheme(item.value)}
              onKeyDown={(e) => onKeyDown(e, i)}
              className={`flex flex-col gap-2 rounded-lg border-2 p-2 text-left transition-colors ${
                checked ? 'border-accent bg-accent-soft' : 'border-border bg-surface hover:border-border-strong'
              }`}
            >
              <Swatch value={item.value} lastLight={lastLight} />
              <span className="text-sm font-semibold text-primary">{item.label}</span>
              <span className="text-xs text-muted">{item.desc}</span>
            </button>
          )
        })}
      </div>
      <div aria-live="polite">
        {theme === 'system' && (
          <p className="mt-3 text-xs text-muted">
            <strong className="text-primary">지금은 {THEME_NAME[resolved]} 테마가 적용 중입니다.</strong> 기기가 밝은
            모드면 마지막으로 고른 밝은 테마({THEME_NAME[lastLight]}), 어두운 모드면 다크를 씁니다.
          </p>
        )}
      </div>
    </Card>
  )
}
