"""설정(키-값) 비즈니스 로직 (설계 §4.10 · ui.theme_custom 검증은 §4.26 ③)."""
from __future__ import annotations

import json
import re
from typing import Any, Callable, Dict

from sqlalchemy import select
from sqlalchemy.orm import Session

import models
from exceptions import ValidationAppError

DEFAULTS: Dict[str, Any] = {
    "quiz.default_count": 20,
    "srs.daily_limit": 30,  # 계획서 §10 · stage-5 기본값
    "srs.dday_boost": "on",  # S11(F16, 설계 §4.14) — 'on'|'off', D-Day 복습 강도 조절 토글
    "backup.auto": False,
    # S8 — LLM 엔진 관리 (F34→F41, 설계 §4.17)
    "llm.priority": "cli",  # legacy 스칼라('cli'|'api') 또는 엔진 id 배열 — 읽기 시
    # llm_engine_service.normalize_priority가 항상 유효 배열로 정규화한다(§4.17 ①)
    "llm.fallback": "ask",  # 'auto' | 'ask' | 'off' — auto는 과금 동의 UI 통과 시에만 프론트가 설정
    "llm.api_model": "claude-sonnet-5",
    "llm.last_limit": None,  # {engine, limit_kind, resets_at} | None — 최근 429 한도 기억
    # S21 — 엔진 운용 제어(F47, 설계 §4.23). llm.disabled: 비활성 엔진 id 배열(부정 목록,
    # 빈 배열 = 전 엔진 활성). llm.models: {엔진id: 모델id}(소목록 밖 값은 무시·기본값
    # 폴백 — llm_engine_service가 판정).
    "llm.disabled": [],
    "llm.models": {},
    # S10 — 일일 학습 목표 (F26, 설계 §4.13). 양의 정수, None/0 = 목표 없음
    "goal.daily_questions": None,
    "goal.daily_minutes": None,
    # S19 — 응용 모의고사(F45, 설계 §4.21 결정 ①) 예약 루트 분류 포인터. 부재·삭제 시
    # applied_exam_service가 재생성 후 갱신한다 — 사용자가 직접 편집하는 설정이 아니다.
    "applied_exam.root_category_id": None,
    # S28 — 전역 앱 테마 커스텀(F53, 설계 §4.26 ③). {light?: {...}, dark?: {...}} | None.
    # None = 커스텀 없음(전 항목 기본 토큰 — 복구 경로 [기본값으로 되돌리기]의 저장 형태).
    "ui.theme_custom": None,
    # S63 — 시험 프로필(FB-47 · 설계 §4.36 ⑤). {종목: {rounds: {"YYYY-MM-DD": "YYYY-N"},
    # subjects: {"필기"|"실기": [{from, to, name}]}}}. 기본 {} — 실제 값은 사용자 입력·확인분만
    # (반입 미리보기 시험 정보 · 기출 일괄 정리 · PUT /api/settings). 코드에 값 0.
    "exam.profiles": {},
}

# --- ui.theme_custom 키별 검증 (§4.26 ③ — 다른 settings 키 계약(§4.10)에는 영향 없음) ---

_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

THEME_FONTS = {"sans", "serif", "mono"}
THEME_SIZES = {"small", "default", "large", "xl"}
# 글자·강조색 팔레트 — F52 팔레트 이름 재사용(자유 hex 금지, ①). 배경·서피스는 자유 색.
THEME_PALETTE_NAMES = {"red", "orange", "yellow", "green", "blue", "purple", "gray"}

# 대비 계산용 팔레트 hex — styles/tokens.css --ink-* 값과 동일(단일 출처는 그쪽 CSS,
# 여기는 서버 측 대비 검증을 위한 계산용 사본).
_INK_HEX = {
    "light": {
        "red": "#b91c1c", "orange": "#c2410c", "yellow": "#a16207",
        "green": "#15803d", "blue": "#1d4ed8", "purple": "#7e22ce", "gray": "#4b5563",
    },
    "dark": {
        "red": "#f87171", "orange": "#fb923c", "yellow": "#fbbf24",
        "green": "#4ade80", "blue": "#60a5fa", "purple": "#c084fc", "gray": "#9ca3af",
    },
}
# --bg/--surface/--text/--text-muted 토큰 기본값(styles/tokens.css :root/.dark) — 오버라이드가
# 없는 항목의 대비 검증 기준(muted는 오버라이드 키 자체가 없어 항상 기본값을 쓴다).
_DEFAULT_BG_HEX = {"light": "#f3f4f1", "dark": "#12151c"}
_DEFAULT_SURFACE_HEX = {"light": "#fdfdfb", "dark": "#1a1e27"}
_DEFAULT_TEXT_HEX = {"light": "#17223b", "dark": "#e1e4ea"}
_DEFAULT_MUTED_HEX = {"light": "#5d6678", "dark": "#a1a7b3"}
# 독서실 테마 기본값 사본(styles/tokens.css [data-theme='reading'] — 단일 출처는 CSS, S62).
# 라이트 커스텀은 시험지·독서실 두 라이트 테마에 공통으로 얹히므로 두 기준 각각 검사한다.
_READING_BG_HEX = "#eef0ec"
_READING_SURFACE_HEX = "#fafbf8"
_READING_TEXT_HEX = "#1d2a26"
_READING_MUTED_HEX = "#566660"
_BASE_LABELS = {"paper": "시험지", "reading": "독서실"}

# WCAG AA 본문 텍스트 기준(4.5:1) — 배경/서피스 위에 일반 크기 본문·UI 텍스트가 얹히므로
# "큰 텍스트"(3:1) 완화 기준이 아니라 표준 본문 기준을 채택(stage-28 구현 실측 채택).
CONTRAST_MIN = 4.5
# --text-muted(보조 텍스트) 기준 — WCAG "큰 텍스트/UI 컴포넌트" 완화 기준(3:1) 준용. 보조
# 텍스트는 본문보다 읽기 비중이 낮지만 완전히 안 보이면 안 되므로 완화하되 0으로 두지 않는다
# (실측: 프론트 프리셋 3종의 bg·surface 전부 최저 3.82:1로 여유 통과 — stage-28 완료 기록).
CONTRAST_MIN_MUTED = 3.0

_FREE_COLOR_KEYS = ("bg", "surface")  # 배경·서피스 계열 — 자유 색 + 대비 검증
_PALETTE_KEYS = ("text", "accent")  # 글자·강조색 계열 — 팔레트만
_THEME_OVERRIDE_KEYS = {"font", "size", *_FREE_COLOR_KEYS, *_PALETTE_KEYS}


def _relative_luminance(hex_color: str) -> float:
    hex_color = hex_color.lstrip("#")

    def _channel(value: int) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r = _channel(int(hex_color[0:2], 16))
    g = _channel(int(hex_color[2:4], 16))
    b = _channel(int(hex_color[4:6], 16))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast_ratio(hex_a: str, hex_b: str) -> float:
    l_a = _relative_luminance(hex_a)
    l_b = _relative_luminance(hex_b)
    lighter, darker = max(l_a, l_b), min(l_a, l_b)
    return (lighter + 0.05) / (darker + 0.05)


def _validate_theme_override(mode: str, override: Any) -> None:
    if not isinstance(override, dict):
        raise ValidationAppError(
            f"ui.theme_custom.{mode}는 객체여야 합니다", detail={"mode": mode}
        )
    unknown = sorted(set(override.keys()) - _THEME_OVERRIDE_KEYS)
    if unknown:
        raise ValidationAppError(
            f"ui.theme_custom.{mode}에 알 수 없는 키가 있습니다: {unknown}",
            detail={"mode": mode, "unknown_keys": unknown},
        )

    font = override.get("font")
    if font is not None and font not in THEME_FONTS:
        raise ValidationAppError(
            f"ui.theme_custom.{mode}.font는 {sorted(THEME_FONTS)} 중 하나여야 합니다",
            detail={"mode": mode, "font": font},
        )

    size = override.get("size")
    if size is not None and size not in THEME_SIZES:
        raise ValidationAppError(
            f"ui.theme_custom.{mode}.size는 {sorted(THEME_SIZES)} 중 하나여야 합니다",
            detail={"mode": mode, "size": size},
        )

    for key in _PALETTE_KEYS:
        value = override.get(key)
        if value is not None and value not in THEME_PALETTE_NAMES:
            raise ValidationAppError(
                f"ui.theme_custom.{mode}.{key}는 팔레트 이름"
                f"({sorted(THEME_PALETTE_NAMES)}) 중 하나여야 합니다 — 글자색·강조색은"
                " 자유 색상을 허용하지 않습니다",
                detail={"mode": mode, key: value},
            )

    for key in _FREE_COLOR_KEYS:
        value = override.get(key)
        if value is not None and not _HEX_RE.match(value):
            raise ValidationAppError(
                f"ui.theme_custom.{mode}.{key}는 '#rrggbb' 형식의 색상 코드여야 합니다",
                detail={"mode": mode, key: value},
            )

    text_value = override.get("text")
    # 라이트 = 시험지·독서실 두 기준 각각, 다크 = 단일 기준(detail.base 없음).
    if mode == "light":
        bases = [
            ("paper", _DEFAULT_BG_HEX["light"], _DEFAULT_SURFACE_HEX["light"],
             _DEFAULT_TEXT_HEX["light"], _DEFAULT_MUTED_HEX["light"]),
            ("reading", _READING_BG_HEX, _READING_SURFACE_HEX,
             _READING_TEXT_HEX, _READING_MUTED_HEX),
        ]
    else:
        bases = [
            (None, _DEFAULT_BG_HEX[mode], _DEFAULT_SURFACE_HEX[mode],
             _DEFAULT_TEXT_HEX[mode], _DEFAULT_MUTED_HEX[mode]),
        ]
    for base, base_bg, base_surface, base_text, base_muted in bases:
        _check_theme_contrast(
            mode, override, text_value, base, base_bg, base_surface, base_text, base_muted
        )


def _check_theme_contrast(
    mode: str,
    override: dict,
    text_value: Any,
    base: str | None,
    base_bg: str,
    base_surface: str,
    base_text: str,
    base_muted: str,
) -> None:
    text_hex = _INK_HEX[mode][text_value] if text_value else base_text
    muted_hex = base_muted  # text-muted는 오버라이드 키가 없다 — 항상 기본값
    label = f"({_BASE_LABELS[base]} 기준) " if base else ""
    extra = {"base": base} if base else {}

    # 배경·서피스는 미지정이어도 "기본 토큰이 적용된 채로 실제 화면에 뜬다" — 그래서
    # bg/surface를 사용자가 지정하지 않았어도 effective 값(그 기준의 기본 토큰)으로 text/muted
    # 대비를 검사한다. 기본 토큰 조합은 기준을 넉넉히 통과해 이 경로가 거부로 이어지지 않는다.
    effective_colors = {
        "bg": override.get("bg") or base_bg,
        "surface": override.get("surface") or base_surface,
    }
    for key, value in effective_colors.items():
        ratio_text = _contrast_ratio(value, text_hex)
        if ratio_text < CONTRAST_MIN:
            raise ValidationAppError(
                f"ui.theme_custom.{mode}.{key} 색상({value})과 글자색의 명도 대비가"
                f" 기준({CONTRAST_MIN}:1)에 못 미쳐 저장할 수 없습니다{label}(대비 {ratio_text:.2f}:1)"
                " — 다른 색을 선택해 주세요",
                detail={
                    "mode": mode,
                    key: value,
                    "text": text_hex,
                    "contrast_ratio": round(ratio_text, 2),
                    "required": CONTRAST_MIN,
                    **extra,
                },
            )

        ratio_muted = _contrast_ratio(value, muted_hex)
        if ratio_muted < CONTRAST_MIN_MUTED:
            raise ValidationAppError(
                f"ui.theme_custom.{mode}.{key} 색상({value})과 보조 글자색(--text-muted)의"
                f" 명도 대비가 기준({CONTRAST_MIN_MUTED}:1)에 못 미쳐 저장할 수 없습니다{label}"
                f"(대비 {ratio_muted:.2f}:1) — 다른 색을 선택해 주세요",
                detail={
                    "mode": mode,
                    key: value,
                    "text_muted": muted_hex,
                    "contrast_ratio": round(ratio_muted, 2),
                    "required": CONTRAST_MIN_MUTED,
                    **extra,
                },
            )


def _validate_theme_custom(value: Any) -> None:
    if value is None:
        return  # 복구 경로(R27 ①) — 키 초기화는 검증 대상이 아니다
    if not isinstance(value, dict):
        raise ValidationAppError("ui.theme_custom은 객체여야 합니다")
    unknown = sorted(set(value.keys()) - {"light", "dark"})
    if unknown:
        raise ValidationAppError(
            f"ui.theme_custom에 알 수 없는 키가 있습니다: {unknown}",
            detail={"unknown_keys": unknown},
        )
    for mode in ("light", "dark"):
        if mode in value:
            _validate_theme_override(mode, value[mode])


# --- exam.profiles 키별 검증 (S63 — 설계 §4.36 ⑤ · 지시서 §2 D) ---

EXAM_PROFILES_KEY = "exam.profiles"
_ROUND_VALUE_RE = re.compile(r"^(\d{4})-(\d{1,2})$")
_PROFILE_KEYS = {"rounds", "subjects"}
_SUBJECT_RANGE_KEYS = {"from", "to", "name"}
SUBJECT_NAME_MAX = 20


def _profiles_error(message: str, **detail: Any) -> ValidationAppError:
    return ValidationAppError(f"exam.profiles: {message}", detail={"key": EXAM_PROFILES_KEY, **detail})


def _validate_exam_profiles(value: Any) -> None:
    """형식 · `rounds` 키 = 실재 날짜 `YYYY-MM-DD`·값 = `YYYY-N`(회차 ≥ 1) · `subjects` 키 ∈
    {필기, 실기} · 구간 `1 ≤ from ≤ to` · 같은 구분 안 겹침 금지 · `name` 1~20자 — 위반 422."""
    from services import doc_identity  # 순수 모듈(표준 라이브러리만)

    if not isinstance(value, dict):
        raise _profiles_error("최상위는 객체여야 합니다")
    for cert, profile in value.items():
        if doc_identity.normalize_cert(cert) != cert:
            raise _profiles_error(
                "종목 이름은 공백·'|' 없는 1~40자여야 합니다", cert=cert
            )
        if not isinstance(profile, dict):
            raise _profiles_error("종목 값은 객체여야 합니다", cert=cert)
        unknown = sorted(set(profile.keys()) - _PROFILE_KEYS)
        if unknown:
            raise _profiles_error(f"알 수 없는 키가 있습니다: {unknown}", cert=cert, unknown_keys=unknown)

        rounds = profile.get("rounds", {})
        if not isinstance(rounds, dict):
            raise _profiles_error("rounds는 객체여야 합니다", cert=cert)
        for date, rnd in rounds.items():
            if not doc_identity.valid_date(date):
                raise _profiles_error("rounds의 키는 YYYY-MM-DD 날짜여야 합니다", cert=cert, date=date)
            m = _ROUND_VALUE_RE.match(rnd) if isinstance(rnd, str) else None
            if m is None or not doc_identity.valid_year(int(m.group(1))) or int(m.group(2)) < 1:
                raise _profiles_error(
                    "rounds의 값은 'YYYY-N'(회차 1 이상) 형식이어야 합니다", cert=cert, date=date, value=rnd
                )

        subjects = profile.get("subjects", {})
        if not isinstance(subjects, dict):
            raise _profiles_error("subjects는 객체여야 합니다", cert=cert)
        for kind, ranges in subjects.items():
            if kind not in doc_identity.EXAM_KINDS:
                raise _profiles_error("subjects의 키는 '필기' 또는 '실기'여야 합니다", cert=cert, kind=kind)
            if not isinstance(ranges, list):
                raise _profiles_error("과목 구간은 배열이어야 합니다", cert=cert, kind=kind)
            spans = []
            for entry in ranges:
                if not isinstance(entry, dict) or set(entry.keys()) != _SUBJECT_RANGE_KEYS:
                    raise _profiles_error(
                        "과목 구간은 {from, to, name} 객체여야 합니다", cert=cert, kind=kind
                    )
                lo, hi, name = entry["from"], entry["to"], entry["name"]
                if not (doc_identity.valid_positive(lo) and doc_identity.valid_positive(hi) and lo <= hi):
                    raise _profiles_error(
                        "과목 구간은 1 ≤ from ≤ to 정수여야 합니다", cert=cert, kind=kind, range=entry
                    )
                if not isinstance(name, str) or not (1 <= len(name.strip()) <= SUBJECT_NAME_MAX):
                    raise _profiles_error(
                        f"과목 이름은 1~{SUBJECT_NAME_MAX}자여야 합니다", cert=cert, kind=kind, range=entry
                    )
                spans.append((lo, hi))
            spans.sort()
            for (_, prev_hi), (cur_lo, _) in zip(spans, spans[1:]):
                if cur_lo <= prev_hi:
                    raise _profiles_error("같은 구분 안의 과목 구간이 겹칩니다", cert=cert, kind=kind)


# 키별 검증 훅 — 이 키에 한해 서버 검증(다른 settings 키 계약(§4.10)에는 영향 0).
_KEY_VALIDATORS: Dict[str, Callable[[Any], None]] = {
    "ui.theme_custom": _validate_theme_custom,
    EXAM_PROFILES_KEY: _validate_exam_profiles,
}


def _decode(raw: str | None, fallback: Any) -> Any:
    if raw is None:
        return fallback
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return raw


def get_all_settings(db: Session) -> Dict[str, Any]:
    rows = db.execute(select(models.Setting)).scalars().all()
    stored = {row.key: _decode(row.value, None) for row in rows}
    merged = dict(DEFAULTS)
    merged.update(stored)
    return merged


def get_setting(db: Session, key: str, fallback: Any = None) -> Any:
    row = db.get(models.Setting, key)
    if row is None:
        return DEFAULTS.get(key, fallback)
    return _decode(row.value, DEFAULTS.get(key, fallback))


def update_settings(db: Session, updates: Dict[str, Any]) -> Dict[str, Any]:
    for key, value in updates.items():
        validator = _KEY_VALIDATORS.get(key)
        if validator is not None:
            validator(value)
    for key, value in updates.items():
        row = db.get(models.Setting, key)
        encoded = json.dumps(value, ensure_ascii=False)
        if row is None:
            db.add(models.Setting(key=key, value=encoded))
        else:
            row.value = encoded
    db.commit()
    return get_all_settings(db)


# --- exam.profiles 조회·병합 헬퍼 (S63 — 반입 시험 정보·기출 일괄 정리가 공유) ---

def get_exam_profiles(db: Session) -> Dict[str, Any]:
    """`exam.profiles` 현재 값(사본). 저장값이 객체가 아니면(손상) 빈 표로 본다."""
    value = get_setting(db, EXAM_PROFILES_KEY, {})
    if not isinstance(value, dict):
        return {}
    return json.loads(json.dumps(value, ensure_ascii=False))  # 깊은 사본 — 호출부 변형 격리


def merge_exam_profiles(db: Session, patch: Dict[str, Any], *, commit: bool = False) -> Dict[str, Any]:
    """`exam.profiles`에 patch를 병합해 저장하고 병합 결과를 반환한다.

    병합 규칙: 종목 단위로 합치고, `rounds`는 날짜 키 단위 덮어쓰기, `subjects`는 구분(필기·실기)
    단위로 **배열 통째 교체**(구간 겹침 검증이 배열 단위라 부분 병합을 하지 않는다). 병합 결과
    전체를 `_validate_exam_profiles`로 검증(위반 422 — 저장 0).

    **기본 `commit=False` = 커밋하지 않는 변형** — 호출자 트랜잭션에 합류한다(행 추가·갱신만 ·
    `applied_exam_service._set_root_pointer` 전례). `commit=True`면 여기서 커밋한다."""
    if not isinstance(patch, dict):
        raise _profiles_error("병합 값은 객체여야 합니다")
    merged = get_exam_profiles(db)
    for cert, profile_patch in patch.items():
        if not isinstance(profile_patch, dict):
            raise _profiles_error("종목 값은 객체여야 합니다", cert=cert)
        current = merged.get(cert)
        if not isinstance(current, dict):
            current = {}
        rounds_patch = profile_patch.get("rounds")
        if rounds_patch is not None:
            if not isinstance(rounds_patch, dict):
                raise _profiles_error("rounds는 객체여야 합니다", cert=cert)
            rounds = dict(current.get("rounds") or {})
            rounds.update(rounds_patch)
            current["rounds"] = rounds
        subjects_patch = profile_patch.get("subjects")
        if subjects_patch is not None:
            if not isinstance(subjects_patch, dict):
                raise _profiles_error("subjects는 객체여야 합니다", cert=cert)
            subjects = dict(current.get("subjects") or {})
            subjects.update(subjects_patch)
            current["subjects"] = subjects
        for key, val in profile_patch.items():
            if key not in ("rounds", "subjects"):
                current[key] = val  # 알 수 없는 키 — 아래 검증이 422로 거부한다
        merged[cert] = current
    _validate_exam_profiles(merged)
    row = db.get(models.Setting, EXAM_PROFILES_KEY)
    encoded = json.dumps(merged, ensure_ascii=False)
    if row is None:
        db.add(models.Setting(key=EXAM_PROFILES_KEY, value=encoded))
    else:
        row.value = encoded
    if commit:
        db.commit()
    else:
        db.flush()
    return merged
