"""stage-63(FB-47 · 지시서 §2 B·E · B-12 ⓐ~ⓗ) — `services/doc_identity.py` 순수 함수 테스트.

DB·파일·네트워크 0. 판정 정확도가 기능의 전부라 모듈 전 함수를 덮는다(지시서 §2 M).
"""
from __future__ import annotations

import pytest

from services import doc_identity as di

BASE = "관리도에서 관리한계선을 벗어난 점이 연속으로 나타날 때 공정 상태에 대한 판단으로 가장 옳은 것은?"
NEAR = "관리도에서 관리한계선 밖의 점이 연속으로 나타날 때 공정 상태에 대한 판단으로 가장 옳은 것은?"  # ≈0.68
FAR_SAME_STEM = "관리도에서 관리한계선을 벗어난 점이 연속으로 나타날 때 공정 상태에 대한 조치로 가장 옳지 않은 것은?"  # ≈0.54
UNRELATED = "샘플링 검사에서 로트 크기가 커질 때 검사 특성 곡선의 변화로 옳은 것은?"


def test_build_past_title_matches_dod4_regex():
    """DoD 4 — 과목 유·무 · 필기/실기 · 1~3자리 번호 · 2자리 회차 전건이 형식 정규식에 일치."""
    import re

    pattern = re.compile(r"^\d{4}-\d+회 (필기|실기) \d+번( \[.+\])?$")
    cases = [
        (("종목", 2022, 2, "필기", 8), "품질경영"),
        (("종목", 2022, 12, "실기", 88), None),
        (("종목", 1999 + 1, 10, "필기", 100), "신뢰성"),
        (("종목", 2031, 1, "실기", 1), "통계"),
        (("종목", 2099, 99, "필기", 999), None),
    ]
    for args, subject in cases:
        title = di.build_past_title(di.parse_exam_ref(di.format_exam_ref(*args)), subject)
        assert pattern.match(title), title
        assert "종목" not in title


# ---------------------------------------------------------------------------
# ⓐ format / parse 왕복 · 위반 형식 거부
# ---------------------------------------------------------------------------
def test_format_parse_roundtrip():
    ref = di.format_exam_ref("품질경영기사", 2022, 2, "필기", 88)
    assert ref == "품질경영기사|2022-2|필기|88"
    parsed = di.parse_exam_ref(ref)
    assert parsed == di.ExamRef("품질경영기사", 2022, 2, "필기", 88)
    assert di.format_exam_ref(*parsed) == ref


def test_format_normalizes_cert_whitespace():
    assert di.format_exam_ref(" 품질경영 기사 ", 2022, 2, "실기", 1) == "품질경영기사|2022-2|실기|1"


@pytest.mark.parametrize(
    "args",
    [
        ("", 2022, 2, "필기", 1),
        ("품질|경영", 2022, 2, "필기", 1),
        ("가" * 41, 2022, 2, "필기", 1),
        ("품질경영기사", 1989, 2, "필기", 1),
        ("품질경영기사", 2100, 2, "필기", 1),
        ("품질경영기사", "2022", 2, "필기", 1),
        ("품질경영기사", 2022, 0, "필기", 1),
        ("품질경영기사", 2022, 2, "면접", 1),
        ("품질경영기사", 2022, 2, "필기", 0),
        ("품질경영기사", 2022, 2, "필기", True),
        (None, 2022, 2, "필기", 1),
    ],
)
def test_format_rejects_invalid(args):
    with pytest.raises(ValueError):
        di.format_exam_ref(*args)


@pytest.mark.parametrize(
    "ref",
    [
        None,
        "",
        "품질경영기사|2022-2|필기",
        "품질경영기사|2022-02|필기|88",  # 0 채움
        "품질경영기사|2022-2|필기|088",
        "품질경영 기사|2022-2|필기|88",  # 공백 = 정규형 아님
        "품질경영기사|2022-2|면접|88",
        "품질경영기사|1980-2|필기|88",
        "품질경영기사|2022-0|필기|88",
    ],
)
def test_parse_rejects_non_canonical(ref):
    assert di.parse_exam_ref(ref) is None


# ---------------------------------------------------------------------------
# ⓑ build_past_title — 과목 유·무 · 주제·종목 없음
# ---------------------------------------------------------------------------
def test_build_past_title_with_and_without_subject():
    ref = "품질경영기사|2022-2|필기|88"
    assert di.build_past_title(ref, "품질경영") == "2022-2회 필기 88번 [품질경영]"
    assert di.build_past_title(ref, None) == "2022-2회 필기 88번"
    assert di.build_past_title(di.parse_exam_ref(ref), None) == "2022-2회 필기 88번"


def test_build_past_title_has_no_cert_or_topic():
    title = di.build_past_title("품질경영기사|2022-2|필기|88", "품질경영")
    assert "품질경영기사" not in title
    assert ":" not in title  # 주제 구분자 없음


def test_build_past_title_rejects_bad_ref():
    with pytest.raises(ValueError):
        di.build_past_title("엉터리", None)


# ---------------------------------------------------------------------------
# ⓒ build_check_title · build_applied_title 폴백 None · clean_label
# ---------------------------------------------------------------------------
def test_build_check_title():
    assert di.build_check_title("정규화", "제3정규형의 조건") == "정규화: 제3정규형의 조건"
    assert di.build_check_title("정규화", None) is None
    assert di.build_check_title(None, "제3정규형의 조건") is None
    assert di.build_check_title("  ", "x") is None
    assert di.build_check_title(3, "x") is None


def test_build_applied_title():
    assert di.build_applied_title("품질경영", "관리도 해석") == "[품질경영] 관리도 해석"
    assert di.build_applied_title(None, "관리도 해석") == "관리도 해석"
    assert di.build_applied_title("품질경영", None) is None
    assert di.build_applied_title("품질경영", "   ") is None


def test_clean_label():
    assert di.clean_label("  관리도\n  해석.  ") == "관리도 해석"
    assert di.clean_label("무엇인가?") == "무엇인가"
    assert di.clean_label("가" * 40) == "가" * 30
    assert di.clean_label("") is None
    assert di.clean_label("...") is None
    assert di.clean_label(None) is None
    assert di.clean_label(5) is None
    assert di.clean_label("가" * 12, max_len=10) == "가" * 10


# ---------------------------------------------------------------------------
# ⓓ infer_exam — 패턴 3종 + 번호만 + 무관 문자열
# ---------------------------------------------------------------------------
def test_infer_round_pattern():
    assert di.infer_exam("2023-2회 필기 17번", None) == {
        "year": 2023, "round": 2, "kind": "필기", "number": 17,
    }
    assert di.infer_exam("2023-2회 17번: 정규화", None) == {"year": 2023, "round": 2, "number": 17}


def test_infer_date_pattern():
    assert di.infer_exam("2022-04-24 필기 88번 [품질경영]", None) == {
        "date": "2022-04-24", "year": 2022, "kind": "필기", "number": 88,
    }


def test_infer_year_round_pattern_and_source_detail_order():
    # 제목에 패턴이 없으면 source_detail에서 찾는다.
    assert di.infer_exam("기출문제 38번", "2020년 4회 61번") == {"year": 2020, "round": 4, "number": 61}
    # 제목이 먼저 — 제목의 패턴이 이긴다.
    assert di.infer_exam("2021-1회 5번", "2020년 4회 61번") == {"year": 2021, "round": 1, "number": 5}


def test_infer_number_only_and_kind_keyword():
    assert di.infer_exam("기출문제 38번", None) == {"number": 38}
    assert di.infer_exam("필기 기출문제 38번", None) == {"number": 38, "kind": "필기"}


def test_infer_unrelated_and_no_cert():
    assert di.infer_exam("관리도 해석 문제", "교재 3장") == {}
    assert di.infer_exam(None, None) == {}
    result = di.infer_exam("품질경영기사 2022-2회 필기 88번", None)
    assert "cert" not in result  # 종목은 추정하지 않는다


def test_infer_drops_invalid_date():
    assert di.infer_exam("2022-13-40 필기 88번", None) == {"number": 88, "kind": "필기"}


# ---------------------------------------------------------------------------
# ⓔ normalize_text — NFKC · 공백 · 이미지 토큰
# ---------------------------------------------------------------------------
def test_normalize_text():
    assert di.normalize_text("H₂₇O") == "h27o"
    assert di.normalize_text("  가 나\n\t다  ") == "가나다"
    assert di.normalize_text("그림 ![도표](images/a.png) 참조") == "그림[img]참조"
    assert di.normalize_text("ＡＢＣ") == "abc"  # 전각 → 반각 + casefold
    assert di.normalize_text(None) == ""


# ---------------------------------------------------------------------------
# ⓕ fingerprint — 보기 다르면 다름 · 15자 미만 None · 이미지뿐인 보기
# ---------------------------------------------------------------------------
def test_fingerprint_same_and_choice_sensitive():
    choices = ["이행적 함수 종속 제거", "부분 함수 종속 제거"]
    a = di.fingerprint(BASE, choices)
    assert a is not None and len(a) == 64
    assert di.fingerprint("  " + BASE.replace(" ", "  "), choices) == a  # 공백 무관
    assert di.fingerprint(BASE, ["이행적 함수 종속 제거", "다른 보기"]) != a
    assert di.fingerprint(BASE, None) != a


def test_fingerprint_too_short_is_none():
    assert di.fingerprint("짧은 지문", None) is None
    assert di.fingerprint("", []) is None


def test_fingerprint_image_only_choices_do_not_count():
    # 짧은 지문 + 이미지뿐인 보기 — 이미지 토큰을 빼면 15자 미만 → 판정 불가
    choices = ["![1](a.png)", "![2](b.png)", "![3](c.png)", "![4](d.png)"]
    assert di.fingerprint("다음 그림 중 옳은 것은?", choices) is None
    # 이미지 경로가 달라도 지문은 같다(고정 토큰) — 본문이 충분하면 판정 가능
    long_stem = "다음 그림 중 관리도의 이상 패턴을 올바르게 나타낸 것은?"
    other = ["![1](x.png)", "![2](y.png)", "![3](z.png)", "![4](w.png)"]
    assert di.fingerprint(long_stem, choices) == di.fingerprint(long_stem, other) is not None


# ---------------------------------------------------------------------------
# ⓖ jaccard 경계
# ---------------------------------------------------------------------------
def test_jaccard_identity_and_unrelated():
    assert di.jaccard(di.shingles(BASE), di.shingles(BASE)) == 1.0
    assert di.jaccard(di.shingles(BASE), di.shingles(UNRELATED)) < 0.05
    assert di.jaccard(frozenset(), frozenset()) == 0.0
    assert di.jaccard([1, 2], [2, 3]) == pytest.approx(1 / 3)


def test_jaccard_threshold_sample_pairs():
    near = di.jaccard(di.shingles(BASE), di.shingles(NEAR))
    far = di.jaccard(di.shingles(BASE), di.shingles(FAR_SAME_STEM))
    assert near >= di.SIMILAR_THRESHOLD
    assert far < di.SIMILAR_THRESHOLD


def test_shingles_short_text():
    assert di.shingles("가나") == frozenset({"가나"})
    assert di.shingles("") == frozenset()
    assert len(di.shingles("가나다라마바")) == 2


def test_constants():
    assert di.SIMILAR_THRESHOLD == 0.6
    assert di.MISMATCH_THRESHOLD == 0.1
    assert di.MIN_FINGERPRINT_CHARS == 15
    assert di.LABEL_MAX == 30


# ---------------------------------------------------------------------------
# ⓗ subject_for — 구간 경계 · 표 없음
# ---------------------------------------------------------------------------
PROFILE = {
    "rounds": {"2022-04-24": "2022-2"},
    "subjects": {
        "필기": [
            {"from": 1, "to": 20, "name": "실험계획법"},
            {"from": 21, "to": 40, "name": "통계적품질관리"},
        ]
    },
}


def test_subject_for_boundaries():
    assert di.subject_for(PROFILE, "필기", 1) == "실험계획법"
    assert di.subject_for(PROFILE, "필기", 20) == "실험계획법"
    assert di.subject_for(PROFILE, "필기", 21) == "통계적품질관리"
    assert di.subject_for(PROFILE, "필기", 40) == "통계적품질관리"
    assert di.subject_for(PROFILE, "필기", 41) is None


def test_subject_for_missing_table():
    assert di.subject_for(None, "필기", 1) is None
    assert di.subject_for({}, "필기", 1) is None
    assert di.subject_for(PROFILE, "실기", 1) is None
    assert di.subject_for({"subjects": {"필기": "엉터리"}}, "필기", 1) is None
    assert di.subject_for(PROFILE, "필기", None) is None


def test_module_has_no_db_imports():
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(di))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "datetime", "hashlib", "re", "unicodedata", "typing"}
