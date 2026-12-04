import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { NavLink } from 'react-router-dom'
import SearchBar from './SearchBar'
import SuggestionsNavBadge from './SuggestionsNavBadge'
import JobCenterButton from './JobCenterButton'
import JobCenterPanel from './JobCenterPanel'
import { useSidebarStore } from '../stores/sidebar'
import { useAppUpdate } from '../hooks/useAppUpdate'
import { useOverlay } from '../hooks/useOverlay'
import { Button, Icon } from './ui'
import type { IconName } from './ui'

interface NavItem {
  to: string
  label: string
  icon: IconName
  disabled?: boolean
  end?: boolean
}

// 내비 데이터 단일 출처(stage-61 §2 — "탭 + 드로어 = 전체 메뉴"). 세 표면이 같은 배열을 쓴다.
//  · 하단 탭바 = LEARN_ITEMS 5 (S9 F36-② 5탭 · F39 "탭 추가 금지" — 항목·순서 불변)
//  · 사이드바 = "학습"(LEARN_ITEMS) + "자료"(MATERIAL_ITEMS + 제안함) + 하단(휴지통·설정·LLM 작업·도움말)
//  · ☰ 드로어 = "자료" + 하단 9항목 (탭 5개는 드로어에서 빠진다 — 중복 노출 없음)
const LEARN_ITEMS: NavItem[] = [
  { to: '/', label: '홈', icon: 'home', end: true },
  { to: '/curriculum', label: '커리큘럼', icon: 'book' },
  { to: '/quiz', label: '퀴즈', icon: 'quiz' },
  { to: '/review', label: '복습', icon: 'repeat' },
  { to: '/review-notes', label: '오답노트', icon: 'pin' },
]

// "자료" 묶음 — 제안함(SuggestionsNavBadge)은 배지 컴포넌트라 이 배열 바로 뒤에 따로 놓는다.
// 노트는 stage-43 G-1(규약 B 정식 승격), `/notes` 라우트는 App.tsx에서 lazy 청크(R37).
const MATERIAL_ITEMS: NavItem[] = [
  { to: '/explore', label: '탐색', icon: 'folders' },
  { to: '/import', label: '반입', icon: 'download-tray' },
  { to: '/print', label: '인쇄', icon: 'printer' },
  { to: '/notes', label: '노트', icon: 'notebook' },
]

// 하단 묶음 앞쪽 2항목(stage-53 휴지통 · stage-55 설정) — 뒤에 LLM 작업·도움말이 이어진다.
const BOTTOM_ITEMS: NavItem[] = [
  { to: '/trash', label: '휴지통', icon: 'trash' },
  { to: '/settings', label: '설정', icon: 'settings' },
]

// 접힘 레일: 그룹 머리 대신 구분선 1줄. 펼침: 작은 그룹 머리(제목 요소 아님 — h2 금지).
function NavGroup({
  id,
  label,
  collapsed,
  divider,
  children,
}: {
  id: string
  label: string
  collapsed?: boolean
  divider?: boolean
  children: ReactNode
}) {
  if (collapsed) {
    return (
      <div
        role="group"
        aria-label={label}
        className={`flex flex-col gap-1 ${divider ? 'mt-1 border-t border-border pt-1' : ''}`}
      >
        {children}
      </div>
    )
  }
  return (
    <div role="group" aria-labelledby={id} className="flex flex-col gap-1">
      <div id={id} className="px-3 pt-2 text-xs font-semibold text-muted">
        {label}
      </div>
      {children}
    </div>
  )
}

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
            ? 'min-h-[56px] flex-1 flex-col justify-center px-1 py-1 text-xs'
            : collapsed
              ? 'justify-center px-2 py-2 text-sm'
              : 'flex-row justify-start gap-2 px-3 py-1.5 text-sm'
        }`}
        aria-disabled="true"
        title={collapsed ? `${item.label} (아직 구현되지 않았습니다)` : '아직 구현되지 않았습니다'}
      >
        <Icon name={item.icon} size={compact ? 22 : undefined} />
        {!collapsed && <span className={compact ? 'whitespace-nowrap' : undefined}>{item.label}</span>}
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
            ? 'min-h-[56px] flex-1 flex-col justify-center gap-0.5 px-1 py-1 text-xs'
            : collapsed
              ? 'justify-center px-2 py-2 text-sm'
              : 'flex-row justify-start gap-2 px-3 py-2 text-sm'
        } ${isActive ? 'text-accent bg-accent-soft' : 'text-muted hover:bg-bg hover:text-primary'}`
      }
    >
      {({ isActive }) => (
        <>
          <Icon name={item.icon} size={compact ? 22 : undefined} />
          {compact ? (
            <span className={`whitespace-nowrap ${isActive ? 'font-semibold' : ''}`}>{item.label}</span>
          ) : (
            !collapsed && <span>{item.label}</span>
          )}
        </>
      )}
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
  const drawerRef = useRef<HTMLElement>(null)
  useOverlay({ open: mobileDrawerOpen, onClose: () => setMobileDrawerOpen(false), containerRef: drawerRef })
  // 768px 이상으로 넓어지면 닫는다(드로어는 md:hidden — 스크롤 잠금·포커스 트랩이 남지 않게).
  useEffect(() => {
    if (!mobileDrawerOpen) return
    const mq = window.matchMedia('(min-width: 768px)')
    const onChange = (e: MediaQueryListEvent) => {
      if (e.matches) setMobileDrawerOpen(false)
    }
    mq.addEventListener('change', onChange)
    return () => mq.removeEventListener('change', onChange)
  }, [mobileDrawerOpen])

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
          {!collapsed && <span className="text-base font-semibold text-primary">Study Hub</span>}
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

        <nav aria-label="주 메뉴" className="flex flex-1 flex-col gap-1">
          <NavGroup id="nav-group-learn" label="학습" collapsed={collapsed}>
            {LEARN_ITEMS.map((item) => (
              <NavButton key={item.to} item={item} collapsed={collapsed} />
            ))}
          </NavGroup>
          <NavGroup id="nav-group-material" label="자료" collapsed={collapsed} divider>
            {MATERIAL_ITEMS.map((item) => (
              <NavButton key={item.to} item={item} collapsed={collapsed} />
            ))}
            <SuggestionsNavBadge compact={collapsed} />
          </NavGroup>
        <div className="mt-auto flex flex-col gap-1 border-t border-border pt-1">
          {BOTTOM_ITEMS.map((item) => (
            <NavButton key={item.to} item={item} collapsed={collapsed} />
          ))}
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
        </nav>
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
        {/* pt-[calc(...)]가 py-1.5의 상단만 override — PWA standalone 설치 시 상태바와 겹치지 않도록
            viewport-fit=cover(index.html)의 safe-area를 더한다. 브라우저 탭 사용 시 env()=0이라 무변.
            버튼 5개는 44×44 상자(stage-61 §2 G) — 44 + 패딩 12 = 56px. */}
        <header className="flex items-center justify-between gap-2 border-b border-border bg-surface px-4 py-1.5 pt-[calc(0.375rem+env(safe-area-inset-top))] md:hidden print:hidden">
          <div className="flex items-center gap-1.5">
            {/* 좌측 드로어 진입점(S22, F48, 설계 §5·§4.24 ⑥) — 모바일은 사이드바가 없으므로
                여기서 연다. 하단 탭바 5개는 그대로 유지(F39 "탭 추가 금지" 관례). */}
            <button
              type="button"
              onClick={() => setMobileDrawerOpen(true)}
              aria-label="메뉴"
              className="flex h-11 w-11 items-center justify-center rounded text-muted hover:bg-bg hover:text-primary"
            >
              <Icon name="menu" />
            </button>
            <span className="text-base font-semibold text-primary">Study Hub</span>
          </div>
          <div className="flex flex-1 items-center justify-end gap-1">
            <SearchBar variant="mobile" />
            <SuggestionsNavBadge compact header />
            <NavLink
              to="/settings"
              className="flex h-11 w-11 items-center justify-center rounded text-muted hover:bg-bg hover:text-primary"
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
        <nav
          aria-label="하단 탭"
          className="fixed inset-x-0 bottom-0 z-30 flex border-t border-border bg-surface pb-[env(safe-area-inset-bottom)] md:hidden print:hidden"
        >
          {LEARN_ITEMS.map((item) => (
            <NavButton key={item.to} item={item} compact />
          ))}
        </nav>
      </div>

      {/* 좌측 드로어(모바일 전용) — "탭 + 드로어 = 전체 메뉴"(stage-61 §2 B, S49·S55 "중복 노출은 의도" 번복).
          항목 데이터는 사이드바와 같은 배열 — 상단 "자료"(MATERIAL_ITEMS 4 + 제안함) · 하단(휴지통·설정·
          LLM 작업·도움말) = 9항목. 학습 5항목은 하단 탭바에 있다. 헤더 제안함·설정 아이콘은 병존. */}
      {mobileDrawerOpen && (
        <div
          className="fixed inset-0 z-50 flex bg-scrim md:hidden print:hidden"
          onClick={() => setMobileDrawerOpen(false)}
          role="presentation"
        >
          <aside
            ref={drawerRef}
            tabIndex={-1}
            className="flex h-full w-64 max-w-[80vw] flex-col gap-1 overflow-y-auto border-r border-border bg-surface-overlay p-3 pt-[calc(0.75rem+env(safe-area-inset-top))] shadow-overlay outline-none"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label="메뉴"
          >
            <div className="mb-2 flex items-center justify-between px-1">
              <h2 className="text-sm font-semibold text-primary">메뉴</h2>
              <Button
                variant="ghost"
                size="sm"
                iconOnly
                icon="close"
                aria-label="닫기"
                onClick={() => setMobileDrawerOpen(false)}
              />
            </div>
            <NavGroup id="drawer-group-material" label="자료">
              {MATERIAL_ITEMS.map((item) => (
                <NavButton key={item.to} item={item} onClick={() => setMobileDrawerOpen(false)} />
              ))}
              <SuggestionsNavBadge onClick={() => setMobileDrawerOpen(false)} />
            </NavGroup>
            <div className="mt-auto flex flex-col gap-1 border-t border-border pt-1">
              {BOTTOM_ITEMS.map((item) => (
                <NavButton key={item.to} item={item} onClick={() => setMobileDrawerOpen(false)} />
              ))}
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
          </aside>
        </div>
      )}

      <JobCenterPanel open={jobCenterOpen} onClose={() => setJobCenterOpen(false)} />
    </div>
  )
}
