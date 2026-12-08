"""stage-68(V3-04) V-0 — 인라인 프롬프트 골든 스냅숏(현행 문구를 바이트 단위로 고정).

프롬프트를 `prompts/*.md` 파일로 옮기는 리팩토링 전후에 **조립 결과가 1바이트도 달라지지 않음**을
증명하는 안전망이다. 골든은 `backend/tests/prompt_snapshots/<묶음>__<변형>.txt`.

- 비교는 바이트: `prompt.encode("utf-8") == golden.read_bytes()` (+ `"\\r"` 부재 단언).
- 갱신: 환경변수 `PROMPT_SNAPSHOT_UPDATE=1`일 때만 골든을 쓴다(`write_bytes`). 기본은 비교만 —
  골든이 없으면 **실패**한다(자동 생성 금지).
- 기기 의존 값: 임시 파일 경로(`resolve()`)는 `<TMP_PATH>` 토큰으로 치환한다. 파일 첨부 추출기
  (`codex_adapter.build_text_for_prompt`·`_api_content_blocks_for_file`)는 고정 반환값으로 패치한다.
- `convert_md`는 실제 `prompts/convert.md`가 아니라 테스트 안의 고정 문자열을 쓴다(골든이 문서 편집에 묶이지 않게).
"""
import json
import os
from pathlib import Path

import pytest

import models
from services import codex_adapter, convert_service as cs, improve_service, llm_engine_service, split_service
from services.jobs import answer_key as answer_key_job
from services.jobs import applied_exam as applied_exam_job
from services.jobs import explain as explain_job
from services.jobs import explain_extra as explain_extra_job
from services.jobs import regenerate as regenerate_job
from services.jobs import _prompting as prompting

SNAP_DIR = Path(__file__).parent / "prompt_snapshots"
UPDATE = os.environ.get("PROMPT_SNAPSHOT_UPDATE") == "1"

CLI = llm_engine_service.ENGINE_CLAUDE_CLI
API = llm_engine_service.ENGINE_CLAUDE_API

# 치환 안전성 — 한글·따옴표·`{{x}}`·백슬래시·개행·`%s`·`{0}`·`$1`을 섞은 고정 입력.
CONVERT_MD = '# 고정 convert 본문\n{{x}} "따옴표" \'작은\' 백슬래시 \\ 와 \\n 리터럴\n둘째 줄 %s {0} $1'
TEXT = '추출 텍스트 {{x}} "인용" \\경로\\파일\n--- page 1 ---\n문제 1. ① 가 ② 나\n정답 ②'
FILENAME = '시험 "기출" {{x}}.pdf'
EXTRACTED = 'CODEX 추출 {{x}} "따옴표" \\ 백슬래시\n--- page 1 ---\n본문'
FIXED_BLOCKS = [{"type": "text", "text": "FIXED_BLOCK"}]
MARKER_ORIGIN = "> [AI 생성 해설] 2026-01-01 · Claude CLI — 원본 자료에 없는 LLM 생성 풀이입니다. 오류가 보이면 오류 신고로 재생성하세요."


@pytest.fixture(autouse=True)
def _fixed_extractors(monkeypatch):
    monkeypatch.setattr(codex_adapter, "build_text_for_prompt", lambda path, group=None: EXTRACTED)
    monkeypatch.setattr(prompting, "_api_content_blocks_for_file", lambda path, *, group, file_type: FIXED_BLOCKS)


def _tmp_file(tmp_path: Path):
    """고정 파일명 — 프롬프트에 `tmp_path.name`으로 들어가도 기기 무관. resolve 문자열은 토큰 치환 대상."""
    p = tmp_path / "sample.pdf"
    return p, str(p.resolve())


def _doc(type_="question", *, content="본문 {{x}} \"인용\"\n둘째 줄 \\n", answer="2", explanation="기존 해설 \\ 본문\n둘째 줄",
         title='제목 "따옴표" {{x}}', difficulty=None):
    return models.Document(
        id=7, doc_no="DOC-0007", type=type_, title=title, content=content, answer=answer,
        explanation=explanation, difficulty=difficulty,
    )


CHOICES = ['보기 "가"', "보기 {{x}}", "보기 \\나", "보기 넷"]
SOURCE_NOTE = '원본: 시험 "기출".pdf 12쪽 \\ {{x}}'


# ---------------------------------------------------------------------------
# 케이스 표 — 이름 → fn(tmp_path, monkeypatch) → (프롬프트 문자열, 치환할 경로 문자열 또는 None)
# ---------------------------------------------------------------------------
def _convert_cli(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return prompting._build_convert_prompt_cli(CONVERT_MD, p), s


def _convert_codex(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return prompting._build_convert_prompt_codex(CONVERT_MD, p, group="pdf"), None  # 파일명(sample.pdf)만 들어간다


def _convert_api(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return prompting._build_convert_prompt_api(CONVERT_MD, p, group="pdf", file_type="pdf")[0], None


def _convert_embedded(tmp_path, mp):
    return prompting._build_embedded_text_prompt(CONVERT_MD, FILENAME, TEXT), None


def _convert_embedded_api(tmp_path, mp):
    return prompting._build_embedded_text_prompt_api(CONVERT_MD, FILENAME, TEXT)[0], None


def _convert_embedded_api_blocks(tmp_path, mp):
    return prompting._build_embedded_text_prompt_api(CONVERT_MD, FILENAME, TEXT)[1][0]["text"], None


def _ak_cli(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return answer_key_job._build_answer_key_prompt_cli(p, FILENAME), s


def _ak_codex(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return answer_key_job._build_answer_key_prompt_codex(p, FILENAME, group="pdf"), None


def _ak_api(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return answer_key_job._build_answer_key_prompt_api(p, FILENAME, group="pdf", file_type="pdf")[0], None


def _ak_embedded(tmp_path, mp):
    return answer_key_job._build_answer_key_embedded_prompt(FILENAME, TEXT), None


def _ak_embedded_api(tmp_path, mp):
    return answer_key_job._build_answer_key_embedded_prompt_api(FILENAME, TEXT)[0], None


def _ak_embedded_api_blocks(tmp_path, mp):
    return answer_key_job._build_answer_key_embedded_prompt_api(FILENAME, TEXT)[1][0]["text"], None


def _regen_cli_choices_source(tmp_path, mp):
    doc = _doc(difficulty=3)
    return regenerate_job._build_regenerate_prompt(doc, ["태그 {{x}}", "둘째"], CHOICES, '사유 "따옴표" \\ {{x}}\n둘째 줄', SOURCE_NOTE, engine=CLI), None


def _regen_api_choices_source(tmp_path, mp):
    doc = _doc(difficulty=3)
    return regenerate_job._build_regenerate_prompt(doc, ["태그 {{x}}", "둘째"], CHOICES, '사유 "따옴표" \\ {{x}}\n둘째 줄', SOURCE_NOTE, engine=API), None


def _regen_concept_nosource(tmp_path, mp):
    doc = _doc("concept", answer=None, explanation="개념 설명 {{x}}")
    return regenerate_job._build_regenerate_prompt(doc, [], None, "사유", None, engine=CLI), None


def _regen_empty_fields(tmp_path, mp):
    doc = _doc("question", content="", answer=None, explanation=None, title="")
    return regenerate_job._build_regenerate_prompt(doc, [], None, "사유", None, engine=API), None


def _explain_cli_mc_source(tmp_path, mp):
    return explain_job._build_explain_prompt(_doc(), CHOICES, SOURCE_NOTE, engine=CLI), None


def _explain_api_mc_source(tmp_path, mp):
    return explain_job._build_explain_prompt(_doc(), CHOICES, SOURCE_NOTE, engine=API), None


def _explain_short_noanswer(tmp_path, mp):
    return explain_job._build_explain_prompt(_doc("past_question", answer=None), None, None, engine=CLI), None


def _explain_answer_nosource(tmp_path, mp):
    return explain_job._build_explain_prompt(_doc(), CHOICES, None, engine=API), None


def _extra_with_choices(tmp_path, mp):
    doc = _doc(explanation=f"{MARKER_ORIGIN}\n\n진짜 해설 {{{{x}}}} \"따옴표\" \\ 포함\n둘째 줄")
    return explain_extra_job._build_explain_extra_prompt(doc, CHOICES), None


def _extra_without_choices(tmp_path, mp):
    doc = _doc("past_question", answer=None, explanation="단답 해설")
    return explain_extra_job._build_explain_extra_prompt(doc, None), None


APPLIED_DOCS = [
    {
        "doc_no": "DOC-0001", "type": "question", "title": '기출 "하나" {{x}}',
        "content": "본문 \\ 백슬래시\n둘째 줄", "choices": CHOICES, "answer": "3",
    },
    {"doc_no": "DOC-0002", "type": "concept", "title": "개념 문서", "content": None, "choices": None, "answer": None},
]


def _applied(mode, docs):
    def fn(tmp_path, mp):
        return applied_exam_job._build_applied_exam_prompt(docs, 5, mode), None

    return fn


def _gen(casebook_text):
    def fn(tmp_path, mp):
        convert_md = tmp_path / "convert.md"
        casebook = tmp_path / "convert.cases.md"
        convert_md.write_bytes(CONVERT_MD.encode("utf-8"))
        casebook.write_bytes(casebook_text.encode("utf-8"))
        mp.setattr(improve_service, "CONVERT_PROMPT_PATH", convert_md)
        mp.setattr(improve_service, "CASEBOOK_PATH", casebook)
        record = {
            "case_id": "fc_aaaaaa", "kind": "invalid_output", "origin": "convert", "count": 2,
            "last_seen_at": "2026-01-01T00:00:00", "detail": {"msg": '한글 "따옴표" {{x}} \\'},
        }
        mp.setattr(improve_service, "_require_case", lambda cid: record)
        return improve_service._build_gen_prompt(["fc_aaaaaa"])[0], None

    return fn


def _split_state(boundaries):
    return {
        "source_filename": FILENAME,
        "source_chars": 12345,
        "head_sample": '서두 표본 {{x}} "인용"\n둘째 줄',
        "tail_start": 12000,
        "tail_sample": "말미 표본 \\ 백슬래시",
        "boundary_excerpts": boundaries,
    }


def _split(boundaries):
    def fn(tmp_path, mp):
        return split_service.build_analyze_prompt(_split_state(boundaries)), None

    return fn


BOUNDARIES = [
    {"offset": 100, "label": '2과목 "기계설계"', "context": "앞 문맥 {{x}} \\ 뒤 문맥"},
    {"offset": 5000, "label": "2024년 2회", "context": "다른 문맥\n개행 포함"},
]

CASES = {
    "convert__cli": _convert_cli,
    "convert__codex": _convert_codex,
    "convert__api": _convert_api,
    "convert__embedded": _convert_embedded,
    "convert__embedded_api": _convert_embedded_api,
    "convert__embedded_api_blocks": _convert_embedded_api_blocks,
    "answer_key__cli": _ak_cli,
    "answer_key__codex": _ak_codex,
    "answer_key__api": _ak_api,
    "answer_key__embedded": _ak_embedded,
    "answer_key__embedded_api": _ak_embedded_api,
    "answer_key__embedded_api_blocks": _ak_embedded_api_blocks,
    "regenerate__cli_choices_source": _regen_cli_choices_source,
    "regenerate__api_choices_source": _regen_api_choices_source,
    "regenerate__concept_nosource": _regen_concept_nosource,
    "regenerate__empty_fields": _regen_empty_fields,
    "explain__cli_mc_source": _explain_cli_mc_source,
    "explain__api_mc_source": _explain_api_mc_source,
    "explain__short_noanswer": _explain_short_noanswer,
    "explain__answer_nosource": _explain_answer_nosource,
    "explain_extra__with_choices": _extra_with_choices,
    "explain_extra__without_choices": _extra_without_choices,
    "applied_exam__accumulate_nodocs": _applied("accumulate", []),
    "applied_exam__accumulate_docs": _applied("accumulate", APPLIED_DOCS),
    "applied_exam__oneshot_nodocs": _applied("oneshot", []),
    "applied_exam__oneshot_docs": _applied("oneshot", APPLIED_DOCS),
    "improve_gen__casebook_empty": _gen(""),
    "improve_gen__casebook_filled": _gen('## 사례 fc_x: 예시 "따옴표" {{x}}\n\\ 백슬래시\n둘째 줄\n'),
    "split_analyze__with_boundaries": _split(BOUNDARIES),
    "split_analyze__no_boundaries": _split([]),
}


@pytest.mark.parametrize("name", list(CASES))
def test_prompt_snapshot(name, tmp_path, monkeypatch):
    prompt, tmp_str = CASES[name](tmp_path, monkeypatch)
    assert isinstance(prompt, str) and prompt
    if tmp_str:
        assert tmp_str in prompt, "경로 치환 대상이 프롬프트에 없다"
        prompt = prompt.replace(tmp_str, "<TMP_PATH>")
    assert str(tmp_path) not in prompt and tmp_path.name not in prompt  # 기기 의존 값 잔존 0
    assert "\r" not in prompt

    data = prompt.encode("utf-8")
    golden = SNAP_DIR / f"{name}.txt"
    if UPDATE:
        SNAP_DIR.mkdir(parents=True, exist_ok=True)
        golden.write_bytes(data)
        return
    assert golden.exists(), f"골든 없음: {golden.name} (PROMPT_SNAPSHOT_UPDATE=1로 의도적 생성)"
    assert data == golden.read_bytes(), f"프롬프트가 골든과 다르다: {golden.name}"


# ---------------------------------------------------------------------------
# V-2 (stage-68 PR-B) — 프롬프트 파일 형식 테스트 + `prompt_store` 단위 테스트
# ---------------------------------------------------------------------------
import re  # noqa: E402

from exceptions import ValidationAppError  # noqa: E402
from services import prompt_store  # noqa: E402

# 파일명(확장자 제외) → 기대 자리표시자 집합. 다음 PR에서 파일이 늘면 여기에 행만 추가한다.
PROMPT_FILES = {
    "answer_key": set(),
    "applied_exam.instructions": set(),
    "applied_exam.topic": set(),
    "applied_exam.tags": set(),
    "applied_exam.schema_oneshot": set(),
    "applied_exam.schema_accumulate": set(),
    "applied_exam.request": {"instructions", "requested_count", "basis_docs"},
    "improve_gen": set(),
    # PR-C(줄 목록 묶음 ③④⑦⑧)
    "regenerate": {
        "doc_id", "doc_no", "doc_type", "title", "content", "choices", "answer", "explanation",
        "difficulty", "tags", "reason", "source_block", "spec_block",
    },
    "regenerate.spec_condition": set(),
    "explain": {
        "doc_id", "doc_no", "doc_type", "title", "content", "choices", "answer", "source_block", "spec",
    },
    "explain_extra": {
        "doc_id", "doc_no", "doc_type", "title", "content", "choices", "answer", "existing_explanation",
    },
    "explanation_spec.choice": set(),
    "explanation_spec.short": set(),
    "shared.source_read_cli": set(),
    # PR-D(원본 첨부 꼬리 10개 — 문구는 묶음·방식마다 달라 합치지 않는다)
    "attach.convert.cli_path": {"file_path"},
    "attach.convert.api_file": {"file_name"},
    "attach.convert.codex_extract": {"file_name", "extracted"},
    "attach.convert.embedded": {"file_name", "text"},
    "attach.convert.embedded_api": {"file_name"},
    "attach.answer_key.cli_path": {"file_path", "file_name"},
    "attach.answer_key.api_file": {"file_name"},
    "attach.answer_key.codex_extract": {"file_name", "extracted"},
    "attach.answer_key.embedded": {"file_name", "text"},
    "attach.answer_key.embedded_api": {"file_name"},
    "split_analyze": {
        "source_filename", "source_chars", "head_len", "head_sample", "tail_start", "tail_sample",
        "boundary_count", "boundaries",
    },
}
_PLACEHOLDER = re.compile(r"\{\{([a-z_]+)\}\}")


@pytest.mark.parametrize("name", list(PROMPT_FILES))
def test_prompt_file_format(name, tmp_path, monkeypatch):
    path = prompt_store.PROMPTS_DIR / f"{name}.md"
    assert path.is_file(), f"프롬프트 파일 없음: {path.name}"
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "UTF-8 BOM 금지"
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n"), "개행 정확히 1개로 끝나야 한다"
    norm = raw.replace(b"\r\n", b"\n")  # FB-55 ⓒ — CRLF 작업본(`\r\n\r\n`)에서도 같은 검사가 유효해야 한다
    assert norm.endswith(b"\n") and not norm.endswith(b"\n\n"), "개행 정확히 1개로 끝나야 한다(CRLF 정규화 후)"
    text = raw.decode("utf-8")
    assert set(_PLACEHOLDER.findall(text)) == PROMPT_FILES[name]
    # CRLF 사본(임시 디렉터리)에서도 `load`가 같은 문자열을 돌려준다
    expected = prompt_store.load(name)
    (tmp_path / f"{name}.md").write_bytes(raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    monkeypatch.setattr(prompt_store, "PROMPTS_DIR", tmp_path)
    assert prompt_store.load(name) == expected


@pytest.fixture
def store_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(prompt_store, "PROMPTS_DIR", tmp_path)
    return tmp_path


def test_prompt_store_missing_file_is_validation_error(store_dir):
    with pytest.raises(ValidationAppError) as info:
        prompt_store.load("nope")
    assert "prompts/nope.md" in info.value.message


def test_prompt_store_requires_single_trailing_newline(store_dir):
    (store_dir / "bad.md").write_bytes("끝 개행 없음".encode("utf-8"))
    with pytest.raises(ValueError):
        prompt_store.load("bad")
    (store_dir / "two.md").write_bytes("둘\n\n".encode("utf-8"))
    assert prompt_store.load("two") == "둘\n"  # 정확히 1개만 뗀다


def test_prompt_store_render_placeholder_mismatch(store_dir):
    (store_dir / "t.md").write_bytes("{{a}} 와 {{b}}\n".encode("utf-8"))
    with pytest.raises(ValueError):
        prompt_store.render("t", a="1")  # 누락
    with pytest.raises(ValueError):
        prompt_store.render("t", a="1", b="2", c="3")  # 잉여
    assert prompt_store.render("t", a="1", b="2") == "1 와 2"


def test_prompt_store_render_is_single_pass_and_literal(store_dir):
    (store_dir / "t.md").write_bytes('{"k": "{{a}}"} {{b}}\n'.encode("utf-8"))
    out = prompt_store.render("t", a="{{b}} \\n \\1 \\g<0>", b="값 {{a}}")
    assert out == '{"k": "{{b}} \\n \\1 \\g<0>"} 값 {{a}}'  # 끼워 넣은 값은 재치환·이스케이프 해석 없음


# ---------------------------------------------------------------------------
# 엔진 × 판별군 → 원본 첨부 방식 결정표(`_source_attach_mode`)
# ---------------------------------------------------------------------------
CODEX = llm_engine_service.ENGINE_CODEX_CLI
_ATTACH_EXPECTED = {
    CLI: {"text": "cli_path", "docx": "embedded", "xlsx": "embedded", "pdf": "cli_path", "image": "cli_path"},
    CODEX: {"text": "embedded", "docx": "embedded", "xlsx": "embedded", "pdf": "codex_extract", "image": "codex_extract"},
    API: {"text": "embedded_api", "docx": "embedded_api", "xlsx": "embedded_api", "pdf": "api_file", "image": "api_file"},
}


@pytest.mark.parametrize("group", ["text", "docx", "xlsx", "pdf", "image"])
@pytest.mark.parametrize("engine", [CLI, CODEX, API])
def test_source_attach_mode_table(engine, group):
    assert prompting._source_attach_mode(engine, group) == _ATTACH_EXPECTED[engine][group]
