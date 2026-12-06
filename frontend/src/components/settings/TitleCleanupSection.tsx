import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../../api/client'
import { useCreateBackup } from '../../api/backups'
import { useSettings } from '../../api/settings'
import { useTitleCleanupApply, useTitleCleanupPreview } from '../../api/titleCleanup'
import type {
  ExamContextNeed,
  ExamKind,
  SubjectTable,
  TitleCleanupApplyResult,
  TitleCleanupGroup,
  TitleCleanupGroupInput,
  TitleCleanupPreview,
  TitleCleanupReason,
  TitleCleanupRequest,
} from '../../api/types'
import { Badge, Button, Card, Input, Select } from '../ui'
import type { BadgeTone } from '../ui'
import Modal from '../Modal'

// stage-63(지시서 규약 K·L · api §4.36 ④) — 설정 "기출 제목 정리" 구역. exam_ref가 없는 기존 기출의
// 식별 백필 + 제목 재조립(LLM 0). 흐름: [정리 대상 확인] → 묶음 빈 칸·과목 표 → [미리보기 갱신] →
// 전/후 표 → [적용](확인 모달 + 적용 전 백업) → 결과 + [변경 내역 내려받기].
// 미리보기는 변경 0 — 입력·제외를 바꾸면 "미리보기와 어긋남"이라 [적용]은 갱신 전까지 잠근다.

const KINDS: ExamKind[] = ['필기', '실기']
const COLLAPSE_AT = 20

interface GroupDraft {
  cert: string
  year: string
  round: string
  kind: ExamKind | ''
}

interface SubjectRow {
  from: string
  to: string
  name: string
}

type SubjectRows = Record<string, Record<ExamKind, SubjectRow[]>>

const REASON_LABEL: Record<TitleCleanupReason, { label: string; tone: BadgeTone }> = {
  ok: { label: '변경', tone: 'correct' },
  unchanged: { label: '식별만 채움', tone: 'neutral' },
  no_number: { label: '번호 없음', tone: 'warning' },
  needs_input: { label: '입력 필요', tone: 'warning' },
  excluded: { label: '제외', tone: 'neutral' },
}

function errMsg(e: unknown, fallback: string) {
  return e instanceof ApiError ? e.message : fallback
}

function emptyKinds(): Record<ExamKind, SubjectRow[]> {
  return { 필기: [], 실기: [] }
}

function toRows(table: SubjectTable): SubjectRows {
  const rows: SubjectRows = {}
  for (const [cert, kinds] of Object.entries(table)) {
    const entry = emptyKinds()
    for (const kind of KINDS) {
      entry[kind] = (kinds[kind] ?? []).map((r) => ({ from: String(r.from), to: String(r.to), name: r.name }))
    }
    rows[cert] = entry
  }
  return rows
}

// 완성된 행만(정수 from ≤ to · 이름 있음) 요청에 싣는다 — 덜 쓴 행은 무시(서버 422 방지).
// 대상 종목 = 묶음에 입력된(공백 아닌) 종목만 — "" 키·설정에만 있는 다른 종목은 보내지 않는다.
// "활성" 구분(live) = 처음에 행이 있었거나 사용자가 편집한 구분 — 행이 0개여도 빈 배열로 보낸다
// (서버: 키가 있으면 빈 목록도 권위 → 설정 표·제안으로 되돌아가지 않음). 처음부터 비어 있던 구분은 생략.
const liveKey = (cert: string, kind: ExamKind) => `${cert}\u0000${kind}`

function liveFrom(rows: SubjectRows): Set<string> {
  const set = new Set<string>()
  for (const [cert, kinds] of Object.entries(rows)) {
    for (const kind of KINDS) if (kinds[kind].length > 0) set.add(liveKey(cert, kind))
  }
  return set
}

function toTable(rows: SubjectRows, allowed: Set<string>, live: Set<string>): SubjectTable {
  const table: SubjectTable = {}
  for (const [cert, kinds] of Object.entries(rows)) {
    if (!cert || !allowed.has(cert)) continue
    const entry: SubjectTable[string] = {}
    for (const kind of KINDS) {
      const ranges = kinds[kind]
        .map((r) => ({ from: Number(r.from), to: Number(r.to), name: r.name.trim() }))
        .filter((r) => Number.isInteger(r.from) && Number.isInteger(r.to) && r.from >= 1 && r.to >= r.from && r.name)
      if (ranges.length > 0 || live.has(liveKey(cert, kind))) entry[kind] = ranges
    }
    if (Object.keys(entry).length > 0) table[cert] = entry
  }
  return table
}

function downloadJson(filename: string, data: unknown) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export default function TitleCleanupSection() {
  const settingsQuery = useSettings()
  const previewMut = useTitleCleanupPreview()
  const applyMut = useTitleCleanupApply()
  const createBackup = useCreateBackup()

  const [preview, setPreview] = useState<TitleCleanupPreview | null>(null)
  const [drafts, setDrafts] = useState<Record<string, GroupDraft>>({})
  const [subjectRows, setSubjectRows] = useState<SubjectRows>({})
  // 가장 최근 응답의 제안 표(종목 키별) — 새로 입력한 종목에 표가 전혀 없을 때만 채운다.
  const [proposalRows, setProposalRows] = useState<SubjectRows>({})
  const [liveKinds, setLiveKinds] = useState<Set<string>>(new Set())
  // 묶음별 "사용자 입력 칸" = 받은 응답들의 needs 합집합(첫 응답 기준 시작 · 빠진 것은 제거하지 않음).
  const [inputKeys, setInputKeys] = useState<Record<string, Set<ExamContextNeed>>>({})
  const [kindTab, setKindTab] = useState<ExamKind>('필기')
  const [excluded, setExcluded] = useState<Set<number>>(new Set())
  const [dirty, setDirty] = useState(false)
  const [showAll, setShowAll] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [backupFirst, setBackupFirst] = useState(true)
  const [applying, setApplying] = useState(false)
  const [result, setResult] = useState<TitleCleanupApplyResult | null>(null)

  function buildRequest(
    nextDrafts = drafts,
    nextRows = subjectRows,
    nextExcluded = excluded,
    live = liveKinds,
  ): TitleCleanupRequest {
    const groups: TitleCleanupGroupInput[] = []
    for (const [key, d] of Object.entries(nextDrafts)) {
      const g: TitleCleanupGroupInput = { key }
      if (d.cert.trim()) g.cert = d.cert.trim()
      if (d.year.trim() && Number.isInteger(Number(d.year))) g.year = Number(d.year)
      if (d.round.trim() && Number.isInteger(Number(d.round))) g.round = Number(d.round)
      if (d.kind) g.kind = d.kind
      if (Object.keys(g).length > 1) groups.push(g)
    }
    const req: TitleCleanupRequest = {}
    if (groups.length > 0) req.groups = groups
    const table = toTable(
      nextRows,
      new Set(Object.values(nextDrafts).map((d) => d.cert.trim()).filter(Boolean)),
      live,
    )
    if (Object.keys(table).length > 0) req.subjects = table
    if (nextExcluded.size > 0) req.exclude_ids = [...nextExcluded]
    return req
  }

  // 응답으로 묶음 입력값·과목 표를 채우고, 채운 결과(다음 요청 조립용)를 돌려준다.
  function seedFromResponse(
    data: TitleCleanupPreview,
    first: boolean,
    baseDrafts: Record<string, GroupDraft>,
    baseRows: SubjectRows,
  ) {
    // 사용자가 이미 입력한 묶음 값은 유지하고, 처음 보는 묶음만 서버 값(+종목 제안)으로 채운다.
    const nextDrafts = { ...baseDrafts }
    for (const g of data.groups) {
      if (nextDrafts[g.key]) continue
      nextDrafts[g.key] = {
        cert: g.cert ?? g.cert_suggestion ?? '',
        year: g.year != null ? String(g.year) : '',
        round: g.round != null ? String(g.round) : '',
        kind: g.kind ?? '',
      }
    }
    setDrafts(nextDrafts)
    setInputKeys((prev) => {
      const next: Record<string, Set<ExamContextNeed>> = first ? {} : { ...prev }
      for (const g of data.groups) next[g.key] = new Set([...(next[g.key] ?? []), ...g.needs])
      return next
    })
    const proposal: SubjectTable = {}
    for (const [cert, kinds] of Object.entries(data.subject_proposal ?? {})) {
      proposal[cert] = {}
      for (const kind of KINDS) {
        const list = kinds[kind]
        if (list) proposal[cert][kind] = list.map(({ from, to, name }) => ({ from, to, name }))
      }
    }
    const proposalOnly = toRows(proposal)
    setProposalRows(proposalOnly)
    let nextRows: SubjectRows
    if (first) {
      // 과목 표 초기값 = 설정 표(있으면) → 서버 제안. 사용자가 확인·수정한다. 키 ""(종목 미정) 제안은
      // 종목을 입력하는 순간 그 종목 키로 옮겨진다(patchDraft).
      const saved = settingsQuery.data?.['exam.profiles'] ?? {}
      for (const [cert, prof] of Object.entries(saved)) {
        if (prof.subjects && Object.keys(prof.subjects).length > 0) proposal[cert] = prof.subjects
      }
      nextRows = toRows(proposal)
      setLiveKinds(liveFrom(nextRows))
    } else {
      // 사용자 편집 유지 — 표가 전혀 없는 입력 종목만 응답 제안으로 채운다.
      nextRows = { ...baseRows }
      const added: SubjectRows = {}
      for (const d of Object.values(nextDrafts)) {
        const c = d.cert.trim()
        if (c && !nextRows[c] && proposalOnly[c]) {
          nextRows[c] = proposalOnly[c]
          added[c] = proposalOnly[c]
        }
      }
      if (Object.keys(added).length > 0) setLiveKinds((prev) => new Set([...prev, ...liveFrom(added)]))
    }
    setSubjectRows(nextRows)
    return { drafts: nextDrafts, rows: nextRows }
  }

  function runPreview(first: boolean, req: TitleCleanupRequest = buildRequest()) {
    setError(null)
    setResult(null)
    previewMut.mutate(req, {
      onSuccess: (data) => {
        const seeded = seedFromResponse(data, first, drafts, subjectRows)
        setPreview(data)
        setDirty(false)
        if (!first) return
        // 첫 응답은 종목 없이 계산돼 ready가 0이다 — 제안값을 채웠으면 그 입력으로 1회만 다시 요청한다.
        const nextReq = buildRequest(seeded.drafts, seeded.rows, excluded, liveFrom(seeded.rows))
        if (JSON.stringify(nextReq) === JSON.stringify(req)) return
        setDirty(true) // 재요청이 실패하면 "갱신해야 적용" 안내가 그대로 보이게
        previewMut.mutate(nextReq, {
          onSuccess: (data2) => {
            seedFromResponse(data2, false, seeded.drafts, seeded.rows)
            setPreview(data2)
            setDirty(false)
          },
          onError: (e) => setError(errMsg(e, '미리보기를 갱신하지 못했습니다.')),
        })
      },
      onError: (e) => setError(errMsg(e, '정리 대상을 확인하지 못했습니다.')),
    })
  }

  function patchDraft(key: string, patch: Partial<GroupDraft>) {
    if (patch.cert !== undefined) {
      const oldCert = (drafts[key]?.cert ?? '').trim()
      const newCert = patch.cert.trim()
      const usedElsewhere = Object.entries(drafts).some(([k, d]) => k !== key && d.cert.trim() === oldCert)
      if (oldCert !== newCert) {
        // 종목 이름이 바뀌면 옛 키의 표를 새 키로 옮긴다(글자 단위 입력에도 따라감). 새 키에 이미 표가
        // 있으면(설정 저장분) 그대로 두고, 다른 묶음이 옛 키를 쓰면 옛 표는 남긴다.
        const moved = !subjectRows[newCert] && !!subjectRows[oldCert]
        const filled = !subjectRows[newCert] && !subjectRows[oldCert] && !!newCert && !!proposalRows[newCert]
        setLiveKinds((prev) => {
          const next = new Set(prev)
          for (const kind of KINDS) {
            if (moved && prev.has(liveKey(oldCert, kind))) next.add(liveKey(newCert, kind))
            if (moved && !usedElsewhere) next.delete(liveKey(oldCert, kind))
          }
          if (filled) for (const k of liveFrom({ [newCert]: proposalRows[newCert] })) next.add(k)
          return next
        })
        setSubjectRows((prev) => {
          const next = { ...prev }
          if (!next[newCert]) {
            if (next[oldCert]) next[newCert] = next[oldCert]
            else if (newCert && proposalRows[newCert]) next[newCert] = proposalRows[newCert]
          }
          if (!usedElsewhere && next[oldCert] && oldCert !== newCert) delete next[oldCert]
          return next
        })
      }
    }
    setDrafts((prev) => ({ ...prev, [key]: { ...prev[key], ...patch } }))
    setDirty(true)
  }

  function markLive(cert: string, kind: ExamKind) {
    setLiveKinds((prev) => (prev.has(liveKey(cert, kind)) ? prev : new Set(prev).add(liveKey(cert, kind))))
  }

  function patchRow(cert: string, kind: ExamKind, i: number, patch: Partial<SubjectRow>) {
    markLive(cert, kind)
    setSubjectRows((prev) => {
      const entry = prev[cert] ?? emptyKinds()
      const list = entry[kind].map((r, idx) => (idx === i ? { ...r, ...patch } : r))
      return { ...prev, [cert]: { ...entry, [kind]: list } }
    })
    setDirty(true)
  }

  function addRow(cert: string, kind: ExamKind) {
    markLive(cert, kind)
    setSubjectRows((prev) => {
      const entry = prev[cert] ?? emptyKinds()
      const last = entry[kind][entry[kind].length - 1]
      const start = last && Number.isInteger(Number(last.to)) ? String(Number(last.to) + 1) : ''
      return { ...prev, [cert]: { ...entry, [kind]: [...entry[kind], { from: start, to: '', name: '' }] } }
    })
    setDirty(true)
  }

  function removeRow(cert: string, kind: ExamKind, i: number) {
    markLive(cert, kind)
    setSubjectRows((prev) => {
      const entry = prev[cert] ?? emptyKinds()
      return { ...prev, [cert]: { ...entry, [kind]: entry[kind].filter((_, idx) => idx !== i) } }
    })
    setDirty(true)
  }

  function toggleExclude(id: number) {
    setExcluded((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
    setDirty(true)
  }

  // 과목 표를 편집할 종목 = 표에 있는 종목 + 묶음에 입력한 종목.
  const certs = useMemo(() => {
    const set = new Set<string>()
    for (const d of Object.values(drafts)) if (d.cert.trim()) set.add(d.cert.trim())
    return [...set]
  }, [drafts])

  async function handleConfirmApply() {
    if (!preview) return
    setError(null)
    setApplying(true)
    if (backupFirst) {
      try {
        await createBackup.mutateAsync()
      } catch (e) {
        // 백업이 실패하면 적용하지 않는다(규약 K — 되돌리기 수단이 없는 변경).
        setError(`백업에 실패해 적용하지 않았습니다 — ${errMsg(e, '백업을 만들지 못했습니다.')}`)
        setConfirmOpen(false)
        setApplying(false)
        return
      }
    }
    try {
      const data = await applyMut.mutateAsync({ ...buildRequest(), expected_ready: preview.summary.ready })
      setResult(data)
      setPreview(null)
      setConfirmOpen(false)
    } catch (e) {
      const stale = e instanceof ApiError && e.status === 409
      setError(stale ? '미리보기 이후 데이터가 바뀌었습니다 — 미리보기를 다시 갱신하세요.' : errMsg(e, '적용에 실패했습니다.'))
      setConfirmOpen(false)
      if (stale) setDirty(true)
    } finally {
      setApplying(false)
    }
  }

  const items = preview?.items ?? []
  const visibleItems = showAll ? items : items.slice(0, COLLAPSE_AT)
  const noTarget = preview != null && preview.summary.target === 0

  return (
    <Card as="section">
      <h3 className="mb-1 text-sm font-semibold text-primary">기출 제목 정리</h3>
      <p className="mb-3 text-xs text-muted">
        시험 정보가 없는 기존 기출의 제목을 규칙(회차·번호·과목)대로 다시 만들고 시험 정보를 채웁니다. 본문·정답은 바뀌지
        않으며, 중복이 겹쳐도 자동으로 지우지 않습니다.
      </p>

      <div className="flex flex-wrap items-center gap-2">
        <Button size="sm" variant="secondary" loading={previewMut.isPending} onClick={() => runPreview(preview == null)}>
          {preview ? '미리보기 갱신' : '정리 대상 확인'}
        </Button>
        {preview && dirty && <span className="text-xs text-warning">입력이 바뀌었습니다 — 미리보기를 갱신해야 적용할 수 있습니다.</span>}
      </div>

      {error && <p className="mt-2 text-xs text-wrong">{error}</p>}
      {noTarget && <p className="mt-3 text-sm text-muted">정리할 기출이 없습니다.</p>}

      {preview && !noTarget && (
        <div className="mt-4 flex flex-col gap-4">
          <p className="text-xs text-muted">
            대상 {preview.summary.target}건 · 변경 가능 {preview.summary.ready}건 · 입력·확인 필요 {preview.summary.unresolved}건
            {preview.summary.conflict > 0 && ` · 식별 겹침 ${preview.summary.conflict}건`}
          </p>

          {/* 묶음 표 — 서버가 못 채운 칸(needs)만 입력, 나머지는 값 표시. 390px에서는 카드로 세로 쌓기. */}
          <div className="flex flex-col gap-2">
            <p className="text-xs font-semibold text-muted">묶음</p>
            {preview.groups.map((g) => (
              <GroupCard key={g.key} group={g} draft={drafts[g.key]} inputs={inputKeys[g.key] ?? new Set(g.needs)} onPatch={(p) => patchDraft(g.key, p)} />
            ))}
          </div>

          {/* 과목 표 편집 */}
          <div className="flex flex-col gap-2">
            <p className="text-xs font-semibold text-muted">과목 표 (문항 번호 구간 → 과목 이름)</p>
            <p className="text-xs text-muted">기존 제목의 [과목] 표기에서 만든 제안입니다 — 확인하고 고치세요. 표가 없으면 제목에 [과목]을 붙이지 않습니다.</p>
            {certs.length === 0 && <p className="text-xs text-muted">종목을 입력하면 과목 표를 편집할 수 있습니다.</p>}
            {certs.map((cert) => (
              <div key={cert} className="rounded border border-border bg-bg p-2">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <span className="text-sm font-medium text-primary">{cert}</span>
                  <div className="flex gap-1">
                    {KINDS.map((k) => (
                      <Button
                        key={k}
                        size="sm"
                        variant={kindTab === k ? 'primary' : 'secondary'}
                        onClick={() => setKindTab(k)}
                      >
                        {k}
                      </Button>
                    ))}
                  </div>
                </div>
                <div className="flex flex-col gap-2">
                  {(subjectRows[cert]?.[kindTab] ?? []).map((row, i) => (
                    <div key={i} className="grid grid-cols-[4.5rem_4.5rem_minmax(0,1fr)_auto] items-center gap-2">
                      <Input
                        aria-label="시작 번호"
                        inputMode="numeric"
                        placeholder="시작"
                        value={row.from}
                        onChange={(e) => patchRow(cert, kindTab, i, { from: e.target.value })}
                      />
                      <Input
                        aria-label="끝 번호"
                        inputMode="numeric"
                        placeholder="끝"
                        value={row.to}
                        onChange={(e) => patchRow(cert, kindTab, i, { to: e.target.value })}
                      />
                      <Input
                        aria-label="과목 이름"
                        placeholder="과목 이름"
                        maxLength={20}
                        value={row.name}
                        onChange={(e) => patchRow(cert, kindTab, i, { name: e.target.value })}
                      />
                      <Button
                        iconOnly
                        icon="close"
                        variant="ghost"
                        size="sm"
                        aria-label="구간 삭제"
                        onClick={() => removeRow(cert, kindTab, i)}
                      />
                    </div>
                  ))}
                  <div>
                    <Button size="sm" variant="secondary" onClick={() => addRow(cert, kindTab)}>
                      구간 추가
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* 식별 겹침 — 표시만(정리는 사용자가 탐색에서) */}
          {preview.conflicts.length > 0 && (
            <div className="rounded border border-warning bg-accent-soft px-3 py-2 text-xs text-primary">
              <p className="mb-1 font-semibold text-warning">
                적용하면 같은 시험 문항이 되는 문서가 {preview.conflicts.length}묶음 있습니다.
              </p>
              <p className="mb-1 text-muted">자동으로 합치거나 지우지 않습니다 — 탐색에서 직접 정리하세요.</p>
              <ul className="flex flex-col gap-0.5">
                {preview.conflicts.map((c) => (
                  <li key={c.exam_ref} className="break-words">
                    {c.exam_ref.split('|').join(' · ')}:{' '}
                    {c.document_ids.map((id, i) => (
                      <span key={id}>
                        {i > 0 && ', '}
                        <Link to={`/docs/${id}`} className="text-accent hover:underline">
                          #{id}
                        </Link>
                      </span>
                    ))}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* 전/후 표 — 2줄 카드 */}
          <div className="flex flex-col gap-2">
            <p className="text-xs font-semibold text-muted">바뀔 제목</p>
            {visibleItems.map((it) => {
              const reason = REASON_LABEL[it.reason]
              const isExcluded = excluded.has(it.id) || it.reason === 'excluded'
              return (
                <div key={it.id} className="rounded border border-border bg-bg p-2 text-xs">
                  <div className="mb-1 flex flex-wrap items-center gap-2">
                    <span className="font-medium text-primary">{it.doc_no}</span>
                    <Badge tone={reason.tone}>{reason.label}</Badge>
                    <label className="ml-auto flex items-center gap-1 text-muted">
                      <input type="checkbox" checked={isExcluded} onChange={() => toggleExclude(it.id)} />
                      제외
                    </label>
                  </div>
                  <p className="break-words text-muted">{it.old_title}</p>
                  {it.new_title != null && it.new_title !== it.old_title && (
                    <p className="break-words text-primary">→ {it.new_title}</p>
                  )}
                </div>
              )
            })}
            {items.length > COLLAPSE_AT && (
              <div>
                <Button size="sm" variant="ghost" onClick={() => setShowAll((v) => !v)}>
                  {showAll ? '접기' : `전체 보기 (${items.length}건)`}
                </Button>
              </div>
            )}
          </div>

          <div className="flex justify-end">
            <Button
              disabled={dirty || preview.summary.ready === 0 || applying}
              onClick={() => {
                setError(null)
                setConfirmOpen(true)
              }}
            >
              적용
            </Button>
          </div>
        </div>
      )}

      {result && (
        <div className="mt-4 flex flex-col gap-2 rounded border border-border bg-bg p-3 text-sm">
          <p className="text-primary">
            제목·시험 정보를 {result.updated}건 바꾸고, {result.unchanged}건은 시험 정보만 채웠으며, {result.skipped}건은 건너뛰었습니다.
          </p>
          <div>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => downloadJson(`title-cleanup-${new Date().toISOString().slice(0, 10)}.json`, result.changes)}
            >
              변경 내역 내려받기
            </Button>
          </div>
          <p className="text-xs text-muted">남은 대상이 있으면 [정리 대상 확인]으로 다시 확인하세요.</p>
        </div>
      )}

      {confirmOpen && preview && (
        <Modal
          title="기출 제목 정리 적용"
          onClose={() => !applying && setConfirmOpen(false)}
          footer={
            <>
              <Button variant="secondary" disabled={applying} onClick={() => setConfirmOpen(false)}>
                취소
              </Button>
              <Button loading={applying} onClick={handleConfirmApply}>
                적용
              </Button>
            </>
          }
        >
          <p className="mb-3 text-sm">
            {preview.summary.ready}건의 제목과 시험 정보를 바꿉니다 — 본문·정답은 그대로입니다.
          </p>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={backupFirst} onChange={(e) => setBackupFirst(e.target.checked)} />
            적용 전에 백업 만들기
          </label>
          <p className="mt-2 text-xs text-muted">제목 이력은 따로 남지 않습니다 — 백업과 변경 내역 파일이 되돌리기 수단입니다.</p>
        </Modal>
      )}
    </Card>
  )
}

function GroupCard({
  group,
  draft,
  inputs,
  onPatch,
}: {
  group: TitleCleanupGroup
  draft: GroupDraft | undefined
  // 지금까지 받은 응답들의 needs 합집합 — 이 칸들은 값이 채워져도 계속 입력칸으로 둔다.
  inputs: Set<ExamContextNeed>
  onPatch: (patch: Partial<GroupDraft>) => void
}) {
  // 현재 응답에서 아직 비어 있는 칸 = "입력 필요" 강조(채워진 입력칸과 구분).
  const needs = new Set(group.needs)
  const lab = (k: ExamContextNeed) => (needs.has(k) ? 'text-warning' : 'text-muted')
  const need = (k: ExamContextNeed) => (needs.has(k) ? ' (입력 필요)' : '')
  const d = draft ?? { cert: '', year: '', round: '', kind: '' as const }
  const title = group.key === 'unknown' ? '식별 불명' : group.key
  return (
    <div className="rounded border border-border bg-bg p-2">
      <p className="mb-2 text-xs text-primary">
        <span className="font-medium">{title}</span> <span className="text-muted">· {group.count}건</span>
      </p>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        {inputs.has('cert') ? (
          <label className={`flex flex-col gap-1 text-xs ${lab("cert")}`}>
            종목{need("cert")}
            <Input value={d.cert} onChange={(e) => onPatch({ cert: e.target.value })} maxLength={40} placeholder="종목" />
          </label>
        ) : (
          <FixedValue label="종목" value={group.cert} />
        )}
        {inputs.has('year') ? (
          <label className={`flex flex-col gap-1 text-xs ${lab("year")}`}>
            연도{need("year")}
            <Input value={d.year} inputMode="numeric" maxLength={4} onChange={(e) => onPatch({ year: e.target.value })} placeholder="연도" />
          </label>
        ) : (
          <FixedValue label="연도" value={group.year} />
        )}
        {inputs.has('round') ? (
          <label className={`flex flex-col gap-1 text-xs ${lab("round")}`}>
            {group.date ? `${group.date} = □회` : '회차'}{need("round")}
            <Input value={d.round} inputMode="numeric" maxLength={2} onChange={(e) => onPatch({ round: e.target.value })} placeholder="회차" />
          </label>
        ) : (
          <FixedValue label="회차" value={group.round} />
        )}
        {inputs.has('kind') ? (
          <label className={`flex flex-col gap-1 text-xs ${lab("kind")}`}>
            필기/실기{need("kind")}
            <Select wrapperClassName="w-full" value={d.kind} onChange={(e) => onPatch({ kind: e.target.value as ExamKind | '' })}>
              <option value="">선택</option>
              <option value="필기">필기</option>
              <option value="실기">실기</option>
            </Select>
          </label>
        ) : (
          <FixedValue label="구분" value={group.kind} />
        )}
      </div>
    </div>
  )
}

function FixedValue({ label, value }: { label: string; value: string | number | null }) {
  return (
    <p className="text-xs text-muted">
      {label}: <span className="text-primary">{value ?? '-'}</span>
    </p>
  )
}
