import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { DocumentListItem } from '../api/types'
import TagChip from './TagChip'
import BookmarkButton from './BookmarkButton'
import { Button } from './ui'
import { useMenuDismiss } from '../hooks/useMenuDismiss'

const TYPE_LABEL: Record<string, string> = {
  concept: '개념',
  question: '문제',
  past_question: '기출',
  flashcard: '카드',
}

interface DocCardProps {
  doc: DocumentListItem
  onRequestLink: (documentId: number) => void
  // S51(FB-25) — 탐색 다중 선택. 체크박스는 상시 노출(선택 모드 토글 없음) · shiftKey로 범위 선택.
  selected?: boolean
  onToggleSelect?: (documentId: number, shiftKey: boolean) => void
  // S64(FB-50) — 카드 ⋯ 메뉴 [삭제]. 없으면 항목을 렌더하지 않는다. 뮤테이션은 부모 소유.
  onRequestDelete?: (doc: DocumentListItem) => void
  deleteDisabled?: boolean
  deleting?: boolean
}

export default function DocCard({
  doc,
  onRequestLink,
  selected,
  onToggleSelect,
  onRequestDelete,
  deleteDisabled,
  deleting,
}: DocCardProps) {
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const triggerRef = useRef<HTMLElement>(null)
  const { menuRef, onKeyDown } = useMenuDismiss({
    open: menuOpen,
    onClose: () => setMenuOpen(false),
    triggerRef,
  })

  return (
    <div
      className={`group relative flex flex-col gap-2 rounded-lg border bg-surface p-3 shadow-sm transition-shadow hover:shadow-md ${
        selected ? 'border-accent' : 'border-border'
      } ${deleting ? 'opacity-60' : ''}`}
      aria-busy={deleting ? true : undefined}
      draggable
      onDragStart={(e) => {
        e.dataTransfer.setData('application/x-document-id', String(doc.id))
        e.dataTransfer.effectAllowed = 'link'
      }}
    >
      {/* 1줄 = 체크박스 · 타입 배지 · (빈칸) · 북마크 · ⋯ */}
      <div className="flex items-center gap-2">
        {onToggleSelect && (
          // 터치(pointer: coarse)에서만 히트 영역을 44×44로 확장 — PC 배치 무변(절대 위치 오버레이)
          <label className="relative inline-flex h-4 w-4 shrink-0">
            <span
              aria-hidden="true"
              className="absolute left-1/2 top-1/2 hidden h-11 w-11 -translate-x-1/2 -translate-y-1/2 [@media(pointer:coarse)]:block"
            />
            <input
              type="checkbox"
              checked={selected ?? false}
              aria-label={`${doc.title} 선택`}
              onClick={(e) => e.stopPropagation()}
              onChange={(e) => {
                const shiftKey = (e.nativeEvent as MouseEvent).shiftKey
                onToggleSelect(doc.id, shiftKey)
              }}
              className="relative h-4 w-4 accent-accent"
            />
          </label>
        )}
        <span className="inline-block rounded bg-accent-soft px-1.5 py-0.5 text-xs font-medium text-accent">
          {TYPE_LABEL[doc.type] ?? doc.type}
        </span>

        <div className="ml-auto flex shrink-0 items-center gap-0.5">
          <BookmarkButton documentId={doc.id} bookmarked={doc.bookmarked} size="sm" />
          <div className="relative" onKeyDown={onKeyDown}>
            <Button
              ref={triggerRef}
              variant="ghost"
              size="sm"
              iconOnly
              icon="more"
              aria-label="더보기"
              aria-haspopup="menu"
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen((v) => !v)}
            />
            {menuOpen && (
              <>
                <div className="fixed inset-0 z-10" onClick={() => setMenuOpen(false)} />
                <div
                  ref={menuRef}
                  role="menu"
                  aria-label="문서 메뉴"
                  className="absolute right-0 z-20 mt-1 w-40 rounded-md border border-border bg-surface-overlay py-1 shadow-overlay"
                >
                  <button
                    type="button"
                    role="menuitem"
                    className="block w-full px-3 py-1.5 text-left text-sm text-primary hover:bg-bg"
                    onClick={() => {
                      setMenuOpen(false)
                      onRequestLink(doc.id)
                    }}
                  >
                    분류에 연결
                  </button>
                  {onRequestDelete && (
                    <button
                      type="button"
                      role="menuitem"
                      disabled={deleteDisabled}
                      className="block w-full px-3 py-1.5 text-left text-sm text-wrong hover:bg-bg disabled:opacity-50"
                      onClick={() => {
                        setMenuOpen(false)
                        onRequestDelete(doc)
                      }}
                    >
                      삭제
                    </button>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      {/* 2줄 = 제목(카드 안쪽 폭 전체) */}
      <button
        type="button"
        onClick={() => navigate(`/docs/${doc.id}`)}
        className="w-full text-left"
        title={doc.title}
      >
        <h3 className="line-clamp-2 break-words text-sm font-medium text-primary">{doc.title}</h3>
      </button>

      {doc.tags.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {doc.tags.map((tag) => (
            <TagChip key={tag} label={tag} />
          ))}
        </div>
      )}

      {doc.usage_count > 0 && (
        <span className="text-xs text-muted">{doc.usage_count}곳에서 사용 중</span>
      )}
    </div>
  )
}
