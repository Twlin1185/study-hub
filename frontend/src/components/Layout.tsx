import { useState } from 'react'
import type { ReactNode } from 'react'
import { NavLink } from 'react-router-dom'
import SearchBar from './SearchBar'
import SuggestionsNavBadge from './SuggestionsNavBadge'
import JobCenterButton from './JobCenterButton'
import JobCenterPanel from './JobCenterPanel'
import { useSidebarStore } from '../stores/sidebar'
import { useAppUpdate } from '../hooks/useAppUpdate'
import { Icon } from './ui'
import type { IconName } from './ui'

interface NavItem {
  to: string
  label: string
  icon: IconName
  disabled?: boolean
  end?: boolean
}

// 모바일 하단 탭바 구성 (설계 §5 도입부) — S9(F36-②)에서 "복습" 탭 추가로 5탭.
// 복습 탭은 홈 경유 없이 /review로 직행한다.
const NAV_ITEMS: NavItem[] = [
  { to: '/', label: '홈', icon: 'home', end: true },
  { to: '/curriculum', label: '커리큘럼', icon: 'book' },
  { to: '/quiz', label: '퀴즈', icon: 'quiz' },
  { to: '/review', label: '복습', icon: 'repeat' },
  { to: '/review-notes', label: '오답노트', icon: 'pin' },
]

// 하단 탭바에 없는 추가 항목 — 탐색/반입/인쇄는 모바일 탭바 5개에 없음(설계 §5 도입부 · F39 탭
// 추가 금지). 데스크톱 사이드바와 모바일 ☰ 드로어(stage-49 FB-8)가 같은 배열을 공유한다.
const DESKTOP_EXTRA_ITEMS: NavItem[] = [
  { to: '/explore', label: '탐색', icon: 'folders' },
  { to: '/import', label: '반입', icon: 'download-tray' },
  { to: '/print', label: '인쇄', icon: 'printer' },
]

// 노트 진입점(stage-43 G-1 — 규약 B 정식 승격). 데스크톱 사이드바 1항목 + 모바일 좌측 드로어
// 1항목(아래 drawer JSX) — 하단 탭바 5개는 불변(F39 관례). `/notes` 라우트 자체는 App.tsx에서
// 여전히 lazy 청크(R37) — 여기 링크 추가는 라우트 진입 지점을 늘릴 뿐 초기 청크에 영향 없다.
const NOTES_NAV_ITEM: NavItem = { to: '/notes', label: '노트', icon: 'notebook' }

// 휴지통 진입점 ⓒ(stage-53, FB-27) — 사이드바 하단·모바일 드로어 하단 그룹 공용 단일 출처
// (리터럴 복제 0).
const TRASH_NAV_ITEM: NavItem = { to: '/trash', label: '휴지통', icon: 'trash' }
// 설정 진입점(stage-55 규약 G) — 사이드바·드로어 하단 그룹 공용 단일 출처.
const SETTINGS_NAV_ITEM: NavItem = { to: '/settings', label: '설정', icon: 'settings' }

function NavButton({
  item,
  compact,
  collapsed,
  onClick,
}: {
  item: NavItem
  compact?: boolean
  collapsed?: boolean
  onClick?: () => void
}) {
  if (item.disabled) {
    return (
      <span
        className={`flex select-none items-center gap-0.5 rounded text-muted opacity-40 ${
          compact
            ? 'min-h-[48px] flex-1 flex-col justify-center px-2 py-1.5 text-xs'
            : collapsed
              ? 'justify-center px-2 py-2 text-sm'
              : 'flex-row justify-start gap-2 px-3 py-1.5 text-sm'
        }`}
        aria-disabled="true"
        title={collapsed ? `${item.label} (아직 구현되지 않았습니다)` : '아직 구현되지 않았습니다'}
      >
        <Icon name={item.icon} />
        {!collapsed && <span>{item.label}</span>}
      </span>
    )
  }
  return (
    <NavLink
      to={item.to}
      end={item.end}
      onClick={onClick}
      title={collapsed ? item.label : undefined}
      className={({ isActive }) =>
        `flex items-center rounded transition-colors ${
          compact
            ? 'min-h-[48px] flex-1 flex-col justify-center gap-0.5 px-2 py-1.5 text-xs'
            : collapsed
              ? 'justify-center px-2 py-2 text-sm'
              : 'flex-row justify-start gap-2 px-3 py-2 text-sm'
        } ${isActive ? 'text-accent bg-accent-soft' : 'text-muted hover:bg-bg hover:text-primary'}`
      }
    >
      <Icon name={item.icon} />
      {!compact && !collapsed && <span>{item.label}</span>}
    </NavLink>
  )
}

export default function Layout({ children }: { children: ReactNode }) {
  const sidebar = useSidebarStore((s) => s.state)
  const toggleSidebar = useSidebarStore((s) => s.toggle)
  const setSidebar = useSidebarStore((s) => s.setState)
  const collapsed = sidebar === 'collapsed'
  // 새 빌드 감지(설계 §4.16) — 보통은 자동 새로고침으로 해결되고, 그래도 남으면 배너로 알린다.
  const { updateAvailable } = useAppUpdate()
  // LLM 작업 센터(S22, F48, 설계 §4.24·§5.14) — 라우트가 아닌 전역 패널. 모바일은 하단 탭바를
  // 그대로 두고(F39 "탭 추가 금지" 관례) 좌측 드로어에서 진입한다(§5 공통 레이아웃).
  const [jobCenterOpen, setJobCenterOpen] = useState(false)
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false)

  return (
    <div className="flex h-full min-h-screen bg-bg text-primary">
      {updateAvailable && (
        <div className="fixed inset-x-0 top-0 z-50 flex items-center justify-center gap-3 border-b border-warning bg-accent-soft px-3 py-2 text-sm text-primary print:hidden">
          <span>새 버전이 준비되어 있습니다.</span>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="rounded border border-border bg-surface px-3 py-1 text-xs text-primary hover:bg-bg"
          >
            새로고침
          </button>
        </div>
      )}
      {/* 데스크톱/태블릿 사이드바 (F33: 접힘 토글) */}
      <aside
        className={`hidden shrink-0 flex-col border-r border-border bg-surface p-3 md:flex print:hidden ${
          collapsed ? 'w-16' : 'w-48'
        }`}
      >
        <div className={`mb-3 flex items-center ${collapsed ? 'justify-center' : 'justify-between px-2'}`}>
          {!collapsed && <h1 className="text-base font-semibold text-primary">Study Hub</h1>}
          <button
            type="button"
            onClick={toggleSidebar}
            aria-label={collapsed ? '사이드바 펼치기' : '사이드바 접기'}
            title={collapsed ? '사이드바 펼치기' : '사이드바 접기'}
            className="rounded p-1 text-muted hover:bg-bg hover:text-primary"
          >
            {collapsed ? '»' : '«'}
          </button>
        </div>

        {collapsed ? (
          <button
            type="button"
            onClick={() => setSidebar('expanded')}
            aria-label="검색"
            title="검색"
            className="mb-3 flex justify-center rounded px-2 py-2 text-muted hover:bg-bg hover:text-primary"
          >
            <Icon name="search" />
          </button>
        ) : (
          <div className="px-2">
            <SearchBar variant="sidebar" />
          </div>
        )}

        <nav className="flex flex-col gap-1">
          {NAV_ITEMS.map((item) => (
            <NavButton key={item.to} item={item} collapsed={collapsed} />
          ))}
          {DESKTOP_EXTRA_ITEMS.map((item) => (
            <NavButton key={item.to} item={item} collapsed={collapsed} />
          ))}
          {/* stage-43 G-1(규약 B) — 노트 정식 승격, 사이드바 1항목. */}
          <NavButton item={NOTES_NAV_ITEM} collapsed={collapsed} />
          <SuggestionsNavBadge compact={collapsed} />
        </nav>
        <div className="mt-auto flex flex-col gap-1">
          {/* 휴지통 진입점 ⓒ(stage-53, FB-27) — 하단 그룹 맨 위(설정 위). */}
          <NavButton item={TRASH_NAV_ITEM} collapsed={collapsed} />
          <NavButton item={SETTINGS_NAV_ITEM} collapsed={collapsed} />
          {/* LLM 작업 센터 진입점(S22, F48, 설계 §5·§4.24 ⑥) — 도움말 항목 위(F39 배치 관례).
              라우트 이동이 아닌 전역 패널이라 NavButton(NavLink)이 아닌 버튼. */}
          <JobCenterButton onClick={() => setJobCenterOpen(true)} compact={collapsed} />
          {/* 도움말 진입점(S12, F39, 설계 §5·§4.15) — 앱 라우트가 아닌 외부 문서 링크이므로
              NavLink가 아닌 일반 <a target="_blank">로 새 탭에 연다. 접힘 레일은 아이콘+title. */}
          <a
            href="/manual"
            target="_blank"
            rel="noopener"
            title={collapsed ? '도움말' : undefined}
            className={`flex items-center rounded text-sm text-muted transition-colors hover:bg-bg hover:text-primary ${
              collapsed ? 'justify-center px-2 py-2' : 'flex-row justify-start gap-2 px-3 py-2'
            }`}
          >
            <Icon name="help" />
            {!collapsed && <span>도움말</span>}
          </a>
        </div>
      </aside>

      {/* 본문 컬럼 = 위 가로 flex(90행)의 아이템이다. `min-w-0`이 없으면 `min-width: auto`(=min-content)라
          **넓은 자식의 고유 폭이 셸까지 밀려 올라가** 헤더·하단 탭바까지 화면 밖으로 밀린다
          (stage-38 F-2 R1 실측: 표 있는 노트에서 documentElement.scrollWidth 527 vs client 373 →
          이 한 줄로 388). 편집 표면 안쪽 봉인은 `editor2/blocknote/notes.css`가 이미 하지만,
          **전파를 끊는 마지막 마디는 여기**라 셸에서 한 번 더 끊는다.
          데스크톱 영향: flex 아이템의 축소 하한만 푸는 것이라 통상 화면(자식이 컬럼보다 좁음)에는
          변화가 없고, 넓은 자식은 종전처럼 자기 상자에서 넘칠 뿐 **셸 골격을 늘리지 않는다**. */}
      <div className="flex min-h-screen min-w-0 flex-1 flex-col">
        {/* 모바일 상단 헤더 */}
        {/* pt-[calc(...)]가 py-3의 상단만 override — PWA standalone 설치 시 상태바와 겹치지 않도록
            viewport-fit=cover(index.html)의 safe-area를 더한다. 브라우저 탭 사용 시 env()=0이라 무변. */}
        <header className="flex items-center justify-between gap-2 border-b border-border bg-surface px-4 py-3 pt-[calc(0.75rem+env(safe-area-inset-top))] md:hidden print:hidden">
          <div className="flex items-center gap-1.5">
            {/* 좌측 드로어 진입점(S22, F48, 설계 §5·§4.24 ⑥) — 모바일은 사이드바가 없으므로
                여기서 연다. 하단 탭바 5개는 그대로 유지(F39 "탭 추가 금지" 관례). */}
            <button
              type="button"
              onClick={() => setMobileDrawerOpen(true)}
              aria-label="메뉴"
              className="rounded p-1.5 text-muted hover:bg-bg hover:text-primary"
            >
              <Icon name="menu" />
            </button>
            <h1 className="text-base font-semibold text-primary">Study Hub</h1>
          </div>
          <div className="flex flex-1 items-center justify-end gap-1">
            <SearchBar variant="mobile" />
            <SuggestionsNavBadge compact />
            <NavLink
              to="/settings"
              className="rounded p-1.5 text-muted hover:bg-bg hover:text-primary"
              aria-label="설정"
            >
              <Icon name="settings" />
            </NavLink>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto pb-[calc(4rem+env(safe-area-inset-bottom))] md:pb-0 print:overflow-visible print:pb-0">{children}</main>

        {/* 모바일 하단 탭바 — viewport-fit=cover(index.html) 하에서 제스처 바 기종은 탭바가
            홈 인디케이터와 겹쳐 하단 잘림·터치 미스가 났다(v2.00.0 실기기 피드백). env()로
            탭바 자체를 인디케이터 위로 올린다 — 비대상 기종·데스크톱은 env()=0이라 무변. */}
        <nav className="fixed inset-x-0 bottom-0 z-30 flex border-t border-border bg-surface pb-[env(safe-area-inset-bottom)] md:hidden print:hidden">
          {NAV_ITEMS.map((item) => (
            <NavButton key={item.to} item={item} compact />
          ))}
        </nav>
      </div>

      {/* 좌측 드로어(모바일 전용, FB-8 완료) — 사이드바(:154~183)와 동일 구성을 미러링한다.
          상단 = NAV_ITEMS 5 + DESKTOP_EXTRA_ITEMS 3 + 노트 1 + 제안함 1 = 10, 하단 = 휴지통·설정·
          LLM 작업·도움말 4 (10+4=14, stage-55 규약 G — 사이드바와 동일 구성). 하단 탭바 5개는
          불변(§5 공통 레이아웃, F39 관례) — 이 드로어와의 중복 노출은 의도된 것이다. 헤더 📮·⚙️
          아이콘도 병존 유지. */}
      {mobileDrawerOpen && (
        <div
          className="fixed inset-0 z-50 flex bg-black/40 md:hidden print:hidden"
          onClick={() => setMobileDrawerOpen(false)}
          role="presentation"
        >
          <div
            className="flex h-full w-64 max-w-[80vw] flex-col gap-1 overflow-y-auto border-r border-border bg-surface p-3 pt-[calc(0.75rem+env(safe-area-inset-top))]"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label="메뉴"
          >
            <div className="mb-2 flex items-center justify-between px-1">
              <h2 className="text-sm font-semibold text-primary">메뉴</h2>
              <button
                type="button"
                onClick={() => setMobileDrawerOpen(false)}
                aria-label="닫기"
                className="rounded p-1 text-muted hover:bg-bg hover:text-primary"
              >
                <Icon name="close" />
              </button>
            </div>
            {[...NAV_ITEMS, ...DESKTOP_EXTRA_ITEMS, NOTES_NAV_ITEM].map((item) => (
              <NavButton key={item.to} item={item} onClick={() => setMobileDrawerOpen(false)} />
            ))}
            <SuggestionsNavBadge onClick={() => setMobileDrawerOpen(false)} />
            <div className="mt-auto flex flex-col gap-1 pt-1">
              {/* 휴지통 진입점 ⓒ(stage-53, FB-27) — 드로어 하단 그룹 맨 위(설정이 바로 다음). */}
              <NavButton item={TRASH_NAV_ITEM} onClick={() => setMobileDrawerOpen(false)} />
              <NavButton item={SETTINGS_NAV_ITEM} onClick={() => setMobileDrawerOpen(false)} />
              {/* LLM 작업 센터 진입점(S22, F48) — 사이드바 :167~169와 같은 배치(도움말 위). */}
              <JobCenterButton
                onClick={() => {
                  setMobileDrawerOpen(false)
                  setJobCenterOpen(true)
                }}
              />
              {/* 도움말 진입점(F39) — 앱 라우트가 아닌 외부 문서 링크라 NavLink가 아닌
                  일반 <a target="_blank">. 사이드바 :172~183과 같은 속성·클래스 토큰. */}
              <a
                href="/manual"
                target="_blank"
                rel="noopener"
                className="flex flex-row items-center justify-start gap-2 rounded px-3 py-2 text-sm text-muted transition-colors hover:bg-bg hover:text-primary"
              >
                <Icon name="help" />
                <span>도움말</span>
              </a>
            </div>
          </div>
        </div>
      )}

      <JobCenterPanel open={jobCenterOpen} onClose={() => setJobCenterOpen(false)} />
    </div>
  )
}
