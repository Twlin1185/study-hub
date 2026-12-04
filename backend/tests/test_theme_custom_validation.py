"""S62 — ui.theme_custom 라이트 검증 기준 2벌(시험지·독서실) 동작 테스트 (설계 §4.26 [S62]).

서버 함수를 직접 호출한다(`settings_service._validate_theme_custom`).
"""
from __future__ import annotations

import pytest

from exceptions import ValidationAppError
from services import settings_service as ss


def _fails(value: dict) -> ValidationAppError:
    with pytest.raises(ValidationAppError) as info:
        ss._validate_theme_custom(value)
    return info.value


def test_empty_overrides_pass() -> None:
    ss._validate_theme_custom({})
    ss._validate_theme_custom({"light": {}, "dark": {}})
    ss._validate_theme_custom(None)


def test_light_passes_both_bases_is_accepted() -> None:
    ss._validate_theme_custom({"light": {"bg": "#ffffff", "surface": "#ffffff"}})
    ss._validate_theme_custom({"light": {"bg": "#f3f4f1", "text": "gray"}})


def test_light_fails_only_reading_base_reports_reading() -> None:
    # 독서실 글자(#1d2a26)·시험지 글자(#17223b)는 둘 다 짙어 어두운 배경에서 갈린다.
    # 시험지 글자 #17223b 는 통과하고 독서실 글자 #1d2a26 는 미달인 배경 = 아래에서 탐색.
    found = None
    grid = [
        f"#{r:02x}{g:02x}{b:02x}"
        for r in range(0, 256, 8)
        for g in range(0, 256, 8)
        for b in range(0, 256, 8)
    ]
    for color in grid:
        paper_ok = (
            ss._contrast_ratio(color, ss._DEFAULT_TEXT_HEX["light"]) >= ss.CONTRAST_MIN
            and ss._contrast_ratio(color, ss._DEFAULT_MUTED_HEX["light"]) >= ss.CONTRAST_MIN_MUTED
        )
        reading_ok = (
            ss._contrast_ratio(color, ss._READING_TEXT_HEX) >= ss.CONTRAST_MIN
            and ss._contrast_ratio(color, ss._READING_MUTED_HEX) >= ss.CONTRAST_MIN_MUTED
        )
        if paper_ok != reading_ok:
            found = (color, paper_ok)
            break
    if found is None:
        pytest.skip("두 기준이 가까워 한쪽만 미달인 회색 조합이 없다")
    color, paper_ok = found
    err = _fails({"light": {"bg": color}})
    assert err.detail["base"] == ("reading" if paper_ok else "paper")


def test_light_fails_reports_base_in_detail_and_message() -> None:
    err = _fails({"light": {"bg": "#202020"}})  # 어두운 배경 — 두 기준 모두 미달
    assert err.detail["base"] == "paper"  # 먼저 검사되는 기준
    assert "시험지" in err.message


def test_both_bases_are_invoked_for_light_only(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list = []
    real = ss._check_theme_contrast

    def spy(mode, override, text_value, base, *rest):  # noqa: ANN001
        calls.append((mode, base))
        return real(mode, override, text_value, base, *rest)

    monkeypatch.setattr(ss, "_check_theme_contrast", spy)
    ss._validate_theme_custom({"light": {"bg": "#ffffff"}, "dark": {}})
    assert calls == [("light", "paper"), ("light", "reading"), ("dark", None)]


def test_dark_regression_has_no_base_key() -> None:
    ss._validate_theme_custom({"dark": {"bg": "#000000"}})
    err = _fails({"dark": {"bg": "#ffffff"}})
    assert "base" not in err.detail
    assert err.detail["mode"] == "dark"
