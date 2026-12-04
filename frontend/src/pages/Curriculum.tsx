import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  useCategoryTree,
  useCategoryTreePipeline,
  useCreateCategory,
  useDeleteCategory,
  useMoveCategory,
  useUpdateCategory,
} from '../api/categories'
import { ApiError } from '../api/client'
import ProgressBar from '../components/ProgressBar'
import CategoryFormModal from '../components/CategoryFormModal'
import MoveCategoryModal from '../components/MoveCategoryModal'
import DeleteCategoryModal from '../components/DeleteCategoryModal'
import { Button, PageContainer, Skeleton } from '../components/ui'
import type { CategoryNode, CategoryStageProgress } from '../api/types'

// 하위 포함 타입별 문서 수 줄(F-1) — 0인 타입은 생략, 셋 다 0 = '문서 없음'.
function typeCountText(sp: CategoryStageProgress): string {
  const parts: string[] = []
  if (sp.concept.total > 0) parts.push(`개념 ${sp.concept.total}`)
  if (sp.question.total > 0) parts.push(`문제 ${sp.question.total}`)
  if (sp.past_question.total > 0) parts.push(`기출 ${sp.past_question.total}`)
  return parts.length > 0 ? parts.join(' · ') : '문서 없음'
}

function errMsg(e: unknown, fallback: string) {
  return e instanceof ApiError ? e.message : fallback
}

type ModalState =
  | { kind: 'none' }
  | { kind: 'add-category' }
  | { kind: 'rename-category'; node: CategoryNode }
  | { kind: 'move-category'; node: CategoryNode }
  | { kind: 'delete-category'; node: CategoryNode }

// 설계 §5.4 — 최상위(자격증) 카드 목록 → 시험 선택.
// S4: 편집 모드 토글 시 [+ 시험 추가] + 카드별 [수정]·[이동]·[삭제] — 탐색과 동일한 공용 모달/API 재사용.
export default function CurriculumPage() {
  const treeQuery = useCategoryTree()
  // 파이프라인 집계는 선택 오버레이 — 로딩·실패면 타입별 수 줄만 생략(직계 수로 대체하지 않는다).
  const pipelineQuery = useCategoryTreePipeline()
  const [editMode, setEditMode] = useState(false)
  const [modal, setModal] = useState<ModalState>({ kind: 'none' })
  const [modalError, setModalError] = useState<string | null>(null)

  const createCategory = useCreateCategory()
  const updateCategory = useUpdateCategory()
  const moveCategory = useMoveCategory()
  const deleteCategory = useDeleteCategory()

  function closeModal() {
    setModal({ kind: 'none' })
    setModalError(null)
  }

  if (treeQuery.isLoading) {
    return (
      <PageContainer>
        <h1 className="ui-sr-only">커리큘럼</h1>
        <Skeleton variant="card" />
      </PageContainer>
    )
  }
  if (treeQuery.isError) {
    return (
      <div>
        <h1 className="ui-sr-only">커리큘럼</h1>
        <p className="p-4 text-sm text-wrong">
          {errMsg(treeQuery.error, '분류를 불러오지 못했습니다. 백엔드가 실행 중인지 확인하세요.')}
        </p>
      </div>
    )
  }

  const nodes = treeQuery.data ?? []
  const spMap = new Map<number, CategoryStageProgress>()
  for (const n of pipelineQuery.data ?? []) if (n.stage_progress) spMap.set(n.id, n.stage_progress)

  return (
    <PageContainer>
      <div className="mb-4 flex items-center justify-between gap-2">
        <h1 className="text-xl font-semibold text-primary">커리큘럼</h1>
        <Button
          variant="secondary"
          size="sm"
          iconLeft="pencil"
          onClick={() => setEditMode((v) => !v)}
          aria-pressed={editMode}
          className={`shrink-0 ${editMode ? '!border-accent !bg-accent-soft !text-accent hover:opacity-90' : ''}`}
          title="분류 편집 모드"
        >
          편집
        </Button>
      </div>

      {editMode && (
        <Button
          variant="secondary"
          fullWidth
          onClick={() => setModal({ kind: 'add-category' })}
          className="mb-4 !border-dashed !border-accent !bg-accent-soft !text-accent hover:opacity-90"
        >
          + 시험 추가
        </Button>
      )}

      {nodes.length === 0 && (
        <p className="text-sm text-muted">등록된 분류가 없습니다. 탐색에서 분류를 먼저 추가하세요.</p>
      )}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {nodes.map((node) => (
          <div
            key={node.id}
            className="flex flex-col gap-2 rounded-lg border border-border bg-surface p-4 shadow-sm transition-shadow hover:shadow-md"
          >
            <Link to={`/curriculum/${node.id}`} className="flex flex-col gap-2">
              <div className="flex items-center justify-between gap-2">
                <h2 className="truncate text-base font-medium text-primary">{node.name}</h2>
                {node.level_hint && <span className="shrink-0 text-xs text-muted">{node.level_hint}</span>}
              </div>
              {spMap.has(node.id) && (
                <span className="text-xs text-muted">{typeCountText(spMap.get(node.id)!)}</span>
              )}
              {node.progress != null && (
                <ProgressBar value={node.progress} label={`진도 ${Math.round(node.progress * 100)}%`} />
              )}
              {node.exam_date && <span className="text-xs text-muted">시험일 {node.exam_date}</span>}
            </Link>
            {editMode && (
              <div className="flex flex-wrap gap-1.5 border-t border-border pt-2">
                <Button
                  variant="secondary"
                  size="sm"
                  iconLeft="pencil"
                  onClick={() => setModal({ kind: 'rename-category', node })}
                >
                  수정
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  iconLeft="swap"
                  onClick={() => setModal({ kind: 'move-category', node })}
                >
                  이동
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  iconLeft="trash"
                  className="text-wrong"
                  onClick={() => setModal({ kind: 'delete-category', node })}
                >
                  삭제
                </Button>
              </div>
            )}
          </div>
        ))}
      </div>

      {modal.kind === 'add-category' && (
        <CategoryFormModal
          title="최상위 분류(시험) 추가"
          submitLabel="추가"
          submitting={createCategory.isPending}
          errorMessage={modalError}
          onClose={closeModal}
          onSubmit={(values) => {
            setModalError(null)
            createCategory.mutate(
              { parent_id: null, ...values },
              {
                onSuccess: closeModal,
                onError: (e) => setModalError(errMsg(e, '분류 생성에 실패했습니다.')),
              },
            )
          }}
        />
      )}

      {modal.kind === 'rename-category' && (
        <CategoryFormModal
          title={`"${modal.node.name}" 수정`}
          submitLabel="수정"
          initial={{
            name: modal.node.name,
            level_hint: modal.node.level_hint,
            exam_date: modal.node.exam_date,
          }}
          submitting={updateCategory.isPending}
          errorMessage={modalError}
          onClose={closeModal}
          onSubmit={(values) => {
            if (modal.kind !== 'rename-category') return
            setModalError(null)
            updateCategory.mutate(
              { id: modal.node.id, ...values },
              {
                onSuccess: closeModal,
                onError: (e) => setModalError(errMsg(e, '수정에 실패했습니다.')),
              },
            )
          }}
        />
      )}

      {modal.kind === 'move-category' && (
        <MoveCategoryModal
          node={modal.node}
          allNodes={nodes}
          submitting={moveCategory.isPending}
          errorMessage={modalError}
          onClose={closeModal}
          onSubmit={(parentId, sortOrder) => {
            if (modal.kind !== 'move-category') return
            setModalError(null)
            moveCategory.mutate(
              { id: modal.node.id, parent_id: parentId, sort_order: sortOrder },
              {
                onSuccess: closeModal,
                onError: (e) => setModalError(errMsg(e, '이동할 수 없습니다 (자기 자신/자손 하위로는 이동 불가).')),
              },
            )
          }}
        />
      )}

      {modal.kind === 'delete-category' && (
        <DeleteCategoryModal
          node={modal.node}
          allNodes={nodes}
          submitting={deleteCategory.isPending}
          errorMessage={modalError}
          onClose={closeModal}
          onConfirm={(opts) => {
            if (modal.kind !== 'delete-category') return
            setModalError(null)
            deleteCategory.mutate(
              { id: modal.node.id, ...opts },
              {
                onSuccess: closeModal,
                onError: (e) => setModalError(e.message),
              },
            )
          }}
        />
      )}
    </PageContainer>
  )
}
