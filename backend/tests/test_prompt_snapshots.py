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
    monkeypatch.setattr(cs, "_api_content_blocks_for_file", lambda path, *, group, file_type: FIXED_BLOCKS)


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
    return cs._build_convert_prompt_cli(CONVERT_MD, p), s


def _convert_codex(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return cs._build_convert_prompt_codex(CONVERT_MD, p, group="pdf"), None  # 파일명(sample.pdf)만 들어간다


def _convert_api(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return cs._build_convert_prompt_api(CONVERT_MD, p, group="pdf", file_type="pdf")[0], None


def _convert_embedded(tmp_path, mp):
    return cs._build_embedded_text_prompt(CONVERT_MD, FILENAME, TEXT), None


def _convert_embedded_api(tmp_path, mp):
    return cs._build_embedded_text_prompt_api(CONVERT_MD, FILENAME, TEXT)[0], None


def _convert_embedded_api_blocks(tmp_path, mp):
    return cs._build_embedded_text_prompt_api(CONVERT_MD, FILENAME, TEXT)[1][0]["text"], None


def _ak_cli(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return cs._build_answer_key_prompt_cli(p, FILENAME), s


def _ak_codex(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return cs._build_answer_key_prompt_codex(p, FILENAME, group="pdf"), None


def _ak_api(tmp_path, mp):
    p, s = _tmp_file(tmp_path)
    return cs._build_answer_key_prompt_api(p, FILENAME, group="pdf", file_type="pdf")[0], None


def _ak_embedded(tmp_path, mp):
    return cs._build_answer_key_embedded_prompt(FILENAME, TEXT), None


def _ak_embedded_api(tmp_path, mp):
    return cs._build_answer_key_embedded_prompt_api(FILENAME, TEXT)[0], None


def _ak_embedded_api_blocks(tmp_path, mp):
    return cs._build_answer_key_embedded_prompt_api(FILENAME, TEXT)[1][0]["text"], None


def _regen_cli_choices_source(tmp_path, mp):
    doc = _doc(difficulty=3)
    return cs._build_regenerate_prompt(doc, ["태그 {{x}}", "둘째"], CHOICES, '사유 "따옴표" \\ {{x}}\n둘째 줄', SOURCE_NOTE, engine=CLI), None


def _regen_api_choices_source(tmp_path, mp):
    doc = _doc(difficulty=3)
    return cs._build_regenerate_prompt(doc, ["태그 {{x}}", "둘째"], CHOICES, '사유 "따옴표" \\ {{x}}\n둘째 줄', SOURCE_NOTE, engine=API), None


def _regen_concept_nosource(tmp_path, mp):
    doc = _doc("concept", answer=None, explanation="개념 설명 {{x}}")
    return cs._build_regenerate_prompt(doc, [], None, "사유", None, engine=CLI), None


def _regen_empty_fields(tmp_path, mp):
    doc = _doc("question", content="", answer=None, explanation=None, title="")
    return cs._build_regenerate_prompt(doc, [], None, "사유", None, engine=API), None


def _explain_cli_mc_source(tmp_path, mp):
    return cs._build_explain_prompt(_doc(), CHOICES, SOURCE_NOTE, engine=CLI), None


def _explain_api_mc_source(tmp_path, mp):
    return cs._build_explain_prompt(_doc(), CHOICES, SOURCE_NOTE, engine=API), None


def _explain_short_noanswer(tmp_path, mp):
    return cs._build_explain_prompt(_doc("past_question", answer=None), None, None, engine=CLI), None


def _explain_answer_nosource(tmp_path, mp):
    return cs._build_explain_prompt(_doc(), CHOICES, None, engine=API), None


def _extra_with_choices(tmp_path, mp):
    doc = _doc(explanation=f"{MARKER_ORIGIN}\n\n진짜 해설 {{{{x}}}} \"따옴표\" \\ 포함\n둘째 줄")
    return cs._build_explain_extra_prompt(doc, CHOICES), None


def _extra_without_choices(tmp_path, mp):
    doc = _doc("past_question", answer=None, explanation="단답 해설")
    return cs._build_explain_extra_prompt(doc, None), None


APPLIED_DOCS = [
    {
        "doc_no": "DOC-0001", "type": "question", "title": '기출 "하나" {{x}}',
        "content": "본문 \\ 백슬래시\n둘째 줄", "choices": CHOICES, "answer": "3",
    },
    {"doc_no": "DOC-0002", "type": "concept", "title": "개념 문서", "content": None, "choices": None, "answer": None},
]


def _applied(mode, docs):
    def fn(tmp_path, mp):
        return cs._build_applied_exam_prompt(docs, 5, mode), None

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
