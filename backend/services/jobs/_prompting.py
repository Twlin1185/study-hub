"""원본 첨부 프롬프트 조립·convert 빌더·지시 줄 생성기 — `services/jobs` 공용(stage-71 V3-07 PR-D). 분할 전 단일 서비스 모듈에서 옮겨 왔다(본문 무변).

kind 모듈을 import하지 않는다. 빌더 10개의 통합·개명은 이 stage의 일이 아니다(§4).
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import List, Optional, Tuple

from services import codex_adapter, fetch_service, llm_engine_service, prompt_store
from services.fetchers.base import FetchedExam

# FB-55 ⓔ — 재생성·풀이 프롬프트의 원본 출처 블록 머리(두 빌더 공용 · 조립 결과 바이트 무변)
SOURCE_BLOCK_HEADER = "\n\n## 원본 출처\n"


# ---------------------------------------------------------------------------
# API 엔진 실행 — anthropic SDK 스트리밍 (F34)
# ---------------------------------------------------------------------------
_IMAGE_MEDIA_TYPES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "gif": "image/gif",
    "webp": "image/webp",
}


def _api_content_blocks_for_file(path: Path, *, group: str, file_type: str) -> List[dict]:
    """CLI는 Read 도구로 파일을 읽지만 API는 도구가 없으므로 파일 내용을 메시지에 직접
    포함한다 — PDF는 base64 document 블록, 이미지는 image 블록.

    `group`·`file_type`은 판별 계층(§4.18 ①②③, `_detect_import_format`)의 매직 바이트
    판정 결과를 그대로 받는다 — **확장자 재분기 없음**(S16 검토 적발: 확장자 없는 `%PDF`·
    PNG가 `path.suffix` 재분기로 utf-8 강제 디코드 텍스트 블록에 새던 결함의 수정. 내용
    판별이 정본, §4.18 ②-3). 이 함수는 group이 `pdf`·`image`일 때만 호출된다(text·docx·
    xlsx는 embedded-text 경로로 우회) — 아래 텍스트 폴백은 방어적 코드일 뿐 정상 경로에서
    도달하지 않는다."""
    data = path.read_bytes()
    if group == "pdf":
        b64 = base64.b64encode(data).decode("ascii")
        return [{"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": b64}}]
    if group == "image":
        media_type = _IMAGE_MEDIA_TYPES.get(file_type, "image/png")
        b64 = base64.b64encode(data).decode("ascii")
        return [{"type": "image", "source": {"type": "base64", "media_type": media_type, "data": b64}}]
    text = data.decode("utf-8", errors="replace")  # 방어적 폴백(도달 불가 경로)
    return [{"type": "text", "text": f"\n\n## 원본 파일 내용 ({path.name})\n\n{text}\n"}]


# ---------------------------------------------------------------------------
# 변환(F23·F34·F35-1) — 파일 업로드/URL → LLM 엔진 → 반입 preview로 자동 연결
# ---------------------------------------------------------------------------
def _assemble_source_prompt(instructions: str, attach: str) -> str:
    """원본 첨부 프롬프트 조립 1곳 — `지시문 + 구분자 + 첨부 꼬리`(꼬리 = `prompts/attach.*.md`)."""
    return f"{instructions}\n\n---\n\n{attach}"


def _api_text_block(filename: str, text: str) -> List[dict]:
    """API 엔진용 텍스트 첨부 블록(임베드 텍스트를 content block으로) — convert·답지 공용."""
    return [{"type": "text", "text": f"\n\n## 원본 파일 내용 ({filename})\n\n{text}\n"}]


def _source_attach_mode(engine: str, group: str) -> str:
    """엔진 × 판별군 → 원본 첨부 방식(순수 결정표 — 파일·잡 접근 0). 반환 = `cli_path`·`codex_extract`·
    `api_file`·`embedded`·`embedded_api`(= `prompts/attach.*.<mode>.md` 꼬리 종류).
    B군(docx/xlsx)은 3엔진 모두 추출 텍스트 삽입, text는 CLI만 경로 전달(codex·API는 텍스트 삽입)."""
    if engine == llm_engine_service.ENGINE_CLAUDE_CLI:
        return "embedded" if group in ("docx", "xlsx") else "cli_path"
    if engine == llm_engine_service.ENGINE_CODEX_CLI:
        return "embedded" if group in ("text", "docx", "xlsx") else "codex_extract"
    return "embedded_api" if group in ("text", "docx", "xlsx") else "api_file"


def _build_convert_prompt_cli(convert_md: str, tmp_path: Path) -> str:
    return _assemble_source_prompt(
        convert_md, prompt_store.render("attach.convert.cli_path", file_path=str(tmp_path.resolve()))
    )


def _build_convert_prompt_api(
    convert_md: str, tmp_path: Path, *, group: str, file_type: str
) -> Tuple[str, List[dict]]:
    """`group`·`file_type`은 판별 계층(§4.18 ①②③) 결과 — `_api_content_blocks_for_file`이
    확장자 재분기 없이 그대로 쓴다(pdf/image 전용 호출, 검토 적발 수정)."""
    blocks = _api_content_blocks_for_file(tmp_path, group=group, file_type=file_type)
    prompt_text = _assemble_source_prompt(
        convert_md, prompt_store.render("attach.convert.api_file", file_name=tmp_path.name)
    )
    return prompt_text, blocks


def _build_convert_prompt_codex(convert_md: str, tmp_path: Path, *, group: Optional[str] = None) -> str:
    """codex-cli 전용 — G2 실증(2026-07-28)에 따라 원본을 pypdf로 추출한 텍스트를 프롬프트에
    직접 삽입한다(직접 PDF 읽기는 샌드박스 제약으로 재현 불안정 — 설계 §4.17 ④). 추출은
    `codex_adapter.build_text_for_prompt`가 담당(중복 구현 금지).

    `group`은 판별 계층(§4.18 ①②③) 결과 — 지정되면 확장자 재분기 없이 pdf/image 여부를
    가른다(검토 적발 수정). 미지정이면 `build_text_for_prompt`가 확장자로 판별한다."""
    extracted = codex_adapter.build_text_for_prompt(tmp_path, group=group)
    return _assemble_source_prompt(
        convert_md,
        prompt_store.render("attach.convert.codex_extract", file_name=tmp_path.name, extracted=extracted),
    )


# ---------------------------------------------------------------------------
# S16(F42) — A군(codex·api 전체 + CLI cp949)·B군(3엔진 공통) 프롬프트: 판별·추출된
# 텍스트를 파일 경로가 아니라 프롬프트 본문에 직접 삽입한다(§4.18 ①③④ — Claude Code
# Read는 docx/xlsx를 못 읽고, cp949는 Read가 utf-8 전제라 그대로 넘기면 깨진다).
# ---------------------------------------------------------------------------
def _build_embedded_text_prompt(convert_md: str, filename: str, text: str) -> str:
    return _assemble_source_prompt(
        convert_md, prompt_store.render("attach.convert.embedded", file_name=filename, text=text)
    )


def _build_embedded_text_prompt_api(convert_md: str, filename: str, text: str) -> Tuple[str, List[dict]]:
    prompt_text = _assemble_source_prompt(
        convert_md, prompt_store.render("attach.convert.embedded_api", file_name=filename)
    )
    blocks = _api_text_block(filename, text)
    return prompt_text, blocks


def _fetch_category_path(cert_name: Optional[str], level_hint: str, exam_key: Optional[str]) -> Optional[str]:
    """어댑터 확정 분류 경로 '{자격증}/{필기|실기}/{회차 폴더}' — 프롬프트에 강제 지시.

    키→폴더명 파생은 `fetch_service.exam_folder_name`과 단일 공유(설계 §4.13 — 불일치 금지).
    `YYYY-N`(회차 번호) → "YYYY년 N회", `YYYY-MM-DD`(S12 날짜형) → "YYYY년 M월 D일"."""
    if not cert_name or not exam_key:
        return None
    folder = fetch_service.exam_folder_name(exam_key)
    if not folder:
        return None
    return f"{cert_name}/{level_hint}/{folder}"


def _category_directive_lines(
    category_path: Optional[str], source_label: Optional[str]
) -> List[str]:
    """분류 경로·source_detail 지시 문자열 **단일 생성기** (설계 §4.11 F40-③ / §4.13).

    사이트 반입(`_fetch_directives`)과 파일·URL 반입(`category_path` 파라미터)이 이 함수를
    공유한다 — 중복 구현 금지. 경로는 정확히 1건으로 고정 지시하며, 경로 문자열은
    json.dumps로 escape해 프롬프트 안의 JSON 표기를 깨뜨리지 않는다."""
    lines: List[str] = []
    if category_path:
        lines.append(
            f"- 모든 문항의 `suggest_categories`는 정확히 "
            f"{json.dumps([category_path], ensure_ascii=False)}로 고정하라(다른 경로 추가 금지)."
        )
        # B4-S2/S3(설계 §4.11 추기) — taxonomy.md의 "회차+과목 2경로" 규칙과 이 고정
        # 지시가 충돌할 때는 이 지시가 우선한다는 것을 명시한다(2경로로 쪼개 만들지 않게).
        lines.append(
            "- 이 지시는 위 부속 분류 정책의 2경로 규칙보다 우선한다 — 다른 경로를 추가로 "
            "만들지 마라."
        )
    label = (source_label or "").strip()
    lines.append(
        '- 각 문항의 `source_detail`은 "'
        + (label[:40] if label else "해당 회차")
        + ' M번" 형식으로(M=문항 번호) 채우라.'
    )
    return lines


def _fetch_directives(fetched, *, cli: bool) -> str:
    """수집 결과 메타를 반입 JSON 규격에 반영하도록 LLM에 강제 지시(설계 §4.13)."""
    cat_path = _fetch_category_path(
        getattr(fetched, "cert_name", None),
        getattr(fetched, "level_hint", "필기"),
        getattr(fetched, "exam_key", None),
    )
    exam_label = getattr(fetched, "exam_label", None) or ""
    note = getattr(fetched, "note", None) or ""
    lines = [
        "## 사이트 반입 — 추가 지시(엄수)",
        "이 원본은 자격증 기출 한 회차다. 각 문항을 반입 JSON 문서(type: past_question)로 만들라.",
    ]
    lines.extend(_category_directive_lines(cat_path, exam_label))
    if note:
        lines.append(f'- 최상위 `source.note`는 정확히 "{note}"로 채우라.')
    lines.append("- 보기·정답·해설이 원본에 있으면 반드시 포함하고, 없는 정보를 지어내지 마라.")
    lines.append("- 그림/이미지가 본문에 Markdown 링크로 있으면 그대로 보존하라.")
    if isinstance(fetched, FetchedExam) and any(getattr(q, "subject", None) for q in fetched.questions):
        lines.append(
            "- 원본에 \"과목: …\" 줄이 있으면 그 과목명을 해당 문항의 `tags`에 태그로 제안하라"
            "(분류 경로는 위 회차 경로 고정 — 과목별 하위 분류는 만들지 마라)."
        )
    return "\n".join(lines)


def _manual_category_directives(category_path: Optional[str]) -> Optional[str]:
    """파일·URL 반입에서 사용자가 지정한 분류 경로를 프롬프트에 고정 지시로 붙인다.

    **자동 반입이 아니다**(R7) — preview의 분류 제안을 고정할 뿐, 확정은 사용자 승인이며
    없는 경로는 기존 commit의 누락 노드 생성 계약(`exists:false` → 승인 시 생성) 그대로다."""
    if not category_path:
        return None
    label = category_path.split("/")[-1]
    lines = ["## 분류 경로 — 추가 지시(엄수)"]
    lines.extend(_category_directive_lines(category_path, label))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# LLM 풀이 생성(S18 — F44 ②, 설계 §4.20) — 잡 kind='explain' (F30 재생성 잡 인프라 복제)
# ---------------------------------------------------------------------------
def _explanation_spec_lines(choices: Optional[List[str]]) -> List[str]:
    """S57(FB-35ⓐ) — 해설 작성 규격 블록(줄 목록). 보기 2개 이상 = 객관식 블록 · 그 외 = 단답·서술형.
    문구 정본 = `prompts/explanation_spec.choice.md`·`prompts/explanation_spec.short.md`(stage-57 규약 D) — 임의 수정 금지."""
    if choices and len(choices) >= 2:
        return prompt_store.load("explanation_spec.choice").split("\n")
    return prompt_store.load("explanation_spec.short").split("\n")
