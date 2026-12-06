"""문서 제목 규칙·시험 식별·중복 판정 재료 — 순수 모듈 (stage-63 · FB-47 · F66 · R51).

지시서 `stage-63-title-rule-import-dedupe.plan.md` §2 B·E · 설계 §4.36 ②·⑥.

- **DB·파일·네트워크 접근 0 · 표준 라이브러리만**(`re`·`unicodedata`·`hashlib`). 회차 표·과목 표
  (설정 키 `exam.profiles`)는 호출부가 인자로 넘긴다 — 종목·회차·과목의 실제 값은 코드에 두지 않는다.
- 제목 3형식(사용자 확정): 기출 `{연도}-{회차}회 {필기|실기} {번호}번 [{과목}]` · 모의고사
  `[{과목}] {주제}` · 확인 문제 `{주제}: {묻는 것}`. **기출 제목에는 종목·주제·태그를 넣지 않는다**
  (풀이 화면이 제목을 그대로 보여 준다 — 불변 규칙 1의 취지).
- 중복 판정 재료: `normalize_text`(NFKC → casefold → 이미지 `[img]` → 공백 제거) ·
  `fingerprint`(지문(指紋) — 정규화 지문 + 보기 SHA-256) · `shingles`/`jaccard`(글자 5-gram).
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import re
import unicodedata
from typing import Any, Iterable, NamedTuple, Optional, Union

# ---------------------------------------------------------------------------
# 상수 (규약 B·E)
# ---------------------------------------------------------------------------
SIMILAR_THRESHOLD = 0.6  # 3단계 유사 · 재출제(지문 불일치) 기준 — 글자 5-gram 자카드
MISMATCH_THRESHOLD = 0.1  # 1단계 일치인데 본문이 이보다 다르면 exam_ref_mismatch
MIN_FINGERPRINT_CHARS = 15  # [img] 토큰을 뺀 정규화 길이가 이 미만이면 지문 판정 불가
LABEL_MAX = 30  # topic·ask 최대 길이

EXAM_KINDS = ("필기", "실기")
CERT_MAX = 40
YEAR_MIN = 1990
YEAR_MAX = 2099

IMG_TOKEN = "[img]"
_IMG_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_WS_RE = re.compile(r"\s+")
_FIELD_SEP = "\x1f"

# exam_ref 정본 형식 — `{종목}|{연도}-{회차}|{구분}|{번호}`
_EXAM_REF_RE = re.compile(r"^([^|]+)\|(\d{4})-(\d+)\|(필기|실기)\|(\d+)$")

# infer_exam 추정 패턴 3종(기존 DB의 실제 제목·source_detail 형태) + 번호만 폴백.
# ⓒ는 지시서 패턴에 구분(필기|실기) 선택 그룹을 덧붙인 상위 집합("2020년 4회 필기 61번"도 수용).
_PAT_ROUND = re.compile(r"(?<!\d)(\d{4})-(\d{1,2})회\s*(필기|실기)?\s*(\d{1,3})번")
_PAT_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})\s*(필기|실기)?\s*(\d{1,3})번")
_PAT_YEAR_ROUND = re.compile(r"(?<!\d)(\d{4})년\s*(\d{1,2})회\s*(필기|실기)?\s*(\d{1,3})번")
_PAT_NUMBER = re.compile(r"(?<!\d)(\d{1,3})번")
_PAT_KIND = re.compile(r"(필기|실기)")

# clean_label — 끝 구두점(마침표·쉼표·물음표 등) 제거 대상
_TRAILING_PUNCT = ".,;:!?·…。、，．？！：；-–—~"


class ExamRef(NamedTuple):
    cert: str
    year: int
    round: int
    kind: str
    number: int


# ---------------------------------------------------------------------------
# 시험 식별 (규약 A)
# ---------------------------------------------------------------------------
def normalize_cert(cert: Any) -> Optional[str]:
    """종목 정규형 — NFC + 앞뒤·내부 공백 제거. `|` 포함·빈 값·40자 초과면 None."""
    if not isinstance(cert, str):
        return None
    value = _WS_RE.sub("", unicodedata.normalize("NFC", cert))
    if not value or "|" in value or len(value) > CERT_MAX:
        return None
    return value


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def valid_year(value: Any) -> bool:
    return _is_int(value) and YEAR_MIN <= value <= YEAR_MAX


def valid_positive(value: Any) -> bool:
    return _is_int(value) and value >= 1


def valid_kind(value: Any) -> bool:
    return isinstance(value, str) and value in EXAM_KINDS


def valid_date(value: Any) -> bool:
    """`YYYY-MM-DD` 형식 + 실재 날짜."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        _dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def format_exam_ref(cert: Any, year: Any, round: Any, kind: Any, number: Any) -> str:  # noqa: A002
    """규약 A 정본 문자열. 형식 위반은 ValueError(반쪽 식별 0 — 전 칸 필수)."""
    norm_cert = normalize_cert(cert)
    if norm_cert is None:
        raise ValueError(f"종목이 올바르지 않습니다: {cert!r}")
    if not valid_year(year):
        raise ValueError(f"연도가 올바르지 않습니다: {year!r}")
    if not valid_positive(round):
        raise ValueError(f"회차가 올바르지 않습니다: {round!r}")
    if not valid_kind(kind):
        raise ValueError(f"구분이 올바르지 않습니다: {kind!r}")
    if not valid_positive(number):
        raise ValueError(f"번호가 올바르지 않습니다: {number!r}")
    return f"{norm_cert}|{year}-{round}|{kind}|{number}"


def parse_exam_ref(ref: Any) -> Optional[ExamRef]:
    """정본 문자열 → ExamRef. 형식 위반(0 채움·공백·범위 밖 포함)이면 None — 왕복 동일만 수용."""
    if not isinstance(ref, str):
        return None
    m = _EXAM_REF_RE.match(ref)
    if m is None:
        return None
    cert, year, rnd, kind, number = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4), int(m.group(5))
    try:
        canonical = format_exam_ref(cert, year, rnd, kind, number)
    except ValueError:
        return None
    if canonical != ref:
        return None
    return ExamRef(cert, year, rnd, kind, number)


# ---------------------------------------------------------------------------
# 과목 표 (규약 D — 표는 인자)
# ---------------------------------------------------------------------------
def subject_for(profile: Any, kind: Any, number: Any) -> Optional[str]:
    """종목 1개의 프로필(`exam.profiles[종목]`)에서 구분·번호 구간으로 과목 이름을 찾는다.
    표·구분·구간이 없거나 형식이 어긋나면 None."""
    if not isinstance(profile, dict) or not _is_int(number):
        return None
    subjects = profile.get("subjects")
    if not isinstance(subjects, dict):
        return None
    ranges = subjects.get(kind)
    if not isinstance(ranges, list):
        return None
    for entry in ranges:
        if not isinstance(entry, dict):
            continue
        lo, hi, name = entry.get("from"), entry.get("to"), entry.get("name")
        if _is_int(lo) and _is_int(hi) and isinstance(name, str) and name.strip():
            if lo <= number <= hi:
                return name.strip()
    return None


# ---------------------------------------------------------------------------
# 제목 조립 (규약 B — 사용자 확정 3형식)
# ---------------------------------------------------------------------------
def clean_label(text: Any, max_len: int = LABEL_MAX) -> Optional[str]:
    """주제·묻는 것 정리 — 개행·연속 공백 → 공백 1개 · 앞뒤 공백·끝 구두점 제거 ·
    max_len 초과분 절단 · 빈 값 None. 내용 검증은 하지 않는다."""
    if not isinstance(text, str):
        return None
    value = _WS_RE.sub(" ", text).strip()
    value = value.rstrip(_TRAILING_PUNCT + " ")
    if len(value) > max_len:
        value = value[:max_len].rstrip(_TRAILING_PUNCT + " ")
    return value or None


def build_past_title(ref: Union[ExamRef, str], subject: Optional[str]) -> str:
    """`2022-2회 필기 88번 [품질경영]` — 과목 None이면 `[…]` 생략. 종목·주제·태그 미포함."""
    parsed = parse_exam_ref(ref) if isinstance(ref, str) else ref
    if parsed is None:
        raise ValueError(f"exam_ref 형식이 올바르지 않습니다: {ref!r}")
    title = f"{parsed.year}-{parsed.round}회 {parsed.kind} {parsed.number}번"
    label = clean_label(subject, max_len=20) if subject is not None else None
    if label:
        title = f"{title} [{label}]"
    return title


def build_applied_title(subject: Optional[str], topic: Any) -> Optional[str]:
    """`[품질경영] 관리도 해석` — 과목 None이면 주제만 · 주제 없으면 None(호출부 폴백)."""
    clean_topic = clean_label(topic)
    if clean_topic is None:
        return None
    label = clean_label(subject, max_len=20) if subject is not None else None
    return f"[{label}] {clean_topic}" if label else clean_topic


def build_check_title(topic: Any, ask: Any) -> Optional[str]:
    """`정규화: 제3정규형의 조건` — 둘 중 하나라도 없으면 None."""
    clean_topic = clean_label(topic)
    clean_ask = clean_label(ask)
    if clean_topic is None or clean_ask is None:
        return None
    return f"{clean_topic}: {clean_ask}"


# ---------------------------------------------------------------------------
# 식별 추정 (규약 B — 제목 → source_detail 순 · 종목은 추정하지 않는다)
# ---------------------------------------------------------------------------
def _match_full(text: str) -> Optional[dict]:
    m = _PAT_ROUND.search(text)
    if m:
        out: dict = {"year": int(m.group(1)), "round": int(m.group(2)), "number": int(m.group(4))}
        if m.group(3):
            out["kind"] = m.group(3)
        return out
    m = _PAT_DATE.search(text)
    if m:
        date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        if valid_date(date):
            out = {"date": date, "year": int(m.group(1)), "number": int(m.group(5))}
            if m.group(4):
                out["kind"] = m.group(4)
            return out
    m = _PAT_YEAR_ROUND.search(text)
    if m:
        out = {"year": int(m.group(1)), "round": int(m.group(2)), "number": int(m.group(4))}
        if m.group(3):
            out["kind"] = m.group(3)
        return out
    return None


def _kind_in(text: str) -> Optional[str]:
    kinds = set(_PAT_KIND.findall(text))
    return kinds.pop() if len(kinds) == 1 else None


def infer_exam(title: Any, source_detail: Any) -> dict:
    """제목·source_detail에서 식별 조각을 추정한다(못 찾은 칸은 키 없음 · 종목 추정 0).

    반환 키 ⊆ {year, round, date, kind, number}. 패턴 3종(회차형 `2022-2회 88번` · 날짜형
    `2022-04-24 필기 88번` · `2020년 4회 61번`)을 제목 → source_detail 순으로 보고 첫 일치만 쓴다.
    셋 다 없으면 번호만(`기출문제 38번`). 구분이 패턴 안에 없으면 같은 문자열에 `필기`/`실기`가
    하나만 있을 때 그것을 쓴다. 범위 밖 값(연도·번호 0 등)은 버린다."""
    texts = [t for t in (title, source_detail) if isinstance(t, str) and t.strip()]
    found: Optional[dict] = None
    source_text = ""
    for text in texts:
        found = _match_full(text)
        if found is not None:
            source_text = text
            break
    if found is None:
        for text in texts:
            m = _PAT_NUMBER.search(text)
            if m:
                found = {"number": int(m.group(1))}
                source_text = text
                break
    if found is None:
        return {}
    if "kind" not in found:
        kind = _kind_in(source_text)
        if kind:
            found["kind"] = kind
    # 범위 검증 — 어긋난 칸은 버린다(반쪽 추정이어도 다른 칸은 살린다).
    if "year" in found and not valid_year(found["year"]):
        found.pop("year")
        found.pop("date", None)
    for key in ("round", "number"):
        if key in found and not valid_positive(found[key]):
            found.pop(key)
    return found


# ---------------------------------------------------------------------------
# 정규화·지문(指紋)·유사도 (규약 E)
# ---------------------------------------------------------------------------
def normalize_text(text: Any) -> str:
    """NFKC(아래첨자 `₂₇` → `27`) → casefold → 마크다운 이미지 → `[img]` → 모든 공백 제거."""
    if not isinstance(text, str) or not text:
        return ""
    value = unicodedata.normalize("NFKC", text).casefold()
    value = _IMG_RE.sub(IMG_TOKEN, value)
    return _WS_RE.sub("", value)


def _choice_list(choices: Any) -> list:
    if isinstance(choices, (list, tuple)):
        return [c for c in choices if isinstance(c, str)]
    return []


def fingerprint(content: Any, choices: Any) -> Optional[str]:
    """SHA-256(정규화 지문 + `\\x1f` + 보기별 정규화를 `\\x1f`로 이음).

    지문·보기 전체에서 `[img]` 토큰을 뺀 정규화 길이가 15자 미만이면 None(판정 불가 — 짧은
    지문 + 이미지 보기 문항이 서로 같아 보이는 것을 막는다)."""
    norm_content = normalize_text(content)
    norm_choices = [normalize_text(c) for c in _choice_list(choices)]
    text_len = len(norm_content.replace(IMG_TOKEN, "")) + sum(
        len(c.replace(IMG_TOKEN, "")) for c in norm_choices
    )
    if text_len < MIN_FINGERPRINT_CHARS:
        return None
    payload = norm_content + _FIELD_SEP + _FIELD_SEP.join(norm_choices)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def similarity_text(content: Any, choices: Any) -> str:
    """유사도 비교용 원문 — 지문 + 보기 전부(정규화는 `shingles`가 한다)."""
    parts = [content if isinstance(content, str) else ""]
    parts.extend(_choice_list(choices))
    return "\n".join(parts)


def shingles(text: Any, n: int = 5) -> frozenset:
    """`normalize_text(text)`의 글자 n-gram 집합. n보다 짧으면 문자열 자체 1개 · 빈 값 = 빈 집합."""
    norm = normalize_text(text)
    if not norm:
        return frozenset()
    if len(norm) <= n:
        return frozenset((norm,))
    return frozenset(norm[i : i + n] for i in range(len(norm) - n + 1))


def jaccard(a: Iterable, b: Iterable) -> float:
    """자카드 계수 |A∩B| / |A∪B| — 둘 다 비면 0.0."""
    set_a = a if isinstance(a, (set, frozenset)) else set(a)
    set_b = b if isinstance(b, (set, frozenset)) else set(b)
    if not set_a and not set_b:
        return 0.0
    inter = len(set_a & set_b)
    union = len(set_a) + len(set_b) - inter
    return inter / union if union else 0.0
