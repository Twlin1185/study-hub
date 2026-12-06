"""기존 기출 일괄 정리 — 식별 백필 + 제목 재조립 (stage-63 규약 K · 설계 §4.36).

대상 = 활성 `past_question` 중 `exam_ref IS NULL`. LLM 0 · 본문·보기·정답·해설·태그·분류·블록
무접촉 · 제목·`exam_ref`만 갱신 · 물리 삭제 0(불변 규칙 3). `preview`는 변경 0(순수 조회),
`apply`는 같은 계산을 다시 해 `expected_ready`와 다르면 409(`stale_preview`) · 같으면 한 트랜잭션.

판단(보고 대상):
- 묶음(group) 키 = 추정된 `연도-회차`(`2020-4`) → `날짜`(`2022-04-24`) → `unknown`.
- 채움 순서 = 제목·source_detail 추정값 → 요청 `groups` 값 → 설정 표(날짜 → 회차). 요청이 추정값을
  덮어쓰지 않는다("빈 칸 채움").
- 종목은 추정하지 않는다 — 요청 `groups[].cert`만 쓴다(`cert_suggestion`은 제안일 뿐).
- `subject_proposal`의 키 = 그 문서 묶음의 요청 종목 → 없으면 `cert_suggestion` → 없으면 빈 문자열 `""`.
- 과목 우선순위 = 요청 `subjects`(키가 있으면 빈 목록이어도 권위) → 설정 표(비어 있지 않으면) → 제안값.
- `conflicts` = 적용 대상(ok·unchanged)끼리 + 이미 DB의 활성 문서가 가진 같은 `exam_ref`까지 포함한 2건 이상.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

import models
from exceptions import ConflictError
from schemas.title_cleanup import (
    TitleCleanupApplyRequest,
    TitleCleanupApplyResult,
    TitleCleanupPreview,
    TitleCleanupRequest,
)
from services import doc_identity, settings_service

_SUBJECT_TAIL_RE = re.compile(r"\[([^\[\]]{1,20})\]\s*$")
_ROUND_ROUND_RE = re.compile(r"^(\d{4})-(\d{1,2})$")


def _group_key(inferred: dict) -> str:
    if inferred.get("year") and inferred.get("round"):
        return f"{inferred['year']}-{inferred['round']}"
    if inferred.get("date"):
        return inferred["date"]
    return "unknown"


def _root_name_map(db: Session, doc_ids: List[int]) -> Dict[int, List[str]]:
    """문서 id → 연결된 분류의 최상위 이름 목록."""
    if not doc_ids:
        return {}
    cats = {cid: (pid, name) for cid, pid, name in db.execute(select(models.Category.id, models.Category.parent_id, models.Category.name))}

    def root_of(cid: int) -> Optional[str]:
        seen = set()
        cur = cid
        while cur in cats and cur not in seen:
            seen.add(cur)
            pid, name = cats[cur]
            if pid is None:
                return name
            cur = pid
        return None

    out: Dict[int, List[str]] = defaultdict(list)
    rows = db.execute(
        select(models.CategoryDocument.document_id, models.CategoryDocument.category_id).where(
            models.CategoryDocument.document_id.in_(doc_ids)
        )
    ).all()
    for doc_id, cid in rows:
        name = root_of(cid)
        if name:
            out[doc_id].append(name)
    return out


def _propose_subjects(entries: List[Tuple[str, str, int, str]]) -> Dict[str, Dict[str, List[dict]]]:
    """`(종목키, 구분, 번호, 과목)` 목록 → 연속 구간 제안. 같은 번호의 표가 갈리면 다수결."""
    votes: Dict[Tuple[str, str], Dict[int, Counter]] = defaultdict(lambda: defaultdict(Counter))
    for cert_key, kind, number, name in entries:
        votes[(cert_key, kind)][number][name] += 1
    proposal: Dict[str, Dict[str, List[dict]]] = {}
    for (cert_key, kind), per_number in votes.items():
        segments: List[dict] = []
        for number in sorted(per_number):
            name, count = per_number[number].most_common(1)[0]
            last = segments[-1] if segments else None
            if last is not None and last["name"] == name:
                last["to"] = number
                last["support"] += count
            else:
                segments.append({"from": number, "to": number, "name": name, "support": count})
        proposal.setdefault(cert_key, {})[kind] = segments
    return proposal


def _compute(db: Session, req: TitleCleanupRequest) -> TitleCleanupPreview:
    profiles = settings_service.get_exam_profiles(db)
    docs = list(
        db.execute(
            select(models.Document)
            .where(
                models.Document.type == "past_question",
                models.Document.is_active == 1,
                models.Document.exam_ref.is_(None),
            )
            .order_by(models.Document.id)
        ).scalars()
    )
    exclude = set(req.exclude_ids)
    req_groups = {g.key: g for g in req.groups}
    roots = _root_name_map(db, [d.id for d in docs])

    # 1) 추정 + 묶음
    inferred_by_id: Dict[int, dict] = {}
    key_by_id: Dict[int, str] = {}
    members: Dict[str, List[models.Document]] = defaultdict(list)
    for d in docs:
        inf = doc_identity.infer_exam(d.title, d.source_detail)
        inferred_by_id[d.id] = inf
        key = _group_key(inf)
        key_by_id[d.id] = key
        members[key].append(d)

    # 2) 묶음 값 해소 (요청 → 설정 표)
    group_meta: Dict[str, dict] = {}
    for key, ds in members.items():
        rg = req_groups.get(key)
        cert = doc_identity.normalize_cert(rg.cert) if rg and rg.cert else None
        infs = [inferred_by_id[d.id] for d in ds]
        year = next((i["year"] for i in infs if i.get("year")), None)
        rnd = next((i["round"] for i in infs if i.get("round")), None)
        date = key if re.fullmatch(r"\d{4}-\d{2}-\d{2}", key) else next((i["date"] for i in infs if i.get("date")), None)
        if year is None and rg and rg.year is not None and doc_identity.valid_year(rg.year):
            year = rg.year
        if rnd is None and rg and rg.round is not None and doc_identity.valid_positive(rg.round):
            rnd = rg.round
        if rnd is None and date and cert:
            stored = ((profiles.get(cert) or {}).get("rounds") or {}).get(date)
            m = _ROUND_ROUND_RE.match(stored) if isinstance(stored, str) else None
            if m:
                rnd = int(m.group(2))
        kinds = {i["kind"] for i in infs if i.get("kind")}
        group_kind = rg.kind if rg and rg.kind else (next(iter(kinds)) if len(kinds) == 1 and all(i.get("kind") for i in infs) else None)
        cert_counter: Counter = Counter()
        for d in ds:
            cert_counter.update(roots.get(d.id, []))
        cert_suggestion = cert_counter.most_common(1)[0][0] if cert_counter else None
        group_meta[key] = {
            "cert": cert, "year": year, "round": rnd, "date": date, "kind": group_kind,
            "req_kind": rg.kind if rg and rg.kind else None, "cert_suggestion": cert_suggestion,
        }

    # 3) 과목 제안(기존 제목 끝의 [과목] + 번호)
    entries: List[Tuple[str, str, int, str]] = []
    for d in docs:
        inf = inferred_by_id[d.id]
        meta = group_meta[key_by_id[d.id]]
        kind = inf.get("kind") or meta["req_kind"]
        number = inf.get("number")
        m = _SUBJECT_TAIL_RE.search(d.title or "")
        if kind and number and m:
            cert_key = meta["cert"] or meta["cert_suggestion"] or ""
            entries.append((cert_key, kind, number, m.group(1).strip()))
    proposal = _propose_subjects(entries)

    def subject_ranges(cert_key: str, kind: str) -> Any:
        req_subj = req.subjects.get(cert_key) if cert_key else None
        if req_subj is not None and kind in req_subj:
            return [{"from": r.from_, "to": r.to, "name": r.name} for r in req_subj[kind]]
        stored = (((profiles.get(cert_key) or {}).get("subjects") or {}).get(kind)) if cert_key else None
        if stored:
            return stored
        return (proposal.get(cert_key) or {}).get(kind)

    # 4) 항목 판정
    items: List[dict] = []
    needs_by_key: Dict[str, set] = defaultdict(set)
    for d in docs:
        key = key_by_id[d.id]
        meta = group_meta[key]
        inf = inferred_by_id[d.id]
        kind = inf.get("kind") or meta["req_kind"]
        number = inf.get("number")
        item = {"id": d.id, "doc_no": d.doc_no, "old_title": d.title, "new_title": None, "exam_ref": None, "group": key}
        if not meta["cert"]:
            needs_by_key[key].add("cert")
        if meta["year"] is None:
            needs_by_key[key].add("year")
        if meta["round"] is None:
            needs_by_key[key].add("round")
        if not kind:
            needs_by_key[key].add("kind")
        if d.id in exclude:
            item["reason"] = "excluded"
        elif not number:
            item["reason"] = "no_number"
        else:
            try:
                ref = doc_identity.format_exam_ref(meta["cert"], meta["year"], meta["round"], kind, number)
            except ValueError:
                item["reason"] = "needs_input"
            else:
                cert_key = meta["cert"]
                subject = doc_identity.subject_for({"subjects": {kind: subject_ranges(cert_key, kind) or []}}, kind, number)
                new_title = doc_identity.build_past_title(ref, subject)
                item["exam_ref"] = ref
                item["new_title"] = new_title
                item["reason"] = "unchanged" if new_title == d.title else "ok"
        items.append(item)

    groups_out = []
    for key in sorted(members, key=lambda k: (k == "unknown", k)):
        meta = group_meta[key]
        needs = [n for n in ("cert", "year", "round", "kind") if n in needs_by_key.get(key, set())]
        groups_out.append(
            {
                "key": key, "count": len(members[key]), "year": meta["year"], "round": meta["round"],
                "date": meta["date"], "kind": meta["kind"], "cert": meta["cert"],
                "cert_suggestion": meta["cert_suggestion"], "needs": needs,
            }
        )

    # 5) 충돌(적용 후 같은 exam_ref)
    ready_items = [i for i in items if i["reason"] in ("ok", "unchanged")]
    by_ref: Dict[str, List[int]] = defaultdict(list)
    for i in ready_items:
        by_ref[i["exam_ref"]].append(i["id"])
    if by_ref:
        existing = db.execute(
            select(models.Document.id, models.Document.exam_ref).where(
                models.Document.is_active == 1, models.Document.exam_ref.in_(list(by_ref))
            )
        ).all()
        for doc_id, ref in existing:
            by_ref[ref].append(doc_id)
    conflicts = [
        {"exam_ref": ref, "document_ids": sorted(ids)} for ref, ids in sorted(by_ref.items()) if len(ids) >= 2
    ]

    summary = {
        "target": len(items),
        "ready": len(ready_items),
        "unresolved": sum(1 for i in items if i["reason"] in ("needs_input", "no_number")),
        "conflict": len(conflicts),
    }
    return TitleCleanupPreview.model_validate(
        {"groups": groups_out, "subject_proposal": proposal, "items": items, "conflicts": conflicts, "summary": summary}
    )


def preview(db: Session, req: TitleCleanupRequest) -> TitleCleanupPreview:
    """순수 조회 — DB 쓰기 0."""
    return _compute(db, req)


def _profile_patch(req: TitleCleanupRequest, result: TitleCleanupPreview) -> Dict[str, Any]:
    """요청이 입력한 날짜 → 회차 · 과목 표를 설정에 병합할 patch로 만든다(사용자 입력만 저장)."""
    patch: Dict[str, Any] = {}
    groups_by_key = {g.key: g for g in result.groups}
    used_ids_by_group = {i.group for i in result.items if i.reason in ("ok", "unchanged")}
    for rg in req.groups:
        gout = groups_by_key.get(rg.key)
        if gout is None or rg.key not in used_ids_by_group:
            continue
        cert = doc_identity.normalize_cert(rg.cert) if rg.cert else None
        if cert and gout.date and gout.year and gout.round:
            patch.setdefault(cert, {}).setdefault("rounds", {})[gout.date] = f"{gout.year}-{gout.round}"
    for cert, by_kind in req.subjects.items():
        norm = doc_identity.normalize_cert(cert)
        if not norm:
            continue
        for kind, ranges in by_kind.items():
            if ranges:
                patch.setdefault(norm, {}).setdefault("subjects", {})[kind] = [
                    {"from": r.from_, "to": r.to, "name": r.name} for r in ranges
                ]
    return patch


def apply(db: Session, req: TitleCleanupApplyRequest) -> TitleCleanupApplyResult:
    result = _compute(db, req)
    if result.summary.ready != req.expected_ready:
        raise ConflictError(
            "미리보기 이후 정리 대상이 바뀌었습니다. 미리보기를 다시 확인하세요",
            detail={"reason": "stale_preview", "expected_ready": req.expected_ready, "ready": result.summary.ready},
        )
    ready = [i for i in result.items if i.reason in ("ok", "unchanged")]
    docs = {
        d.id: d
        for d in db.execute(select(models.Document).where(models.Document.id.in_([i.id for i in ready]))).scalars()
    } if ready else {}
    updated = unchanged = 0
    changes: List[dict] = []
    try:
        for i in ready:
            doc = docs[i.id]
            doc.exam_ref = i.exam_ref
            if i.reason == "ok":
                doc.title = i.new_title
                updated += 1
            else:
                unchanged += 1
            changes.append(
                {"id": i.id, "doc_no": i.doc_no, "old_title": i.old_title, "new_title": i.new_title, "exam_ref": i.exam_ref}
            )
        patch = _profile_patch(req, result)
        if patch:
            settings_service.merge_exam_profiles(db, patch)  # flush만 — 같은 트랜잭션
        db.commit()
    except Exception:
        db.rollback()
        raise
    return TitleCleanupApplyResult.model_validate(
        {"updated": updated, "unchanged": unchanged, "skipped": len(result.items) - len(ready), "changes": changes}
    )
